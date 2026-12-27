import ast


class StructuralAnalyzer(ast.NodeVisitor):

    def __init__(self):

        self.functions = []
        self.classes = []

        self.parameters = {}
        self.variables = set()

        self.loops = []
        self.conditions = []

        self.function_calls = set()
        self.imports = set()

        self.operations = set()
        self.comparisons = set()

        self.return_statements = []

    # Identify functions
    def visit_FunctionDef(self, node):

        self.functions.append(node.name)

        self.parameters[node.name] = [
            arg.arg for arg in node.args.posonlyargs + node.args.args
        ]

        self.generic_visit(node)

    # Identify asynchronous functions
    def visit_AsyncFunctionDef(self, node):

        self.functions.append(node.name)

        self.parameters[node.name] = [
            arg.arg for arg in node.args.posonlyargs + node.args.args
        ]

        self.generic_visit(node)

    # Identify classes
    def visit_ClassDef(self, node):

        self.classes.append(node.name)

        self.generic_visit(node)

    # Identify variables
    def visit_Name(self, node):

        if isinstance(node.ctx, ast.Store):
            self.variables.add(node.id)

        self.generic_visit(node)

    # Identify for loops
    def visit_For(self, node):

        self.loops.append("For Loop")

        self.generic_visit(node)

    # Identify while loops
    def visit_While(self, node):

        self.loops.append("While Loop")

        self.generic_visit(node)

    # Identify conditional statements
    def visit_If(self, node):

        self.conditions.append("If Condition")

        self.generic_visit(node)

    # Identify function calls
    def visit_Call(self, node):

        if isinstance(node.func, ast.Name):
            self.function_calls.add(node.func.id)

        elif isinstance(node.func, ast.Attribute):
            self.function_calls.add(node.func.attr)

        self.generic_visit(node)

    # Identify imports
    def visit_Import(self, node):

        for alias in node.names:
            self.imports.add(alias.name)

        self.generic_visit(node)

    def visit_ImportFrom(self, node):

        for alias in node.names:
            self.imports.add(alias.name)

        self.generic_visit(node)

    # Identify mathematical operations
    def visit_BinOp(self, node):

        operation = type(node.op).__name__

        self.operations.add(operation)

        self.generic_visit(node)

    # Identify comparison operations
    def visit_Compare(self, node):

        for operator in node.ops:
            self.comparisons.add(type(operator).__name__)

        self.generic_visit(node)

    # Identify return statements
    def visit_Return(self, node):

        self.return_statements.append(
            ast.unparse(node.value) if node.value else "None"
        )

        self.generic_visit(node)

    # Generate analysis results
    def analyze(self, tree):

        self.visit(tree)

        return {
            "functions": self.functions,
            "classes": self.classes,
            "parameters": self.parameters,
            "variables": sorted(self.variables),
            "loops": self.loops,
            "conditions": self.conditions,
            "function_calls": sorted(self.function_calls),
            "imports": sorted(self.imports),
            "operations": sorted(self.operations),
            "comparisons": sorted(self.comparisons),
            "return_statements": self.return_statements
        }