"""科学计算器 - Scientific Calculator.

使用 tkinter 实现带界面的科学计算器。
支持基本运算、三角函数、对数、幂运算、括号、历史记录等功能。
"""

import math
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Any, Callable, Optional


class CalculatorModel:
    """计算器数据模型，负责计算逻辑。"""

    def __init__(self) -> None:
        """初始化计算器模型。"""
        self.expression: str = ""
        self.history: list[str] = []
        self.max_history: int = 20

    def add_to_expression(self, value: str) -> None:
        """向表达式追加字符。

        Args:
            value: 要追加的字符。
        """
        self.expression += value

    def clear(self) -> None:
        """清空当前表达式。"""
        self.expression = ""

    def backspace(self) -> None:
        """删除最后一个字符。"""
        self.expression = self.expression[:-1]

    def evaluate(self) -> Optional[str]:
        """计算表达式结果。

        Returns:
            计算结果字符串，或 None（表达式无效时）。
        """
        if not self.expression:
            return None

        try:
            # 替换数学函数名
            expr = self.expression
            expr = expr.replace("×", "*")
            expr = expr.replace("÷", "/")
            expr = expr.replace("π", str(math.pi))
            expr = expr.replace("e", str(math.e))
            expr = expr.replace("^", "**")

            # 安全计算（仅允许数学函数）
            allowed_names = {
                "sin": math.sin, "cos": math.cos, "tan": math.tan,
                "asin": math.asin, "acos": math.acos, "atan": math.atan,
                "log": math.log10, "ln": math.log, "sqrt": math.sqrt,
                "abs": math.fabs, "factorial": math.factorial,
                "pi": math.pi, "e": math.e, "pow": math.pow,
                "radians": math.radians, "degrees": math.degrees,
                "ceil": math.ceil, "floor": math.floor,
            }

            result = eval(expr, {"__builtins__": {}}, allowed_names)

            # 格式化结果
            if isinstance(result, float):
                if result == int(result) and abs(result) < 1e15:
                    result = int(result)
                else:
                    result = round(result, 10)

            result_str = str(result)
            self.history.append(f"{self.expression} = {result_str}")
            if len(self.history) > self.max_history:
                self.history.pop(0)

            self.expression = result_str
            return result_str

        except ZeroDivisionError:
            messagebox.showerror("错误", "不能除以零！")
            self.expression = ""
            return None
        except Exception:
            messagebox.showerror("错误", "表达式无效，请检查输入。")
            self.expression = ""
            return None

    def get_history(self) -> list[str]:
        """获取计算历史。

        Returns:
            历史记录列表。
        """
        return self.history.copy()

    def clear_history(self) -> None:
        """清空历史记录。"""
        self.history.clear()


class CalculatorView:
    """计算器视图，负责界面渲染。"""

    def __init__(self, root: tk.Tk) -> None:
        """初始化界面。

        Args:
            root: tkinter 根窗口。
        """
        self.root: tk.Tk = root
        self.root.title("科学计算器 - Scientific Calculator")
        self.root.geometry("420x600")
        self.root.resizable(False, False)
        self.root.configure(bg="#1e1e2e")

        self._create_widgets()

    def _create_widgets(self) -> None:
        """创建界面控件。"""
        # 显示区域
        self.display_var = tk.StringVar()
        self.display = tk.Entry(
            self.root,
            textvariable=self.display_var,
            font=("Consolas", 24),
            justify="right",
            bd=0,
            bg="#313244",
            fg="#cdd6f4",
            insertbackground="#cdd6f4",
            readonlybackground="#313244",
        )
        self.display.pack(fill="both", padx=10, pady=(15, 5), ipady=15)

        # 历史记录显示
        self.history_var = tk.StringVar()
        self.history_label = tk.Label(
            self.root,
            textvariable=self.history_var,
            font=("Consolas", 10),
            bg="#1e1e2e",
            fg="#6c7086",
            anchor="e",
        )
        self.history_label.pack(fill="x", padx=15, pady=(0, 5))

        # 按钮区域
        button_frame = tk.Frame(self.root, bg="#1e1e2e")
        button_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # 按钮布局
        buttons: list[list[tuple[str, int, int, Optional[str]]]] = [
            # (文本, 行, 列, 样式)
            # 科学函数行
            [("sin", 0, 0, "func"), ("cos", 0, 1, "func"), ("tan", 0, 2, "func"),
             ("log", 0, 3, "func"), ("ln", 0, 4, "func")],
            [("√", 1, 0, "func"), ("x²", 1, 1, "func"), ("xⁿ", 1, 2, "func"),
             ("(", 1, 3, "op"), (")", 1, 4, "op")],
            # 数字行
            [("C", 2, 0, "clear"), ("⌫", 2, 1, "clear"), ("%", 2, 2, "op"),
             ("÷", 2, 3, "op"), ("π", 2, 4, "func")],
            [("7", 3, 0, "num"), ("8", 3, 1, "num"), ("9", 3, 2, "num"),
             ("×", 3, 3, "op"), ("e", 3, 4, "func")],
            [("4", 4, 0, "num"), ("5", 4, 1, "num"), ("6", 4, 2, "num"),
             ("-", 4, 3, "op"), ("|x|", 4, 4, "func")],
            [("1", 5, 0, "num"), ("2", 5, 1, "num"), ("3", 5, 2, "num"),
             ("+", 5, 3, "op"), ("±", 5, 4, "func")],
            [("0", 6, 0, "num"), (".", 6, 2, "num"),
             ("=", 6, 3, "equal"), ("H", 6, 4, "func")],
        ]

        # 颜色方案
        self.colors: dict[str, dict[str, str]] = {
            "num": {"bg": "#45475a", "fg": "#cdd6f4", "active": "#585b70"},
            "op": {"bg": "#f5a97f", "fg": "#1e1e2e", "active": "#f5c2a7"},
            "func": {"bg": "#89b4fa", "fg": "#1e1e2e", "active": "#a6c8fc"},
            "clear": {"bg": "#f38ba8", "fg": "#1e1e2e", "active": "#f5a0b8"},
            "equal": {"bg": "#a6e3a1", "fg": "#1e1e2e", "active": "#c0edbc"},
        }

        self.buttons: dict[str, tk.Button] = {}

        for row in buttons:
            for text, r, c, style in row:
                color = self.colors.get(style or "num", self.colors["num"])
                span = 2 if text == "0" else 1

                btn = tk.Button(
                    button_frame,
                    text=text,
                    font=("Consolas", 14, "bold"),
                    bg=color["bg"],
                    fg=color["fg"],
                    activebackground=color["active"],
                    activeforeground=color["fg"],
                    bd=0,
                    cursor="hand2",
                    relief="flat",
                )
                btn.grid(row=r, column=c, columnspan=span, sticky="nsew", padx=2, pady=2)
                self.buttons[text] = btn

        # 配置网格权重
        for i in range(7):
            button_frame.grid_rowconfigure(i, weight=1)
        for i in range(5):
            button_frame.grid_columnconfigure(i, weight=1)

    def set_display(self, text: str) -> None:
        """设置显示文本。

        Args:
            text: 显示文本。
        """
        self.display_var.set(text)

    def set_history(self, text: str) -> None:
        """设置历史记录显示。

        Args:
            text: 历史记录文本。
        """
        self.history_var.set(text)

    def get_display(self) -> str:
        """获取当前显示文本。

        Returns:
            显示文本。
        """
        return self.display_var.get()


class CalculatorController:
    """计算器控制器，连接模型和视图。"""

    def __init__(self) -> None:
        """初始化计算器控制器。"""
        self.root: tk.Tk = tk.Tk()
        self.model: CalculatorModel = CalculatorModel()
        self.view: CalculatorView = CalculatorView(self.root)
        self._bind_events()

    def _bind_events(self) -> None:
        """绑定按钮事件。"""
        # 数字按钮
        for i in range(10):
            self.view.buttons[str(i)].config(
                command=lambda v=str(i): self._on_number(v)
            )

        # 小数点
        self.view.buttons["."].config(command=lambda: self._on_number("."))

        # 运算符
        ops = {"+": "+", "-": "-", "×": "×", "÷": "÷", "%": "%",
               "(": "(", ")": ")", "xⁿ": "^", "√": "sqrt(", "π": "π",
               "e": "e", "|x|": "abs(", "x²": "**2", "±": "(-"}

        for btn_text, expr_val in ops.items():
            if btn_text in self.view.buttons:
                self.view.buttons[btn_text].config(
                    command=lambda v=expr_val: self._on_operator(v)
                )

        # 科学函数
        funcs = {"sin": "sin(", "cos": "cos(", "tan": "tan(",
                 "log": "log(", "ln": "ln("}

        for btn_text, expr_val in funcs.items():
            self.view.buttons[btn_text].config(
                command=lambda v=expr_val: self._on_operator(v)
            )

        # 特殊按钮
        self.view.buttons["C"].config(command=self._on_clear)
        self.view.buttons["⌫"].config(command=self._on_backspace)
        self.view.buttons["="].config(command=self._on_evaluate)
        self.view.buttons["H"].config(command=self._on_show_history)

        # 键盘绑定
        self.root.bind("<Return>", lambda e: self._on_evaluate())
        self.root.bind("<BackSpace>", lambda e: self._on_backspace())
        self.root.bind("<Escape>", lambda e: self._on_clear())
        self.root.bind("<Key>", self._on_keypress)

    def _on_number(self, value: str) -> None:
        """处理数字按钮点击。

        Args:
            value: 数字字符。
        """
        self.model.add_to_expression(value)
        self._update_display()

    def _on_operator(self, value: str) -> None:
        """处理运算符按钮点击。

        Args:
            value: 运算符字符串。
        """
        self.model.add_to_expression(value)
        self._update_display()

    def _on_clear(self) -> None:
        """处理清除按钮点击。"""
        self.model.clear()
        self._update_display()

    def _on_backspace(self) -> None:
        """处理退格按钮点击。"""
        if self.model.expression:
            self.model.backspace()
            self._update_display()

    def _on_evaluate(self) -> None:
        """处理等号按钮点击。"""
        result = self.model.evaluate()
        if result is not None:
            self._update_display()
            # 显示上一次计算
            if self.model.history:
                self.view.set_history(self.model.history[-1])

    def _on_show_history(self) -> None:
        """显示历史记录弹窗。"""
        history = self.model.get_history()
        if not history:
            messagebox.showinfo("历史记录", "暂无历史记录。")
            return

        history_text = "\n".join(history[-10:])
        messagebox.showinfo("历史记录 (最近10条)", history_text)

    def _on_keypress(self, event: tk.Event) -> None:
        """处理键盘输入。

        Args:
            event: 键盘事件。
        """
        char = event.char
        if char in "0123456789.":
            self._on_number(char)
        elif char in "+-*/%()":
            self._on_operator(char)
        elif char == "^":
            self._on_operator("^")

    def _update_display(self) -> None:
        """更新显示区域。"""
        display = self.model.expression if self.model.expression else "0"
        self.view.set_display(display)

    def run(self) -> None:
        """运行计算器。"""
        self._update_display()
        self.root.mainloop()


def main() -> None:
    """程序入口。"""
    app = CalculatorController()
    app.run()


if __name__ == "__main__":
    main()