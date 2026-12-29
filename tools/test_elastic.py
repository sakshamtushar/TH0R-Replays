#!/usr/bin/env python3
"""Load the exported events into Elasticsearch and run every Elastic rule (stdlib only).

Uses a temporary index that is deleted afterwards. Point it at a test cluster:

  docker run -d -p 9200:9200 -e discovery.type=single-node -e xpack.security.enabled=false \
      docker.elastic.co/elasticsearch/elasticsearch:9.3.1
  python3 tools/test_elastic.py

ES_URL (default http://localhost:9200) is read from the environment, with ES_API_KEY or
ES_USER and ES_PASSWORD if the cluster needs them.
--converted DIR also runs *.eql files (for example from sigma-cli) against the same index.
"""
import base64
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
CAMPAIGN = ROOT / "2026-12-leaderboardcoup"
URL = os.environ.get("ES_URL", "http://localhost:9200").rstrip("/")
INDEX = "th0r-replays-test"
KEYWORDS = ["host.id", "host.name", "host.os.type", "event.category", "event.type", "event.action",
            "event.code", "event.dataset", "process.name", "process.executable", "process.command_line",
            "process.parent.name", "process.parent.executable", "process.pe.original_file_name",
            "file.path", "file.name", "file.extension", "registry.path", "dns.question.name",
            "winlog.event_data.TargetImage"]


def call(method, path, body=None, ndjson=False):
    headers = {"Content-Type": "application/x-ndjson" if ndjson else "application/json"}
    if os.environ.get("ES_API_KEY"):
        headers["Authorization"] = "ApiKey " + os.environ["ES_API_KEY"]
    elif os.environ.get("ES_PASSWORD"):
        pair = os.environ.get("ES_USER", "elastic") + ":" + os.environ["ES_PASSWORD"]
        headers["Authorization"] = "Basic " + base64.b64encode(pair.encode()).decode()
    data = body.encode() if ndjson else json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(f"{URL}/{path}", data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return json.loads(response.read() or b"{}")
    except urllib.error.HTTPError as error:
        raise RuntimeError(f"{method} {path}: {error.code} {error.read().decode()[:600]}") from None


def mappings():
    properties = {name: {"type": "keyword"} for name in KEYWORDS}
    properties.update({"@timestamp": {"type": "date"}, "destination.port": {"type": "long"}})
    return {"dynamic_templates": [{"strings": {"match_mapping_type": "string",
                                               "mapping": {"type": "keyword", "ignore_above": 8191}}}],
            "properties": properties}


def load():
    call("PUT", INDEX, {"mappings": mappings()})
    lines, total = [], 0
    for path in sorted((CAMPAIGN / "datasets").glob("endpoint-*.jsonl")):
        for line in path.read_text().splitlines():
            lines += ['{"create":{}}', line]
            total += 1
    for start in range(0, len(lines), 1000):
        result = call("POST", f"{INDEX}/_bulk", "\n".join(lines[start:start + 1000]) + "\n", ndjson=True)
        if result["errors"]:
            raise RuntimeError("bulk load failed: " + json.dumps(result)[:600])
    call("POST", f"{INDEX}/_refresh")
    return total


def hits(query):
    result = call("POST", f"{INDEX}/_eql/search", {"query": query, "size": 1000})["hits"]
    return len(result.get("sequences", result.get("events", [])))


def main():
    expected = json.loads((ROOT / "tools" / "expected.json").read_text())
    converted = pathlib.Path(sys.argv[sys.argv.index("--converted") + 1]) if "--converted" in sys.argv else None
    failed = 0
    call("DELETE", f"{INDEX}?ignore_unavailable=true")
    try:
        print(f"loaded {load()} events")
        rules = [(p.stem, json.loads(p.read_text())["query"])
                 for p in sorted((CAMPAIGN / "detections" / "elastic").glob("*.json"))]
        if converted:
            files = sorted(converted.glob("*.eql"))
            if not files:
                raise RuntimeError(f"no .eql files in {converted}")
            rules += [("sigma-cli:" + p.stem, p.read_text().strip()) for p in files]
        for name, query in rules:
            want = expected[name.split(":")[-1]]
            try:
                got = hits(query)
            except RuntimeError as error:
                got = str(error)
            failed += got != want
            print(f"{'ok  ' if got == want else 'FAIL'} {name}: {got} (expected {want})")
    finally:
        call("DELETE", f"{INDEX}?ignore_unavailable=true")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
