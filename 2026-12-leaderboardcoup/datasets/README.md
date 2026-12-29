# Datasets

| File | Contents |
|---|---|
| `sinkhole-round1.jsonl` | what the fake server received from the victim VM, 2026-12-27 |
| `sinkhole-round2.jsonl` | the same for the module stage, 2026-12-28 |
| `endpoint-round1.jsonl` | Elastic Defend and Sysmon events from the victim VM, 2026-12-27 |
| `endpoint-round2.jsonl` | the same for 2026-12-28 |

Unrelated traffic from the VM (browser and Windows update lookups) is removed. Addresses, host name and user name are placeholders. Uploaded data was dummy data.

## Endpoint events

One JSON document per line, in ECS field names. Read them with any tool, or load them into Elasticsearch.

This is a subset, not the whole capture:
- only processes that took part in the runs or the test harness (`node`, `cmd`, `powershell`, the stand-ins and a few Windows tools)
- logon events, remote-management sessions and `explorer.exe` file and registry noise are removed
- only investigation fields are kept; `host` is a placeholder and process ids in `entity_id` are hashed

It includes our harness and clean-up commands and the benign test activity, so not every event is malicious. CI loads both endpoint files into Elasticsearch and checks the hit count of all 15 Elastic rules and the six converted Sigma rules ([`tools/test_elastic.py`](../../tools/test_elastic.py)). Some matches come from our own harness commands.
