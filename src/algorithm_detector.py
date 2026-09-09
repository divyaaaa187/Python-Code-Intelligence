import ast


def detect_algorithm(code):
    tree = ast.parse(code)

    function_nodes = [
        node for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef)
    ]

    function_names = {
        node.name for node in function_nodes
    }

    has_loop = False
    has_nested_loop = False
    has_recursion = False
    has_sorting = False
    has_linear_search = False
    has_accumulation = False
    has_binary_search = False

    # ---------------------------------------------------------
    # 1. LOOP DETECTION
    # ---------------------------------------------------------

    loop_nodes = [
        node for node in ast.walk(tree)
        if isinstance(node, (ast.For, ast.While))
    ]

    has_loop = len(loop_nodes) > 0

    # Detect nested loops
    for loop in loop_nodes:

        for child in ast.iter_child_nodes(loop):

            if isinstance(child, (ast.For, ast.While)):
                has_nested_loop = True
                break

            for nested_child in ast.walk(child):

                if isinstance(nested_child, (ast.For, ast.While)):
                    has_nested_loop = True
                    break

            if has_nested_loop:
                break

    # ---------------------------------------------------------
    # 2. RECURSION DETECTION
    # ---------------------------------------------------------

    # Only classify as recursive when a function calls itself.
    for function in function_nodes:

        for node in ast.walk(function):

            if isinstance(node, ast.Call):

                if isinstance(node.func, ast.Name):

                    if node.func.id == function.name:
                        has_recursion = True

    # ---------------------------------------------------------
    # 3. SORTING DETECTION
    # ---------------------------------------------------------

    for node in ast.walk(tree):

        if isinstance(node, ast.Call):

            # sorted(numbers)
            if isinstance(node.func, ast.Name):

                if node.func.id == "sorted":
                    has_sorting = True

            # numbers.sort()
            elif isinstance(node.func, ast.Attribute):

                if node.func.attr == "sort":
                    has_sorting = True

    # ---------------------------------------------------------
    # 4. ACCUMULATION DETECTION
    # ---------------------------------------------------------

    for node in ast.walk(tree):

        # total += value
        if isinstance(node, ast.AugAssign):

            if isinstance(node.op, (ast.Add, ast.Sub)):
                has_accumulation = True

        # total = total + value
        elif isinstance(node, ast.Assign):

            if isinstance(node.value, ast.BinOp):

                if isinstance(node.value.op, (ast.Add, ast.Sub)):

                    has_accumulation = True

    # ---------------------------------------------------------
    # 5. LINEAR SEARCH DETECTION
    # ---------------------------------------------------------

    # Look for:
    #
    # for item in collection:
    #     if item == target:
    #         return ...
    #
    # or:
    #
    # for item in collection:
    #     if item == target:
    #         break

    for loop in loop_nodes:

        if isinstance(loop, ast.For):

            loop_variable = None

            if isinstance(loop.target, ast.Name):
                loop_variable = loop.target.id

            if loop_variable:

                for node in ast.walk(loop):

                    if isinstance(node, ast.Compare):

                        # Only consider comparisons involving
                        # the loop variable.
                        names_in_comparison = {
                            child.id
                            for child in ast.walk(node)
                            if isinstance(child, ast.Name)
                        }

                        if loop_variable in names_in_comparison:

                            if len(node.ops) == 1 and isinstance(
                                node.ops[0],
                                (ast.Eq, ast.NotEq)
                            ):
                                has_linear_search = True

    # ---------------------------------------------------------
    # 6. BINARY SEARCH DETECTION
    # ---------------------------------------------------------

    # Look for a stronger binary-search pattern:
    #
    # mid = (low + high) // 2
    #
    # followed by comparisons involving mid and updates
    # to low/high.

    has_midpoint = False
    has_range_update = False

    for node in ast.walk(tree):

        if isinstance(node, ast.Assign):

            value = node.value

            if isinstance(value, ast.BinOp):

                if isinstance(value.op, ast.FloorDiv):

                    if isinstance(value.left, ast.BinOp):

                        if isinstance(
                            value.left.op,
                            (ast.Add, ast.Sub)
                        ):
                            has_midpoint = True

    for node in ast.walk(tree):

        if isinstance(node, ast.Assign):

            if isinstance(node.value, ast.BinOp):

                names = {
                    child.id
                    for child in ast.walk(node.value)
                    if isinstance(child, ast.Name)
                }

                if "low" in names or "high" in names:
                    has_range_update = True

    if has_midpoint and has_range_update:
        has_binary_search = True

    # ---------------------------------------------------------
    # 7. DETERMINE ALGORITHM / PROCESSING PATTERN
    # ---------------------------------------------------------

    if has_binary_search:

        algorithm = "Binary Search Pattern"

    elif has_recursion:

        algorithm = "Recursive Algorithm"

    elif has_sorting:

        algorithm = "Sorting Algorithm"

    elif has_linear_search:

        algorithm = "Linear Search / Traversal"

    elif has_nested_loop:

        algorithm = "Nested Loop Processing"

    elif has_accumulation:

        algorithm = "Linear Traversal / Aggregation"

    elif has_loop:

        algorithm = "Loop-based Processing"

    else:

        algorithm = "Basic Processing"

    # ---------------------------------------------------------
    # 8. RETURN ANALYSIS
    # ---------------------------------------------------------

    return {
        "algorithm": algorithm,
        "has_loop": has_loop,
        "has_nested_loop": has_nested_loop,
        "has_recursion": has_recursion,
        "has_sorting": has_sorting,
        "has_binary_search": has_binary_search,
        "has_linear_search": has_linear_search,
        "has_accumulation": has_accumulation
    }