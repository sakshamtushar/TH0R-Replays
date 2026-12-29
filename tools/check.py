#!/usr/bin/env python3
"""Offline checks: rule files parse, datasets load, import file is current, nothing private leaked."""
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CAMPAIGN = ROOT / "2026-12-leaderboardcoup"
errors = []

elastic = sorted((CAMPAIGN / "detections" / "elastic").glob("*.json"))
for path in elastic:
    missing = {"name", "severity", "type", "query", "false_positives"} - json.loads(path.read_text()).keys()
    if missing:
        errors.append(f"{path.name}: missing {sorted(missing)}")

expected = json.loads((ROOT / "tools" / "expected.json").read_text())
if {p.stem for p in elastic} != set(expected):
    errors.append("tools/expected.json does not list exactly the Elastic rules")

for path in (CAMPAIGN / "datasets").glob("*.jsonl"):
    for number, line in enumerate(path.read_text().splitlines(), 1):
        try:
            json.loads(line)
        except ValueError:
            errors.append(f"{path.name}:{number}: not JSON")

# Lab addresses are published as 10.0.0.x placeholders; home and tailnet ranges must not appear.
private = re.compile(r"\b192\.168\.\d+\.\d+\b|\b100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d+\.\d+\b|\.ts\.net\b"
                     r"|BEGIN [A-Z ]*PRIVATE KEY|\bgh[pousr]_[A-Za-z0-9]{30,}|\bsk-[A-Za-z0-9_-]{30,}")
tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
for name in tracked:
    if name != "tools/check.py" and private.search((ROOT / name).read_text(errors="replace")):
        errors.append(f"{name}: private address or secret pattern")

# Every relative Markdown link must resolve.
for name in tracked:
    if name.endswith(".md"):
        for link in re.findall(r"\]\((?!https?:|#)([^)#]+)", (ROOT / name).read_text()):
            if not ((ROOT / name).parent / link).exists():
                errors.append(f"{name}: broken link {link}")

for script in ("build_ndjson.py", "sigma_eval.py"):
    args = ["--check"] if script == "build_ndjson.py" else []
    if subprocess.run([sys.executable, str(ROOT / "tools" / script), *args]).returncode:
        errors.append(f"{script} failed")

for error in errors:
    print("FAIL", error)
print("all checks passed" if not errors else f"{len(errors)} problem(s)")
sys.exit(1 if errors else 0)
