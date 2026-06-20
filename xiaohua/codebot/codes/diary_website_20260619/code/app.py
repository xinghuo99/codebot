"""个人日记网站 - Personal Diary Website.

使用 Flask 实现的个人日记 Web 应用。
支持日记的增删改查、Markdown 渲染、搜索、标签分类、数据导出等功能。
"""

import os
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from flask import (
    Flask, render_template, request, redirect, url_for,
    jsonify, flash, session, send_file,
)
import markdown as md_lib

# ─── 初始化 ─────────────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = os.urandom(24)

DATA_DIR: Path = Path(__file__).parent / "data"
DIARY_FILE: Path = DATA_DIR / "diaries.json"
EXPORT_DIR: Path = DATA_DIR / "exports"
DATA_DIR.mkdir(parents=True, exist_ok=True)
EXPORT_DIR.mkdir(parents=True, exist_ok=True)


# ─── 数据模型 ───────────────────────────────────────────────────

class DiaryModel:
    """日记数据模型，管理日记的持久化存储。"""

    def __init__(self) -> None:
        """初始化日记模型。"""
        self.diaries: list[dict[str, Any]] = []
        self._load()

    def _load(self) -> None:
        """从文件加载日记数据。"""
        if DIARY_FILE.exists():
            try:
                with open(DIARY_FILE, "r", encoding="utf-8") as f:
                    self.diaries = json.load(f)
            except (json.JSONDecodeError, OSError):
                self.diaries = []

    def _save(self) -> None:
        """保存日记数据到文件。"""
        with open(DIARY_FILE, "w", encoding="utf-8") as f:
            json.dump(self.diaries, f, ensure_ascii=False, indent=2)

    def get_all(self, tag: Optional[str] = None, keyword: Optional[str] = None,
                sort_by: str = "date_desc") -> list[dict[str, Any]]:
        """获取所有日记，支持按标签和关键字筛选。

        Args:
            tag: 标签筛选。
            keyword: 关键字搜索。
            sort_by: 排序方式。

        Returns:
            筛选后的日记列表。
        """
        result = self.diaries.copy()

        if tag:
            result = [d for d in result if tag in d.get("tags", [])]

        if keyword:
            kw = keyword.lower()
            result = [
                d for d in result
                if kw in d.get("title", "").lower()
                or kw in d.get("content", "").lower()
            ]

        if sort_by == "date_asc":
            result.sort(key=lambda d: d.get("date", ""))
        else:
            result.sort(key=lambda d: d.get("date", ""), reverse=True)

        return result

    def get_by_id(self, diary_id: str) -> Optional[dict[str, Any]]:
        """根据 ID 获取日记。

        Args:
            diary_id: 日记 ID。

        Returns:
            日记字典或 None。
        """
        for d in self.diaries:
            if d.get("id") == diary_id:
                return d
        return None

    def create(self, title: str, content: str, tags: list[str],
               mood: str = "neutral") -> dict[str, Any]:
        """创建新日记。

        Args:
            title: 标题。
            content: 内容。
            tags: 标签列表。
            mood: 心情。

        Returns:
            新创建的日记。
        """
        diary = {
            "id": datetime.now().strftime("%Y%m%d%H%M%S%f"),
            "title": title.strip(),
            "content": content.strip(),
            "tags": [t.strip() for t in tags if t.strip()],
            "mood": mood,
            "date": datetime.now().strftime("%Y-%m-%d"),
            "datetime": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        self.diaries.append(diary)
        self._save()
        return diary

    def update(self, diary_id: str, title: str, content: str,
               tags: list[str], mood: str) -> Optional[dict[str, Any]]:
        """更新日记。

        Args:
            diary_id: 日记 ID。
            title: 新标题。
            content: 新内容。
            tags: 新标签。
            mood: 新心情。

        Returns:
            更新后的日记或 None。
        """
        diary = self.get_by_id(diary_id)
        if diary:
            diary["title"] = title.strip()
            diary["content"] = content.strip()
            diary["tags"] = [t.strip() for t in tags if t.strip()]
            diary["mood"] = mood
            diary["updated"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self._save()
        return diary

    def delete(self, diary_id: str) -> bool:
        """删除日记。

        Args:
            diary_id: 日记 ID。

        Returns:
            是否删除成功。
        """
        for i, d in enumerate(self.diaries):
            if d.get("id") == diary_id:
                self.diaries.pop(i)
                self._save()
                return True
        return False

    def get_all_tags(self) -> list[tuple[str, int]]:
        """获取所有标签及其计数。

        Returns:
            (标签, 计数) 列表。
        """
        tag_counts: dict[str, int] = {}
        for d in self.diaries:
            for tag in d.get("tags", []):
                tag_counts[tag] = tag_counts.get(tag, 0) + 1
        return sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)

    def get_stats(self) -> dict[str, Any]:
        """获取日记统计信息。

        Returns:
            统计信息字典。
        """
        total = len(self.diaries)
        moods: dict[str, int] = {}
        for d in self.diaries:
            mood = d.get("mood", "neutral")
            moods[mood] = moods.get(mood, 0) + 1

        total_words = sum(len(d.get("content", "").split()) for d in self.diaries)

        return {
            "total": total,
            "total_words": total_words,
            "moods": moods,
            "tags": len(self.get_all_tags()),
            "this_month": len([
                d for d in self.diaries
                if d.get("date", "").startswith(datetime.now().strftime("%Y-%m"))
            ]),
        }

    def export_json(self) -> str:
        """导出所有日记为 JSON 文件。

        Returns:
            导出文件路径。
        """
        filename = f"diaries_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        filepath = EXPORT_DIR / filename
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(self.diaries, f, ensure_ascii=False, indent=2)
        return str(filepath)

    def export_markdown(self) -> str:
        """导出所有日记为 Markdown 文件。

        Returns:
            导出文件路径。
        """
        filename = f"diaries_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        filepath = EXPORT_DIR / filename
        lines = ["# 我的日记\n"]
        for d in sorted(self.diaries, key=lambda x: x.get("date", ""), reverse=True):
            lines.append(f"## {d['title']}")
            lines.append(f"*日期: {d['date']} | 心情: {d.get('mood', 'neutral')}*")
            lines.append(f"标签: {', '.join(d.get('tags', []))}\n")
            lines.append(d["content"])
            lines.append("\n---\n")
        with open(filepath, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        return str(filepath)


# ─── 全局模型实例 ───────────────────────────────────────────────
model = DiaryModel()


# ─── 模板过滤器 ─────────────────────────────────────────────────

@app.template_filter("markdown")
def markdown_filter(text: str) -> str:
    """将 Markdown 文本转换为 HTML。

    Args:
        text: Markdown 文本。

    Returns:
        HTML 字符串。
    """
    return md_lib.markdown(
        text,
        extensions=["fenced_code", "tables", "codehilite", "nl2br"],
    )


@app.template_filter("format_date")
def format_date_filter(date_str: str) -> str:
    """格式化日期显示。

    Args:
        date_str: 日期字符串。

    Returns:
        格式化后的日期。
    """
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        return dt.strftime("%Y年%m月%d日")
    except ValueError:
        return date_str


# ─── 路由 ───────────────────────────────────────────────────────

@app.route("/")
def index() -> str:
    """首页：显示日记列表。"""
    tag = request.args.get("tag", "")
    keyword = request.args.get("q", "")
    sort = request.args.get("sort", "date_desc")

    diaries = model.get_all(
        tag=tag if tag else None,
        keyword=keyword if keyword else None,
        sort_by=sort,
    )
    tags = model.get_all_tags()
    stats = model.get_stats()

    return render_template(
        "index.html",
        diaries=diaries,
        tags=tags,
        stats=stats,
        current_tag=tag,
        current_keyword=keyword,
        current_sort=sort,
    )


@app.route("/diary/<diary_id>")
def view_diary(diary_id: str) -> str:
    """查看单篇日记。

    Args:
        diary_id: 日记 ID。

    Returns:
        渲染的日记页面。
    """
    diary = model.get_by_id(diary_id)
    if not diary:
        flash("日记不存在", "error")
        return redirect(url_for("index"))
    return render_template("view.html", diary=diary)


@app.route("/new", methods=["GET", "POST"])
def new_diary() -> str:
    """新建日记页面。"""
    if request.method == "POST":
        title = request.form.get("title", "")
        content = request.form.get("content", "")
        tags_str = request.form.get("tags", "")
        mood = request.form.get("mood", "neutral")

        if not title or not content:
            flash("标题和内容不能为空", "error")
            return render_template("edit.html", diary=None)

        tags = [t.strip() for t in tags_str.split(",") if t.strip()]
        diary = model.create(title, content, tags, mood)
        flash("日记已保存", "success")
        return redirect(url_for("view_diary", diary_id=diary["id"]))

    return render_template("edit.html", diary=None)


@app.route("/edit/<diary_id>", methods=["GET", "POST"])
def edit_diary(diary_id: str) -> str:
    """编辑日记页面。

    Args:
        diary_id: 日记 ID。

    Returns:
        渲染的编辑页面。
    """
    diary = model.get_by_id(diary_id)
    if not diary:
        flash("日记不存在", "error")
        return redirect(url_for("index"))

    if request.method == "POST":
        title = request.form.get("title", "")
        content = request.form.get("content", "")
        tags_str = request.form.get("tags", "")
        mood = request.form.get("mood", "neutral")

        if not title or not content:
            flash("标题和内容不能为空", "error")
            return render_template("edit.html", diary=diary)

        tags = [t.strip() for t in tags_str.split(",") if t.strip()]
        model.update(diary_id, title, content, tags, mood)
        flash("日记已更新", "success")
        return redirect(url_for("view_diary", diary_id=diary_id))

    return render_template("edit.html", diary=diary)


@app.route("/delete/<diary_id>", methods=["POST"])
def delete_diary(diary_id: str) -> str:
    """删除日记。

    Args:
        diary_id: 日记 ID。

    Returns:
        重定向到首页。
    """
    if model.delete(diary_id):
        flash("日记已删除", "success")
    else:
        flash("删除失败", "error")
    return redirect(url_for("index"))


@app.route("/export/json")
def export_json() -> str:
    """导出日记为 JSON 格式。"""
    filepath = model.export_json()
    return send_file(filepath, as_attachment=True, download_name=Path(filepath).name)


@app.route("/export/markdown")
def export_markdown() -> str:
    """导出日记为 Markdown 格式。"""
    filepath = model.export_markdown()
    return send_file(filepath, as_attachment=True, download_name=Path(filepath).name)


@app.route("/api/diaries")
def api_diaries() -> str:
    """API：获取日记列表。"""
    diaries = model.get_all()
    return jsonify({"success": True, "data": diaries, "total": len(diaries)})


@app.route("/api/stats")
def api_stats() -> str:
    """API：获取统计信息。"""
    return jsonify({"success": True, "data": model.get_stats()})


# ─── 错误处理 ───────────────────────────────────────────────────

@app.errorhandler(404)
def not_found(e: Exception) -> tuple[str, int]:
    """404 错误处理。"""
    return render_template("404.html"), 404


@app.errorhandler(500)
def server_error(e: Exception) -> tuple[str, int]:
    """500 错误处理。"""
    return render_template("500.html"), 500


# ─── 入口 ───────────────────────────────────────────────────────

def main() -> None:
    """启动日记网站。"""
    print("=" * 60)
    print("  个人日记网站 - Personal Diary Website")
    print("=" * 60)
    print(f"  数据目录: {DATA_DIR}")
    print(f"  访问地址: http://127.0.0.1:5000")
    print("=" * 60)
    app.run(debug=True, host="127.0.0.1", port=5000)


if __name__ == "__main__":
    main()