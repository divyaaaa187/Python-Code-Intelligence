import sys
from pathlib import Path

from engine.analysis_engine import AnalysisEngine
from analyzer.visualizer import CFGVisualizer
from analyzer.integrated_engine import IntegratedAnalysisEngine


# --------------------------------------------------
# INPUT PYTHON CODE
# --------------------------------------------------

code = """
def calculate(numbers):

    total = 0

    for number in numbers:
        total += number

    total = total * 2

    return total


numbers = [10, 20, 30]

answer = calculate(numbers)
"""

# --------------------------------------------------
# COMMAND-LINE FILE INPUT
# --------------------------------------------------

if len(sys.argv) > 1:

    input_file = Path(sys.argv[1])

    if not input_file.exists():
        print(f"\nError: File not found: {input_file}")
        sys.exit(1)

    if not input_file.is_file():
        print(f"\nError: Not a valid file: {input_file}")
        sys.exit(1)

    if input_file.suffix != ".py":
        print("\nError: Please provide a Python (.py) file.")
        sys.exit(1)

    code = input_file.read_text(encoding="utf-8")

    print(f"\nAnalyzing file: {input_file.resolve()}")

else:

    print("\nNo input file provided. Using default Python code.")


# --------------------------------------------------
# INTEGRATED ANALYSIS ENGINE
# --------------------------------------------------

engine = IntegratedAnalysisEngine()

analysis_results = engine.analyze(code)

if analysis_results.get("analysis_status") == "failed":

    print("\nAnalysis failed:")
    print(analysis_results.get("error"))
    sys.exit(1)


# --------------------------------------------------
# RETRIEVE ANALYZER RESULTS
# --------------------------------------------------

structure_results = engine.get_result("structure")
data_flow_results = engine.get_result("data_flow")
points_to_results = engine.get_result("points_to")
object_mutation_results = engine.get_result("object_mutations")
advanced_data_flow_results = engine.get_result("advanced_data_flow")
interprocedural_results = engine.get_result("interprocedural")
control_flow_results = engine.get_result("control_flow")
complexity_results = engine.get_result("complexity")
cfg_results = engine.get_result("cfg")
cfg_data_flow_results = engine.get_result("cfg_data_flow")
control_dependency_results = engine.get_result("control_dependencies")
program_slicing_results = engine.get_result("program_slicing")
quality_results = engine.get_result("quality")

program_slicing_analyzer = engine.program_slicing_analyzer

print("\nCode parsed and analyzed successfully!")

print("\nINTEGRATED ENGINE SUMMARY:")
print(engine.get_summary())


# --------------------------------------------------
# STRUCTURAL ANALYSIS
# --------------------------------------------------

print("\n========== D*CODE STRUCTURAL ANALYSIS ==========")

for category, information in structure_results.items():

    print(f"\n{category.upper().replace('_', ' ')}:")

    if isinstance(information, dict):

        for key, value in information.items():
            print(f"  {key}: {value}")

    else:

        for item in information:
            print(f"  - {item}")


# --------------------------------------------------
# DATA FLOW ANALYSIS
# --------------------------------------------------

print("\n========== D*CODE DATA FLOW ANALYSIS ==========")

for category, information in data_flow_results.items():

    print(f"\n{category.upper().replace('_', ' ')}:")

    if isinstance(information, dict):

        for key, value in information.items():
            print(f"  {key}: {value}")

    else:

        for item in information:
            print(f"  - {item}")


# --------------------------------------------------
# INTERPROCEDURAL ANALYSIS
# --------------------------------------------------

print("\n========== D*CODE INTERPROCEDURAL ANALYSIS ==========")

print("\nFUNCTION CALL GRAPH:")

for function, calls in interprocedural_results["call_graph"].items():
    print(f"  {function} calls: {calls}")

print("\nCALL EDGES:")

for edge in interprocedural_results["call_edges"]:
    print(f"  {edge['caller']} -> {edge['callee']}")

print("\nINTERPROCEDURAL DEPENDENCIES:")

for dependency in interprocedural_results["interprocedural_dependencies"]:

    print(f"\nFUNCTION: {dependency['function']}")
    print(f"  CALLER SCOPE: {dependency['caller_scope']}")
    print(f"  CALLEE SCOPE: {dependency['callee_scope']}")
    print(f"  PARAMETER MAPPING: {dependency['parameter_bindings']}")
    print(f"  RETURN DEPENDS ON: {dependency['return_dependencies']}")


print("\n========== COMPLETE VARIABLE DEPENDENCY CHAINS ==========")

for item in interprocedural_results["variable_dependency_chains"]:

    print(f"\nVARIABLE: {item['variable']}")
    print(f"  SCOPE: {item['scope']}")
    print(f"  DIRECT DEPENDENCIES: {item['direct_dependencies']}")
    print(f"  COMPLETE DEPENDENCIES: {item['complete_dependencies']}")


# --------------------------------------------------
# POINTS-TO ANALYSIS
# --------------------------------------------------

print("\n========== D*CODE POINTS-TO ANALYSIS ==========")

print("\nABSTRACT OBJECTS:")

for obj in points_to_results["objects"]:

    print(f"\n  OBJECT: {obj['object_id']}")
    print(f"  CLASS: {obj['class_name']}")
    print(f"  ALLOCATION LINE: {obj['allocation_line']}")
    print(f"  KIND: {obj['kind']}")


print("\nVARIABLE POINTS-TO SETS:")

for item in points_to_results["variable_points_to"]:

    print(f"\n  SCOPE: {item['scope']}")
    print(f"  VARIABLE: {item['variable']}")
    print(f"  POINTS TO: {item['points_to']}")


print("\nOBJECT FIELD POINTS-TO SETS:")

for item in points_to_results["field_points_to"]:

    print(f"\n  OBJECT: {item['object']}")
    print(f"  FIELD: {item['field']}")
    print(f"  POINTS TO: {item['points_to']}")


print("\nCOLLECTION ELEMENTS:")

for item in points_to_results["collection_elements"]:

    print(f"\n  COLLECTION: {item['collection']}")
    print(f"  OBJECT REFERENCES: {item['object_references']}")
    print(f"  PRIMITIVE VALUES: {item['primitive_values']}")


print("\nRESOLVED METHOD AND FUNCTION CALLS:")

for item in points_to_results["call_resolutions"]:

    print(
        f"\n  {item.get('caller_scope', 'Unknown')} -> "
        f"{item.get('expression', 'Unknown')}"
    )

    print(f"  CALLEE: {item.get('callee_scope', 'Unresolved')}")
    print(f"  RECEIVERS: {item.get('receiver_objects', [])}")
    print(f"  RESOLVED: {item.get('resolved', False)}")


print("\nUNSUPPORTED OPERATIONS:")

for item in points_to_results["unsupported_operations"]:
    print(f"  {item}")


print("\nSOLVER INFORMATION:")
print(points_to_results["solver"])


# --------------------------------------------------
# OBJECT MUTATION ANALYSIS
# --------------------------------------------------

print("\n========== OBJECT MUTATION ANALYSIS ==========")

print(f"\nTOTAL MUTATIONS: {object_mutation_results['total_mutations']}")
print(f"MUTATED OBJECTS: {object_mutation_results['mutated_objects']}")

print("\nMUTATION EVENTS:")

for event in object_mutation_results["mutation_events"]:

    print(f"\n  OBJECT: {event['object']}")
    print(f"  RECEIVER: {event['receiver']}")
    print(f"  ATTRIBUTE: {event['attribute']}")
    print(f"  OPERATION: {event['operation']}")
    print(f"  VALUE: {event['value']}")
    print(f"  SCOPE: {event['scope']}")
    print(f"  LINE: {event['line']}")
    print(f"  ALIASES: {event['aliases']}")


print("\nMUTATION HISTORY:")

for item in object_mutation_results["mutation_history"]:

    print(f"\n  OBJECT: {item['object']}")

    for mutation in item["mutations"]:

        print(
            f"    Line {mutation['line']}: "
            f"{mutation['receiver']}."
            f"{mutation['attribute']} "
            f"{mutation['operation']} "
            f"{mutation['value']}"
        )


# --------------------------------------------------
# ADVANCED DATA FLOW ANALYSIS
# --------------------------------------------------

print("\n========== ADVANCED DATA FLOW ANALYSIS ==========")

stats = advanced_data_flow_results["statistics"]

print("\nSTATISTICS:")

for key, value in stats.items():
    print(f"  {key}: {value}")

print("\nDEFINITIONS:")

for item in advanced_data_flow_results["definitions"]:
    print(" ", item)

print("\nUSE-DEF CHAINS:")

for item in advanced_data_flow_results["use_def_chains"]:
    print(" ", item)

print("\nDEF-USE CHAINS:")

for item in advanced_data_flow_results["def_use_chains"]:
    print(" ", item)

print("\nUNDEFINED VARIABLE USES:")

for item in advanced_data_flow_results["undefined_uses"]:
    print(" ", item)


# --------------------------------------------------
# LEXICAL VARIABLE RESOLUTION
# --------------------------------------------------

print("\n========== LEXICAL VARIABLE RESOLUTION ==========")

for item in data_flow_results["variable_resolutions"]:

    print(f"\nVARIABLE: {item['variable']}")
    print(f"    Access Scope: {item['access_scope']}")
    print(f"    Binding Scope: {item['binding_scope']}")
    print(f"    Resolution: {item['resolution']}")


print("\n========== D*CODE VARIABLE VERSION HISTORY ==========")

for version in data_flow_results["variable_version_history"]:
    print("  -", version)


# --------------------------------------------------
# CONTROL FLOW ANALYSIS
# --------------------------------------------------

print("\n========== D*CODE CONTROL FLOW ANALYSIS ==========")

for category, information in control_flow_results.items():

    print(f"\n{category.upper().replace('_', ' ')}:")

    for item in information:
        print(f"  - {item}")


# --------------------------------------------------
# COMPLEXITY ANALYSIS
# --------------------------------------------------

print("\n========== D*CODE COMPLEXITY ANALYSIS ==========")

for category, information in complexity_results.items():

    print(f"\n{category.upper().replace('_', ' ')}:")

    if isinstance(information, dict):

        for key, value in information.items():
            print(f"  {key}: {value}")

    else:
        print(f"  {information}")


# --------------------------------------------------
# CONTROL FLOW GRAPH
# --------------------------------------------------

print("\n========== D*CODE CONTROL FLOW GRAPH ==========")

for graph_name, graph in cfg_results.items():

    if graph_name == "main":
        print("\nMAIN PROGRAM")

    else:
        print("\nFUNCTION GRAPHS")

    if graph_name == "functions":

        for function_name, function_graph in graph.items():

            print(f"\nFunction: {function_name}")
            print(f"Entry Block: {function_graph['entry']}")

            for block_id, details in function_graph["nodes"].items():

                print(f"\n{block_id}: {details['statement']}")

                for edge in details["successors"]:
                    print(f"    {edge['branch']} -> {edge['target']}")

    else:

        print(f"Entry Block: {graph['entry']}")

        for block_id, details in graph["nodes"].items():

            print(f"\n{block_id}: {details['statement']}")

            for edge in details["successors"]:
                print(f"    {edge['branch']} -> {edge['target']}")


# --------------------------------------------------
# CFG VISUALIZATION
# --------------------------------------------------

print("\n========== D*CODE CFG VISUALIZATION ==========")

visualizer = CFGVisualizer()
visualizer.visualize_program(cfg_results)


# --------------------------------------------------
# CFG-BASED DATA FLOW
# --------------------------------------------------

print("\n========== CFG-BASED DATA FLOW ANALYSIS ==========")

stats = cfg_data_flow_results["statistics"]

print("\nSTATISTICS:")

for key, value in stats.items():
    print(f"  {key}: {value}")

print("\nDEFINITIONS:")

for definition in cfg_data_flow_results["definitions"]:

    print(
        f"  {definition['id']} | "
        f"{definition['variable']} | "
        f"Scope: {definition['scope']} | "
        f"Line: {definition['line']} | "
        f"Block: {definition['block']}"
    )

for graph_name, result in cfg_data_flow_results["graphs"].items():

    print(f"\n{'=' * 60}")
    print(f"GRAPH: {graph_name}")
    print(f"Iterations: {result['iterations']}")

    print("\nPREDECESSORS:")

    for block, predecessors in result["predecessors"].items():
        print(f"  {block}: {predecessors}")

    print("\nGEN SETS:")

    for block, definitions in result["GEN"].items():
        print(f"  {block}: {definitions}")

    print("\nKILL SETS:")

    for block, definitions in result["KILL"].items():
        print(f"  {block}: {definitions}")

    print("\nREACHING DEFINITIONS:")

    for block, values in result["reaching_definitions"].items():

        print(f"  {block}:")
        print(f"    IN : {values['IN']}")
        print(f"    OUT: {values['OUT']}")


print("\nUSE-DEF CHAINS:")

for chain in cfg_data_flow_results["use_def_chains"]:
    print(f"  {chain}")

print("\nDEF-USE CHAINS:")

for chain in cfg_data_flow_results["def_use_chains"]:
    print(f"  {chain}")


# --------------------------------------------------
# CONTROL DEPENDENCY ANALYSIS
# --------------------------------------------------

print("\n========== CONTROL DEPENDENCY ANALYSIS ==========")

print("\nSTATISTICS:")

for key, value in control_dependency_results["statistics"].items():
    print(f"  {key}: {value}")

print("\nCONTROL DEPENDENCIES:")

for dependency in control_dependency_results["control_dependencies"]:

    print(
        f"  Line {dependency['controller_line']} "
        f"({dependency['controller_expression']})"
        f" -> Line {dependency['controlled_line']}"
    )


# --------------------------------------------------
# PROGRAM SLICING
# --------------------------------------------------

print("\n========== PROGRAM SLICING ANALYSIS ==========")

print("\nSTATISTICS:")

for key, value in program_slicing_results["statistics"].items():
    print(f"  {key}: {value}")

dependency_graph = program_slicing_results["dependency_graph"]

print("\nDEPENDENCY GRAPH:")
print(f"  Nodes: {dependency_graph['total_nodes']}")
print(f"  Edges: {dependency_graph['total_edges']}")


# --------------------------------------------------
# DYNAMIC PROGRAM SLICING INTERFACE
# --------------------------------------------------

program_slicing_analyzer = engine.program_slicing_analyzer

print("\n========== AVAILABLE SLICING TARGETS ==========")

available_targets = program_slicing_analyzer.discover_targets()

if available_targets:

    print(
        f"\n{'VARIABLE':<22}"
        f"{'DEFINITION LINES':<25}"
        f"{'USE LINES'}"
    )

    print("-" * 75)

    for target in available_targets:

        variable = target["variable"]

        definitions = ", ".join(
            map(str, target["definition_lines"])
        )

        uses = ", ".join(
            map(str, target["use_lines"])
        )

        print(
            f"{variable:<22}"
            f"{definitions:<25}"
            f"{uses}"
        )

else:

    print("\nNo slicing targets found.")


# --------------------------------------------------
# INTERACTIVE SLICING QUERY
# --------------------------------------------------

if sys.stdin.isatty() and available_targets:

    print("\n========== PROGRAM SLICING QUERY ==========")

    target_variable = input(
        "\nEnter variable name (or press Enter to skip): "
    ).strip()

    if target_variable:

        line_input = input(
            "Enter definition line (or press Enter for automatic resolution): "
        ).strip()

        target_line = (
            int(line_input)
            if line_input
            else None
        )

        direction = input(
            "Direction (backward/forward): "
        ).strip().lower()

        if not direction:
            direction = "backward"

        try:

            slicing_result = program_slicing_analyzer.slice(
                target_variable=target_variable,
                target_line=target_line,
                direction=direction
            )

            if slicing_result["status"] == "success":

                print(
                    f"\n========== {direction.upper()} SLICE =========="
                )

                print(
                    f"Target: {slicing_result['target_variable']}"
                )

                print(
                    f"Target Line: {slicing_result['target_line']}"
                )

                print("\nRELEVANT VARIABLES:")

                for variable in slicing_result["variables"]:
                    print(f"  - {variable}")

                print("\nRELEVANT SOURCE LINES:")

                for line in slicing_result["lines"]:
                    print(f"  - Line {line}")

                print(
                    "\nTotal Relevant Definitions:",
                    slicing_result["total_definitions"]
                )

                print("\nCONTROL LINES:")

                for line in slicing_result["control_lines"]:
                    print(f"  - Line {line}")

            elif slicing_result["status"] == "ambiguous":

                print("\nMultiple definitions found.")

                print(slicing_result["message"])

                for candidate in slicing_result["candidates"]:
                    print(
                        f"  Variable: {candidate['variable']}, "
                        f"Line: {candidate['line']}, "
                        f"Scope: {candidate['scope']}"
                    )

            else:

                print("\nSlicing query could not be resolved.")

                print(slicing_result["message"])

                if slicing_result.get(
                    "available_definition_lines"
                ):

                    print(
                        "Available definition lines:",
                        slicing_result[
                            "available_definition_lines"
                        ]
                    )

        except ValueError as error:

            print("\nInvalid slicing query:", error)


# --------------------------------------------------
# CODE QUALITY ANALYSIS
# --------------------------------------------------

print("\n========== D*CODE CODE QUALITY ANALYSIS ==========")

print("\nDIAGNOSTICS:")

if quality_results["diagnostics"]:

    for issue in quality_results["diagnostics"]:

        print(f"\n  CATEGORY: {issue['category']}")
        print(f"  NAME: {issue['name']}")
        print(f"  MESSAGE: {issue['message']}")
        print(f"  LINE: {issue['line']}")
        print(f"  SEVERITY: {issue['severity']}")

else:

    print("  No quality issues detected.")


print("\nQUALITY SUMMARY:")

for category, count in quality_results["summary"].items():
    print(f"  {category}: {count}")

print(f"\nTOTAL ISSUES: {quality_results['total_issues']}")

print("\n" + "=" * 70)
print("D*CODE ANALYSIS COMPLETED")
print("=" * 70)