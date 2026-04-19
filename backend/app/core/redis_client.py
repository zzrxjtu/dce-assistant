"""
Redis client with connection pooling for DCE-Assistant.
Provides a high-level RedisCache class with session helpers.
"""

import json
import os
from typing import Any, List, Optional

import redis

# ── Connection parameters ─────────────────────────────────────────────────────
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", None) or None  # empty string → None
REDIS_DB = int(os.getenv("REDIS_DB", "0"))

# ── Default TTLs ──────────────────────────────────────────────────────────────
DEFAULT_TTL = 3600          # 1 hour (seconds)
SESSION_TTL = 86400         # 24 hours


class RedisCache:
    """Thin wrapper around a redis.Redis connection pool."""

    def __init__(self) -> None:
        self._pool = redis.ConnectionPool(
            host=REDIS_HOST,
            port=REDIS_PORT,
            password=REDIS_PASSWORD,
            db=REDIS_DB,
            decode_responses=True,
            max_connections=50,
            socket_connect_timeout=5,
            socket_timeout=5,
            retry_on_timeout=True,
        )
        self._client: Optional[redis.Redis] = None

    @property
    def client(self) -> redis.Redis:
        """Lazy-initialize the Redis client."""
        if self._client is None:
            self._client = redis.Redis(connection_pool=self._pool)
        return self._client

    # ── Generic key-value operations ──────────────────────────────────────────

    def get(self, key: str) -> Optional[Any]:
        """
        Retrieve a value by *key*.

        If the stored value is valid JSON it is deserialized automatically;
        otherwise the raw string is returned.  Returns ``None`` if the key
        does not exist.
        """
        try:
            raw = self.client.get(key)
            if raw is None:
                return None
            try:
                return json.loads(raw)
            except (json.JSONDecodeError, TypeError):
                return raw
        except redis.RedisError:
            return None

    async def aget(self, key: str) -> Optional[Any]:
        """Async-compatible wrapper around :meth:`get`."""
        return self.get(key)

    def set(self, key: str, value: Any, ttl: int = DEFAULT_TTL) -> bool:
        """
        Store *value* under *key* with an optional TTL (seconds).

        Non-string values are JSON-serialized.
        """
        try:
            if not isinstance(value, str):
                value = json.dumps(value, ensure_ascii=False, default=str)
            return bool(self.client.setex(key, ttl, value))
        except redis.RedisError:
            return False

    async def aset(self, key: str, value: Any, ttl: int = DEFAULT_TTL) -> bool:
        """Async-compatible wrapper around :meth:`set`."""
        return self.set(key, value, ttl)

    def delete(self, key: str) -> bool:
        """Remove *key* from Redis.  Returns ``True`` if the key existed."""
        try:
            return bool(self.client.delete(key))
        except redis.RedisError:
            return False

    def exists(self, key: str) -> bool:
        """Return ``True`` if *key* exists in Redis."""
        try:
            return bool(self.client.exists(key))
        except redis.RedisError:
            return False

    def expire(self, key: str, ttl: int) -> bool:
        """Reset the TTL of an existing *key*."""
        try:
            return bool(self.client.expire(key, ttl))
        except redis.RedisError:
            return False

    # ── Session helpers ───────────────────────────────────────────────────────

    @staticmethod
    def _session_key(session_id: str) -> str:
        return f"session:{session_id}"

    def set_session(self, session_id: str, data: dict, ttl: int = SESSION_TTL) -> bool:
        """Persist *data* for *session_id* with a 24-hour TTL by default."""
        return self.set(self._session_key(session_id), data, ttl)

    def get_session(self, session_id: str) -> Optional[dict]:
        """Retrieve session data for *session_id*."""
        return self.get(self._session_key(session_id))

    def delete_session(self, session_id: str) -> bool:
        """Invalidate the session identified by *session_id*."""
        return self.delete(self._session_key(session_id))

    def refresh_session(self, session_id: str, ttl: int = SESSION_TTL) -> bool:
        """Extend the TTL of an existing session."""
        return self.expire(self._session_key(session_id), ttl)

    # ── List helpers ──────────────────────────────────────────────────────────

    def add_to_list(self, key: str, value: Any, ttl: int = DEFAULT_TTL) -> bool:
        """
        Append *value* to the Redis list stored at *key*.

        Non-string values are JSON-serialized.  Resets the TTL after push.
        """
        try:
            if not isinstance(value, str):
                value = json.dumps(value, ensure_ascii=False, default=str)
            self.client.rpush(key, value)
            self.client.expire(key, ttl)
            return True
        except redis.RedisError:
            return False

    def get_list(self, key: str, start: int = 0, end: int = -1) -> List[Any]:
        """
        Return all items from the Redis list at *key*.

        Each item is deserialized from JSON if possible.
        """
        try:
            raw_items = self.client.lrange(key, start, end)
            result = []
            for item in raw_items:
                try:
                    result.append(json.loads(item))
                except (json.JSONDecodeError, TypeError):
                    result.append(item)
            return result
        except redis.RedisError:
            return []

    # ── Diagnostics ───────────────────────────────────────────────────────────

    def ping(self) -> bool:
        """Return ``True`` if the Redis server is reachable."""
        try:
            return self.client.ping()
        except redis.RedisError:
            return False


# ── Module-level singleton ────────────────────────────────────────────────────
cache = RedisCache()
