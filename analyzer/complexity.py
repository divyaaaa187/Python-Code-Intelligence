import ast


class ComplexityAnalyzer(ast.NodeVisitor):

    def __init__(self):

        self.loop_depth = 0
        self.max_loop_depth = 0

        self.loop_count = 0

        self.function_complexity = {}
        self.current_function = None

        self.decision_count = 0

    # -----------------------------------------
    # RECORD DECISION POINTS
    # -----------------------------------------

    def record_decision(self, decision_type):

        self.decision_count += 1

        if self.current_function:

            details = self.function_complexity[self.current_function]

            details["decision_points"] += 1

            if decision_type == "condition":
                details["conditions"] += 1

    # -----------------------------------------
    # FUNCTION ANALYSIS
    # -----------------------------------------

    def visit_FunctionDef(self, node):

        previous_function = self.current_function

        self.current_function = node.name

        self.function_complexity[node.name] = {
            "loops": 0,
            "conditions": 0,
            "max_loop_depth": 0,
            "decision_points": 0,
            "cyclomatic_complexity": 1
        }

        for statement in node.body:
            self.visit(statement)

        # Calculate function-level cyclomatic complexity
        details = self.function_complexity[node.name]

        details["cyclomatic_complexity"] = (
            details["decision_points"] + 1
        )

        self.current_function = previous_function

    def visit_AsyncFunctionDef(self, node):

        self.visit_FunctionDef(node)

    # -----------------------------------------
    # LOOP ANALYSIS
    # -----------------------------------------

    def _analyze_loop(self, node):

        self.loop_count += 1

        self.loop_depth += 1

        self.max_loop_depth = max(
            self.max_loop_depth,
            self.loop_depth
        )

        # Every loop contributes one decision point
        self.record_decision("loop")

        if self.current_function:

            details = self.function_complexity[self.current_function]

            details["loops"] += 1

            details["max_loop_depth"] = max(
                details["max_loop_depth"],
                self.loop_depth
            )

        # Visit loop condition and iterable
        if isinstance(node, (ast.For, ast.AsyncFor)):
            self.visit(node.iter)
            self.visit(node.target)

        elif isinstance(node, ast.While):
            self.visit(node.test)

        # Visit loop body
        for statement in node.body:
            self.visit(statement)

        # Visit loop else block
        for statement in node.orelse:
            self.visit(statement)

        self.loop_depth -= 1

    def visit_For(self, node):

        self._analyze_loop(node)

    def visit_AsyncFor(self, node):

        self._analyze_loop(node)

    def visit_While(self, node):

        self._analyze_loop(node)

    # -----------------------------------------
    # IF / ELIF / ELSE ANALYSIS
    # -----------------------------------------

    def visit_If(self, node):

        self.record_decision("condition")

        self.generic_visit(node)

    # -----------------------------------------
    # BOOLEAN CONDITIONS
    # -----------------------------------------

    def visit_BoolOp(self, node):

        # Example: a and b and c
        # Adds 2 additional decision points.

        additional_decisions = len(node.values) - 1

        for _ in range(additional_decisions):
            self.record_decision("boolean")

        self.generic_visit(node)

    # -----------------------------------------
    # CONDITIONAL EXPRESSIONS
    # -----------------------------------------

    def visit_IfExp(self, node):

        # Example: result = a if condition else b

        self.record_decision("condition")

        self.generic_visit(node)

    # -----------------------------------------
    # EXCEPTION HANDLING
    # -----------------------------------------

    def visit_ExceptHandler(self, node):

        self.record_decision("exception")

        self.generic_visit(node)

    # -----------------------------------------
    # MATCH / CASE ANALYSIS
    # -----------------------------------------

    def visit_Match(self, node):

        self.generic_visit(node)

        # Each non-default case adds a decision point.
        # A wildcard case acts as the default branch.

        for case in node.cases:

            is_wildcard = (
                isinstance(case.pattern, ast.MatchAs)
                and case.pattern.pattern is None
                and case.pattern.name is None
            )

            if not is_wildcard:
                self.record_decision("case")

    # -----------------------------------------
    # MAIN ANALYSIS
    # -----------------------------------------

    def analyze(self, tree):

        # Reset previous analysis results
        self.__init__()

        self.visit(tree)

        # Estimate time complexity using maximum loop depth
        if self.max_loop_depth == 0:

            time_complexity = "O(1)"

        elif self.max_loop_depth == 1:

            time_complexity = "O(n)"

        elif self.max_loop_depth == 2:

            time_complexity = "O(n^2)"

        elif self.max_loop_depth == 3:

            time_complexity = "O(n^3)"

        else:

            time_complexity = f"O(n^{self.max_loop_depth})"

        # Cyclomatic complexity = decision points + 1
        cyclomatic_complexity = self.decision_count + 1

        return {

            "estimated_time_complexity": time_complexity,

            "maximum_loop_depth": self.max_loop_depth,

            "total_loops": self.loop_count,

            "cyclomatic_complexity": cyclomatic_complexity,

            "function_complexity": self.function_complexity

        }