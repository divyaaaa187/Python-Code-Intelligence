import ast
from pprint import pprint

from analyzer.data_flow import DataFlowAnalyzer
from analyzer.interprocedural import InterproceduralAnalyzer


def run_analysis(title, code):
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)

    tree = ast.parse(code)

    analyzer = DataFlowAnalyzer()
    data = analyzer.analyze(tree)

    interprocedural = InterproceduralAnalyzer(data)
    result = interprocedural.analyze()

    print("\nFUNCTION DEFINITIONS:")
    pprint(data.get("function_definitions"))

    print("\nFUNCTION CALLS:")
    pprint(data.get("function_calls"))

    print("\nCALL GRAPH:")
    pprint(result.get("call_graph"))

    print("\nCALL EDGES:")
    pprint(result.get("call_edges"))

    print("\nVARIABLE DEPENDENCY CHAINS:")
    pprint(result.get("variable_dependency_chains"))

    print("\nINTERPROCEDURAL DEPENDENCIES:")
    pprint(result.get("interprocedural_dependencies"))


# CASE 1: Direct dependencies
run_analysis(
    "CASE 1 - DIRECT DEPENDENCIES",
    """
def main():
    a = 10
    b = 20
    total = a + b
"""
)


# CASE 2: Interprocedural dependency propagation
run_analysis(
    "CASE 2 - INTERPROCEDURAL PROPAGATION",
    """
def calculate(a, b):
    total = a + b
    return total

def main():
    x = 10
    y = 20
    answer = calculate(x, y)
    result = answer * 2
"""
)


# CASE 3: Mutual recursion
run_analysis(
    "CASE 3 - MUTUAL RECURSION",
    """
def is_even(n):
    if n == 0:
        return True
    return is_odd(n - 1)

def is_odd(n):
    if n == 0:
        return False
    return is_even(n - 1)
"""
)


# CASE 4: Function called before definition
run_analysis(
    "CASE 4 - FORWARD FUNCTION CALL",
    """
def main():
    value = 10
    answer = calculate(value)
    return answer

def calculate(number):
    return number * 2
"""
)
