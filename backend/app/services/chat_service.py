"""
Chat service — LLM streaming completion for DCE-Assistant.

Wraps the DashScope OpenAI-compatible endpoint and yields Server-Sent Events
(SSE) formatted strings that are piped directly to the client.
"""

import json
import logging
from typing import AsyncGenerator, List, Optional

from openai import AsyncOpenAI

from config.llm_config import get_config
from services.retrieval_service import retrieval_service
from services.memory_service import memory_service

logger = logging.getLogger(__name__)

# ── System prompt ─────────────────────────────────────────────────────────────
DCE_SYSTEM_PROMPT = """你是DCE-Assistant（数据中心能效优化研究助手），一个专注于数据中心能效优化领域的AI研究助手。

你的专业领域包括：
- 数据中心能效指标（PUE、WUE、CUE等）
- 制冷系统优化（冷水机组、冷却塔、自然冷却、液冷技术）
- 供配电系统效率（UPS、变压器、PDU）
- IT设备能效（服务器整合、虚拟化、动态电源管理）
- 绿色数据中心标准与认证（GB/T、TIA-942、EN50600等）
- 人工智能与机器学习在能耗预测和优化中的应用
- 可再生能源集成（太阳能、风能、储能）
- 热管理与热回收技术
- 数据中心运营最佳实践

回答要求：
1. 提供准确、专业的技术信息
2. 引用相关标准、规范和最佳实践
3. 给出可操作的优化建议
4. 使用清晰的中文表达，技术术语保留英文缩写
5. 必要时提供计算公式和数据示例

如果用户的问题超出数据中心能效领域，也可以提供帮助，但优先聚焦于核心专业领域。"""


class ChatService:
    """Handles streaming LLM completions via DashScope's OpenAI-compatible API."""

    def __init__(self) -> None:
        cfg = get_config()
        self._client = AsyncOpenAI(
            api_key=cfg.api_key,
            base_url=cfg.base_url,
        )
        self._cfg = cfg

    # ── Public API ────────────────────────────────────────────────────────────

    async def stream_chat_completion(
        self,
        question: str,
        session_id: Optional[str] = None,
        history: Optional[List[dict]] = None,
        system_prompt: Optional[str] = None,
        context: Optional[str] = None,
        kb_ids: Optional[List[str]] = None,
        user_id: Optional[str] = None,
        attachment_context: Optional[str] = None,
    ) -> AsyncGenerator[str, None]:
        """
        Async generator that yields SSE-formatted strings.

        Emitted event types
        -------------------
        - ``{"type": "thinking", "content": "..."}``   — chain-of-thought
        - ``{"type": "answer",   "content": "..."}``   — main response chunk
        - ``{"type": "done",     "session_id": "..."}`` — stream complete
        - ``{"type": "error",    "content": "..."}``   — error occurred

        When *kb_ids* is provided (and non-empty) together with *user_id*,
        the retrieval service is called first and the resulting context is
        prepended to the system prompt automatically.

        When *attachment_context* is provided, it is injected as additional
        context alongside RAG results.

        Long-term memories are automatically retrieved based on the question
        and injected into the system prompt when *user_id* is provided.

        Usage (in a router)::

            async def generate():
                async for chunk in chat_service.stream_chat_completion(...):
                    yield chunk

            return StreamingResponse(generate(), media_type="text/event-stream")
        """
        effective_system = system_prompt or DCE_SYSTEM_PROMPT

        # ── Memory: retrieve relevant long-term memories ────────────────────────
        if user_id:
            try:
                memories = await memory_service.retrieve_memories(
                    query=question,
                    user_id=user_id,
                    top_k=3,
                )
                memory_context = memory_service.format_memory_context(memories)
                if memory_context:
                    effective_system = memory_context + "\n\n" + effective_system
            except Exception as exc:
                logger.warning("Memory retrieval failed, proceeding without memories: %s", exc)

        # ── RAG: retrieve context from knowledge bases ─────────────────────────
        if kb_ids and user_id:
            try:
                hits = await retrieval_service.retrieve(
                    query=question,
                    kb_ids=kb_ids,
                    user_id=user_id,
                )
                rag_context = retrieval_service.format_context(hits)
                if rag_context:
                    effective_system = rag_context + "\n\n" + effective_system
            except Exception as exc:
                logger.warning("RAG retrieval failed, proceeding without context: %s", exc)

        # ── Merge attachment context with other context ────────────────────────
        combined_context = context
        if attachment_context:
            if combined_context:
                combined_context = attachment_context + "\n\n" + combined_context
            else:
                combined_context = attachment_context

        messages = self._build_messages(
            question=question,
            history=history or [],
            system_prompt=effective_system,
            context=combined_context,
        )

        model_cfg = self._cfg.get_default_config()

        try:
            stream = await self._client.chat.completions.create(
                model=model_cfg.model,
                messages=messages,
                temperature=model_cfg.temperature,
                max_tokens=model_cfg.max_tokens,
                stream=True,
                # Enable extended thinking when the model supports it
                # (DashScope passes unknown extra fields through)
                extra_body={"enable_thinking": True},
            )

            async for chunk in stream:
                if not chunk.choices:
                    continue

                delta = chunk.choices[0].delta

                # ── Thinking / reasoning content ──────────────────────────
                thinking_content = getattr(delta, "reasoning_content", None)
                if thinking_content:
                    yield self._sse({"type": "thinking", "content": thinking_content})

                # ── Answer content ────────────────────────────────────────
                if delta.content:
                    yield self._sse({"type": "answer", "content": delta.content})

            # Signal stream completion
            yield self._sse(
                {"type": "done", "session_id": session_id or ""}
            )
            yield "data: [DONE]\n\n"

        except Exception as exc:
            logger.exception("LLM streaming error: %s", exc)
            yield self._sse({"type": "error", "content": str(exc)})
            yield "data: [DONE]\n\n"

    async def simple_completion(
        self,
        prompt: str,
        system: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: int = 4096,
    ) -> str:
        """
        Non-streaming completion for internal use (e.g. title generation,
        summarisation).  Returns the full response text.
        """
        model_cfg = self._cfg.get_default_config()
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        try:
            response = await self._client.chat.completions.create(
                model=model_cfg.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=False,
            )
            return response.choices[0].message.content or ""
        except Exception as exc:
            logger.exception("LLM completion error: %s", exc)
            return ""

    # ── Private helpers ───────────────────────────────────────────────────────

    @staticmethod
    def _build_messages(
        question: str,
        history: List[dict],
        system_prompt: str,
        context: Optional[str],
    ) -> list:
        """Assemble the messages list to send to the API."""
        messages: list = [{"role": "system", "content": system_prompt}]

        # Prepend retrieved context if any
        if context:
            context_msg = (
                "以下是与用户问题相关的参考资料，请结合这些资料回答问题：\n\n"
                f"{context}\n\n"
                "---\n以上是参考资料，请综合以上内容和你的专业知识回答用户的问题。"
            )
            messages.append({"role": "system", "content": context_msg})

        # Conversation history (already formatted as {role, content})
        for msg in history:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            if role in ("user", "assistant", "system") and content:
                messages.append({"role": role, "content": content})

        # Current user question
        messages.append({"role": "user", "content": question})
        return messages

    @staticmethod
    def _sse(payload: dict) -> str:
        """Format *payload* as a Server-Sent Event data line."""
        return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


# ── Module-level singleton ────────────────────────────────────────────────────
chat_service = ChatService()
