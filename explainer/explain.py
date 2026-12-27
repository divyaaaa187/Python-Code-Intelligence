"""
D*CODE - Python Natural Language Explanation Engine

Generates structured explanations from Python AST and static
analysis results.

No LLM, external API, eval(), or exec() is used.
"""

import ast
import operator
from collections import Counter


# ==========================================================
# CONSTANTS
# ==========================================================

_FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)

_BINARY_OPERATORS = {
    ast.Add: ("addition", operator.add),
    ast.Sub: ("subtraction", operator.sub),
    ast.Mult: ("multiplication", operator.mul),
    ast.Div: ("division", operator.truediv),
    ast.FloorDiv: ("integer division", operator.floordiv),
    ast.Mod: ("remainder calculation", operator.mod),
    ast.Pow: ("exponentiation", operator.pow),
}

_COMPARISONS = {
    ast.Eq: "equal to",
    ast.NotEq: "not equal to",
    ast.Lt: "less than",
    ast.LtE: "less than or equal to",
    ast.Gt: "greater than",
    ast.GtE: "greater than or equal to",
    ast.Is: "identical to",
    ast.IsNot: "not identical to",
    ast.In: "contained in",
    ast.NotIn: "not contained in",
}

_UNARY_OPERATORS = {
    ast.USub: "negative",
    ast.UAdd: "positive",
    ast.Not: "logical negation of",
}


# ==========================================================
# GENERAL HELPERS
# ==========================================================

def _unparse(node):
    if node is None:
        return ""

    try:
        return ast.unparse(node)
    except Exception:
        return type(node).__name__


def _line(node):
    return getattr(node, "lineno", None)


def _unique(items):
    return list(dict.fromkeys(items))


def _plural(count, singular, plural=None):
    return singular if count == 1 else (plural or singular + "s")


def _function_parameters(node):
    args = node.args

    parameters = []

    for arg in args.posonlyargs:
        parameters.append(arg.arg)

    for arg in args.args:
        parameters.append(arg.arg)

    if args.vararg:
        parameters.append("*" + args.vararg.arg)

    for arg in args.kwonlyargs:
        parameters.append(arg.arg)

    if args.kwarg:
        parameters.append("**" + args.kwarg.arg)

    return parameters


def _is_function(node):
    return isinstance(node, _FUNCTIONS)


def _is_constant(value):
    return isinstance(value, (int, float, str, bool, type(None)))


# ==========================================================
# SAFE STATIC VALUE EVALUATION
# ==========================================================

def _static_value(node, environment):
    """
    Evaluate a restricted set of expressions.

    This is not Python execution. Unsupported expressions
    return None rather than being guessed.
    """

    if node is None:
        return None

    if isinstance(node, ast.Constant):
        return node.value

    if isinstance(node, ast.Name):
        return environment.get(node.id)

    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        values = [
            _static_value(item, environment)
            for item in node.elts
        ]

        if any(value is None for value in values):
            return None

        try:
            if isinstance(node, ast.List):
                return values

            if isinstance(node, ast.Tuple):
                return tuple(values)

            return set(values)

        except TypeError:
            return None

    if isinstance(node, ast.Dict):
        result = {}

        for key, value in zip(node.keys, node.values):
            evaluated_key = _static_value(key, environment)
            evaluated_value = _static_value(value, environment)

            if evaluated_key is None or evaluated_value is None:
                return None

            try:
                result[evaluated_key] = evaluated_value
            except TypeError:
                return None

        return result

    if isinstance(node, ast.BinOp):

        left = _static_value(node.left, environment)
        right = _static_value(node.right, environment)

        operation = _BINARY_OPERATORS.get(type(node.op))

        if operation and left is not None and right is not None:
            try:
                result = operation[1](left, right)

                if isinstance(result, (str, list, tuple)):
                    if len(result) > 1000:
                        return None

                if isinstance(result, (int, float)):
                    if abs(result) > 10 ** 100:
                        return None

                return result

            except (ArithmeticError, TypeError, ValueError, OverflowError):
                return None

    if isinstance(node, ast.UnaryOp):

        value = _static_value(node.operand, environment)

        if value is None:
            return None

        try:
            if isinstance(node.op, ast.USub):
                return -value

            if isinstance(node.op, ast.UAdd):
                return +value

            if isinstance(node.op, ast.Not):
                return not value

        except (TypeError, ValueError):
            return None

    if isinstance(node, ast.Compare):

        left = _static_value(node.left, environment)

        for operation_node, comparator in zip(
            node.ops,
            node.comparators
        ):
            right = _static_value(comparator, environment)

            if left is None or right is None:
                return None

            operations = {
                ast.Eq: operator.eq,
                ast.NotEq: operator.ne,
                ast.Lt: operator.lt,
                ast.LtE: operator.le,
                ast.Gt: operator.gt,
                ast.GtE: operator.ge,
                ast.Is: operator.is_,
                ast.IsNot: operator.is_not,
                ast.In: lambda a, b: a in b,
                ast.NotIn: lambda a, b: a not in b,
            }

            operation = operations.get(type(operation_node))

            if operation is None:
                return None

            try:
                if not operation(left, right):
                    return False
            except (TypeError, ValueError):
                return None

            left = right

        return True

    if isinstance(node, ast.BoolOp):

        values = [
            _static_value(value, environment)
            for value in node.values
        ]

        if any(value is None for value in values):
            return None

        try:
            if isinstance(node.op, ast.And):
                return all(values)

            if isinstance(node.op, ast.Or):
                return any(values)

        except (TypeError, ValueError):
            return None

    if isinstance(node, ast.IfExp):

        condition = _static_value(node.test, environment)

        if condition is True:
            return _static_value(node.body, environment)

        if condition is False:
            return _static_value(node.orelse, environment)

    return None


# ==========================================================
# EXPRESSION EXPLANATIONS
# ==========================================================

def _explain_expression(node, environment=None):

    if environment is None:
        environment = {}

    if isinstance(node, ast.Constant):
        return f"the value {repr(node.value)}"

    if isinstance(node, ast.Name):

        if node.id in environment:
            value = environment[node.id]

            if _is_constant(value):
                return f"the variable '{node.id}' (value: {value})"

        return f"the variable '{node.id}'"

    if isinstance(node, ast.BinOp):

        left = _explain_expression(node.left, environment)
        right = _explain_expression(node.right, environment)

        operation = _BINARY_OPERATORS.get(type(node.op))

        if operation:
            return (
                f"{operation[0]} using {left} and {right}"
            )

    if isinstance(node, ast.Compare):

        left = _unparse(node.left)

        comparisons = []

        for operation, comparator in zip(
            node.ops,
            node.comparators
        ):
            operator_text = _COMPARISONS.get(
                type(operation),
                "compared with"
            )

            comparisons.append(
                f"{operator_text} {_unparse(comparator)}"
            )

        return (
            f"checking whether {left} "
            + " and ".join(comparisons)
        )

    if isinstance(node, ast.Call):

        return (
            f"calling '{_unparse(node.func)}' "
            "with the supplied arguments"
        )

    if isinstance(node, ast.List):
        return "creating a list"

    if isinstance(node, ast.Tuple):
        return "creating a tuple"

    if isinstance(node, ast.Dict):
        return "creating a dictionary"

    if isinstance(node, ast.Set):
        return "creating a set"

    if isinstance(node, ast.Subscript):
        return (
            f"accessing an element of '{_unparse(node.value)}' "
            f"using index or key '{_unparse(node.slice)}'"
        )

    if isinstance(node, ast.Attribute):
        return (
            f"accessing attribute '{node.attr}' "
            f"of '{_unparse(node.value)}'"
        )

    if isinstance(node, ast.UnaryOp):

        description = _UNARY_OPERATORS.get(
            type(node.op),
            "applying an operation to"
        )

        return (
            f"{description} "
            f"{_explain_expression(node.operand, environment)}"
        )

    if isinstance(node, ast.IfExp):
        return (
            f"selecting a value depending on "
            f"whether '{_unparse(node.test)}' is true"
        )

    return f"evaluating the expression '{_unparse(node)}'"


# ==========================================================
# PROGRAM INFORMATION
# ==========================================================

class ProgramModel:

    def __init__(self, source):

        self.source = source
        self.tree = ast.parse(source)

        self.functions = {}
        self.classes = {}
        self.imports = []
        self.calls = []
        self.global_variables = []

        self._collect()

    def _collect(self):

        for node in ast.walk(self.tree):

            if _is_function(node):
                self.functions[node.name] = node

            elif isinstance(node, ast.ClassDef):
                self.classes[node.name] = node

            elif isinstance(node, ast.Import):
                for alias in node.names:
                    self.imports.append(alias.name)

            elif isinstance(node, ast.ImportFrom):
                self.imports.append(
                    node.module or "relative module"
                )

            elif isinstance(node, ast.Call):
                self.calls.append(node)

        for node in self.tree.body:

            if isinstance(node, (ast.Assign, ast.AnnAssign)):

                targets = (
                    node.targets
                    if isinstance(node, ast.Assign)
                    else [node.target]
                )

                for target in targets:

                    if isinstance(target, ast.Name):
                        self.global_variables.append(target.id)

        self.imports = _unique(self.imports)
        self.global_variables = _unique(self.global_variables)

    def function_calls(self, function_node):

        calls = []

        for node in ast.walk(function_node):

            if isinstance(node, ast.Call):

                if isinstance(node.func, ast.Name):
                    calls.append(node.func.id)

                elif isinstance(node.func, ast.Attribute):
                    calls.append(node.func.attr)

        return _unique(calls)


# ==========================================================
# PURPOSE GENERATION
# ==========================================================

def _function_purpose(node):

    operations = Counter()
    variables = []
    conditions = 0
    loops = 0
    returns = 0
    calls = []

    for child in ast.walk(node):

        if isinstance(child, ast.BinOp):
            operations[type(child.op).__name__] += 1

        elif isinstance(child, ast.Compare):
            conditions += 1

        elif isinstance(child, (ast.For, ast.While)):
            loops += 1

        elif isinstance(child, ast.Return):
            returns += 1

        elif isinstance(child, ast.Call):
            calls.append(_unparse(child.func))

        elif isinstance(child, ast.Name):
            if isinstance(child.ctx, ast.Store):
                variables.append(child.id)

    parts = []

    if operations:
        operation_names = {
            "Add": "arithmetic addition",
            "Sub": "subtraction",
            "Mult": "multiplication",
            "Div": "division",
            "FloorDiv": "integer division",
            "Mod": "remainder calculation",
            "Pow": "exponentiation",
        }

        descriptions = [
            operation_names.get(name, name)
            for name in operations
        ]

        parts.append(
            "performs " + ", ".join(descriptions)
        )

    if conditions:
        parts.append(
            f"uses {conditions} conditional comparison(s)"
        )

    if loops:
        parts.append(
            f"contains {loops} loop(s) for repeated processing"
        )

    if calls:
        parts.append(
            "invokes " + ", ".join(_unique(calls)[:5])
        )

    if returns:
        parts.append(
            "contains a return statement"
        )

    if parts:
        return (
            f"Function '{node.name}' "
            + " and ".join(parts)
            + "."
        )

    return (
        f"Function '{node.name}' defines a reusable block "
        "of operations."
    )


# ==========================================================
# FUNCTION EXPLANATION
# ==========================================================

def _function_info(node, model):

    parameters = _function_parameters(node)

    details = []

    if parameters:
        details.append(
            "Receives the following parameters: "
            + ", ".join(parameters)
            + "."
        )
    else:
        details.append(
            "Does not declare any explicit input parameters."
        )

    calls = model.function_calls(node)

    if calls:
        details.append(
            "Contains calls to: "
            + ", ".join(calls)
            + "."
        )

    returns = [
        child for child in ast.walk(node)
        if isinstance(child, ast.Return)
    ]

    if returns:
        details.append(
            "Contains return statement(s) that send "
            "a value or control back to the caller."
        )
    else:
        details.append(
            "No explicit return statement was identified."
        )

    if any(
        isinstance(child, (ast.For, ast.While))
        for child in ast.walk(node)
    ):
        details.append(
            "Uses iteration to repeat part of its processing."
        )

    if node.args.vararg:
        details.append(
            f"Accepts additional positional arguments through "
            f"*{node.args.vararg.arg}."
        )

    if node.args.kwarg:
        details.append(
            f"Accepts additional keyword arguments through "
            f"**{node.args.kwarg.arg}."
        )

    return {
        "name": node.name,
        "line": _line(node),
        "parameters": parameters,
        "purpose": _function_purpose(node),
        "details": details,
        "steps": _narrate(
            node.body,
            {},
            model,
            depth=0,
            expand_calls=False
        ),
        "is_async": isinstance(node, ast.AsyncFunctionDef),
        "calls": calls,
    }


# ==========================================================
# CLASS EXPLANATION
# ==========================================================

def _class_info(node):

    methods = [
        child for child in node.body
        if _is_function(child)
    ]

    bases = [_unparse(base) for base in node.bases]

    attributes = []

    for method in methods:

        for child in ast.walk(method):

            if isinstance(child, ast.Attribute):
                if isinstance(child.ctx, ast.Store):
                    attributes.append(child.attr)

    return {
        "name": node.name,
        "line": _line(node),
        "bases": bases,
        "methods": [method.name for method in methods],
        "attributes": _unique(attributes),
        "description": (
            f"Class '{node.name}' defines a type that groups "
            f"related attributes and methods."
        ),
    }


# ==========================================================
# CONTROL-FLOW EXPLANATION
# ==========================================================

def _condition_explanation(node, environment):

    condition = _unparse(node.test)
    value = _static_value(node.test, environment)

    if value is True:
        return (
            f"The condition '{condition}' evaluates to True. "
            "The if branch is selected."
        )

    if value is False:
        return (
            f"The condition '{condition}' evaluates to False. "
            "The alternative branch is selected."
        )

    return (
        f"The program evaluates '{condition}' to decide "
        "which branch should execute. Its result depends "
        "on values that cannot currently be established statically."
    )


# ==========================================================
# STATEMENT NARRATION
# ==========================================================

def _narrate(
    statements,
    environment,
    model,
    depth=0,
    expand_calls=True,
    call_stack=None
):

    if call_stack is None:
        call_stack = set()

    steps = []

    def add(text, node, current_depth=depth):

        steps.append({
            "text": text,
            "line": _line(node),
            "depth": current_depth
        })

    for node in statements:

        # --------------------------------------------------
        # ASSIGNMENT
        # --------------------------------------------------

        if isinstance(node, (ast.Assign, ast.AnnAssign)):

            value_node = node.value

            if value_node is None:
                continue

            description = _explain_expression(
                value_node,
                environment
            )

            targets = (
                node.targets
                if isinstance(node, ast.Assign)
                else [node.target]
            )

            for target in targets:

                if isinstance(target, ast.Name):

                    value = _static_value(
                        value_node,
                        environment
                    )

                    environment[target.id] = value

                    add(
                        f"Assigns the result of {description} "
                        f"to variable '{target.id}'.",
                        node
                    )

                    if value is not None:
                        add(
                            f"At this point, '{target.id}' "
                            f"has the value {value}.",
                            node
                        )

                elif isinstance(target, (ast.Attribute, ast.Subscript)):

                    add(
                        f"Updates { _unparse(target) } "
                        f"using {description}.",
                        node
                    )

                else:

                    add(
                        f"Stores the result of {description} "
                        f"in the target '{_unparse(target)}'.",
                        node
                    )

        # --------------------------------------------------
        # AUGMENTED ASSIGNMENT
        # --------------------------------------------------

        elif isinstance(node, ast.AugAssign):

            target = _unparse(node.target)
            value = _unparse(node.value)

            operation = _BINARY_OPERATORS.get(type(node.op))

            if operation:
                description = operation[0]
            else:
                description = "an update operation"

            old_value = None

            if isinstance(node.target, ast.Name):
                old_value = environment.get(node.target.id)

            right_value = _static_value(
                node.value,
                environment
            )

            new_value = None

            if (
                operation
                and old_value is not None
                and right_value is not None
            ):
                try:
                    new_value = operation[1](
                        old_value,
                        right_value
                    )
                except (ArithmeticError, TypeError, ValueError):
                    pass

            if isinstance(node.target, ast.Name):
                environment[node.target.id] = new_value

            add(
                f"Updates '{target}' through {description} "
                f"using '{value}'.",
                node
            )

            if new_value is not None:
                add(
                    f"The updated value of '{target}' is {new_value}.",
                    node
                )

        # --------------------------------------------------
        # IF CONDITION
        # --------------------------------------------------

        elif isinstance(node, ast.If):

            add(
                _condition_explanation(node, environment),
                node
            )

            condition_value = _static_value(
                node.test,
                environment
            )

            if condition_value is True:

                branch_environment = environment.copy()

                branch_steps = _narrate(
                    node.body,
                    branch_environment,
                    model,
                    depth + 1,
                    expand_calls,
                    call_stack
                )

                steps.extend(branch_steps)
                environment.update(branch_environment)

            elif condition_value is False:

                branch_environment = environment.copy()

                branch_steps = _narrate(
                    node.orelse,
                    branch_environment,
                    model,
                    depth + 1,
                    expand_calls,
                    call_stack
                )

                steps.extend(branch_steps)
                environment.update(branch_environment)

            else:

                add(
                    "Possible operations in the true branch:",
                    node
                )

                steps.extend(
                    _narrate(
                        node.body,
                        environment.copy(),
                        model,
                        depth + 1,
                        expand_calls,
                        call_stack
                    )
                )

                if node.orelse:

                    add(
                        "Possible operations in the alternative branch:",
                        node
                    )

                    steps.extend(
                        _narrate(
                            node.orelse,
                            environment.copy(),
                            model,
                            depth + 1,
                            expand_calls,
                            call_stack
                        )
                    )

        # --------------------------------------------------
        # FOR LOOP
        # --------------------------------------------------

        elif isinstance(node, ast.For):

            add(
                f"Begins a for loop that iterates over "
                f"'{_unparse(node.iter)}'. "
                f"The loop variable is '{_unparse(node.target)}'.",
                node
            )

            iterable_value = _static_value(
                node.iter,
                environment
            )

            if (
                isinstance(iterable_value, (list, tuple, str))
                and len(iterable_value) <= 20
            ):

                add(
                    f"The iterable contains {len(iterable_value)} "
                    "item(s), so the loop body has a bounded "
                    "number of iterations.",
                    node
                )

            add(
                "The loop body contains the following operations:",
                node
            )

            loop_environment = environment.copy()

            steps.extend(
                _narrate(
                  node.body,
                  loop_environment,
                  model,
                  depth + 1,
                  expand_calls,
                  call_stack
                )
         )

            # Values modified inside a loop cannot generally be
            # assumed to have a fixed value after the loop.
            modified_names = set()

            for statement in ast.walk(node):
              if isinstance(statement, ast.Name):
                 if isinstance(statement.ctx, (ast.Store, ast.Del)):
                    modified_names.add(statement.id)

            for name in modified_names:
               if name in environment:
                 environment[name] = None

            if node.orelse:
                add(
                    "The loop also defines an else block "
                    "that runs after normal loop completion.",
                    node
                )

                steps.extend(
                    _narrate(
                        node.orelse,
                        environment.copy(),
                        model,
                        depth + 1,
                        expand_calls,
                        call_stack
                    )
                )

        # --------------------------------------------------
        # WHILE LOOP
        # --------------------------------------------------

        elif isinstance(node, ast.While):

            add(
                f"Begins a while loop that repeats while "
                f"'{_unparse(node.test)}' evaluates to True.",
                node
            )

            add(
                "The loop body contains the following operations:",
                node
            )

            steps.extend(
                _narrate(
                    node.body,
                    environment.copy(),
                    model,
                    depth + 1,
                    expand_calls,
                    call_stack
                )
            )

            if node.orelse:
                add(
                    "The while loop also contains an else block.",
                    node
                )

                steps.extend(
                    _narrate(
                        node.orelse,
                        environment.copy(),
                        model,
                        depth + 1,
                        expand_calls,
                        call_stack
                    )
                )

        # --------------------------------------------------
        # FUNCTION DEFINITIONS
        # --------------------------------------------------

        elif _is_function(node):

            add(
                f"Defines function '{node.name}'. "
                "Its body executes when the function is called.",
                node
            )

        # --------------------------------------------------
        # CLASS DEFINITIONS
        # --------------------------------------------------

        elif isinstance(node, ast.ClassDef):

            add(
                f"Defines class '{node.name}', which groups "
                "related attributes and methods.",
                node
            )

        # --------------------------------------------------
        # RETURN
        # --------------------------------------------------

        elif isinstance(node, ast.Return):

            if node.value is None:

                add(
                    "Returns control to the calling code "
                    "without an explicit value.",
                    node
                )

            else:

                add(
                    f"Returns the result of "
                    f"{_explain_expression(node.value, environment)} "
                    "to the calling function.",
                    node
                )

        # --------------------------------------------------
        # FUNCTION CALLS AND EXPRESSIONS
        # --------------------------------------------------

        elif isinstance(node, ast.Expr):

            expression = node.value

            if isinstance(expression, ast.Call):

                function_name = (
                    expression.func.id
                    if isinstance(expression.func, ast.Name)
                    else _unparse(expression.func)
                )

                if function_name == "print":

                    arguments = [
                        _unparse(arg)
                        for arg in expression.args
                    ]

                    add(
                        "Displays "
                        + (
                            ", ".join(arguments)
                            if arguments
                            else "an empty line"
                        )
                        + " on the screen.",
                        node
                    )

                elif (
                    expand_calls
                    and isinstance(expression.func, ast.Name)
                    and function_name in model.functions
                ):

                    add(
                        f"Calls user-defined function "
                        f"'{function_name}'.",
                        node
                    )

                    function = model.functions[function_name]

                    if function_name in call_stack or depth >= 8:

                        add(
                            f"The internal execution of "
                            f"'{function_name}' is not expanded "
                            "further because it is recursive "
                            "or exceeds the explanation depth limit.",
                            node
                        )

                    else:

                        function_environment = {}

                        for parameter, argument in zip(
                            function.args.args,
                            expression.args
                        ):

                            value = _static_value(
                                argument,
                                environment
                            )

                            function_environment[parameter.arg] = value

                            add(
                                f"Passes '{_unparse(argument)}' "
                                f"to parameter '{parameter.arg}'.",
                                node,
                                depth + 1
                            )

                        call_stack.add(function_name)

                        steps.extend(
                            _narrate(
                                function.body,
                                function_environment,
                                model,
                                depth + 1,
                                expand_calls,
                                call_stack
                            )
                        )

                        call_stack.remove(function_name)

                        add(
                            f"Completes the expanded explanation "
                            f"of function '{function_name}'.",
                            node
                        )

                else:

                    add(
                        f"Executes the call "
                        f"'{_unparse(expression)}'. "
                        "Its internal behaviour is not expanded "
                        "by the current explanation engine.",
                        node
                    )

            elif isinstance(expression, ast.Await):

                add(
                    f"Waits for the asynchronous operation "
                    f"'{_unparse(expression.value)}' to complete.",
                    node
                )

            else:

                add(
                    f"Evaluates the expression '{_unparse(expression)}'.",
                    node
                )

        # --------------------------------------------------
        # TRY / EXCEPT
        # --------------------------------------------------

        elif isinstance(node, ast.Try):

            add(
                "Begins exception-handling logic using a try block.",
                node
            )

            steps.extend(
                _narrate(
                    node.body,
                    environment.copy(),
                    model,
                    depth + 1,
                    expand_calls,
                    call_stack
                )
            )

            for handler in node.handlers:

                exception_name = (
                    _unparse(handler.type)
                    if handler.type
                    else "any exception"
                )

                add(
                    f"Defines an exception handler for "
                    f"'{exception_name}'.",
                    handler
                )

                steps.extend(
                    _narrate(
                        handler.body,
                        environment.copy(),
                        model,
                        depth + 1,
                        expand_calls,
                        call_stack
                    )
                )

            if node.finalbody:

                add(
                    "Defines a finally block that runs "
                    "during normal or exceptional completion.",
                    node
                )

                steps.extend(
                    _narrate(
                        node.finalbody,
                        environment.copy(),
                        model,
                        depth + 1,
                        expand_calls,
                        call_stack
                    )
                )

        # --------------------------------------------------
        # WITH STATEMENT
        # --------------------------------------------------

        elif isinstance(node, (ast.With, ast.AsyncWith)):

            add(
                "Enters a context-managed block using "
                f"'{_unparse(node.items[0].context_expr)}'.",
                node
            )

            steps.extend(
                _narrate(
                    node.body,
                    environment.copy(),
                    model,
                    depth + 1,
                    expand_calls,
                    call_stack
                )
            )

        # --------------------------------------------------
        # BREAK AND CONTINUE
        # --------------------------------------------------

        elif isinstance(node, ast.Break):

            add(
                "Terminates the current loop using break.",
                node
            )

        elif isinstance(node, ast.Continue):

            add(
                "Skips the remaining statements in the current "
                "iteration and proceeds to the next iteration.",
                node
            )

        # --------------------------------------------------
        # RAISE
        # --------------------------------------------------

        elif isinstance(node, ast.Raise):

            if node.exc:
                add(
                    f"Raises exception '{_unparse(node.exc)}'.",
                    node
                )
            else:
                add(
                    "Re-raises the currently handled exception.",
                    node
                )

        # --------------------------------------------------
        # PASS
        # --------------------------------------------------

        elif isinstance(node, ast.Pass):

            add(
                "Uses pass as a placeholder without performing "
                "an operation.",
                node
            )

        # --------------------------------------------------
        # DELETE
        # --------------------------------------------------

        elif isinstance(node, ast.Delete):

            add(
                f"Deletes the target '{_unparse(node.targets[0])}'.",
                node
            )

        # --------------------------------------------------
        # ASSERT
        # --------------------------------------------------

        elif isinstance(node, ast.Assert):

            add(
                f"Checks the assertion '{_unparse(node.test)}'. "
                "An AssertionError is raised if it evaluates to False.",
                node
            )

        # --------------------------------------------------
        # GLOBAL / NONLOCAL
        # --------------------------------------------------

        elif isinstance(node, ast.Global):

            add(
                "Declares global variable access for "
                + ", ".join(node.names)
                + ".",
                node
            )

        elif isinstance(node, ast.Nonlocal):

            add(
                "Declares access to variables in an enclosing "
                "function scope: "
                + ", ".join(node.names)
                + ".",
                node
            )

    return steps


# ==========================================================
# PROGRAM SUMMARY
# ==========================================================

def _summary(model):

    tree = model.tree

    functions = list(model.functions.keys())
    classes = list(model.classes.keys())

    top_level_calls = [
        node for node in tree.body
        if isinstance(node, ast.Expr)
        and isinstance(node.value, ast.Call)
    ]

    statements = len(tree.body)

    summary = []

    summary.append(
        f"The submitted program contains {statements} "
        "top-level statement(s)."
    )

    summary.append(
        f"It defines {len(functions)} "
        f"{_plural(len(functions), 'function')} and "
        f"{len(classes)} {_plural(len(classes), 'class')}."
    )

    if functions:
        summary.append(
            "The defined functions are: "
            + ", ".join(functions)
            + "."
        )

    if classes:
        summary.append(
            "The defined classes are: "
            + ", ".join(classes)
            + "."
        )

    if model.imports:
        summary.append(
            "The program imports: "
            + ", ".join(model.imports)
            + "."
        )

    if top_level_calls:
        summary.append(
            "The top-level code contains executable function "
            "calls or expressions."
        )

    if not top_level_calls and not functions and not classes:
        summary.append(
            "The program primarily contains declarations "
            "or sequential statements."
        )

    return summary


# ==========================================================
# EXECUTION WALKTHROUGH
# ==========================================================

def _how_it_runs(model):

    tree = model.tree

    steps = []

    main_statements = []

    for node in tree.body:

        if _is_function(node) or isinstance(node, ast.ClassDef):
            continue

        # Skip the main guard itself; explain its body separately.
        if isinstance(node, ast.If):
            condition = _unparse(node.test)

            if "__name__" in condition and "__main__" in condition:

                steps.append({
                    "text": (
                        "The program contains a main-entry guard. "
                        "Its body runs when the file is executed "
                        "as the main program."
                    ),
                    "line": _line(node),
                    "depth": 0
                })

                main_statements.extend(node.body)
                continue

        main_statements.append(node)

    steps.extend(
        _narrate(
            main_statements,
            {},
            model,
            depth=0,
            expand_calls=True
        )
    )

    if not steps:
        steps.append({
            "text": (
                "No executable top-level statements were "
                "identified in the submitted program."
            ),
            "line": None,
            "depth": 0
        })

    return steps


# ==========================================================
# CONCEPT IDENTIFICATION
# ==========================================================

def _concepts(model):

    tree = model.tree

    counts = Counter()

    for node in ast.walk(tree):

        if isinstance(node, ast.If):
            counts["Conditional statements"] += 1

        elif isinstance(node, ast.For):
            counts["For loops"] += 1

        elif isinstance(node, ast.While):
            counts["While loops"] += 1

        elif _is_function(node):
            counts["Functions"] += 1

        elif isinstance(node, ast.ClassDef):
            counts["Classes"] += 1

        elif isinstance(node, ast.ListComp):
            counts["List comprehensions"] += 1

        elif isinstance(node, ast.DictComp):
            counts["Dictionary comprehensions"] += 1

        elif isinstance(node, ast.SetComp):
            counts["Set comprehensions"] += 1

        elif isinstance(node, ast.GeneratorExp):
            counts["Generator expressions"] += 1

        elif isinstance(node, ast.Lambda):
            counts["Lambda functions"] += 1

        elif isinstance(node, ast.Try):
            counts["Exception handling"] += 1

        elif isinstance(node, ast.With):
            counts["Context managers"] += 1

        elif isinstance(node, ast.Yield):
            counts["Generators"] += 1

        elif isinstance(node, ast.Await):
            counts["Asynchronous operations"] += 1

        elif isinstance(node, ast.Import):
            counts["Module imports"] += 1

        elif isinstance(node, ast.Global):
            counts["Global scope"] += 1

        elif isinstance(node, ast.Nonlocal):
            counts["Nonlocal scope"] += 1

    concepts = []

    descriptions = {
        "Conditional statements":
            "Uses conditions to select between alternative execution paths.",

        "For loops":
            "Uses for loops to process iterable elements.",

        "While loops":
            "Uses while loops to repeat operations while a condition holds.",

        "Functions":
            "Organises operations into reusable callable blocks.",

        "Classes":
            "Uses object-oriented structures to group data and behaviour.",

        "List comprehensions":
            "Constructs lists through compact iteration expressions.",

        "Dictionary comprehensions":
            "Constructs dictionaries through key-value iteration expressions.",

        "Set comprehensions":
            "Constructs sets through iteration expressions.",

        "Generator expressions":
            "Uses lazy iteration to produce values as needed.",

        "Lambda functions":
            "Defines anonymous functions using lambda expressions.",

        "Exception handling":
            "Uses exception-handling structures to manage errors.",

        "Context managers":
            "Uses managed execution contexts, commonly for resource handling.",

        "Generators":
            "Uses yield to produce values across successive iterations.",

        "Asynchronous operations":
            "Uses asynchronous execution constructs.",

        "Module imports":
            "Imports external or standard-library functionality.",

        "Global scope":
            "Declares variables that refer to the module-level namespace.",

        "Nonlocal scope":
            "Refers to variables in an enclosing function scope.",
    }

    for name, count in counts.items():

        concepts.append({
            "name": name,
            "count": count,
            "description": descriptions.get(name, "")
        })

    return concepts


# ==========================================================
# COMPLEXITY EXPLANATION
# ==========================================================

def _complexity_explanation(result):

    complexity = result.get("complexity", {})

    output = {
        "time": [],
        "space": [],
    }

    estimated_time = complexity.get(
        "estimated_time_complexity"
    )

    if estimated_time:

        output["time"].append(
            f"The analyzer estimates the program's time complexity "
            f"as {estimated_time}."
        )

    else:

        output["time"].append(
            "A reliable overall time-complexity estimate "
            "is not available."
        )

    loop_count = complexity.get("total_loops", 0)
    loop_depth = complexity.get("maximum_loop_depth", 0)

    output["time"].append(
        f"The program contains {loop_count} loop(s), "
        f"with a maximum nesting depth of {loop_depth}."
    )

    cyclomatic = complexity.get("cyclomatic_complexity")

    if cyclomatic is not None:

        output["time"].append(
            f"The reported cyclomatic complexity is {cyclomatic}. "
            "This indicates the number of independent decision paths "
            "represented by the analyzer's metric."
        )

    for name, details in complexity.get(
        "function_complexity", {}
    ).items():

        output["time"].append(
            f"Function '{name}' has cyclomatic complexity "
            f"{details.get('cyclomatic_complexity', 'unknown')}."
        )

    output["space"].append(
        "Space complexity describes how memory requirements "
        "grow with input size."
    )

    output["space"].append(
        "The current integrated analyzer does not provide "
        "a complete space-complexity estimate. Exact memory "
        "requirements depend on runtime values, data structures, "
        "object allocation and recursion."
    )

    return output


# ==========================================================
# FUNCTION RELATIONSHIPS
# ==========================================================

def _relationships(model, result):

    relationships = []

    interprocedural = result.get("interprocedural", {})

    call_edges = interprocedural.get("call_edges", [])

    if call_edges:

        for edge in call_edges:

            relationships.append({
                "caller": edge.get("caller", "Unknown"),
                "callee": edge.get("callee", "Unknown"),
                "line": edge.get("line"),
                "description": (
                    f"{edge.get('caller', 'Unknown')} "
                    f"calls {edge.get('callee', 'Unknown')}."
                )
            })

    else:

        for name, function in model.functions.items():

            for called in model.function_calls(function):

                if called in model.functions:

                    relationships.append({
                        "caller": name,
                        "callee": called,
                        "line": _line(function),
                        "description": (
                            f"Function '{name}' calls "
                            f"function '{called}'."
                        )
                    })

    return relationships


# ==========================================================
# ANALYSIS FINDINGS
# ==========================================================

def _analysis_findings(result):

    issues = []

    quality = result.get("quality", {})

    if isinstance(quality, dict):

        for key, value in quality.items():

            if isinstance(value, list):

                for item in value:

                    if isinstance(item, dict):

                        message = (
                            item.get("message")
                            or item.get("description")
                            or str(item)
                        )

                        issues.append({
                            "category": key,
                            "message": message,
                            "line": item.get("line")
                        })

                    else:

                        issues.append({
                            "category": key,
                            "message": str(item),
                            "line": None
                        })

    return issues


# ==========================================================
# DATA-FLOW INSIGHTS
# ==========================================================

def _data_flow_insights(result):

    insights = []

    data_flow = result.get("data_flow", {})

    if not isinstance(data_flow, dict):
        return insights

    assignments = data_flow.get("assignments", [])

    reads = data_flow.get("variable_reads", [])
    writes = data_flow.get("variable_writes", [])

    if assignments:

        insights.append(
            f"The data-flow analyzer identified "
            f"{len(assignments)} assignment record(s)."
        )

    if reads:

        insights.append(
            f"It identified {len(reads)} variable read record(s)."
        )

    if writes:

        insights.append(
            f"It identified {len(writes)} variable write record(s)."
        )

    dependencies = data_flow.get("dependencies", [])

    if dependencies:

        insights.append(
            f"The analyzer identified {len(dependencies)} "
            "variable dependency relationship(s)."
        )

    return insights


# ==========================================================
# CONTROL-FLOW INSIGHTS
# ==========================================================

def _control_flow_insights(result):

    insights = []

    control_flow = result.get("control_flow", {})

    if not isinstance(control_flow, dict):
        return insights

    conditions = control_flow.get("conditions", [])
    loops = control_flow.get("loops", [])

    insights.append(
        f"The control-flow analysis identified "
        f"{len(conditions)} condition(s) and "
        f"{len(loops)} loop(s)."
    )

    for condition in conditions:

        insights.append(
            f"Decision point at line "
            f"{condition.get('line', 'unknown')}: "
            f"{condition.get('condition', 'condition not specified')}."
        )

    return insights


# ==========================================================
# MAIN EXPLANATION FUNCTION
# ==========================================================

def explain_code(source, result=None):

    if not isinstance(source, str):
        raise TypeError("Source code must be a string.")

    if not source.strip():
        raise ValueError("Source code cannot be empty.")

    if result is None:
        result = {}

    model = ProgramModel(source)

    functions = [
        _function_info(node, model)
        for node in model.functions.values()
    ]

    classes = [
        _class_info(node)
        for node in model.classes.values()
    ]

    complexity = _complexity_explanation(result)

    relationships = _relationships(model, result)

    issues = _analysis_findings(result)

    data_flow_insights = _data_flow_insights(result)

    control_flow_insights = _control_flow_insights(result)

    concepts = _concepts(model)

    return {
        "summary": _summary(model),

        "how_it_runs": _how_it_runs(model),

        "classes": classes,

        "functions": functions,

        "concepts": concepts,

        "complexity": complexity,

        "relationships": relationships,

        "issues": issues,

        "data_flow_insights": data_flow_insights,

        "control_flow_insights": control_flow_insights,

        "metadata": {
            "engine": "D*CODE AST-Based NLG",
            "version": "2.0",
            "llm_used": False,
            "analysis_type": "Static Analysis",
            "functions_identified": len(functions),
            "classes_identified": len(classes),
            "concepts_identified": len(concepts),
        }
    }