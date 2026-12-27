import ast
from collections import defaultdict


class QualityAnalyzerEngine(ast.NodeVisitor):

    def __init__(self, code):
        self.code = code
        self.tree = ast.parse(code)

        self.current_scope = "module"
        self.scope_stack = ["module"]

        self.definitions = []
        self.reads = defaultdict(list)

        self.function_definitions = []
        self.class_definitions = []
        self.import_definitions = []
        self.parameters = []
        self.method_references = set()
        self.class_scopes = set()
        self.class_scopes_by_name = defaultdict(list)
        self.instance_types = {}

        self.diagnostics = []

    # --------------------------------------------------
    # SCOPE MANAGEMENT
    # --------------------------------------------------

    def enter_scope(self, name):
        new_scope = f"{self.current_scope}.{name}"
        self.scope_stack.append(new_scope)
        self.current_scope = new_scope

    def exit_scope(self):
        if len(self.scope_stack) > 1:
            self.scope_stack.pop()

        self.current_scope = self.scope_stack[-1]

    def scope_can_see_binding(self, access_scope, binding_scope):
        return (
            access_scope == binding_scope
            or access_scope.startswith(binding_scope + ".")
        )

    def has_intermediate_binding(
        self,
        name,
        binding_scope,
        access_scope
    ):
        """
        Check whether a nearer nested scope defines the same name.

        Example:

            module.outer:
                value = 10

                module.outer.inner:
                    value = 20
                    print(value)

        The inner read must not count as a read of outer.value.
        """

        for definition in self.definitions:

            if definition["name"] != name:
                continue

            candidate_scope = definition["scope"]

            if candidate_scope == binding_scope:
                continue

            # The candidate must be between the binding
            # scope and the scope containing the read.

            if (
                self.scope_can_see_binding(
                    candidate_scope,
                    binding_scope
                )
                and self.scope_can_see_binding(
                    access_scope,
                    candidate_scope
                )
            ):
                return True

        return False

    def has_read(self, name, binding_scope):
        for read in self.reads[name]:

            access_scope = read["scope"]

            if not self.scope_can_see_binding(
                access_scope,
                binding_scope
            ):
                continue

            if self.has_intermediate_binding(
                name,
                binding_scope,
                access_scope
            ):
                continue

            return True

        return False

    # --------------------------------------------------
    # DIAGNOSTICS
    # --------------------------------------------------

    def add_diagnostic(
        self,
        category,
        name,
        message,
        line,
        severity="warning"
    ):
        self.diagnostics.append({
            "category": category,
            "name": name,
            "message": message,
            "line": line,
            "severity": severity
        })

    # --------------------------------------------------
    # DEFINITIONS AND READS
    # --------------------------------------------------

    def register_definition(self, name, node, category="variable"):
        self.definitions.append({
            "name": name,
            "scope": self.current_scope,
            "line": getattr(node, "lineno", 0),
            "category": category
        })

    def register_read(self, name, node):
        self.reads[name].append({
            "scope": self.current_scope,
            "line": getattr(node, "lineno", 0)
        })

    def visit_Name(self, node):

        if isinstance(node.ctx, ast.Load):
            self.register_read(node.id, node)

        elif isinstance(node.ctx, (ast.Store, ast.Del)):
            self.register_definition(node.id, node)

        # --------------------------------------------------
    # COMPREHENSION ANALYSIS
    # --------------------------------------------------

    def visit_comprehension_expression(self, node, value_nodes):
        """
        Visit comprehension generators in execution order.

        Comprehension variables receive their own scope.
        """

        self.enter_scope("comprehension")

        for generator in node.generators:

            # The iterable is evaluated before the target
            # is assigned.
            self.visit(generator.iter)

            if isinstance(generator.target, ast.Name):

                self.register_definition(
                    generator.target.id,
                    generator.target,
                    "comprehension_variable"
                )

            else:
                self.visit(generator.target)

            for condition in generator.ifs:
                self.visit(condition)

        for value_node in value_nodes:
            self.visit(value_node)

        self.exit_scope()

    def visit_ListComp(self, node):
        self.visit_comprehension_expression(
            node,
            [node.elt]
        )

    def visit_SetComp(self, node):
        self.visit_comprehension_expression(
            node,
            [node.elt]
        )

    def visit_GeneratorExp(self, node):
        self.visit_comprehension_expression(
            node,
            [node.elt]
        )

    def visit_DictComp(self, node):
        self.visit_comprehension_expression(
            node,
            [node.key, node.value]
        )

    # --------------------------------------------------
    # CLASS INSTANCE AND METHOD REFERENCE TRACKING
    # --------------------------------------------------

    def find_class_scope(self, class_name):

        scopes = self.class_scopes_by_name.get(
            class_name,
            []
        )

        if len(scopes) == 1:
            return scopes[0]

        return None

    def find_instance_class(self, variable_name):

        current = self.current_scope

        while current:

            key = (current, variable_name)

            if key in self.instance_types:
                return self.instance_types[key]

            if "." not in current:
                break

            current = current.rsplit(".", 1)[0]

        return None

    def find_enclosing_class_scope(self):

        current = self.current_scope

        while current:

            if current in self.class_scopes:
                return current

            if "." not in current:
                break

            current = current.rsplit(".", 1)[0]

        return None

    def visit_Assign(self, node):

        # Evaluate the right-hand side first.
        self.visit(node.value)

        # Detect simple instance assignments:
        # student = Student(...)

        if (
            isinstance(node.value, ast.Call)
            and isinstance(node.value.func, ast.Name)
        ):

            class_scope = self.find_class_scope(
                node.value.func.id
            )

            if class_scope is not None:

                for target in node.targets:

                    if isinstance(target, ast.Name):

                        self.instance_types[
                            (self.current_scope, target.id)
                        ] = class_scope

        for target in node.targets:
            self.visit(target)

    def visit_AnnAssign(self, node):

        if node.value is not None:
            self.visit(node.value)

        if (
            isinstance(node.target, ast.Name)
            and isinstance(node.value, ast.Call)
            and isinstance(node.value.func, ast.Name)
        ):

            class_scope = self.find_class_scope(
                node.value.func.id
            )

            if class_scope is not None:

                self.instance_types[
                    (self.current_scope, node.target.id)
                ] = class_scope

        self.visit(node.target)

    def visit_Call(self, node):

        function = node.func

        if isinstance(function, ast.Attribute):

            method_name = function.attr
            receiver = function.value
            class_scope = None

            if (
                isinstance(receiver, ast.Name)
                and receiver.id in ("self", "cls")
            ):

                class_scope = self.find_enclosing_class_scope()

            elif isinstance(receiver, ast.Name):

                # First check whether this is an instance.
                class_scope = self.find_instance_class(
                    receiver.id
                )

                # Otherwise, it might be ClassName.method()
                if class_scope is None:

                    class_scope = self.find_class_scope(
                        receiver.id
                    )

            if class_scope is not None:

                self.method_references.add(
                    (class_scope, method_name)
                )

        elif isinstance(function, ast.Name):

            # Calling Student(...) also invokes __init__.
            class_scope = self.find_class_scope(
                function.id
            )

            if class_scope is not None:

                self.method_references.add(
                    (class_scope, "__init__")
                )

        # Visit the call normally so that arguments,
        # receivers and other expressions are still analyzed.

        self.generic_visit(node)

    # --------------------------------------------------
    # AUGMENTED ASSIGNMENTS
    # --------------------------------------------------

    def visit_AugAssign(self, node):

        # Example: total += number
        # The old value of total must be read first.

        if isinstance(node.target, ast.Name):
            self.register_read(node.target.id, node.target)

        self.visit(node.target)
        self.visit(node.value)

    # --------------------------------------------------
    # FUNCTION DEFINITIONS
    # --------------------------------------------------

    def visit_FunctionDef(self, node):

        self.register_definition(
            node.name,
            node,
            "function"
        )

        self.function_definitions.append({
            "name": node.name,
            "scope": self.current_scope,
            "line": node.lineno
        })

        # Decorators and default values belong to parent scope.

        for decorator in node.decorator_list:
            self.visit(decorator)

        for default in node.args.defaults:
            self.visit(default)

        for default in node.args.kw_defaults:
            if default is not None:
                self.visit(default)

        # Annotations.

        for argument in (
            node.args.posonlyargs
            + node.args.args
            + node.args.kwonlyargs
        ):

            if argument.annotation is not None:
                self.visit(argument.annotation)

        if node.args.vararg and node.args.vararg.annotation:
            self.visit(node.args.vararg.annotation)

        if node.args.kwarg and node.args.kwarg.annotation:
            self.visit(node.args.kwarg.annotation)

        if node.returns is not None:
            self.visit(node.returns)

        self.enter_scope(node.name)

        all_parameters = (
            node.args.posonlyargs
            + node.args.args
            + node.args.kwonlyargs
        )

        if node.args.vararg is not None:
            all_parameters.append(node.args.vararg)

        if node.args.kwarg is not None:
            all_parameters.append(node.args.kwarg)

        for parameter in all_parameters:

            self.parameters.append({
                "name": parameter.arg,
                "scope": self.current_scope,
                "line": getattr(parameter, "lineno", node.lineno)
            })

            self.register_definition(
                parameter.arg,
                parameter,
                "parameter"
            )

        for statement in node.body:
            self.visit(statement)

        self.exit_scope()

    def visit_AsyncFunctionDef(self, node):
        self.visit_FunctionDef(node)

    # --------------------------------------------------
    # CLASS DEFINITIONS
    # --------------------------------------------------

    def visit_ClassDef(self, node):

        self.register_definition(
            node.name,
            node,
            "class"
        )

        self.class_definitions.append({
            "name": node.name,
            "scope": self.current_scope,
            "line": node.lineno
        })

        # Evaluate decorators, base classes and keyword values
        # in the parent scope.

        for decorator in node.decorator_list:
            self.visit(decorator)

        for base in node.bases:
            self.visit(base)

        for keyword in node.keywords:
            self.visit(keyword.value)

        # Register the class scope BEFORE entering it.

        class_scope = f"{self.current_scope}.{node.name}"

        self.class_scopes.add(class_scope)

        self.class_scopes_by_name[node.name].append(
            class_scope
        )

        self.enter_scope(node.name)

        for statement in node.body:
            self.visit(statement)

        self.exit_scope()

    # --------------------------------------------------
    # IMPORT ANALYSIS
    # --------------------------------------------------

    def visit_Import(self, node):

        for alias in node.names:

            name = alias.asname or alias.name.split(".")[0]

            self.import_definitions.append({
                "name": name,
                "module": alias.name,
                "scope": self.current_scope,
                "line": node.lineno
            })

            self.register_definition(
                name,
                node,
                "import"
            )

    def visit_ImportFrom(self, node):

        for alias in node.names:

            if alias.name == "*":
                continue

            name = alias.asname or alias.name

            self.import_definitions.append({
                "name": name,
                "module": node.module,
                "scope": self.current_scope,
                "line": node.lineno
            })

            self.register_definition(
                name,
                node,
                "import"
            )

    # --------------------------------------------------
    # LAMBDA ANALYSIS
    # --------------------------------------------------

    def visit_Lambda(self, node):

        for default in node.args.defaults:
            self.visit(default)

        for default in node.args.kw_defaults:
            if default is not None:
                self.visit(default)

        self.enter_scope("lambda")

        parameters = (
            node.args.posonlyargs
            + node.args.args
            + node.args.kwonlyargs
        )

        if node.args.vararg is not None:
            parameters.append(node.args.vararg)

        if node.args.kwarg is not None:
            parameters.append(node.args.kwarg)

        for parameter in parameters:

            self.parameters.append({
                "name": parameter.arg,
                "scope": self.current_scope,
                "line": getattr(parameter, "lineno", 0)
            })

            self.register_definition(
                parameter.arg,
                parameter,
                "parameter"
            )

        self.visit(node.body)

        self.exit_scope()

        # --------------------------------------------------
    # UNREACHABLE CODE DETECTION
    # --------------------------------------------------

    def block_terminates(self, statements):
        """
        Determine whether a statement block always terminates.

        Recognizes:
        - return
        - raise
        - break
        - continue
        - if/else where both branches terminate

        Loops are treated conservatively because they may
        execute zero times or terminate through other paths.
        """

        terminated = False

        for statement in statements:

            if terminated:
                continue

            if isinstance(
                statement,
                (ast.Return, ast.Raise, ast.Break, ast.Continue)
            ):
                terminated = True

            elif isinstance(statement, ast.If):

                # Both branches must exist and terminate.
                if (
                    statement.orelse
                    and self.block_terminates(statement.body)
                    and self.block_terminates(statement.orelse)
                ):
                    terminated = True

            elif isinstance(statement, ast.Try):

                # A terminating finally block always prevents
                # normal execution from continuing.
                if (
                    statement.finalbody
                    and self.block_terminates(statement.finalbody)
                ):
                    terminated = True

                # Otherwise, be conservative about exceptions.
                # Do not assume that the try body always executes
                # successfully.

        return terminated

    def check_unreachable_statements(self, statements):

        terminated = False

        for statement in statements:

            if terminated:

                self.add_diagnostic(
                    category="unreachable_code",
                    name=type(statement).__name__,
                    message=(
                        "Statement appears after an unconditional "
                        "control-flow terminator."
                    ),
                    line=getattr(statement, "lineno", 0)
                )

            # Inspect nested blocks independently.

            if isinstance(statement, ast.If):

                self.check_unreachable_statements(
                    statement.body
                )

                self.check_unreachable_statements(
                    statement.orelse
                )

            elif isinstance(
                statement,
                (ast.For, ast.AsyncFor, ast.While)
            ):

                self.check_unreachable_statements(
                    statement.body
                )

                self.check_unreachable_statements(
                    statement.orelse
                )

            elif isinstance(statement, (ast.With, ast.AsyncWith)):

                self.check_unreachable_statements(
                    statement.body
                )

            elif isinstance(
                statement,
                (
                    ast.FunctionDef,
                    ast.AsyncFunctionDef,
                    ast.ClassDef
                )
            ):

                self.check_unreachable_statements(
                    statement.body
                )

            elif isinstance(statement, ast.Try):

                self.check_unreachable_statements(statement.body)
                self.check_unreachable_statements(statement.orelse)
                self.check_unreachable_statements(statement.finalbody)

                for handler in statement.handlers:
                    self.check_unreachable_statements(handler.body)

            # Determine whether this statement terminates
            # every possible path through the current block.

            if self.block_terminates([statement]):
                terminated = True

    # --------------------------------------------------
    # UNUSED VARIABLES
    # --------------------------------------------------
    def detect_unused_variables(self):

        grouped = defaultdict(list)

        # Group definitions by scope and variable name.
        for definition in self.definitions:

            if definition["category"] not in (
                "variable",
                "comprehension_variable"
            ):
                continue

            key = (
                definition["scope"],
                definition["name"]
            )

            grouped[key].append(definition)

        # Analyze each variable independently.
        for (scope, name), definitions in grouped.items():

            definitions.sort(
                key=lambda item: item["line"]
            )

            variable_reads = [
                read
                for read in self.reads[name]
                if self.scope_can_see_binding(
                    read["scope"],
                    scope
                )
                and not self.has_intermediate_binding(
                    name,
                    scope,
                    read["scope"]
                )
            ]

            for index, definition in enumerate(definitions):

                current_line = definition["line"]

                if index + 1 < len(definitions):
                    next_line = definitions[index + 1]["line"]
                else:
                    next_line = float("inf")

                # Comprehension targets and their expressions
                # can appear in a different source-line order.
                if definition["category"] == "comprehension_variable":

                    used = any(
                        read["scope"] == scope
                        for read in variable_reads
                    )

                else:

                    # A normal assignment is used only when
                    # its value is read after the assignment
                    # and before the next reassignment.
                    used = any(
                        read["line"] > current_line
                        and read["line"] <= next_line
                        for read in variable_reads
                    )

                if not used:

                    self.add_diagnostic(
                        category="unused_variable",
                        name=name,
                        message=(
                            f"Variable '{name}' is assigned "
                            "but its value is never read."
                        ),
                        line=current_line
                    )
    # --------------------------------------------------
    # UNUSED PARAMETERS
    # --------------------------------------------------

    def detect_unused_parameters(self):

        for parameter in self.parameters:

            name = parameter["name"]
            scope = parameter["scope"]

            if name.startswith("_"):
                continue

            if not self.has_read(name, scope):

                self.add_diagnostic(
                    category="unused_parameter",
                    name=name,
                    message=f"Parameter '{name}' is never used.",
                    line=parameter["line"]
                )

    # --------------------------------------------------
    # UNUSED IMPORTS
    # --------------------------------------------------

    def detect_unused_imports(self):

        for imported in self.import_definitions:

            name = imported["name"]
            scope = imported["scope"]

            if not self.has_read(name, scope):

                self.add_diagnostic(
                    category="unused_import",
                    name=name,
                    message=f"Imported name '{name}' is never used.",
                    line=imported["line"]
                )

    # --------------------------------------------------
    # UNUSED FUNCTIONS
    # --------------------------------------------------

    def detect_unused_functions(self):

        for function in self.function_definitions:

            name = function["name"]
            scope = function["scope"]

            # Methods are referenced through attribute calls,
            # not ordinary Name nodes.

            if scope in self.class_scopes:

                referenced = (
                    scope,
                    name
                ) in self.method_references

            else:

                referenced = self.has_read(
                    name,
                    scope
                )

            if not referenced:

                self.add_diagnostic(
                    category="unused_function",
                    name=name,
                    message=(
                        f"Function '{name}' is never referenced."
                    ),
                    line=function["line"]
                )

    # --------------------------------------------------
    # UNUSED CLASSES
    # --------------------------------------------------

    def detect_unused_classes(self):

        for class_info in self.class_definitions:

            name = class_info["name"]

            if not self.reads[name]:

                self.add_diagnostic(
                    category="unused_class",
                    name=name,
                    message=f"Class '{name}' is never referenced.",
                    line=class_info["line"]
                )

    # --------------------------------------------------
    # OVERWRITTEN ASSIGNMENTS
    # --------------------------------------------------

    def detect_overwritten_assignments(self):

        grouped = defaultdict(list)

        for definition in self.definitions:

            if definition["category"] != "variable":
                continue

            key = (
                definition["scope"],
                definition["name"]
            )

            grouped[key].append(definition)

        for (scope, name), definitions in grouped.items():

            definitions.sort(
                key=lambda item: item["line"]
            )

            variable_reads = [
                read["line"]
                for read in self.reads[name]
                if self.scope_can_see_binding(
                    read["scope"],
                    scope
                )
            ]

            for index in range(len(definitions) - 1):

                current = definitions[index]
                next_definition = definitions[index + 1]

                # Include reads on the next assignment's line.
                # This handles: x = x + 1

                read_between = any(
                    current["line"] < read_line <= next_definition["line"]
                    for read_line in variable_reads
                )

                if not read_between:

                    self.add_diagnostic(
                        category="overwritten_assignment",
                        name=name,
                        message=(
                            f"Value of '{name}' may be overwritten "
                            "before being read."
                        ),
                        line=current["line"]
                    )

    # --------------------------------------------------
    # SUMMARY
    # --------------------------------------------------

    def generate_summary(self):

        summary = defaultdict(int)

        for diagnostic in self.diagnostics:
            summary[diagnostic["category"]] += 1

        return dict(summary)

    # --------------------------------------------------
    # MAIN ANALYSIS
    # --------------------------------------------------

    def analyze(self):

        self.visit(self.tree)

        # Check nested statement blocks once.

        self.check_unreachable_statements(
            self.tree.body
        )

        self.detect_unused_variables()
        self.detect_unused_parameters()
        self.detect_unused_imports()
        self.detect_unused_functions()
        self.detect_unused_classes()
        self.detect_overwritten_assignments()

        self.diagnostics.sort(
            key=lambda item: (
                item["line"],
                item["category"],
                item["name"]
            )
        )

        return {
            "diagnostics": self.diagnostics,
            "summary": self.generate_summary(),
            "total_issues": len(self.diagnostics)
        }


# --------------------------------------------------
# PUBLIC INTERFACE
# --------------------------------------------------

class QualityAnalyzer:

    def __init__(self, code):
        self.code = code

    def analyze(self):
        analyzer = QualityAnalyzerEngine(self.code)
        return analyzer.analyze()