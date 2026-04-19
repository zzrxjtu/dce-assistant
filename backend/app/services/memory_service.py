"""
Memory service — long-term memory for DCE-Assistant.

Flow:  conversation → LLM summarize → embed → Milvus store
Retrieval: query → embed → Milvus search → context string

Note: LongTermMemory model uses `summary` (text), `key_insights` (JSONB),
      `milvus_ids` (ARRAY[Text]), and `token_count` (int) — not title/content/tags.
"""
import uuid
import logging
from sqlalchemy.orm import Session

from models.chat import LongTermMemory
from services.embedding_service import embedding_service
from services.milvus_service import milvus_service
from config.settings import DASHSCOPE_API_KEY, DASHSCOPE_BASE_URL

import openai

logger = logging.getLogger(__name__)


class MemoryService:
    def __init__(self):
        self.client = openai.AsyncOpenAI(
            api_key=DASHSCOPE_API_KEY,
            base_url=DASHSCOPE_BASE_URL,
        )

    # ── Conversation → Memory ─────────────────────────────────────────────────

    async def create_memory_from_conversation(
        self,
        db: Session,
        user_id: str,
        session_id: str,
        messages: list[dict],
    ) -> LongTermMemory | None:
        """Summarize a conversation thread and persist as a LongTermMemory."""
        if not messages:
            return None

        # Format the last 10 turns for the LLM
        conv_text = "\n".join([
            f"{'用户' if m.get('role') == 'user' else 'AI'}: {m.get('content', '')[:500]}"
            for m in messages[-10:]
        ])

        try:
            resp = await self.client.chat.completions.create(
                model="qwen-plus",
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "你是数据中心能效领域的记忆管理助手。"
                            "从以下对话中提取关键信息，以JSON格式返回：\n"
                            "{\n"
                            '  "summary": "一段简洁的对话摘要（100字以内）",\n'
                            '  "key_insights": [\n'
                            '    "关键洞察1",\n'
                            '    "关键洞察2"\n'
                            "  ]\n"
                            "}\n"
                            "只返回JSON，不要额外文字。"
                        ),
                    },
                    {
                        "role": "user",
                        "content": f"请总结以下对话的关键信息：\n\n{conv_text}",
                    },
                ],
                temperature=0.3,
            )
            raw = resp.choices[0].message.content or "{}"
        except Exception as e:
            logger.error("Memory summarization LLM call failed: %s", e)
            return None

        # Parse JSON response (gracefully fall back to raw text)
        summary_text = conv_text[:200]
        key_insights: list[str] = []
        try:
            import json
            # Strip possible markdown code fences
            clean = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
            parsed = json.loads(clean)
            summary_text = parsed.get("summary", summary_text)
            key_insights = parsed.get("key_insights", [])
        except Exception:
            # Fall back: use raw text as summary
            summary_text = raw.strip()[:500]

        # Estimate token count (rough: 1 token ≈ 1.5 Chinese chars)
        token_count = int(len(conv_text) / 1.5)

        # Create PostgreSQL record
        memory = LongTermMemory(
            id=uuid.uuid4(),
            user_id=uuid.UUID(str(user_id)),
            session_id=uuid.UUID(str(session_id)) if session_id else None,
            summary=summary_text,
            key_insights=key_insights,
            milvus_ids=[],
            token_count=token_count,
        )
        db.add(memory)
        db.commit()
        db.refresh(memory)

        # Embed and store in Milvus
        embed_text = summary_text
        if key_insights:
            embed_text += "\n" + "\n".join(key_insights)

        try:
            embedding = await embedding_service.embed_text(embed_text)
            milvus_id = str(memory.id)
            await milvus_service.insert_memory(
                memory_id=milvus_id,
                user_id=str(user_id),
                content=embed_text[:2000],
                embedding=embedding,
            )
            # Record the milvus vector ID back on the DB row
            memory.milvus_ids = [milvus_id]
            db.commit()
        except Exception as e:
            logger.warning("Memory vector storage failed (non-fatal): %s", e)

        return memory

    # ── Retrieval ─────────────────────────────────────────────────────────────

    async def retrieve_memories(
        self,
        query: str,
        user_id: str,
        top_k: int = 3,
    ) -> list[dict]:
        """Embed a query and return the top-k most relevant memory chunks."""
        try:
            query_vec = await embedding_service.embed_text(query)
            hits = await milvus_service.search_memories(query_vec, user_id, top_k)
            return hits
        except Exception as e:
            logger.warning("Memory retrieval failed (non-fatal): %s", e)
            return []

    def format_memory_context(self, memories: list[dict]) -> str:
        """Render retrieved memory chunks as an LLM-ready context block."""
        if not memories:
            return ""
        parts = ["【用户历史记忆】"]
        for i, m in enumerate(memories, 1):
            content = m.get("content", "")
            if content:
                parts.append(f"{i}. {content}")
        return "\n".join(parts)

    # ── CRUD helpers ──────────────────────────────────────────────────────────

    def get_memories(self, db: Session, user_id: str) -> list[LongTermMemory]:
        """Return all memories for a user, newest first."""
        return (
            db.query(LongTermMemory)
            .filter(LongTermMemory.user_id == uuid.UUID(str(user_id)))
            .order_by(LongTermMemory.created_at.desc())
            .all()
        )

    async def create_memory_manual(
        self,
        db: Session,
        user_id: str,
        summary: str,
        key_insights: list[str] | None = None,
    ) -> LongTermMemory:
        """Manually create a memory entry (no LLM summarization)."""
        memory = LongTermMemory(
            id=uuid.uuid4(),
            user_id=uuid.UUID(str(user_id)),
            summary=summary,
            key_insights=key_insights or [],
            milvus_ids=[],
            token_count=len(summary),
        )
        db.add(memory)
        db.commit()
        db.refresh(memory)

        # Embed and store in Milvus for semantic search
        embed_text = summary
        if key_insights:
            embed_text += "\n" + "\n".join(key_insights)
        try:
            embedding = await embedding_service.embed_text(embed_text)
            milvus_id = str(memory.id)
            await milvus_service.insert_memory(
                memory_id=milvus_id,
                user_id=str(user_id),
                content=embed_text[:2000],
                embedding=embedding,
            )
            memory.milvus_ids = [milvus_id]
            db.commit()
        except Exception as e:
            logger.warning("Memory vector storage failed (non-fatal): %s", e)

        return memory

    async def delete_memory(
        self,
        db: Session,
        memory_id: str,
        user_id: str,
    ) -> bool:
        """Delete a memory from both PostgreSQL and Milvus."""
        memory = (
            db.query(LongTermMemory)
            .filter(
                LongTermMemory.id == uuid.UUID(str(memory_id)),
                LongTermMemory.user_id == uuid.UUID(str(user_id)),
            )
            .first()
        )
        if not memory:
            return False

        # Remove from Milvus (best-effort)
        try:
            await milvus_service.delete_memory(str(memory.id))
        except Exception as e:
            logger.warning("Milvus delete failed (non-fatal): %s", e)

        db.delete(memory)
        db.commit()
        return True


memory_service = MemoryService()
