import ast
from collections import defaultdict, deque


class CFGDataFlowAnalyzer:

    BUILTINS = set(dir(__builtins__))

    def __init__(self, cfg_results):
        self.cfg_results = cfg_results
        self.definition_counter = 0
        self.use_counter = 0

        self.definitions = {}
        self.uses = []
        self.use_def_chains = []
        self.def_use_chains = []

        self.graph_results = {}

    # --------------------------------------------------
    # IDENTIFIERS
    # --------------------------------------------------

    def _new_definition_id(self):
        self.definition_counter += 1
        return f"CFG_DEF_{self.definition_counter}"

    def _new_use_id(self):
        self.use_counter += 1
        return f"CFG_USE_{self.use_counter}"

    # --------------------------------------------------
    # AST VARIABLE EXTRACTION
    # --------------------------------------------------

    def _loaded_names(self, node):
        if node is None:
            return set()

        names = set()

        class LoadVisitor(ast.NodeVisitor):

            def visit_Name(self, current):
                if isinstance(current.ctx, ast.Load):
                    names.add(current.id)

            def visit_Lambda(self, current):
                return

            def visit_FunctionDef(self, current):
                return

            def visit_AsyncFunctionDef(self, current):
                return

            def visit_ClassDef(self, current):
                return

        LoadVisitor().visit(node)

        return names

    def _target_names(self, target):
        names = set()

        if isinstance(target, ast.Name):
            names.add(target.id)

        elif isinstance(target, (ast.Tuple, ast.List)):
            for element in target.elts:
                names.update(self._target_names(element))

        return names

    def _extract_block_info(self, node):

        definitions = set()
        uses = set()

        if node is None:
            return definitions, uses

        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            definitions.add(node.name)

        elif isinstance(node, ast.ClassDef):
            definitions.add(node.name)

        elif isinstance(node, (ast.Assign, ast.AnnAssign)):

            targets = (
                node.targets
                if isinstance(node, ast.Assign)
                else [node.target]
            )

            for target in targets:
                definitions.update(self._target_names(target))

                if isinstance(target, (ast.Attribute, ast.Subscript)):
                    uses.update(self._loaded_names(target))

            value = node.value

            if value is not None:
                uses.update(self._loaded_names(value))

            if isinstance(node, ast.AnnAssign):
                uses.update(self._loaded_names(node.annotation))

        elif isinstance(node, ast.AugAssign):

            definitions.update(self._target_names(node.target))
            uses.update(self._loaded_names(node.target))
            uses.update(self._loaded_names(node.value))

        elif isinstance(node, ast.For):
            definitions.update(self._target_names(node.target))
            uses.update(self._loaded_names(node.iter))

        elif isinstance(node, ast.AsyncFor):
            definitions.update(self._target_names(node.target))
            uses.update(self._loaded_names(node.iter))

        elif isinstance(node, ast.If):
            uses.update(self._loaded_names(node.test))

        elif isinstance(node, ast.While):
            uses.update(self._loaded_names(node.test))

        elif isinstance(node, (ast.Import, ast.ImportFrom)):

            for alias in node.names:
                definitions.add(
                    alias.asname or alias.name.split(".")[0]
                )

        elif isinstance(node, ast.Delete):

            for target in node.targets:
                uses.update(self._loaded_names(target))

        else:
            uses.update(self._loaded_names(node))

        return definitions, uses

    # --------------------------------------------------
    # GRAPH STRUCTURE
    # --------------------------------------------------

    def _build_predecessors(self, graph):

        predecessors = defaultdict(set)

        for block_id, block in graph["nodes"].items():

            for edge in block["successors"]:

                target = edge.get("target")

                if target in graph["nodes"]:
                    predecessors[target].add(block_id)

        return predecessors

    # --------------------------------------------------
    # GEN / KILL
    # --------------------------------------------------

    def _build_gen_kill(self, graph, graph_name):

        nodes = graph["nodes"]

        gen = {}
        kill = {}

        block_info = {}

        all_definitions = defaultdict(set)

        # First pass: identify definitions and uses.

        for block_id, block in nodes.items():

            node = block.get("ast_node")

            definitions, uses = self._extract_block_info(node)

            block_info[block_id] = {
                "definitions": definitions,
                "uses": uses
            }

            gen[block_id] = set()

            for variable in definitions:

                definition_id = self._new_definition_id()

                definition = {
                    "id": definition_id,
                    "variable": variable,
                    "scope": graph_name,
                    "block": block_id,
                    "line": getattr(node, "lineno", None),
                    "statement": block["statement"]
                }

                self.definitions[definition_id] = definition

                gen[block_id].add(definition_id)

                all_definitions[variable].add(definition_id)

        # Second pass: calculate KILL.

        for block_id in nodes:

            generated = gen[block_id]

            killed = set()

            for definition_id in generated:

                variable = self.definitions[definition_id]["variable"]

                killed.update(
                    all_definitions[variable] - generated
                )

            kill[block_id] = killed

        return gen, kill, block_info

    # --------------------------------------------------
    # FIXED-POINT REACHING DEFINITIONS
    # --------------------------------------------------

    def _solve_reaching_definitions(
        self,
        graph,
        gen,
        kill,
        predecessors
    ):

        nodes = graph["nodes"]

        in_sets = {
            block_id: set()
            for block_id in nodes
        }

        out_sets = {
            block_id: set()
            for block_id in nodes
        }

        worklist = deque(nodes.keys())

        iterations = 0

        while worklist:

            block_id = worklist.popleft()
            iterations += 1

            new_in = set()

            for predecessor in predecessors[block_id]:
                new_in.update(out_sets[predecessor])

            new_out = gen[block_id] | (
                new_in - kill[block_id]
            )

            if (
                new_in != in_sets[block_id]
                or new_out != out_sets[block_id]
            ):

                in_sets[block_id] = new_in
                out_sets[block_id] = new_out

                for edge in nodes[block_id]["successors"]:

                    successor = edge.get("target")

                    if successor in nodes:
                        worklist.append(successor)

        return in_sets, out_sets, iterations

    # --------------------------------------------------
    # USE-DEF CHAINS
    # --------------------------------------------------

    def _build_use_def_chains(
        self,
        graph_name,
        graph,
        block_info,
        in_sets
    ):
        nodes = graph["nodes"]

        for block_id, info in block_info.items():

            reaching = in_sets[block_id]

            for variable in sorted(info["uses"]):

                use_id = self._new_use_id()

                use = {
                    "id": use_id,
                    "variable": variable,
                    "scope": graph_name,
                    "block": block_id,
                    "line": getattr(
                        nodes[block_id].get("ast_node"),
                        "lineno",
                        None
                    )
                }

                self.uses.append(use)

                matching_definitions = [
                    definition_id
                    for definition_id in reaching
                    if self.definitions[definition_id]["variable"]
                    == variable
                ]

                for definition_id in matching_definitions:

                    definition = self.definitions[definition_id]

                    chain = {
                        "definition": definition_id,
                        "use": use_id,
                        "variable": variable,
                        "definition_line": definition["line"],
                        "use_line": use["line"]
                    }

                    self.use_def_chains.append(chain)

                    self.def_use_chains.append({
                        "definition": definition_id,
                        "use": use_id,
                        "variable": variable,
                        "definition_line": definition["line"],
                        "use_line": use["line"]
                    })

    # --------------------------------------------------
    # ANALYZE ONE GRAPH
    # --------------------------------------------------

    def _analyze_graph(self, graph_name, graph):

        predecessors = self._build_predecessors(graph)

        gen, kill, block_info = self._build_gen_kill(
            graph,
            graph_name
        )

        in_sets, out_sets, iterations = (
            self._solve_reaching_definitions(
                graph,
                gen,
                kill,
                predecessors
            )
        )

        self._build_use_def_chains(
            graph_name,
            graph,
            block_info,
            in_sets
        )

        reaching = {}

        for block_id in graph["nodes"]:

            reaching[block_id] = {
                "IN": sorted(in_sets[block_id]),
                "OUT": sorted(out_sets[block_id])
            }

        return {
            "predecessors": {
                block: sorted(values)
                for block, values in predecessors.items()
            },
            "GEN": {
                block: sorted(values)
                for block, values in gen.items()
            },
            "KILL": {
                block: sorted(values)
                for block, values in kill.items()
            },
            "reaching_definitions": reaching,
            "iterations": iterations
        }

    # --------------------------------------------------
    # MAIN ANALYSIS
    # --------------------------------------------------

    def analyze(self):

        all_graphs = {}

        # Analyze main program CFG
        if "main" in self.cfg_results:

            all_graphs["main"] = self._analyze_graph(
                "main",
                self.cfg_results["main"]
            )

        # Analyze every function CFG separately
        for function_name, function_graph in self.cfg_results.get(
            "functions", {}
        ).items():

            graph_key = f"function::{function_name}"

            all_graphs[graph_key] = self._analyze_graph(
                graph_key,
                function_graph
            )

        # Collect results
        definitions = list(self.definitions.values())
        uses = list(self.uses)
        use_def_chains = list(self.use_def_chains)
        def_use_chains = list(self.def_use_chains)

        statistics = {
            "total_graphs": len(all_graphs),
            "total_definitions": len(definitions),
            "total_uses": len(uses),
            "total_use_def_chains": len(use_def_chains),
            "total_def_use_chains": len(def_use_chains)
        }

        return {
            "definitions": definitions,
            "uses": uses,
            "use_def_chains": use_def_chains,
            "def_use_chains": def_use_chains,
            "graphs": all_graphs,
            "statistics": statistics
        }