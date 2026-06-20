"""File system operations tool for the Agent."""

import os
import shutil
from pathlib import Path
from typing import Any

from codebot.utils.logger import get_logger

logger = get_logger()

TOOL_DEFINITION = {
    "type": "function",
    "function": {
        "name": "file_ops",
        "description": (
            "Perform file system operations: read, write, list, delete, copy, move files and directories. "
            "Use this for all file-related tasks."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "operation": {
                    "type": "string",
                    "enum": ["read", "write", "list", "delete", "copy", "move", "exists", "mkdir"],
                    "description": "The file operation to perform",
                },
                "path": {
                    "type": "string",
                    "description": "The file or directory path",
                },
                "content": {
                    "type": "string",
                    "description": "Content to write (required for 'write' operation)",
                },
                "dest": {
                    "type": "string",
                    "description": "Destination path (required for 'copy' and 'move' operations)",
                },
                "encoding": {
                    "type": "string",
                    "description": "File encoding (default: utf-8)",
                },
            },
            "required": ["operation", "path"],
        },
    },
}


class FileOps:
    """File system operations tool."""

    def __init__(self, workspace: Path):
        self.workspace = workspace.resolve()

    def _resolve(self, path: str) -> Path:
        """Resolve a path, making it relative to workspace if not absolute."""
        p = Path(path)
        if not p.is_absolute():
            p = self.workspace / p
        return p.resolve()

    def execute(self, operation: str, path: str, **kwargs) -> dict[str, Any]:
        """Execute a file operation."""
        resolved = self._resolve(path)
        logger.debug(f"FileOps: {operation} {resolved}")

        handlers = {
            "read": self._read,
            "write": self._write,
            "list": self._list,
            "delete": self._delete,
            "copy": self._copy,
            "move": self._move,
            "exists": self._exists,
            "mkdir": self._mkdir,
        }

        handler = handlers.get(operation)
        if not handler:
            return {"success": False, "error": f"Unknown operation: {operation}"}

        try:
            return handler(resolved, **kwargs)
        except Exception as e:
            logger.error(f"FileOps error: {e}")
            return {"success": False, "error": str(e)}

    def _read(self, path: Path, encoding: str = "utf-8", **kwargs) -> dict:
        if not path.exists():
            return {"success": False, "error": f"File not found: {path}"}
        if path.is_dir():
            return {"success": False, "error": f"Path is a directory: {path}"}
        content = path.read_text(encoding=encoding)
        return {
            "success": True,
            "content": content,
            "path": str(path),
            "size": len(content),
            "lines": content.count("\n") + 1,
        }

    def _write(self, path: Path, content: str = "", encoding: str = "utf-8", **kwargs) -> dict:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding=encoding)
        return {"success": True, "path": str(path), "size": len(content)}

    def _list(self, path: Path, **kwargs) -> dict:
        if not path.exists():
            return {"success": False, "error": f"Path not found: {path}"}
        if not path.is_dir():
            return {"success": False, "error": f"Not a directory: {path}"}

        items = []
        for item in sorted(path.iterdir()):
            items.append(
                {
                    "name": item.name,
                    "type": "dir" if item.is_dir() else "file",
                    "size": item.stat().st_size if item.is_file() else None,
                }
            )
        return {"success": True, "path": str(path), "items": items, "count": len(items)}

    def _delete(self, path: Path, **kwargs) -> dict:
        if not path.exists():
            return {"success": False, "error": f"Path not found: {path}"}
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink()
        return {"success": True, "path": str(path), "deleted": True}

    def _copy(self, path: Path, dest: str, **kwargs) -> dict:
        dest_path = self._resolve(dest)
        if not path.exists():
            return {"success": False, "error": f"Source not found: {path}"}
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        if path.is_dir():
            shutil.copytree(path, dest_path, dirs_exist_ok=True)
        else:
            shutil.copy2(path, dest_path)
        return {"success": True, "source": str(path), "dest": str(dest_path)}

    def _move(self, path: Path, dest: str, **kwargs) -> dict:
        dest_path = self._resolve(dest)
        if not path.exists():
            return {"success": False, "error": f"Source not found: {path}"}
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(path), str(dest_path))
        return {"success": True, "source": str(path), "dest": str(dest_path)}

    def _exists(self, path: Path, **kwargs) -> dict:
        return {
            "success": True,
            "path": str(path),
            "exists": path.exists(),
            "is_file": path.is_file() if path.exists() else False,
            "is_dir": path.is_dir() if path.exists() else False,
        }

    def _mkdir(self, path: Path, **kwargs) -> dict:
        path.mkdir(parents=True, exist_ok=True)
        return {"success": True, "path": str(path), "created": True}