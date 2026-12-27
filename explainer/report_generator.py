import ast
import base64
import importlib
import logging
import re
from pathlib import Path

from explainer.explain import explain_code
from explainer.output_predictor import predict_output
from explainer.groq_explainer import improve_explanation

log = logging.getLogger(__name__)

# Text that looks like an unfilled placeholder, e.g. "[paragraph]" or "{func_name}"
_PLACEHOLDER = re.compile(r"^\s*\[\w+\]\s*$|\{[a-z_]+\}")

LOOP_TYPES = (ast.For, ast.AsyncFor, ast.While)
COMP_TYPES = (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)
FUNC_TYPES = (ast.FunctionDef, ast.AsyncFunctionDef)
MATCH = getattr(ast, "Match", ())  # ast.Match only exists on Python 3.10+


class ReportGenerator:
    """
    Builds the 13-section beginner-friendly report for a Python program.

    Every block is a dict: {"type", "text", "content", ...}
    "content" is an alias of "text" so a renderer reading either key works.
    Images: "text" holds a base64 data URI (show it with <img src=...>),
    and "path" holds the PNG path on disk (use it in the PDF generator).
    """

    SECTION_TITLES = [
        "Code Overview",
        "Source Code",
        "Function Description",
        "Input Parameters",
        "Function Calls",
        "Imports",
        "Code Structure",
        "Algorithm / Processing Pattern",
        "Input -> Processing -> Output",
        "How the Code Works",
        "Time Complexity",
        "Space Complexity",
        "Control Flow Graph",
    ]

    def __init__(self):
        self.cfg_directory = Path("outputs/cfg")

    # =========================================================
    # MAIN ENTRY
    # =========================================================

    def generate_report(
        self,
        source_code,
        analysis_result=None,
        analysis_results=None,
        explanation=None,
        prediction=None,
        **_ignored,
    ):
        if not isinstance(source_code, str):
            raise TypeError("source_code must be a string")
        if not source_code.strip():
            raise ValueError("Source code cannot be empty")

        analysis_data = (
            analysis_result if analysis_result is not None else analysis_results
        )
        if not isinstance(analysis_data, dict):
            analysis_data = {}

        tree = self._safe_parse(source_code)
        if tree is None:
            raise SyntaxError(
                "The provided Python source code contains a syntax error."
            )

        # ---- NLG explanation (errors are logged, never hidden) ----
        # ---- NLG explanation ----
        if explanation is None:
           try:
               # Generate structured explanation using AST and analyzer findings.
               explanation = explain_code(source_code, analysis_data)

               # Improve the explanation using Groq.
               # If Groq fails, the original explanation is returned.
               explanation = improve_explanation(explanation)

           except Exception:
               log.exception(
                   "Explanation generation failed; using built-in explanations"
            )
               explanation = {}

        if isinstance(explanation, str):
            explanation = {"summary": explanation}
        elif not isinstance(explanation, dict):
            log.warning(
                "explain_code returned %s, expected dict", type(explanation).__name__
            )
            explanation = {}

        # ---- output prediction ----
        if prediction is None:
            try:
                prediction = predict_output(source_code)
            except Exception as error:
                log.exception("predict_output failed")
                prediction = {
                    "status": "unavailable",
                    "output": [],
                    "message": str(error),
                }
        if not isinstance(prediction, dict):
            prediction = {}

        sections = [
            self._overview(tree, source_code, explanation),
            self._source_code(source_code),
            self._function_description(tree, explanation),
            self._input_parameters(tree),
            self._function_call_section(tree, analysis_data),
            self._import_section(tree),
            self._code_structure(tree),
            self._algorithm(tree, explanation),
            self._input_processing_output(tree, explanation, prediction),
            self._how_code_works(tree, source_code, explanation),
            self._time_complexity(tree, analysis_data, explanation),
            self._space_complexity(tree, analysis_data, explanation),
            self._cfg_section(analysis_data),
        ]

        warnings = self._validate_sections(sections)

        return {
            "title": "D*CODE Python Code Analysis Report",
            "sections": sections,
            "warnings": warnings,
        }

    # =========================================================
    # BLOCK HELPERS
    # =========================================================

    def _block(self, block_type, text="", **extra):
        text = str(text)
        block = {"type": block_type, "text": text, "content": text}
        block.update(extra)
        return block

    def _usable(self, value):
        """True if value is real text, not empty and not a placeholder."""
        if value is None:
            return False
        text = str(value).strip()
        return bool(text) and not _PLACEHOLDER.search(text)

    def _paragraph(self, text):
        if not self._usable(text):
            return None
        return self._block("paragraph", text)

    def _heading(self, text):
        return self._block("heading", text)

    def _code(self, text):
        return self._block("code", text)

    def _list_item(self, text, depth=0):
        if not self._usable(text):
            return None
        return self._block("list", ("    " * depth) + str(text), depth=depth)

    def _section(self, number, content):
        return {
            "number": number,
            "title": self.SECTION_TITLES[number - 1],
            "content": [item for item in content if item is not None],
        }

    def _validate_sections(self, sections):
        """Log and return a list of problems so bad text is caught in tests."""
        problems = []
        for section in sections:
            if not section["content"]:
                problems.append(f"Section {section['number']} is empty")
            for block in section["content"]:
                if block["type"] in ("code", "image"):
                    continue
                if not self._usable(block["text"]):
                    problems.append(
                        f"Section {section['number']}: empty or placeholder "
                        f"{block['type']} block"
                    )
        for problem in problems:
            log.warning(problem)
        return problems

    # =========================================================
    # GENERAL HELPERS
    # =========================================================

    def _get(self, data, key, default=None):
        if isinstance(data, dict):
            return data.get(key, default)
        return getattr(data, key, default)

    def _as_list(self, value):
        if value is None or value == "":
            return []
        if isinstance(value, (list, tuple, set)):
            return list(value)
        return [value]

    def _safe_text(self, value):
        if value is None:
            return "Not available"
        if isinstance(value, bool):
            return "Yes" if value else "No"
        if isinstance(value, dict):
            parts = []
            for key, item in value.items():
                readable = str(key).replace("_", " ").capitalize()
                parts.append(f"{readable}: {self._safe_text(item)}")
            return "; ".join(parts)
        if isinstance(value, (list, tuple, set)):
            if not value:
                return "None"
            return "; ".join(self._safe_text(item) for item in value)
        return str(value)

    def _safe_parse(self, source_code):
        try:
            return ast.parse(source_code)
        except SyntaxError:
            return None

    def _line(self, node):
        return getattr(node, "lineno", None)

    def _count_nodes(self, tree, node_type):
        if node_type == ():
            return 0
        return sum(1 for node in ast.walk(tree) if isinstance(node, node_type))

    def _unique(self, values):
        result, seen = [], set()
        for value in values:
            value = str(value)
            if value not in seen:
                seen.add(value)
                result.append(value)
        return result

    def _unparse(self, node):
        try:
            return ast.unparse(node)
        except Exception:
            return "<expression>"

    def _describe_expression(self, node):
        if isinstance(node, ast.Constant):
            return f"uses the value {repr(node.value)}"
        if isinstance(node, ast.Name):
            return f"uses the variable '{node.id}'"
        if isinstance(node, ast.BinOp):
            operators = {
                ast.Add: "addition",
                ast.Sub: "subtraction",
                ast.Mult: "multiplication",
                ast.Div: "division",
                ast.FloorDiv: "floor division",
                ast.Mod: "remainder",
                ast.Pow: "exponentiation",
                ast.MatMult: "matrix multiplication",
                ast.BitAnd: "bitwise AND",
                ast.BitOr: "bitwise OR",
                ast.BitXor: "bitwise XOR",
                ast.LShift: "left shift",
                ast.RShift: "right shift",
            }
            operation = operators.get(type(node.op), "an arithmetic operation")
            return f"performs {operation} using two values"
        if isinstance(node, ast.Compare):
            return "compares values"
        if isinstance(node, ast.BoolOp):
            if isinstance(node.op, ast.And):
                return "checks that all conditions are true"
            return "checks that at least one condition is true"
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                return f"calls the '{node.func.id}' function"
            if isinstance(node.func, ast.Attribute):
                return f"calls the '{node.func.attr}' method"
            return "calls a function"
        simple = {
            ast.List: "creates a list",
            ast.Tuple: "creates a tuple",
            ast.Set: "creates a set",
            ast.Dict: "creates a dictionary",
            ast.ListComp: "creates a list using a comprehension",
            ast.SetComp: "creates a set using a comprehension",
            ast.DictComp: "creates a dictionary using a comprehension",
            ast.GeneratorExp: "creates a generator expression",
            ast.Lambda: "creates a small anonymous function",
            ast.IfExp: "picks a value based on a condition",
            ast.Subscript: "reads an element using an index or key",
            ast.JoinedStr: "builds text using an f-string",
        }
        for node_type, text in simple.items():
            if isinstance(node, node_type):
                return text
        if isinstance(node, ast.Attribute):
            return f"reads the '{node.attr}' attribute"
        return "evaluates an expression"

    # =========================================================
    # AST INFORMATION
    # =========================================================

    def _functions(self, tree):
        return [n for n in ast.walk(tree) if isinstance(n, FUNC_TYPES)]

    def _classes(self, tree):
        return [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]

    def _imports(self, tree):
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append(alias.name)
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                names = ", ".join(alias.name for alias in node.names)
                imports.append(f"{names} from {module}")
        return self._unique(imports)

    def _function_calls(self, tree):
        calls = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            if isinstance(node.func, ast.Name):
                calls.append(node.func.id)
            elif isinstance(node.func, ast.Attribute):
                calls.append(node.func.attr)
            else:
                calls.append("callable object")
        return self._unique(calls)

    def _parameters(self, function):
        parameters = []
        args = function.args
        positional = list(args.posonlyargs) + list(args.args)
        default_start = len(positional) - len(args.defaults)

        for index, argument in enumerate(positional):
            if index >= default_start:
                default = args.defaults[index - default_start]
                parameters.append(
                    (argument.arg, f"optional, default value {self._unparse(default)}")
                )
            else:
                parameters.append((argument.arg, "required"))

        if args.vararg:
            parameters.append(
                (args.vararg.arg, "accepts any number of extra positional arguments")
            )

        for argument, default in zip(args.kwonlyargs, args.kw_defaults):
            if default is None:
                parameters.append((argument.arg, "required keyword-only parameter"))
            else:
                parameters.append(
                    (
                        argument.arg,
                        "optional keyword-only parameter, default value "
                        f"{self._unparse(default)}",
                    )
                )

        if args.kwarg:
            parameters.append(
                (args.kwarg.arg, "accepts any number of extra keyword arguments")
            )
        return parameters

    def _decorators(self, node):
        return [self._unparse(d) for d in getattr(node, "decorator_list", [])]

    def _return_description(self, function):
        returns = []
        for node in ast.walk(function):
            if isinstance(node, ast.Return):
                if node.value is None:
                    returns.append("ends without giving back a value")
                else:
                    returns.append(f"gives back {self._unparse(node.value)}")
        return self._unique(returns)

    def _is_recursive(self, tree):
        for function in self._functions(tree):
            for node in ast.walk(function):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Name)
                    and node.func.id == function.name
                ):
                    return True
        return False

    def _self_call_count(self, function):
        return sum(
            1
            for node in ast.walk(function)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == function.name
        )

    # =========================================================
    # ORDERED STATEMENT WALK (execution-reading order)
    # ast.walk is breadth-first and mixes nesting levels, so
    # sections 9 and 10 use this instead.
    # Yields ("stmt", node, depth) or ("label", text, depth).
    # =========================================================

    def _iter_statements(self, statements, depth=0):
        for node in statements:
            yield ("stmt", node, depth)

            if isinstance(node, FUNC_TYPES + (ast.ClassDef,)):
                yield from self._iter_statements(node.body, depth + 1)

            elif isinstance(node, ast.If):
                yield from self._iter_statements(node.body, depth + 1)
                if node.orelse:
                    yield ("label", "Otherwise (when the condition is false):", depth)
                    yield from self._iter_statements(node.orelse, depth + 1)

            elif isinstance(node, LOOP_TYPES):
                yield from self._iter_statements(node.body, depth + 1)
                if node.orelse:
                    yield (
                        "label",
                        "Loop else block (runs only if the loop was not stopped by break):",
                        depth,
                    )
                    yield from self._iter_statements(node.orelse, depth + 1)

            elif isinstance(node, ast.Try):
                yield from self._iter_statements(node.body, depth + 1)
                for handler in node.handlers:
                    name = self._unparse(handler.type) if handler.type else "any error"
                    yield ("label", f"If {name} happens:", depth)
                    yield from self._iter_statements(handler.body, depth + 1)
                if node.orelse:
                    yield ("label", "If no error happens:", depth)
                    yield from self._iter_statements(node.orelse, depth + 1)
                if node.finalbody:
                    yield ("label", "Finally (always runs, used for cleanup):", depth)
                    yield from self._iter_statements(node.finalbody, depth + 1)

            elif isinstance(node, (ast.With, ast.AsyncWith)):
                yield from self._iter_statements(node.body, depth + 1)

            elif MATCH and isinstance(node, MATCH):
                for case in node.cases:
                    yield (
                        "label",
                        f"Case pattern '{self._unparse(case.pattern)}':",
                        depth + 1,
                    )
                    yield from self._iter_statements(case.body, depth + 2)

    # =========================================================
    # BEGINNER-FRIENDLY FALLBACK TEXT
    # (used when the NLG engine gives nothing for a part)
    # =========================================================

    def _auto_summary(self, tree, source):
        functions = self._functions(tree)
        classes = self._classes(tree)
        imports = self._imports(tree)
        sentences = []

        if functions:
            names = ", ".join(f"'{f.name}'" for f in functions[:5])
            more = "" if len(functions) <= 5 else " and others"
            sentences.append(
                f"This program defines {len(functions)} function(s): {names}{more}. "
                "A function is a named set of steps that can be reused."
            )
        else:
            sentences.append(
                "This program is a simple script: it runs its statements "
                "one after another from top to bottom."
            )

        if classes:
            sentences.append(
                f"It also defines {len(classes)} class(es), which are blueprints "
                "for creating objects."
            )
        if imports:
            sentences.append(
                "It uses outside tools by importing: " + ", ".join(imports[:5]) + "."
            )

        features = []
        if self._count_nodes(tree, ast.If):
            features.append("makes decisions with if statements")
        if self._count_nodes(tree, LOOP_TYPES):
            features.append("repeats work using loops")
        if self._count_nodes(tree, ast.Try):
            features.append("handles errors with try/except")
        if self._is_recursive(tree):
            features.append("calls a function from inside itself (recursion)")
        if features:
            sentences.append("While running, the program " + ", ".join(features) + ".")

        return " ".join(sentences)

    def _auto_function_purpose(self, function):
        params = [name for name, _ in self._parameters(function)]
        parts = []

        if params:
            parts.append(f"takes {len(params)} input(s) ({', '.join(params)})")
        else:
            parts.append("takes no inputs")

        if any(isinstance(n, LOOP_TYPES + COMP_TYPES) for n in ast.walk(function)):
            parts.append("repeats work in a loop")
        if any(isinstance(n, ast.If) for n in ast.walk(function)):
            parts.append("makes decisions with if statements")
        if self._self_call_count(function):
            parts.append("calls itself")

        if any(isinstance(n, ast.Return) and n.value is not None for n in ast.walk(function)):
            parts.append("gives back a result with return")
        else:
            parts.append("does not give back a value")

        return f"The function '{function.name}' " + ", ".join(parts) + "."

    # =========================================================
    # SECTION 1: CODE OVERVIEW
    # =========================================================

    def _overview(self, tree, source, explanation):
        content = []
        functions = self._functions(tree)
        classes = self._classes(tree)
        imports = self._imports(tree)

        summaries = [
            self._safe_text(item)
            for item in self._as_list(self._get(explanation, "summary", ""))
            if self._usable(item)
        ]

        if summaries:
            for text in summaries:
                content.append(self._paragraph(text))
        else:
            content.append(self._paragraph(self._auto_summary(tree, source)))

        content.append(self._heading("Program statistics"))
        content.append(self._list_item(f"Total lines: {len(source.splitlines())}"))
        content.append(self._list_item(f"Functions defined: {len(functions)}"))
        content.append(self._list_item(f"Classes defined: {len(classes)}"))
        content.append(self._list_item(f"Imported modules: {len(imports)}"))

        if any(isinstance(n, ast.AsyncFunctionDef) for n in functions):
            content.append(self._list_item("The program includes asynchronous functions."))
        if self._count_nodes(tree, ast.If):
            content.append(self._list_item("Decisions (if statements) control the flow."))
        if self._count_nodes(tree, LOOP_TYPES):
            content.append(self._list_item("Loops are used to repeat instructions."))
        if classes:
            content.append(self._list_item("Object-oriented programming (classes) is used."))

        return self._section(1, content)

    # =========================================================
    # SECTION 2: SOURCE CODE
    # =========================================================

    def _source_code(self, source):
        return self._section(
            2,
            [
                self._paragraph(
                    "This is the exact Python code that was analysed. "
                    "It has not been changed."
                ),
                self._code(source),
            ],
        )

    # =========================================================
    # SECTION 3: FUNCTION DESCRIPTION
    # =========================================================

    def _function_description(self, tree, explanation):
        content = [
            self._paragraph(
                "A function is a reusable block of instructions. "
                "It does its job each time it is called."
            )
        ]

        functions = self._functions(tree)
        explanation_functions = self._get(explanation, "functions", [])
        by_name = {}

        if isinstance(explanation_functions, dict):
            for name, item in explanation_functions.items():
                by_name[str(name)] = item
        else:
            for item in explanation_functions or []:
                name = self._get(item, "qualname") or self._get(item, "name")
                if name:
                    by_name[str(name)] = item
                    by_name[str(name).split(".")[-1]] = item

        if not functions:
            content.append(
                self._paragraph(
                    "No user-defined functions were found. The program does "
                    "its work through statements written directly in the file."
                )
            )
            return self._section(3, content)

        for function in functions:
            name = function.name
            details = by_name.get(name, {})
            if isinstance(details, str):
                details = {"purpose": details}

            purpose = self._get(details, "purpose", "") or self._get(
                details, "description", ""
            )

            content.append(self._heading(f"Function: {name}"))
            content.append(
                self._paragraph(f"'{name}' is defined on line {self._line(function)}.")
            )

            if isinstance(function, ast.AsyncFunctionDef):
                content.append(
                    self._paragraph(
                        "This is an asynchronous function. It can pause while "
                        "waiting and let other tasks run."
                    )
                )

            if self._usable(purpose):
                content.append(self._paragraph(self._safe_text(purpose)))
            else:
                content.append(self._paragraph(self._auto_function_purpose(function)))

            decorators = self._decorators(function)
            if decorators:
                content.append(
                    self._paragraph("Decorators applied: " + ", ".join(decorators) + ".")
                )

            for key in ("details", "steps"):
                for item in self._as_list(self._get(details, key, [])):
                    content.append(self._list_item(self._safe_text(item)))

            returns = self._return_description(function)
            if returns:
                content.append(
                    self._paragraph("Return behaviour: it " + "; ".join(returns) + ".")
                )
            else:
                content.append(
                    self._paragraph(
                        "There is no return statement, so Python gives back "
                        "None when the function finishes."
                    )
                )

        return self._section(3, content)

    # =========================================================
    # SECTION 4: INPUT PARAMETERS
    # =========================================================

    def _input_parameters(self, tree):
        content = [
            self._paragraph(
                "Parameters are the inputs a function receives from the code "
                "that calls it."
            )
        ]

        functions = self._functions(tree)
        if not functions:
            content.append(
                self._paragraph("The program has no user-defined functions, so no parameters.")
            )

        for function in functions:
            name = function.name
            parameters = self._parameters(function)
            content.append(self._heading(f"Parameters of {name}"))

            if not parameters:
                content.append(
                    self._paragraph(f"'{name}' does not take any inputs.")
                )
                continue

            for parameter, description in parameters:
                content.append(self._list_item(f"{parameter}: {description}."))

            annotations = []
            arguments = (
                list(function.args.posonlyargs)
                + list(function.args.args)
                + list(function.args.kwonlyargs)
            )
            for argument in arguments:
                if argument.annotation:
                    annotations.append(
                        f"{argument.arg}: {self._unparse(argument.annotation)}"
                    )
            if annotations:
                content.append(
                    self._paragraph("Type hints: " + ", ".join(annotations) + ".")
                )

        return self._section(4, content)

    # =========================================================
    # SECTION 5: FUNCTION CALLS
    # =========================================================

    def _function_call_section(self, tree, analysis):
        content = [
            self._paragraph(
                "A function call hands control to another function. When it "
                "finishes, the program continues from where it left off."
            )
        ]

        calls = self._function_calls(tree)
        defined = {f.name for f in self._functions(tree)}

        if not calls:
            content.append(self._paragraph("No function or method calls were found."))
        else:
            content.append(self._heading("Calls found in the code"))
            for call in calls:
                if call in defined:
                    text = f"'{call}' is a function written in this program."
                else:
                    text = (
                        f"'{call}' is called here. It is probably a built-in, "
                        "an imported function or a method of an object."
                    )
                content.append(self._list_item(text))

        interprocedural = self._get(analysis, "interprocedural", {})
        edges = self._get(interprocedural, "call_edges", [])

        if edges:
            content.append(self._heading("Which function calls which"))
            for edge in edges:
                if isinstance(edge, dict):
                    caller = edge.get("caller") or edge.get("source") or edge.get("from")
                    callee = edge.get("callee") or edge.get("target") or edge.get("to")
                    if caller and callee:
                        text = f"'{caller}' calls '{callee}'."
                    else:
                        text = self._safe_text(edge)
                elif isinstance(edge, (list, tuple)) and len(edge) == 2:
                    text = f"'{edge[0]}' calls '{edge[1]}'."
                else:
                    text = self._safe_text(edge)
                content.append(self._list_item(text))

        return self._section(5, content)

    # =========================================================
    # SECTION 6: IMPORTS
    # =========================================================

    def _import_section(self, tree):
        content = [
            self._paragraph(
                "Imports let a program use ready-made code from Python's "
                "standard library or other packages."
            )
        ]
        imports = self._imports(tree)
        if not imports:
            content.append(self._paragraph("This program does not import anything."))
        else:
            for item in imports:
                content.append(self._list_item(f"The program imports {item}."))
        return self._section(6, content)

    # =========================================================
    # SECTION 7: CODE STRUCTURE
    # =========================================================

    def _code_structure(self, tree):
        content = [
            self._paragraph(
                "This section shows how the program is organised: its "
                "classes, functions, decisions, loops and error handling."
            )
        ]

        functions = self._functions(tree)
        classes = self._classes(tree)

        content.append(self._heading("Classes"))
        if not classes:
            content.append(self._paragraph("No classes were defined."))

        for cls in classes:
            bases = [self._unparse(b) for b in cls.bases]
            description = f"Class '{cls.name}' is defined on line {self._line(cls)}."
            if bases:
                description += " It inherits from " + ", ".join(bases) + "."
            content.append(self._list_item(description))

            methods = [n for n in cls.body if isinstance(n, FUNC_TYPES)]
            if methods:
                content.append(
                    self._paragraph("Methods: " + ", ".join(m.name for m in methods) + ".")
                )

        content.append(self._heading("Functions"))
        if not functions:
            content.append(self._paragraph("No user-defined functions were defined."))

        for function in functions:
            kind = (
                "Asynchronous function"
                if isinstance(function, ast.AsyncFunctionDef)
                else "Function"
            )
            content.append(
                self._list_item(
                    f"{kind} '{function.name}' is defined on line {self._line(function)}."
                )
            )

        content.append(self._heading("Control structures"))

        structures = [
            (ast.If, "if statement(s)", "The program makes decisions."),
            (ast.For, "for loop(s)", "The program repeats steps for each item."),
            (ast.While, "while loop(s)", "The program repeats steps while a condition is true."),
            (ast.Try, "try/except block(s)", "The program handles possible errors."),
            (ast.With, "with statement(s)", "The program manages a resource such as a file."),
            (MATCH, "match statement(s)", "The program chooses a branch by pattern matching."),
            (ast.AsyncFor, "async for loop(s)", "The program loops over asynchronous data."),
        ]

        found = False
        for node_type, label, note in structures:
            count = self._count_nodes(tree, node_type)
            if count:
                found = True
                content.append(self._list_item(f"{count} {label} found. {note}"))

        if not found:
            content.append(
                self._paragraph("No decisions, loops or error handling were found.")
            )

        return self._section(7, content)

    # =========================================================
    # SECTION 8: ALGORITHM / PROCESSING PATTERN
    # =========================================================

    def _algorithm(self, tree, explanation):
        content = [
            self._paragraph(
                "An algorithm is the series of logical steps a program "
                "follows to finish a task."
            )
        ]

        concepts = [
            c for c in self._as_list(self._get(explanation, "concepts", []))
            if self._usable(c)
        ]

        if concepts:
            content.append(self._heading("Programming concepts detected"))
            for concept in concepts:
                content.append(self._list_item(self._safe_text(concept)))

        patterns = []

        if self._count_nodes(tree, ast.If):
            patterns.append(
                "Decision making: the program takes different paths "
                "depending on conditions."
            )
        if self._count_nodes(tree, (ast.For, ast.AsyncFor)):
            patterns.append(
                "Iteration: the program goes through a sequence of values "
                "one by one with a for loop."
            )
        if self._count_nodes(tree, ast.While):
            patterns.append(
                "Repetition until a condition changes: a while loop keeps "
                "running while its condition is true."
            )
        if self._count_nodes(tree, ast.ListComp):
            patterns.append(
                "List comprehension: a compact way to build a new list "
                "from another sequence."
            )
        if self._count_nodes(tree, ast.DictComp):
            patterns.append(
                "Dictionary comprehension: a compact way to build a dictionary."
            )
        if self._count_nodes(tree, ast.SetComp):
            patterns.append(
                "Set comprehension: a compact way to build a collection of "
                "unique values."
            )
        if self._is_recursive(tree):
            patterns.append(
                "Recursion: a function calls itself to solve a smaller "
                "version of the same problem."
            )
        if self._count_nodes(tree, ast.Try):
            patterns.append(
                "Error handling: the program is prepared for things that may go wrong."
            )
        if self._count_nodes(tree, ast.Lambda):
            patterns.append(
                "Lambda expressions: short one-line functions without a name."
            )

        if patterns:
            content.append(self._heading("Processing patterns"))
            for pattern in patterns:
                content.append(self._list_item(pattern))

        if not concepts and not patterns:
            content.append(
                self._paragraph(
                    "The program simply runs its statements in order. No "
                    "special algorithm pattern was detected."
                )
            )

        return self._section(8, content)

    # =========================================================
    # SECTION 9: INPUT -> PROCESSING -> OUTPUT
    # =========================================================

    def _process_text(self, node):
        """One beginner-friendly line per processing statement (or None)."""
        if isinstance(node, ast.Assign):
            names = ", ".join(self._unparse(t) for t in node.targets)
            return f"Stores the result of '{self._unparse(node.value)}' in '{names}'."
        if isinstance(node, ast.AnnAssign):
            return f"Stores a value in '{self._unparse(node.target)}'."
        if isinstance(node, ast.AugAssign):
            target = self._unparse(node.target)
            return (
                f"Updates '{target}' using its current value and a value that "
                f"{self._describe_expression(node.value)}."
            )
        if isinstance(node, ast.If):
            return (
                f"Checks the condition '{self._unparse(node.test)}' and picks "
                "the matching branch."
            )
        if isinstance(node, (ast.For, ast.AsyncFor)):
            return (
                f"Goes through '{self._unparse(node.iter)}' one item at a time, "
                f"storing each item in '{self._unparse(node.target)}'."
            )
        if isinstance(node, ast.While):
            return (
                f"Repeats a block while '{self._unparse(node.test)}' stays true."
            )
        if isinstance(node, ast.Return):
            if node.value is not None:
                return f"Gives back '{self._unparse(node.value)}' as the result."
            return "Leaves the function without a value."
        if isinstance(node, ast.Try):
            return "Tries an operation and has a plan if an error occurs."
        if isinstance(node, (ast.With, ast.AsyncWith)):
            return "Opens a managed resource (such as a file) and closes it automatically."
        if MATCH and isinstance(node, MATCH):
            return "Chooses a branch using pattern matching."
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            return f"Runs '{self._unparse(node.value.func)}'."
        return None

    def _input_processing_output(self, tree, explanation, prediction):
        content = [
            self._paragraph(
                "This section shows what goes into the program, what it "
                "does with that information, and what comes out."
            )
        ]

        # ---------------- INPUT ----------------
        content.append(self._heading("1. Input"))
        input_found = False

        for function in self._functions(tree):
            parameters = self._parameters(function)
            if parameters:
                input_found = True
                content.append(
                    self._paragraph(f"The function '{function.name}' receives:")
                )
                for name, description in parameters:
                    content.append(self._list_item(f"{name}: {description}."))

        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "input"
            ):
                content.append(
                    self._list_item("The program reads text typed by the user using input().")
                )
                input_found = True
                break

        if not input_found:
            content.append(
                self._paragraph(
                    "No function parameters or input() calls were found. The "
                    "program uses values written directly in the code."
                )
            )

        # ---------------- PROCESSING ----------------
        content.append(self._heading("2. Processing (in reading order)"))
        processing_found = False

        for kind, item, depth in self._iter_statements(tree.body):
            if kind != "stmt":
                continue
            text = self._process_text(item)
            if text:
                processing_found = True
                content.append(self._list_item(text, depth))

        if not processing_found:
            content.append(
                self._paragraph(
                    "The program only defines things or runs simple "
                    "statements, with no clear processing steps."
                )
            )

        # ---------------- OUTPUT ----------------
        content.append(self._heading("3. Output"))

        status = self._get(prediction, "status", "unavailable")
        output = self._as_list(self._get(prediction, "output", []))
        message = self._get(prediction, "message", "")

        if status == "predicted":
            content.append(
                self._paragraph("The predicted output of this program is:")
            )
            if output:
                for item in output:
                    content.append(self._list_item(self._safe_text(item)))
            else:
                content.append(self._paragraph("The program prints nothing."))

        elif status == "not_fully_determined":
            content.append(
                self._paragraph(
                    "The exact output could not be predicted because some "
                    "statements are outside what the predictor supports."
                )
            )
            if self._usable(message):
                content.append(self._paragraph(f"Reason: {message}"))
            content.append(
                self._paragraph(
                    "No output value is invented. The rest of the report "
                    "still explains how the program works."
                )
            )

        else:
            content.append(
                self._paragraph("An output prediction is not available for this program.")
            )
            if self._usable(message):
                content.append(self._paragraph(f"Information: {message}"))

        return self._section(9, content)

    # =========================================================
    # SECTION 10: HOW THE CODE WORKS
    # =========================================================

    def _explain_statement(self, node):
        if isinstance(node, ast.FunctionDef):
            return f"Defines the function '{node.name}'. Its body runs only when the function is called."
        if isinstance(node, ast.AsyncFunctionDef):
            return f"Defines the asynchronous function '{node.name}'."
        if isinstance(node, ast.ClassDef):
            return f"Defines the class '{node.name}', a blueprint for objects."
        if isinstance(node, ast.Assign):
            targets = ", ".join(self._unparse(t) for t in node.targets)
            return f"Calculates '{self._unparse(node.value)}' and stores it in {targets}."
        if isinstance(node, ast.AnnAssign):
            return f"Stores a value in '{self._unparse(node.target)}' (with a type hint)."
        if isinstance(node, ast.AugAssign):
            return f"Updates '{self._unparse(node.target)}' using its existing value."
        if isinstance(node, ast.If):
            return f"Checks '{self._unparse(node.test)}'. If true, the next block runs."
        if isinstance(node, (ast.For, ast.AsyncFor)):
            return (
                f"Starts a loop over '{self._unparse(node.iter)}', putting each "
                f"item in '{self._unparse(node.target)}'."
            )
        if isinstance(node, ast.While):
            return (
                f"Starts a loop that repeats while '{self._unparse(node.test)}' "
                "is true, checking before every round."
            )
        if isinstance(node, ast.Try):
            return "Starts error handling: it tries the main block and uses a handler if an error occurs."
        if isinstance(node, (ast.With, ast.AsyncWith)):
            return "Enters a managed context that sets up and cleans up automatically."
        if isinstance(node, ast.Return):
            if node.value:
                return f"Sends '{self._unparse(node.value)}' back to the caller and stops the function."
            return "Ends the function and returns None."
        if isinstance(node, ast.Raise):
            return "Raises an error on purpose."
        if isinstance(node, ast.Break):
            return "Stops the nearest loop immediately."
        if isinstance(node, ast.Continue):
            return "Skips the rest of this loop round and starts the next one."
        if isinstance(node, ast.Pass):
            return "Does nothing (a placeholder)."
        if isinstance(node, ast.Import):
            return "Imports " + ", ".join(a.name for a in node.names) + "."
        if isinstance(node, ast.ImportFrom):
            return f"Imports selected items from '{node.module or '.'}'."
        if isinstance(node, ast.Expr):
            if isinstance(node.value, ast.Call):
                return f"Calls '{self._unparse(node.value.func)}' to perform its task."
            return "Evaluates an expression."
        if isinstance(node, ast.Delete):
            return "Deletes a variable, attribute or item."
        if isinstance(node, ast.Assert):
            return "Checks a condition and raises AssertionError if it is false."
        if MATCH and isinstance(node, MATCH):
            return "Matches a value against patterns and runs the first matching case."
        return f"Runs a {type(node).__name__} statement."

    def _how_code_works(self, tree, source, explanation):
        content = [
            self._paragraph(
                "This section walks through the program in the order you "
                "would read it, explaining what each statement does."
            )
        ]

        how_it_runs = [
            s for s in self._as_list(self._get(explanation, "how_it_runs", []))
            if self._usable(s)
        ]

        if how_it_runs:
            content.append(self._heading("Overview of the execution"))
            for step in how_it_runs:
                content.append(self._list_item(self._safe_text(step)))

        content.append(self._heading("Statement-by-statement explanation"))

        for kind, item, depth in self._iter_statements(tree.body):
            if kind == "label":
                content.append(self._list_item(item, depth))
            else:
                content.append(self._list_item(self._explain_statement(item), depth))

        return self._section(10, content)

    # =========================================================
    # SECTIONS 11 & 12: COMPLEXITY
    # =========================================================

    def _complexity_data(self, analysis, explanation):
        """
       Always use the integrated analyzer as the source of truth
       for actual complexity metrics.
       """
        return self._get(analysis, "complexity", {})

    def _is_constant_loop(self, node):
        """for x in range(<numbers>) or a literal list/tuple does not grow with input."""
        if not isinstance(node, (ast.For, ast.AsyncFor)):
            return False
        it = node.iter
        if (
            isinstance(it, ast.Call)
            and isinstance(it.func, ast.Name)
            and it.func.id == "range"
            and it.args
            and all(isinstance(a, ast.Constant) for a in it.args)
        ):
            return True
        return isinstance(it, (ast.List, ast.Tuple, ast.Set)) and all(
            isinstance(e, ast.Constant) for e in it.elts
        )

    def _loop_depth(self, node, depth=0):
        best = depth
        for child in ast.iter_child_nodes(node):
            is_loop = isinstance(child, LOOP_TYPES + COMP_TYPES)
            grows = is_loop and not self._is_constant_loop(child)
            best = max(best, self._loop_depth(child, depth + (1 if grows else 0)))
        return best

    def _time_text(self, tree):
        depth = self._loop_depth(tree)
        if depth == 0:
            big = "O(1)"
        elif depth == 1:
            big = "O(n)"
        else:
            big = f"O(n^{depth})"

        if depth == 0:
            text = (
                "The code has no loops that depend on the input size, so the "
                f"amount of work stays about the same: {big} (constant time)."
            )
        else:
            text = (
                f"The deepest nesting of input-dependent loops is {depth}, so "
                f"the work grows roughly as {big}. For a single loop, if the "
                "input becomes twice as big, the work becomes about twice as big."
            )

        for function in self._functions(tree):
            calls = self._self_call_count(function)
            if calls >= 2:
                text += (
                    f" '{function.name}' calls itself {calls} times, which can "
                    "make the running time grow very quickly (possibly exponential)."
                )
            elif calls == 1:
                text += (
                    f" '{function.name}' calls itself once, so its cost depends "
                    "on how many times it repeats before stopping."
                )

        return text + " This is an estimate based on the code structure."

    def _space_text(self, tree):
        if self._is_recursive(tree):
            return (
                "Each recursive call is kept in memory until it finishes, so "
                "memory use grows with the depth of recursion, about O(n) for "
                "n nested calls."
            )

        grows = any(isinstance(n, COMP_TYPES) for n in ast.walk(tree))
        if not grows:
            for loop in (n for n in ast.walk(tree) if isinstance(n, LOOP_TYPES)):
                for node in ast.walk(loop):
                    if (
                        isinstance(node, ast.Call)
                        and isinstance(node.func, ast.Attribute)
                        and node.func.attr in ("append", "extend", "add", "insert")
                    ):
                        grows = True
                        break
                if grows:
                    break

        if grows:
            return (
                "The code builds a list, set or dictionary that can grow with "
                "the input, so extra memory is about O(n)."
            )
        return (
            "The code only uses a fixed number of variables, so the extra "
            "memory is O(1) (constant)."
        )

    def _complexity_block(self, tree, analysis, explanation, kind):
        """Display analyzer complexity metrics without mixing them with prose."""

        content = []
        complexity = self._complexity_data(analysis, explanation)

        if not isinstance(complexity, dict):
            complexity = {}

        if kind == "time":

            estimated = complexity.get("estimated_time_complexity")

            if estimated:
                content.append(
                    self._paragraph(
                        f"Estimated time complexity: {estimated}."
                    )
                )
            else:
                content.append(
                    self._paragraph(self._time_text(tree))
                )

            loop_count = complexity.get("total_loops")
            loop_depth = complexity.get("maximum_loop_depth")

            if loop_count is not None:
                content.append(
                    self._list_item(f"Total loops: {loop_count}")
                )

            if loop_depth is not None:
                content.append(
                    self._list_item(
                        f"Maximum loop nesting depth: {loop_depth}"
                    )
                )

            cyclomatic = complexity.get("cyclomatic_complexity")

            if cyclomatic is not None:
                content.append(
                    self._list_item(
                        f"Program cyclomatic complexity: {cyclomatic}"
                    )
                )

            function_complexity = complexity.get(
                "function_complexity", {}
            )

            if isinstance(function_complexity, dict) and function_complexity:
                content.append(
                    self._heading("Per-function complexity")
                )

                for name, details in function_complexity.items():

                    if not isinstance(details, dict):
                        continue

                    value = details.get("cyclomatic_complexity")

                    if value is not None:
                        content.append(
                            self._list_item(
                                f"{name}: cyclomatic complexity {value}"
                            )
                        )

        elif kind == "space":

            content.append(
                self._paragraph(
                    "The integrated analyzer does not currently provide "
                    "a complete, verified space-complexity estimate."
                )
            )

            content.append(
                self._paragraph(
                    "Actual memory usage depends on data structures, "
                    "object allocations, input size and recursion."
                )
            )

        return content

    def _time_complexity(self, tree, analysis, explanation):
        content = [
            self._paragraph(
                "Time complexity describes how the running time of a program "
                "grows as the size of its input (n) grows."
            )
        ]
        content += self._complexity_block(tree, analysis, explanation, "time")
        content.append(
            self._paragraph(
                "Common categories, from fastest to slowest growth: O(1) "
                "constant, O(log n) logarithmic, O(n) linear, O(n log n) and "
                "O(n^2) quadratic."
            )
        )
        return self._section(11, content)

    def _space_complexity(self, tree, analysis, explanation):
        content = [
            self._paragraph(
                "Space complexity describes how much extra memory a program "
                "needs as the size of its input (n) grows."
            )
        ]
        content += self._complexity_block(tree, analysis, explanation, "space")
        content.append(
            self._paragraph(
                "O(1) means the memory needed stays fixed. O(n) means it "
                "grows in step with the input size."
            )
        )
        return self._section(12, content)

    # =========================================================
    # SECTION 13: CONTROL FLOW GRAPH
    # =========================================================

    def _find_visualizer_class(self):
        for module_name in (
            "analyzer.cfg_visualizer",
            "analyzer.visualizer",
            "explainer.cfg_visualizer",
            "explainer.visualizer",
        ):
            try:
                module = importlib.import_module(module_name)
            except ImportError:
                continue
            cls = getattr(module, "CFGVisualizer", None)
            if cls is not None:
                return cls
        return None

    def _cfg_section(self, analysis):
        content = [
            self._paragraph(
                "A Control Flow Graph (CFG) is a picture of every path the "
                "program can take. Each box is a block of code and each arrow "
                "shows where execution can go next."
            )
        ]

        cfg_results = self._get(analysis, "cfg", {})

        # Remove PNGs from earlier runs so only this program's graphs appear.
        self.cfg_directory.mkdir(parents=True, exist_ok=True)
        for old in self.cfg_directory.glob("*.png"):
            try:
                old.unlink()
            except OSError:
                log.warning("Could not delete old CFG image %s", old)

        if cfg_results:
            visualizer_class = self._find_visualizer_class()
            if visualizer_class is None:
                log.warning("No CFGVisualizer class found")
            else:
                try:
                    visualizer = visualizer_class()
                    if hasattr(visualizer, "visualize_program"):
                        visualizer.visualize_program(cfg_results)
                except Exception:
                    log.exception("CFG visualization failed")

        images = sorted(self.cfg_directory.glob("*.png"))

        if not images:
            content.append(
                self._paragraph("No flowchart could be generated for this code.")
            )
            return self._section(13, content)

        content.append(self._heading("Control flow diagrams"))

        for path in images:
            name = path.stem.replace("_", " ").title()
            content.append(
                self._paragraph(f"Control flow diagram: {name}.")
            )
            try:
                data = base64.b64encode(path.read_bytes()).decode("ascii")
            except OSError:
                log.exception("Could not read %s", path)
                continue
            content.append(
                self._block(
                    "image",
                    "data:image/png;base64," + data,
                    name=name,
                    path=str(path),
                )
            )

        content.append(
            self._paragraph(
                "Read each diagram from the top: straight arrows are steps "
                "that run one after another, splits are decisions, and "
                "arrows going back up are loops."
            )
        )

        return self._section(13, content)


# =============================================================
# PUBLIC HELPERS
# =============================================================

def generate_report(
    source_code,
    analysis_result=None,
    analysis_results=None,
    explanation=None,
    prediction=None,
    **kwargs,
):
    """Module-level wrapper around ReportGenerator.generate_report."""
    return ReportGenerator().generate_report(
        source_code=source_code,
        analysis_result=analysis_result,
        analysis_results=analysis_results,
        explanation=explanation,
        prediction=prediction,
        **kwargs,
    )


def print_report(report):
    """Plain-text printer for testing. Reads the 'text' key of every block."""
    print(report["title"])
    for section in report["sections"]:
        print("\n" + "=" * 70)
        print(f"SECTION {section['number']}: {section['title'].upper()}")
        print("=" * 70)
        for block in section["content"]:
            kind, text = block["type"], block["text"]
            if kind == "heading":
                print(f"\n## {text}")
            elif kind == "list":
                print(f"  - {text.strip()}")
            elif kind == "code":
                print(text)
            elif kind == "image":
                print(f"[IMAGE: {block.get('name', '')}] {block.get('path', '')}")
            else:
                print(text)
    if report.get("warnings"):
        print("\nWARNINGS:")
        for warning in report["warnings"]:
            print(" -", warning)