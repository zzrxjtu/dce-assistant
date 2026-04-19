"""
Embedding service — generates text embeddings via DashScope text-embedding-v3.
"""
import openai
from config.settings import settings
import logging

logger = logging.getLogger(__name__)

EMBEDDING_MODEL = "text-embedding-v3"
EMBEDDING_DIM = 1024


class EmbeddingService:
    def __init__(self):
        self.client = openai.AsyncOpenAI(
            api_key=settings.DASHSCOPE_API_KEY,
            base_url=settings.DASHSCOPE_BASE_URL,
        )

    async def embed_text(self, text: str) -> list[float]:
        """Embed a single text string, returns a 1024-dim vector."""
        text = text.replace("\n", " ").strip()
        if not text:
            return [0.0] * EMBEDDING_DIM
        try:
            response = await self.client.embeddings.create(
                model=EMBEDDING_MODEL,
                input=text,
                dimensions=EMBEDDING_DIM,
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error(f"Embedding error: {e}")
            return [0.0] * EMBEDDING_DIM

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Embed a list of texts, returns a list of 1024-dim vectors."""
        results = []
        for text in texts:
            vec = await self.embed_text(text)
            results.append(vec)
        return results


# Module-level singleton
embedding_service = EmbeddingService()
