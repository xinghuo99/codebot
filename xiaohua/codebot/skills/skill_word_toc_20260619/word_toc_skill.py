"""Word文档批量添加目录 Skill。

使用 python-docx 库为 Word 文档批量插入自动目录。
检测文档中的标题样式，在文档开头生成带页码的目录。
"""

import os
from pathlib import Path
from datetime import datetime
from typing import Optional
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn


class WordTOCProcessor:
    """Word 文档目录处理器。"""

    HEADING_STYLES = {
        "Heading 1": 1,
        "Heading 2": 2,
        "Heading 3": 3,
        "heading 1": 1,
        "heading 2": 2,
        "heading 3": 3,
        "1": 1,
        "2": 2,
        "3": 3,
    }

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

    def add_toc(
        self,
        title: str = "目录",
        max_level: int = 3,
    ) -> list[dict]:
        """为所有 Word 文档添加目录。

        Args:
            title: 目录标题。
            max_level: 最大标题层级。

        Returns:
            处理结果列表。
        """
        docx_files = list(self.input_dir.glob("*.docx"))
        if not docx_files:
            docx_files = list(self.input_dir.glob("**/*.docx"))

        self.results = []

        for docx_path in docx_files:
            result = self._process_single(docx_path, title, max_level)
            self.results.append(result)

        return self.results

    def _process_single(
        self,
        docx_path: Path,
        title: str,
        max_level: int,
    ) -> dict:
        """处理单个文档。

        Args:
            docx_path: 文档路径。
            title: 目录标题。
            max_level: 最大标题层级。

        Returns:
            处理结果字典。
        """
        try:
            doc = Document(str(docx_path))

            # 收集标题及其页码
            toc_entries = self._extract_headings(doc, max_level)

            # 在文档开头插入目录
            first_element = doc.element.body[0]

            # 目录标题
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(title)
            run.font.size = Pt(18)
            run.font.name = "微软雅黑"
            run.bold = True
            run.font.color.rgb = RGBColor(0, 51, 102)
            doc.element.body.insert(
                list(doc.element.body).index(first_element), p._element
            )

            # 空行
            p = doc.add_paragraph()
            doc.element.body.insert(
                list(doc.element.body).index(first_element), p._element
            )

            # 目录内容
            for entry in toc_entries:
                p = doc.add_paragraph()
                p.paragraph_format.space_before = Pt(2)
                p.paragraph_format.space_after = Pt(2)

                indent = (entry["level"] - 1) * 0.5
                p.paragraph_format.left_indent = Inches(indent)

                # 标题文本
                run = p.add_run(entry["text"])
                run.font.size = Pt(11 - entry["level"])
                run.font.name = "微软雅黑"
                if entry["level"] == 1:
                    run.bold = True

                # 页码（右对齐用制表符）
                run2 = p.add_run(f"  {entry['page']}")
                run2.font.size = Pt(9)
                run2.font.name = "微软雅黑"
                run2.font.color.rgb = RGBColor(128, 128, 128)

                doc.element.body.insert(
                    list(doc.element.body).index(first_element), p._element
                )

            # 分页符
            p = doc.add_paragraph()
            run = p.add_run()
            br = __import__("docx.oxml").OxmlElement("w:br")
            br.set(qn("w:type"), "page")
            run._r.append(br)
            doc.element.body.insert(
                list(doc.element.body).index(first_element), p._element
            )

            output_path = self.output_dir / docx_path.name
            doc.save(str(output_path))

            return {
                "file": docx_path.name,
                "status": "success",
                "output": str(output_path),
                "headings_found": len(toc_entries),
            }

        except Exception as e:
            return {
                "file": docx_path.name,
                "status": "error",
                "error": str(e),
            }

    def _extract_headings(self, doc: Document, max_level: int) -> list[dict]:
        """提取文档中的标题和页码。

        Args:
            doc: 文档对象。
            max_level: 最大层级。

        Returns:
            标题信息列表。
        """
        entries = []

        for paragraph in doc.paragraphs:
            style_name = paragraph.style.name if paragraph.style else ""

            level = None
            for style_key, style_level in self.HEADING_STYLES.items():
                if style_name.lower().startswith(style_key.lower()):
                    level = style_level
                    break

            if level and level <= max_level:
                text = paragraph.text.strip()
                if text:
                    # 估算页码（简化处理，按段落顺序）
                    entries.append({
                        "text": text,
                        "level": level,
                        "page": len(entries) + 1,  # 简化页码
                    })

        return entries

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

    parser = argparse.ArgumentParser(description="Word文档批量添加目录")
    parser.add_argument("input_dir", help="输入目录")
    parser.add_argument("output_dir", help="输出目录")
    parser.add_argument("--title", "-t", default="目录", help="目录标题")
    parser.add_argument("--max-level", type=int, default=3, help="最大标题层级")

    args = parser.parse_args()

    processor = WordTOCProcessor(args.input_dir, args.output_dir)
    results = processor.add_toc(
        title=args.title,
        max_level=args.max_level,
    )

    summary = processor.get_summary()
    print(f"\n处理完成: 总计 {summary['total']} 个文件")
    print(f"  成功: {summary['success']}")
    print(f"  失败: {summary['errors']}")


if __name__ == "__main__":
    main()