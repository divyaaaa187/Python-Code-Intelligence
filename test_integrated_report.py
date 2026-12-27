import logging
logging.basicConfig(level=logging.INFO)
from analyzer.integrated_engine import IntegratedAnalysisEngine
from explainer.report_generator import generate_report, print_report


sample_code = """
def calculate(numbers):
    total = 0

    for number in numbers:
        if number > 0:
            total += number

    return total


result = calculate([10, -5, 20])
print(result)
"""


# Step 1: Run all analyzers
engine = IntegratedAnalysisEngine()

analysis_results = engine.analyze(sample_code)

print("\nANALYSIS COMPLETED")


# Step 2: Generate report using actual analyzer results
report = generate_report(
    sample_code,
    analysis_result=analysis_results
)

print("\nREPORT GENERATED")


# Step 3: Display report
print_report(report)

print("\nINTEGRATED REPORT TEST COMPLETED")