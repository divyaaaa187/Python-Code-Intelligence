import ast
import operator


class UnsupportedOperation(Exception):
    pass


class ReturnSignal(Exception):

    def __init__(self, value):
        self.value = value


class BreakSignal(Exception):
    pass


class ContinueSignal(Exception):
    pass


class SafeOutputPredictor:

    BINARY_OPERATORS = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow
    }

    COMPARISON_OPERATORS = {
        ast.Eq: operator.eq,
        ast.NotEq: operator.ne,
        ast.Lt: operator.lt,
        ast.LtE: operator.le,
        ast.Gt: operator.gt,
        ast.GtE: operator.ge,
        ast.In: lambda a, b: a in b,
        ast.NotIn: lambda a, b: a not in b,
        ast.Is: operator.is_,
        ast.IsNot: operator.is_not
    }

    UNARY_OPERATORS = {
        ast.UAdd: operator.pos,
        ast.USub: operator.neg,
        ast.Not: operator.not_
    }

    def __init__(
        self,
        max_steps=500,
        max_depth=10,
        max_iterations=100,
        max_collection_size=1000
    ):
        self.max_steps = max_steps
        self.max_depth = max_depth
        self.max_iterations = max_iterations
        self.max_collection_size = max_collection_size

        self.steps = 0
        self.output = []
        self.functions = {}
        self.trace = []

    # -----------------------------------------
    # EXECUTION TRACE
    # -----------------------------------------

    def _record(self, event, node=None, **details):

        self.trace.append({
            "event": event,
            "line": getattr(node, "lineno", None),
            **details
        })

    # -----------------------------------------
    # STEP LIMIT
    # -----------------------------------------

    def _step(self):

        self.steps += 1

        if self.steps > self.max_steps:
            raise UnsupportedOperation(
                "Maximum analysis step limit reached."
            )

    # -----------------------------------------
    # COLLECTION LIMIT
    # -----------------------------------------

    def _check_collection(self, value):

        if isinstance(value, (list, tuple, set, dict, range)):

            if len(value) > self.max_collection_size:
                raise UnsupportedOperation(
                    "Collection exceeds the supported size limit."
                )

        return value

    # -----------------------------------------
    # EXPRESSION EVALUATION
    # -----------------------------------------

    def _evaluate(self, node, environment, depth):

        self._step()

        # CONSTANTS
        if isinstance(node, ast.Constant):

            if isinstance(
                node.value,
                (int, float, str, bool, type(None))
            ):
                return node.value

            raise UnsupportedOperation(
                "Unsupported constant."
            )

        # VARIABLES
        if isinstance(node, ast.Name):

            if node.id in environment:
                return environment[node.id]

            raise UnsupportedOperation(
                f"Variable '{node.id}' has no known value."
            )

        # LIST
        if isinstance(node, ast.List):

            result = [
                self._evaluate(item, environment, depth)
                for item in node.elts
            ]

            return self._check_collection(result)

        # TUPLE
        if isinstance(node, ast.Tuple):

            result = tuple(
                self._evaluate(item, environment, depth)
                for item in node.elts
            )

            return self._check_collection(result)

        # SET
        if isinstance(node, ast.Set):

            result = {
                self._evaluate(item, environment, depth)
                for item in node.elts
            }

            return self._check_collection(result)

        # DICTIONARY
        if isinstance(node, ast.Dict):

            result = {}

            for key_node, value_node in zip(
                node.keys,
                node.values
            ):

                if key_node is None:
                    raise UnsupportedOperation(
                        "Dictionary unpacking is not supported."
                    )

                key = self._evaluate(
                    key_node, environment, depth
                )

                value = self._evaluate(
                    value_node, environment, depth
                )

                result[key] = value

            return self._check_collection(result)

        # BINARY OPERATIONS
        if isinstance(node, ast.BinOp):

            operation = self.BINARY_OPERATORS.get(
                type(node.op)
            )

            if operation is None:
                raise UnsupportedOperation(
                    "Unsupported arithmetic operator."
                )

            left = self._evaluate(
                node.left, environment, depth
            )

            right = self._evaluate(
                node.right, environment, depth
            )

            if isinstance(node.op, ast.Pow):

                if (
                    not isinstance(right, (int, float))
                    or abs(right) > 100
                ):
                    raise UnsupportedOperation(
                        "Exponent is outside the supported limit."
                    )

            try:
                result = operation(left, right)

            except Exception as error:
                raise UnsupportedOperation(
                    f"Arithmetic operation failed: {error}"
                )

            if isinstance(result, (int, float)):

                if abs(result) > 10**100:
                    raise UnsupportedOperation(
                        "Calculated value is too large."
                    )

            if isinstance(result, (list, tuple, str)):
                self._check_collection(result)

            return result

        # UNARY OPERATIONS
        if isinstance(node, ast.UnaryOp):

            operation = self.UNARY_OPERATORS.get(
                type(node.op)
            )

            if operation is None:
                raise UnsupportedOperation(
                    "Unsupported unary operator."
                )

            value = self._evaluate(
                node.operand, environment, depth
            )

            return operation(value)

        # COMPARISONS
        if isinstance(node, ast.Compare):

            left = self._evaluate(
                node.left, environment, depth
            )

            for operator_node, comparator in zip(
                node.ops,
                node.comparators
            ):

                operation = self.COMPARISON_OPERATORS.get(
                    type(operator_node)
                )

                if operation is None:
                    raise UnsupportedOperation(
                        "Unsupported comparison operator."
                    )

                right = self._evaluate(
                    comparator, environment, depth
                )

                try:
                    result = operation(left, right)

                except Exception as error:
                    raise UnsupportedOperation(
                        f"Comparison failed: {error}"
                    )

                if not result:
                    return False

                left = right

            return True

        # BOOLEAN OPERATIONS
        if isinstance(node, ast.BoolOp):

            if isinstance(node.op, ast.And):

                result = None

                for value_node in node.values:

                    result = self._evaluate(
                        value_node, environment, depth
                    )

                    if not result:
                        return result

                return result

            if isinstance(node.op, ast.Or):

                result = None

                for value_node in node.values:

                    result = self._evaluate(
                        value_node, environment, depth
                    )

                    if result:
                        return result

                return result

        # CONDITIONAL EXPRESSION
        if isinstance(node, ast.IfExp):

            condition = self._evaluate(
                node.test, environment, depth
            )

            selected = (
                node.body if condition
                else node.orelse
            )

            return self._evaluate(
                selected, environment, depth
            )

        # SUBSCRIPT
        if isinstance(node, ast.Subscript):

            value = self._evaluate(
                node.value, environment, depth
            )

            index = self._evaluate(
                node.slice, environment, depth
            )

            try:
                return value[index]

            except Exception as error:
                raise UnsupportedOperation(
                    f"Collection indexing failed: {error}"
                )

        # SLICE
        if isinstance(node, ast.Slice):

            lower = (
                self._evaluate(node.lower, environment, depth)
                if node.lower else None
            )

            upper = (
                self._evaluate(node.upper, environment, depth)
                if node.upper else None
            )

            step = (
                self._evaluate(node.step, environment, depth)
                if node.step else None
            )

            return slice(lower, upper, step)

        # FUNCTION CALL
        if isinstance(node, ast.Call):

            return self._evaluate_call(
                node, environment, depth
            )

        raise UnsupportedOperation(
            f"Unsupported expression: {type(node).__name__}"
        )

    # -----------------------------------------
    # FUNCTION CALLS
    # -----------------------------------------

    def _evaluate_call(self, node, environment, depth):

        if not isinstance(node.func, ast.Name):
            raise UnsupportedOperation(
                "Only direct function calls are supported."
            )

        function_name = node.func.id

        if node.keywords:
            raise UnsupportedOperation(
                "Keyword arguments are not supported."
            )

        arguments = [
            self._evaluate(arg, environment, depth)
            for arg in node.args
        ]

        # RANGE
        if function_name == "range":

            if not 1 <= len(arguments) <= 3:
                raise UnsupportedOperation(
                    "range() requires 1 to 3 arguments."
                )

            if not all(
                isinstance(value, int)
                and not isinstance(value, bool)
                for value in arguments
            ):
                raise UnsupportedOperation(
                    "range() arguments must be integers."
                )

            try:
                result = range(*arguments)

                if len(result) > self.max_iterations:
                    raise UnsupportedOperation(
                        "range() exceeds the iteration limit."
                    )

                return result

            except (ValueError, OverflowError) as error:
                raise UnsupportedOperation(
                    f"Invalid range: {error}"
                )

        # PRINT
        if function_name == "print":

            text = " ".join(
                str(value) for value in arguments
            )

            self.output.append(text)

            self._record(
                "print",
                node,
                output=text
            )

            return None

        # LEN
        if function_name == "len":

            if len(arguments) != 1:
                raise UnsupportedOperation(
                    "len() requires one argument."
                )

            return len(arguments[0])

        # SUM
        if function_name == "sum":

            if not 1 <= len(arguments) <= 2:
                raise UnsupportedOperation(
                    "sum() requires one or two arguments."
                )

            return (
                sum(arguments[0])
                if len(arguments) == 1
                else sum(arguments[0], arguments[1])
            )

        # MIN
        if function_name == "min":

            if not arguments:
                raise UnsupportedOperation(
                    "min() requires arguments."
                )

            return (
                min(arguments[0])
                if len(arguments) == 1
                else min(arguments)
            )

        # MAX
        if function_name == "max":

            if not arguments:
                raise UnsupportedOperation(
                    "max() requires arguments."
                )

            return (
                max(arguments[0])
                if len(arguments) == 1
                else max(arguments)
            )

        # ABS
        if function_name == "abs":

            if len(arguments) != 1:
                raise UnsupportedOperation(
                    "abs() requires one argument."
                )

            return abs(arguments[0])

        # USER-DEFINED FUNCTIONS
        if function_name not in self.functions:

            raise UnsupportedOperation(
                f"Function '{function_name}' is not supported."
            )

        if depth >= self.max_depth:

            raise UnsupportedOperation(
                "Maximum function call depth reached."
            )

        function_node = self.functions[function_name]

        if (
            function_node.args.defaults
            or function_node.args.kw_defaults
            or function_node.args.vararg
            or function_node.args.kwarg
            or function_node.args.kwonlyargs
            or function_node.args.posonlyargs
        ):
            raise UnsupportedOperation(
                f"Function '{function_name}' uses unsupported parameters."
            )

        parameters = [
            argument.arg
            for argument in function_node.args.args
        ]

        if len(arguments) != len(parameters):

            raise UnsupportedOperation(
                f"Function '{function_name}' requires "
                f"{len(parameters)} positional argument(s)."
            )

        local_environment = dict(
            zip(parameters, arguments)
        )

        self._record(
            "function_call",
            node,
            function=function_name,
            arguments=repr(arguments)
        )

        try:

            for statement in function_node.body:

                self._execute_statement(
                    statement,
                    local_environment,
                    depth + 1
                )

        except ReturnSignal as signal:

            self._record(
                "function_return",
                function_node,
                function=function_name,
                value=repr(signal.value)
            )

            return signal.value

        return None

    # -----------------------------------------
    # STATEMENT EXECUTION
    # -----------------------------------------

    def _execute_statement(self, node, environment, depth):

        self._step()

        # FUNCTION DEFINITIONS
        if isinstance(
            node,
            (ast.FunctionDef, ast.AsyncFunctionDef)
        ):
            return

        # ASSIGNMENT
        if isinstance(node, ast.Assign):

            value = self._evaluate(
                node.value, environment, depth
            )

            for target in node.targets:

                if not isinstance(target, ast.Name):
                    raise UnsupportedOperation(
                        "Only simple variable assignments are supported."
                    )

                environment[target.id] = value

                self._record(
                    "assignment",
                    node,
                    variable=target.id,
                    value=repr(value)
                )

            return

        # ANNOTATED ASSIGNMENT
        if isinstance(node, ast.AnnAssign):

            if node.value is None:
                return

            if not isinstance(node.target, ast.Name):
                raise UnsupportedOperation(
                    "Only simple variable assignments are supported."
                )

            value = self._evaluate(
                node.value, environment, depth
            )

            environment[node.target.id] = value

            self._record(
                "assignment",
                node,
                variable=node.target.id,
                value=repr(value)
            )

            return

        # AUGMENTED ASSIGNMENT
        if isinstance(node, ast.AugAssign):

            if not isinstance(node.target, ast.Name):
                raise UnsupportedOperation(
                    "Unsupported augmented assignment target."
                )

            name = node.target.id

            if name not in environment:
                raise UnsupportedOperation(
                    f"Variable '{name}' has no known value."
                )

            operation = self.BINARY_OPERATORS.get(
                type(node.op)
            )

            if operation is None:
                raise UnsupportedOperation(
                    "Unsupported augmented assignment operator."
                )

            right = self._evaluate(
                node.value, environment, depth
            )

            old_value = environment[name]

            try:
                new_value = operation(old_value, right)

            except Exception as error:
                raise UnsupportedOperation(
                    f"Augmented assignment failed: {error}"
                )

            environment[name] = new_value

            self._record(
                "variable_update",
                node,
                variable=name,
                old_value=repr(old_value),
                new_value=repr(new_value),
                operator=type(node.op).__name__
            )

            return

        # FOR LOOP
        if isinstance(node, ast.For):

            if not isinstance(node.target, ast.Name):
                raise UnsupportedOperation(
                    "Only simple variable targets are supported in for loops."
                )

            iterable = self._evaluate(
                node.iter, environment, depth
            )

            if not isinstance(
                iterable,
                (list, tuple, range, str, set, dict)
            ):
                raise UnsupportedOperation(
                    "Unsupported for-loop iterable."
                )

            if len(iterable) > self.max_iterations:
                raise UnsupportedOperation(
                    "Maximum loop iteration limit reached."
                )

            broken = False
            iteration = 0

            for value in iterable:

                iteration += 1
                self._step()

                environment[node.target.id] = value

                self._record(
                    "loop_iteration",
                    node,
                    variable=node.target.id,
                    value=repr(value),
                    iteration=iteration
                )

                try:

                    for statement in node.body:

                        self._execute_statement(
                            statement,
                            environment,
                            depth
                        )

                except ContinueSignal:
                    continue

                except BreakSignal:
                    broken = True
                    break

            if not broken:

                for statement in node.orelse:

                    self._execute_statement(
                        statement,
                        environment,
                        depth
                    )

            return

        # WHILE LOOP
        if isinstance(node, ast.While):

            iteration = 0
            broken = False

            while self._evaluate(
                node.test, environment, depth
            ):

                if iteration >= self.max_iterations:
                    raise UnsupportedOperation(
                        "Maximum while loop iteration limit reached."
                    )

                iteration += 1
                self._step()

                self._record(
                    "loop_iteration",
                    node,
                    iteration=iteration,
                    condition=True
                )

                try:

                    for statement in node.body:

                        self._execute_statement(
                            statement,
                            environment,
                            depth
                        )

                except ContinueSignal:
                    continue

                except BreakSignal:
                    broken = True
                    break

            if not broken:

                for statement in node.orelse:

                    self._execute_statement(
                        statement,
                        environment,
                        depth
                    )

            return

        # IF STATEMENT
        if isinstance(node, ast.If):

            condition = self._evaluate(
                node.test, environment, depth
            )

            self._record(
                "condition",
                node,
                expression=ast.unparse(node.test),
                result=bool(condition)
            )

            statements = (
                node.body if condition
                else node.orelse
            )

            for statement in statements:

                self._execute_statement(
                    statement,
                    environment,
                    depth
                )

            return

        # RETURN
        if isinstance(node, ast.Return):

            value = None

            if node.value is not None:

                value = self._evaluate(
                    node.value, environment, depth
                )

            self._record(
                "return",
                node,
                value=repr(value)
            )

            raise ReturnSignal(value)

        # EXPRESSION
        if isinstance(node, ast.Expr):

            self._evaluate(
                node.value,
                environment,
                depth
            )

            return

        # PASS
        if isinstance(node, ast.Pass):
            return

        # BREAK
        if isinstance(node, ast.Break):
            raise BreakSignal()

        # CONTINUE
        if isinstance(node, ast.Continue):
            raise ContinueSignal()

        raise UnsupportedOperation(
            f"Unsupported statement: {type(node).__name__}"
        )

    # -----------------------------------------
    # MAIN PREDICTION
    # -----------------------------------------

    def predict(self, source_code):

        self.steps = 0
        self.output = []
        self.functions = {}
        self.trace = []

        environment = {}

        try:

            tree = ast.parse(source_code)

            # REGISTER TOP-LEVEL FUNCTIONS
            for node in tree.body:

                if isinstance(node, ast.AsyncFunctionDef):

                    raise UnsupportedOperation(
                        "Async functions are not supported."
                    )

                if isinstance(node, ast.FunctionDef):

                    self.functions[node.name] = node

            # EXECUTE TOP-LEVEL STATEMENTS
            for node in tree.body:

                self._execute_statement(
                    node,
                    environment,
                    depth=0
                )

            return {
                "status": "predicted",
                "output": self.output,
                "environment": environment,
                "trace": self.trace,
                "message": (
                    "Output predicted for the supported "
                    "subset of Python."
                ),
                "steps_used": self.steps
            }

        except Exception as error:

            return {
                "status": "not_fully_determined",
                "output": self.output,
                "environment": environment,
                "trace": self.trace,
                "message": str(error),
                "steps_used": self.steps
            }


# -----------------------------------------
# PUBLIC FUNCTION
# -----------------------------------------

def predict_output(source_code):

    predictor = SafeOutputPredictor()

    return predictor.predict(source_code)