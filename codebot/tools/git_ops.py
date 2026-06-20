"""Git operations tool for the Agent."""

import subprocess
from pathlib import Path
from typing import Any

from codebot.utils.logger import get_logger

logger = get_logger()

TOOL_DEFINITION = {
    "type": "function",
    "function": {
        "name": "git_ops",
        "description": (
            "Perform Git operations: status, diff, log, branch, add, commit, pull, push. "
            "Use this for version control tasks."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "operation": {
                    "type": "string",
                    "enum": ["status", "diff", "log", "branch", "add", "commit", "pull", "push", "init", "clone"],
                    "description": "Git operation to perform",
                },
                "path": {
                    "type": "string",
                    "description": "Repository path (default: workspace)",
                },
                "files": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Files to add (for 'add' operation)",
                },
                "message": {
                    "type": "string",
                    "description": "Commit message (for 'commit' operation)",
                },
                "url": {
                    "type": "string",
                    "description": "Remote URL (for 'clone' operation)",
                },
                "limit": {
                    "type": "integer",
                    "description": "Max entries for log (default: 10)",
                },
            },
            "required": ["operation"],
        },
    },
}


class GitOps:
    """Git operations tool."""

    def __init__(self, workspace: Path):
        self.workspace = workspace.resolve()

    def execute(self, operation: str, **kwargs) -> dict[str, Any]:
        """Execute a git operation."""
        logger.debug(f"GitOps: {operation}")

        handlers = {
            "status": self._status,
            "diff": self._diff,
            "log": self._log,
            "branch": self._branch,
            "add": self._add,
            "commit": self._commit,
            "pull": self._pull,
            "push": self._push,
            "init": self._init,
            "clone": self._clone,
        }

        handler = handlers.get(operation)
        if not handler:
            return {"success": False, "error": f"Unknown operation: {operation}"}

        try:
            return handler(**kwargs)
        except Exception as e:
            logger.error(f"GitOps error: {e}")
            return {"success": False, "error": str(e)}

    def _run_git(self, args: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["git"] + args,
            capture_output=True, text=True, timeout=120,
            cwd=str(cwd or self.workspace),
        )

    def _status(self, path: str = "", **kwargs) -> dict:
        repo = self._repo_path(path)
        result = self._run_git(["status", "--short"], repo)
        files = [f.strip() for f in result.stdout.split("\n") if f.strip()]
        return {
            "success": result.returncode == 0,
            "files": files,
            "count": len(files),
            "branch": self._current_branch(repo),
        }

    def _diff(self, path: str = "", **kwargs) -> dict:
        repo = self._repo_path(path)
        result = self._run_git(["diff", "--stat"], repo)
        return {"success": True, "diff": result.stdout[-3000:]}

    def _log(self, path: str = "", limit: int = 10, **kwargs) -> dict:
        repo = self._repo_path(path)
        result = self._run_git(
            ["log", f"-{limit}", "--oneline", "--decorate"], repo
        )
        entries = [e.strip() for e in result.stdout.split("\n") if e.strip()]
        return {"success": True, "commits": entries, "count": len(entries)}

    def _branch(self, path: str = "", **kwargs) -> dict:
        repo = self._repo_path(path)
        result = self._run_git(["branch", "-a"], repo)
        branches = [b.strip() for b in result.stdout.split("\n") if b.strip()]
        return {"success": True, "branches": branches, "current": self._current_branch(repo)}

    def _add(self, files: list[str] | None = None, path: str = "", **kwargs) -> dict:
        repo = self._repo_path(path)
        args = ["add"]
        if files:
            args.extend(files)
        else:
            args.append(".")
        result = self._run_git(args, repo)
        return {"success": result.returncode == 0, "stderr": result.stderr}

    def _commit(self, message: str = "", path: str = "", **kwargs) -> dict:
        if not message:
            return {"success": False, "error": "Commit message required"}
        repo = self._repo_path(path)
        result = self._run_git(["commit", "-m", message], repo)
        return {"success": result.returncode == 0, "stdout": result.stdout, "stderr": result.stderr}

    def _pull(self, path: str = "", **kwargs) -> dict:
        repo = self._repo_path(path)
        result = self._run_git(["pull"], repo)
        return {"success": result.returncode == 0, "stdout": result.stdout, "stderr": result.stderr}

    def _push(self, path: str = "", **kwargs) -> dict:
        repo = self._repo_path(path)
        result = self._run_git(["push"], repo)
        return {"success": result.returncode == 0, "stdout": result.stdout, "stderr": result.stderr}

    def _init(self, path: str = "", **kwargs) -> dict:
        repo = self._repo_path(path)
        result = self._run_git(["init"], repo)
        return {"success": result.returncode == 0, "stdout": result.stdout}

    def _clone(self, url: str = "", path: str = "", **kwargs) -> dict:
        if not url:
            return {"success": False, "error": "Clone URL required"}
        target = self._repo_path(path) if path else self.workspace
        result = subprocess.run(
            ["git", "clone", url, str(target)],
            capture_output=True, text=True, timeout=300,
            cwd=str(self.workspace),
        )
        return {"success": result.returncode == 0, "stdout": result.stdout, "stderr": result.stderr}

    def _repo_path(self, path: str) -> Path:
        if path:
            p = Path(path)
            return p if p.is_absolute() else self.workspace / p
        return self.workspace

    def _current_branch(self, repo: Path) -> str:
        result = self._run_git(["branch", "--show-current"], repo)
        return result.stdout.strip()