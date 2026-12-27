import ast
import pytest

from analyzer.parser import PythonParser


class TestPythonParser:

    def test_valid_python_code(self):
        code = """
x = 10
y = 20
result = x + y
"""
        parser = PythonParser(code)
        tree = parser.parse()

        assert tree is not None
        assert isinstance(tree, ast.Module)

    def test_empty_file(self):
        parser = PythonParser("")
        tree = parser.parse()

        assert tree is not None
        assert isinstance(tree, ast.Module)

    def test_comments_only_file(self):
        code = """
# First comment
# Second comment
"""
        parser = PythonParser(code)
        tree = parser.parse()

        assert tree is not None

    def test_invalid_syntax(self, capsys):
        code = "def calculate(:"

        parser = PythonParser(code)
        tree = parser.parse()

        assert tree is None
        assert "Syntax Error" in capsys.readouterr().out

    def test_nested_functions(self):
        code = """
def outer():
    def inner():
        return 10
    return inner()
"""
        parser = PythonParser(code)

        assert parser.parse() is not None

    def test_class_with_methods(self):
        code = """
class Calculator:
    def add(self, a, b):
        return a + b
"""
        parser = PythonParser(code)

        assert parser.parse() is not None

    def test_async_function(self):
        code = """
async def fetch_data():
    return 100
"""
        parser = PythonParser(code)

        assert parser.parse() is not None

    def test_decorators_and_default_arguments(self):
        code = """
def decorator(func):
    return func

@decorator
def calculate(x=10, *args, **kwargs):
    return x
"""
        parser = PythonParser(code)

        assert parser.parse() is not None

    def test_match_statement(self):
        code = """
match value:
    case 1:
        result = "one"
    case _:
        result = "other"
"""
        parser = PythonParser(code)

        assert parser.parse() is not None

    def test_walrus_operator(self):
        code = """
if (value := 10) > 5:
    result = value
"""
        parser = PythonParser(code)

        assert parser.parse() is not None
