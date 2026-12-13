#!/usr/bin/env python3
# Prints an aggregate test count and every skipped test with its reason, read
# from the surefire/failsafe XML reports, so the totals are the last thing in
# the job log. Added by the sealed build; it does not run or alter any test.
import glob
import os
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict

root = sys.argv[1] if len(sys.argv) > 1 else "."
reports = sorted(
    glob.glob(os.path.join(root, "**/target/surefire-reports/TEST-*.xml"), recursive=True)
    + glob.glob(os.path.join(root, "**/target/failsafe-reports/TEST-*.xml"), recursive=True)
)

totals = defaultdict(int)
per_module = defaultdict(lambda: defaultdict(int))
skipped = defaultdict(list)
failed = []

for path in reports:
    module = path.split("/target/")[0].lstrip("./") or "."
    try:
        tree = ET.parse(path)
    except ET.ParseError as exc:
        print(f"WARN: cannot parse {path}: {exc}")
        continue
    for case in tree.getroot().iter("testcase"):
        name = f"{case.get('classname', '?')}#{case.get('name', '?')}"
        totals["run"] += 1
        per_module[module]["run"] += 1
        skip = case.find("skipped")
        if skip is not None:
            reason = (skip.get("message") or (skip.text or "").strip() or "no reason given").splitlines()[0][:200]
            skipped[reason].append(name)
            totals["skipped"] += 1
            per_module[module]["skipped"] += 1
        elif case.find("failure") is not None or case.find("error") is not None:
            failed.append(name)
            totals["failed"] += 1
            per_module[module]["failed"] += 1
        else:
            totals["passed"] += 1
            per_module[module]["passed"] += 1

print("=" * 72)
print(f"Per-module test results ({len(reports)} report files):")
for module in sorted(per_module):
    m = per_module[module]
    print(f"  {module}: run={m['run']} passed={m['passed']} failed={m['failed']} skipped={m['skipped']}")
print("=" * 72)
print(f"Skipped tests by reason ({totals['skipped']} skipped):")
for reason, names in sorted(skipped.items(), key=lambda kv: -len(kv[1])):
    shown = ", ".join(names[:6])
    more = f" (+{len(names) - 6} more)" if len(names) > 6 else ""
    print(f"  SKIPPED x{len(names)} reason: {reason} :: {shown}{more}")
if failed:
    print("Failed tests:")
    for name in failed:
        print(f"  FAILED {name}")
print("=" * 72)
print(
    f"TEST SUMMARY: Tests run: {totals['run']}, Passed: {totals['passed']}, "
    f"Failures/Errors: {totals['failed']}, Skipped: {totals['skipped']}"
)
