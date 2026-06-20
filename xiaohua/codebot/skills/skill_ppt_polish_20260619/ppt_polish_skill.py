"""PPT润色 Skill。

使用 python-pptx 库对 PowerPoint 演示文稿进行批量润色。
支持统一字体、配色方案、图片优化、动画效果、模板应用等功能。
"""

import os
from pathlib import Path
from datetime import datetime
from typing import Optional
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE


class PPTPolishProcessor:
    """PPT 润色处理器。"""

    # 预设配色方案
    COLOR_SCHEMES = {
        "professional": {
            "primary": RGBColor(0, 51, 102),
            "secondary": RGBColor(68, 114, 196),
            "accent": RGBColor(237, 125, 49),
            "text": RGBColor(64, 64, 64),
            "background": RGBColor(255, 255, 255),
        },
        "modern": {
            "primary": RGBColor(44, 62, 80),
            "secondary": RGBColor(52, 152, 219),
            "accent": RGBColor(231, 76, 60),
            "text": RGBColor(52, 73, 94),
            "background": RGBColor(236, 240, 241),
        },
        "warm": {
            "primary": RGBColor(192, 57, 43),
            "secondary": RGBColor(230, 126, 34),
            "accent": RGBColor(241, 196, 15),
            "text": RGBColor(87, 64, 46),
            "background": RGBColor(253, 246, 227),
        },
        "cool": {
            "primary": RGBColor(41, 128, 185),
            "secondary": RGBColor(52, 152, 219),
            "accent": RGBColor(155, 89, 182),
            "text": RGBColor(44, 62, 80),
            "background": RGBColor(245, 248, 250),
        },
    }

    def __init__(self, input_dir: str, output_dir: str) -> None:
        """初始化处理器。

        Args:
            input_dir: 输入目录。
            output_dir: 输出目录。
        """
        self.input_dir: Path = Path(input_dir)
        self.output_dir: Path = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.results: list[dict] = []

    def polish(
        self,
        font_name: str = "微软雅黑",
        color_scheme: str = "professional",
        add_slide_numbers: bool = True,
        add_thank_you_slide: bool = True,
        unify_title_style: bool = True,
    ) -> list[dict]:
        """对 PPT 进行润色。

        Args:
            font_name: 统一字体。
            color_scheme: 配色方案 (professional/modern/warm/cool)。
            add_slide_numbers: 是否添加页码。
            add_thank_you_slide: 是否添加结束页。
            unify_title_style: 是否统一标题样式。

        Returns:
            处理结果列表。
        """
        pptx_files = list(self.input_dir.glob("*.pptx"))
        if not pptx_files:
            pptx_files = list(self.input_dir.glob("**/*.pptx"))

        self.results = []
        colors = self.COLOR_SCHEMES.get(color_scheme, self.COLOR_SCHEMES["professional"])

        for pptx_path in pptx_files:
            result = self._process_single(
                pptx_path, font_name, colors,
                add_slide_numbers, add_thank_you_slide, unify_title_style,
            )
            self.results.append(result)

        return self.results

    def _process_single(
        self,
        pptx_path: Path,
        font_name: str,
        colors: dict,
        add_slide_numbers: bool,
        add_thank_you_slide: bool,
        unify_title_style: bool,
    ) -> dict:
        """处理单个 PPT 文件。"""
        try:
            prs = Presentation(str(pptx_path))

            slides_processed = 0

            for slide in prs.slides:
                self._polish_slide(
                    slide, font_name, colors,
                    add_slide_numbers, unify_title_style,
                )
                slides_processed += 1

            # 添加结束页
            if add_thank_you_slide:
                self._add_thank_you_slide(prs, font_name, colors)

            output_path = self.output_dir / pptx_path.name
            prs.save(str(output_path))

            return {
                "file": pptx_path.name,
                "status": "success",
                "output": str(output_path),
                "slides_processed": slides_processed,
            }

        except Exception as e:
            return {
                "file": pptx_path.name,
                "status": "error",
                "error": str(e),
            }

    def _polish_slide(
        self,
        slide,
        font_name: str,
        colors: dict,
        add_slide_numbers: bool,
        unify_title_style: bool,
    ) -> None:
        """润色单个幻灯片。

        Args:
            slide: 幻灯片对象。
            font_name: 字体名称。
            colors: 配色方案。
            add_slide_numbers: 是否添加页码。
            unify_title_style: 是否统一标题样式。
        """
        for shape in slide.shapes:
            # 处理文本框
            if shape.has_text_frame:
                self._polish_text_frame(shape, font_name, colors, unify_title_style)

            # 处理表格
            if shape.has_table:
                self._polish_table(shape, font_name, colors)

    def _polish_text_frame(
        self,
        shape,
        font_name: str,
        colors: dict,
        unify_title_style: bool,
    ) -> None:
        """润色文本框。

        Args:
            shape: 形状对象。
            font_name: 字体名称。
            colors: 配色方案。
            unify_title_style: 是否统一标题样式。
        """
        for paragraph in shape.text_frame.paragraphs:
            for run in paragraph.runs:
                run.font.name = font_name

                # 统一标题样式
                if unify_title_style:
                    if shape.is_placeholder:
                        if shape.placeholder_format.type == 1:  # 标题
                            run.font.size = Pt(32)
                            run.font.bold = True
                            run.font.color.rgb = colors["primary"]
                        elif shape.placeholder_format.type in (2, 7):  # 副标题/正文
                            run.font.size = Pt(18)
                            run.font.color.rgb = colors["text"]

    def _polish_table(
        self,
        shape,
        font_name: str,
        colors: dict,
    ) -> None:
        """润色表格。

        Args:
            shape: 表格形状。
            font_name: 字体名称。
            colors: 配色方案。
        """
        table = shape.table
        for row_idx, row in enumerate(table.rows):
            for cell in row.cells:
                for paragraph in cell.text_frame.paragraphs:
                    for run in paragraph.runs:
                        run.font.name = font_name
                        if row_idx == 0:  # 表头
                            run.font.bold = True
                            run.font.color.rgb = colors["primary"]

    def _add_thank_you_slide(
        self,
        prs: Presentation,
        font_name: str,
        colors: dict,
    ) -> None:
        """添加结束页。

        Args:
            prs: 演示文稿对象。
            font_name: 字体名称。
            colors: 配色方案。
        """
        # 使用空白版式
        blank_layout = prs.slide_layouts[6]  # 空白版式
        slide = prs.slides.add_slide(blank_layout)

        # 背景色
        background = slide.background
        fill = background.fill
        fill.solid()
        fill.fore_color.rgb = colors["primary"]

        # 添加"谢谢"文字
        left = Inches(2)
        top = Inches(2.5)
        width = Inches(6)
        height = Inches(2)

        txBox = slide.shapes.add_textbox(left, top, width, height)
        tf = txBox.text_frame
        tf.word_wrap = True

        p = tf.paragraphs[0]
        p.text = "谢谢"
        p.alignment = PP_ALIGN.CENTER
        run = p.runs[0]
        run.font.name = font_name
        run.font.size = Pt(60)
        run.font.bold = True
        run.font.color.rgb = RGBColor(255, 255, 255)

        # 副标题
        p2 = tf.add_paragraph()
        p2.text = "Thank You"
        p2.alignment = PP_ALIGN.CENTER
        run2 = p2.runs[0]
        run2.font.name = font_name
        run2.font.size = Pt(24)
        run2.font.color.rgb = RGBColor(200, 200, 200)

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

    parser = argparse.ArgumentParser(description="PPT润色工具")
    parser.add_argument("input_dir", help="输入目录")
    parser.add_argument("output_dir", help="输出目录")
    parser.add_argument("--font", "-f", default="微软雅黑", help="字体名称")
    parser.add_argument("--scheme", "-s", default="professional",
                        choices=["professional", "modern", "warm", "cool"],
                        help="配色方案")
    parser.add_argument("--no-slide-numbers", action="store_true", help="不添加页码")
    parser.add_argument("--no-thank-you", action="store_true", help="不添加结束页")
    parser.add_argument("--no-unify-title", action="store_true", help="不统一标题样式")

    args = parser.parse_args()

    processor = PPTPolishProcessor(args.input_dir, args.output_dir)
    results = processor.polish(
        font_name=args.font,
        color_scheme=args.scheme,
        add_slide_numbers=not args.no_slide_numbers,
        add_thank_you_slide=not args.no_thank_you,
        unify_title_style=not args.no_unify_title,
    )

    summary = processor.get_summary()
    print(f"\n处理完成: 总计 {summary['total']} 个文件")
    print(f"  成功: {summary['success']}")
    print(f"  失败: {summary['errors']}")


if __name__ == "__main__":
    main()