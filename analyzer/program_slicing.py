import ast
from collections import defaultdict, deque


class ProgramSlicingAnalyzer:

    def __init__(
    self,
    tree,
    cfg_data_flow_results,
    object_mutation_results=None,
    points_to_results=None,
    control_dependency_results=None
):

        self.tree = tree
        self.cfg_results = cfg_data_flow_results
        self.control_dependency_results = (
          control_dependency_results or {}
        )

        self.controlled_lines = defaultdict(list)

        self._load_control_dependencies()
        self.mutation_results = object_mutation_results or {}
        self.points_to_results = points_to_results or {}

        self.definitions = {}
        self.uses = {}

        self.dependencies = defaultdict(set)
        self.reverse_dependencies = defaultdict(set)

        self.mutation_lines = defaultdict(set)

        self._load_definitions()
        self._load_uses()
        self._build_dependencies()
        self._build_control_data_dependencies()
        self._load_mutations()

    # --------------------------------------------------
    # LOAD DEFINITIONS
    # --------------------------------------------------

    def _load_definitions(self):

        for definition in self.cfg_results.get("definitions", []):

            definition_id = definition.get("id")

            if definition_id:
                self.definitions[definition_id] = definition

    # --------------------------------------------------
    # LOAD USES
    # --------------------------------------------------

    def _load_uses(self):

        for use in self.cfg_results.get("uses", []):

            use_id = use.get("id")

            if use_id:
                self.uses[use_id] = use

    # --------------------------------------------------
    # LOAD CONTROL DEPENDENCIES
    # --------------------------------------------------

    def _load_control_dependencies(self):

        dependencies = self.control_dependency_results.get(
           "control_dependencies", []
        )

        for dependency in dependencies:

           controlled_line = dependency.get("controlled_line")

           if controlled_line is not None:
            self.controlled_lines[controlled_line].append(
                dependency
            )

    # --------------------------------------------------
    # BUILD DATA DEPENDENCIES
    # --------------------------------------------------

    def _build_dependencies(self):

        chains = self.cfg_results.get("use_def_chains", [])

        for chain in chains:

            definition_id = chain.get("definition")
            use_id = chain.get("use")

            if definition_id not in self.definitions:
                continue

            if use_id not in self.uses:
                continue

            use = self.uses[use_id]

            use_line = use.get("line")
            use_scope = use.get("scope")

            # Find definitions made by the statement
            # containing this variable use.
            dependent_definitions = []

            for candidate_id, candidate in self.definitions.items():

                if candidate.get("line") != use_line:
                    continue

                if candidate.get("scope") != use_scope:
                    continue

                dependent_definitions.append(candidate_id)

            for dependent_id in dependent_definitions:

                if dependent_id == definition_id:
                    continue

                # Source definition -> dependent definition
                self.dependencies[definition_id].add(dependent_id)

                # Reverse relationship
                self.reverse_dependencies[dependent_id].add(
                    definition_id
                )

    # --------------------------------------------------
    # BUILD CONTROL DATA DEPENDENCIES
    # --------------------------------------------------

    def _build_control_data_dependencies(self):

        chains = self.cfg_results.get("use_def_chains", [])

        # Map each use to the definitions reaching it.
        definitions_for_uses = defaultdict(set)

        for chain in chains:

            definition_id = chain.get("definition")
            use_id = chain.get("use")

            if definition_id in self.definitions:
                if use_id in self.uses:
                    definitions_for_uses[use_id].add(
                        definition_id
                    )

        # Group uses by source line.
        uses_by_line = defaultdict(list)

        for use_id, use in self.uses.items():

            line = use.get("line")

            if line is not None:
                uses_by_line[line].append(use_id)

        # Group definitions by source line.
        definitions_by_line = defaultdict(list)

        for definition_id, definition in self.definitions.items():

            line = definition.get("line")

            if line is not None:
                definitions_by_line[line].append(
                    definition_id
                )

        self.control_data_dependencies = []

        # Connect condition variables to controlled statements.
        for dependency in self.control_dependency_results.get(
            "control_dependencies", []
        ):

            controller_line = dependency.get("controller_line")
            controlled_line = dependency.get("controlled_line")

            if controller_line is None or controlled_line is None:
                continue

            condition_uses = uses_by_line.get(
                controller_line, []
            )

            controlled_definitions = definitions_by_line.get(
                controlled_line, []
            )

            for use_id in condition_uses:

                source_definitions = definitions_for_uses.get(
                    use_id, set()
                )

                for source_id in source_definitions:

                    for target_id in controlled_definitions:

                        if source_id == target_id:
                            continue

                        # Condition definition influences
                        # the controlled statement.
                        self.dependencies[source_id].add(
                            target_id
                        )

                        self.reverse_dependencies[target_id].add(
                            source_id
                        )

                        self.control_data_dependencies.append({
                            "controller_line": controller_line,
                            "controlled_line": controlled_line,
                            "source_definition": source_id,
                            "target_definition": target_id,
                            "condition_variable": self.uses[
                                use_id
                            ].get("variable")
                        })

    # --------------------------------------------------
    # OBJECT MUTATION INFORMATION
    # --------------------------------------------------

    def _load_mutations(self):

        for event in self.mutation_results.get(
            "mutation_events", []
        ):

            object_id = event.get("object")
            line = event.get("line")

            if object_id and line is not None:
                self.mutation_lines[object_id].add(line)

    # --------------------------------------------------
    # FIND CRITERION DEFINITIONS
    # --------------------------------------------------

    def _find_criterion_definitions(
        self,
        line,
        variable=None
    ):

        criteria = set()

        for definition_id, definition in self.definitions.items():

            if definition.get("line") != line:
                continue

            if (
                variable is not None
                and definition.get("variable") != variable
            ):
                continue

            criteria.add(definition_id)

        return criteria

    # --------------------------------------------------
    # BACKWARD SLICE
    # --------------------------------------------------

    def backward_slice(self, line, variable=None):

        criteria = self._find_criterion_definitions(
            line,
            variable
        )

        visited = set()
        queue = deque(criteria)

        while queue:

            current = queue.popleft()

            if current in visited:
                continue

            visited.add(current)

            # Follow definitions that influence current.
            for dependency in self.reverse_dependencies.get(
                current, set()
            ):

                if dependency not in visited:
                    queue.append(dependency)

        return self._build_result(
            criteria,
            visited,
            "backward"
        )

    # --------------------------------------------------
    # FORWARD SLICE
    # --------------------------------------------------

    def forward_slice(self, line, variable=None):

        criteria = self._find_criterion_definitions(
            line,
            variable
        )

        visited = set()
        queue = deque(criteria)

        while queue:

            current = queue.popleft()

            if current in visited:
                continue

            visited.add(current)

            # Follow definitions affected by current.
            for dependent in self.dependencies.get(
                current, set()
            ):

                if dependent not in visited:
                    queue.append(dependent)

        return self._build_result(
            criteria,
            visited,
            "forward"
        )

    # --------------------------------------------------
    # BUILD SLICE RESULT
    # --------------------------------------------------

    def _build_result(
        self,
        criteria,
        visited,
        direction
    ):

        selected_definitions = [
            self.definitions[definition_id]
            for definition_id in visited
            if definition_id in self.definitions
        ]

        lines = sorted({
            definition.get("line")
            for definition in selected_definitions
            if definition.get("line") is not None
        })

        variables = sorted({
            definition.get("variable")
            for definition in selected_definitions
            if definition.get("variable")
        })

        control_dependencies = []
        control_lines = set()

        for definition in selected_definitions:

            definition_line = definition.get("line")

            if definition_line is None:
                continue

            for dependency in self.controlled_lines.get(
                definition_line, []
            ):
                control_dependencies.append(dependency)

                controller_line = dependency.get("controller_line")

                if controller_line is not None:
                    control_lines.add(controller_line)

        all_lines = sorted(set(lines) | control_lines)

        selected_control_data_dependencies = [
            dependency
            for dependency in self.control_data_dependencies
            if (
                dependency["source_definition"] in visited
                and dependency["target_definition"] in visited
            )
        ]
        return {
            "direction": direction,
            "criteria": sorted(criteria),
            "definition_ids": sorted(visited),
            "variables": variables,
            "definitions": selected_definitions,
            "total_definitions": len(selected_definitions),
            "total_lines": len(all_lines),
            "control_dependencies": control_dependencies,
            "control_lines": sorted(control_lines),
            "control_data_dependencies": (
                selected_control_data_dependencies
            ),
            "lines": all_lines
        }

    # --------------------------------------------------
    # LINE-BASED SLICE
    # --------------------------------------------------

    def slice_line(
        self,
        line,
        direction="backward",
        variable=None
    ):


        if direction == "backward":

            return self.backward_slice(
                line,
                variable
            )

        if direction == "forward":

            return self.forward_slice(
                line,
                variable
            )

        raise ValueError(
            "Direction must be 'backward' or 'forward'."
        )

    # --------------------------------------------------
    # DEPENDENCY GRAPH
    # --------------------------------------------------

    def get_dependency_graph(self):

        edges = []

        for source, targets in self.dependencies.items():

            for target in targets:

                source_definition = self.definitions.get(source, {})
                target_definition = self.definitions.get(target, {})

                edges.append({
                    "source": source,
                    "target": target,
                    "source_variable": source_definition.get(
                        "variable"
                    ),
                    "target_variable": target_definition.get(
                        "variable"
                    ),
                    "source_line": source_definition.get("line"),
                    "target_line": target_definition.get("line")
                })

        return {
            "nodes": list(self.definitions.values()),
            "edges": edges,
            "total_nodes": len(self.definitions),
            "total_edges": len(edges)
        }

        # --------------------------------------------------
    # DISCOVER AVAILABLE SLICING TARGETS
    # --------------------------------------------------

    def discover_targets(self):

        targets = defaultdict(
            lambda: {
                "variable": None,
                "scopes": set(),
                "definition_lines": set(),
                "use_lines": set()
            }
        )

        # Collect definitions
        for definition in self.definitions.values():

            variable = definition.get("variable")

            if not variable:
                continue

            target = targets[variable]

            target["variable"] = variable

            scope = definition.get("scope")

            if scope:
                target["scopes"].add(scope)

            line = definition.get("line")

            if line is not None:
                target["definition_lines"].add(line)

        # Collect uses
        for use in self.uses.values():

            variable = use.get("variable")

            if not variable:
                continue

            target = targets[variable]

            target["variable"] = variable

            scope = use.get("scope")

            if scope:
                target["scopes"].add(scope)

            line = use.get("line")

            if line is not None:
                target["use_lines"].add(line)

        available_targets = []

        for variable, information in sorted(targets.items()):

            available_targets.append({
                "variable": variable,
                "scopes": sorted(information["scopes"]),
                "definition_lines": sorted(
                    information["definition_lines"]
                ),
                "use_lines": sorted(
                    information["use_lines"]
                )
            })

        return available_targets

    # --------------------------------------------------
    # VALIDATE SLICING QUERY
    # --------------------------------------------------

    def resolve_query(
        self,
        target_variable,
        target_line=None
    ):

        if not target_variable:

            return {
                "status": "invalid",
                "message": "A target variable is required."
            }

        candidates = []

        for definition_id, definition in self.definitions.items():

            if definition.get("variable") != target_variable:
                continue

            if (
                target_line is not None
                and definition.get("line") != target_line
            ):
                continue

            candidates.append({
                "definition_id": definition_id,
                "variable": target_variable,
                "line": definition.get("line"),
                "scope": definition.get("scope")
            })

        if not candidates:

            available_lines = sorted({
                definition.get("line")
                for definition in self.definitions.values()
                if (
                    definition.get("variable") == target_variable
                    and definition.get("line") is not None
                )
            })

            return {
                "status": "not_found",
                "message": (
                    f"No definition found for '{target_variable}' "
                    f"at the requested location."
                ),
                "available_definition_lines": available_lines
            }

        # Without a line, only resolve automatically
        # when exactly one definition exists.
        if target_line is None and len(candidates) > 1:

            return {
                "status": "ambiguous",
                "message": (
                    f"Multiple definitions found for "
                    f"'{target_variable}'. Select a definition line."
                ),
                "candidates": candidates
            }

        if target_line is None:
            target_line = candidates[0]["line"]

        return {
            "status": "resolved",
            "target_variable": target_variable,
            "target_line": target_line,
            "candidates": candidates
        }

    # --------------------------------------------------
    # UNIFIED DYNAMIC SLICING INTERFACE
    # --------------------------------------------------

    def slice(
        self,
        target_variable,
        target_line=None,
        direction="backward"
    ):

        if direction not in ("backward", "forward"):

            raise ValueError(
                "Direction must be 'backward' or 'forward'."
            )

        query = self.resolve_query(
            target_variable,
            target_line
        )

        if query["status"] != "resolved":

            return query

        resolved_line = query["target_line"]

        if direction == "backward":

            result = self.backward_slice(
                line=resolved_line,
                variable=target_variable
            )

        else:

            result = self.forward_slice(
                line=resolved_line,
                variable=target_variable
            )

        result["status"] = "success"

        result["target_variable"] = target_variable

        result["target_line"] = resolved_line

        return result

    # --------------------------------------------------
    # ANALYSIS SUMMARY
    # --------------------------------------------------

    def analyze(self):

        graph = self.get_dependency_graph()

        available_targets = self.discover_targets()

        return {
            "dependency_graph": graph,

            "available_targets": available_targets,

            "statistics": {
                "total_definitions": len(self.definitions),

                "total_dependencies": graph["total_edges"],

                "total_mutated_objects": len(
                    self.mutation_lines
                ),

                "total_slicing_targets": len(
                    available_targets
                )
            }
        }
