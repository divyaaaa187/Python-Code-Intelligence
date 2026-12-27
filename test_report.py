import logging
logging.basicConfig(level=logging.INFO)

from report_generator import generate_report, print_report  # change path if the file lives elsewhere (e.g. explainer.report_generator)

SAMPLES = {
    "loop_function": """
def calculate(numbers, factor=2):
    total = 0
    for n in numbers:
        if n > 0:
            total += n * factor
    return total

print(calculate([1, -2, 3]))
""",
    "recursion": """
def fact(n):
    if n <= 1:
        return 1
    return n * fact(n - 1)

print(fact(5))
""",
    "plain_script": """
name = input("Name: ")
print("Hello", name)
""",
}

for label, code in SAMPLES.items():
    print("\n" + "#" * 70 + "\nTEST:", label + "\n" + "#" * 70)
    report = generate_report(code, analysis_results={})
    assert len(report["sections"]) == 13, "expected 13 sections"
    print_report(report)
    print("\nWARNINGS:", report["warnings"] or "none")
    assert not report["warnings"], "placeholder or empty text found"

print("\nALL TESTS PASSED")
