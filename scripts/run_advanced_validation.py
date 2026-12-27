import json
import subprocess
import sys
from pathlib import Path
from datetime import datetime


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EXAMPLES_DIR = PROJECT_ROOT / "examples"
MAIN_FILE = PROJECT_ROOT / "main.py"

OUTPUT_DIR = PROJECT_ROOT / "outputs" / "validation"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

SCENARIOS = [
    f"advanced_validation_{i:02d}.py"
    for i in range(1, 13)
]

SCENARIOS.append("control_slicing_validation.py")


REQUIRED_SECTIONS = [
    "STRUCTURAL ANALYSIS",
    "DATA FLOW ANALYSIS",
    "INTERPROCEDURAL ANALYSIS",
    "POINTS-TO ANALYSIS",
    "OBJECT MUTATION ANALYSIS",
    "ADVANCED DATA FLOW ANALYSIS",
    "CONTROL FLOW ANALYSIS",
    "COMPLEXITY ANALYSIS",
    "CONTROL FLOW GRAPH",
    "CFG-BASED DATA FLOW ANALYSIS",
    "CONTROL DEPENDENCY ANALYSIS",
    "PROGRAM SLICING ANALYSIS",
    "CODE QUALITY ANALYSIS",
]


# --------------------------------------------------
# SCENARIO-SPECIFIC SEMANTIC CHECKS
# --------------------------------------------------

def semantic_checks(filename, output):

    checks = []

    if filename == "advanced_validation_02.py":

        checks.append({
            "name": "Object mutation events detected",
            "passed": "TOTAL MUTATIONS: 16" in output
        })

        checks.append({
            "name": "Employee object detected",
            "passed": "Employee@" in output
        })

        checks.append({
            "name": "Address object detected",
            "passed": "Address@" in output
        })

        checks.append({
            "name": "Points-to solver converged",
            "passed": "'converged': True" in output
        })

    elif filename == "control_slicing_validation.py":

        checks.append({
            "name": "Both branch assignments included in slicing",
            "passed": (
                "Line 6" in output
                and "Line 8" in output
            )
        })

        checks.append({
            "name": "Control dependency detected",
            "passed": "total_control_dependencies: 2" in output
        })

        checks.append({
            "name": "Expected backward slice variables detected",
            "passed": (
                "Variables: ['bonus', 'final_salary', "
                "'performance_score', 'salary']" in output
            )
        })

        checks.append({
            "name": "Expected backward slice lines detected",
            "passed": "Lines: [1, 3, 5, 6, 8, 10]" in output
        })

    return checks


# --------------------------------------------------
# RUN ONE SCENARIO
# --------------------------------------------------

def run_scenario(filename):

    file_path = EXAMPLES_DIR / filename

    result = {
        "scenario": filename,
        "execution": "FAIL",
        "sections_found": [],
        "missing_sections": [],
        "semantic_checks": [],
        "errors": [],
        "return_code": None,
    }

    if not file_path.exists():

        result["errors"].append("Scenario file not found.")
        return result, ""

    try:

        process = subprocess.run(
            [
                sys.executable,
                str(MAIN_FILE),
                str(file_path)
            ],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120
        )

        output = process.stdout + "\n" + process.stderr

        result["return_code"] = process.returncode

        if process.returncode != 0:

            result["errors"].append(
                f"Process exited with code {process.returncode}"
            )

        if "Code parsed successfully!" not in process.stdout:

            result["errors"].append("Python parsing did not succeed.")

        for section in REQUIRED_SECTIONS:

            if section in process.stdout:
                result["sections_found"].append(section)
            else:
                result["missing_sections"].append(section)

        checks = semantic_checks(filename, process.stdout)

        result["semantic_checks"] = checks

        if (
            process.returncode == 0
            and "Code parsed successfully!" in process.stdout
            and not result["missing_sections"]
        ):

            result["execution"] = "PASS"

        else:

            result["execution"] = "FAIL"

        # Save individual scenario output
        output_file = OUTPUT_DIR / filename.replace(".py", "_output.txt")
        output_file.write_text(output, encoding="utf-8")

        return result, output

    except subprocess.TimeoutExpired:

        result["errors"].append("Scenario exceeded 120-second timeout.")

    except Exception as error:

        result["errors"].append(str(error))

    return result, ""


# --------------------------------------------------
# CONSOLIDATED VALIDATION
# --------------------------------------------------

def main():

    print("\n" + "=" * 75)
    print("D*CODE CONSOLIDATED ADVANCED VALIDATION")
    print("=" * 75)

    print(f"\nProject: {PROJECT_ROOT}")
    print(f"Scenarios: {len(SCENARIOS)}")

    results = []

    for index, filename in enumerate(SCENARIOS, start=1):

        print(f"\n[{index}/{len(SCENARIOS)}] Running {filename}")

        result, output = run_scenario(filename)

        results.append(result)

        print(f"Execution: {result['execution']}")
        print(
            f"Sections: {len(result['sections_found'])}"
            f"/{len(REQUIRED_SECTIONS)}"
        )

        if result["semantic_checks"]:

            passed = sum(
                check["passed"]
                for check in result["semantic_checks"]
            )

            total = len(result["semantic_checks"])

            print(f"Semantic checks: {passed}/{total}")

        if result["errors"]:

            for error in result["errors"]:
                print(f"ERROR: {error}")

        if result["missing_sections"]:

            print("Missing sections:")

            for section in result["missing_sections"]:
                print(f"  - {section}")

    # --------------------------------------------------
    # FINAL SUMMARY
    # --------------------------------------------------

    execution_passed = sum(
        result["execution"] == "PASS"
        for result in results
    )

    execution_failed = len(results) - execution_passed

    semantic_checks = [
        check
        for result in results
        for check in result["semantic_checks"]
    ]

    semantic_passed = sum(
        check["passed"]
        for check in semantic_checks
    )

    print("\n" + "=" * 75)
    print("CONSOLIDATED VALIDATION SUMMARY")
    print("=" * 75)

    print(f"\nTotal scenarios: {len(results)}")
    print(f"Execution passed: {execution_passed}")
    print(f"Execution failed: {execution_failed}")

    print(
        f"Semantic checks passed: "
        f"{semantic_passed}/{len(semantic_checks)}"
    )

    print("\nSCENARIO RESULTS:")

    for result in results:

        print(
            f"{result['scenario']:<40}"
            f"{result['execution']:<10}"
        )

    # --------------------------------------------------
    # SAVE JSON REPORT
    # --------------------------------------------------

    report = {
        "project": "D*CODE",
        "validation_type": "Consolidated Advanced Validation",
        "timestamp": datetime.now().isoformat(),
        "total_scenarios": len(results),
        "execution_passed": execution_passed,
        "execution_failed": execution_failed,
        "semantic_checks_passed": semantic_passed,
        "semantic_checks_total": len(semantic_checks),
        "results": results,
    }

    report_path = OUTPUT_DIR / "advanced_validation_report.json"

    report_path.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("\nREPORT SAVED:")
    print(report_path)

    print("\nINDIVIDUAL OUTPUTS:")
    print(OUTPUT_DIR)

    print("\n" + "=" * 75)


if __name__ == "__main__":
    main()