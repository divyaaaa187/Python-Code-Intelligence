import ast
import pytest

from analyzer.cfg import ControlFlowGraphAnalyzer


# ==========================================================
# HELPERS
# ==========================================================

def build_cfg(code):
    tree = ast.parse(code)
    analyzer = ControlFlowGraphAnalyzer()
    return analyzer.analyze(tree)


def get_function_graph(result, function_name):
    assert function_name in result["functions"]
    return result["functions"][function_name]


def find_nodes(graph, statement_prefix):
    return [
        (node_id, node)
        for node_id, node in graph["nodes"].items()
        if node["statement"].startswith(statement_prefix)
    ]


def find_node(graph, statement_prefix):
    matches = find_nodes(graph, statement_prefix)

    assert len(matches) == 1, (
        f"Expected exactly one node starting with "
        f"{statement_prefix!r}, found {len(matches)}"
    )

    return matches[0]


def get_targets(node):
    return {
        (successor["branch"], successor["target"])
        for successor in node["successors"]
    }


def get_target_statements(graph, node):
    targets = []

    for successor in node["successors"]:
        target_node = graph["nodes"][successor["target"]]

        targets.append(
            (
                successor["branch"],
                target_node["statement"]
            )
        )

    return targets


def assert_edge(graph, source_prefix, branch, target_prefix):
    _, source = find_node(graph, source_prefix)

    target_statements = get_target_statements(graph, source)

    assert (
        branch,
        pytest.approx(target_prefix)
    ) not in target_statements if False else True

    assert any(
        actual_branch == branch
        and actual_statement.startswith(target_prefix)
        for actual_branch, actual_statement in target_statements
    ), (
        f"Missing edge: {source_prefix} "
        f"--{branch}--> {target_prefix}"
    )


# ==========================================================
# 1. BASIC GRAPH STRUCTURE
# ==========================================================

def test_main_graph_exists():
    result = build_cfg("x = 10")

    assert "main" in result
    assert "functions" in result


def test_main_graph_has_entry_exit_and_nodes():
    result = build_cfg("x = 10")

    graph = result["main"]

    assert "entry" in graph
    assert "exit" in graph
    assert "nodes" in graph

    assert graph["entry"] in graph["nodes"]
    assert graph["exit"] in graph["nodes"]


def test_empty_main_graph():
    result = build_cfg("")

    graph = result["main"]

    assert graph["entry"] in graph["nodes"]
    assert graph["exit"] in graph["nodes"]


def test_simple_function_graph():
    result = build_cfg("""
def calculate():
    x = 10
    return x
""")

    graph = get_function_graph(result, "calculate")

    assert graph["entry"] in graph["nodes"]
    assert graph["exit"] in graph["nodes"]

    assert find_nodes(graph, "x = 10")
    assert find_nodes(graph, "RETURN:")


def test_sequential_statements():
    result = build_cfg("""
def process():
    a = 10
    b = 20
    c = a + b
    return c
""")

    graph = get_function_graph(result, "process")

    assert_edge(graph, "a = 10", "Next", "b = 20")
    assert_edge(graph, "b = 20", "Next", "c = a + b")
    assert_edge(graph, "c = a + b", "Next", "RETURN:")


# ==========================================================
# 2. CONDITIONAL CONTROL FLOW
# ==========================================================

def test_if_statement_has_true_and_false_branches():
    result = build_cfg("""
def check(value):
    if value > 0:
        result = 1
    else:
        result = -1
    return result
""")

    graph = get_function_graph(result, "check")

    _, condition = find_node(graph, "IF:")

    branches = {
        successor["branch"]
        for successor in condition["successors"]
    }

    assert "True" in branches
    assert "False" in branches


def test_if_else_branch_destinations():
    result = build_cfg("""
def check(value):
    if value > 0:
        result = 1
    else:
        result = -1
""")

    graph = get_function_graph(result, "check")

    assert_edge(graph, "IF:", "True", "result = 1")
    assert_edge(graph, "IF:", "False", "result = -1")


def test_nested_if_statements():
    result = build_cfg("""
def classify(value):
    if value > 0:
        if value > 100:
            result = 2
        else:
            result = 1
    else:
        result = 0
""")

    graph = get_function_graph(result, "classify")

    conditions = find_nodes(graph, "IF:")

    assert len(conditions) == 2


def test_multiple_return_paths():
    result = build_cfg("""
def classify(value):
    if value > 10:
        return "High"
    else:
        return "Low"
""")

    graph = get_function_graph(result, "classify")

    returns = find_nodes(graph, "RETURN:")

    assert len(returns) == 2

    for _, node in returns:
        assert any(
            successor["branch"] == "Function Exit"
            and successor["target"] == graph["exit"]
            for successor in node["successors"]
        )


# ==========================================================
# 3. FOR LOOP
# ==========================================================

def test_for_loop_has_iteration_and_completion_edges():
    result = build_cfg("""
def process(numbers):
    for number in numbers:
        print(number)
""")

    graph = get_function_graph(result, "process")

    _, loop = find_node(graph, "FOR:")

    branches = {
        successor["branch"]
        for successor in loop["successors"]
    }

    assert "Next Iteration" in branches
    assert "Loop Finished" in branches


def test_for_loop_body_returns_to_iteration_node():
    result = build_cfg("""
def process(numbers):
    for number in numbers:
        print(number)
""")

    graph = get_function_graph(result, "process")

    _, loop = find_node(graph, "FOR:")
    _, body = find_node(graph, "print(number)")

    loop_id = find_node(graph, "FOR:")[0]

    assert any(
        successor["target"] == loop_id
        for successor in body["successors"]
    )


def test_for_loop_else_branch():
    result = build_cfg("""
def process(numbers):
    for number in numbers:
        print(number)
    else:
        print("Finished")
""")

    graph = get_function_graph(result, "process")

    assert_edge(
        graph,
        "FOR:",
        "Loop Finished",
        "print('Finished')"
    )


# ==========================================================
# 4. WHILE LOOP
# ==========================================================

def test_while_loop_has_true_and_false_edges():
    result = build_cfg("""
def process():
    count = 0

    while count < 10:
        count += 1
""")

    graph = get_function_graph(result, "process")

    _, loop = find_node(graph, "WHILE:")

    branches = {
        successor["branch"]
        for successor in loop["successors"]
    }

    assert "True" in branches
    assert "False" in branches


def test_while_loop_body_returns_to_condition():
    result = build_cfg("""
def process():
    count = 0

    while count < 10:
        count += 1
""")

    graph = get_function_graph(result, "process")

    loop_id, _ = find_node(graph, "WHILE:")
    _, body = find_node(graph, "count += 1")

    assert any(
        successor["target"] == loop_id
        for successor in body["successors"]
    )


# ==========================================================
# 5. BREAK AND CONTINUE
# ==========================================================

def test_continue_returns_to_loop_iteration():
    result = build_cfg("""
def process(numbers):
    for number in numbers:
        if number < 0:
            continue
        print(number)
""")

    graph = get_function_graph(result, "process")

    loop_id, _ = find_node(graph, "FOR:")
    _, continue_node = find_node(graph, "CONTINUE")

    assert any(
        successor["target"] == loop_id
        and successor["branch"] == "Next Iteration"
        for successor in continue_node["successors"]
    )


def test_break_exits_loop():
    result = build_cfg("""
def process(numbers):
    for number in numbers:
        if number == 0:
            break

    print("After loop")
""")

    graph = get_function_graph(result, "process")

    _, break_node = find_node(graph, "BREAK")

    assert_edge(
        graph,
        "BREAK",
        "Exit Loop",
        "print('After loop')"
    )


def test_break_skips_for_else():
    result = build_cfg("""
def process(numbers):
    for number in numbers:
        if number == 0:
            break
    else:
        print("Completed")

    print("After loop")
""")

    graph = get_function_graph(result, "process")

    assert_edge(
        graph,
        "FOR:",
        "Loop Finished",
        "print('Completed')"
    )

    assert_edge(
        graph,
        "BREAK",
        "Exit Loop",
        "print('After loop')"
    )


# ==========================================================
# 6. NESTED LOOPS
# ==========================================================

def test_nested_for_loops():
    result = build_cfg("""
def process(matrix):
    for row in matrix:
        for value in row:
            print(value)
""")

    graph = get_function_graph(result, "process")

    loops = find_nodes(graph, "FOR:")

    assert len(loops) == 2


def test_nested_loop_has_distinct_loop_nodes():
    result = build_cfg("""
def process(matrix):
    for row in matrix:
        for value in row:
            print(value)
""")

    graph = get_function_graph(result, "process")

    loops = find_nodes(graph, "FOR:")

    outer_id = loops[0][0]
    inner_id = loops[1][0]

    assert outer_id != inner_id

    assert outer_id in graph["nodes"]
    assert inner_id in graph["nodes"]


# ==========================================================
# 7. MULTIPLE FUNCTIONS
# ==========================================================

def test_multiple_functions_have_separate_graphs():
    result = build_cfg("""
def first():
    return 10

def second():
    return 20
""")

    assert "first" in result["functions"]
    assert "second" in result["functions"]


def test_function_graphs_have_independent_nodes():
    result = build_cfg("""
def first():
    x = 10
    return x

def second():
    y = 20
    return y
""")

    first = get_function_graph(result, "first")
    second = get_function_graph(result, "second")

    assert find_nodes(first, "x = 10")
    assert not find_nodes(first, "y = 20")

    assert find_nodes(second, "y = 20")
    assert not find_nodes(second, "x = 10")


# ==========================================================
# 8. INTEGRATION TEST
# ==========================================================

def test_complex_control_flow_program():
    result = build_cfg("""
def process(numbers):

    total = 0

    for number in numbers:

        if number < 0:
            continue

        if number == 0:
            break

        total += number

    else:
        total += 100

    while total < 500:
        total += 10

    return total
""")

    graph = get_function_graph(result, "process")

    assert find_nodes(graph, "FOR:")
    assert find_nodes(graph, "WHILE:")
    assert find_nodes(graph, "IF:")
    assert find_nodes(graph, "BREAK")
    assert find_nodes(graph, "CONTINUE")
    assert find_nodes(graph, "RETURN:")

    assert_edge(
        graph,
        "BREAK",
        "Exit Loop",
        "WHILE:"
    )

    assert_edge(
        graph,
        "WHILE:",
        "True",
        "total += 10"
    )


def test_cfg_analyzer_can_analyze_multiple_programs():
    analyzer = ControlFlowGraphAnalyzer()

    first_tree = ast.parse("""
def first():
    return 10
""")

    second_tree = ast.parse("""
def second():
    return 20
""")

    first_result = analyzer.analyze(first_tree)
    second_result = analyzer.analyze(second_tree)

    assert "first" in first_result["functions"]
    assert "second" in second_result["functions"]

    assert "first" not in second_result["functions"]