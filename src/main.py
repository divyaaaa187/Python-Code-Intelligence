from code_analyzer import analyze_code
from algorithm_detector import detect_algorithm
from complexity_analyzer import analyze_complexity
from documentation_generator import generate_documentation
from report_generator import (
    save_text_report,
    save_pdf_report
)


def analyze_python_code(code):
    """
    Runs the complete Python code intelligence pipeline.
    """

    analysis = analyze_code(code)

    algorithm_info = detect_algorithm(code)

    complexity_info = analyze_complexity(code)

    analysis.update(algorithm_info)
    analysis.update(complexity_info)

    return analysis


def main():

    print("=" * 60)
    print("        PYTHON CODE INTELLIGENCE SYSTEM")
    print("=" * 60)

    print("\nPaste your Python code below.")
    print("When you are finished, type END on a new line.")
    print("-" * 60)

    code_lines = []

    while True:

        line = input()

        if line.strip() == "END":
            break

        code_lines.append(line)

    code = "\n".join(code_lines)

    if not code.strip():
        print("\nNo code was entered.")
        return

    print("\nAnalyzing Python code...")
    print("-" * 60)

    try:

        # STEP 1: Analyze Python code
        result = analyze_python_code(code)

        # STEP 2: Generate documentation
        documentation = generate_documentation(
            code,
            result
        )

        # STEP 3: Display documentation
        print(documentation)

        # STEP 4: Save TXT report
        text_file = save_text_report(
            documentation
        )

        # STEP 5: Save PDF report
        pdf_file = save_pdf_report(
            documentation
        )

        # STEP 6: Show generated file locations
        print("\n" + "=" * 60)
        print("          REPORTS GENERATED SUCCESSFULLY")
        print("=" * 60)

        print(f"\nTXT report: {text_file}")
        print(f"PDF report: {pdf_file}")

    except SyntaxError as error:

        print("\nInvalid Python code.")
        print(f"Syntax error: {error}")

    except Exception as error:

        print("\nAn error occurred while analyzing the code.")
        print(f"Error: {error}")


if __name__ == "__main__":
    main()