"""Utility helper functions."""

import hashlib
import json
import re
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Optional


def generate_id(prefix: str = "") -> str:
    """Generate a unique ID with optional prefix."""
    uid = uuid.uuid4().hex[:12]
    return f"{prefix}_{uid}" if prefix else uid


def timestamp() -> str:
    """Return ISO format timestamp."""
    return datetime.now().isoformat(timespec="seconds")


def file_hash(filepath: Path) -> str:
    """Compute SHA256 hash of a file."""
    sha256 = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def safe_json_loads(text: str) -> Any:
    """Safely parse JSON, extracting from markdown code blocks if present."""
    text = text.strip()

    # Extract from markdown code block
    code_block_pattern = r"```(?:json)?\s*\n?(.*?)\n?```"
    match = re.search(code_block_pattern, text, re.DOTALL)
    if match:
        text = match.group(1).strip()

    return json.loads(text)


def safe_json_dumps(obj: Any, **kwargs) -> str:
    """Safely serialize to JSON string."""
    return json.dumps(obj, ensure_ascii=False, indent=2, **kwargs)


def extract_code_blocks(text: str, language: str = "python") -> list[str]:
    """Extract code blocks of a specific language from markdown text."""
    pattern = rf"```{language}\s*\n(.*?)\n```"
    return re.findall(pattern, text, re.DOTALL)


def truncate(text: str, max_length: int = 2000) -> str:
    """Truncate text to max_length with ellipsis."""
    if len(text) <= max_length:
        return text
    return text[:max_length] + "...[truncated]"


def ensure_dir(path: Path) -> Path:
    """Ensure directory exists and return it."""
    path.mkdir(parents=True, exist_ok=True)
    return path


def generate_project_name(description: str, prefix: str = "proj") -> str:
    """Generate a short, meaningful project name from description and timestamp.

    Example: "创建一个Flask REST API" -> "flask_rest_api_20260619_143022"
    """
    import re as _re

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Extract English words and Chinese-transliterated terms
    english_words = _re.findall(r"[a-zA-Z0-9]+", description)
    if english_words:
        name = "_".join(w.lower() for w in english_words[:5])
    else:
        # Fallback: use prefix with timestamp
        name = prefix

    # Clean and truncate
    name = _re.sub(r"[^a-zA-Z0-9_]", "", name)
    name = name.strip("_")[:50]

    return f"{name}_{ts}" if name else f"{prefix}_{ts}"


def retry(max_attempts: int = 3, delay: float = 1.0):
    """Decorator for retrying a function on exception."""

    def decorator(func):
        def wrapper(*args, **kwargs):
            last_exc = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exc = e
                    if attempt < max_attempts:
                        time.sleep(delay * attempt)
            raise last_exc  # type: ignore

        return wrapper

    return decorator