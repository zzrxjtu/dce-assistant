"""
Milvus client — connection management for DCE-Assistant.
"""
from pymilvus import connections, utility
from config.settings import settings
import logging

logger = logging.getLogger(__name__)


def connect_milvus():
    try:
        connections.connect(
            alias="default",
            host=settings.MILVUS_HOST,
            port=settings.MILVUS_PORT,
        )
        logger.info(f"Milvus connected at {settings.MILVUS_HOST}:{settings.MILVUS_PORT}")
    except Exception as e:
        logger.error(f"Milvus connection failed: {e}")
        raise


def disconnect_milvus():
    try:
        connections.disconnect("default")
    except Exception:
        pass
