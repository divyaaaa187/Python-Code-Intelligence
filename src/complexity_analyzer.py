import ast


def analyze_complexity(code):
    """
    Analyze Python code and estimate time and space complexity.

    The analysis is based on static AST patterns such as:
    - loops
    - nested loops
    - recursion
    - sorting
    - binary search
    - growing data structures
    - comprehensions

    Note:
    Complexity results are heuristic estimates and may not be
    exact for every Python program.
    """

    # ========================================================
    # PARSE PYTHON CODE
    # ========================================================

    tree = ast.parse(code)

    # ========================================================
    # 1. FIND LOOPS
    # ========================================================

    loop_nodes = [
        node
        for node in ast.walk(tree)
        if isinstance(node, (ast.For, ast.While))
    ]

    loop_count = len(loop_nodes)

    # ========================================================
    # 2. FIND MAXIMUM NESTED LOOP DEPTH
    # ========================================================

    max_loop_depth = 0

    def calculate_loop_depth(node, depth=0):

        nonlocal max_loop_depth

        if isinstance(node, (ast.For, ast.While)):
            depth += 1

            max_loop_depth = max(
                max_loop_depth,
                depth
            )

        for child in ast.iter_child_nodes(node):
            calculate_loop_depth(
                child,
                depth
            )

    calculate_loop_depth(tree)

    # ========================================================
    # 3. DETECT RECURSION
    # ========================================================

    function_nodes = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef)
    ]

    recursive_functions = []

    for function in function_nodes:

        for node in ast.walk(function):

            if isinstance(node, ast.Call):

                if isinstance(node.func, ast.Name):

                    if node.func.id == function.name:

                        recursive_functions.append(
                            function.name
                        )

    recursive_functions = sorted(
        set(recursive_functions)
    )

    recursive = len(
        recursive_functions
    ) > 0

    # ========================================================
    # 4. DETECT SORTING
    # ========================================================

    sorting_detected = False

    for node in ast.walk(tree):

        if isinstance(node, ast.Call):

            # Example:
            # sorted(numbers)

            if isinstance(node.func, ast.Name):

                if node.func.id == "sorted":

                    sorting_detected = True

            # Example:
            # numbers.sort()

            elif isinstance(node.func, ast.Attribute):

                if node.func.attr == "sort":

                    sorting_detected = True

    # ========================================================
    # 5. DETECT BINARY SEARCH
    # ========================================================

    binary_search_detected = False

    for node in ast.walk(tree):

        if isinstance(node, ast.While):

            # ------------------------------------------------
            # Get variables used in while condition
            # ------------------------------------------------

            condition_names = {
                child.id
                for child in ast.walk(node.test)
                if isinstance(child, ast.Name)
            }

            # Binary search normally uses low and high
            has_low = "low" in condition_names
            has_high = "high" in condition_names

            has_midpoint = False
            has_boundary_update = False

            # ------------------------------------------------
            # Examine statements inside the while loop
            # ------------------------------------------------

            for child in ast.walk(node):

                # --------------------------------------------
                # Detect midpoint calculation
                #
                # Example:
                # mid = (low + high) // 2
                # --------------------------------------------

                if isinstance(child, ast.Assign):

                    value = child.value

                    if isinstance(
                        value,
                        ast.BinOp
                    ):

                        if isinstance(
                            value.op,
                            ast.FloorDiv
                        ):

                            names = {
                                item.id
                                for item in ast.walk(value)
                                if isinstance(item, ast.Name)
                            }

                            if (
                                "low" in names
                                and "high" in names
                            ):

                                has_midpoint = True

                # --------------------------------------------
                # Detect boundary updates
                #
                # Example:
                # low = mid + 1
                # high = mid - 1
                # --------------------------------------------

                if isinstance(
                    child,
                    ast.Assign
                ):

                    names = {
                        item.id
                        for item in ast.walk(child.value)
                        if isinstance(item, ast.Name)
                    }

                    if (
                        "low" in names
                        or "high" in names
                    ):

                        has_boundary_update = True

            # ------------------------------------------------
            # Confirm binary search pattern
            # ------------------------------------------------

            if (
                has_low
                and has_high
                and has_midpoint
                and has_boundary_update
            ):

                binary_search_detected = True

    # ========================================================
    # 6. DETECT GROWING DATA STRUCTURES
    # ========================================================

    growing_data_structure = False

    empty_collections = set()

    for node in ast.walk(tree):

        # ----------------------------------------------------
        # Detect assignments
        # ----------------------------------------------------

        if isinstance(node, ast.Assign):

            if not node.targets:
                continue

            target = node.targets[0]

            if not isinstance(
                target,
                ast.Name
            ):
                continue

            variable = target.id
            value = node.value

            # ------------------------------------------------
            # Detect empty list
            #
            # Example:
            # result = []
            # ------------------------------------------------

            if isinstance(
                value,
                ast.List
            ):

                if len(value.elts) == 0:

                    empty_collections.add(
                        variable
                    )

            # ------------------------------------------------
            # Detect empty set
            #
            # Example:
            # result = set()
            #
            # Note:
            # set() is handled below through ast.Call.
            # ------------------------------------------------

            elif isinstance(
                value,
                ast.Set
            ):

                if len(value.elts) == 0:

                    empty_collections.add(
                        variable
                    )

            # ------------------------------------------------
            # Detect empty dictionary
            #
            # Example:
            # result = {}
            #
            # IMPORTANT:
            # ast.Dict uses .keys and .values,
            # NOT .elts.
            # ------------------------------------------------

            elif isinstance(
                value,
                ast.Dict
            ):

                if len(value.keys) == 0:

                    empty_collections.add(
                        variable
                    )

        # ----------------------------------------------------
        # Detect collection creation using calls
        # ----------------------------------------------------

        elif isinstance(
            node,
            ast.Assign
        ):

            if not node.targets:
                continue

            target = node.targets[0]

            if not isinstance(
                target,
                ast.Name
            ):
                continue

            variable = target.id
            value = node.value

            # Example:
            # result = list()
            # result = dict()
            # result = set()

            if isinstance(
                value,
                ast.Call
            ):

                if isinstance(
                    value.func,
                    ast.Name
                ):

                    if value.func.id in {
                        "list",
                        "dict",
                        "set"
                    }:

                        empty_collections.add(
                            variable
                        )

        # ----------------------------------------------------
        # Detect modifications to collections
        # ----------------------------------------------------

        elif isinstance(
            node,
            ast.Call
        ):

            if isinstance(
                node.func,
                ast.Attribute
            ):

                object_name = node.func.value

                if isinstance(
                    object_name,
                    ast.Name
                ):

                    if object_name.id in empty_collections:

                        if node.func.attr in {
                            "append",
                            "extend",
                            "insert",
                            "add",
                            "update"
                        }:

                            growing_data_structure = True

    # ========================================================
    # 7. DETECT COMPREHENSIONS
    # ========================================================

    comprehension_detected = False

    for node in ast.walk(tree):

        if isinstance(
            node,
            (
                ast.ListComp,
                ast.SetComp,
                ast.DictComp,
                ast.GeneratorExp
            )
        ):

            comprehension_detected = True

    # ========================================================
    # 8. ESTIMATE TIME COMPLEXITY
    # ========================================================

    if binary_search_detected:

        time_complexity = (
            "O(log n) "
            "- binary search pattern detected"
        )

    elif recursive:

        time_complexity = (
            "Requires recurrence analysis "
            "- recursive function detected"
        )

    elif sorting_detected:

        time_complexity = (
            "O(n log n) "
            "- sorting operation detected"
        )

    elif max_loop_depth >= 3:

        time_complexity = (
            f"O(n^{max_loop_depth}) "
            f"- {max_loop_depth} nested loop levels detected"
        )

    elif max_loop_depth == 2:

        time_complexity = (
            "O(n^2) "
            "- two nested loop levels detected"
        )

    elif max_loop_depth == 1:

        time_complexity = (
            "O(n) "
            "- single loop traversal detected"
        )

    else:

        time_complexity = (
            "O(1) "
            "- no loops or recursion detected"
        )

    # ========================================================
    # 9. ESTIMATE SPACE COMPLEXITY
    # ========================================================

    if recursive:

        space_complexity = (
            "Depends on recursion depth "
            "- recursive call stack detected"
        )

    elif growing_data_structure:

        space_complexity = (
            "O(n) "
            "- a data structure may grow with input"
        )

    elif comprehension_detected:

        space_complexity = (
            "O(n) approximately "
            "- a collection comprehension may create "
            "an input-sized structure"
        )

    elif sorting_detected:

        space_complexity = (
            "O(n) approximately "
            "- sorting may require auxiliary memory"
        )

    else:

        space_complexity = (
            "O(1) "
            "- no input-sized auxiliary structure detected"
        )

    # ========================================================
    # 10. RETURN RESULTS
    # ========================================================

    return {

        "time_complexity": time_complexity,

        "space_complexity": space_complexity,

        "loop_count": loop_count,

        "max_loop_depth": max_loop_depth,

        "recursive": recursive,

        "recursive_functions": recursive_functions,

        "sorting_detected": sorting_detected,

        "binary_search_detected": binary_search_detected,

        "growing_data_structure": growing_data_structure,

        "comprehension_detected": comprehension_detected
    }