import pytest
import yaml

from collections import defaultdict
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
REGISTRY_PATH = BASE_DIR / "test_registry.yaml"


class ScoreboardPlugin:

    def __init__(self, registry):

        self.registry = {
            test["test_id"]: test
            for test in registry["tests"]
        }

        self.results = {}

    def pytest_runtest_logreport(self, report):

        if report.when not in ("call", "setup", "teardown"):
            return

        test_id = report.nodeid

        if test_id not in self.results:
            self.results[test_id] = {
                "outcome": "PASSED",
                "failure_type": None
            }

        if report.failed:

            metadata = self.registry.get(test_id, {})

            if report.when != "call":
                failure = "CRASH"

            elif report.longrepr is not None:
                exception_name = getattr(
                    report.longrepr,
                    "reprcrash",
                    None
                )

                exception_text = (
                    exception_name.message
                    if exception_name
                    else ""
                )

                if "AssertionError" in exception_text:
                    failure = metadata.get(
                        "failure_type",
                        "WRONG_VALUE"
                    )
                else:
                    failure = "CRASH"

            else:
                failure = "CRASH"

            self.results[test_id] = {
                "outcome": "FAILED",
                "failure_type": failure
            }

        elif report.skipped:

            self.results[test_id] = {
                "outcome": "SKIPPED",
                "failure_type": None
            }


def print_scoreboard(registry, results):

    categories = defaultdict(
        lambda: defaultdict(lambda: [0, 0])
    )

    failures = defaultdict(int)

    for test_id, metadata in {
        test["test_id"]: test
        for test in registry["tests"]
    }.items():

        category = metadata["category"]
        difficulty = metadata["difficulty"]

        result = results.get(test_id)

        if result is None:
            continue

        if result["outcome"] == "SKIPPED":
            continue

        categories[category][difficulty][1] += 1

        if result["outcome"] == "PASSED":

            categories[category][difficulty][0] += 1

        else:

            failures[result["failure_type"]] += 1

    difficulties = [
        "BASIC",
        "INTERMEDIATE",
        "ADVANCED",
        "STRESS"
    ]

    print("\n")
    print("=" * 75)
    print("              D*CODE QUALITY SCOREBOARD")
    print("=" * 75)

    header = f"{'CATEGORY':<27}"

    for difficulty in difficulties:
        header += f"{difficulty:<13}"

    print(header)
    print("-" * 75)

    total_passed = 0
    total_tests = 0

    for category, scores in categories.items():

        row = f"{category:<27}"

        for difficulty in difficulties:

            passed, total = scores[difficulty]

            row += f"{passed}/{total:<11}"

            total_passed += passed
            total_tests += total

        print(row)

    print("-" * 75)

    percentage = (
        (total_passed / total_tests) * 100
        if total_tests
        else 0
    )

    print(f"\nTOTAL: {total_passed}/{total_tests}")
    print(f"PASS RATE: {percentage:.2f}%")

    print("\nFAILURE BREAKDOWN")

    if failures:

        for failure_type, count in sorted(failures.items()):
            print(f"{failure_type}: {count}")

    else:

        print("No failures!")

    print("=" * 75)


def main():

    with open(REGISTRY_PATH, "r", encoding="utf-8") as file:
        registry = yaml.safe_load(file)

    plugin = ScoreboardPlugin(registry)

    pytest.main(
        [
            "-v",
            str(BASE_DIR)
        ],
        plugins=[plugin]
    )

    print_scoreboard(
        registry,
        plugin.results
    )


if __name__ == "__main__":
    main()