"""Word文档批量添加页眉 Skill。

使用 python-docx 库为 Word 文档批量添加自定义页眉。
支持批量处理文件夹内所有文档，自定义页眉文本、字体、大小、对齐方式。
"""

import os
from pathlib import Path
from typing import Optional
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, Inches


class WordHeaderProcessor:
    """Word 文档页眉处理器。"""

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

    def add_header(
        self,
        header_text: str,
        font_name: str = "微软雅黑",
        font_size: int = 10,
        alignment: str = "center",
        include_page_number: bool = True,
    ) -> list[dict]:
        """为所有 Word 文档添加页眉。

        Args:
            header_text: 页眉文本。
            font_name: 字体名称。
            font_size: 字体大小。
            alignment: 对齐方式 (left/center/right)。
            include_page_number: 是否包含页码。

        Returns:
            处理结果列表。
        """
        align_map = {
            "left": WD_ALIGN_PARAGRAPH.LEFT,
            "center": WD_ALIGN_PARAGRAPH.CENTER,
            "right": WD_ALIGN_PARAGRAPH.RIGHT,
        }
        align = align_map.get(alignment, WD_ALIGN_PARAGRAPH.CENTER)

        docx_files = list(self.input_dir.glob("*.docx"))
        if not docx_files:
            docx_files = list(self.input_dir.glob("**/*.docx"))

        self.results = []

        for docx_path in docx_files:
            result = self._process_single(
                docx_path, header_text, font_name, font_size,
                align, include_page_number,
            )
            self.results.append(result)

        return self.results

    def _process_single(
        self,
        docx_path: Path,
        header_text: str,
        font_name: str,
        font_size: int,
        alignment: int,
        include_page_number: bool,
    ) -> dict:
        """处理单个文档。

        Args:
            docx_path: 文档路径。
            header_text: 页眉文本。
            font_name: 字体名称。
            font_size: 字体大小。
            alignment: 对齐方式。
            include_page_number: 是否包含页码。

        Returns:
            处理结果字典。
        """
        try:
            doc = Document(str(docx_path))

            for section in doc.sections:
                header = section.header
                header.is_linked_to_previous = False

                # 清除现有页眉
                for paragraph in header.paragraphs:
                    paragraph.clear()

                # 添加页眉段落
                if header.paragraphs:
                    p = header.paragraphs[0]
                else:
                    p = header.add_paragraph()

                p.alignment = alignment

                # 添加页眉文本
                run = p.add_run(header_text)
                run.font.name = font_name
                run.font.size = Pt(font_size)

                # 添加页码
                if include_page_number:
                    run2 = p.add_run("  ")
                    run2.font.size = Pt(font_size)
                    # 添加页码域
                    fldChar1 = p.add_run()
                    from docx.oxml.ns import qn
                    fldChar1._r.append(
                        __import__("docx.oxml").OxmlElement("w:fldChar")
                    )
                    fldChar1._r[-1].set(qn("w:fldCharType"), "begin")

                    instrText = p.add_run()
                    instrText._r.append(
                        __import__("docx.oxml").OxmlElement("w:instrText")
                    )
                    instrText._r[-1].text = " PAGE "

                    fldChar2 = p.add_run()
                    fldChar2._r.append(
                        __import__("docx.oxml").OxmlElement("w:fldChar")
                    )
                    fldChar2._r[-1].set(qn("w:fldCharType"), "end")

            output_path = self.output_dir / docx_path.name
            doc.save(str(output_path))

            return {
                "file": docx_path.name,
                "status": "success",
                "output": str(output_path),
            }

        except Exception as e:
            return {
                "file": docx_path.name,
                "status": "error",
                "error": str(e),
            }

    def get_summary(self) -> dict:
        """获取处理摘要。

        Returns:
            摘要字典。
        """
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

    parser = argparse.ArgumentParser(description="Word文档批量添加页眉")
    parser.add_argument("input_dir", help="输入目录")
    parser.add_argument("output_dir", help="输出目录")
    parser.add_argument("--header", "-t", default="", help="页眉文本")
    parser.add_argument("--font", default="微软雅黑", help="字体名称")
    parser.add_argument("--size", type=int, default=10, help="字体大小")
    parser.add_argument("--align", default="center",
                        choices=["left", "center", "right"], help="对齐方式")
    parser.add_argument("--no-page-number", action="store_true", help="不添加页码")

    args = parser.parse_args()

    processor = WordHeaderProcessor(args.input_dir, args.output_dir)
    results = processor.add_header(
        header_text=args.header,
        font_name=args.font,
        font_size=args.size,
        alignment=args.align,
        include_page_number=not args.no_page_number,
    )

    summary = processor.get_summary()
    print(f"\n处理完成: 总计 {summary['total']} 个文件")
    print(f"  成功: {summary['success']}")
    print(f"  失败: {summary['errors']}")
    if summary["error_files"]:
        print(f"  失败文件: {', '.join(summary['error_files'])}")


if __name__ == "__main__":
    main()