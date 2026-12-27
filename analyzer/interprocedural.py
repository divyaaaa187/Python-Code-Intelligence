import ast


class InterproceduralAnalyzer:
    """Version-aware, static interprocedural dependency analysis."""

    def __init__(self, data_flow_results):
        self.data = data_flow_results or {}
        self.function_definitions = self.data.get("function_definitions", {})
        self.function_calls = self.data.get("function_calls", [])
        self.function_returns = self.data.get("function_returns", [])
        self.assignments = self.data.get("assignments", [])
        self.version_history = self.data.get("variable_version_history", [])

        self.call_graph = {}
        self.call_edges = []
        self.interprocedural_dependencies = []
        self.variable_dependency_chains = []

        self._assignment_by_version = {}
        self._history_by_version = {}
        self._returns_by_scope = {}
        self._build_indexes()

    @staticmethod
    def _key(scope, version_id):
        return (scope, version_id) if scope and version_id else None

    @staticmethod
    def _unique(values):
        result, seen = [], set()
        for value in values:
            if value not in seen:
                seen.add(value)
                result.append(value)
        return result

    def _build_indexes(self):
        for assignment in self.assignments:
            for info in assignment.get("target_versions", {}).values():
                key = self._key(
                    info.get("scope", assignment.get("scope")),
                    info.get("version_id")
                )
                if key:
                    self._assignment_by_version[key] = assignment

        for info in self.version_history:
            key = self._key(info.get("scope"), info.get("version_id"))
            if key:
                self._history_by_version[key] = info

        for info in self.function_returns:
            self._returns_by_scope.setdefault(info.get("scope"), []).append(info)

      # ---------------- CALL GRAPH ----------------

    def build_call_graph(self):
       self.call_graph = {}
       self.call_edges = []

    # Deduplicate aliases using qualified scopes.
       definitions = {}

       for info in self.function_definitions.values():
        scope = info.get("scope")

        if scope:
            definitions[scope] = info

    # Count functions sharing the same short name.
       name_counts = {}

       for info in definitions.values():
        name = info["function_name"]
        name_counts[name] = name_counts.get(name, 0) + 1

    # Generate readable graph node names.
       display_names = {}

       for scope, info in definitions.items():
        name = info["function_name"]

        if name_counts[name] == 1:
            display_names[scope] = name
        else:
            display_names[scope] = scope

    # Initialize all function nodes.
       for scope in definitions:
        display_name = display_names[scope]
        self.call_graph.setdefault(display_name, [])

       for call in self.function_calls:
        caller_scope = call.get("caller_scope")
        callee_scope = call.get("callee_scope")
        function_name = call.get("function")

        if not callee_scope:
            continue

        caller_name = (
            "MAIN"
            if caller_scope == "module"
            else display_names.get(
                caller_scope,
                caller_scope.split(".")[-1]
            )
        )

        callee_name = display_names.get(
            callee_scope,
            function_name
        )

        self.call_graph.setdefault(caller_name, [])

        if callee_name not in self.call_graph[caller_name]:
            self.call_graph[caller_name].append(callee_name)

        self.call_edges.append({
            "caller": caller_name,
            "callee": function_name,
            "caller_scope": caller_scope,
            "callee_scope": callee_scope,
            "call_id": call.get("call_id"),
            "line": call.get("line")
        })

       return self.call_graph

     # ---------------- LOOKUPS ----------------

    def get_assignment(self, variable, scope):
        for assignment in reversed(self.assignments):
            if assignment.get("scope") == scope and variable in assignment.get("targets", []):
                return assignment
        return None

    def _find_call_for_assignment(self, assignment):
        if not assignment:
            return None
        try:
            node = ast.parse(assignment.get("value", ""), mode="eval").body
        except (SyntaxError, TypeError):
            return None
        if not isinstance(node, ast.Call):
            return None

        if isinstance(node.func, ast.Name):
            name = node.func.id
        elif isinstance(node.func, ast.Attribute):
            name = node.func.attr
        else:
            return None

        candidates = [
            call for call in self.function_calls
            if call.get("function","").split(".")[-1] == name
            and call.get("caller_scope") == assignment.get("scope")
        ]
        same_line = [
            call for call in candidates
            if call.get("line") == assignment.get("line")
        ]
        if same_line:
            return same_line[0]
        if len(candidates) == 1:
            return candidates[0]

        arguments = [ast.unparse(arg) for arg in node.args]
        for call in candidates:
            if call.get("arguments", []) == arguments:
                return call
        return None

    def _details_for_version(self, scope, version_id):
        key = self._key(scope, version_id)
        assignment = self._assignment_by_version.get(key)
        if assignment:
            for info in assignment.get("target_versions", {}).values():
                if info.get("version_id") == version_id:
                    return info.get("dependency_details", [])
        history = self._history_by_version.get(key)
        return history.get("dependency_details", []) if history else []

    # ---------------- VERSION TRACING ----------------

    @staticmethod
    def _binding_scope(detail, fallback=None):
        return detail.get("binding_scope") or detail.get("scope") or fallback

    def _trace_argument(self, detail, visited):
        """Trace an actual argument, preserving a named input at the call boundary."""
        variable = detail.get("variable")
        scope = self._binding_scope(detail)
        version_id = detail.get("version_id")
        if not variable:
            return []

        key = self._key(scope, version_id)
        assignment = self._assignment_by_version.get(key)
        if assignment:
            details = self._details_for_version(scope, version_id)
            if not details:
                # This is a caller-side input/constant. Retain its name as
                # the value supplied to the callee.
                return [variable]
        return self._trace_detail(detail, None, visited)

    def _trace_detail(self, detail, call_context=None, visited=None):
        visited = set() if visited is None else visited
        variable = detail.get("variable")
        scope = self._binding_scope(detail)
        version_id = detail.get("version_id")
        if not variable:
            return []
        if version_id and scope:
            return self._trace_version(scope, version_id, call_context, visited)
        return [variable]

    def _trace_version(self, scope, version_id, call_context, visited):
        key = (scope, version_id)

        if key in visited:
            return []

        visited = set(visited)
        visited.add(key)

        history = self._history_by_version.get(key)

        # ------------------------------------------------
        # 1. Resolve function parameters through call context
        # ------------------------------------------------

        if history and history.get("source") == "parameter":
            parameter = history.get("variable")

            if call_context:
                arg_details = call_context.get(
                    "argument_details", {}
                ).get(parameter, [])

                if arg_details:
                    result = []

                    for detail in arg_details:
                        result.extend(
                            self._trace_argument(detail, visited)
                        )

                    return self._unique(result)

                arg_name = call_context.get(
                    "parameter_bindings", {}
                ).get(parameter)

                if arg_name:
                    return [arg_name]

            return [parameter]

        # ------------------------------------------------
        # 2. Check whether this version came from a
        #    function call.
        # ------------------------------------------------

        assignment = self._assignment_by_version.get(key)

        if assignment:
            call = self._find_call_for_assignment(assignment)

            if call:
                return self.trace_function_call(call, visited)

        # ------------------------------------------------
        # 3. Trace ordinary variable dependencies
        # ------------------------------------------------

        details = self._details_for_version(scope, version_id)

        if not details:
            # Preserve a variable as an original input when
            # another variable depends on it.
            if history:
                return [history.get("variable", version_id)]

            return [version_id.rsplit("@", 1)[0]]

        result = []

        for detail in details:
            result.extend(
                self._trace_detail(detail, call_context, visited)
            )

        return self._unique(result)

        # ---------------- FUNCTION RETURNS ----------------

    def trace_return_dependencies(self, variable, scope,
                                  parameter_bindings=None, visited=None):
        """Compatibility helper for older name-based callers."""
        parameter_bindings = parameter_bindings or {}

        assignment = self.get_assignment(variable, scope)

        if not assignment:
            return [parameter_bindings.get(variable, variable)]

        result = []

        for detail in assignment.get("dependency_details", []):
            result.extend(
                self._trace_detail(detail, None, visited)
            )

        if result:
            return self._unique(result)

        return list(assignment.get("dependencies", []))

    def trace_function_call(self, call, visited=None):
        """
        Trace dependencies across a function call while preventing
        infinite recursion through recursive and mutually recursive calls.
        """
        if not call or not call.get("resolved"):
            return []

        visited = set() if visited is None else set(visited)

        # Identify this particular call site.
        call_marker = (
            "call",
            call.get("call_id")
            or (
                call.get("caller_scope"),
                call.get("callee_scope"),
                call.get("line"),
                call.get("function")
            )
        )

        # Stop if this call site has already been visited
        # along the current dependency-tracing path.
        if call_marker in visited:
            return []

        visited.add(call_marker)

        result = []

        for return_info in self._returns_by_scope.get(
            call.get("callee_scope"), []
        ):
            details = return_info.get("dependency_details", [])

            if details:
                for detail in details:
                    result.extend(
                        self._trace_detail(detail, call, visited)
                    )

            else:
                for dependency in return_info.get("dependencies", []):
                    result.extend(
                        self.trace_return_dependencies(
                            dependency,
                            call.get("callee_scope"),
                            call.get("parameter_bindings", {}),
                            visited
                        )
                    )

        return self._unique(result)

    # ---------------- ASSIGNMENT CHAINS ----------------

    def _trace_assignment(self, assignment):
        call = self._find_call_for_assignment(assignment)
        if call:
            return self.trace_function_call(call)

        result = []
        # Use version metadata so older assignments do not accidentally
        # inherit dependencies from a later assignment to the same name.
        for info in assignment.get("target_versions", {}).values():
            details = info.get("dependency_details", [])
            if details:
                for detail in details:
                    result.extend(self._trace_detail(detail, None, set()))
                return self._unique(result)
        return self._unique(assignment.get("dependencies", []))

    def trace_variable(self, variable, scope, visited=None):
        assignment = self.get_assignment(variable, scope)
        if not assignment:
            return [variable]
        traced = self._trace_assignment(assignment)
        return self._unique(traced) if traced else [variable]

    # ---------------- PUBLIC ANALYSIS ----------------

    def analyze_dependencies(self):
        self.interprocedural_dependencies = []
        for call in self.function_calls:
            if not call.get("resolved"):
                continue
            self.interprocedural_dependencies.append({
                "function": call.get("function"),
                "caller_scope": call.get("caller_scope"),
                "callee_scope": call.get("callee_scope"),
                "call_id": call.get("call_id"),
                "line": call.get("line"),
                "parameter_bindings": call.get("parameter_bindings", {}),
                "argument_details": call.get("argument_details", {}),
                "return_dependencies": self.trace_function_call(call)
            })
        return self.interprocedural_dependencies

    def analyze_variable_chains(self):
        self.variable_dependency_chains = []
        for assignment in self.assignments:
            for target in assignment.get("targets", []):
                info = assignment.get("target_versions", {}).get(target, {})
                self.variable_dependency_chains.append({
                    "variable": target,
                    "scope": assignment.get("scope"),
                    "version": info.get("version"),
                    "version_id": info.get("version_id"),
                    "direct_dependencies": assignment.get("dependencies", []),
                    "complete_dependencies": self._trace_assignment(assignment)
                })
        return self.variable_dependency_chains

    def analyze(self):
        self.build_call_graph()
        self.analyze_dependencies()
        self.analyze_variable_chains()
        return {
            "call_graph": self.call_graph,
            "call_edges": self.call_edges,
            "interprocedural_dependencies": self.interprocedural_dependencies,
            "variable_dependency_chains": self.variable_dependency_chains
        }
