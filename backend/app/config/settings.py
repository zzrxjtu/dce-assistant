"""
Central application settings loaded from environment variables.
Use python-dotenv to populate the environment from a .env file before
importing this module (handled in main.py).
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env from the backend root (two levels above this file: app/config/ → app/ → backend/)
_backend_root = Path(__file__).resolve().parents[2]
load_dotenv(_backend_root / ".env", override=False)

# ── LLM / AI API Keys ─────────────────────────────────────────────────────────
DASHSCOPE_API_KEY: str = os.getenv("DASHSCOPE_API_KEY", "")
SERPER_API_KEY: str = os.getenv("SERPER_API_KEY", "")
BOCHA_API_KEY: str = os.getenv("BOCHA_API_KEY", "")

# ── Database ──────────────────────────────────────────────────────────────────
POSTGRES_HOST: str = os.getenv("POSTGRES_HOST", "localhost")
POSTGRES_PORT: str = os.getenv("POSTGRES_PORT", "5432")
POSTGRES_USER: str = os.getenv("POSTGRES_USER", "postgres")
POSTGRES_PASSWORD: str = os.getenv("POSTGRES_PASSWORD", "postgres123")
POSTGRES_DB: str = os.getenv("POSTGRES_DB", "dce_assistant")

DATABASE_URL: str = (
    f"postgresql://{POSTGRES_USER}:{POSTGRES_PASSWORD}"
    f"@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"
)

# ── Redis ─────────────────────────────────────────────────────────────────────
REDIS_HOST: str = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT: int = int(os.getenv("REDIS_PORT", "6379"))
REDIS_PASSWORD: str = os.getenv("REDIS_PASSWORD", "")
REDIS_DB: int = int(os.getenv("REDIS_DB", "0"))

# ── Milvus ────────────────────────────────────────────────────────────────────
MILVUS_HOST: str = os.getenv("MILVUS_HOST", "localhost")
MILVUS_PORT: int = int(os.getenv("MILVUS_PORT", "19530"))
MILVUS_COLLECTION_NAME: str = os.getenv("MILVUS_COLLECTION_NAME", "dce_documents")

# ── JWT ───────────────────────────────────────────────────────────────────────
JWT_SECRET_KEY: str = os.getenv(
    "JWT_SECRET_KEY",
    "dce-assistant-super-secret-key-change-in-production-2024",
)
JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = int(
    os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "1440")
)

# ── File storage ──────────────────────────────────────────────────────────────
UPLOAD_DIR: Path = Path(os.getenv("UPLOAD_DIR", str(_backend_root / "data" / "uploads")))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

MAX_UPLOAD_SIZE_MB: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "50"))
MAX_UPLOAD_SIZE_BYTES: int = MAX_UPLOAD_SIZE_MB * 1024 * 1024

ALLOWED_EXTENSIONS: set[str] = {
    ".pdf", ".docx", ".doc", ".xlsx", ".xls",
    ".txt", ".md", ".csv", ".pptx", ".ppt",
}

# ── Web search ────────────────────────────────────────────────────────────────
SERPER_BASE_URL: str = "https://google.serper.dev"
BOCHA_BASE_URL: str = "https://api.bochaai.com/v1"
WEB_SEARCH_MAX_RESULTS: int = int(os.getenv("WEB_SEARCH_MAX_RESULTS", "10"))

# ── DashScope / OpenAI-compatible endpoint ────────────────────────────────────
DASHSCOPE_BASE_URL: str = os.getenv(
    "DASHSCOPE_BASE_URL",
    "https://dashscope.aliyuncs.com/compatible-mode/v1",
)

# ── Application ───────────────────────────────────────────────────────────────
APP_NAME: str = "DCE-Assistant"
APP_VERSION: str = "1.0.0"
APP_DESCRIPTION: str = "数据中心能效优化研究助手 — Data Center Energy Efficiency Research AI Assistant"
DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"
HOST: str = os.getenv("HOST", "0.0.0.0")
PORT: int = int(os.getenv("PORT", "8000"))

# ── CORS ──────────────────────────────────────────────────────────────────────
CORS_ORIGINS: list[str] = os.getenv("CORS_ORIGINS", "*").split(",")

# ── Research / Deep Search ────────────────────────────────────────────────────
MAX_RESEARCH_ITERATIONS: int = int(os.getenv("MAX_RESEARCH_ITERATIONS", "3"))
MAX_SEARCH_RESULTS_PER_QUERY: int = int(os.getenv("MAX_SEARCH_RESULTS_PER_QUERY", "5"))
