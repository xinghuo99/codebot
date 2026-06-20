"""Word文档批量添加修订记录 Skill。

使用 python-docx 库为 Word 文档批量添加修订记录表。
支持在文档末尾插入修订历史表格，自动记录版本、日期、修订内容等。
"""

import os
from pathlib import Path
from datetime import datetime
from typing import Optional
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT


class WordRevisionProcessor:
    """Word 文档修订记录处理器。"""

    def __init__(self, input_dir: str, output_dir: str) -> None:
        """初始化处理器。

        Args:
            input_dir: 输入文档目录。
            output_dir: 输出文档目录。
        """
        self.input_dir: Path = Path(input_dir)
        self.output_dir: Path = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.results: list[dict] = []

    def add_revision_table(
        self,
        revisions: list[dict],
        title: str = "修订记录",
        page_break: bool = True,
    ) -> list[dict]:
        """为所有 Word 文档添加修订记录表。

        Args:
            revisions: 修订记录列表，每项包含 version/date/author/description。
            title: 表格标题。
            page_break: 是否在表格前插入分页符。

        Returns:
            处理结果列表。
        """
        docx_files = list(self.input_dir.glob("*.docx"))
        if not docx_files:
            docx_files = list(self.input_dir.glob("**/*.docx"))

        self.results = []

        for docx_path in docx_files:
            result = self._process_single(docx_path, revisions, title, page_break)
            self.results.append(result)

        return self.results

    def _process_single(
        self,
        docx_path: Path,
        revisions: list[dict],
        title: str,
        page_break: bool,
    ) -> dict:
        """处理单个文档。

        Args:
            docx_path: 文档路径。
            revisions: 修订记录列表。
            title: 表格标题。
            page_break: 是否插入分页符。

        Returns:
            处理结果字典。
        """
        try:
            doc = Document(str(docx_path))

            # 分页符
            if page_break:
                doc.add_page_break()

            # 标题
            heading = doc.add_heading(title, level=1)
            heading.alignment = WD_ALIGN_PARAGRAPH.CENTER

            # 创建表格
            headers = ["版本", "日期", "修订人", "修订内容"]
            table = doc.add_table(rows=1, cols=len(headers))
            table.style = "Table Grid"
            table.alignment = WD_TABLE_ALIGNMENT.CENTER

            # 设置表头
            header_cells = table.rows[0].cells
            for i, header_text in enumerate(headers):
                cell = header_cells[i]
                cell.text = header_text
                for paragraph in cell.paragraphs:
                    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    for run in paragraph.runs:
                        run.bold = True
                        run.font.size = Pt(10)
                        run.font.name = "微软雅黑"
                # 表头背景色
                from docx.oxml.ns import qn
                shading = cell._element.get_or_add_tcPr()
                shd = __import__("docx.oxml").OxmlElement("w:shd")
                shd.set(qn("w:fill"), "4472C4")
                shd.set(qn("w:val"), "clear")
                shading.append(shd)

            # 添加修订记录行
            for rev in revisions:
                row = table.add_row()
                values = [
                    rev.get("version", ""),
                    rev.get("date", datetime.now().strftime("%Y-%m-%d")),
                    rev.get("author", ""),
                    rev.get("description", ""),
                ]
                for i, value in enumerate(values):
                    cell = row.cells[i]
                    cell.text = str(value)
                    for paragraph in cell.paragraphs:
                        for run in paragraph.runs:
                            run.font.size = Pt(9)
                            run.font.name = "微软雅黑"

            # 设置列宽
            widths = [Inches(1.0), Inches(1.2), Inches(1.0), Inches(3.3)]
            for row in table.rows:
                for i, width in enumerate(widths):
                    row.cells[i].width = width

            output_path = self.output_dir / docx_path.name
            doc.save(str(output_path))

            return {
                "file": docx_path.name,
                "status": "success",
                "output": str(output_path),
                "revisions_added": len(revisions),
            }

        except Exception as e:
            return {
                "file": docx_path.name,
                "status": "error",
                "error": str(e),
            }

    def get_summary(self) -> dict:
        """获取处理摘要。"""
        success = [r for r in self.results if r["status"] == "success"]
        errors = [r for r in self.results if r["status"] == "error"]
        return {
            "total": len(self.results),
            "success": len(success),
            "errors": len(errors),
            "error_files": [r["file"] for r in errors],
        }


def main() -> None:
    """命令行入口。"""
    import argparse
    import json

    parser = argparse.ArgumentParser(description="Word文档批量添加修订记录")
    parser.add_argument("input_dir", help="输入目录")
    parser.add_argument("output_dir", help="输出目录")
    parser.add_argument("--revisions", "-r", default="[]", help="修订记录JSON")
    parser.add_argument("--title", default="修订记录", help="表格标题")
    parser.add_argument("--no-page-break", action="store_true", help="不插入分页符")

    args = parser.parse_args()

    try:
        revisions = json.loads(args.revisions)
    except json.JSONDecodeError:
        print("错误: 修订记录JSON格式无效")
        return

    if not revisions:
        revisions = [{
            "version": "V1.0",
            "date": datetime.now().strftime("%Y-%m-%d"),
            "author": "CodeBot",
            "description": "初始版本",
        }]

    processor = WordRevisionProcessor(args.input_dir, args.output_dir)
    results = processor.add_revision_table(
        revisions=revisions,
        title=args.title,
        page_break=not args.no_page_break,
    )

    summary = processor.get_summary()
    print(f"\n处理完成: 总计 {summary['total']} 个文件")
    print(f"  成功: {summary['success']}")
    print(f"  失败: {summary['errors']}")


if __name__ == "__main__":
    main()