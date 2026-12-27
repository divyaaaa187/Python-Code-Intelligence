from analyzer.integrated_engine import IntegratedAnalysisEngine

from explainer.report_generator import generate_report
from explainer.pdf_generator import generate_pdf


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

print("Running D*CODE analysis...")

engine = IntegratedAnalysisEngine()
analysis_results = engine.analyze(sample_code)

print("Generating report...")

report = generate_report(
    sample_code,
    analysis_result=analysis_results
)

print("Generating PDF...")

pdf_path = generate_pdf(
    report,
    source_code=sample_code
)

print("\nPDF generated successfully!")
print("Location:", pdf_path)