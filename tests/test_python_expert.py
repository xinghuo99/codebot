"""Tests for the Python Expert module."""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

from codebot.expert.python_expert import PythonExpert
from codebot.core.config import AppConfig, LLMConfig, AgentConfig


class TestPythonExpert:
    """Tests for PythonExpert."""

    def test_initialization(self, app_config):
        expert = PythonExpert(app_config)
        assert expert.workspace == app_config.agent.workspace_dir
        assert expert.agent is not None

    @patch("codebot.core.agent.LLMClient")
    def test_generate_code(self, mock_llm_class, app_config):
        """Test code generation with mocked LLM."""
        mock_client = MagicMock()
        mock_llm_class.return_value = mock_client

        # Simulate LLM creating a file and then stopping
        mock_client.chat.side_effect = [
            {
                "role": "assistant",
                "content": None,
                "finish_reason": "tool_calls",
                "tool_calls": [
                    {
                        "id": "call_001",
                        "name": "file_ops",
                        "arguments": {
                            "operation": "write",
                            "path": "hello.py",
                            "content": '"""Hello World."""\n\nprint("Hello, World!")',
                        },
                    }
                ],
                "usage": {"prompt_tokens": 50, "completion_tokens": 30, "total_tokens": 80},
            },
            {
                "role": "assistant",
                "content": "程序已生成：hello.py",
                "finish_reason": "stop",
                "usage": {"prompt_tokens": 20, "completion_tokens": 10, "total_tokens": 30},
            },
        ]

        expert = PythonExpert(app_config)
        result = expert.generate_code("创建一个Hello World程序")

        assert result["success"] is True
        assert len(result["files"]) >= 1

    @patch("codebot.core.agent.LLMClient")
    def test_debug_code(self, mock_llm_class, app_config):
        """Test code debugging with mocked LLM."""
        mock_client = MagicMock()
        mock_llm_class.return_value = mock_client

        mock_client.chat.return_value = {
            "role": "assistant",
            "content": "已修复所有错误。",
            "finish_reason": "stop",
            "usage": {"prompt_tokens": 30, "completion_tokens": 15, "total_tokens": 45},
        }

        expert = PythonExpert(app_config)
        result = expert.debug_code("test.py", "ZeroDivisionError")

        assert result["success"] is True
        assert result["source"] == "test.py"

    @patch("codebot.core.agent.LLMClient")
    def test_optimize_code(self, mock_llm_class, app_config):
        """Test code optimization with mocked LLM."""
        mock_client = MagicMock()
        mock_llm_class.return_value = mock_client

        mock_client.chat.return_value = {
            "role": "assistant",
            "content": "已优化代码性能。",
            "finish_reason": "stop",
            "usage": {"prompt_tokens": 30, "completion_tokens": 15, "total_tokens": 45},
        }

        expert = PythonExpert(app_config)
        result = expert.optimize_code("test.py", "性能优化")

        assert result["success"] is True

    @patch("codebot.core.agent.LLMClient")
    def test_generate_tests(self, mock_llm_class, app_config):
        """Test test generation with mocked LLM."""
        mock_client = MagicMock()
        mock_llm_class.return_value = mock_client

        mock_client.chat.return_value = {
            "role": "assistant",
            "content": "测试用例已生成。",
            "finish_reason": "stop",
            "usage": {"prompt_tokens": 30, "completion_tokens": 15, "total_tokens": 45},
        }

        expert = PythonExpert(app_config)
        result = expert.generate_tests("test.py")

        assert result["success"] is True

    @patch("codebot.core.agent.LLMClient")
    def test_package_code(self, mock_llm_class, app_config):
        """Test code packaging with mocked LLM."""
        mock_client = MagicMock()
        mock_llm_class.return_value = mock_client

        mock_client.chat.return_value = {
            "role": "assistant",
            "content": "打包完成。",
            "finish_reason": "stop",
            "usage": {"prompt_tokens": 30, "completion_tokens": 15, "total_tokens": 45},
        }

        expert = PythonExpert(app_config)
        result = expert.package_code("test.py")

        assert result["success"] is True

    def test_find_main_file(self, app_config):
        expert = PythonExpert(app_config)
        files = ["utils.py", "main.py", "config.py"]
        assert expert._find_main_file(files) == "main.py"

        files = ["script.py", "helper.py"]
        assert expert._find_main_file(files) == "script.py"

        assert expert._find_main_file([]) is None

    def test_find_generated_files(self, app_config):
        """Test finding recently generated files."""
        expert = PythonExpert(app_config)
        # Create a test file in workspace
        (expert.workspace / "test_gen.py").write_text("# test")
        files = expert._find_generated_files()
        assert "test_gen.py" in files

    def test_find_test_files(self, app_config):
        """Test finding test files."""
        expert = PythonExpert(app_config)
        (expert.workspace / "test_sample.py").write_text("# test")
        files = expert._find_test_files()
        assert "test_sample.py" in files