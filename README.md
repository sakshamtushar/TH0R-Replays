# TH0R-Replays

Threat campaigns, replayed in a lab with harmless code, then hunted and detected.

| Campaign | What it is |
|---|---|
| [2026-12 LeaderboardCoup](2026-12-leaderboardcoup/) | fake AI coding-agent skills that dropped a Windows stealer |

Each campaign folder has `intel/`, `emulation/`, `datasets/`, `hunts/` and `detections/`.

## Use it

**Import the rules into Kibana.** Security, Rules, Import rules, then pick [elastic-rules.ndjson](2026-12-leaderboardcoup/detections/elastic-rules.ndjson). Rules arrive disabled.

**Convert the Sigma rules.** The pipeline file limits each rule to its event type; without it, some rules search everything.

```bash
pip install sigma-cli pysigma-backend-elasticsearch pysigma-pipeline-windows
```

```bash
sigma convert -t eql -p ecs_windows -p tools/sigma-ecs-pipeline.yml 2026-12-leaderboardcoup/detections/sigma/
```

**Test the rules without a lab.** Start a throwaway Elasticsearch, then load the events and run every rule:

```bash
docker run -d -p 9200:9200 -e discovery.type=single-node -e xpack.security.enabled=false docker.elastic.co/elasticsearch/elasticsearch:9.3.1
```

```bash
python3 tools/test_elastic.py
```

**Check installed agent skills.**

```bash
python3 2026-12-leaderboardcoup/hunts/skill_scan.py
```

**Replay the attack in your own lab.** See [emulation](2026-12-leaderboardcoup/emulation/).

CI repeats the rule tests on every push, imports the rule file into a new Kibana, fires the Suricata rule on a generated capture and compiles the stand-ins.

No real malware is included. Rules were tested on one Windows 11 VM; their false-positive rates on real fleets are unknown.

This project is not affiliated with Nextron Systems or its THOR scanner.

## Licence

[MIT](LICENSE). The cited reports belong to their authors.
