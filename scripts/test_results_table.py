# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Turn a pytest JUnit XML file into a Markdown table of every test and its result.

Usage:
    python -m pytest --junitxml=docs/reports/junit.xml
    python scripts/test_results_table.py docs/reports/junit.xml > docs/reports/test_results.md

The description column is the first line of each test's docstring, which
starts with the test case ID used in the Test Plan (for example TC-S-18).
"""

import ast
import sys
from pathlib import Path

# defusedxml refuses XML tricks such as entity expansion ("billion laughs") and
# external entities. The JUnit file is made by our own test run, but a report
# tool should still never trust a file it is given.
from defusedxml import ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent


def docstrings() -> dict[str, str]:
    found = {}
    for path in (ROOT / "tests").rglob("test_*.py"):
        module = ".".join(path.relative_to(ROOT).with_suffix("").parts)
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                doc = (ast.get_docstring(node) or "").strip().splitlines()
                found[f"{module}::{node.name}"] = doc[0] if doc else ""
    return found


def main(xml_path: str) -> None:
    docs = docstrings()
    suite = ET.parse(xml_path).getroot()
    rows, counts = [], {}
    for case in suite.iter("testcase"):
        classname, name = case.get("classname"), case.get("name")
        base = name.split("[")[0]
        level = classname.split(".")[1] if classname.count(".") >= 2 else "other"
        failed = case.find("failure") is not None or case.find("error") is not None
        skipped = case.find("skipped") is not None
        outcome = "failed" if failed else ("skipped" if skipped else "passed")
        counts.setdefault(level, {"passed": 0, "failed": 0, "skipped": 0})[outcome] += 1
        result = {"failed": "FAIL", "skipped": "SKIP"}.get(outcome, "PASS")
        rows.append((level, f"{classname.split('.')[-1]}::{name}", docs.get(f"{classname}::{base}", ""), result,
                     f"{float(case.get('time', 0)):.2f}"))
    print("# Automated test results\n")
    print(f"Generated from a real pytest run (JUnit XML). Total tests: {len(rows)}.\n")
    print("| Level | Passed | Failed | Skipped |\n|---|---|---|---|")
    for level, c in counts.items():
        print(f"| {level} | {c['passed']} | {c['failed']} | {c['skipped']} |")
    print("\n| Level | Test | Test case ID and purpose | Result | Time (s) |\n|---|---|---|---|---|")
    for row in rows:
        print("| " + " | ".join(cell.replace("|", "/") for cell in row) + " |")


if __name__ == "__main__":
    main(sys.argv[1])
