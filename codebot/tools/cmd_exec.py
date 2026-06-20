"""Command execution tool for the Agent."""

import subprocess
import time
from pathlib import Path
from typing import Any

from codebot.utils.logger import get_logger

logger = get_logger()

TOOL_DEFINITION = {
    "type": "function",
    "function": {
        "name": "cmd_exec",
        "description": (
            "Execute shell commands in a subprocess. "
            "Supports pip install, python scripts, system commands, git operations. "
            "Use this for running code, installing packages, and system operations."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "command": {
                    "type": "string",
                    "description": "The shell command to execute",
                },
                "cwd": {
                    "type": "string",
                    "description": "Working directory for the command (optional)",
                },
                "timeout": {
                    "type": "integer",
                    "description": "Timeout in seconds (default: 300)",
                },
                "env": {
                    "type": "object",
                    "description": "Additional environment variables (optional)",
                },
            },
            "required": ["command"],
        },
    },
}


class CmdExec:
    """Command execution tool with timeout and output capture."""

    def __init__(self, workspace: Path):
        self.workspace = workspace.resolve()

    def execute(
        self,
        command: str,
        cwd: str | None = None,
        timeout: int = 300,
        env: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """Execute a shell command."""
        work_dir = Path(cwd) if cwd else self.workspace
        if not work_dir.is_absolute():
            work_dir = self.workspace / work_dir
        work_dir = work_dir.resolve()

        logger.info(f"Executing: {command[:100]}...")
        start_time = time.time()

        try:
            result = subprocess.run(
                command,
                shell=True,
                cwd=str(work_dir),
                capture_output=True,
                text=True,
                timeout=timeout,
                env={**__import__("os").environ, **(env or {})},
            )

            elapsed = time.time() - start_time
            stdout = result.stdout[-5000:] if len(result.stdout) > 5000 else result.stdout
            stderr = result.stderr[-5000:] if len(result.stderr) > 5000 else result.stderr

            return {
                "success": result.returncode == 0,
                "exit_code": result.returncode,
                "stdout": stdout,
                "stderr": stderr,
                "elapsed": round(elapsed, 2),
                "cwd": str(work_dir),
            }
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "exit_code": -1,
                "stdout": "",
                "stderr": f"Command timed out after {timeout}s",
                "elapsed": timeout,
                "cwd": str(work_dir),
            }
        except Exception as e:
            logger.error(f"CmdExec error: {e}")
            return {
                "success": False,
                "exit_code": -1,
                "stdout": "",
                "stderr": str(e),
                "elapsed": time.time() - start_time,
                "cwd": str(work_dir),
            }