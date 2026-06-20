"""Tests for the core Agent module."""

import json
from unittest.mock import MagicMock, patch

from codebot.core.agent import Agent, AgentState, AgentStep, ToolRegistry
from codebot.core.config import AppConfig, LLMConfig, AgentConfig


class TestAgentState:
    """Tests for AgentState enum."""

    def test_values(self):
        assert AgentState.IDLE.value == "idle"
        assert AgentState.THINKING.value == "thinking"
        assert AgentState.ACTING.value == "acting"
        assert AgentState.DONE.value == "done"
        assert AgentState.ERROR.value == "error"


class TestAgentStep:
    """Tests for AgentStep dataclass."""

    def test_default_values(self):
        step = AgentStep(step_num=1)
        assert step.step_num == 1
        assert step.thought == ""
        assert step.action == ""
        assert step.action_input is None
        assert step.observation == ""
        assert step.state == AgentState.IDLE

    def test_full_step(self):
        step = AgentStep(
            step_num=1,
            thought="Need to read file",
            action="file_ops",
            action_input={"operation": "read", "path": "test.py"},
            observation="file content",
            state=AgentState.ACTING,
        )
        assert step.action == "file_ops"
        assert step.action_input["operation"] == "read"


class TestToolRegistry:
    """Tests for ToolRegistry."""

    def test_register_default_tools(self, temp_workspace):
        registry = ToolRegistry(temp_workspace)
        assert "file_ops" in registry.names
        assert "cmd_exec" in registry.names
        assert "pkg_mgr" in registry.names
        assert "git_ops" in registry.names
        assert len(registry.definitions) == 4

    def test_execute_file_ops(self, temp_workspace):
        registry = ToolRegistry(temp_workspace)
        result = registry.execute("file_ops", operation="write", path="test.txt", content="hello")
        parsed = json.loads(result)
        assert parsed["success"] is True

    def test_execute_unknown_tool(self, temp_workspace):
        registry = ToolRegistry(temp_workspace)
        result = registry.execute("unknown_tool")
        parsed = json.loads(result)
        assert parsed["success"] is False
        assert "Unknown tool" in parsed["error"]

    def test_custom_tool(self, temp_workspace):
        registry = ToolRegistry(temp_workspace)

        def custom_handler(x: int = 0) -> dict:
            return {"result": x * 2}

        registry.register(
            "custom",
            custom_handler,
            {
                "type": "function",
                "function": {
                    "name": "custom",
                    "description": "Custom tool",
                    "parameters": {
                        "type": "object",
                        "properties": {"x": {"type": "integer"}},
                    },
                },
            },
        )

        assert "custom" in registry.names
        result = registry.execute("custom", x=5)
        parsed = json.loads(result)
        assert parsed["result"] == 10


class TestAgent:
    """Tests for the core Agent."""

    def test_initialization(self, app_config):
        agent = Agent(app_config)
        assert agent.state == AgentState.IDLE
        assert agent.memory.message_count >= 1  # System prompt
        assert len(agent.tools.names) == 4

    def test_add_context(self, app_config):
        agent = Agent(app_config)
        initial_count = agent.memory.message_count
        agent.add_context("Additional context")
        assert agent.memory.message_count == initial_count + 1

    def test_reset(self, app_config):
        agent = Agent(app_config)
        agent.memory.add_user("Hello")
        agent.steps.append(AgentStep(step_num=1))
        agent.state = AgentState.ACTING

        agent.reset()
        assert agent.state == AgentState.IDLE
        assert len(agent.steps) == 0
        # Should have system prompt restored
        assert agent.memory.message_count == 1

    def test_get_summary(self, app_config):
        agent = Agent(app_config)
        summary = agent.get_summary()
        assert summary["state"] == "idle"
        assert summary["steps"] == 0
        assert "tool_calls" in summary

    @patch("codebot.core.agent.LLMClient")
    def test_run_with_mock_llm(self, mock_llm_class, app_config):
        """Test agent run with mocked LLM responses."""
        mock_client = MagicMock()
        mock_llm_class.return_value = mock_client

        # Simulate a simple stop response
        mock_client.chat.return_value = {
            "role": "assistant",
            "content": "Task completed successfully!",
            "finish_reason": "stop",
            "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
        }

        agent = Agent(app_config)
        result = agent.run("Do something")

        assert result["success"] is True
        assert "Task completed" in result["output"]
        assert result["steps"] == 1

    @patch("codebot.core.agent.LLMClient")
    def test_run_with_tool_calls(self, mock_llm_class, app_config):
        """Test agent run with tool calls."""
        mock_client = MagicMock()
        mock_llm_class.return_value = mock_client

        # First response: tool call
        # Second response: final answer
        mock_client.chat.side_effect = [
            {
                "role": "assistant",
                "content": None,
                "finish_reason": "tool_calls",
                "tool_calls": [
                    {
                        "id": "call_001",
                        "name": "file_ops",
                        "arguments": {"operation": "write", "path": "test.txt", "content": "hello"},
                    }
                ],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
            },
            {
                "role": "assistant",
                "content": "File created successfully.",
                "finish_reason": "stop",
                "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
            },
        ]

        agent = Agent(app_config)
        result = agent.run("Create a file")

        assert result["success"] is True
        assert result["steps"] >= 1  # At least one step with tool call

    @patch("codebot.core.agent.LLMClient")
    def test_run_max_iterations(self, mock_llm_class, app_config):
        """Test that agent stops after max iterations."""
        app_config.agent.max_iterations = 3
        mock_client = MagicMock()
        mock_llm_class.return_value = mock_client

        # Always return tool calls to force iteration
        mock_client.chat.return_value = {
            "role": "assistant",
            "content": None,
            "finish_reason": "tool_calls",
            "tool_calls": [
                {
                    "id": "call_001",
                    "name": "file_ops",
                    "arguments": {"operation": "exists", "path": "test.txt"},
                }
            ],
            "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
        }

        agent = Agent(app_config)
        result = agent.run("Loop forever")

        assert result["success"] is False
        assert "Max iterations" in result["output"]