#!/usr/bin/env python3
"""Build a Kibana import file from the Elastic rule JSON. Rules are imported disabled.

  build_ndjson.py          write detections/elastic-rules.ndjson
  build_ndjson.py --check  fail if the file is out of date
"""
import json
import pathlib
import sys

CAMPAIGN = pathlib.Path(__file__).resolve().parent.parent / "2026-12-leaderboardcoup"
INDICES = ["logs-endpoint.events.*", "logs-windows.sysmon_operational-*"]
RISK = {"low": 21, "medium": 47, "high": 73, "critical": 99}


def rule(path):
    source = json.loads(path.read_text())
    out = {
        "rule_id": f"th0r-leaderboardcoup-{path.stem}",
        "name": "LeaderboardCoup - " + source["name"],
        "description": source["name"] + ". From TH0R-Replays, LeaderboardCoup."
        + (" Needs: " + source["needs"] if "needs" in source else ""),
        "type": "eql", "language": "eql", "query": source["query"], "index": INDICES,
        "severity": source["severity"], "risk_score": RISK[source["severity"]],
        "false_positives": [source["false_positives"]],
        "tags": ["TH0R-Replays", "LeaderboardCoup"] + ([source["technique"]] if "technique" in source else []),
        "from": "now-6m", "interval": "5m", "enabled": False,
    }
    return json.dumps(out, sort_keys=True)


def build():
    paths = sorted((CAMPAIGN / "detections" / "elastic").glob("*.json"))
    return "".join(rule(p) + "\n" for p in paths)


if __name__ == "__main__":
    target = CAMPAIGN / "detections" / "elastic-rules.ndjson"
    if "--check" in sys.argv:
        sys.exit(0 if target.exists() and target.read_text() == build() else "elastic-rules.ndjson is out of date")
    target.write_text(build())
    print(f"wrote {target.relative_to(CAMPAIGN.parent)}")
