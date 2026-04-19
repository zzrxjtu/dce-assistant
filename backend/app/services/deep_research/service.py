"""Entry point for the deep research SSE service."""
import uuid
from typing import AsyncGenerator

from services.deep_research.graph import deep_research_graph
from core.redis_client import RedisCache


async def run_research_stream(
    query: str,
    user_id: str,
    session_id: str | None,
    max_iterations: int,
    cache: RedisCache,
) -> tuple[str, AsyncGenerator[str, None]]:
    """
    Initialise a research run and return ``(research_id, sse_generator)``.

    The caller is responsible for consuming the generator and sending each
    yielded string as an SSE chunk to the client.
    """
    research_id = str(uuid.uuid4())
    gen = deep_research_graph.run_stream(
        query=query,
        user_id=user_id,
        session_id=session_id,
        research_id=research_id,
        max_iterations=max_iterations,
        cache=cache,
    )
    return research_id, gen
