import ast
import pytest

from analyzer.complexity import ComplexityAnalyzer


def analyze_code(code):
    tree = ast.parse(code)
    analyzer = ComplexityAnalyzer()
    return analyzer.analyze(tree)


class TestComplexityAnalyzer:

    # --------------------------------------------------
    # BASIC TIME COMPLEXITY
    # --------------------------------------------------

    def test_constant_time_function(self):
        code = """
def calculate(a, b):
    result = a + b
    return result
"""
        result = analyze_code(code)

        assert result["estimated_time_complexity"] == "O(1)"
        assert result["maximum_loop_depth"] == 0
        assert result["total_loops"] == 0

    def test_single_loop_linear_complexity(self):
        code = """
def calculate(numbers):
    total = 0

    for number in numbers:
        total += number

    return total
"""
        result = analyze_code(code)

        assert result["estimated_time_complexity"] == "O(n)"
        assert result["maximum_loop_depth"] == 1
        assert result["total_loops"] == 1

    # --------------------------------------------------
    # SEQUENTIAL AND NESTED LOOPS
    # --------------------------------------------------

    def test_sequential_loops_are_linear(self):
        code = """
def process(first, second):

    for item in first:
        print(item)

    for item in second:
        print(item)
"""
        result = analyze_code(code)

        assert result["total_loops"] == 2
        assert result["maximum_loop_depth"] == 1
        assert result["estimated_time_complexity"] == "O(n)"

    def test_nested_loops_are_quadratic(self):
        code = """
def process(matrix):

    for row in matrix:
        for value in row:
            print(value)
"""
        result = analyze_code(code)

        assert result["total_loops"] == 2
        assert result["maximum_loop_depth"] == 2
        assert result["estimated_time_complexity"] == "O(n^2)"

    def test_three_level_nested_loops(self):
        code = """
def process(data):

    for first in data:
        for second in first:
            for third in second:
                print(third)
"""
        result = analyze_code(code)

        assert result["total_loops"] == 3
        assert result["maximum_loop_depth"] == 3
        assert result["estimated_time_complexity"] == "O(n^3)"

    def test_mixed_sequential_and_nested_loops(self):
        code = """
def process(data):

    for item in data:
        print(item)

    for row in data:
        for value in row:
            print(value)
"""
        result = analyze_code(code)

        assert result["total_loops"] == 3
        assert result["maximum_loop_depth"] == 2
        assert result["estimated_time_complexity"] == "O(n^2)"

    # --------------------------------------------------
    # CONDITIONAL COMPLEXITY
    # --------------------------------------------------

    def test_simple_condition(self):
        code = """
def classify(number):
    if number > 0:
        return "Positive"

    return "Non-positive"
"""
        result = analyze_code(code)

        assert result["cyclomatic_complexity"] == 2

    def test_multiple_conditions(self):
        code = """
def classify(number):
    if number > 0:
        return "Positive"
    elif number < 0:
        return "Negative"
    else:
        return "Zero"
"""
        result = analyze_code(code)

        assert result["function_complexity"]["classify"]["conditions"] == 2

    def test_boolean_operators(self):
        code = """
def validate(age, income, experience):
    if age >= 18 and income > 30000 and experience >= 2:
        return True

    return False
"""
        result = analyze_code(code)

        assert result["function_complexity"]["validate"]["conditions"] >= 1
        assert result["function_complexity"]["validate"]["cyclomatic_complexity"] >= 2

    def test_nested_conditions(self):
        code = """
def validate(user):
    if user:
        if user.is_active:
            if user.age >= 18:
                return True

    return False
"""
        result = analyze_code(code)

        assert result["function_complexity"]["validate"]["conditions"] == 3

    # --------------------------------------------------
    # OTHER DECISION CONSTRUCTS
    # --------------------------------------------------

    def test_ternary_expression(self):
        code = """
def classify(number):
    result = "Positive" if number > 0 else "Non-positive"
    return result
"""
        result = analyze_code(code)

        assert result["function_complexity"]["classify"]["cyclomatic_complexity"] >= 2

    def test_exception_handlers(self):
        code = """
def read_number(value):
    try:
        return int(value)
    except ValueError:
        return 0
    except TypeError:
        return -1
"""
        result = analyze_code(code)

        assert result["function_complexity"]["read_number"]["cyclomatic_complexity"] >= 3

    def test_match_case_complexity(self):
        code = """
def process(command):
    match command:
        case "start":
            return 1
        case "stop":
            return 2
        case "pause":
            return 3
        case _:
            return 0
"""
        result = analyze_code(code)

        assert result["function_complexity"]["process"]["cyclomatic_complexity"] >= 1

    # --------------------------------------------------
    # FUNCTION-LEVEL ANALYSIS
    # --------------------------------------------------

    def test_multiple_functions_have_separate_complexity(self):
        code = """
def simple():
    return 10


def linear(items):
    for item in items:
        print(item)


def quadratic(matrix):
    for row in matrix:
        for value in row:
            print(value)
"""
        result = analyze_code(code)

        functions = result["function_complexity"]

        assert set(functions.keys()) == {
            "simple",
            "linear",
            "quadratic"
        }

        assert functions["simple"]["loops"] == 0
        assert functions["linear"]["loops"] == 1
        assert functions["quadratic"]["loops"] == 2

        assert functions["simple"]["max_loop_depth"] == 0
        assert functions["linear"]["max_loop_depth"] == 1
        assert functions["quadratic"]["max_loop_depth"] == 2

    def test_function_decision_points(self):
        code = """
def process(items):
    for item in items:
        if item > 0:
            print(item)
"""
        result = analyze_code(code)

        function = result["function_complexity"]["process"]

        assert function["loops"] == 1
        assert function["conditions"] == 1
        assert function["decision_points"] == 2
        assert function["cyclomatic_complexity"] == 3

    # --------------------------------------------------
    # ASYNC AND WHILE LOOPS
    # --------------------------------------------------

    def test_while_loop_complexity(self):
        code = """
def countdown(number):
    while number > 0:
        number -= 1
"""
        result = analyze_code(code)

        assert result["total_loops"] == 1
        assert result["maximum_loop_depth"] == 1
        assert result["estimated_time_complexity"] == "O(n)"

    def test_async_for_loop_complexity(self):
        code = """
async def fetch_all(items):
    for item in items:
        await process(item)
"""
        result = analyze_code(code)

        assert result["total_loops"] == 1
        assert result["maximum_loop_depth"] == 1

    # --------------------------------------------------
    # COMPLEX INTEGRATION TEST
    # --------------------------------------------------

    def test_complex_data_processing_program(self):
        code = """
def analyze_students(students, minimum_marks):

    passed = []
    failed = []

    for student in students:

        if student is None:
            continue

        total = 0

        for mark in student.marks:

            if mark < 0:
                continue

            total += mark

        if total >= minimum_marks:
            passed.append(student)
        else:
            failed.append(student)

    return passed, failed


def search_students(students, target):

    for student in students:

        for subject in student.subjects:

            if subject.name == target:
                return student

    return None
"""
        result = analyze_code(code)

        assert result["total_loops"] == 4
        assert result["maximum_loop_depth"] == 2
        assert result["estimated_time_complexity"] == "O(n^2)"

        functions = result["function_complexity"]

        assert functions["analyze_students"]["loops"] == 2
        assert functions["search_students"]["loops"] == 2

        assert functions["analyze_students"]["max_loop_depth"] == 2
        assert functions["search_students"]["max_loop_depth"] == 2

    # --------------------------------------------------
    # ANALYZER RESET
    # --------------------------------------------------

    def test_analyzer_resets_between_runs(self):
        analyzer = ComplexityAnalyzer()

        first_tree = ast.parse("""
for item in items:
    print(item)
""")

        second_tree = ast.parse("""
def calculate(a, b):
    return a + b
""")

        first_result = analyzer.analyze(first_tree)
        second_result = analyzer.analyze(second_tree)

        assert first_result["total_loops"] == 1
        assert second_result["total_loops"] == 0

        assert second_result["maximum_loop_depth"] == 0
        assert second_result["estimated_time_complexity"] == "O(1)"