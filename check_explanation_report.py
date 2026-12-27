from engine.analysis_engine import AnalysisEngine
from analyzer.integrated_engine import IntegratedAnalysisEngine
from explainer.explain import explain_code
from explainer.report_generator import ReportGenerator

code = """
def calculate(numbers):
    total = 0

    for number in numbers:
        total += number

    total = total * 2
    return total

numbers = [10, 20, 30]
answer = calculate(numbers)

print(answer)
"""

print("\n========== RUNNING ANALYSIS ENGINE ==========")

engine = IntegratedAnalysisEngine()
engine.analyze(code)

if engine.get_summary() is None:
    raise RuntimeError("Analysis engine did not return a summary.")

analysis_results = {
    "structure": engine.get_result("structure"),
    "data_flow": engine.get_result("data_flow"),
    "points_to": engine.get_result("points_to"),
    "object_mutations": engine.get_result("object_mutations"),
    "advanced_data_flow": engine.get_result("advanced_data_flow"),
    "interprocedural": engine.get_result("interprocedural"),
    "control_flow": engine.get_result("control_flow"),
    "complexity": engine.get_result("complexity"),
    "cfg": engine.get_result("cfg"),
    "cfg_data_flow": engine.get_result("cfg_data_flow"),
    "control_dependencies": engine.get_result("control_dependencies"),
    "program_slicing": engine.get_result("program_slicing"),
    "quality": engine.get_result("quality"),
    "metadata": {
        "analyzers_executed": 14,
        "status": "completed"
    }
}

print("\n========== RUNNING NLG ENGINE ==========")

explanation = explain_code(code, analysis_results)

print("NLG explanation generated.")

print("\n========== GENERATING REPORT ==========")

generator = ReportGenerator()

report = generator.generate_report(
    source_code=code,
    analysis_result=analysis_results,
    explanation=explanation
)

sections = report.get("sections", [])

expected_titles = [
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
    "Control Flow Graph"
]

print("\n========== SECTION VALIDATION ==========")

for index, title in enumerate(expected_titles, start=1):

    if index <= len(sections):
        section = sections[index - 1]

        actual_title = section.get("title")
        blocks = section.get("content", [])

        status = (
            "PASS"
            if actual_title == title and len(blocks) > 0
            else "CHECK"
        )

        print(
            f"{index:02d}. [{status}] "
            f"{actual_title} | "
            f"{len(blocks)} content blocks"
        )

    else:
        print(f"{index:02d}. [MISSING] {title}")


print("\n========== COMPLETE REPORT CONTENT ==========")

for section in sections:

    print("\n" + "=" * 75)
    print(
        f"SECTION {section['number']}: "
        f"{section['title'].upper()}"
    )
    print("=" * 75)

    for block in section.get("content", []):

        block_type = block.get("type", "unknown")
        content = block.get("content", "")

        print(f"\n[{block_type.upper()}]")
        print(content)


print("\n========== FINAL VALIDATION ==========")

print("Expected sections:", len(expected_titles))
print("Generated sections:", len(sections))

all_present = (
    len(sections) == 13
    and all(
        sections[i].get("number") == i + 1
        and sections[i].get("title") == expected_titles[i]
        and len(sections[i].get("content", [])) > 0
        for i in range(13)
    )
)

if all_present:
    print("RESULT: ALL 13 SECTIONS GENERATED.")
else:
    print("RESULT: REPORT IS INCOMPLETE.")
