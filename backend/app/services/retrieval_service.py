"""
Retrieval service — given a query string, fetch the most relevant document
chunks from Milvus and format them as LLM context.
"""
from services.embedding_service import embedding_service
from services.milvus_service import milvus_service
import logging

logger = logging.getLogger(__name__)


class RetrievalService:

    async def retrieve(
        self,
        query: str,
        kb_ids: list[str],
        user_id: str,
        top_k: int = 5,
    ) -> list[dict]:
        """
        Return the top-k most relevant document chunks for *query*.

        Returns an empty list when *kb_ids* is empty or Milvus has no hits.
        """
        if not kb_ids:
            return []
        query_vec = await embedding_service.embed_text(query)
        hits = await milvus_service.search_documents(query_vec, kb_ids, user_id, top_k)
        return hits

    def format_context(self, hits: list[dict]) -> str:
        """
        Format retrieved chunks into a numbered context block for the LLM.
        Returns an empty string when *hits* is empty.
        """
        if not hits:
            return ""
        parts = ["以下是从知识库检索到的相关内容：\n"]
        for i, h in enumerate(hits, 1):
            parts.append(f"[{i}] {h['text']}\n")
        return "\n".join(parts)


# Module-level singleton
retrieval_service = RetrievalService()
