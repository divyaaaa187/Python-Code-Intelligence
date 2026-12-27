import ast
from collections import defaultdict


class ObjectMutationAnalyzer(ast.NodeVisitor):

    MUTATING_METHODS = {
        "append",
        "extend",
        "insert",
        "add",
        "update",
        "remove",
        "discard",
        "pop",
        "clear",
        "sort",
        "reverse",
        "setdefault",
    }

    AUGMENTED_OPERATORS = {
        ast.Add: "+=",
        ast.Sub: "-=",
        ast.Mult: "*=",
        ast.Div: "/=",
        ast.FloorDiv: "//=",
        ast.Mod: "%=",
        ast.Pow: "**=",
        ast.BitAnd: "&=",
        ast.BitOr: "|=",
        ast.BitXor: "^=",
    }

    def __init__(self, tree, points_to_results):

        self.tree = tree
        self.points_to = points_to_results or {}

        self.variable_points_to = defaultdict(set)
        self.field_points_to = defaultdict(set)

        self.object_aliases = defaultdict(set)

        self.mutation_events = []
        self.mutation_history = defaultdict(list)

        self.scope_stack = ["module"]
        self.current_class = None

        self._load_points_to_information()

    # --------------------------------------------------
    # LOAD POINTS-TO INFORMATION
    # --------------------------------------------------

    def _load_points_to_information(self):

        for item in self.points_to.get(
            "variable_points_to", []
        ):

            scope = item.get("scope", "module")
            variable = item.get("variable")

            objects = set(item.get("points_to", []))

            self.variable_points_to[
                (scope, variable)
            ].update(objects)

            for object_id in objects:
                self.object_aliases[object_id].add(
                    f"{scope}::{variable}"
                )

        for item in self.points_to.get(
            "field_points_to", []
        ):

            object_id = item.get("object")
            field = item.get("field")

            self.field_points_to[
                (object_id, field)
            ].update(item.get("points_to", []))

    # --------------------------------------------------
    # BASIC HELPERS
    # --------------------------------------------------

    @property
    def current_scope(self):
        return self.scope_stack[-1]

    def _expression(self, node):

        if node is None:
            return None

        try:
            return ast.unparse(node)
        except Exception:
            return type(node).__name__

    def _resolve_variable(self, name):
        """
        Resolve variables using their exact lexical scope.
        Avoid matching unrelated variables with the same name.
        """

        current_scope = self.current_scope

        # Points-to scopes may omit the leading 'module.'.
        possible_scopes = {
            current_scope,
            current_scope.removeprefix("module."),
        }

        for scope in possible_scopes:
            objects = self.variable_points_to.get(
                (scope, name),
                set()
            )

            if objects:
                return set(objects)

        return set()
    def _resolve_expression(self, node):

        if isinstance(node, ast.Name):
            return self._resolve_variable(node.id)

        if isinstance(node, ast.Attribute):

            parent_objects = self._resolve_expression(
                node.value
            )

            result = set()

            for object_id in parent_objects:

                result.update(
                    self.field_points_to.get(
                        (object_id, node.attr),
                        set()
                    )
                )

            return result

        if isinstance(node, ast.Subscript):

            container_objects = self._resolve_expression(
                node.value
            )

            result = set()

            for item in self.points_to.get(
                "collection_elements", []
            ):

                if item.get("collection") in container_objects:

                    result.update(
                        item.get("object_references", [])
                    )

            return result

        return set()

    def _get_aliases(self, objects):

        aliases = set()

        for object_id in objects:
            aliases.update(
                self.object_aliases.get(object_id, set())
            )

        return sorted(aliases)

    # --------------------------------------------------
    # RECORD MUTATIONS
    # --------------------------------------------------

    def _record_mutation(
        self,
        node,
        receiver,
        objects,
        attribute,
        operation,
        value=None
    ):

        for object_id in sorted(objects):

            event = {
                "object": object_id,
                "receiver": receiver,
                "attribute": attribute,
                "operation": operation,
                "value": value,
                "scope": self.current_scope,
                "line": getattr(node, "lineno", None),
                "aliases": self._get_aliases({object_id}),
            }

            self.mutation_events.append(event)

            self.mutation_history[object_id].append(
                event
            )

    # --------------------------------------------------
    # ATTRIBUTE ASSIGNMENT
    # --------------------------------------------------

    def visit_Assign(self, node):

        for target in node.targets:

            if isinstance(target, ast.Attribute):

                objects = self._resolve_expression(
                    target.value
                )

                self._record_mutation(
                    node=node,
                    receiver=self._expression(target.value),
                    objects=objects,
                    attribute=target.attr,
                    operation="attribute_assignment",
                    value=self._expression(node.value)
                )

        self.generic_visit(node)

    def visit_AnnAssign(self, node):

        target = node.target

        if isinstance(target, ast.Attribute):

            objects = self._resolve_expression(
                target.value
            )

            self._record_mutation(
                node=node,
                receiver=self._expression(target.value),
                objects=objects,
                attribute=target.attr,
                operation="annotated_attribute_assignment",
                value=self._expression(node.value)
            )

        self.generic_visit(node)

    # --------------------------------------------------
    # AUGMENTED ASSIGNMENT
    # --------------------------------------------------

    def visit_AugAssign(self, node):

        target = node.target

        if isinstance(target, ast.Attribute):

            objects = self._resolve_expression(
                target.value
            )

            operator = self.AUGMENTED_OPERATORS.get(
                type(node.op),
                "augmented_assignment"
            )

            self._record_mutation(
                node=node,
                receiver=self._expression(target.value),
                objects=objects,
                attribute=target.attr,
                operation=operator,
                value=self._expression(node.value)
            )

        self.generic_visit(node)

    # --------------------------------------------------
    # COLLECTION AND METHOD MUTATIONS
    # --------------------------------------------------

    def visit_Call(self, node):

        if isinstance(node.func, ast.Attribute):

            method_name = node.func.attr

            if method_name in self.MUTATING_METHODS:

                receiver_node = node.func.value

                objects = self._resolve_expression(
                    receiver_node
                )

                arguments = [
                    self._expression(arg)
                    for arg in node.args
                ]

                self._record_mutation(
                    node=node,
                    receiver=self._expression(
                        receiver_node
                    ),
                    objects=objects,
                    attribute="collection_contents",
                    operation=f"method:{method_name}",
                    value=arguments
                )

        self.generic_visit(node)

    # --------------------------------------------------
    # FUNCTION AND METHOD SCOPES
    # --------------------------------------------------

    def visit_FunctionDef(self, node):

        scope_name = f"{self.current_scope}.{node.name}"

        self.scope_stack.append(scope_name)

        self.generic_visit(node)

        self.scope_stack.pop()

    def visit_AsyncFunctionDef(self, node):

        scope_name = f"{self.current_scope}.{node.name}"

        self.scope_stack.append(scope_name)

        self.generic_visit(node)

        self.scope_stack.pop()

    def visit_ClassDef(self, node):

        previous_class = self.current_class

        self.current_class = node.name

        scope_name = f"{self.current_scope}.{node.name}"

        self.scope_stack.append(scope_name)

        self.generic_visit(node)

        self.scope_stack.pop()

        self.current_class = previous_class

    # --------------------------------------------------
    # RESULT GENERATION
    # --------------------------------------------------

    def analyze(self):

        self.visit(self.tree)

        return {
            "mutation_events": self.mutation_events,

            "mutation_history": [
                {
                    "object": object_id,
                    "mutations": events
                }
                for object_id, events in sorted(
                    self.mutation_history.items()
                )
            ],

            "total_mutations": len(
                self.mutation_events
            ),

            "mutated_objects": len(
                self.mutation_history
            ),
        }