#!/usr/bin/env python3
"""Split mutmut results into the functions an attempt changed and the rest of the module.

Usage: mutation-split.py RESULTS TARGET OLD_FILE NEW_FILE [-o OUTPUT.json]
  RESULTS   output of `mutmut results --all true`
  TARGET    mutated module path, e.g. app01/serializers.py
  OLD_FILE  TARGET at the attempt's start commit (an empty file if it did not exist)
  NEW_FILE  TARGET at the frozen candidate

A function counts as changed when any added or modified line of NEW_FILE falls inside it, or
when lines were deleted inside it. Mutants of other functions are reported separately: the
attempt's tests are not expected to cover them (decisions D31, D34). Prints a short summary.
"""
import argparse
import ast
import collections
import difflib
import json
import re
import sys
from pathlib import Path


def functions(source):
    """{mutmut key: (first line, last line)} for module functions and class methods."""
    spans = {}
    for node in ast.parse(source).body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            spans[f"x_{node.name}"] = (node.lineno, node.end_lineno)
        elif isinstance(node, ast.ClassDef):
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    spans[f"xǁ{node.name}ǁ{item.name}"] = (item.lineno, item.end_lineno)
    return spans


def changed_lines(old, new):
    """Line numbers of NEW that were added, modified, or border a deletion."""
    lines = set()
    sm = difflib.SequenceMatcher(None, old.splitlines(), new.splitlines(), autojunk=False)
    for tag, _i1, _i2, j1, j2 in sm.get_opcodes():
        if tag in ("replace", "insert"):
            lines.update(range(j1 + 1, j2 + 1))
        elif tag == "delete":
            lines.update({j1, j1 + 1})
    return lines


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("results", type=Path)
    ap.add_argument("target")
    ap.add_argument("old_file", type=Path)
    ap.add_argument("new_file", type=Path)
    ap.add_argument("-o", "--output", type=Path)
    a = ap.parse_args()

    new = a.new_file.read_text()
    old = a.old_file.read_text() if a.old_file.exists() else ""
    spans = functions(new)
    touched = changed_lines(old, new)
    changed = sorted(k for k, (lo, hi) in spans.items() if touched & set(range(lo, hi + 1)))

    module = a.target[:-3].replace("/", ".")
    counts = {"changed": collections.Counter(), "other": collections.Counter()}
    unmatched = []
    for line in a.results.read_text().splitlines():
        m = re.match(r"\s*(\S+?)__mutmut_\d+:\s*(.+?)\s*$", line)
        if not m:
            continue
        name, status = m.groups()
        key = name[len(module) + 1:] if name.startswith(module + ".") else name
        if key not in spans:
            unmatched.append(name)
        counts["changed" if key in changed else "other"][status] += 1

    killed, total = counts["changed"]["killed"], sum(counts["changed"].values())
    result = {
        "target": a.target,
        "changed_functions": [k.replace("ǁ", ".").removeprefix("x.").removeprefix("x_") for k in changed],
        "changed": dict(counts["changed"]),
        "other": dict(counts["other"]),
        "changed_killed_of_total": f"{killed}/{total}",
        "note": "Score before equivalence triage. Triage survivors of changed functions; mutants of other functions are outside the attempt's scope.",
        "unmatched_mutants": unmatched,
    }
    if a.output:
        a.output.write_text(json.dumps(result, indent=2) + "\n")
    print("== mutants by scope (before equivalence triage)")
    print(f"changed functions: {', '.join(result['changed_functions']) or 'none'}")
    for scope in ("changed", "other"):
        parts = ", ".join(f"{k} {v}" for k, v in sorted(counts[scope].items())) or "none"
        print(f"{scope}: {parts}")
    print(f"changed functions killed: {killed}/{total}")
    if unmatched:
        print(f"unmatched mutants: {len(unmatched)}", file=sys.stderr)


if __name__ == "__main__":
    main()
