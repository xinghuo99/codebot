"""Word文档批量添加封面 Skill。

使用 python-docx 库为 Word 文档批量添加封面页。
支持自定义标题、副标题、作者、日期、公司logo等封面元素。
"""

import os
from pathlib import Path
from datetime import datetime
from typing import Optional
from docx import Document
from docx.shared import Pt, Inches, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH


class WordCoverProcessor:
    """Word 文档封面处理器。"""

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

    def add_cover(
        self,
        title: str = "文档标题",
        subtitle: str = "",
        author: str = "",
        date: str = "",
        company: str = "",
        title_font_size: int = 28,
        title_color: tuple = (0, 51, 102),
    ) -> list[dict]:
        """为所有 Word 文档添加封面页。

        Args:
            title: 文档标题。
            subtitle: 副标题。
            author: 作者。
            date: 日期。
            company: 公司名称。
            title_font_size: 标题字体大小。
            title_color: 标题颜色 RGB 元组。

        Returns:
            处理结果列表。
        """
        docx_files = list(self.input_dir.glob("*.docx"))
        if not docx_files:
            docx_files = list(self.input_dir.glob("**/*.docx"))

        self.results = []

        for docx_path in docx_files:
            result = self._process_single(
                docx_path, title, subtitle, author, date,
                company, title_font_size, title_color,
            )
            self.results.append(result)

        return self.results

    def _process_single(
        self,
        docx_path: Path,
        title: str,
        subtitle: str,
        author: str,
        date: str,
        company: str,
        title_font_size: int,
        title_color: tuple,
    ) -> dict:
        """处理单个文档。

        Args:
            docx_path: 文档路径。
            title: 标题。
            subtitle: 副标题。
            author: 作者。
            date: 日期。
            company: 公司名称。
            title_font_size: 标题字号。
            title_color: 标题颜色。

        Returns:
            处理结果字典。
        """
        try:
            doc = Document(str(docx_path))

            # 在文档开头插入封面
            # 创建新段落插入到开头
            first_element = doc.element.body[0]

            # 空行（顶部留白）
            for _ in range(6):
                p = doc.add_paragraph()
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                doc.element.body.insert(
                    list(doc.element.body).index(first_element),
                    p._element,
                )

            # 公司名称
            if company:
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = p.add_run(company)
                run.font.size = Pt(14)
                run.font.name = "微软雅黑"
                run.font.color.rgb = RGBColor(128, 128, 128)
                doc.element.body.insert(
                    list(doc.element.body).index(first_element),
                    p._element,
                )

            # 分隔线
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run("─" * 40)
            run.font.size = Pt(10)
            run.font.color.rgb = RGBColor(*title_color)
            doc.element.body.insert(
                list(doc.element.body).index(first_element),
                p._element,
            )

            # 空行
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(20)
            p.paragraph_format.space_after = Pt(20)
            doc.element.body.insert(
                list(doc.element.body).index(first_element),
                p._element,
            )

            # 标题
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(title)
            run.font.size = Pt(title_font_size)
            run.font.name = "微软雅黑"
            run.bold = True
            run.font.color.rgb = RGBColor(*title_color)
            doc.element.body.insert(
                list(doc.element.body).index(first_element),
                p._element,
            )

            # 副标题
            if subtitle:
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = p.add_run(subtitle)
                run.font.size = Pt(16)
                run.font.name = "微软雅黑"
                run.font.color.rgb = RGBColor(100, 100, 100)
                doc.element.body.insert(
                    list(doc.element.body).index(first_element),
                    p._element,
                )

            # 空行
            for _ in range(3):
                p = doc.add_paragraph()
                p.paragraph_format.space_before = Pt(10)
                p.paragraph_format.space_after = Pt(10)
                doc.element.body.insert(
                    list(doc.element.body).index(first_element),
                    p._element,
                )

            # 作者和日期
            info_lines = []
            if author:
                info_lines.append(f"作者: {author}")
            if date:
                info_lines.append(f"日期: {date}")
            else:
                info_lines.append(f"日期: {datetime.now().strftime('%Y年%m月%d日')}")

            for line in info_lines:
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = p.add_run(line)
                run.font.size = Pt(12)
                run.font.name = "微软雅黑"
                run.font.color.rgb = RGBColor(80, 80, 80)
                doc.element.body.insert(
                    list(doc.element.body).index(first_element),
                    p._element,
                )

            # 分页符
            p = doc.add_paragraph()
            run = p.add_run()
            from docx.oxml.ns import qn
            br = __import__("docx.oxml").OxmlElement("w:br")
            br.set(qn("w:type"), "page")
            run._r.append(br)
            doc.element.body.insert(
                list(doc.element.body).index(first_element),
                p._element,
            )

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

    parser = argparse.ArgumentParser(description="Word文档批量添加封面")
    parser.add_argument("input_dir", help="输入目录")
    parser.add_argument("output_dir", help="输出目录")
    parser.add_argument("--title", "-t", default="文档标题", help="封面标题")
    parser.add_argument("--subtitle", "-s", default="", help="副标题")
    parser.add_argument("--author", "-a", default="", help="作者")
    parser.add_argument("--date", "-d", default="", help="日期")
    parser.add_argument("--company", "-c", default="", help="公司名称")
    parser.add_argument("--title-size", type=int, default=28, help="标题字号")

    args = parser.parse_args()

    processor = WordCoverProcessor(args.input_dir, args.output_dir)
    results = processor.add_cover(
        title=args.title,
        subtitle=args.subtitle,
        author=args.author,
        date=args.date,
        company=args.company,
        title_font_size=args.title_size,
    )

    summary = processor.get_summary()
    print(f"\n处理完成: 总计 {summary['total']} 个文件")
    print(f"  成功: {summary['success']}")
    print(f"  失败: {summary['errors']}")


if __name__ == "__main__":
    main()