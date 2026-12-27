import ast

from analyzer.structure import StructuralAnalyzer


def analyze_code(code):
    tree = ast.parse(code)
    analyzer = StructuralAnalyzer()
    return analyzer.analyze(tree)


class TestStructuralAnalyzer:

    # ==========================================
    # BASIC TESTS
    # ==========================================

    def test_function_detection(self):
        result = analyze_code("""
def calculate(x):
    return x * 2
""")
        assert "calculate" in result["functions"]

    def test_class_detection(self):
        result = analyze_code("""
class Student:
    pass
""")
        assert "Student" in result["classes"]

    def test_loop_detection(self):
        result = analyze_code("""
for i in range(5):
    print(i)

while True:
    break
""")
        assert len(result["loops"]) >= 2

    def test_condition_detection(self):
        result = analyze_code("""
if x > 10:
    print("High")
else:
    print("Low")
""")
        assert len(result["conditions"]) >= 1

    def test_function_call_detection(self):
        result = analyze_code("""
def calculate():
    return 10

calculate()
""")
        assert "calculate" in result["function_calls"]

    def test_import_detection(self):
        result = analyze_code("""
import math
from os import path
""")
        assert len(result["imports"]) >= 2

    # ==========================================
    # INTERMEDIATE TESTS
    # ==========================================

    def test_nested_functions(self):
        result = analyze_code("""
def outer():
    def inner():
        return 10

    return inner()
""")
        assert "outer" in result["functions"]
        assert "inner" in result["functions"]

    def test_class_methods(self):
        result = analyze_code("""
class Calculator:

    def add(self, a, b):
        return a + b

    def multiply(self, a, b):
        return a * b
""")
        assert "Calculator" in result["classes"]
        assert "add" in result["functions"]
        assert "multiply" in result["functions"]

    def test_nested_conditions_and_elif(self):
        result = analyze_code("""
if x > 10:
    if y > 5:
        result = 1
    else:
        result = 2
elif x == 10:
    result = 3
else:
    result = 4
""")
        assert len(result["conditions"]) >= 3

    def test_comprehension_variables(self):
        result = analyze_code("""
numbers = [1, 2, 3, 4, 5]
squares = [x * x for x in numbers]
""")
        assert "numbers" in result["variables"]
        assert "squares" in result["variables"]

    def test_augmented_assignments(self):
        result = analyze_code("""
total = 0
total += 10
total *= 2
""")
        assert "total" in result["variables"]

    def test_tuple_unpacking(self):
        result = analyze_code("""
a, b, *remaining = [1, 2, 3, 4]
""")
        assert "a" in result["variables"]
        assert "b" in result["variables"]

    # ==========================================
    # ADVANCED TESTS
    # ==========================================

    def test_exception_handling(self):
        result = analyze_code("""
try:
    value = int("10")
except ValueError:
    value = 0
else:
    value += 5
finally:
    print(value)
""")
        assert "value" in result["variables"]

    def test_multiple_decorated_functions(self):
        result = analyze_code("""
def decorator(func):
    return func

@decorator
def first():
    return 1

@decorator
def second():
    return 2
""")
        assert "decorator" in result["functions"]
        assert "first" in result["functions"]
        assert "second" in result["functions"]

    def test_generators(self):
        result = analyze_code("""
def generate_numbers(n):
    for i in range(n):
        yield i
""")
        assert "generate_numbers" in result["functions"]
        assert len(result["loops"]) >= 1

    def test_with_statement(self):
        result = analyze_code("""
with open("data.txt") as file:
    content = file.read()
""")
        assert "content" in result["variables"]

    def test_match_statement(self):
        result = analyze_code("""
match command:
    case "start":
        result = 1
    case "stop":
        result = 0
    case _:
        result = -1
""")
        assert "result" in result["variables"]

    def test_walrus_operator(self):
        result = analyze_code("""
if (value := 10) > 5:
    result = value
""")
        assert "result" in result["variables"]

    # ==========================================
    # STRESS TEST
    # ==========================================

    def test_complex_python_program(self):
        code = """
import math as mathematics

class DataProcessor:

    multiplier = 2

    def __init__(self, values):
        self.values = values
        self.last_result = None

    def process(self, threshold):

        result = 0

        try:
            for index, value in enumerate(self.values):

                if value > threshold:
                    result += value * self.multiplier

                elif value == threshold:
                    continue

                else:
                    result -= value

        except TypeError:
            return -1

        else:
            self.last_result = result

        finally:
            print("Processing completed")

        return result


def calculate(numbers):

    processor = DataProcessor(numbers)

    return processor.process(10)


values = [10, 20, 30, 40]
answer = calculate(values)
"""

        result = analyze_code(code)

        assert "DataProcessor" in result["classes"]
        assert "process" in result["functions"]
        assert "calculate" in result["functions"]
        assert "answer" in result["variables"]
        assert len(result["loops"]) >= 1
        assert len(result["conditions"]) >= 1
        assert len(result["imports"]) >= 1
