"""Excel数据分类加工 Skill。

使用 openpyxl 库对 Excel 数据进行分类、筛选、排序、汇总等加工处理。
支持按列分类、条件筛选、数据透视、多Sheet合并等功能。
"""

import os
from pathlib import Path
from datetime import datetime
from typing import Optional, Any
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


class ExcelProcessor:
    """Excel 数据分类加工处理器。"""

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

    def classify_by_column(
        self,
        column: str,
        output_mode: str = "sheets",
    ) -> list[dict]:
        """按指定列分类数据。

        Args:
            column: 分类列名。
            output_mode: 输出模式 (sheets: 一个文件多Sheet, files: 多个文件)。

        Returns:
            处理结果列表。
        """
        xlsx_files = list(self.input_dir.glob("*.xlsx"))
        if not xlsx_files:
            xlsx_files = list(self.input_dir.glob("**/*.xlsx"))

        self.results = []

        for xlsx_path in xlsx_files:
            result = self._process_classify(xlsx_path, column, output_mode)
            self.results.append(result)

        return self.results

    def _process_classify(
        self,
        xlsx_path: Path,
        column: str,
        output_mode: str,
    ) -> dict:
        """处理单个文件的分类。

        Args:
            xlsx_path: 文件路径。
            column: 分类列名。
            output_mode: 输出模式。

        Returns:
            处理结果字典。
        """
        try:
            wb = load_workbook(str(xlsx_path))
            ws = wb.active

            # 找到列索引
            headers = [cell.value for cell in ws[1]]
            if column not in headers:
                return {
                    "file": xlsx_path.name,
                    "status": "error",
                    "error": f"列 '{column}' 不存在。可用列: {headers}",
                }

            col_idx = headers.index(column) + 1

            # 按列值分类
            categories: dict[Any, list] = {}
            for row in ws.iter_rows(min_row=2, values_only=True):
                if row[col_idx - 1] is not None:
                    key = str(row[col_idx - 1])
                    if key not in categories:
                        categories[key] = []
                    categories[key].append(row)

            if output_mode == "sheets":
                result = self._save_to_sheets(
                    xlsx_path, wb, headers, categories, column
                )
            else:
                result = self._save_to_files(
                    xlsx_path, headers, categories, column
                )

            return result

        except Exception as e:
            return {
                "file": xlsx_path.name,
                "status": "error",
                "error": str(e),
            }

    def _save_to_sheets(
        self,
        xlsx_path: Path,
        wb: Workbook,
        headers: list,
        categories: dict,
        column: str,
    ) -> dict:
        """保存分类结果到一个文件的不同Sheet。

        Args:
            xlsx_path: 原文件路径。
            wb: 工作簿。
            headers: 表头。
            categories: 分类数据。
            column: 分类列名。

        Returns:
            处理结果字典。
        """
        # 保留原Sheet并重命名
        original_sheet = wb.active
        original_sheet.title = "原始数据"

        # 为每个分类创建Sheet
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_font = Font(name="微软雅黑", size=10, bold=True, color="FFFFFF")
        data_font = Font(name="微软雅黑", size=9)

        for category, rows in categories.items():
            safe_name = str(category)[:31]  # Sheet名最长31字符
            ws = wb.create_sheet(title=safe_name)

            # 写表头
            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center")

            # 写数据
            for row_idx, row_data in enumerate(rows, 2):
                for col_idx, value in enumerate(row_data, 1):
                    cell = ws.cell(row=row_idx, column=col_idx, value=value)
                    cell.font = data_font

            # 调整列宽
            for col in range(1, len(headers) + 1):
                ws.column_dimensions[get_column_letter(col)].width = 15

            # 添加汇总行
            summary_row = len(rows) + 2
            ws.cell(row=summary_row, column=1, value=f"小计: {len(rows)} 条记录").font = Font(
                name="微软雅黑", size=9, bold=True, color="FF0000"
            )

        output_path = self.output_dir / f"classified_{xlsx_path.name}"
        wb.save(str(output_path))

        return {
            "file": xlsx_path.name,
            "status": "success",
            "output": str(output_path),
            "categories": len(categories),
            "total_rows": sum(len(v) for v in categories.values()),
        }

    def _save_to_files(
        self,
        xlsx_path: Path,
        headers: list,
        categories: dict,
        column: str,
    ) -> dict:
        """保存分类结果到多个文件。

        Args:
            xlsx_path: 原文件路径。
            headers: 表头。
            categories: 分类数据。
            column: 分类列名。

        Returns:
            处理结果字典。
        """
        files_created = []

        for category, rows in categories.items():
            wb = Workbook()
            ws = wb.active
            ws.title = str(category)[:31]

            # 写表头
            for col, header in enumerate(headers, 1):
                ws.cell(row=1, column=col, value=header)

            # 写数据
            for row_idx, row_data in enumerate(rows, 2):
                for col_idx, value in enumerate(row_data, 1):
                    ws.cell(row=row_idx, column=col_idx, value=value)

            safe_name = str(category).replace("/", "_").replace("\\", "_")[:50]
            filename = f"{xlsx_path.stem}_{safe_name}.xlsx"
            output_path = self.output_dir / filename
            wb.save(str(output_path))
            files_created.append(filename)

        return {
            "file": xlsx_path.name,
            "status": "success",
            "output": str(self.output_dir),
            "categories": len(categories),
            "files_created": files_created,
            "total_rows": sum(len(v) for v in categories.values()),
        }

    def filter_data(
        self,
        column: str,
        condition: str,
        value: str,
    ) -> list[dict]:
        """按条件筛选数据。

        Args:
            column: 筛选列名。
            condition: 条件 (equals/contains/greater/less/not_equals)。
            value: 筛选值。

        Returns:
            处理结果列表。
        """
        xlsx_files = list(self.input_dir.glob("*.xlsx"))
        if not xlsx_files:
            xlsx_files = list(self.input_dir.glob("**/*.xlsx"))

        self.results = []

        for xlsx_path in xlsx_files:
            result = self._process_filter(xlsx_path, column, condition, value)
            self.results.append(result)

        return self.results

    def _process_filter(
        self,
        xlsx_path: Path,
        column: str,
        condition: str,
        value: str,
    ) -> dict:
        """处理单个文件的筛选。"""
        try:
            wb = load_workbook(str(xlsx_path))
            ws = wb.active

            headers = [cell.value for cell in ws[1]]
            if column not in headers:
                return {
                    "file": xlsx_path.name,
                    "status": "error",
                    "error": f"列 '{column}' 不存在",
                }

            col_idx = headers.index(column) + 1

            # 筛选数据
            filtered = []
            for row in ws.iter_rows(min_row=2, values_only=True):
                cell_value = str(row[col_idx - 1]) if row[col_idx - 1] is not None else ""
                if self._match_condition(cell_value, condition, value):
                    filtered.append(row)

            # 保存筛选结果
            out_wb = Workbook()
            out_ws = out_wb.active
            out_ws.title = "筛选结果"

            for col, header in enumerate(headers, 1):
                out_ws.cell(row=1, column=col, value=header)

            for row_idx, row_data in enumerate(filtered, 2):
                for col_idx, val in enumerate(row_data, 1):
                    out_ws.cell(row=row_idx, column=col_idx, value=val)

            output_path = self.output_dir / f"filtered_{xlsx_path.name}"
            out_wb.save(str(output_path))

            return {
                "file": xlsx_path.name,
                "status": "success",
                "output": str(output_path),
                "rows_found": len(filtered),
            }

        except Exception as e:
            return {
                "file": xlsx_path.name,
                "status": "error",
                "error": str(e),
            }

    def _match_condition(self, cell_value: str, condition: str, target: str) -> bool:
        """匹配筛选条件。

        Args:
            cell_value: 单元格值。
            condition: 条件。
            target: 目标值。

        Returns:
            是否匹配。
        """
        if condition == "equals":
            return cell_value == target
        elif condition == "contains":
            return target.lower() in cell_value.lower()
        elif condition == "greater":
            try:
                return float(cell_value) > float(target)
            except ValueError:
                return False
        elif condition == "less":
            try:
                return float(cell_value) < float(target)
            except ValueError:
                return False
        elif condition == "not_equals":
            return cell_value != target
        return False

    def summarize_data(
        self,
        group_column: str,
        value_column: str,
        agg_func: str = "sum",
    ) -> list[dict]:
        """按列汇总数据。

        Args:
            group_column: 分组列名。
            value_column: 汇总列名。
            agg_func: 聚合函数 (sum/count/average/max/min)。

        Returns:
            处理结果列表。
        """
        xlsx_files = list(self.input_dir.glob("*.xlsx"))
        if not xlsx_files:
            xlsx_files = list(self.input_dir.glob("**/*.xlsx"))

        self.results = []

        for xlsx_path in xlsx_files:
            result = self._process_summarize(
                xlsx_path, group_column, value_column, agg_func
            )
            self.results.append(result)

        return self.results

    def _process_summarize(
        self,
        xlsx_path: Path,
        group_column: str,
        value_column: str,
        agg_func: str,
    ) -> dict:
        """处理单个文件的汇总。"""
        try:
            wb = load_workbook(str(xlsx_path))
            ws = wb.active

            headers = [cell.value for cell in ws[1]]
            if group_column not in headers:
                return {"file": xlsx_path.name, "status": "error",
                        "error": f"列 '{group_column}' 不存在"}
            if value_column not in headers:
                return {"file": xlsx_path.name, "status": "error",
                        "error": f"列 '{value_column}' 不存在"}

            group_idx = headers.index(group_column) + 1
            value_idx = headers.index(value_column) + 1

            # 分组汇总
            groups: dict[str, list[float]] = {}
            for row in ws.iter_rows(min_row=2, values_only=True):
                group = str(row[group_idx - 1]) if row[group_idx - 1] is not None else ""
                val = row[value_idx - 1]
                try:
                    num_val = float(val) if val is not None else 0
                except (ValueError, TypeError):
                    num_val = 0
                if group not in groups:
                    groups[group] = []
                groups[group].append(num_val)

            # 计算汇总
            agg_funcs = {
                "sum": sum,
                "count": len,
                "average": lambda x: sum(x) / len(x) if x else 0,
                "max": max,
                "min": min,
            }
            func = agg_funcs.get(agg_func, sum)

            # 保存汇总结果
            out_wb = Workbook()
            out_ws = out_wb.active
            out_ws.title = "汇总结果"

            out_ws.cell(row=1, column=1, value=group_column)
            out_ws.cell(row=1, column=2, value=f"{agg_func}({value_column})")
            out_ws.cell(row=1, column=3, value="记录数")

            for row_idx, (group, values) in enumerate(sorted(groups.items()), 2):
                out_ws.cell(row=row_idx, column=1, value=group)
                out_ws.cell(row=row_idx, column=2, value=round(func(values), 2))
                out_ws.cell(row=row_idx, column=3, value=len(values))

            output_path = self.output_dir / f"summary_{xlsx_path.name}"
            out_wb.save(str(output_path))

            return {
                "file": xlsx_path.name,
                "status": "success",
                "output": str(output_path),
                "groups": len(groups),
            }

        except Exception as e:
            return {
                "file": xlsx_path.name,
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

    parser = argparse.ArgumentParser(description="Excel数据分类加工")
    subparsers = parser.add_subparsers(dest="action", help="操作类型")

    # 分类子命令
    classify_parser = subparsers.add_parser("classify", help="按列分类")
    classify_parser.add_argument("input_dir", help="输入目录")
    classify_parser.add_argument("output_dir", help="输出目录")
    classify_parser.add_argument("--column", "-c", required=True, help="分类列名")
    classify_parser.add_argument("--mode", "-m", default="sheets",
                                  choices=["sheets", "files"], help="输出模式")

    # 筛选子命令
    filter_parser = subparsers.add_parser("filter", help="按条件筛选")
    filter_parser.add_argument("input_dir", help="输入目录")
    filter_parser.add_argument("output_dir", help="输出目录")
    filter_parser.add_argument("--column", "-c", required=True, help="筛选列名")
    filter_parser.add_argument("--condition", required=True,
                                choices=["equals", "contains", "greater", "less", "not_equals"],
                                help="筛选条件")
    filter_parser.add_argument("--value", "-v", required=True, help="筛选值")

    # 汇总子命令
    summarize_parser = subparsers.add_parser("summarize", help="按列汇总")
    summarize_parser.add_argument("input_dir", help="输入目录")
    summarize_parser.add_argument("output_dir", help="输出目录")
    summarize_parser.add_argument("--group", "-g", required=True, help="分组列名")
    summarize_parser.add_argument("--value", "-v", required=True, help="汇总列名")
    summarize_parser.add_argument("--func", "-f", default="sum",
                                   choices=["sum", "count", "average", "max", "min"],
                                   help="聚合函数")

    args = parser.parse_args()

    if not args.action:
        parser.print_help()
        return

    processor = ExcelProcessor(args.input_dir, args.output_dir)

    if args.action == "classify":
        results = processor.classify_by_column(args.column, args.mode)
    elif args.action == "filter":
        results = processor.filter_data(args.column, args.condition, args.value)
    elif args.action == "summarize":
        results = processor.summarize_data(args.group, args.value, args.func)

    summary = processor.get_summary()
    print(f"\n处理完成: 总计 {summary['total']} 个文件")
    print(f"  成功: {summary['success']}")
    print(f"  失败: {summary['errors']}")


if __name__ == "__main__":
    main()