import ast


class ControlFlowAnalyzer(ast.NodeVisitor):

    def __init__(self):

        self.conditions = []
        self.branches = []
        self.loops = []
        self.break_statements = []
        self.continue_statements = []
        self.return_statements = []

        self.control_path = []
        self.loop_depth = 0

    # --------------------------------------------------
    # HELPER: GET CURRENT CONTROL PATH
    # --------------------------------------------------

    def get_control_path(self):

        return list(self.control_path)

    # --------------------------------------------------
    # HELPER: GET BRANCH STATEMENTS
    # --------------------------------------------------

    def get_statements(self, statements):

        return [
            ast.unparse(statement)
            for statement in statements
        ]

    # --------------------------------------------------
    # IF / ELIF / ELSE ANALYSIS
    # --------------------------------------------------

    def visit_If(self, node):

        self._visit_if(node, "if")

    def _visit_if(self, node, branch_type):

        condition = ast.unparse(node.test)

        self.conditions.append({
            "type": branch_type.upper() + " Condition",
            "condition": condition,
            "line": node.lineno,
            "has_else": bool(node.orelse),
            "depth": len(self.control_path)
        })

        # IF / ELIF BRANCH

        branch = {
            "branch_type": branch_type,
            "condition": condition,
            "line": node.lineno,
            "depth": len(self.control_path),
            "statements": self.get_statements(node.body),
            "parent_path": self.get_control_path()
        }

        self.branches.append(branch)

        self.control_path.append({
            "type": branch_type,
            "condition": condition
        })

        for statement in node.body:
            self.visit(statement)

        self.control_path.pop()

        # ELIF BRANCH

        if (
            len(node.orelse) == 1
            and isinstance(node.orelse[0], ast.If)
        ):

            self._visit_if(node.orelse[0], "elif")

        # ELSE BRANCH

        elif node.orelse:

            else_branch = {
                "branch_type": "else",
                "condition": None,
                "line": node.orelse[0].lineno,
                "depth": len(self.control_path),
                "statements": self.get_statements(node.orelse),
                "parent_path": self.get_control_path()
            }

            self.branches.append(else_branch)

            self.control_path.append({
                "type": "else",
                "condition": None
            })

            for statement in node.orelse:
                self.visit(statement)

            self.control_path.pop()

    # --------------------------------------------------
    # FOR LOOP ANALYSIS
    # --------------------------------------------------

    def visit_For(self, node):

        self._analyze_loop(
            node,
            "For Loop",
            ast.unparse(node.target),
            ast.unparse(node.iter)
        )

    # --------------------------------------------------
    # ASYNC FOR LOOP ANALYSIS
    # --------------------------------------------------

    def visit_AsyncFor(self, node):

        self._analyze_loop(
            node,
            "Async For Loop",
            ast.unparse(node.target),
            ast.unparse(node.iter)
        )

    # --------------------------------------------------
    # WHILE LOOP ANALYSIS
    # --------------------------------------------------

    def visit_While(self, node):

        self._analyze_loop(
            node,
            "While Loop",
            None,
            ast.unparse(node.test)
        )

    # --------------------------------------------------
    # COMMON LOOP ANALYSIS
    # --------------------------------------------------

    def _analyze_loop(
        self,
        node,
        loop_type,
        target,
        expression
    ):

        loop_info = {
            "type": loop_type,
            "target": target,
            "expression": expression,
            "line": node.lineno,
            "depth": self.loop_depth,
            "parent_path": self.get_control_path(),
            "body": self.get_statements(node.body),
            "has_else": bool(node.orelse)
        }

        self.loops.append(loop_info)

        self.loop_depth += 1

        self.control_path.append({
            "type": loop_type,
            "condition": expression
        })

        for statement in node.body:
            self.visit(statement)

        self.control_path.pop()

        # LOOP ELSE BLOCK

        if node.orelse:

            self.control_path.append({
                "type": "loop_else",
                "condition": None
            })

            for statement in node.orelse:
                self.visit(statement)

            self.control_path.pop()

        self.loop_depth -= 1

    # --------------------------------------------------
    # BREAK STATEMENT
    # --------------------------------------------------

    def visit_Break(self, node):

        self.break_statements.append({
            "line": node.lineno,
            "loop_depth": self.loop_depth,
            "control_path": self.get_control_path()
        })

    # --------------------------------------------------
    # CONTINUE STATEMENT
    # --------------------------------------------------

    def visit_Continue(self, node):

        self.continue_statements.append({
            "line": node.lineno,
            "loop_depth": self.loop_depth,
            "control_path": self.get_control_path()
        })

    # --------------------------------------------------
    # RETURN STATEMENT
    # --------------------------------------------------

    def visit_Return(self, node):

        self.return_statements.append({
            "value": ast.unparse(node.value) if node.value else None,
            "line": node.lineno,
            "control_path": self.get_control_path()
        })

    # --------------------------------------------------
    # ANALYSIS ENTRY POINT
    # --------------------------------------------------

    def analyze(self, tree):

        # Reset results before each analysis

        self.__init__()

        self.visit(tree)

        return {
            "conditions": self.conditions,
            "branches": self.branches,
            "loops": self.loops,
            "break_statements": self.break_statements,
            "continue_statements": self.continue_statements,
            "return_statements": self.return_statements
        }