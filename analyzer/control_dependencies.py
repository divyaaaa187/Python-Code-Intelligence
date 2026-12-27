import ast
from collections import defaultdict


class ControlDependencyAnalyzer(ast.NodeVisitor):

    def __init__(self, tree):
        self.tree = tree

        self.control_dependencies = []
        self.conditions = []
        self.dependency_keys = set()

        self.scope_stack = ["module"]
        self.control_stack = []

    # --------------------------------------------------
    # SCOPE
    # --------------------------------------------------

    def _current_scope(self):
        return ".".join(self.scope_stack)

    # --------------------------------------------------
    # RECORD CONDITION
    # --------------------------------------------------

    def _record_condition(self, node, kind):

        condition = {
            "type": kind,
            "line": node.lineno,
            "expression": ast.unparse(node),
            "scope": self._current_scope()
        }

        self.conditions.append(condition)

        return condition

    # --------------------------------------------------
    # RECORD CONTROL DEPENDENCY
    # --------------------------------------------------

    def _record_controlled_statement(self, node):

        if not self.control_stack:
            return

        for control in self.control_stack:

            key = (
                control["line"],
                node.lineno,
                control["type"],
                self._current_scope()
            )

            if key in self.dependency_keys:
                continue

            self.dependency_keys.add(key)

            self.control_dependencies.append({
                "controller_line": control["line"],
                "controller_type": control["type"],
                "controller_expression": control["expression"],
                "controlled_line": node.lineno,
                "controlled_statement": ast.unparse(node),
                "scope": self._current_scope()
            })

    # --------------------------------------------------
    # STATEMENT WALKER
    # --------------------------------------------------

    def _visit_controlled_body(self, statements):

        for statement in statements:
            self.visit(statement)

    # --------------------------------------------------
    # IF STATEMENT
    # --------------------------------------------------

    def visit_If(self, node):

        condition = self._record_condition(
            node.test,
            "if"
        )

        self.control_stack.append(condition)

        self._visit_controlled_body(node.body)

        self.control_stack.pop()

        if node.orelse:

            else_condition = {
                "line": node.lineno,
                "type": "else",
                "expression": f"NOT ({ast.unparse(node.test)})"
            }

            self.control_stack.append(else_condition)

            self._visit_controlled_body(node.orelse)

            self.control_stack.pop()

    # --------------------------------------------------
    # FOR LOOP
    # --------------------------------------------------

    def visit_For(self, node):

        condition = self._record_condition(
            node.iter,
            "for"
        )

        self.control_stack.append(condition)

        self._visit_controlled_body(node.body)

        self.control_stack.pop()

        if node.orelse:

            else_condition = {
                "line": node.lineno,
                "type": "for_else",
                "expression": "Loop completed without break"
            }

            self.control_stack.append(else_condition)

            self._visit_controlled_body(node.orelse)

            self.control_stack.pop()

    # --------------------------------------------------
    # WHILE LOOP
    # --------------------------------------------------

    def visit_While(self, node):

        condition = self._record_condition(
            node.test,
            "while"
        )

        self.control_stack.append(condition)

        self._visit_controlled_body(node.body)

        self.control_stack.pop()

        if node.orelse:

            else_condition = {
                "line": node.lineno,
                "type": "while_else",
                "expression": "Loop completed without break"
            }

            self.control_stack.append(else_condition)

            self._visit_controlled_body(node.orelse)

            self.control_stack.pop()

    # --------------------------------------------------
    # ASSIGNMENTS
    # --------------------------------------------------

    def visit_Assign(self, node):

        self._record_controlled_statement(node)

        self.generic_visit(node)

    def visit_AnnAssign(self, node):

        self._record_controlled_statement(node)

        self.generic_visit(node)

    def visit_AugAssign(self, node):

        self._record_controlled_statement(node)

        self.generic_visit(node)

    # --------------------------------------------------
    # OTHER CONTROLLED STATEMENTS
    # --------------------------------------------------

    def visit_Expr(self, node):

        self._record_controlled_statement(node)

        self.generic_visit(node)

    def visit_Return(self, node):

        self._record_controlled_statement(node)

        self.generic_visit(node)

    def visit_Raise(self, node):

        self._record_controlled_statement(node)

        self.generic_visit(node)

    # --------------------------------------------------
    # FUNCTION SCOPE
    # --------------------------------------------------

    def visit_FunctionDef(self, node):

        self.scope_stack.append(node.name)

        self._visit_controlled_body(node.body)

        self.scope_stack.pop()

    def visit_AsyncFunctionDef(self, node):

        self.visit_FunctionDef(node)

    # --------------------------------------------------
    # CLASS SCOPE
    # --------------------------------------------------

    def visit_ClassDef(self, node):

        self.scope_stack.append(node.name)

        self._visit_controlled_body(node.body)

        self.scope_stack.pop()

    # --------------------------------------------------
    # ANALYSIS
    # --------------------------------------------------

    def analyze(self):

        self.visit(self.tree)

        return {
            "conditions": self.conditions,
            "control_dependencies": self.control_dependencies,
            "statistics": {
                "total_conditions": len(self.conditions),
                "total_control_dependencies": len(
                    self.control_dependencies
                )
            }
        }