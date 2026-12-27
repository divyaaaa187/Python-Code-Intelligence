import builtins
import ast
from collections import defaultdict


class AdvancedDataFlowAnalyzer:
    """
    Advanced data-flow analysis:
    - Reaching definitions
    - Use-def chains
    - Def-use chains
    - Branch-aware definition merging
    - Conservative loop analysis
    - Basic undefined-variable detection
    """

    BUILTINS = set(dir(__builtins__)) | {
        "self",
        "cls",
        "__name__",
        "__file__",
        "package",
        "__doc__",
        "annOtations"
    }

    def __init__(
        self,
        tree,
        data_flow_results=None,
        points_to_results=None,
        mutation_results=None
    ):
        self.tree = tree
        self.data_flow_results = data_flow_results or {}
        self.points_to_results = points_to_results or {}
        self.mutation_results = mutation_results or {}

        self.definitions = []
        self.uses = []
        self.use_def_chains = []
        self.def_use_chains = []
        self.reaching_definitions = []
        self.undefined_uses = []

        self.scope_stack = ["module"]
        self.definition_counter = 0
        self.use_counter = 0

        self.state = defaultdict(set)

        self.definition_lookup = {}

        self.imported_names = set()

        self._collect_imports()

    # --------------------------------------------------
    # SCOPE
    # --------------------------------------------------

    @property
    def current_scope(self):
        return ".".join(self.scope_stack)

    def _push_scope(self, name):
        self.scope_stack.append(name)

    def _pop_scope(self):
        self.scope_stack.pop()

    # --------------------------------------------------
    # IMPORTS
    # --------------------------------------------------

    def _collect_imports(self):
        for node in ast.walk(self.tree):

            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.imported_names.add(
                        alias.asname or alias.name.split(".")[0]
                    )

            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    self.imported_names.add(
                        alias.asname or alias.name
                    )

    # --------------------------------------------------
    # DEFINITIONS
    # --------------------------------------------------

    def _record_definition(
        self,
        name,
        node,
        definition_type="assignment"
    ):
        self.definition_counter += 1

        definition_id = f"DEF_{self.definition_counter}"

        definition = {
            "id": definition_id,
            "variable": name,
            "scope": self.current_scope,
            "type": definition_type,
            "line": getattr(node, "lineno", None),
            "column": getattr(node, "col_offset", None),
            "expression": ast.unparse(node),
            "reaching_uses": []
        }

        self.definitions.append(definition)

        self.definition_lookup[definition_id] = definition

        self.state[(self.current_scope, name)] = {
            definition_id
        }

        return definition_id

    def _define_target(self, target, node, definition_type="assignment"):

        if isinstance(target, ast.Name):

            if isinstance(target.ctx, ast.Store):
                self._record_definition(
                    target.id,
                    node,
                    definition_type
                )

        elif isinstance(target, (ast.Tuple, ast.List)):

            for element in target.elts:
                self._define_target(
                    element,
                    node,
                    definition_type
                )

        elif isinstance(target, ast.Starred):

            self._define_target(
                target.value,
                node,
                definition_type
            )

    # --------------------------------------------------
    # VARIABLE RESOLUTION
    # --------------------------------------------------

    def _get_reaching_definitions(self, name):

        key = (self.current_scope, name)

        if key in self.state:
            return set(self.state[key])

        # Search parent scopes.
        scope_parts = self.scope_stack[:]

        while len(scope_parts) > 1:
            scope_parts.pop()

            parent_key = (
                ".".join(scope_parts),
                name
            )

            if parent_key in self.state:
                return set(self.state[parent_key])

        return set()

    # --------------------------------------------------
    # VARIABLE USES
    # --------------------------------------------------

    def _record_use(self, node):

       name = node.id

       reaching = self._get_reaching_definitions(name)

       self.use_counter += 1

       use_id = f"USE_{self.use_counter}"

       use = {
          "id": use_id,
          "variable": name,
          "scope": self.current_scope,
          "line": getattr(node, "lineno", None),
          "column": getattr(node, "col_offset", None),
          "reaching_definitions": sorted(reaching)
        }

       self.uses.append(use)

       if reaching:

        for definition_id in reaching:

            definition = self.definition_lookup[definition_id]

            definition["reaching_uses"].append(use_id)

            self.use_def_chains.append({
                "definition": definition_id,
                "use": use_id,
                "variable": name,
                "definition_line": definition["line"],
                "use_line": use["line"]
            })

            self.def_use_chains.append({
                "definition": definition_id,
                "use": use_id,
                "variable": name,
                "definition_line": definition["line"],
                "use_line": use["line"]
            })

       elif (
        name not in self.BUILTINS
        and name not in self.imported_names
        and not hasattr(builtins, name)
        ):

        self.undefined_uses.append({
            "variable": name,
            "scope": self.current_scope,
            "line": use["line"],
            "reason": "No reaching definition found"
        })
    # --------------------------------------------------
    # EXPRESSION ANALYSIS
    # --------------------------------------------------

    def _analyze_expression(self, node):

        if node is None:
            return

        if isinstance(node, ast.Name):

            if isinstance(node.ctx, ast.Load):
                self._record_use(node)

            return

        if isinstance(node, ast.Lambda):

            return

        for child in ast.iter_child_nodes(node):
            self._analyze_expression(child)

    # --------------------------------------------------
    # STATE MANAGEMENT
    # --------------------------------------------------

    def _copy_state(self):
        return {
            key: set(value)
            for key, value in self.state.items()
        }

    def _restore_state(self, snapshot):
        self.state = defaultdict(set)

        for key, value in snapshot.items():
            self.state[key] = set(value)

    def _merge_states(self, *states):

        merged = defaultdict(set)

        for state in states:
            for key, definitions in state.items():
                merged[key].update(definitions)

        self.state = merged

    # --------------------------------------------------
    # ASSIGNMENTS
    # --------------------------------------------------

    def _process_assignment(self, node):

       self._analyze_expression(node.value)

       for target in node.targets:

           self._analyze_assignment_target(target)

           self._define_target(
            target,
            node,
            "assignment"
           )

    def _process_augmented_assignment(self, node):

    # Augmented assignment reads its existing target value.
        self._analyze_expression(node.target)

        self._analyze_expression(node.value)

        self._define_target(
        node.target,
        node,
        "augmented_assignment"
       )

    # --------------------------------------------------
    # BRANCHES
    # --------------------------------------------------

    def _process_if(self, node):

        self._analyze_expression(node.test)

        before_branch = self._copy_state()

        # TRUE branch
        self._restore_state(before_branch)

        for statement in node.body:
            self._process_statement(statement)

        true_state = self._copy_state()

        # FALSE branch
        self._restore_state(before_branch)

        for statement in node.orelse:
            self._process_statement(statement)

        false_state = self._copy_state()

        self._merge_states(
            true_state,
            false_state
        )

    # --------------------------------------------------
    # LOOPS
    # --------------------------------------------------

    def _process_loop(self, node):

        if isinstance(node, (ast.For, ast.AsyncFor)):

            self._analyze_expression(node.iter)

            self._define_target(
                node.target,
                node,
                "loop_target"
            )

        elif isinstance(node, ast.While):

            self._analyze_expression(node.test)

        before_loop = self._copy_state()

        # Analyze one possible iteration.
        for statement in node.body:
            self._process_statement(statement)

        one_iteration = self._copy_state()

        # A loop may execute zero times or multiple times.
        self._merge_states(
            before_loop,
            one_iteration
        )

        for statement in node.orelse:
            self._process_statement(statement)

    # --------------------------------------------------
    # FUNCTIONS
    # --------------------------------------------------

    def _process_function(self, node):

        function_name = node.name

        parent_scope = self.current_scope

        self._record_definition(
            function_name,
            node,
            "function_definition"
        )

        self._push_scope(function_name)

        saved_state = self._copy_state()

        # Parameters are initial definitions.
        arguments = (
            list(node.args.posonlyargs)
            + list(node.args.args)
            + list(node.args.kwonlyargs)
        )

        if node.args.vararg:
            arguments.append(node.args.vararg)

        if node.args.kwarg:
            arguments.append(node.args.kwarg)

        for argument in arguments:

            self._record_definition(
                argument.arg,
                argument,
                "parameter"
            )

        for statement in node.body:
            self._process_statement(statement)

        self._restore_state(saved_state)

        self._pop_scope()

    # --------------------------------------------------
    # CLASSES
    # --------------------------------------------------

    def _process_class(self, node):

        self._analyze_expression_list(node.bases)

        self._record_definition(
            node.name,
            node,
            "class_definition"
        )

        self._push_scope(node.name)

        saved_state = self._copy_state()

        for statement in node.body:
            self._process_statement(statement)

        self._restore_state(saved_state)

        self._pop_scope()

    def _analyze_expression_list(self, nodes):

        for node in nodes:
            self._analyze_expression(node)

    # --------------------------------------------------
    # STATEMENT PROCESSING
    # --------------------------------------------------

    def _process_statement(self, node):

        if isinstance(node, ast.FunctionDef):
            self._process_function(node)

        elif isinstance(node, ast.AsyncFunctionDef):
            self._process_function(node)

        elif isinstance(node, ast.ClassDef):
            self._process_class(node)

        elif isinstance(node, ast.Assign):
            self._process_assignment(node)

        elif isinstance(node, ast.AnnAssign):

            if node.value:
                self._analyze_expression(node.value)

            self._define_target(
                node.target,
                node,
                "annotated_assignment"
            )

        elif isinstance(node, ast.AugAssign):
            self._process_augmented_assignment(node)

        elif isinstance(node, ast.If):
            self._process_if(node)

        elif isinstance(node, (ast.For, ast.AsyncFor, ast.While)):
            self._process_loop(node)

        elif isinstance(node, ast.Expr):
            self._analyze_expression(node.value)

        elif isinstance(node, ast.Return):
            self._analyze_expression(node.value)

        elif isinstance(node, ast.Raise):
            self._analyze_expression(node.exc)
            self._analyze_expression(node.cause)

        elif isinstance(node, ast.Assert):
            self._analyze_expression(node.test)
            self._analyze_expression(node.msg)

        elif isinstance(node, ast.With):

            for item in node.items:
                self._analyze_expression(item.context_expr)

                if item.optional_vars:
                    self._define_target(
                        item.optional_vars,
                        node,
                        "with_target"
                    )

            for statement in node.body:
                self._process_statement(statement)

        elif isinstance(node, ast.Try):

            before_try = self._copy_state()

            for statement in node.body:
                self._process_statement(statement)

            try_state = self._copy_state()

            handler_states = []

            for handler in node.handlers:

                self._restore_state(before_try)

                if handler.type:
                    self._analyze_expression(handler.type)

                if handler.name:

                    self._record_definition(
                        handler.name,
                        handler,
                        "exception_target"
                    )

                for statement in handler.body:
                    self._process_statement(statement)

                handler_states.append(
                    self._copy_state()
                )

            self._merge_states(
                try_state,
                *handler_states
            )

            for statement in node.orelse:
                self._process_statement(statement)

            for statement in node.finalbody:
                self._process_statement(statement)

        elif isinstance(node, (ast.Import, ast.ImportFrom)):

            if isinstance(node, ast.Import):
                for alias in node.names:
                    name = alias.asname or alias.name.split(".")[0]

                    self._record_definition(
                        name,
                        node,
                        "import"
                    )

            else:
                for alias in node.names:
                    name = alias.asname or alias.name

                    self._record_definition(
                        name,
                        node,
                        "import"
                    )

        elif isinstance(node, (ast.Global, ast.Nonlocal, ast.Pass, ast.Break, ast.Continue)):
            return

        else:
            self._analyze_expression(node)

    # --------------------------------------------------
    # REACHING DEFINITIONS REPORT
    # --------------------------------------------------

    def _build_reaching_report(self):

        for use in self.uses:

            self.reaching_definitions.append({
                "use": use["id"],
                "variable": use["variable"],
                "scope": use["scope"],
                "line": use["line"],
                "reaching_definitions": use["reaching_definitions"]
            })

    # --------------------------------------------------
    # ANALYSIS
    # --------------------------------------------------

    def analyze(self):

        for statement in self.tree.body:
            self._process_statement(statement)

        self._build_reaching_report()

        return {
            "definitions": self.definitions,
            "uses": self.uses,
            "use_def_chains": self.use_def_chains,
            "def_use_chains": self.def_use_chains,
            "reaching_definitions": self.reaching_definitions,
            "undefined_uses": self.undefined_uses,
            "statistics": {
                "total_definitions": len(self.definitions),
                "total_uses": len(self.uses),
                "total_use_def_chains": len(self.use_def_chains),
                "total_def_use_chains": len(self.def_use_chains),
                "undefined_uses": len(self.undefined_uses)
            }
        }

    def _analyze_assignment_target(self, target):

       if isinstance(target, ast.Name):
        return

       elif isinstance(target, ast.Attribute):
        # The object receiving the attribute assignment is read.
        self._analyze_expression(target.value)

       elif isinstance(target, ast.Subscript):
        # The container and index are read.
        self._analyze_expression(target.value)
        self._analyze_expression(target.slice)

       elif isinstance(target, (ast.Tuple, ast.List)):
        for element in target.elts:
            self._analyze_assignment_target(element)

       elif isinstance(target, ast.Starred):
        self._analyze_assignment_target(target.value)
