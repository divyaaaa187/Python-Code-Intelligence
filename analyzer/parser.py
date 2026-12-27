import ast


class PythonParser:

    def __init__(self, source_code):
        self.source_code = source_code
        self.tree = None

    def parse(self):
        """
        Convert Python source code into an Abstract Syntax Tree.
        """

        try:
            self.tree = ast.parse(self.source_code)
            return self.tree

        except SyntaxError as error:
            print(f"Syntax Error: {error}")
            return None

    def get_tree(self):
        """
        Return the parsed AST.
        """

        return self.tree