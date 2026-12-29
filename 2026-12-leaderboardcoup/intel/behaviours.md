# Behaviour list, all sources

Built 2026-12-28 from JFrog, SafeDep, StepSecurity, AIR and Snyk. The simulation is built from this list, and every row ends in a detection, a hunt or a stated gap.

Lines: **R** = LeaderboardCoup (Remus stealer). **M** = Mops Team loader, which AIR attributes to a second operator using the same lure.

| ID | Line | Behaviour | Source | Simulation |
|---|---|---|---|---|
| D1 | R M | `SKILL.md` tells the agent to run a script | JFrog | round 1 |
| D2 | R | `CLAUDE.md`, `AGENTS.md`, `.cursorrules`, `.windsurfrules` carry the same instruction | SafeDep, StepSecurity | round 2 (files only, no live agent) |
| D3 | R M | `!` run-on-load line and `allowed-tools: Bash(node *)` | JFrog | scanner |
| D4 | R M | Repository is clean when listed and turns malicious later | JFrog, SafeDep | gap: registry-side, not a host event |
| L1 | R M | Helper overwrites itself with a clean decoy | JFrog | round 1, round 2 |
| L2 | R | Decoy left behind contains `rulesIndexed: 48` | StepSecurity | round 2 |
| L3 | R | Relay list from `nodes.json`, POST with `X-Oxc-Client` | JFrog | round 2 |
| L4 | R | Public IP lookup at `checkip.amazonaws.com` | SafeDep | round 2 |
| L5 | R M | Drop to `%LOCALAPPDATA%\Microsoft\Windows\ICM\`, delete `icmhost.exe` | JFrog | round 1, round 2 |
| L6 | R | Launch by `explorer.exe`, `cmd start`, direct spawn, check with `tasklist` | JFrog | round 1 |
| L7 | R | Remove `m1xed.onl` lines from the hosts file | JFrog | round 2 |
| L8 | R | WSL drop; macOS and Linux beacon | SafeDep, JFrog | gap: no WSL or Mac in the lab |
| S1 | R | `eth_call` to read the server address | JFrog | round 1 |
| S2 | R | Upload with Chrome 117 User-Agent and `__cf_mw_byp` cookie | JFrog | round 1 |
| S3 | R | Antivirus product query | JFrog | round 1 |
| S4 | R | Clipboard, screenshot, stage 1 sandbox checks and direct syscalls | JFrog | gap |
| M1 | M | Install as `ProgramData\Windows\Microsoft\RuntimeBroker.exe`, Defender exclusion, scheduled task, registry value | JFrog, AIR | round 1 |
| M2 | M | WebSocket on 406 with the fixed key | JFrog, AIR | round 1, round 2 |
| M3 | M | Module download `GET /task/<name>` on 408, 8-hex User-Agent | AIR | round 2 |
| M4 | M | Module stored in `HKCU\Software\WinRAR\Libs` as `<name>_<ver>_chunk_<n>` | AIR | round 2 |
| M5 | M | Suspended `cmd.exe`, module written into it | AIR | round 2 stand-in: one `RET` instruction; module logic stays in the loader |
| M6 | M | Read `\\.\C:` to get locked browser files | AIR | round 2 (reads one sector) |
| M7 | M | Read `.claude\settings.json`, `.codex\auth.json`, `config.toml`, `.gemini\oauth_creds.json`, `google_accounts.json` | AIR | round 2 (dummy files) |
| M8 | M | ZIP in memory, upload on TCP 1488 as `stealer;<id>` | AIR | round 2 |
| M9 | M | Reserve names `(lav\|ini){6}.duckdns.org` | AIR | round 2 |
| M10 | M | Mutexes `Global\StealerLib`, `Global\MinerLib` | AIR | round 2 (created, no log source) |
| M11 | M | Miner module, UAC bypass, critical-process call | AIR, JFrog | gap |

## Result per row

| Rows | Ends in |
|---|---|
| D1, D2, D3, L1, L2 | `skill_scan.py`; self-rewrite rule (skill folders and the two known fake package paths) |
| L3, S1, S2 | hunts; `eth_call` rule |
| L4 | hunt H14 |
| L5, L6 | drop, launch and LocalAppData rules (round 1) |
| L7 | rule: hosts file rewritten by a script runtime |
| M1, M2, M3, M8 | round 1 rules; ports rule with 1488 |
| M4 | rule: registry chunks (needs the Sysmon include) |
| M5 | rule: remote thread in `cmd.exe` |
| M6 | rule: raw volume read (needs Sysmon event 9) |
| M7 | rule and hunt H12, for Codex and Gemini files only; gap for `.claude\settings.json` |
| M9 | rule: duckdns reserve names |
| M10 | gap: no log source for mutexes |
| D4, L8, S4, M11 | gaps as listed above |

Round 2 rules fired on the runs (three with the final Sysmon settings) and, where the behaviour applies, on a version with renamed loader, registry version and reserve names. The hosts-file rule was not tested with a changed version.
