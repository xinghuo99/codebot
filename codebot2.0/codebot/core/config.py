"""Configuration management for CodeBot.

Priority order (from highest to lowest):
1. Explicitly passed parameters
2. Default values (dataclass field defaults)
3. Environment variables (CODEBOT_* / OPENAI_*) - only used when default is empty

For detailed setup instructions, see example.txt in the project root.

Usage:
    # 方式1：从环境变量加载（最常用）
    config = AppConfig.from_env()

    # 方式2：传入部分参数，其余使用默认值，最后才从环境变量读取
    config = AppConfig.from_params_or_env(
        api_key="sk-my-key",
        model="gpt-4o-mini"
    )

    # 方式3：完全自定义配置（只使用传入参数和默认值）
    config = AppConfig(
        llm=LLMConfig(provider="deepseek", api_key="sk-xxx", model="deepseek-chat"),
        agent=AgentConfig(max_iterations=50, ...)
    )
"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Union


def _load_dotenv() -> None:
    """Load .env file from project root if it exists."""
    env_path = Path(__file__).resolve().parent.parent.parent / ".env"
    if not env_path.exists():
        return
    with open(env_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and value and key not in os.environ:
                os.environ[key] = value


# Load .env on import
_load_dotenv()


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
        """Load config from environment variables only."""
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

    @classmethod
    def from_params_or_env(
        cls,
        provider: Optional[str] = None,
        api_key: Optional[str] = None,
        api_base: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        timeout: Optional[int] = None,
    ) -> "LLMConfig":
        """Initialize LLMConfig with optional parameters.

        Priority order:
        1. Explicitly passed parameters (highest)
        2. Default values (dataclass field defaults)
        3. Environment variables (lowest, only used when default is empty)

        Args:
            provider: LLM provider name. If None, uses default "openai".
            api_key: API key. If None, uses env CODEBOT_API_KEY/OPENAI_API_KEY.
            api_base: API base URL. If None, uses default.
            model: Model name. If None, uses default "gpt-4o".
            temperature: Temperature. If None, uses default 0.3.
            max_tokens: Max tokens. If None, uses default 8192.
            timeout: Timeout in seconds. If None, uses default 120.

        Returns:
            LLMConfig instance.
        """
        config = cls()
        if provider is not None:
            config.provider = provider
        if api_key is not None:
            config.api_key = api_key
        elif not config.api_key:
            config.api_key = os.getenv("CODEBOT_API_KEY", os.getenv("OPENAI_API_KEY", ""))
        if api_base is not None:
            config.api_base = api_base
        if model is not None:
            config.model = model
        if temperature is not None:
            config.temperature = temperature
        if max_tokens is not None:
            config.max_tokens = max_tokens
        if timeout is not None:
            config.timeout = timeout
        return config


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
        """Load config from environment variables only."""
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

    @classmethod
    def from_params_or_env(
        cls,
        max_iterations: Optional[int] = None,
        base_dir: Optional[Union[Path, str]] = None,
        workspace_dir: Optional[Union[Path, str]] = None,
        skills_dir: Optional[Union[Path, str]] = None,
        output_dir: Optional[Union[Path, str]] = None,
        log_dir: Optional[Union[Path, str]] = None,
        verbose: Optional[bool] = None,
        auto_approve: Optional[bool] = None,
    ) -> "AgentConfig":
        """Initialize AgentConfig with optional parameters.

        Priority order:
        1. Explicitly passed parameters (highest)
        2. Default values (dataclass field defaults)
        3. Environment variables (lowest)

        Returns:
            AgentConfig instance.
        """
        config = cls()
        if max_iterations is not None:
            config.max_iterations = max_iterations
        if base_dir is not None:
            config.base_dir = Path(base_dir)
        if workspace_dir is not None:
            config.workspace_dir = Path(workspace_dir)
        if skills_dir is not None:
            config.skills_dir = Path(skills_dir)
        if output_dir is not None:
            config.output_dir = Path(output_dir)
        if log_dir is not None:
            config.log_dir = Path(log_dir)
        if verbose is not None:
            config.verbose = verbose
        if auto_approve is not None:
            config.auto_approve = auto_approve
        return config


@dataclass
class AppConfig:
    """Top-level application configuration."""

    llm: LLMConfig = field(default_factory=LLMConfig)
    agent: AgentConfig = field(default_factory=AgentConfig)

    @classmethod
    def from_env(cls) -> "AppConfig":
        """Load config from environment variables only."""
        return cls(llm=LLMConfig.from_env(), agent=AgentConfig.from_env())

    @classmethod
    def from_params_or_env(
        cls,
        llm: Optional[LLMConfig] = None,
        agent: Optional[AgentConfig] = None,
        provider: Optional[str] = None,
        api_key: Optional[str] = None,
        api_base: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        timeout: Optional[int] = None,
        max_iterations: Optional[int] = None,
        base_dir: Optional[Union[Path, str]] = None,
        workspace_dir: Optional[Union[Path, str]] = None,
        skills_dir: Optional[Union[Path, str]] = None,
        output_dir: Optional[Union[Path, str]] = None,
        log_dir: Optional[Union[Path, str]] = None,
        verbose: Optional[bool] = None,
        auto_approve: Optional[bool] = None,
    ) -> "AppConfig":
        """Initialize AppConfig with optional parameters.

        Priority order:
        1. Explicitly passed parameters (highest)
        2. Default values (dataclass field defaults)
        3. Environment variables (lowest)

        Returns:
            AppConfig instance.
        """
        llm_config = llm if llm is not None else LLMConfig.from_params_or_env(
            provider=provider,
            api_key=api_key,
            api_base=api_base,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
        )
        agent_config = agent if agent is not None else AgentConfig.from_params_or_env(
            max_iterations=max_iterations,
            base_dir=base_dir,
            workspace_dir=workspace_dir,
            skills_dir=skills_dir,
            output_dir=output_dir,
            log_dir=log_dir,
            verbose=verbose,
            auto_approve=auto_approve,
        )
        return cls(llm=llm_config, agent=agent_config)

    def ensure_dirs(self) -> None:
        """Create all required directories."""
        for d in [self.agent.workspace_dir, self.agent.skills_dir,
                  self.agent.output_dir, self.agent.log_dir,
                  self.agent.code_dir]:
            d.mkdir(parents=True, exist_ok=True)