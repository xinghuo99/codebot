"""Pytest configuration and fixtures for CodeBot tests."""

import os
import sys
import tempfile
from pathlib import Path

import pytest

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from codebot.core.config import AppConfig, LLMConfig, AgentConfig


@pytest.fixture
def temp_workspace():
    """Create a temporary workspace directory."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def temp_skills_dir():
    """Create a temporary skills directory."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def app_config(temp_workspace):
    """Create a test application configuration."""
    return AppConfig(
        llm=LLMConfig(
            api_key="test-key",
            model="gpt-4o",
            temperature=0.0,
        ),
        agent=AgentConfig(
            base_dir=temp_workspace / "xiaohua" / "codebot",
            workspace_dir=temp_workspace,
            skills_dir=temp_workspace / "skills",
            output_dir=temp_workspace / "output",
            log_dir=temp_workspace / "logs",
            max_iterations=5,
            verbose=False,
            auto_approve=True,
        ),
    )


@pytest.fixture
def sample_python_file(temp_workspace):
    """Create a sample Python file for testing."""
    content = '''"""Sample module for testing."""

from typing import Optional


def add(a: int, b: int) -> int:
    """Add two integers."""
    return a + b


def divide(a: float, b: float) -> float:
    """Divide a by b.

    Raises:
        ZeroDivisionError: If b is zero.
    """
    if b == 0:
        raise ZeroDivisionError("Cannot divide by zero")
    return a / b


class Calculator:
    """A simple calculator class."""

    def __init__(self, initial: float = 0.0):
        self._value = initial

    @property
    def value(self) -> float:
        return self._value

    def add(self, n: float) -> float:
        self._value += n
        return self._value

    def subtract(self, n: float) -> float:
        self._value -= n
        return self._value

    def multiply(self, n: float) -> float:
        self._value *= n
        return self._value

    def reset(self) -> None:
        self._value = 0.0
'''
    file_path = temp_workspace / "sample.py"
    file_path.write_text(content)
    return file_path


@pytest.fixture
def mock_llm_response():
    """Mock LLM response for testing."""
    return {
        "role": "assistant",
        "content": "This is a test response.",
        "finish_reason": "stop",
        "usage": {
            "prompt_tokens": 100,
            "completion_tokens": 50,
            "total_tokens": 150,
        },
    }