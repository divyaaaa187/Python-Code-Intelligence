import ast
from pprint import pprint

from analyzer.data_flow import DataFlowAnalyzer


def inspect(code, title):
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)

    tree = ast.parse(code)

    analyzer = DataFlowAnalyzer()
    data = analyzer.analyze(tree)

    print("\nASSIGNMENTS:")

    for assignment in data.get("assignments", []):
        print("\n-----------------------------------")
        print("TARGETS:")
        pprint(assignment.get("targets"))

        print("VALUE:")
        pprint(assignment.get("value"))

        print("DEPENDENCIES:")
        pprint(assignment.get("dependencies"))

        print("SCOPE:")
        pprint(assignment.get("scope"))

        print("TARGET VERSIONS:")
        pprint(assignment.get("target_versions"))

    print("\nVARIABLE VERSION HISTORY:")

    for item in data.get("variable_version_history", []):
        pprint(item)


inspect(
    """
def main():
    a = 10
    b = 20
    total = a + b
""",
    "CASE 1 - DIRECT DEPENDENCIES"
)


inspect(
    """
def calculate(a, b):
    total = a + b
    return total

def main():
    x = 10
    y = 20
    answer = calculate(x, y)
    result = answer * 2
""",
    "CASE 2 - INTERPROCEDURAL PROPAGATION"
)