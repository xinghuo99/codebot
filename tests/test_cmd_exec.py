"""Tests for command execution tool."""

import os
import sys
from pathlib import Path

from codebot.tools.cmd_exec import CmdExec, TOOL_DEFINITION


class TestCmdExecToolDefinition:
    """Tests for the cmd_exec tool definition."""

    def test_definition_structure(self):
        assert TOOL_DEFINITION["type"] == "function"
        assert TOOL_DEFINITION["function"]["name"] == "cmd_exec"
        assert "command" in TOOL_DEFINITION["function"]["parameters"]["required"]


class TestCmdExec:
    """Tests for CmdExec tool."""

    def test_simple_command(self, temp_workspace):
        cmd = CmdExec(temp_workspace)
        result = cmd.execute("echo hello")
        assert result["success"] is True
        assert "hello" in result["stdout"]

    def test_python_command(self, temp_workspace):
        cmd = CmdExec(temp_workspace)
        result = cmd.execute(f"{sys.executable} -c \"print('test')\"")
        assert result["success"] is True
        assert "test" in result["stdout"]

    def test_failed_command(self, temp_workspace):
        cmd = CmdExec(temp_workspace)
        result = cmd.execute(f"{sys.executable} -c \"import sys; sys.exit(1)\"")
        assert result["success"] is False
        assert result["exit_code"] == 1

    def test_cwd_parameter(self, temp_workspace):
        subdir = temp_workspace / "subdir"
        subdir.mkdir()
        cmd = CmdExec(temp_workspace)
        result = cmd.execute("echo %cd%", cwd=str(subdir))
        assert result["success"] is True

    def test_timeout(self, temp_workspace):
        cmd = CmdExec(temp_workspace)
        # Use a command that will timeout
        result = cmd.execute(
            f"{sys.executable} -c \"import time; time.sleep(5)\"",
            timeout=1,
        )
        assert result["success"] is False
        assert "timed out" in result["stderr"].lower()

    def test_elapsed_time(self, temp_workspace):
        cmd = CmdExec(temp_workspace)
        result = cmd.execute("echo fast")
        assert result["elapsed"] >= 0
        assert result["elapsed"] < 5  # Should be very fast

    def test_environment_variables(self, temp_workspace):
        cmd = CmdExec(temp_workspace)
        result = cmd.execute(
            f"{sys.executable} -c \"import os; print(os.environ.get('TEST_VAR', ''))\"",
            env={"TEST_VAR": "test_value"},
        )
        assert result["success"] is True
        assert "test_value" in result["stdout"]

    def test_working_directory_default(self, temp_workspace):
        cmd = CmdExec(temp_workspace)
        result = cmd.execute("echo %cd%")
        assert result["success"] is True
        assert str(temp_workspace) in result["stdout"] or str(temp_workspace) in result["cwd"]