"""Tests for validation utilities."""


from src.validation.ast_check import validate_python_syntax


class TestPythonSyntaxValidation:
    def test_valid_code(self):
        code = """
def test_add():
    assert 1 + 1 == 2
"""
        result = validate_python_syntax(code)
        assert result.startswith("valid")

    def test_syntax_error(self):
        code = """
def test_add(
    assert 1 + 1 == 2
"""
        result = validate_python_syntax(code)
        assert result.startswith("syntax_error")

    def test_empty_code(self):
        result = validate_python_syntax("")
        assert result.startswith("valid")

    def test_complex_valid_code(self):
        code = """
import pytest
from unittest.mock import patch, MagicMock

class TestCalculator:
    @pytest.mark.parametrize("a,b,expected", [
        (1, 2, 3),
        (0, 0, 0),
        (-1, 1, 0),
    ])
    def test_add(self, a, b, expected):
        assert a + b == expected

    def test_divide_by_zero(self):
        with pytest.raises(ZeroDivisionError):
            1 / 0
"""
        result = validate_python_syntax(code)
        assert result.startswith("valid")

    def test_invalid_indentation(self):
        code = """
def test_something():
assert True
"""
        result = validate_python_syntax(code)
        assert result.startswith("syntax_error")
