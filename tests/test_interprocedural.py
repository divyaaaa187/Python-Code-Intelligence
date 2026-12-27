import ast
import pytest

from analyzer.data_flow import DataFlowAnalyzer
from analyzer.interprocedural import InterproceduralAnalyzer


# ==========================================================
# HELPERS
# ==========================================================

def analyze_code(code):
    tree = ast.parse(code)

    data_flow = DataFlowAnalyzer()
    data_flow_results = data_flow.analyze(tree)

    interprocedural = InterproceduralAnalyzer(data_flow_results)
    result = interprocedural.analyze()

    return data_flow_results, result


def get_call_graph(result):
    return result["call_graph"]


def get_dependency(result, variable, scope=None):
    matches = [
        item
        for item in result["variable_dependency_chains"]
        if item["variable"] == variable
        and (scope is None or item["scope"] == scope)
    ]

    assert len(matches) == 1, (
        f"Expected one dependency record for {variable}, "
        f"found {len(matches)}"
    )

    return matches[0]


# ==========================================================
# 1. BASIC CALL GRAPH
# ==========================================================

def test_single_function_call():
    _, result = analyze_code("""
def calculate(a, b):
    return a + b

def main():
    x = 10
    y = 20
    answer = calculate(x, y)
""")

    graph = get_call_graph(result)

    assert "calculate" in graph
    assert "main" in graph

    assert "calculate" in graph["main"]


def test_function_without_calls():
    _, result = analyze_code("""
def calculate(a, b):
    return a + b
""")

    graph = get_call_graph(result)

    assert graph["calculate"] == []


def test_multiple_function_calls():
    _, result = analyze_code("""
def add(a, b):
    return a + b

def multiply(a, b):
    return a * b

def main():
    x = add(2, 3)
    y = multiply(4, 5)
""")

    graph = get_call_graph(result)

    assert set(graph["main"]) == {"add", "multiply"}


def test_call_edges_contain_correct_scopes():
    _, result = analyze_code("""
def calculate(value):
    return value * 2

def main():
    number = 10
    answer = calculate(number)
""")

    edges = result["call_edges"]

    assert len(edges) == 1

    edge = edges[0]

    assert edge["caller"] == "main"
    assert edge["callee"] == "calculate"
    assert edge["caller_scope"] == "module.main"
    assert edge["callee_scope"] == "module.calculate"


# ==========================================================
# 2. PARAMETER MAPPING
# ==========================================================

def test_function_parameter_mapping():
    data_flow, result = analyze_code("""
def calculate(a, b):
    return a + b

def main():
    x = 10
    y = 20
    answer = calculate(x, y)
""")

    calls = data_flow["function_calls"]

    assert len(calls) == 1

    bindings = calls[0]["parameter_bindings"]

    assert bindings == {
        "a": "x",
        "b": "y"
    }


def test_parameter_mapping_with_different_names():
    data_flow, _ = analyze_code("""
def process(first, second):
    return first - second

def main():
    height = 100
    width = 50
    answer = process(height, width)
""")

    calls = data_flow["function_calls"]

    assert calls[0]["parameter_bindings"] == {
        "first": "height",
        "second": "width"
    }


def test_keyword_argument_mapping():
    data_flow, _ = analyze_code("""
def calculate(a, b):
    return a + b

def main():
    x = 10
    y = 20
    answer = calculate(b=y, a=x)
""")

    calls = data_flow["function_calls"]

    assert len(calls) == 1

    assert calls[0]["parameter_bindings"] == {
        "a": "x",
        "b": "y"
    }


# ==========================================================
# 3. RETURN DEPENDENCIES
# ==========================================================

def test_return_dependencies_trace_to_arguments():
    _, result = analyze_code("""
def calculate(a, b):
    total = a + b
    return total

def main():
    x = 10
    y = 20
    answer = calculate(x, y)
""")

    dependencies = result["interprocedural_dependencies"]

    assert len(dependencies) == 1

    assert set(
        dependencies[0]["return_dependencies"]
    ) == {"x", "y"}


def test_direct_parameter_return():
    _, result = analyze_code("""
def identity(value):
    return value

def main():
    number = 100
    answer = identity(number)
""")

    dependencies = result["interprocedural_dependencies"]

    assert len(dependencies) == 1

    assert "number" in dependencies[0]["return_dependencies"]


def test_return_from_chained_assignments():
    _, result = analyze_code("""
def calculate(a):
    first = a + 10
    second = first * 2
    return second

def main():
    x = 5
    answer = calculate(x)
""")

    dependencies = result["interprocedural_dependencies"]

    assert len(dependencies) == 1

    assert "x" in dependencies[0]["return_dependencies"]


# ==========================================================
# 4. VARIABLE DEPENDENCY CHAINS
# ==========================================================

def test_direct_variable_dependencies():
    _, result = analyze_code("""
def main():
    a = 10
    b = 20
    total = a + b
""")

    dependency = get_dependency(
        result,
        "total",
        "module.main"
    )

    assert set(dependency["direct_dependencies"]) == {
        "a",
        "b"
    }

    assert set(dependency["complete_dependencies"]) == {
        "a",
        "b"
    }


def test_interprocedural_dependency_propagation():
    _, result = analyze_code("""
def calculate(a, b):
    total = a + b
    return total

def main():
    x = 10
    y = 20

    answer = calculate(x, y)
    result = answer * 2
""")

    dependency = get_dependency(
        result,
        "result",
        "module.main"
    )

    # The final result should ultimately depend on
    # the original caller variables.
    assert set(dependency["complete_dependencies"]) == {
        "x",
        "y"
    }


def test_function_call_result_dependency():
    _, result = analyze_code("""
def square(number):
    return number * number

def main():
    x = 5
    answer = square(x)
""")

    dependency = get_dependency(
        result,
        "answer",
        "module.main"
    )

    assert "x" in dependency["complete_dependencies"]


# ==========================================================
# 5. MULTIPLE CALLS AND FUNCTIONS
# ==========================================================

def test_same_function_called_multiple_times():
    data_flow, result = analyze_code("""
def square(number):
    return number * number

def main():
    a = 5
    b = 10

    first = square(a)
    second = square(b)
""")

    graph = get_call_graph(result)

    assert "square" in graph["main"]

    square_calls = [
        call for call in data_flow["function_calls"]
        if call["function"] == "square"
    ]

    assert len(square_calls) == 2


def test_function_call_chain():
    _, result = analyze_code("""
def first(value):
    return value + 10

def second(value):
    return value * 2

def main():
    x = 5
    a = first(x)
    b = second(a)
""")

    graph = get_call_graph(result)

    assert "first" in graph["main"]
    assert "second" in graph["main"]


def test_three_level_call_graph():
    _, result = analyze_code("""
def first(x):
    return x + 1

def second(x):
    return first(x) * 2

def third(x):
    return second(x) + 5
""")

    graph = get_call_graph(result)

    assert "first" in graph["second"]
    assert "second" in graph["third"]


# ==========================================================
# 6. RECURSION
# ==========================================================

def test_recursive_function_call_graph():
    _, result = analyze_code("""
def factorial(n):
    if n <= 1:
        return 1

    return n * factorial(n - 1)
""")

    graph = get_call_graph(result)

    assert "factorial" in graph["factorial"]


def test_mutually_recursive_functions():
    _, result = analyze_code("""
def is_even(n):
    if n == 0:
        return True
    return is_odd(n - 1)

def is_odd(n):
    if n == 0:
        return False
    return is_even(n - 1)
""")

    graph = get_call_graph(result)

    assert "is_odd" in graph["is_even"]
    assert "is_even" in graph["is_odd"]


# ==========================================================
# 7. FUNCTION DEFINITION ORDER
# ==========================================================

def test_function_called_before_its_definition():
    data_flow, result = analyze_code("""
def main():
    value = 10
    answer = calculate(value)
    return answer

def calculate(number):
    return number * 2
""")

    calls = data_flow["function_calls"]

    assert len(calls) == 1

    assert calls[0]["resolved"] is True

    assert "calculate" in get_call_graph(result)["main"]


# ==========================================================
# 8. COMPLEX INTEGRATION
# ==========================================================

def test_complex_interprocedural_program():
    _, result = analyze_code("""
def preprocess(values):
    total = sum(values)
    count = len(values)
    return total, count


def calculate_average(total, count):
    if count == 0:
        return 0

    average = total / count
    return average


def normalize(value):
    result = value * 100
    return result


def main():
    numbers = [10, 20, 30]

    total, count = preprocess(numbers)
    average = calculate_average(total, count)
    percentage = normalize(average)

    return percentage
""")

    graph = get_call_graph(result)

    assert "preprocess" in graph["main"]
    assert "calculate_average" in graph["main"]
    assert "normalize" in graph["main"]

    assert "sum" not in graph["main"]


def test_analyzer_handles_multiple_programs():
    first_data_flow, _ = analyze_code("""
def first():
    return 10
""")

    second_data_flow, second_result = analyze_code("""
def second():
    return 20
""")

    assert "first" in first_data_flow["function_definitions"]

    assert "first" not in second_data_flow["function_definitions"]

    assert "second" in second_data_flow["function_definitions"]

    assert "second" in second_result["call_graph"]

# ==========================================================
# 7. SCOPE-AWARE FUNCTION RESOLUTION
# ==========================================================

def test_nested_function_call():
    _, result = analyze_code("""
def outer():
    def inner():
        return 10

    def process():
        return inner()

    return process()
""")

    graph = get_call_graph(result)

    assert "process" in graph["outer"]
    assert "inner" in graph["process"]


def test_nested_forward_function_call():
    data_flow, result = analyze_code("""
def outer():
    def first():
        return second()

    def second():
        return 100

    return first()
""")

    calls = data_flow["function_calls"]

    nested_call = next(
        call for call in calls
        if call["function"] == "second"
    )

    assert nested_call["resolved"] is True
    assert nested_call["callee_scope"] == "module.outer.second"


def test_same_method_name_in_different_classes():
    data_flow, result = analyze_code("""
class Calculator:
    def calculate(self, value):
        return value + 10

class Multiplier:
    def calculate(self, value):
        return value * 10
""")

    definitions = data_flow["function_definitions"]

    calculate_definitions = [
        info for info in definitions.values()
        if info["function_name"] == "calculate"
    ]

    scopes = {
        info["scope"]
        for info in calculate_definitions
    }

    assert "module.Calculator.calculate" in scopes
    assert "module.Multiplier.calculate" in scopes


def test_self_method_call_resolution():
    data_flow, _ = analyze_code("""
class Calculator:
    def calculate(self, value):
        return value + 10

    def process(self, number):
        return self.calculate(number)
""")

    call = next(
        call for call in data_flow["function_calls"]
        if call["function"] == "self.calculate"
    )

    assert call["resolved"] is True
    assert call["callee_scope"] == "module.Calculator.calculate"


def test_class_name_method_call_resolution():
    data_flow, _ = analyze_code("""
class Calculator:
    def calculate(self, value):
        return value + 10

def main():
    return Calculator.calculate(None, 5)
""")

    call = next(
        call for call in data_flow["function_calls"]
        if call["function"] == "Calculator.calculate"
    )

    assert call["resolved"] is True
    assert call["callee_scope"] == "module.Calculator.calculate"


def test_same_nested_function_name_in_different_functions():
    data_flow, _ = analyze_code("""
def first():
    def helper():
        return 10

    return helper()

def second():
    def helper():
        return 20

    return helper()
""")

    helper_definitions = [
        info
        for info in data_flow["function_definitions"].values()
        if info["function_name"] == "helper"
    ]

    scopes = {
        info["scope"]
        for info in helper_definitions
    }

    assert "module.first.helper" in scopes
    assert "module.second.helper" in scopes