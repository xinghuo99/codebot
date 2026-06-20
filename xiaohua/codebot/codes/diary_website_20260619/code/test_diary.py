"""个人日记网站测试用例。"""

import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Mock flask and markdown before importing app
_flask_mock = MagicMock()
_flask_mock.Flask = MagicMock()
_flask_mock.render_template = MagicMock(return_value="")
_flask_mock.request = MagicMock()
_flask_mock.redirect = MagicMock()
_flask_mock.url_for = MagicMock(return_value="/")
_flask_mock.flash = MagicMock()
_flask_mock.jsonify = MagicMock(return_value="{}")
_flask_mock.send_file = MagicMock()
sys.modules["flask"] = _flask_mock
sys.modules["markdown"] = MagicMock()

from app import DiaryModel


class TestDiaryModel:
    """日记模型测试。"""

    def test_initialization(self) -> None:
        """测试模型初始化。"""
        with patch("app.DATA_DIR", Path("/tmp/test_data")), \
             patch("app.DIARY_FILE", Path("/tmp/test_data/diaries.json")):
            model = DiaryModel()
            assert model.diaries == []

    def test_create_diary(self, tmp_path: Path) -> None:
        """测试创建日记。"""
        import app
        data_dir = tmp_path / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        app.DATA_DIR = data_dir
        app.DIARY_FILE = data_dir / "diaries.json"

        model = DiaryModel()
        diary = model.create(
            title="测试日记",
            content="这是测试内容",
            tags=["测试", "python"],
            mood="happy",
        )
        assert diary["title"] == "测试日记"
        assert diary["content"] == "这是测试内容"
        assert "测试" in diary["tags"]
        assert diary["mood"] == "happy"
        assert "id" in diary

    def test_get_all(self, tmp_path: Path) -> None:
        """测试获取所有日记。"""
        import app
        data_dir = tmp_path / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        app.DATA_DIR = data_dir
        app.DIARY_FILE = data_dir / "diaries.json"

        model = DiaryModel()
        model.create("日记1", "内容1", ["tag1"], "happy")
        model.create("日记2", "内容2", ["tag2"], "sad")

        diaries = model.get_all()
        assert len(diaries) == 2

    def test_get_by_id(self, tmp_path: Path) -> None:
        """测试按 ID 获取日记。"""
        import app
        data_dir = tmp_path / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        app.DATA_DIR = data_dir
        app.DIARY_FILE = data_dir / "diaries.json"

        model = DiaryModel()
        diary = model.create("测试", "内容", [], "neutral")
        found = model.get_by_id(diary["id"])
        assert found is not None
        assert found["title"] == "测试"

    def test_get_by_id_not_found(self, tmp_path: Path) -> None:
        """测试获取不存在的日记。"""
        import app
        data_dir = tmp_path / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        app.DATA_DIR = data_dir
        app.DIARY_FILE = data_dir / "diaries.json"
        model = DiaryModel()
        found = model.get_by_id("nonexistent")
        assert found is None

    def test_update_diary(self, tmp_path: Path) -> None:
        """测试更新日记。"""
        import app
        data_dir = tmp_path / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        app.DATA_DIR = data_dir
        app.DIARY_FILE = data_dir / "diaries.json"

        model = DiaryModel()
        diary = model.create("标题", "内容", ["tag1"], "happy")
        updated = model.update(diary["id"], "新标题", "新内容", ["tag2"], "sad")
        assert updated is not None
        assert updated["title"] == "新标题"
        assert updated["content"] == "新内容"
        assert updated["mood"] == "sad"

    def test_delete_diary(self, tmp_path: Path) -> None:
        """测试删除日记。"""
        import app
        data_dir = tmp_path / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        app.DATA_DIR = data_dir
        app.DIARY_FILE = data_dir / "diaries.json"

        model = DiaryModel()
        diary = model.create("标题", "内容", [], "neutral")
        assert model.delete(diary["id"]) is True
        assert model.get_by_id(diary["id"]) is None

    def test_delete_nonexistent(self, tmp_path: Path) -> None:
        """测试删除不存在的日记。"""
        import app
        data_dir = tmp_path / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        app.DATA_DIR = data_dir
        app.DIARY_FILE = data_dir / "diaries.json"
        model = DiaryModel()
        assert model.delete("nonexistent") is False

    def test_filter_by_tag(self, tmp_path: Path) -> None:
        """测试按标签筛选。"""
        import app
        data_dir = tmp_path / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        app.DATA_DIR = data_dir
        app.DIARY_FILE = data_dir / "diaries.json"

        model = DiaryModel()
        model.create("日记1", "内容1", ["python"], "neutral")
        model.create("日记2", "内容2", ["java"], "neutral")

        result = model.get_all(tag="python")
        assert len(result) == 1
        assert result[0]["title"] == "日记1"

    def test_filter_by_keyword(self, tmp_path: Path) -> None:
        """测试按关键字搜索。"""
        import app
        data_dir = tmp_path / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        app.DATA_DIR = data_dir
        app.DIARY_FILE = data_dir / "diaries.json"

        model = DiaryModel()
        model.create("学习日记", "今天学习了Python", [], "happy")
        model.create("工作日记", "今天开会了", [], "neutral")

        result = model.get_all(keyword="python")
        assert len(result) == 1

    def test_get_all_tags(self, tmp_path: Path) -> None:
        """测试获取所有标签。"""
        import app
        data_dir = tmp_path / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        app.DATA_DIR = data_dir
        app.DIARY_FILE = data_dir / "diaries.json"

        model = DiaryModel()
        model.create("日记1", "内容", ["python", "coding"], "neutral")
        model.create("日记2", "内容", ["python"], "neutral")

        tags = model.get_all_tags()
        assert ("python", 2) in tags

    def test_get_stats(self, tmp_path: Path) -> None:
        """测试统计信息。"""
        import app
        data_dir = tmp_path / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        app.DATA_DIR = data_dir
        app.DIARY_FILE = data_dir / "diaries.json"

        model = DiaryModel()
        model.create("日记1", "Hello World", [], "happy")
        model.create("日记2", "Goodbye", [], "sad")

        stats = model.get_stats()
        assert stats["total"] == 2
        assert stats["moods"]["happy"] == 1
        assert stats["moods"]["sad"] == 1

    def test_export_json(self, tmp_path: Path) -> None:
        """测试导出 JSON。"""
        import app
        data_dir = tmp_path / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        app.DATA_DIR = data_dir
        app.DIARY_FILE = data_dir / "diaries.json"
        app.EXPORT_DIR = tmp_path / "exports"
        app.EXPORT_DIR.mkdir(parents=True, exist_ok=True)

        model = DiaryModel()
        model.create("日记", "内容", [], "neutral")
        filepath = model.export_json()
        assert Path(filepath).exists()
        assert Path(filepath).suffix == ".json"

    def test_export_markdown(self, tmp_path: Path) -> None:
        """测试导出 Markdown。"""
        import app
        data_dir = tmp_path / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        app.DATA_DIR = data_dir
        app.DIARY_FILE = data_dir / "diaries.json"
        app.EXPORT_DIR = tmp_path / "exports"
        app.EXPORT_DIR.mkdir(parents=True, exist_ok=True)

        model = DiaryModel()
        model.create("日记", "内容", [], "neutral")
        filepath = model.export_markdown()
        assert Path(filepath).exists()
        assert Path(filepath).suffix == ".md"

    def test_persistence(self, tmp_path: Path) -> None:
        """测试数据持久化。"""
        import app
        data_dir = tmp_path / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        app.DATA_DIR = data_dir
        app.DIARY_FILE = data_dir / "diaries.json"

        model1 = DiaryModel()
        model1.create("持久化测试", "内容", [], "neutral")

        # 重新加载
        model2 = DiaryModel()
        diaries = model2.get_all()
        assert len(diaries) == 1
        assert diaries[0]["title"] == "持久化测试"