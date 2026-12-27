import ast

from analyzer.data_flow import DataFlowAnalyzer


def analyze_code(code):
    tree = ast.parse(code)
    analyzer = DataFlowAnalyzer()
    return analyzer.analyze(tree)


def find_assignment(result, variable):
    for assignment in reversed(result["assignments"]):
        if variable in assignment["targets"]:
            return assignment

    return None


class TestDataFlowAnalyzer:

    # ==========================================
    # BASIC TESTS
    # ==========================================

    def test_simple_assignment_dependency(self):

        code = """
x = 10
y = x + 5
z = y * 2
"""

        result = analyze_code(code)

        assignment = find_assignment(result, "y")

        assert assignment is not None
        assert "x" in assignment["dependencies"]

        assignment = find_assignment(result, "z")

        assert assignment is not None
        assert "y" in assignment["dependencies"]

    def test_chained_dependencies(self):

        code = """
a = 10
b = a + 5
c = b * 2
d = c - a
"""

        result = analyze_code(code)

        assert "a" in find_assignment(result, "b")["dependencies"]
        assert "b" in find_assignment(result, "c")["dependencies"]

        assignment = find_assignment(result, "d")

        assert "a" in assignment["dependencies"]
        assert "c" in assignment["dependencies"]

    def test_multiple_variable_assignment(self):

        code = """
a = 10
b = 20
x = a + b
y = a * b
"""

        result = analyze_code(code)

        x_assignment = find_assignment(result, "x")
        y_assignment = find_assignment(result, "y")

        assert "a" in x_assignment["dependencies"]
        assert "b" in x_assignment["dependencies"]

        assert "a" in y_assignment["dependencies"]
        assert "b" in y_assignment["dependencies"]

    # ==========================================
    # INTERMEDIATE TESTS
    # ==========================================

    def test_if_else_variable_dependencies(self):

        code = """
x = 10

if condition:
    x = 20
else:
    x = 30

result = x + 5
"""

        result = analyze_code(code)

        assignment = find_assignment(result, "result")

        assert assignment is not None
        assert "x" in assignment["dependencies"]

        history = result["variable_version_history"]

        x_versions = [
            item for item in history
            if item["variable"] == "x"
        ]

        assert len(x_versions) >= 2

    def test_if_elif_else_dependencies(self):

        code = """
if condition1:
    value = 10
elif condition2:
    value = 20
else:
    value = 30

result = value * 2
"""

        result = analyze_code(code)

        assignment = find_assignment(result, "result")

        assert assignment is not None
        assert "value" in assignment["dependencies"]

    def test_augmented_assignment_dependencies(self):

        code = """
total = 0
number = 10

total += number
total *= 2
"""

        result = analyze_code(code)

        assignments = [
            item for item in result["assignments"]
            if "total" in item["targets"]
        ]

        assert len(assignments) >= 3

        augmented_assignment = assignments[1]

        assert "total" in augmented_assignment["dependencies"]
        assert "number" in augmented_assignment["dependencies"]

    # ==========================================
    # ADVANCED LOOP TESTS
    # ==========================================

    def test_loop_carried_dependency(self):

        code = """
total = 0

for number in numbers:
    total = total + number

result = total
"""

        result = analyze_code(code)

        loop_assignment = find_assignment(result, "total")

        assert loop_assignment is not None
        assert "number" in loop_assignment["dependencies"]
        assert "total" in loop_assignment["dependencies"]

        assert len(result["variable_version_history"]) > 0

    def test_nested_loop_dependencies(self):

        code = """
total = 0

for i in range(5):

    for j in range(3):
        total = total + i * j

result = total
"""

        result = analyze_code(code)

        assignment = find_assignment(result, "total")

        assert assignment is not None
        assert "total" in assignment["dependencies"]
        assert "i" in assignment["dependencies"]
        assert "j" in assignment["dependencies"]

    def test_while_loop_dependencies(self):

        code = """
count = 0
total = 0

while count < 10:
    total = total + count
    count += 1

result = total
"""

        result = analyze_code(code)

        total_assignment = find_assignment(result, "total")
        count_assignment = find_assignment(result, "count")

        assert total_assignment is not None
        assert "total" in total_assignment["dependencies"]
        assert "count" in total_assignment["dependencies"]

        assert count_assignment is not None
        assert "count" in count_assignment["dependencies"]

    # ==========================================
    # SCOPE RESOLUTION TESTS
    # ==========================================

    def test_variable_shadowing(self):

        code = """
x = 100

def calculate():
    x = 20
    result = x + 5
    return result

answer = calculate()
"""

        result = analyze_code(code)

        resolutions = result["variable_resolutions"]

        local_x = [
            item for item in resolutions
            if item["variable"] == "x"
            and item["access_scope"] == "module.calculate"
        ]

        assert len(local_x) > 0

        assert all(
            item["binding_scope"] == "module.calculate"
            for item in local_x
        )

    def test_global_variable_resolution(self):

        code = """
count = 0

def update():
    global count
    count = count + 1
    return count
"""

        result = analyze_code(code)

        resolutions = result["variable_resolutions"]

        count_resolutions = [
            item for item in resolutions
            if item["variable"] == "count"
        ]

        assert any(
            item["binding_scope"] == "module"
            for item in count_resolutions
        )

    def test_nonlocal_variable_resolution(self):

        code = """
def outer():

    value = 10

    def inner():
        nonlocal value
        value = value + 5
        return value

    return inner()
"""

        result = analyze_code(code)

        resolutions = result["variable_resolutions"]

        value_resolutions = [
            item for item in resolutions
            if item["variable"] == "value"
        ]

        assert len(value_resolutions) > 0

        assert any(
            item["binding_scope"] == "module.outer"
            for item in value_resolutions
        )

    # ==========================================
    # COMPREHENSION AND FUNCTION TESTS
    # ==========================================

    def test_list_comprehension_scope(self):

        code = """
numbers = [1, 2, 3, 4]

squares = [number * number for number in numbers]
"""

        result = analyze_code(code)

        assert "squares" in [
            variable
            for scope in result["scope_variables"].values()
            for variable in scope["variables"]
        ]

        assert "comprehension" in result["scope_kinds"].values()

    def test_function_parameter_dependencies(self):

        code = """
def calculate(a, b):
    result = a + b
    return result
"""

        result = analyze_code(code)

        parameters = result["function_parameters"]

        assert "module.calculate" in parameters
        assert "a" in parameters["module.calculate"]
        assert "b" in parameters["module.calculate"]

        assignment = find_assignment(result, "result")

        assert "a" in assignment["dependencies"]
        assert "b" in assignment["dependencies"]

    def test_multiple_return_statements(self):

        code = """
def calculate(value):

    if value > 0:
        return value * 2

    elif value == 0:
        return 0

    else:
        return value * -1
"""

        result = analyze_code(code)

        returns = [
            item for item in result["function_returns"]
            if item["scope"] == "module.calculate"
        ]

        assert len(returns) == 3

    # ==========================================
    # NEGATIVE TESTS
    # ==========================================

    def test_undefined_variable_detection(self):

        code = """
x = 10
result = x + unknown_variable
"""

        result = analyze_code(code)

        unresolved = [
            item for item in result["variable_resolutions"]
            if item["variable"] == "unknown_variable"
        ]

        assert len(unresolved) > 0

        assert any(
            item["binding_scope"] is None
            and item["resolution"] == "Unresolved"
            for item in unresolved
        )

    # ==========================================
    # STRESS TEST
    # ==========================================

    def test_complex_data_flow_program(self):

        code = """
def process(numbers, threshold):

    total = 0
    count = 0

    for number in numbers:

        if number > threshold:
            total += number
            count += 1

        elif number == threshold:
            total += number * 2

        else:
            total -= number

    if count > 0:
        average = total / count
    else:
        average = 0

    return average


values = [10, 20, 30, 40]

limit = 15

result = process(values, limit)
"""

        result = analyze_code(code)

        assert "module.process" in result["function_parameters"]

        assert "numbers" in result["function_parameters"]["module.process"]
        assert "threshold" in result["function_parameters"]["module.process"]

        assert len(result["assignments"]) >= 8

        assert len(result["function_returns"]) >= 1

        assert len(result["function_calls"]) >= 1

        assert len(result["variable_version_history"]) > 0