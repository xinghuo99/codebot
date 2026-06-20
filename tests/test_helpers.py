"""Tests for utility helpers."""

import json
from pathlib import Path

from codebot.utils.helpers import (
    generate_id,
    timestamp,
    file_hash,
    safe_json_loads,
    safe_json_dumps,
    extract_code_blocks,
    truncate,
    ensure_dir,
    retry,
)


class TestGenerateId:
    def test_without_prefix(self):
        uid = generate_id()
        assert len(uid) == 12
        assert "_" not in uid

    def test_with_prefix(self):
        uid = generate_id("test")
        assert uid.startswith("test_")
        assert len(uid) == 17  # "test_" + 12 chars

    def test_uniqueness(self):
        ids = {generate_id() for _ in range(100)}
        assert len(ids) == 100


class TestTimestamp:
    def test_format(self):
        ts = timestamp()
        assert "T" in ts
        assert len(ts) == 19  # YYYY-MM-DDTHH:MM:SS


class TestFileHash:
    def test_hash_file(self, tmp_path):
        f = tmp_path / "test.txt"
        f.write_text("hello world")
        h = file_hash(f)
        assert len(h) == 64  # SHA256 hex digest
        assert all(c in "0123456789abcdef" for c in h)


class TestSafeJsonLoads:
    def test_plain_json(self):
        result = safe_json_loads('{"key": "value"}')
        assert result == {"key": "value"}

    def test_markdown_code_block(self):
        text = '```json\n{"key": "value"}\n```'
        result = safe_json_loads(text)
        assert result == {"key": "value"}

    def test_plain_code_block(self):
        text = '```\n{"key": "value"}\n```'
        result = safe_json_loads(text)
        assert result == {"key": "value"}


class TestSafeJsonDumps:
    def test_basic(self):
        result = safe_json_dumps({"key": "value"})
        assert '"key"' in result
        assert '"value"' in result


class TestExtractCodeBlocks:
    def test_python_blocks(self):
        text = """Some text
```python
print("hello")
```
More text
```python
print("world")
```"""
        blocks = extract_code_blocks(text, "python")
        assert len(blocks) == 2
        assert 'print("hello")' in blocks[0]
        assert 'print("world")' in blocks[1]

    def test_no_blocks(self):
        text = "Just plain text"
        blocks = extract_code_blocks(text, "python")
        assert blocks == []

    def test_different_language(self):
        text = "```javascript\nconsole.log('hi')\n```"
        blocks = extract_code_blocks(text, "python")
        assert blocks == []


class TestTruncate:
    def test_short_text(self):
        result = truncate("short", max_length=100)
        assert result == "short"

    def test_long_text(self):
        result = truncate("x" * 100, max_length=50)
        assert len(result) <= 50 + len("...[truncated]")
        assert result.endswith("[truncated]")

    def test_default_max_length(self):
        result = truncate("hi")
        assert result == "hi"


class TestEnsureDir:
    def test_creates_directory(self, tmp_path):
        d = tmp_path / "new" / "nested" / "dir"
        result = ensure_dir(d)
        assert result == d
        assert d.exists()

    def test_existing_directory(self, tmp_path):
        d = tmp_path / "existing"
        d.mkdir()
        result = ensure_dir(d)
        assert result == d
        assert d.exists()


class TestRetry:
    def test_success_first_try(self):
        call_count = [0]

        @retry(max_attempts=3, delay=0.01)
        def succeed():
            call_count[0] += 1
            return "ok"

        result = succeed()
        assert result == "ok"
        assert call_count[0] == 1

    def test_retry_on_failure(self):
        call_count = [0]

        @retry(max_attempts=3, delay=0.01)
        def fail_then_succeed():
            call_count[0] += 1
            if call_count[0] < 3:
                raise ValueError("fail")
            return "ok"

        result = fail_then_succeed()
        assert result == "ok"
        assert call_count[0] == 3

    def test_retry_exhausted(self):
        call_count = [0]

        @retry(max_attempts=3, delay=0.01)
        def always_fail():
            call_count[0] += 1
            raise ValueError("always fail")

        try:
            always_fail()
            assert False, "Should have raised"
        except ValueError:
            assert call_count[0] == 3