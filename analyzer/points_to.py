import ast
from collections import defaultdict


class AbstractObject:
    """Represents an abstract object allocated at a source-code location."""

    def __init__(self, object_id, class_name, allocation_line, kind="instance"):
        self.object_id = object_id
        self.class_name = class_name
        self.allocation_line = allocation_line
        self.kind = kind

    def to_dict(self):
        return {
            "object_id": self.object_id,
            "class_name": self.class_name,
            "allocation_line": self.allocation_line,
            "kind": self.kind,
        }


class PointsToAnalyzer:
    """
    Flow-insensitive, context-insensitive points-to analysis.

    Tracks:
        - Abstract allocation-site objects
        - Variable points-to sets
        - Object-field points-to sets
        - Constructors and instance methods
        - Function parameters and return values
        - Basic list/dict mutations

    This is an initial Andersen-style inclusion analysis with
    abstract execution for resolving calls and object relationships.
    """

    def __init__(self, tree, data_flow_results=None):
        self.tree = tree
        self.data = data_flow_results or {}

        self.objects = {}
        self.variable_points_to = defaultdict(set)
        self.field_points_to = defaultdict(set)
        self.collection_elements = defaultdict(set)
        self.collection_values = defaultdict(set)

        self.classes = {}
        self.functions = {}
        self.function_scopes = {}

        self.call_resolutions = []
        self.unsupported_operations = []

        self.return_points_to = defaultdict(set)

        self._active_calls = set()
        self._changed = False

        self._collect_definitions()

    # ---------------------------------------------------------
    # BASIC HELPERS
    # ---------------------------------------------------------

    @staticmethod
    def _unique(items):
        unique_items = []
        hashable_seen = set()
        unhashable_seen = []

        for item in items:

            try:
                if item in hashable_seen:
                    continue

                hashable_seen.add(item)

            except TypeError:

                if any(item == existing for existing in unhashable_seen):
                    continue

                unhashable_seen.append(item)

            unique_items.append(item)

        return unique_items

    @staticmethod
    def _scope_key(scope, name):
        return f"{scope}::{name}"

    @staticmethod
    def _attribute_name(node):
        if isinstance(node, ast.Attribute):
            return node.attr
        return None

    def _add(self, target, values):
        before = len(target)
        target.update(values)

        if len(target) != before:
            self._changed = True

    def _get_variable(self, scope, name):
        key = self._scope_key(scope, name)

        if key in self.variable_points_to:
            return set(self.variable_points_to[key])

        if scope != "module":
            return set(
                self.variable_points_to.get(
                    self._scope_key("module", name), set()
                )
            )

        return set()

    def _set_variable(self, scope, name, values):
        self._add(
            self.variable_points_to[
                self._scope_key(scope, name)
            ],
            values
        )

    def _new_object(self, class_name, line, col, kind="instance"):
        object_id = f"{class_name}@{line}:{col}"

        if object_id not in self.objects:
            self.objects[object_id] = AbstractObject(
                object_id,
                class_name,
                line,
                kind
            )
            self._changed = True

        return object_id

    # ---------------------------------------------------------
    # DEFINITION COLLECTION
    # ---------------------------------------------------------

    def _collect_definitions(self):
        for node in ast.walk(self.tree):

            if isinstance(node, ast.ClassDef):
                self.classes[node.name] = node

            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self.functions[node.name] = node

        self._collect_qualified_functions()

    def _collect_qualified_functions(self):
        class_names = set(self.classes)

        for class_name, class_node in self.classes.items():
            for node in class_node.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    scope = f"{class_name}.{node.name}"
                    self.function_scopes[scope] = node

        for node in ast.walk(self.tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if node.name not in self.functions:
                    continue

                if node.name in class_names:
                    continue

                self.function_scopes.setdefault(
                    node.name,
                    node
                )

        for name, node in self.functions.items():
            self.function_scopes.setdefault(name, node)

    # ---------------------------------------------------------
    # CLASS AND METHOD RESOLUTION
    # ---------------------------------------------------------

    def _get_class_mro(self, class_name, visited=None):
        visited = set() if visited is None else visited

        if class_name in visited:
            return []

        visited.add(class_name)

        node = self.classes.get(class_name)

        if not node:
            return [class_name]

        result = [class_name]

        for base in node.bases:
            if isinstance(base, ast.Name):
                result.extend(
                    self._get_class_mro(base.id, visited.copy())
                )

        return self._unique(result)

    def _resolve_method(self, class_name, method_name):
        for current_class in self._get_class_mro(class_name):
            node = self.classes.get(current_class)

            if not node:
                continue

            for item in node.body:
                if (
                    isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and item.name == method_name
                ):
                    return item, f"{current_class}.{method_name}"

        return None, None

    def _get_primitive_value(self, node):
        """Extract literal primitive values without creating abstract objects."""

        if node is None:
            return set()

        try:
            value = ast.literal_eval(node)
            return {repr(value)}
        except (ValueError, TypeError, SyntaxError):
            return set()

    # ---------------------------------------------------------
    # EXPRESSION EVALUATION
    # ---------------------------------------------------------

    def _evaluate(self, node, scope):
        if node is None:
            return set()

        if isinstance(node, ast.Name):
            return self._get_variable(scope, node.id)

        if isinstance(node, ast.Constant):
            return set()

        if isinstance(node, ast.Attribute):
            receivers = self._evaluate(node.value, scope)
            result = set()

            for receiver in receivers:
                result.update(
                    self.field_points_to[(receiver, node.attr)]
                )

            return result

        if isinstance(node, ast.Subscript):
            containers = self._evaluate(node.value, scope)
            result = set()

            for container in containers:
                result.update(self.collection_elements[container])

            return result

        if isinstance(node, ast.List):
            object_id = self._new_object(
                "list",
                node.lineno,
                node.col_offset,
                "container"
            )

            for element in node.elts:
                self._add(
                    self.collection_elements[object_id],
                    self._evaluate(element, scope)
                )

                self._add(
                    self.collection_values[object_id],
                    self._get_primitive_value(element)
                )

            return {object_id}

        if isinstance(node, ast.Dict):
            object_id = self._new_object(
                "dict",
                node.lineno,
                node.col_offset,
                "container"
            )

            for value in node.values:
                self._add(
                    self.collection_elements[object_id],
                    self._evaluate(value, scope)
                )

                self._add(
                    self.collection_values[object_id],
                    self._get_primitive_value(value)
                )

            return {object_id}

        if isinstance(node, ast.Set):
            object_id = self._new_object(
                "list",
                node.lineno,
                node.col_offset,
                "container"
            )

            for element in node.elts:
                self._add(
                    self.collection_elements[object_id],
                    self._evaluate(element, scope)
                )

                self._add(
                    self.collection_values[object_id],
                    self._get_primitive_value(element)
                )

            return {object_id}

        if isinstance(node, ast.Tuple):
            result = set()

            for element in node.elts:
                result.update(self._evaluate(element, scope))

            return result

        if isinstance(node, ast.IfExp):
            result = set()
            result.update(self._evaluate(node.body, scope))
            result.update(self._evaluate(node.orelse, scope))
            return result

        if isinstance(node, ast.NamedExpr):
            values = self._evaluate(node.value, scope)
            self._assign(node.target, values, scope)
            return values

        if isinstance(node, ast.Call):
            return self._evaluate_call(node, scope)

        if isinstance(node, ast.BinOp):
            result = set()
            result.update(self._evaluate(node.left, scope))
            result.update(self._evaluate(node.right, scope))
            return result

        if isinstance(node, ast.BoolOp):
            result = set()

            for value in node.values:
                result.update(self._evaluate(value, scope))

            return result

        if isinstance(node, ast.Compare):
            result = set()
            result.update(self._evaluate(node.left, scope))

            for comparator in node.comparators:
                result.update(self._evaluate(comparator, scope))

            return result

        if isinstance(node, ast.UnaryOp):
            return self._evaluate(node.operand, scope)

        if isinstance(node, ast.Await):
            return self._evaluate(node.value, scope)

        if isinstance(node, ast.Yield):
            return self._evaluate(node.value, scope)

        if isinstance(node, ast.YieldFrom):
            return self._evaluate(node.value, scope)

        if isinstance(node, ast.ListComp):
            result = set()

            for generator in node.generators:
                result.update(self._evaluate(generator.iter, scope))

            result.update(self._evaluate(node.elt, scope))
            return result

        if isinstance(node, ast.GeneratorExp):
            result = set()

            for generator in node.generators:
                result.update(self._evaluate(generator.iter, scope))

            result.update(self._evaluate(node.elt, scope))
            return result

        if isinstance(node, ast.DictComp):
            result = set()

            for generator in node.generators:
                result.update(self._evaluate(generator.iter, scope))

            result.update(self._evaluate(node.key, scope))
            result.update(self._evaluate(node.value, scope))
            return result

        return set()

    # ---------------------------------------------------------
    # ASSIGNMENT HANDLING
    # ---------------------------------------------------------

    def _assign(self, target, values, scope):
        if isinstance(target, ast.Name):
            self._set_variable(scope, target.id, values)
            return

        if isinstance(target, ast.Attribute):
            receivers = self._evaluate(target.value, scope)

            for receiver in receivers:
                self._add(
                    self.field_points_to[(receiver, target.attr)],
                    values
                )

            return

        if isinstance(target, ast.Subscript):
            containers = self._evaluate(target.value, scope)

            for container in containers:
                self._add(
                    self.collection_elements[container],
                    values
                )

            return

        if isinstance(target, (ast.Tuple, ast.List)):
            for element in target.elts:
                self._assign(element, values, scope)

    # ---------------------------------------------------------
    # FUNCTION ARGUMENT BINDING
    # ---------------------------------------------------------

    def _bind_arguments(self, function_node, arguments, keywords, receiver=None):
        parameters = function_node.args

        positional = (
            list(parameters.posonlyargs)
            + list(parameters.args)
        )

        values = {}

        if receiver is not None and positional:
            values[positional[0].arg] = {receiver}

        start = 1 if receiver is not None else 0

        for index, argument in enumerate(arguments):
            parameter_index = index + start

            if parameter_index < len(positional):
                values[positional[parameter_index].arg] = argument

        for keyword in keywords:
            if keyword.arg:
                values.setdefault(keyword.arg, set()).update(
                    keyword.value
                )

        return values

    # ---------------------------------------------------------
    # FUNCTION EXECUTION
    # ---------------------------------------------------------

    def _execute_function(self, function_node, scope, arguments,
                          keywords=None, receiver=None):

        keywords = keywords or {}

        marker = (
          scope,
          receiver,
          tuple(
           tuple(sorted(argument))
           for argument in arguments
        ),
        tuple(
          (name, tuple(sorted(values)))
          for name, values in sorted(keywords.items())
        )
  )

        if marker in self._active_calls:
            return set(self.return_points_to[scope])

        self._active_calls.add(marker)

        try:
            bindings = self._bind_arguments(
                function_node,
                arguments,
                keywords,
                receiver
            )

            for name, values in bindings.items():
                self._set_variable(scope, name, values)

            returned = set()

            for statement in function_node.body:
                returned.update(
                    self._execute_statement(statement, scope)
                )

            self._add(self.return_points_to[scope], returned)

            return returned

        finally:
            self._active_calls.discard(marker)

    # ---------------------------------------------------------
    # CALL RESOLUTION
    # ---------------------------------------------------------

    def _record_call(self, expression, caller_scope,
                     callee_scope, receiver=None, resolved=True):

        record = {
            "expression": expression,
            "caller_scope": caller_scope,
            "callee_scope": callee_scope,
            "receiver_objects": sorted(receiver or []),
            "resolved": resolved,
        }

        if record not in self.call_resolutions:
            self.call_resolutions.append(record)

    def _evaluate_call(self, node, scope):
        arguments = [
            self._evaluate(argument, scope)
            for argument in node.args
        ]

        primitive_arguments = [
            self._get_primitive_value(argument)
            for argument in node.args
        ]

        keywords = {
            keyword.arg: self._evaluate(keyword.value, scope)
            for keyword in node.keywords
            if keyword.arg
        }

        # -----------------------------------------------------
        # Constructor call: Employee(...)
        # -----------------------------------------------------

        if isinstance(node.func, ast.Name):
            name = node.func.id

            if name in self.classes:
                object_id = self._new_object(
                    name,
                    node.lineno,
                    node.col_offset
                )

                initializer, method_scope = self._resolve_method(
                    name,
                    "__init__"
                )

                if initializer:
                    self._record_call(
                        f"{name}.__init__",
                        scope,
                        method_scope,
                        {object_id}
                    )

                    self._execute_function(
                        initializer,
                        method_scope,
                        arguments,
                        keywords,
                        receiver=object_id
                    )

                else:
                    self._record_call(
                        f"{name}.__init__",
                        scope,
                        None,
                        {object_id},
                        resolved=False
                    )

                return {object_id}

            if name in self.functions:
                function_node = self.functions[name]

                self._record_call(
                    name,
                    scope,
                    name
                )

                return self._execute_function(
                    function_node,
                    name,
                    arguments,
                    keywords
                )

            # -----------------------------------------------------
        # Instance method and collection method resolution
        # -----------------------------------------------------

        if isinstance(node.func, ast.Attribute):
            method_name = node.func.attr
            receivers = self._evaluate(node.func.value, scope)

            result = set()
            resolved_any = False
            collection_receivers = set()

            for receiver in receivers:
                abstract_object = self.objects.get(receiver)

                if not abstract_object:
                    continue

                # Resolve user-defined class methods FIRST.
                method_node, method_scope = self._resolve_method(
                    abstract_object.class_name,
                    method_name
                )

                if method_node:
                    resolved_any = True

                    self._record_call(
                        f"{abstract_object.class_name}.{method_name}",
                        scope,
                        method_scope,
                        {receiver}
                    )

                    result.update(
                        self._execute_function(
                            method_node,
                            method_scope,
                            arguments,
                            keywords,
                            receiver=receiver
                        )
                    )

                elif abstract_object.kind == "container":
                    collection_receivers.add(receiver)

            # Resolve collection methods only for containers.
            if collection_receivers and method_name in {
                "append", "add", "extend", "insert",
                "update", "pop", "remove", "clear"
            }:
                self._handle_collection_call(
                    method_name,
                    collection_receivers,
                    arguments,
                    primitive_arguments
                )

                resolved_any = True

                for receiver in collection_receivers:
                    self._record_call(
                        f"{self.objects[receiver].class_name}.{method_name}",
                        scope,
                        None,
                        {receiver}
                    )

            if not resolved_any:
                self._record_call(
                    method_name,
                    scope,
                    None,
                    receivers,
                    resolved=False
                )

                self.unsupported_operations.append({
                    "operation": "unresolved_method_call",
                    "method": method_name,
                    "line": node.lineno,
                })

            return result

        return set()

    # ---------------------------------------------------------
    # COLLECTION MODELS
    # ---------------------------------------------------------

    def _handle_collection_call(
        self,
        method_name,
        receivers,
        arguments,
        primitive_arguments
    ):
        for receiver in receivers:

            if method_name in {"append", "add"}:
                if arguments:
                    self._add(
                        self.collection_elements[receiver],
                        arguments[0]
                    )

                if primitive_arguments:
                    self._add(
                        self.collection_values[receiver],
                        primitive_arguments[0]
                    )

            elif method_name in {"extend", "update"}:
                if arguments:
                    for source in arguments[0]:
                        self._add(
                            self.collection_elements[receiver],
                            self.collection_elements[source]
                        )

                        self._add(
                            self.collection_values[receiver],
                            self.collection_values[source]
                        )

            elif method_name == "insert":
                if len(arguments) >= 2:
                    self._add(
                        self.collection_elements[receiver],
                        arguments[1]
                    )

                if len(primitive_arguments) >= 2:
                    self._add(
                        self.collection_values[receiver],
                        primitive_arguments[1]
                    )

            elif method_name in {"pop", "remove", "clear"}:
                # Flow-insensitive analysis does not perform strong deletion.
                pass

    # ---------------------------------------------------------
    # STATEMENT EXECUTION
    # ---------------------------------------------------------

    def _execute_statement(self, node, scope):
        returned = set()

        if isinstance(node, ast.Assign):
            values = self._evaluate(node.value, scope)
            self._current_assignment_value = node.value

            for target in node.targets:
                self._assign(target, values, scope)

            self._current_assignment_value = None

        elif isinstance(node, ast.AnnAssign):
            values = self._evaluate(node.value, scope)
            self._assign(node.target, values, scope)

        elif isinstance(node, ast.AugAssign):
            values = self._evaluate(node.value, scope)
            current = self._evaluate(node.target, scope)
            self._assign(node.target, current | values, scope)

        elif isinstance(node, ast.Expr):
            self._evaluate(node.value, scope)

        elif isinstance(node, ast.Return):
            returned.update(self._evaluate(node.value, scope))

        elif isinstance(node, ast.If):
            self._evaluate(node.test, scope)

            for statement in node.body:
                returned.update(
                    self._execute_statement(statement, scope)
                )

            for statement in node.orelse:
                returned.update(
                    self._execute_statement(statement, scope)
                )

        elif isinstance(node, (ast.For, ast.AsyncFor)):
            self._evaluate(node.iter, scope)
            self._assign(node.target, set(), scope)

            for statement in node.body:
                returned.update(
                    self._execute_statement(statement, scope)
                )

            for statement in node.orelse:
                returned.update(
                    self._execute_statement(statement, scope)
                )

        elif isinstance(node, ast.While):
            self._evaluate(node.test, scope)

            for statement in node.body:
                returned.update(
                    self._execute_statement(statement, scope)
                )

            for statement in node.orelse:
                returned.update(
                    self._execute_statement(statement, scope)
                )

        elif isinstance(node, (ast.With, ast.AsyncWith)):
            for item in node.items:
                values = self._evaluate(item.context_expr, scope)

                if item.optional_vars:
                    self._assign(item.optional_vars, values, scope)

            for statement in node.body:
                returned.update(
                    self._execute_statement(statement, scope)
                )

        elif isinstance(node, (ast.Try, getattr(ast, "TryStar", ast.Try))):
            for statement in node.body:
                returned.update(
                    self._execute_statement(statement, scope)
                )

            for handler in node.handlers:
                for statement in handler.body:
                    returned.update(
                        self._execute_statement(statement, scope)
                    )

            for statement in node.orelse + node.finalbody:
                returned.update(
                    self._execute_statement(statement, scope)
                )

        elif isinstance(node, ast.Match):
            self._evaluate(node.subject, scope)

            for case in node.cases:
                for statement in case.body:
                    returned.update(
                        self._execute_statement(statement, scope)
                    )

        return returned

    # ---------------------------------------------------------
    # MODULE EXECUTION
    # ---------------------------------------------------------

    def _execute_module(self):
        for statement in self.tree.body:

            if isinstance(statement, (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
                ast.ClassDef,
                ast.Import,
                ast.ImportFrom
            )):
                continue

            self._execute_statement(statement, "module")

    # ---------------------------------------------------------
    # FIXPOINT SOLVER
    # ---------------------------------------------------------

    def solve(self, max_iterations=30):
        """
        Repeat abstract execution until no points-to set grows.
        """

        iterations = 0

        while iterations < max_iterations:
            self._changed = False
            self._execute_module()
            iterations += 1

            if not self._changed:
                break

        return iterations

    # ---------------------------------------------------------
    # RESULT GENERATION
    # ---------------------------------------------------------

    def _format_variable_points_to(self):
        result = []

        for key, objects in sorted(self.variable_points_to.items()):
            scope, variable = key.split("::", 1)

            result.append({
                "scope": scope,
                "variable": variable,
                "points_to": sorted(objects),
            })

        return result

    def _format_field_points_to(self):
        result = []

        for (object_id, field), objects in sorted(
            self.field_points_to.items()
        ):
            result.append({
                "object": object_id,
                "field": field,
                "points_to": sorted(objects),
            })

        return result

    def _format_collection_elements(self):
        result = []

        for object_id, elements in sorted(
            self.collection_elements.items()
        ):
            primitive_values = self.collection_values.get(
                object_id,
                set()
            )

            result.append({
                "collection": object_id,

                # Backward compatibility with existing tests
                "elements": sorted(elements),

                # Expanded collection information
                "object_references": sorted(elements),
                "primitive_values": sorted(primitive_values),
            })

        return result


    def analyze(self):
        iterations = self.solve()

        return {
            "objects": [
                obj.to_dict()
                for obj in self.objects.values()
            ],
            "variable_points_to": self._format_variable_points_to(),
            "field_points_to": self._format_field_points_to(),
            "collection_elements": self._format_collection_elements(),
            "call_resolutions": self.call_resolutions,
            "unsupported_operations": self._unique(
                self.unsupported_operations
            ),
            "solver": {
                "iterations": iterations,
                "converged": iterations < 30,
                "strategy": "Andersen-style inclusion with abstract execution",
                "flow_sensitive": False,
                "context_sensitive": False,
            },
        }
