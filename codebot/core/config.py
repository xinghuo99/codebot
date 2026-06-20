"""Configuration management for CodeBot."""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class LLMConfig:
    """LLM provider configuration."""

    provider: str = "openai"
    api_key: str = ""
    api_base: str = "https://api.openai.com/v1"
    model: str = "gpt-4o"
    temperature: float = 0.3
    max_tokens: int = 8192
    timeout: int = 120

    @classmethod
    def from_env(cls) -> "LLMConfig":
        return cls(
            provider=os.getenv("CODEBOT_LLM_PROVIDER", "openai"),
            api_key=os.getenv("CODEBOT_API_KEY", os.getenv("OPENAI_API_KEY", "")),
            api_base=os.getenv(
                "CODEBOT_API_BASE", os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1")
            ),
            model=os.getenv("CODEBOT_MODEL", "gpt-4o"),
            temperature=float(os.getenv("CODEBOT_TEMPERATURE", "0.3")),
            max_tokens=int(os.getenv("CODEBOT_MAX_TOKENS", "8192")),
            timeout=int(os.getenv("CODEBOT_TIMEOUT", "120")),
        )


def _default_base_dir() -> Path:
    return Path.cwd() / "xiaohua" / "codebot"


@dataclass
class AgentConfig:
    """Agent behavior configuration."""

    max_iterations: int = 30
    base_dir: Path = field(default_factory=_default_base_dir)
    workspace_dir: Path = field(default_factory=lambda: Path.cwd() / "workspace")
    skills_dir: Path = field(default_factory=lambda: Path.cwd() / "skills")
    output_dir: Path = field(default_factory=lambda: Path.cwd() / "output")
    log_dir: Path = field(default_factory=lambda: Path.cwd() / "logs")
    verbose: bool = False
    auto_approve: bool = False

    def __post_init__(self):
        """Ensure all paths are under base_dir by default."""
        if self.workspace_dir == Path.cwd() / "workspace":
            self.workspace_dir = self.base_dir / "workspace"
        if self.skills_dir == Path.cwd() / "skills":
            self.skills_dir = self.base_dir / "skills"
        if self.output_dir == Path.cwd() / "output":
            self.output_dir = self.base_dir / "output"
        if self.log_dir == Path.cwd() / "logs":
            self.log_dir = self.base_dir / "logs"

    @property
    def code_dir(self) -> Path:
        """Directory for Python code projects: xiaohua/codebot/codes/"""
        return self.base_dir / "codes"

    @classmethod
    def from_env(cls) -> "AgentConfig":
        return cls(
            max_iterations=int(os.getenv("CODEBOT_MAX_ITERATIONS", "30")),
            base_dir=Path(
                os.getenv("CODEBOT_BASE_DIR", str(_default_base_dir()))
            ),
            workspace_dir=Path(
                os.getenv("CODEBOT_WORKSPACE", str(Path.cwd() / "workspace"))
            ),
            skills_dir=Path(
                os.getenv("CODEBOT_SKILLS_DIR", str(Path.cwd() / "skills"))
            ),
            output_dir=Path(
                os.getenv("CODEBOT_OUTPUT_DIR", str(Path.cwd() / "output"))
            ),
            log_dir=Path(
                os.getenv("CODEBOT_LOG_DIR", str(Path.cwd() / "logs"))
            ),
            verbose=os.getenv("CODEBOT_VERBOSE", "").lower() in ("1", "true", "yes"),
            auto_approve=os.getenv("CODEBOT_AUTO_APPROVE", "").lower()
            in ("1", "true", "yes"),
        )


@dataclass
class AppConfig:
    """Top-level application configuration."""

    llm: LLMConfig = field(default_factory=LLMConfig)
    agent: AgentConfig = field(default_factory=AgentConfig)

    @classmethod
    def from_env(cls) -> "AppConfig":
        return cls(llm=LLMConfig.from_env(), agent=AgentConfig.from_env())

    def ensure_dirs(self) -> None:
        """Create all required directories."""
        for d in [self.agent.workspace_dir, self.agent.skills_dir,
                  self.agent.output_dir, self.agent.log_dir,
                  self.agent.code_dir]:
            d.mkdir(parents=True, exist_ok=True)