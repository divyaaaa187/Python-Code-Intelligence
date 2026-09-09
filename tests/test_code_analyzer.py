from src.code_analyzer import analyze_code


def test_basic_function():
    code = """
def square(x):
    return x * x
"""

    result = analyze_code(code)

    assert "square" in result["functions"]
    assert "x" in result["parameters"]
    assert result["return_statements"] == 1


def test_loop_detection():
    code = """
def calculate_sum(numbers):
    total = 0

    for number in numbers:
        total += number

    return total
"""

    result = analyze_code(code)

    assert result["loops"] == 1
    assert result["return_statements"] == 1


def test_condition_detection():
    code = """
def check_number(x):
    if x > 0:
        return True
    return False
"""

    result = analyze_code(code)

    assert result["conditions"] == 1
    assert result["return_statements"] == 2


def test_function_call_detection():
    code = """
def calculate(numbers):
    result = sum(numbers)
    return result
"""

    result = analyze_code(code)

    assert "sum" in result["function_calls"]


def test_import_detection():
    code = """
import math

def calculate(x):
    return math.sqrt(x)
"""

    result = analyze_code(code)

    assert "math" in result["imports"]