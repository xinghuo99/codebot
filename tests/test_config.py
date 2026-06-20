"""Tests for core configuration module."""

import os
from pathlib import Path

from codebot.core.config import AppConfig, LLMConfig, AgentConfig


class TestLLMConfig:
    """Tests for LLMConfig."""

    def test_default_values(self):
        config = LLMConfig()
        assert config.provider == "openai"
        assert config.model == "gpt-4o"
        assert config.temperature == 0.3
        assert config.max_tokens == 8192
        assert config.timeout == 120

    def test_from_env(self, monkeypatch):
        monkeypatch.setenv("CODEBOT_LLM_PROVIDER", "azure")
        monkeypatch.setenv("CODEBOT_API_KEY", "sk-test")
        monkeypatch.setenv("CODEBOT_MODEL", "gpt-4")
        monkeypatch.setenv("CODEBOT_TEMPERATURE", "0.5")

        config = LLMConfig.from_env()
        assert config.provider == "azure"
        assert config.api_key == "sk-test"
        assert config.model == "gpt-4"
        assert config.temperature == 0.5

    def test_from_env_defaults(self, monkeypatch):
        # Ensure env vars are not set
        monkeypatch.delenv("CODEBOT_API_KEY", raising=False)
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        monkeypatch.delenv("CODEBOT_MODEL", raising=False)

        config = LLMConfig.from_env()
        assert config.model == "gpt-4o"


class TestAgentConfig:
    """Tests for AgentConfig."""

    def test_default_values(self):
        config = AgentConfig()
        assert config.max_iterations == 30
        assert config.workspace_dir.name == "workspace"
        assert config.verbose is False
        assert config.auto_approve is False

    def test_code_dir_property(self, temp_workspace):
        config = AgentConfig(base_dir=temp_workspace / "test_base")
        assert config.code_dir == temp_workspace / "test_base" / "codes"

    def test_base_dir_default(self):
        config = AgentConfig()
        assert config.base_dir.name == "codebot"
        assert config.base_dir.parent.name == "xiaohua"

    def test_from_env(self, monkeypatch):
        monkeypatch.setenv("CODEBOT_MAX_ITERATIONS", "50")
        monkeypatch.setenv("CODEBOT_VERBOSE", "true")
        monkeypatch.setenv("CODEBOT_AUTO_APPROVE", "1")

        config = AgentConfig.from_env()
        assert config.max_iterations == 50
        assert config.verbose is True
        assert config.auto_approve is True


class TestAppConfig:
    """Tests for AppConfig."""

    def test_default_creation(self):
        config = AppConfig()
        assert config.llm is not None
        assert config.agent is not None
        assert config.llm.model == "gpt-4o"

    def test_from_env(self, monkeypatch):
        monkeypatch.setenv("CODEBOT_MODEL", "gpt-3.5-turbo")
        monkeypatch.setenv("CODEBOT_MAX_ITERATIONS", "10")

        config = AppConfig.from_env()
        assert config.llm.model == "gpt-3.5-turbo"
        assert config.agent.max_iterations == 10

    def test_ensure_dirs(self, temp_workspace):
        config = AppConfig(
            agent=AgentConfig(
                base_dir=temp_workspace / "base",
                workspace_dir=temp_workspace / "ws",
                skills_dir=temp_workspace / "skills",
                output_dir=temp_workspace / "out",
                log_dir=temp_workspace / "logs",
            )
        )
        config.ensure_dirs()
        assert (temp_workspace / "ws").exists()
        assert (temp_workspace / "skills").exists()
        assert (temp_workspace / "out").exists()
        assert (temp_workspace / "logs").exists()
        assert config.agent.code_dir.exists()