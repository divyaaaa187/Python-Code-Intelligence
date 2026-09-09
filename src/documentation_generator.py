import ast


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def _get_target_name(target):

    if isinstance(target, ast.Name):
        return target.id

    if isinstance(target, ast.Attribute):
        return target.attr

    if isinstance(target, ast.Subscript):
        if isinstance(target.value, ast.Name):
            return target.value.id

    return "variable"


def _get_expression_description(node):

    if node is None:
        return "a value"

    if isinstance(node, ast.Constant):
        return repr(node.value)

    if isinstance(node, ast.Name):
        return node.id

    if isinstance(node, ast.BinOp):

        left = _get_expression_description(node.left)
        right = _get_expression_description(node.right)

        operators = {
            ast.Add: "+",
            ast.Sub: "-",
            ast.Mult: "*",
            ast.Div: "/",
            ast.FloorDiv: "//",
            ast.Mod: "%",
            ast.Pow: "**"
        }

        operator = operators.get(
            type(node.op),
            "operator"
        )

        expression = f"{left} {operator} {right}"

        # Preserve parentheses for nested binary expressions.
        if isinstance(node.left, ast.BinOp):
            left = f"({left})"

        if isinstance(node.right, ast.BinOp):
            right = f"({right})"

        return f"{left} {operator} {right}"

    if isinstance(node, ast.Compare):

        left = _get_expression_description(node.left)

        operators = {
            ast.Eq: "==",
            ast.NotEq: "!=",
            ast.Lt: "<",
            ast.LtE: "<=",
            ast.Gt: ">",
            ast.GtE: ">="
        }

        if node.ops:

            operator = operators.get(
                type(node.ops[0]),
                "comparison"
            )

            right = _get_expression_description(
                node.comparators[0]
            )

            return f"{left} {operator} {right}"

        if isinstance(node, ast.Call):

         if isinstance(node.func, ast.Name):
            function_name = node.func.id

        elif isinstance(node.func, ast.Attribute):
            function_name = node.func.attr

        else:
            function_name = "function"


        return f"{function_name}(...)"

    if isinstance(node, ast.Subscript):

        value = _get_expression_description(
            node.value
        )

        return f"{value}[...]"

    if isinstance(node, ast.UnaryOp):

        operand = _get_expression_description(
            node.operand
        )

        if isinstance(node.op, ast.USub):
            return f"-{operand}"

        if isinstance(node.op, ast.UAdd):
            return f"+{operand}"

    return "the calculated value"


# ============================================================
# PARAMETER DESCRIPTION
# ============================================================

def _describe_parameters(function):

    parameters = [
        arg.arg
        for arg in function.args.args
    ]

    if not parameters:

        return (
            "The function does not require "
            "input parameters."
        )

    if len(parameters) == 1:

        return (
            f"The function accepts the input "
            f"parameter '{parameters[0]}'."
        )

    parameter_text = ", ".join(
        f"'{parameter}'"
        for parameter in parameters
    )

    return (
        f"The function accepts the input "
        f"parameters {parameter_text}."
    )


# ============================================================
# STATEMENT DESCRIPTION
# ============================================================

def _describe_statement(
    statement,
    steps,
    function_name
):

    # --------------------------------------------------------
    # ASSIGNMENT
    # --------------------------------------------------------

    if isinstance(statement, ast.Assign):

        if statement.targets:

            variable = _get_target_name(
                statement.targets[0]
            )

            value = _get_expression_description(
                statement.value
            )

            steps.append(
                f"The variable '{variable}' is initialized "
                f"with {value}."
            )

    # --------------------------------------------------------
    # AUGMENTED ASSIGNMENT
    # --------------------------------------------------------

    elif isinstance(statement, ast.AugAssign):

        variable = _get_target_name(
            statement.target
        )

        value = _get_expression_description(
            statement.value
        )

        operators = {
            ast.Add: "increased",
            ast.Sub: "decreased",
            ast.Mult: "multiplied",
            ast.Div: "divided"
        }

        action = operators.get(
            type(statement.op),
            "updated"
        )

        steps.append(
            f"The variable '{variable}' is {action} "
            f"using {value}."
        )

    # --------------------------------------------------------
    # FOR LOOP
    # --------------------------------------------------------

    elif isinstance(statement, ast.For):

        variable = _get_target_name(
            statement.target
        )

        iterable = _get_expression_description(
            statement.iter
        )

        steps.append(
            f"The code traverses {iterable} one element "
            f"at a time using '{variable}'."
        )

        for child in statement.body:

            _describe_statement(
                child,
                steps,
                function_name
            )

    # --------------------------------------------------------
    # WHILE LOOP
    # --------------------------------------------------------

    elif isinstance(statement, ast.While):

        condition = _get_expression_description(
            statement.test
        )

        steps.append(
            f"The code repeatedly executes while "
            f"the condition '{condition}' remains true."
        )

        for child in statement.body:

            _describe_statement(
                child,
                steps,
                function_name
            )

    # --------------------------------------------------------
    # IF CONDITION
    # --------------------------------------------------------

    elif isinstance(statement, ast.If):

        condition = _get_expression_description(
            statement.test
        )

        steps.append(
            f"The code checks whether "
            f"'{condition}' is true."
        )

        for child in statement.body:

            _describe_statement(
                child,
                steps,
                function_name
            )

        if statement.orelse:

            steps.append(
                "If the condition is false, "
                "the alternative branch is executed."
            )

            for child in statement.orelse:

                _describe_statement(
                    child,
                    steps,
                    function_name
                )

    # --------------------------------------------------------
    # RETURN
    # --------------------------------------------------------

    elif isinstance(statement, ast.Return):

        if statement.value is None:

            steps.append(
                "The function returns without a value."
            )

        else:

            # Check whether return contains
            # a call to the same function.
            recursive_call = any(
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == function_name
                for node in ast.walk(statement)
            )

            if recursive_call:

                steps.append(
                    "The function recursively calls itself "
                    "with a modified input and uses the "
                    "returned result."
                )

            else:

                value = _get_expression_description(
                    statement.value
                )

                steps.append(
                    f"The function returns {value}."
                )

    # --------------------------------------------------------
    # FUNCTION CALL
    # --------------------------------------------------------

    elif isinstance(statement, ast.Expr):

        if isinstance(
            statement.value,
            ast.Call
        ):

            if isinstance(
                statement.value.func,
                ast.Name
            ):

                function_called = (
                    statement.value.func.id
                )

            elif isinstance(
                statement.value.func,
                ast.Attribute
            ):

                function_called = (
                    statement.value.func.attr
                )

            else:

                function_called = "a function"

            steps.append(
                f"The code calls the "
                f"'{function_called}()' function."
            )


# ============================================================
# GENERATE WORKING STEPS
# ============================================================

def _generate_steps(code):

    tree = ast.parse(code)

    steps = []

    functions = [
        node
        for node in tree.body
        if isinstance(
            node,
            ast.FunctionDef
        )
    ]

    for function in functions:

        steps.append(
            _describe_parameters(function)
        )

        # ----------------------------------------------------
        # Detect special patterns
        # ----------------------------------------------------

        has_self_recursion = False
        has_sorting = False
        has_linear_search = False

        # Recursion
        for node in ast.walk(function):

            if isinstance(node, ast.Call):

                if isinstance(node.func, ast.Name):

                    if node.func.id == function.name:

                        has_self_recursion = True

        # Sorting
        for node in ast.walk(function):

            if isinstance(node, ast.Call):

                if isinstance(node.func, ast.Name):

                    if node.func.id == "sorted":
                        has_sorting = True

                elif isinstance(node.func, ast.Attribute):

                    if node.func.attr == "sort":
                        has_sorting = True

        # Linear search
        for node in ast.walk(function):

            if isinstance(node, ast.For):

                if isinstance(
                    node.target,
                    ast.Name
                ):

                    loop_variable = (
                        node.target.id
                    )

                    for child in ast.walk(node):

                        if isinstance(
                            child,
                            ast.Compare
                        ):

                            compared_names = {
                                item.id
                                for item in ast.walk(child)
                                if isinstance(
                                    item,
                                    ast.Name
                                )
                            }

                            if loop_variable in compared_names:

                                if (
                                    len(child.ops) == 1
                                    and isinstance(
                                        child.ops[0],
                                        (
                                            ast.Eq,
                                            ast.NotEq
                                        )
                                    )
                                ):

                                    has_linear_search = True

        # ----------------------------------------------------
        # LINEAR SEARCH
        # ----------------------------------------------------

        if has_linear_search:

            steps.append(
                "The function traverses the input "
                "collection one element at a time."
            )

            steps.append(
                "For each element, the current value "
                "is compared with the target value."
            )

            for statement in function.body:

                if isinstance(
                    statement,
                    ast.For
                ):

                    for child in statement.body:

                        if isinstance(
                            child,
                            ast.If
                        ):

                            condition = (
                                _get_expression_description(
                                    child.test
                                )
                            )

                            steps.append(
                                f"The code checks whether "
                                f"'{condition}' is true."
                            )

                            for branch_statement in child.body:

                                _describe_statement(
                                    branch_statement,
                                    steps,
                                    function.name
                                )

            for statement in function.body:

                if isinstance(
                    statement,
                    ast.Return
                ):

                    _describe_statement(
                        statement,
                        steps,
                        function.name
                    )

            continue

        # ----------------------------------------------------
        # SORTING
        # ----------------------------------------------------

        if has_sorting:

            steps.append(
                "The function applies a sorting operation "
                "to the input collection."
            )

            steps.append(
                "The sorting operation arranges the "
                "elements into an ordered sequence."
            )

            for statement in function.body:

                if isinstance(
                    statement,
                    ast.Return
                ):

                    steps.append(
                        "The sorted collection is returned "
                        "as the output."
                    )

            continue

        # ----------------------------------------------------
        # RECURSION
        # ----------------------------------------------------

        if has_self_recursion:

            steps.append(
                "The function uses recursion, meaning "
                "it calls itself with a modified input."
            )

            for statement in function.body:

                if isinstance(
                    statement,
                    ast.If
                ):

                    condition = (
                        _get_expression_description(
                            statement.test
                        )
                    )

                    steps.append(
                        f"The function first checks the "
                        f"base condition '{condition}'."
                    )

                    for child in statement.body:

                        _describe_statement(
                            child,
                            steps,
                            function.name
                        )

                elif isinstance(
                    statement,
                    ast.Return
                ):

                    recursive_call = any(
                        isinstance(node, ast.Call)
                        and isinstance(
                            node.func,
                            ast.Name
                        )
                        and node.func.id == function.name
                        for node in ast.walk(statement)
                    )

                    if recursive_call:

                        steps.append(
                            "If the base condition is not "
                            "reached, the function calls itself "
                            "with a reduced or modified input "
                            "and uses the returned result."
                        )

            continue

        # ----------------------------------------------------
        # NORMAL CODE
        # ----------------------------------------------------

        for statement in function.body:

            _describe_statement(
                statement,
                steps,
                function.name
            )

    return steps


# ============================================================
# ALGORITHM EXPLANATION
# ============================================================

def _get_algorithm_explanation(algorithm):

    explanations = {

        "Linear Search / Traversal":
            "The code follows a sequential search or traversal "
            "strategy. Elements are examined one at a time until "
            "the required condition is satisfied or the collection "
            "is completely processed.",

        "Sorting Algorithm":
            "The code uses a sorting operation to arrange elements "
            "in an ordered sequence.",

        "Binary Search Pattern":
            "The code follows a binary-search style strategy in "
            "which the search space is repeatedly divided into "
            "smaller parts.",

        "Recursive Algorithm":
            "The function solves the problem recursively by "
            "calling itself with a modified input. A base condition "
            "is used to stop the recursive process.",

        "Nested Loop Processing":
            "The code contains nested loops, meaning one iteration "
            "process occurs inside another iteration.",

        "Loop-based Processing":
            "The code processes data iteratively using a loop.",

        "Linear Traversal / Aggregation":
            "The code processes values sequentially and performs "
            "an accumulation or aggregation operation.",

        "Basic Processing":
            "The code performs basic operations without detected "
            "loops, recursion, or specialized algorithmic patterns."
    }

    return explanations.get(
        algorithm,
        "The detected processing pattern could not "
        "be explained in detail."
    )


# ============================================================
# COMPLEXITY EXPLANATION
# ============================================================

def _get_complexity_explanation(
    time_complexity,
    space_complexity
):

    time_text = time_complexity.lower()
    space_text = space_complexity.lower()

    # TIME

    if "n log n" in time_text:

        time_explanation = (
            "The estimated time complexity is O(n log n). "
            "This is typical of efficient comparison-based "
            "sorting operations."
        )

    elif "n²" in time_complexity:

        time_explanation = (
            "The estimated time complexity is O(n²). "
            "Two loop levels are nested, so the amount of "
            "processing can grow approximately with the "
            "square of the input size."
        )

    elif "n^" in time_complexity:

        time_explanation = (
            "The estimated complexity increases according "
            "to the detected nesting depth of the loops. "
            "This is a heuristic estimate."
        )

    elif "recurrence" in time_text:

        time_explanation = (
            "The code contains recursion. The exact time "
            "complexity requires recurrence analysis because "
            "the number and structure of recursive calls "
            "determine the execution growth."
        )

    elif "O(n)" in time_complexity:

        time_explanation = (
            "The estimated time complexity is O(n). "
            "The code contains a single detected traversal, "
            "so processing can grow approximately linearly "
            "with the input size."
        )

    elif "O(1)" in time_complexity:

        time_explanation = (
            "The estimated time complexity is O(1), meaning "
            "no input-dependent loop or recursion was detected."
        )

    else:

        time_explanation = (
            "The time complexity is an estimated result "
            "based on structural patterns detected in the code."
        )

    # SPACE

    if "o(n)" in space_text:

        space_explanation = (
            "The code may require memory that grows with "
            "the input size. This can occur when additional "
            "storage is required for collections or operations."
        )

    elif "o(1)" in space_text:

        space_explanation = (
            "The code does not show an obvious input-sized "
            "auxiliary data structure, so its estimated "
            "auxiliary space usage is constant."
        )

    else:

        space_explanation = (
            "The space requirement depends on the detected "
            "operation and may require additional analysis."
        )

    return (
        time_explanation,
        space_explanation
    )


# ============================================================
# INPUT → PROCESSING → OUTPUT
# ============================================================

def _get_io_summary(
    code,
    analysis
):

    parameters = analysis.get(
        "parameters",
        []
    )

    algorithm = analysis.get(
        "algorithm",
        "Unknown"
    )

    function_calls = analysis.get(
        "function_calls",
        []
    )

    # INPUT

    if parameters:

        input_text = (
            "The program receives "
            + ", ".join(parameters)
            + " as input."
        )

    else:

        input_text = (
            "No explicit function input parameters "
            "were detected."
        )

    # PROCESSING

    processing_text = (
        f"The program processes the input using the "
        f"detected '{algorithm}' pattern."
    )

    # OUTPUT

    if "return" in code:

        output_text = (
            "The function produces an output using "
            "a return statement."
        )

    elif function_calls:

        output_text = (
            "The code performs processing and uses "
            "function calls to produce or display results."
        )

    else:

        output_text = (
            "No explicit output operation was detected."
        )

    return (
        input_text,
        processing_text,
        output_text
    )


# ============================================================
# MAIN DOCUMENTATION GENERATOR
# ============================================================

def generate_documentation(
    code,
    analysis
):

    functions = analysis.get(
        "functions",
        []
    )

    parameters = analysis.get(
        "parameters",
        []
    )

    algorithm = analysis.get(
        "algorithm",
        "Unknown"
    )

    time_complexity = analysis.get(
        "time_complexity",
        "Unknown"
    )

    space_complexity = analysis.get(
        "space_complexity",
        "Unknown"
    )

    loops = analysis.get(
        "loop_count",
        analysis.get("loops", 0)
    )

    conditions = analysis.get(
        "conditions",
        0
    )

    returns = analysis.get(
        "return_statements",
        0
    )

    recursive = analysis.get(
        "recursive",
        False
    )

    function_calls = analysis.get(
        "function_calls",
        []
    )

    imports = analysis.get(
        "imports",
        []
    )

    # Generate intelligent explanations

    steps = _generate_steps(code)

    algorithm_explanation = (
        _get_algorithm_explanation(
            algorithm
        )
    )

    (
        time_explanation,
        space_explanation
    ) = _get_complexity_explanation(
        time_complexity,
        space_complexity
    )

    (
        input_summary,
        processing_summary,
        output_summary
    ) = _get_io_summary(
        code,
        analysis
    )

    if not steps:

        steps = [
            "No detailed executable statements "
            "were detected."
        ]

    step_text = "\n".join(
        f"{index}. {step}"
        for index, step in enumerate(
            steps,
            start=1
        )
    )

    # ========================================================
    # FINAL REPORT
    # ========================================================

    documentation = f"""
============================================================
             PYTHON CODE INTELLIGENCE REPORT
============================================================

1. CODE OVERVIEW
------------------------------------------------------------
The provided Python code contains {len(functions)} function(s).

Function(s):
{", ".join(functions) if functions else "No functions detected."}


2. SOURCE CODE
------------------------------------------------------------
{code}


3. FUNCTION DESCRIPTION
------------------------------------------------------------
The detected function(s) are:

{", ".join(functions) if functions else "No functions detected."}

The detected processing pattern is:

{algorithm}


4. INPUT PARAMETERS
------------------------------------------------------------
{", ".join(parameters) if parameters else "No parameters detected."}


5. FUNCTION CALLS
------------------------------------------------------------
{", ".join(function_calls) if function_calls else "No function calls detected."}


6. IMPORTS
------------------------------------------------------------
{", ".join(imports) if imports else "No imports detected."}


7. CODE STRUCTURE
------------------------------------------------------------
Loops detected: {loops}
Conditions detected: {conditions}
Return statements: {returns}
Recursive: {"Yes" if recursive else "No"}


8. ALGORITHM / PROCESSING PATTERN
------------------------------------------------------------
{algorithm}

Explanation:
{algorithm_explanation}


9. INPUT -> PROCESSING -> OUTPUT
------------------------------------------------------------
INPUT:
{input_summary}

PROCESSING:
{processing_summary}

OUTPUT:
{output_summary}


10. HOW THE CODE WORKS
------------------------------------------------------------
The following explanation is generated from the
structural analysis of the Python code:

{step_text}


11. TIME COMPLEXITY
------------------------------------------------------------
{time_complexity}

Explanation:
{time_explanation}


12. SPACE COMPLEXITY
------------------------------------------------------------
{space_complexity}

Explanation:
{space_explanation}


============================================================
                    END OF REPORT
============================================================
"""

    return documentation