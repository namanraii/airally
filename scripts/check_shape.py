#!/usr/bin/env python3
"""Fail when a source file or function outgrows the code-quality budget."""

import ast
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "backend" / "src"
MAX_FILE = 250
MAX_FUNCTION = 40


def main() -> int:
    problems: list[str] = []
    for path in sorted(SRC.rglob("*.py")):
        text = path.read_text()
        lines = text.splitlines()
        if len(lines) > MAX_FILE:
            problems.append(f"{path.relative_to(ROOT)} has {len(lines)} lines")
        if "TODO" in text or "FIXME" in text:
            problems.append(f"{path.relative_to(ROOT)} contains TODO or FIXME")
        tree = ast.parse(text)
        for node in ast.walk(tree):
            if isinstance(node, ast.ExceptHandler) and node.type is None:
                problems.append(f"{path.relative_to(ROOT)}:{node.lineno} bare except")
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            length = (node.end_lineno or node.lineno) - node.lineno + 1
            if length > MAX_FUNCTION:
                problems.append(f"{path.relative_to(ROOT)}:{node.lineno} {node.name} is {length} lines")
            if not node.name.startswith("_") and "Why" not in (ast.get_docstring(node) or ""):
                problems.append(f"{path.relative_to(ROOT)}:{node.lineno} {node.name} has no why docstring")
    if problems:
        print("\n".join(problems), file=sys.stderr)
        return 1
    print(f"Shape check passed ({MAX_FILE} line files, {MAX_FUNCTION} line functions)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
