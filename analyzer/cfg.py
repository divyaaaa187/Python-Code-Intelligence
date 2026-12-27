import ast


class CFGBuilder:

    def __init__(self):
        self.nodes = {}
        self.counter = 0
        self.exit_block = None

    def create_block(self, statement, successors=None, ast_node=None):
        self.counter += 1
        block_id = f"B{self.counter}"

        if isinstance(statement, ast.AST):
            statement_text = ast.unparse(statement)
            ast_node = statement
        else:
            statement_text = statement

        self.nodes[block_id] = {
            "statement": statement_text,
            "ast_node": ast_node,
            "successors": successors if successors else []
        }

        return block_id

    def build_sequence(self, statements, next_block=None, loop_context=None):

        current_block = next_block

        for statement in reversed(statements):

            if isinstance(statement, ast.If):

                true_entry = self.build_sequence(
                    statement.body,
                    current_block,
                    loop_context
                )

                false_entry = self.build_sequence(
                    statement.orelse,
                    current_block,
                    loop_context
                )

                current_block = self.create_block(
                    f"IF: {ast.unparse(statement.test)}",
                    [
                        {"branch": "True", "target": true_entry},
                        {"branch": "False", "target": false_entry}
                    ],
                    ast_node=statement
                )

            elif isinstance(statement, (ast.For, ast.AsyncFor)):

                loop_header = self.create_block(
                    f"FOR: {ast.unparse(statement.target)} in "
                    f"{ast.unparse(statement.iter)}",
                    ast_node=statement
                )

                loop_else_entry = self.build_sequence(
                    statement.orelse,
                    current_block,
                    loop_context
                )

                current_loop_context = {
                    "break_target": current_block,
                    "continue_target": loop_header
                }

                body_entry = self.build_sequence(
                    statement.body,
                    loop_header,
                    current_loop_context
                )

                self.nodes[loop_header]["successors"] = [
                    {
                        "branch": "Next Iteration",
                        "target": body_entry
                    },
                    {
                        "branch": "Loop Finished",
                        "target": loop_else_entry
                    }
                ]

                current_block = loop_header

            elif isinstance(statement, ast.While):

                loop_header = self.create_block(
                    f"WHILE: {ast.unparse(statement.test)}",
                    ast_node=statement
                )

                loop_else_entry = self.build_sequence(
                    statement.orelse,
                    current_block,
                    loop_context
                )

                current_loop_context = {
                    "break_target": current_block,
                    "continue_target": loop_header
                }

                body_entry = self.build_sequence(
                    statement.body,
                    loop_header,
                    current_loop_context
                )

                self.nodes[loop_header]["successors"] = [
                    {
                        "branch": "True",
                        "target": body_entry
                    },
                    {
                        "branch": "False",
                        "target": loop_else_entry
                    }
                ]

                current_block = loop_header

            elif isinstance(statement, ast.Break):

                target = (
                    loop_context["break_target"]
                    if loop_context else None
                )

                current_block = self.create_block(
                    "BREAK",
                    [{"branch": "Exit Loop", "target": target}]
                    if target else [],
                    ast_node=statement
                )

            elif isinstance(statement, ast.Continue):

                target = (
                    loop_context["continue_target"]
                    if loop_context else None
                )

                current_block = self.create_block(
                    "CONTINUE",
                    [{"branch": "Next Iteration", "target": target}]
                    if target else [],
                    ast_node=statement
                )

            elif isinstance(statement, ast.Return):

                current_block = self.create_block(
                    f"RETURN: {ast.unparse(statement)}",
                    [
                        {
                            "branch": "Function Exit",
                            "target": self.exit_block
                        }
                    ],
                    ast_node=statement
                )

            else:

                current_block = self.create_block(
                    ast.unparse(statement),
                    [
                        {
                            "branch": "Next",
                            "target": current_block
                        }
                    ] if current_block else [],
                    ast_node=statement
                )

        return current_block

    def build(self, statements):

        self.nodes = {}
        self.counter = 0

        self.exit_block = self.create_block("END")

        entry = self.build_sequence(
            statements,
            self.exit_block
        )

        return {
            "entry": entry,
            "exit": self.exit_block,
            "nodes": self.nodes
        }


class ControlFlowGraphAnalyzer:

    def analyze(self, tree):

        functions = {}
        main_statements = []

        for statement in tree.body:

            if isinstance(
                statement,
                (ast.FunctionDef, ast.AsyncFunctionDef)
            ):

                builder = CFGBuilder()

                functions[statement.name] = builder.build(
                    statement.body
                )

            else:
                main_statements.append(statement)

        main_builder = CFGBuilder()
        main_graph = main_builder.build(main_statements)

        return {
            "main": main_graph,
            "functions": functions
        }