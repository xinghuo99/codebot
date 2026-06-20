"""Package management tool for the Agent."""

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from codebot.utils.logger import get_logger

logger = get_logger()

TOOL_DEFINITION = {
    "type": "function",
    "function": {
        "name": "pkg_mgr",
        "description": (
            "Manage Python packages: install, uninstall, list, freeze, check. "
            "Also supports PyInstaller for building executables and pipreqs for dependency analysis."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "operation": {
                    "type": "string",
                    "enum": [
                        "install", "uninstall", "list", "freeze",
                        "check", "build_exe", "generate_requirements",
                    ],
                    "description": "Package management operation",
                },
                "packages": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of package names (for install/uninstall)",
                },
                "source": {
                    "type": "string",
                    "description": "Source Python file or directory (for build_exe, generate_requirements)",
                },
                "output_dir": {
                    "type": "string",
                    "description": "Output directory (for build_exe)",
                },
                "upgrade": {
                    "type": "boolean",
                    "description": "Upgrade packages if already installed (default: false)",
                },
            },
            "required": ["operation"],
        },
    },
}


class PkgMgr:
    """Python package management and build tool."""

    def __init__(self, workspace: Path):
        self.workspace = workspace.resolve()

    def execute(self, operation: str, **kwargs) -> dict[str, Any]:
        """Execute a package management operation."""
        logger.debug(f"PkgMgr: {operation}")

        handlers = {
            "install": self._install,
            "uninstall": self._uninstall,
            "list": self._list,
            "freeze": self._freeze,
            "check": self._check,
            "build_exe": self._build_exe,
            "generate_requirements": self._generate_requirements,
        }

        handler = handlers.get(operation)
        if not handler:
            return {"success": False, "error": f"Unknown operation: {operation}"}

        try:
            return handler(**kwargs)
        except Exception as e:
            logger.error(f"PkgMgr error: {e}")
            return {"success": False, "error": str(e)}

    def _install(
        self, packages: list[str] | None = None, upgrade: bool = False, **kwargs
    ) -> dict:
        if not packages:
            return {"success": False, "error": "No packages specified"}
        cmd = [sys.executable, "-m", "pip", "install"]
        if upgrade:
            cmd.append("--upgrade")
        cmd.extend(packages)
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        return {
            "success": result.returncode == 0,
            "stdout": result.stdout[-2000:],
            "stderr": result.stderr[-1000:],
            "packages": packages,
        }

    def _uninstall(self, packages: list[str] | None = None, **kwargs) -> dict:
        if not packages:
            return {"success": False, "error": "No packages specified"}
        cmd = [sys.executable, "-m", "pip", "uninstall", "-y"] + packages
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        return {
            "success": result.returncode == 0,
            "stdout": result.stdout[-2000:],
            "stderr": result.stderr[-1000:],
        }

    def _list(self, **kwargs) -> dict:
        result = subprocess.run(
            [sys.executable, "-m", "pip", "list", "--format=json"],
            capture_output=True, text=True, timeout=60,
        )
        if result.returncode == 0:
            packages = json.loads(result.stdout)
            return {"success": True, "packages": packages, "count": len(packages)}
        return {"success": False, "stderr": result.stderr}

    def _freeze(self, **kwargs) -> dict:
        result = subprocess.run(
            [sys.executable, "-m", "pip", "freeze"],
            capture_output=True, text=True, timeout=60,
        )
        packages = [p.strip() for p in result.stdout.split("\n") if p.strip()]
        return {"success": True, "packages": packages, "count": len(packages)}

    def _check(self, **kwargs) -> dict:
        """Check pip and Python environment status."""
        info = {
            "python_version": sys.version,
            "python_executable": sys.executable,
            "pip_version": "",
        }
        try:
            result = subprocess.run(
                [sys.executable, "-m", "pip", "--version"],
                capture_output=True, text=True, timeout=30,
            )
            info["pip_version"] = result.stdout.strip()
        except Exception:
            pass
        return {"success": True, "environment": info}

    def _build_exe(
        self, source: str = "", output_dir: str = "", **kwargs
    ) -> dict:
        """Build a standalone executable using PyInstaller."""
        source_path = self._resolve(source)
        if not source_path.exists():
            return {"success": False, "error": f"Source not found: {source_path}"}

        output = self._resolve(output_dir) if output_dir else self.workspace / "dist"
        output.mkdir(parents=True, exist_ok=True)

        cmd = [
            sys.executable, "-m", "PyInstaller",
            "--onefile",
            "--clean",
            "--distpath", str(output),
            str(source_path),
        ]

        logger.info(f"Building exe: {' '.join(cmd)}")
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)

        exe_name = source_path.stem + (".exe" if sys.platform == "win32" else "")
        exe_path = output / exe_name

        return {
            "success": result.returncode == 0,
            "stdout": result.stdout[-3000:],
            "stderr": result.stderr[-2000:],
            "exe_path": str(exe_path) if exe_path.exists() else None,
        }

    def _generate_requirements(self, source: str = "", **kwargs) -> dict:
        """Generate requirements.txt from source code imports."""
        source_path = self._resolve(source)
        if not source_path.exists():
            return {"success": False, "error": f"Source not found: {source_path}"}

        req_file = source_path.parent / "requirements.txt"
        try:
            result = subprocess.run(
                [sys.executable, "-m", "pipreqs.pipreqs",
                 str(source_path.parent), "--force", "--savepath", str(req_file)],
                capture_output=True, text=True, timeout=120,
            )
            if req_file.exists():
                reqs = req_file.read_text()
                return {"success": True, "requirements": reqs, "file": str(req_file)}
            return {"success": False, "stderr": result.stderr or "No requirements generated"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _resolve(self, path: str) -> Path:
        if not path:
            return self.workspace
        p = Path(path)
        return p if p.is_absolute() else self.workspace / p