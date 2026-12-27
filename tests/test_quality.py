import pytest

from analyzer.quality import QualityAnalyzer


def analyze(code):
    return QualityAnalyzer(code).analyze()


def categories(result):
    return {
        item["category"]
        for item in result["diagnostics"]
    }


def find_diagnostics(result, category):
    return [
        item
        for item in result["diagnostics"]
        if item["category"] == category
    ]


# ============================================================
# BASIC UNUSED VARIABLE TESTS
# ============================================================

def test_unused_variable():
    result = analyze("""
x = 10
""")

    assert "unused_variable" in categories(result)


def test_used_variable():
    result = analyze("""
x = 10
print(x)
""")

    assert "unused_variable" not in categories(result)


def test_multiple_unused_variables():
    result = analyze("""
a = 10
b = 20
c = 30
""")

    unused = find_diagnostics(result, "unused_variable")

    assert {item["name"] for item in unused} == {
        "a", "b", "c"
    }


def test_variable_used_in_expression():
    result = analyze("""
a = 10
b = a + 5
print(b)
""")

    assert "unused_variable" not in categories(result)


def test_variable_used_in_condition():
    result = analyze("""
temperature = 35

if temperature > 30:
    print("Hot")
""")

    assert "unused_variable" not in categories(result)


# ============================================================
# UNUSED PARAMETER TESTS
# ============================================================

def test_unused_function_parameter():
    result = analyze("""
def calculate(a, b):
    return a
""")

    unused = find_diagnostics(result, "unused_parameter")

    assert any(item["name"] == "b" for item in unused)
    assert not any(item["name"] == "a" for item in unused)


def test_all_parameters_used():
    result = analyze("""
def calculate(a, b):
    return a + b
""")

    assert "unused_parameter" not in categories(result)


def test_underscore_parameter_is_ignored():
    result = analyze("""
def process(_unused, value):
    return value
""")

    unused = find_diagnostics(result, "unused_parameter")

    assert not any(item["name"] == "_unused" for item in unused)


def test_keyword_only_parameter():
    result = analyze("""
def process(*, first, second):
    return first
""")

    unused = find_diagnostics(result, "unused_parameter")

    assert any(item["name"] == "second" for item in unused)


def test_variadic_parameters():
    result = analyze("""
def process(*args, **kwargs):
    return len(args)
""")

    unused = find_diagnostics(result, "unused_parameter")

    assert any(item["name"] == "kwargs" for item in unused)


# ============================================================
# UNUSED IMPORT TESTS
# ============================================================

def test_unused_import():
    result = analyze("""
import math
""")

    assert "unused_import" in categories(result)


def test_used_import():
    result = analyze("""
import math

print(math.sqrt(25))
""")

    assert "unused_import" not in categories(result)


def test_unused_from_import():
    result = analyze("""
from math import sqrt
""")

    assert "unused_import" in categories(result)


def test_aliased_import():
    result = analyze("""
import math as mathematics

print(mathematics.sqrt(16))
""")

    assert "unused_import" not in categories(result)


def test_multiple_imports():
    result = analyze("""
import math
import os

print(math.sqrt(9))
""")

    unused = find_diagnostics(result, "unused_import")

    assert any(item["name"] == "os" for item in unused)
    assert not any(item["name"] == "math" for item in unused)


# ============================================================
# UNUSED FUNCTION AND CLASS TESTS
# ============================================================

def test_unused_function():
    result = analyze("""
def calculate():
    return 10
""")

    assert "unused_function" in categories(result)


def test_referenced_function():
    result = analyze("""
def calculate():
    return 10

calculate()
""")

    assert "unused_function" not in categories(result)


def test_unused_class():
    result = analyze("""
class Calculator:
    pass
""")

    assert "unused_class" in categories(result)


def test_referenced_class():
    result = analyze("""
class Calculator:
    pass

obj = Calculator()
""")

    assert "unused_class" not in categories(result)


def test_function_referenced_inside_another_function():
    result = analyze("""
def helper():
    return 10

def main():
    return helper()
""")

    unused = find_diagnostics(result, "unused_function")

    # helper is referenced by main.
    assert not any(
        item["name"] == "helper"
        for item in unused
    )

    # main is never called.
    assert any(
        item["name"] == "main"
        for item in unused
    )


# ============================================================
# OVERWRITTEN ASSIGNMENT TESTS
# ============================================================

def test_overwritten_assignment():
    result = analyze("""
x = 10
x = 20
print(x)
""")

    overwritten = find_diagnostics(
        result,
        "overwritten_assignment"
    )

    assert any(item["name"] == "x" for item in overwritten)


def test_assignment_read_before_reassignment():
    result = analyze("""
x = 10
print(x)
x = 20
print(x)
""")

    overwritten = find_diagnostics(
        result,
        "overwritten_assignment"
    )

    assert not any(item["name"] == "x" for item in overwritten)


def test_self_referential_reassignment():
    result = analyze("""
x = 10
x = x + 5
print(x)
""")

    overwritten = find_diagnostics(
        result,
        "overwritten_assignment"
    )

    assert not any(item["name"] == "x" for item in overwritten)


def test_multiple_reassignments():
    result = analyze("""
x = 1
x = 2
x = 3
print(x)
""")

    overwritten = find_diagnostics(
        result,
        "overwritten_assignment"
    )

    assert len([
        item for item in overwritten
        if item["name"] == "x"
    ]) >= 1


# ============================================================
# UNREACHABLE CODE TESTS
# ============================================================

def test_unreachable_after_return():
    result = analyze("""
def calculate():
    return 10
    print("unreachable")
""")

    assert "unreachable_code" in categories(result)


def test_unreachable_after_raise():
    result = analyze("""
def calculate():
    raise ValueError("error")
    print("unreachable")
""")

    assert "unreachable_code" in categories(result)


def test_unreachable_after_break():
    result = analyze("""
for i in range(10):
    break
    print(i)
""")

    assert "unreachable_code" in categories(result)


def test_unreachable_after_continue():
    result = analyze("""
for i in range(10):
    continue
    print(i)
""")

    assert "unreachable_code" in categories(result)


def test_reachable_code_after_conditional_return():
    result = analyze("""
def calculate(value):
    if value > 0:
        return value

    print("still reachable")
""")

    unreachable = find_diagnostics(
        result,
        "unreachable_code"
    )

    assert not any(
        item["line"] == 6
        for item in unreachable
    )


def test_unreachable_after_both_branches_terminate():
    result = analyze("""
def calculate(value):
    if value > 0:
        return 1
    else:
        return 0

    print("unreachable")
""")

    assert "unreachable_code" in categories(result)


# ============================================================
# SCOPE AND SHADOWING TESTS
# ============================================================

def test_separate_function_scopes():
    result = analyze("""
def first():
    x = 10
    return x

def second():
    x = 20
    return x
""")

    assert "unused_variable" not in categories(result)


def test_nested_function_variable_shadowing():
    result = analyze("""
def outer():
    value = 10

    def inner():
        value = 20
        print(value)

    inner()
""")

    unused = find_diagnostics(result, "unused_variable")

    assert any(
        item["name"] == "value"
        and item["line"] == 3
        for item in unused
    )


def test_class_method_variable_scope():
    result = analyze("""
class Calculator:
    def first(self):
        value = 10
        return value

    def second(self):
        value = 20
        return value
""")

    assert "unused_variable" not in categories(result)


def test_nested_function_reads_outer_variable():
    result = analyze("""
def outer():
    value = 10

    def inner():
        return value

    return inner()
""")

    unused = find_diagnostics(result, "unused_variable")

    assert not any(
        item["name"] == "value"
        and item["line"] == 2
        for item in unused
    )


def test_same_function_name_in_different_scopes():
    result = analyze("""
def first():
    def helper():
        return 1

    return helper()

def second():
    def helper():
        return 2

    return helper()
""")

    unused = find_diagnostics(result, "unused_function")

    assert not any(
        item["name"] == "helper"
        for item in unused
    )


# ============================================================
# AUGMENTED ASSIGNMENT TESTS
# ============================================================

def test_augmented_assignment_reads_previous_value():
    result = analyze("""
total = 10
total += 5
print(total)
""")

    overwritten = find_diagnostics(
        result,
        "overwritten_assignment"
    )

    assert not any(
        item["name"] == "total"
        for item in overwritten
    )


def test_augmented_assignment_with_unused_variable():
    result = analyze("""
total = 10
total += 5
""")

    assert "unused_variable" in categories(result)


# ============================================================
# COMPLEX REAL-WORLD STYLE TESTS
# ============================================================

def test_data_processing_function():
    result = analyze("""
def calculate_average(numbers):
    total = 0

    for number in numbers:
        total += number

    if not numbers:
        return 0

    average = total / len(numbers)

    return average
""")

    assert "unused_function" in categories(result)

    unused_variables = find_diagnostics(
        result,
        "unused_variable"
    )

    assert not any(
        item["name"] in {"total", "number", "average"}
        for item in unused_variables
    )


def test_class_with_multiple_methods():
    result = analyze("""
class Student:
    def __init__(self, name, marks):
        self.name = name
        self.marks = marks

    def calculate_grade(self):
        average = sum(self.marks) / len(self.marks)

        if average >= 90:
            return "A"

        if average >= 75:
            return "B"

        return "C"

student = Student("Alex", [90, 85, 95])
print(student.calculate_grade())
""")

    assert "unused_class" not in categories(result)
    assert "unused_function" not in categories(result)


def test_exception_handling_program():
    result = analyze("""
def read_number(value):
    try:
        number = int(value)
    except ValueError:
        return None
    else:
        return number
""")

    unused_variables = find_diagnostics(
        result,
        "unused_variable"
    )

    assert not any(
        item["name"] == "number"
        for item in unused_variables
    )


def test_comprehension_variable():
    result = analyze("""
numbers = [1, 2, 3, 4, 5]

squares = [
    number * number
    for number in numbers
]

print(squares)
""")

    unused = find_diagnostics(
        result,
        "unused_variable"
    )

    assert not any(
        item["name"] == "number"
        for item in unused
    )


# ============================================================
# RESULT STRUCTURE TESTS
# ============================================================

def test_result_structure():
    result = analyze("""
x = 10
""")

    assert "diagnostics" in result
    assert "summary" in result
    assert "total_issues" in result

    assert isinstance(result["diagnostics"], list)
    assert isinstance(result["summary"], dict)
    assert isinstance(result["total_issues"], int)


def test_diagnostic_structure():
    result = analyze("""
x = 10
""")

    assert result["diagnostics"]

    diagnostic = result["diagnostics"][0]

    assert "category" in diagnostic
    assert "name" in diagnostic
    assert "message" in diagnostic
    assert "line" in diagnostic
    assert "severity" in diagnostic


def test_summary_matches_diagnostics():
    result = analyze("""
x = 10
y = 20
""")

    assert sum(result["summary"].values()) == (
        result["total_issues"]
    )


def test_diagnostics_are_sorted_by_line():
    result = analyze("""
x = 10
y = 20

def calculate():
    return 10
""")

    lines = [
        item["line"]
        for item in result["diagnostics"]
    ]

    assert lines == sorted(lines)