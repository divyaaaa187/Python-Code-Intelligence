import ast
import pytest

from analyzer.control_flow import ControlFlowAnalyzer


def analyze_code(code):
    tree = ast.parse(code)
    analyzer = ControlFlowAnalyzer()
    return analyzer.analyze(tree)


class TestControlFlowAnalyzer:

    # --------------------------------------------------
    # BASIC CONDITIONS
    # --------------------------------------------------

    def test_simple_if_condition(self):
        code = """
if x > 10:
    print("Large")
"""
        result = analyze_code(code)

        assert len(result["conditions"]) == 1
        assert result["conditions"][0]["condition"] == "x > 10"
        assert result["conditions"][0]["has_else"] is False

    def test_if_else_condition(self):
        code = """
if age >= 18:
    status = "Adult"
else:
    status = "Minor"
"""
        result = analyze_code(code)

        assert len(result["conditions"]) == 1
        assert result["conditions"][0]["has_else"] is True

    def test_nested_if_conditions(self):
        code = """
if user:
    if user.is_active:
        if user.age >= 18:
            access = True
"""
        result = analyze_code(code)

        assert len(result["conditions"]) == 3

        conditions = [
            item["condition"]
            for item in result["conditions"]
        ]

        assert "user" in conditions
        assert "user.is_active" in conditions
        assert "user.age >= 18" in conditions

    def test_if_elif_else_conditions(self):
        code = """
if marks >= 90:
    grade = "A"
elif marks >= 75:
    grade = "B"
elif marks >= 50:
    grade = "C"
else:
    grade = "Fail"
"""
        result = analyze_code(code)

        # elif statements are represented as nested If nodes.
        assert len(result["conditions"]) == 3

    # --------------------------------------------------
    # LOOPS
    # --------------------------------------------------

    def test_for_loop_detection(self):
        code = """
for number in numbers:
    print(number)
"""
        result = analyze_code(code)

        assert len(result["loops"]) == 1

        loop = result["loops"][0]

        assert loop["type"] == "For Loop"
        assert loop["target"] == "number"
        assert loop["expression"] == "numbers"

    def test_while_loop_detection(self):
        code = """
while count < 10:
    count += 1
"""
        result = analyze_code(code)

        assert len(result["loops"]) == 1

        loop = result["loops"][0]

        assert loop["type"] == "While Loop"
        assert loop["expression"] == "count < 10"

    def test_nested_loops(self):
        code = """
for row in matrix:
    for value in row:
        while value > 0:
            value -= 1
"""
        result = analyze_code(code)

        assert len(result["loops"]) == 3

        loop_types = [
            loop["type"]
            for loop in result["loops"]
        ]

        assert loop_types.count("For Loop") == 2
        assert loop_types.count("While Loop") == 1

    def test_loop_with_else(self):
        code = """
for item in items:
    if item == target:
        break
else:
    print("Not found")
"""
        result = analyze_code(code)

        assert len(result["loops"]) == 1
        assert len(result["conditions"]) == 1
        assert len(result["break_statements"]) == 1

    # --------------------------------------------------
    # BREAK AND CONTINUE
    # --------------------------------------------------

    def test_break_detection(self):
        code = """
for number in numbers:
    if number == 5:
        break
"""
        result = analyze_code(code)

        assert len(result["break_statements"]) == 1
        assert "line" in result["break_statements"][0]

    def test_continue_detection(self):
        code = """
for number in numbers:
    if number % 2 == 0:
        continue
    print(number)
"""
        result = analyze_code(code)

        assert len(result["continue_statements"]) == 1
        assert "line" in result["continue_statements"][0]

    def test_multiple_breaks_and_continues(self):
        code = """
for number in numbers:
    if number < 0:
        continue

    if number == 100:
        break

    if number == 50:
        break
"""
        result = analyze_code(code)

        assert len(result["continue_statements"]) == 1
        assert len(result["break_statements"]) == 2

    # --------------------------------------------------
    # RETURN STATEMENTS
    # --------------------------------------------------

    def test_simple_return(self):
        code = """
def calculate(a, b):
    return a + b
"""
        result = analyze_code(code)

        assert len(result["return_statements"]) == 1
        assert result["return_statements"][0]["value"] == "a + b"

    def test_multiple_return_paths(self):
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

        assert len(result["return_statements"]) == 3
        assert len(result["conditions"]) == 2

        return_values = [
            item["value"]
            for item in result["return_statements"]
        ]

        assert "'Positive'" in return_values
        assert "'Negative'" in return_values
        assert "'Zero'" in return_values

    def test_early_return_inside_loop(self):
        code = """
def find_item(items, target):
    for item in items:
        if item == target:
            return item

    return None
"""
        result = analyze_code(code)

        assert len(result["loops"]) == 1
        assert len(result["conditions"]) == 1
        assert len(result["return_statements"]) == 2

    # --------------------------------------------------
    # EXCEPTION HANDLING
    # --------------------------------------------------

    def test_try_except_finally_control_flow(self):
        code = """
def divide(a, b):
    try:
        result = a / b
    except ZeroDivisionError:
        return None
    else:
        return result
    finally:
        print("Operation completed")
"""
        result = analyze_code(code)

        assert len(result["return_statements"]) == 2

        return_values = [
            item["value"]
            for item in result["return_statements"]
        ]

        assert "None" in return_values
        assert "result" in return_values

    # --------------------------------------------------
    # COMPLEX INTEGRATION TEST
    # --------------------------------------------------

    def test_complex_control_flow_program(self):
        code = """
def process_orders(orders, stock):

    successful = []
    failed = []

    for order in orders:

        if not order:
            continue

        if order.quantity <= 0:
            failed.append(order)
            continue

        while stock > 0:

            if order.quantity <= stock:
                successful.append(order)
                stock -= order.quantity
                break

            else:
                failed.append(order)
                break

        else:
            failed.append(order)

        if len(successful) >= 10:
            return successful

    if failed:
        return successful, failed

    return successful
"""
        result = analyze_code(code)

        assert len(result["loops"]) == 2
        assert len(result["conditions"]) >= 5
        assert len(result["continue_statements"]) == 2
        assert len(result["break_statements"]) == 2
        assert len(result["return_statements"]) == 3

    # --------------------------------------------------
    # ANALYZER RESET TEST
    # --------------------------------------------------

    def test_analyzer_resets_between_runs(self):
        analyzer = ControlFlowAnalyzer()

        first_tree = ast.parse("""
if x > 5:
    print(x)
""")

        second_tree = ast.parse("""
for item in items:
    print(item)
""")

        first_result = analyzer.analyze(first_tree)
        second_result = analyzer.analyze(second_tree)

        assert len(first_result["conditions"]) == 1
        assert len(first_result["loops"]) == 0

        assert len(second_result["conditions"]) == 0
        assert len(second_result["loops"]) == 1