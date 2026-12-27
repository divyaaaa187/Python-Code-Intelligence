import ast
import builtins


# ============================================================
# D*CODE DATA FLOW ANALYZER
# Version-aware, scope-aware, branch-aware and loop-aware
# Static analysis only: this does not execute the user's program.
# ============================================================


class DependencyVisitor(ast.NodeVisitor):
    """Collect variable and object-attribute dependencies."""

    def __init__(self, analyzer):
        self.analyzer = analyzer
        self.dependencies = {}

    def add_dependency(self, variable, node=None):
        binding_scope, resolution = (
            self.analyzer.resolve_read_scope(variable)
        )
        version_info = self.analyzer.get_version_info(
            variable, binding_scope
        )

        key = (
            "variable",
            variable,
            binding_scope,
            version_info["version_id"]
        )

        self.dependencies[key] = {
            "variable": variable,
            "kind": "variable",
            "binding_scope": binding_scope,
            "resolution": resolution,
            "version": version_info["version"],
            "version_id": version_info["version_id"],
            "line": getattr(node, "lineno", None),
            "col_offset": getattr(node, "col_offset", None),
        }

    def add_attribute_dependency(self, node):
        expression = ast.unparse(node)

        version_info = self.analyzer.get_attribute_version_info(
            expression,
            self.analyzer.current_scope
        )

        key = (
            "attribute",
            expression,
            getattr(node, "lineno", None),
            getattr(node, "col_offset", None)
        )

        self.dependencies[key] = {
            "variable": expression,
            "kind": "attribute",
            "attribute": node.attr,
            "object_expression": ast.unparse(node.value),
            "binding_scope": self.analyzer.current_scope,
            "resolution": "Attribute Access",
            "version": version_info["version"],
            "version_id": version_info["version_id"],
            "line": getattr(node, "lineno", None),
            "col_offset": getattr(node, "col_offset", None),
        }

    def visit_Attribute(self, node):
        if isinstance(node.ctx, ast.Load):
            self.add_attribute_dependency(node)

        self.visit(node.value)

    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Load):
            self.add_dependency(node.id, node)

    def visit_Lambda(self, node):
        for default in node.args.defaults:
            self.visit(default)

        for default in node.args.kw_defaults:
            if default is not None:
                self.visit(default)

    def _visit_comprehension(self, node, result_nodes):
        if not node.generators:
            return

        self.visit(node.generators[0].iter)

        local_names = set()

        for index, generator in enumerate(node.generators):
            if index > 0:
                self.visit(generator.iter)

            local_names.update(
                self.analyzer.get_targets(generator.target)
            )

            for condition in generator.ifs:
                self.visit(condition)

        for result in result_nodes:
            visitor = DependencyVisitor(self.analyzer)
            visitor.visit(result)

            for key, detail in visitor.dependencies.items():
                if (
                    detail["kind"] == "attribute"
                    or detail["variable"] not in local_names
                ):
                    self.dependencies[key] = detail

    def visit_ListComp(self, node):
        self._visit_comprehension(node, [node.elt])

    def visit_SetComp(self, node):
        self._visit_comprehension(node, [node.elt])

    def visit_GeneratorExp(self, node):
        self._visit_comprehension(node, [node.elt])

    def visit_DictComp(self, node):
        self._visit_comprehension(node, [node.key, node.value])


class ScopeDeclarationCollector(ast.NodeVisitor):
    """Collect global/nonlocal declarations without entering nested scopes."""

    def __init__(self):
        self.globals = set()
        self.nonlocals = set()

    def visit_Global(self, node):
        self.globals.update(node.names)

    def visit_Nonlocal(self, node):
        self.nonlocals.update(node.names)

    def visit_FunctionDef(self, node):
        pass

    def visit_AsyncFunctionDef(self, node):
        pass

    def visit_ClassDef(self, node):
        pass

    def visit_Lambda(self, node):
        pass


class LocalBindingCollector(ast.NodeVisitor):
    """Find names bound in one scope, excluding nested scopes/comprehensions."""

    def __init__(self):
        self.variables = set()

    def visit_Name(self, node):
        if isinstance(node.ctx, (ast.Store, ast.Param)):
            self.variables.add(node.id)

    def visit_FunctionDef(self, node):
        self.variables.add(node.name)

    def visit_AsyncFunctionDef(self, node):
        self.variables.add(node.name)

    def visit_ClassDef(self, node):
        self.variables.add(node.name)

    def visit_Lambda(self, node):
        pass

    def visit_ListComp(self, node):
        pass

    def visit_SetComp(self, node):
        pass

    def visit_DictComp(self, node):
        pass

    def visit_GeneratorExp(self, node):
        pass

    def visit_Import(self, node):
        for alias in node.names:
            self.variables.add(alias.asname or alias.name.split(".")[0])

    def visit_ImportFrom(self, node):
        for alias in node.names:
            if alias.name != "*":
                self.variables.add(alias.asname or alias.name)

    def visit_ExceptHandler(self, node):
        if node.name:
            self.variables.add(node.name)
        for statement in node.body:
            self.visit(statement)


class DataFlowAnalyzer(ast.NodeVisitor):
    """
    Tracks variable versions and dependencies.

    A version identity is the pair (scope, version_id), because names such
    as value@1 can occur independently in different scopes.
    """

    BUILTINS = set(dir(builtins))

    def __init__(self):
        self.scope_stack = ["module"]
        self.scope_variables = {
            "module": {"parameters": [], "variables": []}
        }
        self.scope_kinds = {"module": "module"}
        self.scope_parents = {"module": None}
        self.scope_declarations = {
            "module": {"global": set(), "nonlocal": set()}
        }

        self.assignments = []
        self.variable_reads = []
        self.variable_writes = []
        self.dependencies = []
        self.attribute_reads = []
        self.attribute_writes = []
        self.function_parameters = {}
        self.variable_resolutions = []
        self.function_definitions = {}
        self._function_definitions_by_scope = {}
        self._function_scopes_by_name = {}
        self.function_returns = []
        self.function_calls = []
        self.comprehension_count = 0

        self.variable_version_counters = {}
        self.current_variable_versions = {}
        self.variable_version_history = []
        self.attribute_version_counters = {}
        self.current_attribute_versions = {}
        self.attribute_version_history = []

        self.branch_records = []
        self.loop_records = []
        self.undefined_variables = []
        self._branch_depth = 0
        self._loop_depth = 0

    @property
    def current_scope(self):
        return self.scope_stack[-1]

    # --------------------------------------------------------
    # VERSION MANAGEMENT
    # --------------------------------------------------------

    def create_variable_version(
        self, variable, scope, source="assignment", expression=None,
        dependencies=None, dependency_details=None, line=None
    ):
        if scope is None:
            return None

        key = (scope, variable)
        version = self.variable_version_counters.get(key, 0) + 1
        self.variable_version_counters[key] = version

        info = {
            "variable": variable,
            "scope": scope,
            "version": version,
            "version_id": f"{variable}@{version}",
            "source": source,
            "expression": expression,
            "dependencies": list(dependencies or []),
            "dependency_details": list(dependency_details or []),
            "line": line,
        }
        self.current_variable_versions[key] = info
        self.variable_version_history.append(info)
        return info

    def get_version_info(self, variable, scope):
        if scope is None:
            return {"version": None, "version_id": None}
        info = self.current_variable_versions.get((scope, variable))
        if info is None:
            return {"version": None, "version_id": None}
        return {"version": info["version"], "version_id": info["version_id"]}

    def create_target_versions(
        self, targets, target_scopes, expression, source="assignment",
        dependency_details=None, line=None
    ):
        result = {}
        details = dependency_details or []
        names = sorted({item["variable"] for item in details})
        for variable in targets:
            result[variable] = self.create_variable_version(
                variable,
                target_scopes.get(variable),
                source=source,
                expression=expression,
                dependencies=names,
                dependency_details=details,
                line=line,
            )
        return result

    def _snapshot_versions(self):
        return dict(self.current_variable_versions)

    def _restore_versions(self, snapshot):
        self.current_variable_versions = dict(snapshot)

    def _merge_branch_versions(self, before, branch_snapshots, line):
        """
        Create conservative phi-like versions when branches produce different
        versions of a variable. This is a static merge, not runtime SSA.
        """
        all_keys = set(before)
        for snapshot in branch_snapshots:
            all_keys.update(snapshot)

        for key in all_keys:
            variable_scope, variable = key
            versions = [snap.get(key) for snap in branch_snapshots]
            distinct = {
                item["version_id"] if item else None
                for item in versions
            }
            if len(distinct) <= 1:
                chosen = versions[-1] if versions else before.get(key)
                if chosen is not None:
                    self.current_variable_versions[key] = chosen
                continue

            details = []
            for item in versions:
                if item:
                    details.append({
                        "variable": variable,
                        "binding_scope": variable_scope,
                        "resolution": "Branch Merge",
                        "version": item["version"],
                        "version_id": item["version_id"],
                    })

            self.create_variable_version(
                variable,
                variable_scope,
                source="branch_merge",
                expression="if/else merge",
                dependencies=[variable],
                dependency_details=details,
                line=line,
            )

    def _merge_loop_versions(self, before, loop_snapshots, line):
        """
        Create loop-carried versions when a variable may have
        different values before and after loop execution.

        This is separate from conditional branch merging.
        """

        all_keys = set(before)

        for snapshot in loop_snapshots:
            all_keys.update(snapshot)

        for key in all_keys:

            variable_scope, variable = key

            versions = [
                snapshot.get(key)
                for snapshot in loop_snapshots
            ]

            distinct = {
                item["version_id"] if item else None
                for item in versions
            }

            if len(distinct) <= 1:

                chosen = versions[-1] if versions else before.get(key)

                if chosen is not None:
                    self.current_variable_versions[key] = chosen

                continue

            details = []

            for item in versions:

                if item:

                    details.append({
                        "variable": variable,
                        "binding_scope": variable_scope,
                        "resolution": "Loop Merge",
                        "version": item["version"],
                        "version_id": item["version_id"],
                    })

            self.create_variable_version(
                variable,
                variable_scope,
                source="loop_merge",
                expression="loop-carried merge",
                dependencies=[variable],
                dependency_details=details,
                line=line,
            )

    def create_attribute_version(
        self,
        attribute,
        scope,
        source="assignment",
        expression=None,
        dependency_details=None,
        line=None,
    ):
        """Create a new version of an object attribute."""

        if scope is None:
          return None

        key = (scope, attribute)

        version = self.attribute_version_counters.get(key, 0) + 1
        self.attribute_version_counters[key] = version

        parts = attribute.rsplit(".", 1)

        object_expression = parts[0] if len(parts) == 2 else None
        attribute_name = parts[-1]

        info = {
            "attribute": attribute_name,
            "expression": attribute,
            "object_expression": object_expression,
            "scope": scope,
            "version": version,
            "version_id": f"{attribute}@{version}",
            "source": source,
            "value": expression,
            "dependency_details": list(dependency_details or []),
            "line": line,
        }

        self.current_attribute_versions[key] = info
        self.attribute_version_history.append(info)

        return info


    def get_attribute_version_info(self, attribute, scope):
        """Get the currently active version of an attribute."""

        if scope is None:
            return {
                "version": None,
                "version_id": None,
            }

        info = self.current_attribute_versions.get((scope, attribute))

        if info is None:
            return {
                "version": None,
                "version_id": None,
            }

        return {
            "version": info["version"],
            "version_id": info["version_id"],
        }

    # --------------------------------------------------------
    # SCOPE MANAGEMENT
    # --------------------------------------------------------

    def create_scope(self, name, kind):
        parent = self.current_scope
        scope = f"{parent}.{name}"
        self.scope_stack.append(scope)
        self.scope_variables[scope] = {"parameters": [], "variables": []}
        self.scope_kinds[scope] = kind
        self.scope_parents[scope] = parent
        self.scope_declarations[scope] = {"global": set(), "nonlocal": set()}
        return scope

    def exit_scope(self):
        if len(self.scope_stack) > 1:
            self.scope_stack.pop()

    def register_variable(self, variable, scope=None):
        scope = scope or self.current_scope
        if scope not in self.scope_variables:
            return
        variables = self.scope_variables[scope]["variables"]
        if variable not in variables:
            variables.append(variable)

    def register_parameter(self, parameter):
        data = self.scope_variables[self.current_scope]
        if parameter not in data["parameters"]:
            data["parameters"].append(parameter)
        self.register_variable(parameter)
        key = (self.current_scope, parameter)
        if key not in self.current_variable_versions:
            self.create_variable_version(
                parameter, self.current_scope,
                source="parameter", expression=parameter
            )

    def collect_declarations(self, statements):
        collector = ScopeDeclarationCollector()
        for statement in statements:
            collector.visit(statement)
        self.scope_declarations[self.current_scope] = {
            "global": collector.globals,
            "nonlocal": collector.nonlocals,
        }

    def precollect_bindings(self, statements, scope):
        collector = LocalBindingCollector()
        for statement in statements:
            collector.visit(statement)

        declarations = self.scope_declarations.get(
            scope, {"global": set(), "nonlocal": set()}
        )
        for variable in collector.variables:
            if variable not in declarations["global"] | declarations["nonlocal"]:
                self.register_variable(variable, scope)

    def resolve_variable_scope(self, variable):
        current = self.current_scope
        declarations = self.scope_declarations.get(
            current, {"global": set(), "nonlocal": set()}
        )

        if variable in declarations["global"]:
            return "module"

        if variable in declarations["nonlocal"]:
            parent = self.scope_parents.get(current)
            while parent is not None:
                if (
                    self.scope_kinds.get(parent) == "function"
                    and variable in self.scope_variables[parent]["variables"]
                ):
                    return parent
                parent = self.scope_parents.get(parent)
            return None

        return current

    def resolve_read_scope(self, variable):
        current = self.current_scope
        declarations = self.scope_declarations.get(
            current, {"global": set(), "nonlocal": set()}
        )

        if variable in declarations["global"]:
            if variable in self.scope_variables["module"]["variables"]:
                return "module", "Global Declaration"
            return None, "Unresolved Global"

        if variable in declarations["nonlocal"]:
            parent = self.scope_parents.get(current)
            while parent is not None:
                if (
                    self.scope_kinds.get(parent) == "function"
                    and variable in self.scope_variables[parent]["variables"]
                ):
                    return parent, "Nonlocal Declaration"
                parent = self.scope_parents.get(parent)
            return None, "Unresolved Nonlocal"

        scope = current
        first_scope = True
        while scope is not None:
            kind = self.scope_kinds.get(scope)

            # Python methods do not lexically close over class attributes.
            if kind == "class" and not first_scope:
                scope = self.scope_parents.get(scope)
                continue

            if variable in self.scope_variables[scope]["variables"]:
                if scope == current:
                    return scope, "Local"
                if kind == "comprehension":
                    return scope, "Enclosing Comprehension"
                if kind == "function":
                    return scope, "Enclosing Function"
                if kind == "class":
                    return scope, "Class Scope"
                if kind == "module":
                    return scope, "Module Scope"
                return scope, "Enclosing Scope"

            first_scope = False
            scope = self.scope_parents.get(scope)

        if variable in self.BUILTINS:
            return None, "Builtin"
        return None, "Unresolved"

    # --------------------------------------------------------
    # EXPRESSION HELPERS
    # --------------------------------------------------------

    def get_dependency_details(self, node):
        if node is None:
            return []
        visitor = DependencyVisitor(self)
        visitor.visit(node)
        return list(visitor.dependencies.values())

    def get_dependencies(self, node):
        return sorted({
            item["variable"] for item in self.get_dependency_details(node)
        })

    def get_targets(self, target):
        if isinstance(target, ast.Name):
            return [target.id]
        if isinstance(target, (ast.Tuple, ast.List)):
            result = []
            for element in target.elts:
                result.extend(self.get_targets(element))
            return result
        return []

    def get_attribute_targets(self, target):
        """Extract object attributes being assigned."""

        result = []

        if isinstance(target, ast.Attribute):
            result.append({
                "expression": ast.unparse(target),
                "object_expression": ast.unparse(target.value),
                "attribute": target.attr,
                "line": getattr(target, "lineno", None),
                "col_offset": getattr(target, "col_offset", None),
            })

        elif isinstance(target, (ast.Tuple, ast.List)):
            for element in target.elts:
                result.extend(
                    self.get_attribute_targets(element)
                )

        return result

    def _record_read(self, variable, node=None):
        binding_scope, resolution = self.resolve_read_scope(variable)
        version = self.get_version_info(variable, binding_scope)
        record = {
            "variable": variable,
            "scope": self.current_scope,
            "binding_scope": binding_scope,
            "resolution": resolution,
            "version": version["version"],
            "version_id": version["version_id"],
            "line": getattr(node, "lineno", None),
            "col_offset": getattr(node, "col_offset", None),
        }
        self.variable_reads.append(record)
        self.variable_resolutions.append({
            "variable": variable,
            "access_scope": self.current_scope,
            "binding_scope": binding_scope,
            "resolution": resolution,
            "version": version["version"],
            "version_id": version["version_id"],
            "line": getattr(node, "lineno", None),
        })

        if resolution.startswith("Unresolved"):
            self.undefined_variables.append({
                "variable": variable,
                "scope": self.current_scope,
                "line": getattr(node, "lineno", None),
                "col_offset": getattr(node, "col_offset", None),
                "reason": resolution,
            })

    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Load):
            self._record_read(node.id, node)
        elif isinstance(node.ctx, ast.Store):
            scope = self.resolve_variable_scope(node.id)
            self.register_variable(node.id, scope)
            self.variable_writes.append({
                "variable": node.id,
                "scope": scope,
                "line": getattr(node, "lineno", None),
                "version": None,
                "version_id": None,
            })

    def visit_Attribute(self, node):
        """Track object attribute reads."""

        if isinstance(node.ctx, ast.Load):
            self.attribute_reads.append({
                "expression": ast.unparse(node),
                "object_expression": ast.unparse(node.value),
                "attribute": node.attr,
                "scope": self.current_scope,
                "line": getattr(node, "lineno", None),
                "col_offset": getattr(node, "col_offset", None),
            })

        # Visit the object expression so that variables used
        # to access the attribute are still tracked.
        self.visit(node.value)

    # --------------------------------------------------------
    # ASSIGNMENTS
    # --------------------------------------------------------

    def _record_assignment(
       self, node, targets, value_node, source="assignment",
       operation=None, augmented=False
    ):
        # Collect dependencies from the right-hand side.
        details = self.get_dependency_details(value_node)

        attribute_targets = []
        for target in getattr(node, "targets", []):
            attribute_targets.extend(self.get_attribute_targets(target))

        if hasattr(node, "target"):
            attribute_targets.extend(
                self.get_attribute_targets(node.target)
            )

        # Remove duplicate attribute targets.
        unique_attributes = {
            attribute["expression"]: attribute
            for attribute in attribute_targets
        }
        attribute_targets = list(unique_attributes.values())

        target_scopes = {
            name: self.resolve_variable_scope(name)
            for name in targets
        }
        expression = ast.unparse(node)

        # Visit RHS before creating the new target versions.
        if value_node is not None:
            self.visit(value_node)

        # Create attribute versions and connect them to write records.
        attribute_versions = {}
        for attribute in attribute_targets:
            attribute_expression = attribute["expression"]
            version = self.create_attribute_version(
                attribute=attribute_expression,
                scope=self.current_scope,
                source=source,
                expression=(
                    ast.unparse(value_node)
                    if value_node is not None else None
                ),
                dependency_details=details,
                line=getattr(node, "lineno", None),
            )

            attribute_versions[attribute_expression] = version
            self.attribute_writes.append({
                **attribute,
                "scope": self.current_scope,
                "operation": operation or "assignment",
                "version": version["version"] if version else None,
                "version_id": version["version_id"] if version else None,
            })

        dependencies = sorted({item["variable"] for item in details})

        # Create normal variable versions.
        versions = self.create_target_versions(
            targets,
            target_scopes,
            expression,
            source=source,
            dependency_details=details,
            line=getattr(node, "lineno", None),
        )

        record = {
            "targets": targets,
            "attribute_targets": attribute_targets,
            "attribute_versions": attribute_versions,
            "value": (
                ast.unparse(value_node)
                if value_node is not None else None
            ),
            "dependencies": dependencies,
            "dependency_details": details,
            "scope": self.current_scope,
            "target_scopes": target_scopes,
            "target_versions": versions,
            "line": getattr(node, "lineno", None),
            "col_offset": getattr(node, "col_offset", None),
            "augmented": augmented,
            "expression": expression,
        }

        if operation is not None:
            record["operation"] = operation

        self.assignments.append(record)
        self.dependencies.append({
            "targets": targets,
            "dependencies": dependencies,
            "dependency_details": details,
            "scope": self.current_scope,
            "target_versions": versions,
            "line": getattr(node, "lineno", None),
        })

        # Visit assignment targets.
        for target in getattr(node, "targets", []):
            self.visit(target)

        if hasattr(node, "target"):
            self.visit(node.target)

        # --------------------------------------------------------
    # AUGMENTED ASSIGNMENTS
    # --------------------------------------------------------

    def visit_AugAssign(self, node):
        """
        Track augmented assignments such as:
            total += amount
            account.balance += amount

        An augmented assignment reads the previous value
        and then creates a new version.
        """

        targets = self.get_targets(node.target)
        attribute_targets = self.get_attribute_targets(node.target)

        # Collect dependencies from the RHS.
        details = self.get_dependency_details(node.value)

        # ----------------------------------------------------
        # 1. Capture previous variable versions
        # ----------------------------------------------------

        for variable in targets:
            binding_scope, resolution = self.resolve_read_scope(variable)

            old = self.get_version_info(
                variable,
                binding_scope
            )

            details.append({
                "variable": variable,
                "kind": "variable",
                "binding_scope": binding_scope,
                "resolution": resolution,
                "version": old["version"],
                "version_id": old["version_id"],
                "line": node.lineno,
            })

        # ----------------------------------------------------
        # 2. Capture previous attribute versions
        # ----------------------------------------------------

        for attribute in attribute_targets:
            attribute_expression = attribute["expression"]

            old = self.get_attribute_version_info(
                attribute_expression,
                self.current_scope
            )

            details.append({
                "variable": attribute_expression,
                "kind": "attribute",
                "attribute": attribute["attribute"],
                "object_expression": attribute["object_expression"],
                "binding_scope": self.current_scope,
                "resolution": "Attribute Access",
                "version": old["version"],
                "version_id": old["version_id"],
                "line": node.lineno,
            })

            self.attribute_reads.append({
                **attribute,
                "scope": self.current_scope,
                "version": old["version"],
                "version_id": old["version_id"],
                "line": node.lineno,
                "col_offset": getattr(node, "col_offset", None),
                "augmented": True,
            })

        # ----------------------------------------------------
        # 3. Remove duplicate dependencies
        # ----------------------------------------------------

        unique = {}

        for item in details:
            key = (
                item["variable"],
                item.get("binding_scope"),
                item.get("version_id"),
            )
            unique[key] = item

        details = list(unique.values())

        dependencies = sorted({
            item["variable"] for item in details
        })

        # ----------------------------------------------------
        # 4. Resolve target scopes
        # ----------------------------------------------------

        target_scopes = {
            name: self.resolve_variable_scope(name)
            for name in targets
        }

        expression = ast.unparse(node)

        # Visit RHS before creating new versions.
        self.visit(node.value)

        # ----------------------------------------------------
        # 5. Create new attribute versions
        # ----------------------------------------------------

        attribute_versions = {}

        for attribute in attribute_targets:
            attribute_expression = attribute["expression"]

            version = self.create_attribute_version(
                attribute=attribute_expression,
                scope=self.current_scope,
                source="augmented_assignment",
                expression=expression,
                dependency_details=details,
                line=node.lineno,
            )

            attribute_versions[attribute_expression] = version

            self.attribute_writes.append({
                **attribute,
                "scope": self.current_scope,
                "operation": "augmented_assignment",
                "version": version["version"] if version else None,
                "version_id": version["version_id"] if version else None,
            })

        # ----------------------------------------------------
        # 6. Create new variable versions
        # ----------------------------------------------------

        versions = self.create_target_versions(
            targets,
            target_scopes,
            expression,
            source="augmented_assignment",
            dependency_details=details,
            line=node.lineno,
        )

        # ----------------------------------------------------
        # 7. Record assignment
        # ----------------------------------------------------

        record = {
            "targets": targets,
            "attribute_targets": attribute_targets,
            "value": ast.unparse(node.value),
            "dependencies": dependencies,
            "dependency_details": details,
            "scope": self.current_scope,
            "target_scopes": target_scopes,
            "target_versions": versions,
            "attribute_versions": attribute_versions,
            "operation": type(node.op).__name__,
            "augmented": True,
            "expression": expression,
            "line": node.lineno,
            "col_offset": node.col_offset,
        }

        self.assignments.append(record)

        self.dependencies.append({
            "targets": targets,
            "dependencies": dependencies,
            "dependency_details": details,
            "scope": self.current_scope,
            "target_versions": versions,
            "line": node.lineno,
        })

        # Visit target after capturing its previous value.
        self.visit(node.target)

        # --------------------------------------------------------
    # ASSIGNMENT VISITORS
    # --------------------------------------------------------

    def visit_Assign(self, node):
        """Handle regular assignments."""

        targets = []

        for target in node.targets:
            targets.extend(self.get_targets(target))

        self._record_assignment(
            node=node,
            targets=targets,
            value_node=node.value,
            source="assignment",
        )

    def visit_AnnAssign(self, node):
        """Handle annotated assignments."""

        targets = self.get_targets(node.target)

        self._record_assignment(
            node=node,
            targets=targets,
            value_node=node.value,
            source="annotated_assignment",
        )
    # --------------------------------------------------------
    # BRANCHES
    # --------------------------------------------------------

    def visit_If(self, node):
        condition_details = self.get_dependency_details(node.test)
        self.visit(node.test)

        before = self._snapshot_versions()

        self._branch_depth += 1
        for statement in node.body:
            self.visit(statement)
        body_versions = self._snapshot_versions()

        self._restore_versions(before)
        for statement in node.orelse:
            self.visit(statement)
        else_versions = self._snapshot_versions()
        self._branch_depth -= 1

        self._merge_branch_versions(
            before,
            [before, body_versions, else_versions],
            node.lineno
        )

        self.branch_records.append({
            "type": "if",
            "line": node.lineno,
            "condition": ast.unparse(node.test),
            "condition_dependencies": condition_details,
            "has_else": bool(node.orelse),
            "scope": self.current_scope,
        })

     # --------------------------------------------------------
    # LOOPS
    # --------------------------------------------------------

    def _visit_for_loop(self, node, is_async=False):
        iterable_details = self.get_dependency_details(node.iter)
        self.visit(node.iter)

        targets = self.get_targets(node.target)
        target_scopes = {
            name: self.resolve_variable_scope(name) for name in targets
        }
        target_versions = self.create_target_versions(
            targets,
            target_scopes,
            ast.unparse(node.target),
            source="loop_target",
            dependency_details=iterable_details,
            line=node.lineno,
        )

        for variable in targets:
            version = target_versions.get(variable)
            self.register_variable(variable, target_scopes.get(variable))
            self.variable_writes.append({
                "variable": variable,
                "scope": target_scopes.get(variable),
                "version": version["version"] if version else None,
                "version_id": version["version_id"] if version else None,
                "line": node.lineno,
                "source": "loop_target",
            })

        before = self._snapshot_versions()
        self._loop_depth += 1
        for statement in node.body:
            self.visit(statement)
        body_versions = self._snapshot_versions()
        self._restore_versions(before)

        for statement in node.orelse:
            self.visit(statement)
        else_versions = self._snapshot_versions()
        self._loop_depth -= 1

        # A loop may execute zero or more times. Merge pre-loop, body and else
        # versions conservatively, avoiding an assumption that it runs once.
        self._merge_branch_versions(
            before, [before, body_versions, else_versions], node.lineno
        )

        self.loop_records.append({
            "type": "async_for" if is_async else "for",
            "line": node.lineno,
            "target": ast.unparse(node.target),
            "iterable": ast.unparse(node.iter),
            "iterable_dependencies": iterable_details,
            "scope": self.current_scope,
        })

    def visit_For(self, node):
        self._visit_for_loop(node, is_async=False)

    def visit_AsyncFor(self, node):
        self._visit_for_loop(node, is_async=True)

    def visit_While(self, node):
        condition_details = self.get_dependency_details(node.test)
        self.visit(node.test)
        before = self._snapshot_versions()

        self._loop_depth += 1
        for statement in node.body:
            self.visit(statement)
        body = self._snapshot_versions()
        self._restore_versions(before)

        for statement in node.orelse:
            self.visit(statement)
        otherwise = self._snapshot_versions()
        self._loop_depth -= 1

        self._merge_branch_versions(before, [before, body, otherwise], node.lineno)
        self.loop_records.append({
            "type": "while",
            "line": node.lineno,
            "condition": ast.unparse(node.test),
            "condition_dependencies": condition_details,
            "scope": self.current_scope,
        })

     # --------------------------------------------------------
    # FUNCTIONS AND CLASSES
    # --------------------------------------------------------

    def _function_arguments(self, node):
        args = []
        args.extend(node.args.posonlyargs)
        args.extend(node.args.args)
        args.extend(node.args.kwonlyargs)
        if node.args.vararg:
            args.append(node.args.vararg)
        if node.args.kwarg:
            args.append(node.args.kwarg)
        return args

    def _register_function_definition(self, function_name, scope, parameters):
        info = {
            "function_name": function_name,
            "scope": scope,
            "parameters": parameters,
        }

        self._function_definitions_by_scope[scope] = info

        scopes = self._function_scopes_by_name.setdefault(function_name, [])
        if scope not in scopes:
            scopes.append(scope)

        # Rebuild the public registry.
        # Qualified scope keys are always available.
        self.function_definitions = {
            qualified_scope: definition
            for qualified_scope, definition
            in self._function_definitions_by_scope.items()
        }

        # Preserve short-name access when the name is unique.
        for name, registered_scopes in self._function_scopes_by_name.items():
            if len(registered_scopes) == 1:
                unique_scope = registered_scopes[0]
                self.function_definitions[name] = (
                    self._function_definitions_by_scope[unique_scope]
                )

    def _visit_function(self, node):
        self.register_variable(node.name)

        for decorator in node.decorator_list:
            self.visit(decorator)

        for default in node.args.defaults:
            self.visit(default)

        for default in node.args.kw_defaults:
            if default is not None:
                self.visit(default)

        scope = self.create_scope(node.name, "function")

        args = self._function_arguments(node)

        for argument in args:
            self.register_parameter(argument.arg)

        parameters = [argument.arg for argument in args]

        self.function_parameters[scope] = parameters

        self._register_function_definition(
            node.name,
            scope,
            parameters
        )

        self.collect_declarations(node.body)
        self.precollect_bindings(node.body, scope)

        for statement in node.body:
            self.visit(statement)

        self.exit_scope()

    def visit_FunctionDef(self, node):
        self._visit_function(node)

    def visit_AsyncFunctionDef(self, node):
        self._visit_function(node)

    def visit_ClassDef(self, node):
        self.register_variable(node.name)
        for decorator in node.decorator_list:
            self.visit(decorator)
        for base in node.bases:
            self.visit(base)
        for keyword in node.keywords:
            self.visit(keyword.value)

        scope = self.create_scope(node.name, "class")
        self.collect_declarations(node.body)
        self.precollect_bindings(node.body, scope)
        for statement in node.body:
            self.visit(statement)
        self.exit_scope()

    # --------------------------------------------------------
    # RETURNS AND CALLS
    # --------------------------------------------------------

    def visit_Return(self, node):
        details = self.get_dependency_details(node.value)
        self.function_returns.append({
            "scope": self.current_scope,
            "return_value": ast.unparse(node.value) if node.value else None,
            "dependencies": sorted({item["variable"] for item in details}),
            "dependency_details": details,
            "line": node.lineno,
        })
        if node.value is not None:
            self.visit(node.value)

    def _resolve_function_call(self, node):
        """
        Resolve a function call to its qualified function definition.

        Supports:
        - Normal function calls
        - Nested functions
        - Forward calls
        - self.method()
        - ClassName.method()
        """

        # Normal function call: calculate()
        if isinstance(node.func, ast.Name):
            function_name = node.func.id

            current = self.current_scope

            while current:
                candidate = f"{current}.{function_name}"

                info = self._function_definitions_by_scope.get(
                    candidate
                )

                if info:
                    return info, False

                if current == "module":
                    break

                current = self.scope_parents.get(current)

            return None, False

        # Attribute call: self.calculate(), Calculator.calculate()
        if isinstance(node.func, ast.Attribute):
            method_name = node.func.attr
            receiver = node.func.value

            class_scope = None
            bound_method = False

            # self.calculate()
            if (
                isinstance(receiver, ast.Name)
                and receiver.id in {"self", "cls"}
            ):
                current = self.current_scope

                while current and current != "module":
                    if self.scope_kinds.get(current) == "class":
                        class_scope = current
                        bound_method = True
                        break

                    current = self.scope_parents.get(current)

            # Calculator.calculate()
            elif isinstance(receiver, ast.Name):
                candidate = f"module.{receiver.id}"

                if self.scope_kinds.get(candidate) == "class":
                    class_scope = candidate

            if class_scope:
                candidate = f"{class_scope}.{method_name}"

                info = self._function_definitions_by_scope.get(
                    candidate
                )

                if info:
                    return info, bound_method

        return None, False

    def visit_Call(self, node):
        function_name = None

        if isinstance(node.func, ast.Name):
            function_name = node.func.id
        elif isinstance(node.func, ast.Attribute):
            function_name = ast.unparse(node.func)

        function_info, bound_method = self._resolve_function_call(node)

        parameter_bindings = {}
        argument_details = {}
        parameters = list(function_info["parameters"] ) if function_info else []

        # Bound methods receive self/cls automatically.
        if bound_method and parameters:
            parameters = parameters[1:]

        for index, argument in enumerate(node.args):
            if index < len(parameters):
                parameter = parameters[index]

                parameter_bindings[parameter] = ast.unparse(argument)
                argument_details[parameter] = (
                    self.get_dependency_details(argument)
                )

        for keyword in node.keywords:
            if keyword.arg is not None:
                parameter_bindings[keyword.arg] = ast.unparse(keyword.value)
                argument_details[keyword.arg] = (
                    self.get_dependency_details(keyword.value)
                )

        self.function_calls.append({
            "function": function_name,
            "caller_scope": self.current_scope,

            "callee_scope": (
                function_info["scope"] if function_info else None
            ),

            "arguments": [
                ast.unparse(argument)
                for argument in node.args
            ],

            "keyword_arguments": {
                keyword.arg: ast.unparse(keyword.value)
                for keyword in node.keywords
                if keyword.arg is not None
            },

            "parameter_bindings": parameter_bindings,
            "argument_details": argument_details,

            "call_id": (
                f"{self.current_scope}:"
                f"{node.lineno}:{node.col_offset}"
            ),

            "line": node.lineno,
            "col_offset": node.col_offset,
            "resolved": function_info is not None,
        })

        if not isinstance(node.func, ast.Name):
            self.visit(node.func)

        for argument in node.args:
            self.visit(argument)

        for keyword in node.keywords:
            self.visit(keyword.value)

    # --------------------------------------------------------
    # COMPREHENSIONS AND LAMBDAS
    # --------------------------------------------------------

    def create_comprehension_scope(self, name):
        self.comprehension_count += 1
        return self.create_scope(f"<{name}_{self.comprehension_count}>", "comprehension")

    def _visit_comprehension(self, node, result_nodes):
        if not node.generators:
            return

        # First iterable is evaluated outside the comprehension scope.
        self.visit(node.generators[0].iter)
        self.create_comprehension_scope("comprehension")

        for index, generator in enumerate(node.generators):
            if index > 0:
                self.visit(generator.iter)

            targets = self.get_targets(generator.target)
            scopes = {name: self.resolve_variable_scope(name) for name in targets}
            details = self.get_dependency_details(generator.iter)
            versions = self.create_target_versions(
                targets, scopes, ast.unparse(generator.target),
                source="comprehension_target",
                dependency_details=details,
                line=getattr(generator, "lineno", None),
            )
            for name in targets:
                self.register_variable(name)
                version = versions[name]
                self.variable_writes.append({
                    "variable": name,
                    "scope": self.current_scope,
                    "version": version["version"],
                    "version_id": version["version_id"],
                    "source": "comprehension_target",
                })
            for condition in generator.ifs:
                self.visit(condition)

        for result in result_nodes:
            self.visit(result)
        self.exit_scope()

    def visit_ListComp(self, node):
        self._visit_comprehension(node, [node.elt])

    def visit_SetComp(self, node):
        self._visit_comprehension(node, [node.elt])

    def visit_GeneratorExp(self, node):
        self._visit_comprehension(node, [node.elt])

    def visit_DictComp(self, node):
        self._visit_comprehension(node, [node.key, node.value])

    def visit_Lambda(self, node):
        for default in node.args.defaults:
            self.visit(default)
        for default in node.args.kw_defaults:
            if default is not None:
                self.visit(default)

        scope = self.create_scope("<lambda>", "function")
        for argument in self._function_arguments(node):
            self.register_parameter(argument.arg)
        self.visit(node.body)
        self.exit_scope()

    # --------------------------------------------------------
    # IMPORTS AND EXCEPTION HANDLERS
    # --------------------------------------------------------

    def visit_Import(self, node):
        for alias in node.names:
            name = alias.asname or alias.name.split(".")[0]
            scope = self.resolve_variable_scope(name)
            self.register_variable(name, scope)
            version = self.create_variable_version(
                name, scope, source="import", expression=alias.name, line=node.lineno
            )
            self.variable_writes.append({
                "variable": name, "scope": scope,
                "version": version["version"], "version_id": version["version_id"],
                "line": node.lineno, "source": "import",
            })

    def visit_ImportFrom(self, node):
        for alias in node.names:
            if alias.name == "*":
                continue
            name = alias.asname or alias.name
            scope = self.resolve_variable_scope(name)
            self.register_variable(name, scope)
            version = self.create_variable_version(
                name, scope, source="import", expression=alias.name, line=node.lineno
            )
            self.variable_writes.append({
                "variable": name, "scope": scope,
                "version": version["version"], "version_id": version["version_id"],
                "line": node.lineno, "source": "import",
            })

    def visit_ExceptHandler(self, node):
        if node.type:
            self.visit(node.type)
        if node.name:
            scope = self.resolve_variable_scope(node.name)
            self.register_variable(node.name, scope)
            self.create_variable_version(
                node.name, scope, source="exception_target", line=node.lineno
            )
        for statement in node.body:
            self.visit(statement)

     # --------------------------------------------------------
    # FINAL ANALYSIS
    # --------------------------------------------------------

    def _pre_register_functions(self, tree):
        """
        Register every function before normal traversal.

        Uses qualified scopes so functions with identical names
        in different classes or lexical scopes remain distinct.
        """

        self._function_definitions_by_scope = {}
        self._function_scopes_by_name = {}
        self.function_definitions = {}

        analyzer = self

        class FunctionCollector(ast.NodeVisitor):

            def __init__(self):
                self.scope_stack = ["module"]

            @property
            def current_scope(self):
                return self.scope_stack[-1]

            def visit_FunctionDef(self, node):
                function_scope = (
                    f"{self.current_scope}.{node.name}"
                )

                parameters = [
                    argument.arg
                    for argument in analyzer._function_arguments(node)
                ]

                analyzer._register_function_definition(
                    node.name,
                    function_scope,
                    parameters
                )

                self.scope_stack.append(function_scope)

                for statement in node.body:
                    self.visit(statement)

                self.scope_stack.pop()

            def visit_AsyncFunctionDef(self, node):
                self.visit_FunctionDef(node)

            def visit_ClassDef(self, node):
                class_scope = (
                    f"{self.current_scope}.{node.name}"
                )

                self.scope_stack.append(class_scope)

                for statement in node.body:
                    self.visit(statement)

                self.scope_stack.pop()

        collector = FunctionCollector()
        collector.visit(tree)


    def analyze(self, tree):
        if isinstance(tree, str):
            tree = ast.parse(tree)

        # Pass 1: Discover all function definitions.
        self._pre_register_functions(tree)

        # Pass 2: Perform normal data-flow analysis.
        self.precollect_bindings(tree.body, "module")

        for statement in tree.body:
            self.visit(statement)

        return {
            "assignments": self.assignments,
            "variable_reads": self.variable_reads,
            "variable_writes": self.variable_writes,
            "dependencies": self.dependencies,
            "attribute_reads": self.attribute_reads,
            "attribute_writes": self.attribute_writes,
            "attribute_version_history": self.attribute_version_history,
            "function_parameters": self.function_parameters,
            "scope_variables": self.scope_variables,
            "variable_resolutions": self.variable_resolutions,
            "scope_kinds": self.scope_kinds,
            "scope_parents": self.scope_parents,
            "function_definitions": self.function_definitions,
            "function_returns": self.function_returns,
            "function_calls": self.function_calls,
            "variable_version_history": self.variable_version_history,
            "branch_records": self.branch_records,
            "loop_records": self.loop_records,
            "undefined_variables": self.undefined_variables,
        }
