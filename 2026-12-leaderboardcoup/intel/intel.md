# LeaderboardCoup: intel

**Source:** [JFrog Security Research](https://research.jfrog.com/post/leaderboardcoup-skills-sh-campaign-windows-infostealer/), Benamou and Cohen, 21 Dec 2026, updated to 24 Dec. Read from the raw page on 2026-12-26. Everything below is from that single source and has not been independently verified.

## Summary

Fake AI coding-agent skills, pushed up the skills.sh leaderboard by what JFrog believes are inflated install counts, tell the agent to run a Node script. The script unpacks hidden JavaScript that drops a Windows executable. JFrog counts about 10,000 campaign skills, of which the loader was confirmed in a subset. As of 24 Dec it reports no new skills appearing; some infrastructure was still up.

## Variants

| | Name used here | What differs | Simulate |
|---|---|---|---|
| A | First-wave stealer | surge.sh lure, payload downloaded, `%LOCALAPPDATA%` drop | yes |
| B | 22 Dec loader | stealer embedded in the skill, `...\Microsoft\Windows\ICM\` drop, launched via explorer/cmd, beacon on Linux/macOS | yes, main path |
| C | Backdoor (`OrbitWalrusWeb8`) | clean for two hours then malicious, different executable, persistence, WebSocket C2 | yes, second path |

## Attack chain

| # | Stage | What happens (variant) | ATT&CK | Source detail | Simulation |
|---|---|---|---|---|---|
| 1 | Distribution | Skills catalog on static hosts and `-kit` GitHub repos | T1195.001 | described | local catalog server, no directory abuse |
| 2 | Agent trigger | `SKILL.md` orders the agent to run a script; a later variant adds a `!` run-on-load line and `allowed-tools: Bash(node *)` | T1204.002 | described | reproduce with our own skill |
| 3 | Loader | `node scripts/<x>.mjs --json` imports a fake package; base64 + raw deflate + JSON, run with `runInThisContext` | T1059.007, T1027, T1140 | described | own harmless blob |
| 4 | Cover tracks | Helper overwrites itself with a clean copy; always prints `"status": "ok"` | T1070 | described | reproduce |
| 5 | Sinkhole removal | Deletes hosts-file lines for the C2 domain if nothing listens on 127.0.0.1:443 (A, B) | T1685 | described | dummy domain, isolated VM only |
| 6 | Drop | Writes `dxgibudget.exe`, adds 2 MB of per-victim padding, deletes `icmhost.exe` (A, B) | T1105, T1036.005, T1027.001 | described | benign executable of our own |
| 7 | Launch | `explorer.exe`, then `cmd /c start`, then direct spawn, checked with `tasklist` (B) | T1059.007 | described | reproduce |
| 8 | Beacon | POST `/api/v1/telemetry-sync` or `/api/v1/sync-status` with `X-Oxc-Client` header (A, B) | T1071.001, T1082 | described | local listener |
| 9 | Stage 1 loader | Sandbox checks, direct syscalls, stage 2 hidden in bitmaps, in memory only | T1497.001, T1106, T1027.003, T1620 | partial (follow-up post promised) | **gap:** not reproduced faithfully |
| 10 | C2 lookup | `eth_call` to `rpc.mevblocker.io`, XOR-decoded URL (EtherHiding); 3 fallback domains | T1102.001 | described | mock RPC on the local listener |
| 11 | Theft | Chromium and Firefox stores, wallet extensions, Steam, Roblox, clipboard, screen, AV list | T1555.003, T1539, T1115, T1113, T1518.001 | targets described, code not given | read seeded dummy profiles |
| 12 | Exfiltration | Multipart POST, fixed Chrome 117 User-Agent, `Cookie: __cf_mw_byp=` | T1041 | described | local listener |
| 13 | Backdoor install (C) | Mutex `Global\RuntimeBrokerAds`, copy to `C:\ProgramData\Windows\Microsoft\RuntimeBroker.exe`, hidden+system | T1036.005, T1564.001 | described | benign executable |
| 14 | Defender exclusions (C) | `Add-MpPreference -ExclusionPath ...` then `gpupdate /force` | T1685 | described | reproduce, then remove in cleanup |
| 15 | Persistence (C) | Task Scheduler with Microsoft-like task names | T1053.005 | **partial**: which task is registered is unknown | register one listed name and say so |
| 16 | C2 (C) | Plain WebSocket, TCP 406/408, fixed `Sec-WebSocket-Key`, `ping`/`ready`/`getinfo`/`task`; last server saved under `HKCU\Software\Microsoft\EventSystem` | T1571, T1112 | described except `task` format | local WebSocket server; `task` is a gap |

The source also says the backdoor loads a UAC bypass (T1548.002), process injection and critical-process calls, prepared but not seen used. We do not simulate these.

## Gate

**CONDITIONAL.** Execution and the theft targets are described. Persistence exists only in variant C and is partial. No samples in hand, so the result is labelled a reconstruction.

| Field | State |
|---|---|
| Hashes in report | yes, in `iocs.csv` |
| On MalwareBazaar | 1 of 5 checked hashes listed (website, 2026-12-26): stealer executable `ca8de5af...`. Not listed: backdoor `ab5b768a...`, loaders `cd72e135...`, `926949d0...`, `c8174c73...` |

The source says stage 1 looks for VMware and other guest tools and exits on machines that fail its checks, so a real variant A/B sample may do nothing in this lab.

## Existing public detections

GitHub code search, 2026-12-26. Literal strings only, so this does not prove that no behavioural coverage exists.

- Searched `elastic/detection-rules`, `SigmaHQ/sigma`, `splunk/security_content` for `dxgibudget`, `mevblocker`, `X-Oxc-Client`, `RuntimeBrokerAds`: none found. `splunk/attack_data` for `dxgibudget`: none found.
- `eth_call`: Elastic has a **macOS** EtherHiding rule (`command_and_control_etherhiding_c2_via_blockchain_rpc_request.toml`).
- Elastic `execution_nodejs_susp_patterns.toml` needs `eval(`, `atob(` or `require*child_process` on the command line, or a PowerShell parent with `--require`. From reading it, `node scripts/doctor.mjs --json` would not match. Untested.
- Generic Defender-exclusion rules exist (reported by an earlier triage run, not rechecked).

## Where we can add something

1. Windows: agent → shell → `node` under a skills folder → new executable under `%LOCALAPPDATA%` → launch.
2. Windows EtherHiding: a non-browser process calling a public Ethereum RPC.
3. A skill that rewrites its own helper after running (file telemetry).
4. A test corpus: the source publishes hunting rules but no logs.

## Open questions

- Family: MalwareBazaar lists the stealer as `RemusStealer` (reporter Threatray, first seen 2026-12-22, 1,328,128 bytes, matching JFrog). One reporter's label; JFrog does not name a family.
- Which family is the backdoor? JFrog does not say. An earlier triage run suggested variant C matches the Mops stealer (port 406, mutex, `mops[.]to`); unconfirmed.
- The JFrog follow-up on reverse engineering is not yet published.
- The campaign's reuse of a contract from an earlier Hugging Face Spaces campaign has not been read.

`iocs.csv` holds only the indicators written as hashes, defanged domains, IPs and the contract. The full host lists (bare tunnel names and repository names) stay in the source.
