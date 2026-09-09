import ast


def analyze_code(code):
    tree = ast.parse(code)

    function_names = []
    parameters = []
    local_variables = []
    function_calls = []
    imports = []

    loops = 0
    conditions = 0
    returns = 0
    is_recursive = False

    # -----------------------------
    # AST STRUCTURE ANALYSIS
    # -----------------------------

    for node in ast.walk(tree):

        # Functions and parameters
        if isinstance(node, ast.FunctionDef):
            function_names.append(node.name)

            for arg in node.args.args:
                parameters.append(arg.arg)

        # Local variables
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    local_variables.append(target.id)

        # Loops
        elif isinstance(node, (ast.For, ast.While)):
            loops += 1

        # Conditions
        elif isinstance(node, ast.If):
            conditions += 1

        # Return statements
        elif isinstance(node, ast.Return):
            returns += 1

        # Function calls
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                function_calls.append(node.func.id)

            elif isinstance(node.func, ast.Attribute):
                function_calls.append(node.func.attr)

        # Imports
        elif isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(alias.name)

        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                imports.append(alias.name)

    # -----------------------------
    # RECURSION DETECTION
    # -----------------------------

    for node in ast.walk(tree):

        if isinstance(node, ast.Call):

            if isinstance(node.func, ast.Name):

                if node.func.id in function_names:
                    is_recursive = True

    # -----------------------------
    # COMPLEXITY ANALYSIS
    # -----------------------------

    max_loop_depth = 0

    def find_loop_depth(node, depth=0):

        nonlocal max_loop_depth

        if isinstance(node, (ast.For, ast.While)):
            depth += 1
            max_loop_depth = max(max_loop_depth, depth)

        for child in ast.iter_child_nodes(node):
            find_loop_depth(child, depth)

    find_loop_depth(tree)

    if max_loop_depth == 0:
        time_complexity = "O(1)"

    elif max_loop_depth == 1:
        time_complexity = "O(n)"

    elif max_loop_depth == 2:
        time_complexity = "O(n^2)"

    else:
        time_complexity = f"O(n^{max_loop_depth})"

    # Basic space estimation
    if len(local_variables) <= 1:
        space_complexity = "O(1)"
    else:
        space_complexity = "O(n)"

    # -----------------------------
    # FINAL RESULT
    # -----------------------------

    return {
        "functions": sorted(set(function_names)),
        "parameters": sorted(set(parameters)),
        "local_variables": sorted(set(local_variables)),
        "function_calls": sorted(set(function_calls)),
        "imports": sorted(set(imports)),
        "loops": loops,
        "conditions": conditions,
        "return_statements": returns,
        "recursive": is_recursive,
        "time_complexity": time_complexity,
        "space_complexity": space_complexity
    }