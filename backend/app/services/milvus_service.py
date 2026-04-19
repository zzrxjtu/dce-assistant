"""
Milvus vector storage and retrieval for DCE-Assistant.

Collections:
  - dce_documents: chunked document embeddings for RAG
  - dce_memories:  long-term memory embeddings
"""
from pymilvus import (
    Collection, CollectionSchema, FieldSchema, DataType,
    utility,
)
from services.embedding_service import EMBEDDING_DIM
import logging

logger = logging.getLogger(__name__)

DOCUMENTS_COLLECTION = "dce_documents"
MEMORIES_COLLECTION = "dce_memories"


# ── Schema helpers ──────────────────────────────────────────────────────────────

def _create_documents_collection() -> Collection:
    fields = [
        FieldSchema("id",          DataType.INT64,        is_primary=True, auto_id=True),
        FieldSchema("doc_id",      DataType.VARCHAR,      max_length=64),
        FieldSchema("kb_id",       DataType.VARCHAR,      max_length=64),
        FieldSchema("user_id",     DataType.VARCHAR,      max_length=64),
        FieldSchema("chunk_index", DataType.INT32),
        FieldSchema("chunk_text",  DataType.VARCHAR,      max_length=4096),
        FieldSchema("embedding",   DataType.FLOAT_VECTOR, dim=EMBEDDING_DIM),
    ]
    schema = CollectionSchema(fields, description="Document chunks for RAG")
    col = Collection(DOCUMENTS_COLLECTION, schema)
    col.create_index("embedding", {
        "metric_type": "COSINE",
        "index_type":  "IVF_FLAT",
        "params":      {"nlist": 128},
    })
    col.load()
    return col


def _create_memories_collection() -> Collection:
    fields = [
        FieldSchema("id",        DataType.INT64,        is_primary=True, auto_id=True),
        FieldSchema("memory_id", DataType.VARCHAR,      max_length=64),
        FieldSchema("user_id",   DataType.VARCHAR,      max_length=64),
        FieldSchema("content",   DataType.VARCHAR,      max_length=2048),
        FieldSchema("embedding", DataType.FLOAT_VECTOR, dim=EMBEDDING_DIM),
    ]
    schema = CollectionSchema(fields, description="Long-term memories")
    col = Collection(MEMORIES_COLLECTION, schema)
    col.create_index("embedding", {
        "metric_type": "COSINE",
        "index_type":  "IVF_FLAT",
        "params":      {"nlist": 128},
    })
    col.load()
    return col


# ── Public API ───────────────────────────────────────────────────────────────────

class MilvusService:

    def ensure_collections(self):
        """Create Milvus collections (and indexes) if they do not exist yet."""
        for name, creator in [
            (DOCUMENTS_COLLECTION, _create_documents_collection),
            (MEMORIES_COLLECTION,  _create_memories_collection),
        ]:
            if not utility.has_collection(name):
                creator()
                logger.info(f"Created Milvus collection: {name}")
            else:
                col = Collection(name)
                col.load()
                logger.info(f"Loaded existing Milvus collection: {name}")

    # ── Document vectors ──────────────────────────────────────────────────────────

    async def insert_chunks(
        self,
        doc_id: str,
        kb_id: str,
        user_id: str,
        chunks: list[str],
        embeddings: list[list[float]],
    ) -> None:
        col = Collection(DOCUMENTS_COLLECTION)
        # Convert UUID objects to strings if needed
        doc_id_str = str(doc_id)
        kb_id_str = str(kb_id)
        user_id_str = str(user_id)

        data = [
            [doc_id_str]          * len(chunks),   # doc_id
            [kb_id_str]           * len(chunks),   # kb_id
            [user_id_str]         * len(chunks),   # user_id
            list(range(len(chunks))),              # chunk_index
            chunks,                                # chunk_text
            embeddings,                            # embedding
        ]
        col.insert(data)
        col.flush()

    async def search_documents(
        self,
        query_vector: list[float],
        kb_ids: list[str],
        user_id: str,
        top_k: int = 5,
    ) -> list[dict]:
        col = Collection(DOCUMENTS_COLLECTION)
        kb_filter = " || ".join([f'kb_id == "{k}"' for k in kb_ids])
        expr = f'user_id == "{user_id}" && ({kb_filter})'
        results = col.search(
            data=[query_vector],
            anns_field="embedding",
            param={"metric_type": "COSINE", "params": {"nprobe": 16}},
            limit=top_k,
            expr=expr,
            output_fields=["chunk_text", "doc_id", "kb_id", "chunk_index"],
        )
        hits = []
        for r in results[0]:
            hits.append({
                "text":    r.entity.get("chunk_text"),
                "doc_id":  r.entity.get("doc_id"),
                "kb_id":   r.entity.get("kb_id"),
                "score":   r.score,
            })
        return hits

    async def delete_document_chunks(self, doc_id: str) -> None:
        col = Collection(DOCUMENTS_COLLECTION)
        col.delete(f'doc_id == "{doc_id}"')
        col.flush()

    # ── Memory vectors ────────────────────────────────────────────────────────────

    async def insert_memory(
        self,
        memory_id: str,
        user_id: str,
        content: str,
        embedding: list[float],
    ) -> None:
        col = Collection(MEMORIES_COLLECTION)
        col.insert([[memory_id], [user_id], [content], [embedding]])
        col.flush()

    async def search_memories(
        self,
        query_vector: list[float],
        user_id: str,
        top_k: int = 5,
    ) -> list[dict]:
        col = Collection(MEMORIES_COLLECTION)
        results = col.search(
            data=[query_vector],
            anns_field="embedding",
            param={"metric_type": "COSINE", "params": {"nprobe": 16}},
            limit=top_k,
            expr=f'user_id == "{user_id}"',
            output_fields=["content", "memory_id"],
        )
        hits = []
        for r in results[0]:
            hits.append({
                "content":   r.entity.get("content"),
                "memory_id": r.entity.get("memory_id"),
                "score":     r.score,
            })
        return hits

    async def delete_memory(self, memory_id: str) -> None:
        col = Collection(MEMORIES_COLLECTION)
        col.delete(f'memory_id == "{memory_id}"')
        col.flush()


# Module-level singleton
milvus_service = MilvusService()
