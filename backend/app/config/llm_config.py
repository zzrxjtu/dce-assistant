"""
LLM configuration for DCE-Assistant.

Defines per-agent model settings using dataclasses and exposes a
singleton ``LLMConfig`` via ``get_config()``.  All model IDs and
generation parameters can be overridden through environment variables.
"""

import os
from dataclasses import dataclass, field
from typing import Dict, Optional


# ── Per-agent configuration ───────────────────────────────────────────────────

@dataclass
class AgentModelConfig:
    """Model settings for a single agent role."""

    model: str
    temperature: float = 0.7
    max_tokens: int = 8192
    top_p: float = 0.9
    stream: bool = True

    def to_dict(self) -> dict:
        return {
            "model": self.model,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "top_p": self.top_p,
            "stream": self.stream,
        }


@dataclass
class AgentsConfig:
    """Collection of per-agent model configurations."""

    # Research orchestration agent — needs strong reasoning
    architect: AgentModelConfig = field(
        default_factory=lambda: AgentModelConfig(
            model=os.getenv("ARCHITECT_MODEL", "deepseek-v3"),
            temperature=float(os.getenv("ARCHITECT_TEMPERATURE", "0.3")),
            max_tokens=int(os.getenv("ARCHITECT_MAX_TOKENS", "4096")),
        )
    )
    planner: AgentModelConfig = field(
        default_factory=lambda: AgentModelConfig(
            model=os.getenv("PLANNER_MODEL", "deepseek-v3"),
            temperature=float(os.getenv("PLANNER_TEMPERATURE", "0.3")),
            max_tokens=int(os.getenv("PLANNER_MAX_TOKENS", "4096")),
        )
    )

    # Web / data scouting agent — balance speed and quality
    scout: AgentModelConfig = field(
        default_factory=lambda: AgentModelConfig(
            model=os.getenv("SCOUT_MODEL", "qwen-plus"),
            temperature=float(os.getenv("SCOUT_TEMPERATURE", "0.5")),
            max_tokens=int(os.getenv("SCOUT_MAX_TOKENS", "4096")),
        )
    )
    explorer: AgentModelConfig = field(
        default_factory=lambda: AgentModelConfig(
            model=os.getenv("EXPLORER_MODEL", "qwen-plus"),
            temperature=float(os.getenv("EXPLORER_TEMPERATURE", "0.5")),
            max_tokens=int(os.getenv("EXPLORER_MAX_TOKENS", "4096")),
        )
    )

    # Quantitative / numerical analysis agent
    data_analyst: AgentModelConfig = field(
        default_factory=lambda: AgentModelConfig(
            model=os.getenv("DATA_ANALYST_MODEL", "deepseek-v3"),
            temperature=float(os.getenv("DATA_ANALYST_TEMPERATURE", "0.2")),
            max_tokens=int(os.getenv("DATA_ANALYST_MAX_TOKENS", "8192")),
        )
    )
    analyzer: AgentModelConfig = field(
        default_factory=lambda: AgentModelConfig(
            model=os.getenv("ANALYZER_MODEL", "deepseek-v3"),
            temperature=float(os.getenv("ANALYZER_TEMPERATURE", "0.2")),
            max_tokens=int(os.getenv("ANALYZER_MAX_TOKENS", "8192")),
        )
    )

    # Domain-knowledge "wizard" agent for DCE-specific expertise
    wizard: AgentModelConfig = field(
        default_factory=lambda: AgentModelConfig(
            model=os.getenv("WIZARD_MODEL", "qwen-plus"),
            temperature=float(os.getenv("WIZARD_TEMPERATURE", "0.6")),
            max_tokens=int(os.getenv("WIZARD_MAX_TOKENS", "4096")),
        )
    )
    synthesizer: AgentModelConfig = field(
        default_factory=lambda: AgentModelConfig(
            model=os.getenv("SYNTHESIZER_MODEL", "qwen-plus"),
            temperature=float(os.getenv("SYNTHESIZER_TEMPERATURE", "0.6")),
            max_tokens=int(os.getenv("SYNTHESIZER_MAX_TOKENS", "4096")),
        )
    )

    # Quality / critique agent — low temperature for determinism
    critic: AgentModelConfig = field(
        default_factory=lambda: AgentModelConfig(
            model=os.getenv("CRITIC_MODEL", "deepseek-v3"),
            temperature=float(os.getenv("CRITIC_TEMPERATURE", "0.1")),
            max_tokens=int(os.getenv("CRITIC_MAX_TOKENS", "4096")),
        )
    )
    reviewer: AgentModelConfig = field(
        default_factory=lambda: AgentModelConfig(
            model=os.getenv("REVIEWER_MODEL", "deepseek-v3"),
            temperature=float(os.getenv("REVIEWER_TEMPERATURE", "0.1")),
            max_tokens=int(os.getenv("REVIEWER_MAX_TOKENS", "4096")),
        )
    )

    # Report-writing agent — creative but grounded
    writer: AgentModelConfig = field(
        default_factory=lambda: AgentModelConfig(
            model=os.getenv("WRITER_MODEL", "deepseek-v3"),
            temperature=float(os.getenv("WRITER_TEMPERATURE", "0.7")),
            max_tokens=int(os.getenv("WRITER_MAX_TOKENS", "16384")),
        )
    )
    composer: AgentModelConfig = field(
        default_factory=lambda: AgentModelConfig(
            model=os.getenv("COMPOSER_MODEL", "deepseek-v3"),
            temperature=float(os.getenv("COMPOSER_TEMPERATURE", "0.7")),
            max_tokens=int(os.getenv("COMPOSER_MAX_TOKENS", "16384")),
        )
    )

    def as_dict(self) -> Dict[str, AgentModelConfig]:
        return {
            "architect": self.architect,
            "scout": self.scout,
            "data_analyst": self.data_analyst,
            "wizard": self.wizard,
            "critic": self.critic,
            "writer": self.writer,
        }


@dataclass
class ResearchConfig:
    """Hyper-parameters governing the deep-research workflow."""

    max_iterations: int = int(os.getenv("RESEARCH_MAX_ITERATIONS", "3"))
    max_search_results: int = int(os.getenv("RESEARCH_MAX_SEARCH_RESULTS", "5"))
    max_concurrent_searches: int = int(os.getenv("RESEARCH_MAX_CONCURRENT", "3"))
    checkpoint_interval: int = int(os.getenv("RESEARCH_CHECKPOINT_INTERVAL", "1"))
    enable_web_search: bool = os.getenv("RESEARCH_ENABLE_WEB", "true").lower() == "true"
    enable_knowledge_search: bool = (
        os.getenv("RESEARCH_ENABLE_KNOWLEDGE", "true").lower() == "true"
    )


# ── Top-level LLM configuration ───────────────────────────────────────────────

@dataclass
class LLMConfig:
    """
    Top-level configuration object.

    Access the singleton via ``get_config()``.
    """

    # DashScope / OpenAI-compatible endpoint
    api_key: str = field(
        default_factory=lambda: os.getenv("DASHSCOPE_API_KEY", "")
    )
    base_url: str = field(
        default_factory=lambda: os.getenv(
            "DASHSCOPE_BASE_URL",
            "https://dashscope.aliyuncs.com/compatible-mode/v1",
        )
    )

    # Default model used for plain chat (not research agents)
    default_model: str = field(
        default_factory=lambda: os.getenv("DEFAULT_MODEL", "qwen-plus")
    )
    default_temperature: float = float(os.getenv("DEFAULT_TEMPERATURE", "0.7"))
    default_max_tokens: int = int(os.getenv("DEFAULT_MAX_TOKENS", "8192"))

    # Embedding model (for Milvus / vector search)
    embedding_model: str = field(
        default_factory=lambda: os.getenv(
            "EMBEDDING_MODEL", "text-embedding-v3"
        )
    )
    embedding_dimension: int = int(os.getenv("EMBEDDING_DIMENSION", "1024"))

    # Sub-configurations
    agents: AgentsConfig = field(default_factory=AgentsConfig)
    research: ResearchConfig = field(default_factory=ResearchConfig)

    def get_default_config(self) -> AgentModelConfig:
        """Return an ``AgentModelConfig`` for the default chat model."""
        return AgentModelConfig(
            model=self.default_model,
            temperature=self.default_temperature,
            max_tokens=self.default_max_tokens,
        )


# ── Singleton ─────────────────────────────────────────────────────────────────

_config_instance: Optional[LLMConfig] = None


def get_config() -> LLMConfig:
    """Return the module-level singleton :class:`LLMConfig`."""
    global _config_instance
    if _config_instance is None:
        _config_instance = LLMConfig()
    return _config_instance


def get_agent_model(agent_name: str) -> AgentModelConfig:
    """
    Return the :class:`AgentModelConfig` for *agent_name*.

    Falls back to the default model config when the name is unknown.
    """
    cfg = get_config()
    agents = cfg.agents.as_dict()
    return agents.get(agent_name, cfg.get_default_config())


def get_default_model() -> AgentModelConfig:
    """Convenience wrapper — returns the default (non-agent) model config."""
    return get_config().get_default_config()
