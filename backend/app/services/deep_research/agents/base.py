"""Base agent for DCE-Assistant deep research."""
import openai
from config.settings import settings
from config.llm_config import get_config
import logging

logger = logging.getLogger(__name__)


class BaseAgent:
    def __init__(self, agent_name: str):
        self.agent_name = agent_name
        cfg = get_config()
        # Get agent-specific model config; fall back to writer config if unknown
        agent_cfg = getattr(cfg.agents, agent_name, cfg.agents.writer)
        self.model = agent_cfg.model
        self.temperature = agent_cfg.temperature
        self.client = openai.AsyncOpenAI(
            api_key=settings.DASHSCOPE_API_KEY,
            base_url=settings.DASHSCOPE_BASE_URL,
        )

    async def call_llm(self, messages: list[dict], stream: bool = False) -> str:
        """Call LLM and return full response text."""
        try:
            if stream:
                full = ""
                resp = await self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=self.temperature,
                    stream=True,
                )
                async for chunk in resp:
                    delta = chunk.choices[0].delta.content or ""
                    full += delta
                return full
            else:
                resp = await self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=self.temperature,
                    stream=False,
                )
                return resp.choices[0].message.content or ""
        except Exception as e:
            logger.error(f"[{self.agent_name}] LLM error: {e}")
            raise
