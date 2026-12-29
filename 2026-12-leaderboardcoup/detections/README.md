# Detections

All rules are experimental: tested with stand-ins on one Windows 11 VM, never on a real fleet.

- [`elastic/`](elastic/): 15 EQL rules, one JSON file each
- [`elastic-rules.ndjson`](elastic-rules.ndjson): the same rules as a Kibana import, disabled
- [`sigma/`](sigma/): six of them as Sigma
- [`network/`](network/): one Suricata rule

"Changed version" means renamed files, tasks and binaries. "Hits" counts matches in [`../datasets/`](../datasets/), and CI checks each number.

| Rule | Data needed | 3 runs | Changed version | Harmless test scripts | Hits |
|---|---|---|---|---|---|
| script-runtime-drop-exec | Defend or Sysmon file and process | caught | caught | fired on a tool installer | 13 |
| script-runtime-localappdata-child | Defend or Sysmon process | caught | caught | quiet | 19 |
| agent-skill-self-rewrite | Defend or Sysmon file | caught | caught | quiet | 19 |
| ethereum-rpc-non-browser (Sigma) | DNS | caught | caught | quiet | 56 |
| system-binary-masquerade | Defend or Sysmon process | caught | caught | quiet | 68 |
| programdata-self-install | Defend file and process | caught | caught | quiet | 4 |
| scheduled-task-writable-path | process command lines | caught | caught | fired on a vendor-style updater | 23 |
| defender-exclusion | process command lines | caught | caught | quiet | 8 |
| module-registry-chunks (Sigma) | Sysmon registry | caught | caught | quiet | 12 |
| raw-volume-read (Sigma) | Sysmon event 9 | caught | caught | quiet | 4 |
| remote-thread-into-cmd (Sigma) | Sysmon event 8 | caught | caught | quiet | 6 |
| ai-credential-file-access | Defend file open | caught | caught | quiet; fired on our setup script | 33 |
| duckdns-reserve-names (Sigma) | DNS | caught | caught | quiet | 54 |
| hosts-file-by-script-runtime | Defend or Sysmon file | caught | not tested | quiet | 5 |

`script-runtime-localappdata-child` also has a Sigma version.

## Hunt leads, not alerts

| Rule | Why |
|---|---|
| backdoor-ports (23 hits) | matches on port numbers alone: any service on 406, 408 or 1488 will fire it, and so did our own `curl` checks |
| websocket-fixed-key.rules | the key is the example in RFC 6455, so other sample code matches; CI tests it on a generated capture only |

## Limits

- Stand-ins copy what the reports describe. A real sample may behave differently.
- A thief running inside `node.exe` is not seen by the AI login rule.
- The exclusions for browsers and system folders never matched anything in our data.
- Tune on a week of your own developer machines before alerting.
