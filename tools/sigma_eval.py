#!/usr/bin/env python3
"""Run the Sigma rules over the exported events without a SIEM. Needs PyYAML.

Handles only what these rules use: equals and lists, contains, all, startswith,
endswith, re, and/or/not. It is a quick offline check, not a Sigma implementation.
"""
import collections
import glob
import json
import pathlib
import re
import sys

import yaml

FIELDS = {"Image": "process.executable", "ParentImage": "process.parent.executable",
          "QueryName": "dns.question.name", "TargetObject": "registry.path",
          "TargetImage": "winlog.event_data.TargetImage", "SourceImage": "process.executable"}


def get(doc, path):
    for key in path.split("."):
        doc = doc.get(key) if isinstance(doc, dict) else None
    return doc


def in_category(doc, category):
    event = doc["event"]
    code, action = event.get("code"), event.get("action")
    sysmon = event["dataset"].startswith("windows.")
    if category == "dns_query":
        return get(doc, "dns.question.name") is not None
    if category == "registry_set":
        return (sysmon and code == "13") or event["dataset"] == "endpoint.events.registry"
    if category == "raw_access_thread":
        return code == "9"
    if category == "create_remote_thread":
        return code == "8"
    if category == "process_creation":
        return (sysmon and code == "1") or (event["dataset"] == "endpoint.events.process" and "start" in action)
    raise ValueError("unsupported logsource category: " + category)


def wildcard(value):
    """Sigma plain string to regex: a doubled backslash is one, * and ? are wildcards."""
    out, i = "", 0
    while i < len(value):
        char = value[i]
        if char == "\\" and value[i + 1:i + 2] in ("\\", "*", "?"):
            out += re.escape(value[i + 1])
            i += 2
            continue
        out += ".*" if char == "*" else "." if char == "?" else re.escape(char)
        i += 1
    return out


def field_matches(doc, key, expected):
    name, *modifiers = key.split("|")
    unknown = set(modifiers) - {"contains", "all", "startswith", "endswith", "re"}
    if unknown:
        raise ValueError(f"unsupported modifier: {unknown}")
    actual = get(doc, FIELDS[name])
    if actual is None:
        return False

    def one(value):
        if "re" in modifiers:
            return re.search(value, actual) is not None
        pattern = wildcard(value)
        if not {"contains", "endswith"} & set(modifiers):
            pattern = "^" + pattern
        if not {"contains", "startswith"} & set(modifiers):
            pattern += "$"
        return re.search(pattern, actual, re.I) is not None

    values = expected if isinstance(expected, list) else [expected]
    return (all if "all" in modifiers else any)(one(v) for v in values)


def evaluate(rule, events):
    detection = dict(rule["detection"])
    condition = detection.pop("condition")
    if not re.fullmatch(r"[\w\s()]+", condition):
        raise ValueError("unsupported condition: " + condition)
    hits = []
    for doc in events:
        if not in_category(doc, rule["logsource"]["category"]):
            continue
        names = {name: all(field_matches(doc, k, v) for k, v in block.items())
                 for name, block in detection.items()}
        if eval(condition, {"__builtins__": {}}, names):
            hits.append(doc)
    return hits


def run(campaign):
    events = [json.loads(line) for path in sorted(glob.glob(f"{campaign}/datasets/endpoint-*.jsonl"))
              for line in open(path)]
    return {pathlib.Path(path).stem: len(evaluate(yaml.safe_load(open(path)), events))
            for path in sorted(glob.glob(f"{campaign}/detections/sigma/*.yml"))}


if __name__ == "__main__":
    root = pathlib.Path(__file__).resolve().parent.parent
    expected = json.load(open(root / "tools" / "expected.json"))
    counts = run(sys.argv[1] if len(sys.argv) > 1 else root / "2026-12-leaderboardcoup")
    failed = False
    for name, count in counts.items():
        ok = count == expected.get(name)
        failed |= not ok
        print(f"{'ok  ' if ok else 'FAIL'} {name}: {count} (expected {expected.get(name)})")
    sys.exit(1 if failed or not counts else 0)
