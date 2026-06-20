"""计算器测试用例。"""

import sys
import math
from unittest.mock import MagicMock, patch

import pytest

# Mock tkinter before importing main
_tk_mock = MagicMock()
_tk_mock.Tk = MagicMock()
_tk_mock.StringVar = MagicMock(return_value=MagicMock())
_tk_mock.Entry = MagicMock()
_tk_mock.Label = MagicMock()
_tk_mock.Button = MagicMock()
_tk_mock.Frame = MagicMock()
_tk_mock.Tk.return_value = MagicMock()
sys.modules["tkinter"] = _tk_mock
sys.modules["tkinter.ttk"] = MagicMock()
sys.modules["tkinter.messagebox"] = MagicMock()

from main import CalculatorModel, CalculatorController


class TestCalculatorModel:
    """计算器模型测试。"""

    def test_initialization(self) -> None:
        """测试模型初始化。"""
        model = CalculatorModel()
        assert model.expression == ""
        assert model.history == []

    def test_add_to_expression(self) -> None:
        """测试追加表达式。"""
        model = CalculatorModel()
        model.add_to_expression("1")
        model.add_to_expression("+")
        model.add_to_expression("2")
        assert model.expression == "1+2"

    def test_clear(self) -> None:
        """测试清空表达式。"""
        model = CalculatorModel()
        model.add_to_expression("123")
        model.clear()
        assert model.expression == ""

    def test_backspace(self) -> None:
        """测试退格。"""
        model = CalculatorModel()
        model.add_to_expression("123")
        model.backspace()
        assert model.expression == "12"

    def test_evaluate_simple(self) -> None:
        """测试简单计算。"""
        model = CalculatorModel()
        model.add_to_expression("2+3")
        result = model.evaluate()
        assert result == "5"

    def test_evaluate_multiplication(self) -> None:
        """测试乘法。"""
        model = CalculatorModel()
        model.add_to_expression("4×5")
        result = model.evaluate()
        assert result == "20"

    def test_evaluate_division(self) -> None:
        """测试除法。"""
        model = CalculatorModel()
        model.add_to_expression("10÷2")
        result = model.evaluate()
        assert result == "5"

    def test_evaluate_power(self) -> None:
        """测试幂运算。"""
        model = CalculatorModel()
        model.add_to_expression("2^3")
        result = model.evaluate()
        assert result == "8"

    def test_evaluate_sqrt(self) -> None:
        """测试平方根。"""
        model = CalculatorModel()
        model.add_to_expression("sqrt(16)")
        result = model.evaluate()
        assert result == "4"

    def test_evaluate_sin(self) -> None:
        """测试正弦函数。"""
        model = CalculatorModel()
        model.add_to_expression("sin(0)")
        result = model.evaluate()
        assert result == "0"

    def test_evaluate_parentheses(self) -> None:
        """测试括号运算。"""
        model = CalculatorModel()
        model.add_to_expression("(2+3)×4")
        result = model.evaluate()
        assert result == "20"

    def test_evaluate_empty(self) -> None:
        """测试空表达式。"""
        model = CalculatorModel()
        result = model.evaluate()
        assert result is None

    def test_history(self) -> None:
        """测试历史记录。"""
        model = CalculatorModel()
        model.add_to_expression("2+2")
        model.evaluate()
        history = model.get_history()
        assert len(history) == 1
        assert "2+2 = 4" in history[0]

    def test_clear_history(self) -> None:
        """测试清空历史。"""
        model = CalculatorModel()
        model.add_to_expression("1+1")
        model.evaluate()
        model.clear_history()
        assert model.get_history() == []