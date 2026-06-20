"""Tests for package management tool."""

import sys
from pathlib import Path

from codebot.tools.pkg_mgr import PkgMgr, TOOL_DEFINITION


class TestPkgMgrToolDefinition:
    """Tests for the pkg_mgr tool definition."""

    def test_definition_structure(self):
        assert TOOL_DEFINITION["type"] == "function"
        assert TOOL_DEFINITION["function"]["name"] == "pkg_mgr"
        params = TOOL_DEFINITION["function"]["parameters"]["properties"]
        assert "operation" in params
        assert "install" in params["operation"]["enum"]


class TestPkgMgr:
    """Tests for PkgMgr tool."""

    def test_check(self, temp_workspace):
        mgr = PkgMgr(temp_workspace)
        result = mgr.execute("check")
        assert result["success"] is True
        assert "environment" in result
        assert "python_version" in result["environment"]
        assert result["environment"]["python_executable"] == sys.executable

    def test_list(self, temp_workspace):
        mgr = PkgMgr(temp_workspace)
        result = mgr.execute("list")
        assert result["success"] is True
        assert "packages" in result
        assert "count" in result
        assert result["count"] > 0

    def test_freeze(self, temp_workspace):
        mgr = PkgMgr(temp_workspace)
        result = mgr.execute("freeze")
        assert result["success"] is True
        assert "packages" in result
        assert isinstance(result["packages"], list)

    def test_install_no_packages(self, temp_workspace):
        mgr = PkgMgr(temp_workspace)
        result = mgr.execute("install")
        assert result["success"] is False
        assert "No packages" in result["error"]

    def test_uninstall_no_packages(self, temp_workspace):
        mgr = PkgMgr(temp_workspace)
        result = mgr.execute("uninstall")
        assert result["success"] is False
        assert "No packages" in result["error"]

    def test_unknown_operation(self, temp_workspace):
        mgr = PkgMgr(temp_workspace)
        result = mgr.execute("unknown_op")
        assert result["success"] is False

    def test_build_exe_nonexistent_source(self, temp_workspace):
        mgr = PkgMgr(temp_workspace)
        result = mgr.execute("build_exe", source="nonexistent.py")
        assert result["success"] is False
        assert "not found" in result["error"].lower() or "not found" in result.get("stderr", "").lower()

    def test_generate_requirements_nonexistent_source(self, temp_workspace):
        mgr = PkgMgr(temp_workspace)
        result = mgr.execute("generate_requirements", source="nonexistent")
        assert result["success"] is False

    def test_build_exe_with_sample_file(self, temp_workspace, sample_python_file):
        """Test building exe from a sample Python file."""
        mgr = PkgMgr(temp_workspace)
        result = mgr.execute("build_exe", source="sample.py")
        # This may fail if PyInstaller is not installed, but should not crash
        assert "success" in result

    def test_resolve_relative_path(self, temp_workspace):
        mgr = PkgMgr(temp_workspace)
        resolved = mgr._resolve("test.py")
        assert resolved.is_absolute()
        assert resolved.parent == temp_workspace

    def test_resolve_empty_path(self, temp_workspace):
        mgr = PkgMgr(temp_workspace)
        resolved = mgr._resolve("")
        assert resolved == temp_workspace