from src.code_analyzer import analyze_code
from src.algorithm_detector import detect_algorithm
from src.complexity_analyzer import analyze_complexity
from src.documentation_generator import generate_documentation


def get_analysis(code):
    analysis = analyze_code(code)

    algorithm_result = detect_algorithm(code)
    complexity_result = analyze_complexity(code)

    analysis["algorithm"] = algorithm_result["algorithm"]

    analysis.update(complexity_result)

    return analysis


def test_documentation_contains_function_name():
    code = """
def square(x):
    return x * x
"""

    analysis = get_analysis(code)

    documentation = generate_documentation(code, analysis)

    assert "square" in documentation


def test_documentation_contains_source_code():
    code = """
def square(x):
    return x * x
"""

    analysis = get_analysis(code)

    documentation = generate_documentation(code, analysis)

    assert "def square(x):" in documentation


def test_documentation_contains_parameters():
    code = """
def add_numbers(a, b):
    return a + b
"""

    analysis = get_analysis(code)

    documentation = generate_documentation(code, analysis)

    assert "a" in documentation
    assert "b" in documentation


def test_documentation_contains_algorithm():
    code = """
def sort_numbers(numbers):
    return sorted(numbers)
"""

    analysis = get_analysis(code)

    documentation = generate_documentation(code, analysis)

    assert "Sorting Algorithm" in documentation


def test_documentation_contains_complexity():
    code = """
def square(x):
    return x * x
"""

    analysis = get_analysis(code)

    documentation = generate_documentation(code, analysis)

    assert "O(1)" in documentation


def test_documentation_contains_io_section():
    code = """
def square(x):
    return x * x
"""

    analysis = get_analysis(code)

    documentation = generate_documentation(code, analysis)

    assert "INPUT" in documentation
    assert "PROCESSING" in documentation
    assert "OUTPUT" in documentation