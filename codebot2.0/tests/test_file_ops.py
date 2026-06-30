"""Tests for file operations tool."""

import json
from pathlib import Path

from codebot.tools.file_ops import FileOps, TOOL_DEFINITION


class TestFileOpsToolDefinition:
    """Tests for the file_ops tool definition."""

    def test_definition_structure(self):
        assert TOOL_DEFINITION["type"] == "function"
        assert TOOL_DEFINITION["function"]["name"] == "file_ops"
        assert "parameters" in TOOL_DEFINITION["function"]
        assert "operation" in TOOL_DEFINITION["function"]["parameters"]["required"]


class TestFileOps:
    """Tests for FileOps tool."""

    def test_write_and_read(self, temp_workspace):
        ops = FileOps(temp_workspace)
        content = "Hello, World!"

        write_result = ops.execute("write", "test.txt", content=content)
        assert write_result["success"] is True
        assert (temp_workspace / "test.txt").exists()

        read_result = ops.execute("read", "test.txt")
        assert read_result["success"] is True
        assert read_result["content"] == content
        assert read_result["lines"] == 1

    def test_read_nonexistent(self, temp_workspace):
        ops = FileOps(temp_workspace)
        result = ops.execute("read", "nonexistent.txt")
        assert result["success"] is False

    def test_read_directory(self, temp_workspace):
        ops = FileOps(temp_workspace)
        result = ops.execute("read", ".")
        assert result["success"] is False

    def test_write_nested_path(self, temp_workspace):
        ops = FileOps(temp_workspace)
        result = ops.execute("write", "sub/deep/nested.txt", content="nested")
        assert result["success"] is True
        assert (temp_workspace / "sub" / "deep" / "nested.txt").exists()

    def test_list_directory(self, temp_workspace):
        ops = FileOps(temp_workspace)
        ops.execute("write", "a.txt", content="a")
        ops.execute("write", "b.txt", content="b")
        (temp_workspace / "subdir").mkdir()

        result = ops.execute("list", ".")
        assert result["success"] is True
        assert result["count"] == 3
        item_names = [i["name"] for i in result["items"]]
        assert "a.txt" in item_names
        assert "b.txt" in item_names
        assert "subdir" in item_names

    def test_exists(self, temp_workspace):
        ops = FileOps(temp_workspace)
        ops.execute("write", "exists.txt", content="yes")

        result = ops.execute("exists", "exists.txt")
        assert result["success"] is True
        assert result["exists"] is True
        assert result["is_file"] is True

        result = ops.execute("exists", "missing.txt")
        assert result["exists"] is False

    def test_delete(self, temp_workspace):
        ops = FileOps(temp_workspace)
        ops.execute("write", "del.txt", content="delete me")
        assert (temp_workspace / "del.txt").exists()

        result = ops.execute("delete", "del.txt")
        assert result["success"] is True
        assert not (temp_workspace / "del.txt").exists()

    def test_delete_nonexistent(self, temp_workspace):
        ops = FileOps(temp_workspace)
        result = ops.execute("delete", "no-file.txt")
        assert result["success"] is False

    def test_copy_file(self, temp_workspace):
        ops = FileOps(temp_workspace)
        ops.execute("write", "source.txt", content="copy me")

        result = ops.execute("copy", "source.txt", dest="dest.txt")
        assert result["success"] is True
        assert (temp_workspace / "dest.txt").exists()
        assert (temp_workspace / "dest.txt").read_text() == "copy me"

    def test_copy_directory(self, temp_workspace):
        ops = FileOps(temp_workspace)
        (temp_workspace / "srcdir").mkdir()
        (temp_workspace / "srcdir" / "file.txt").write_text("content")

        result = ops.execute("copy", "srcdir", dest="dstdir")
        assert result["success"] is True
        assert (temp_workspace / "dstdir" / "file.txt").exists()

    def test_move(self, temp_workspace):
        ops = FileOps(temp_workspace)
        ops.execute("write", "move_me.txt", content="moving")

        result = ops.execute("move", "move_me.txt", dest="moved.txt")
        assert result["success"] is True
        assert not (temp_workspace / "move_me.txt").exists()
        assert (temp_workspace / "moved.txt").exists()

    def test_mkdir(self, temp_workspace):
        ops = FileOps(temp_workspace)
        result = ops.execute("mkdir", "newdir/subdir")
        assert result["success"] is True
        assert (temp_workspace / "newdir" / "subdir").exists()

    def test_unknown_operation(self, temp_workspace):
        ops = FileOps(temp_workspace)
        result = ops.execute("unknown", "test.txt")
        assert result["success"] is False

    def test_absolute_path(self, temp_workspace, tmp_path):
        ops = FileOps(temp_workspace)
        abs_path = tmp_path / "absolute.txt"
        result = ops.execute("write", str(abs_path), content="absolute")
        assert result["success"] is True
        assert abs_path.exists()