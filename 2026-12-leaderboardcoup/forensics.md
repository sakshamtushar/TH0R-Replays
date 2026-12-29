# LeaderboardCoup: forensics (from our benign reproduction)

Host: one Windows 11 lab VM. Times UTC, 2026-12-27. Data: Elastic Defend and Sysmon (index `evidence-leaderboardcoup-c1`), sinkhole log, and disk artefacts read after cleanup. **These come from our stand-ins, not the real sample.** Paths and command lines follow the report; process IDs are from one run.

## 1. Process chain, variant B (Caldera run, 11:15)

```
sandcat.exe (11996)                      <- our test harness; in a real case: the coding agent and its shell
└─ cmd.exe (5724)
   ├─ xcopy.exe (10400)                  <- harness: restores a clean skill copy
   └─ node.exe (1092)  scripts\doctor.mjs --json
      ├─ explorer.exe (6828)  …\Microsoft\Windows\ICM\dxgibudget.exe
      ├─ cmd.exe (14348)  /d /s /c start "" /min …\ICM\dxgibudget.exe
      ├─ dxgibudget.exe (12860)
      ├─ cmd.exe (7624)  tasklist /FI "IMAGENAME eq dxgibudget.exe"
      └─ cmd.exe (6612)  powershell … AntiVirusProduct     <- ours; the real stealer asks WMI itself
```

| Time | Event |
|---|---|
| 11:15:31.869 | `node.exe` starts |
| 11:15:32.314 | DNS `m1xed.onl` |
| 11:15:32.315 | `node.exe` overwrites its own `doctor.mjs` |
| 11:15:32.318 | DNS `rpc.mevblocker.io` |
| 11:15:32.323 | creates `…\Microsoft\Windows\ICM\dxgibudget.exe` (then appends padding) |
| 11:15:32.335 | launch through `explorer.exe` |
| 11:15:33.352 | launch through `cmd /c start` |
| 11:15:34.366 | direct spawn |
| 11:15:34.984 | connects to the sinkhole on port 80 |
| 11:15:34.990 | writes the four dummy "loot" files (ours; reads are not logged) |

## 2. Process chain, variant C (Caldera run, 10:15)

```
sandcat.exe (11996)
└─ cmd.exe (7276)
   └─ stage.exe (2788)                   <- stand-in for the dropped executable
      ├─ RuntimeBroker.exe (11036) c2    <- C:\ProgramData\Windows\Microsoft\
      │     └─ conhost.exe
      ├─ cmd.exe (11400)  powershell Add-MpPreference -ExclusionPath … && gpupdate /force
      └─ schtasks.exe (4708)  /create … /tn MicrosoftUpdaterMachineCore
```

The real backdoor calls the Task Scheduler itself [JFrog], so expect **no `schtasks.exe`** in a real case. Hunt the task, not the tool.

| Time | Event |
|---|---|
| 10:15:59.117 | DNS `moooooooooooops.cv`, `mops.to` |
| 10:15:59.124 | creates `C:\ProgramData\Windows\Microsoft\RuntimeBroker.exe` |
| 10:15:59.126 | starts the copy |
| 10:15:59.135 | exclusion command (fails on this VM) |
| 10:15:59.223 | copy connects on TCP 406; sinkhole logs `ping`, `ready;…`, `info;…` |
| 10:16:00.512 | task created |

## 3. Artefacts

### Seen on our VM

| Artefact | What it showed | Survives cleanup |
|---|---|---|
| Prefetch | `DXGIBUDGET.EXE-2D246E5E.pf` (ICM path) and `-7082EDE0.pf` (earlier AppData-root runs); `NODE.EXE-*.pf`. The name hash differs with the path | yes |
| BAM (`…\Services\bam\State\UserSettings`) | full path of `dxgibudget.exe` and last run time | yes |
| MuiCache | `…\ICM\dxgibudget.exe` with friendly name and company | yes |
| USN journal | create, extend and delete of `dxgibudget.exe`; change to `doctor.mjs`; times are written in local time by `fsutil` | yes, until it wraps |
| Empty `…\Microsoft\Windows\ICM` folder | left after deleting the file | yes |
| Elastic Defend | process, file, DNS and network events above | n/a |
| Sysmon | process create, file create, task registry keys and task file | n/a |
| Sinkhole / proxy | `X-Oxc-Client`, `eth_call`, exfil User-Agent and cookie, WebSocket handshake with the fixed key | n/a |

### Not captured

- `HKCU\Software\Microsoft\EventSystem\System` write: not in Defend or this Sysmon config.
- File reads of browser stores: neither sensor logs reads. Use object-access auditing (4663) on those files.
- Task Scheduler operational log: **disabled** on the VM. Turn it on.
- Hidden/system attributes and the mutex.

### Expected on a real victim (not tested here)

| Artefact | Why it matters |
|---|---|
| Coding agent session transcripts (for Claude Code, `~/.claude/projects/**/*.jsonl`) | show the skill being loaded and the agent running the script, with the time. This is the AI-specific record; check what your agent keeps |
| `~/.agents/.skill-lock.json` (skills CLI) | records `source`, `sourceUrl`, `skillFolderHash`, `installedAt` for each installed skill: patient zero |
| Skill folders under `.agents`, `.claude`, `.cursor` | `SKILL.md` text stays even after the helper overwrites itself; fake package under `node_modules` |
| Shell history and agent permission settings | whether `Bash(node *)` was pre-approved |
| `C:\Windows\System32\drivers\etc\hosts` | removed `m1xed[.]onl` sinkhole lines |

## 4. Triage order for a suspected host

1. Read `.skill-lock.json` and the skill folders; keep copies before anything re-runs.
2. Look for `dxgibudget.exe` / `icmhost.exe` under `%LOCALAPPDATA%`, and `C:\ProgramData\Windows\Microsoft\RuntimeBroker.exe` (hidden).
3. If deleted: Prefetch, BAM, MuiCache, USN.
4. Proxy/DNS for the indicators; assume browser secrets and sessions are gone, rotate from a clean machine, rebuild.

---

# Round 2: module stage and repository trigger (2026-12-28)

Same VM, stand-ins only, run elevated from a scheduled task (the real loader gets admin through a UAC bypass we did not reproduce).

```
svchost.exe (Task Scheduler)              <- our test harness
└─ cmd.exe  run.cmd
   ├─ node.exe  scripts\check-tsconfig.mjs --json
   └─ RuntimeBroker.exe  (C:\ProgramData\Windows\Microsoft\)
      └─ cmd.exe  (suspended, written to, one remote thread, terminated)
```

| Time (UTC) | Process | Record |
|---|---|---|
| 17:16:25.185 | node | starts |
| 25.266 | node | overwrites its own helper with the clean decoy |
| 25.268 | node | DNS `relay-sync-oxc.surge.sh` |
| 25.279 | node | rewrites the hosts file (the `m1xed.onl` line is gone) |
| 25.284 | node | deletes `ICM\icmhost.exe` |
| 25.289 | node | writes `ICM\dxgibudget.exe` |
| 25.290 | node | DNS `checkip.amazonaws.com` |
| 25.396 | RuntimeBroker | DNS `moooooooooooops.cv`, then ports 406 and 408 |
| 25.425 | RuntimeBroker | writes `WinRAR\Libs\Stealer_1.0.3_chunk_0` to `_2` (Sysmon 13) |
| 25.431 | RuntimeBroker | Sysmon 10 and 8 against `cmd.exe` |
| 25.461 | RuntimeBroker | Sysmon 9, raw read of `\Device\HarddiskVolume3` |
| 25.476 | RuntimeBroker | opens `.codex\config.toml`, `.codex\auth.json`, `.gemini\oauth_creds.json` |
| 25.990 | RuntimeBroker | four `(lav|ini){6}.duckdns.org` lookups |

The upload on 1488 (903 bytes, a ZIP) is recorded by the sinkhole and as a network connection.

## What is left on disk

| Artefact | Survives |
|---|---|
| Registry chunk values | yes, until removed; they hold the module (`4D5A` at the start of chunk 0) |
| Helper file | only the clean decoy, containing `rulesIndexed: 48` |
| Hosts file | the block line is simply missing |
| USN journal | create and delete records for `icmhost.exe`, `dxgibudget.exe`, `RuntimeBroker.exe`, and data records for the dummy `oauth_creds.json` |
| Prefetch | no entry we could tie to the round 2 stand-in |
| DNS cache | empty by the time we looked |

## What the settings decided

| Behaviour | Before | After |
|---|---|---|
| Raw volume read | not logged: the Sysmon event 9 list was empty, which logs nothing | logged |
| Registry chunks | not logged by either sensor | logged by Sysmon after adding the key |
| Remote thread into `cmd.exe` | logged (Sysmon 8 and 10) | same |
| Codex and Gemini file opens | logged by Defend | same |
| `.claude\settings.json`, `google_accounts.json` opens | not logged | not logged |
