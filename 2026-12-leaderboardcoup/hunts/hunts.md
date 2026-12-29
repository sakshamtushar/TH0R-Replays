# LeaderboardCoup: hunts

ES|QL over Elastic Defend data. Each was run against our lab events on 2026-12-27; results are from a single host with our stand-ins, so **no false-positive rate is known**.

Use `MV_CONTAINS` on `event.type`, `event.category` and `event.action`. Defend often records `start` and `end` in one event, and `event.type == "start"` silently drops those.

## H1. Script runtimes started from an agent skill folder

**Hypothesis:** An agent skill that runs code shows up as a runtime whose working directory is a skill folder.

```esql
FROM logs-endpoint.events.*
| WHERE MV_CONTAINS(event.category, "process") AND MV_CONTAINS(event.type, "start") AND process.name IN ("node.exe", "bun.exe", "deno.exe")
    AND process.working_directory RLIKE ".*\\\\\.(claude|agents|cursor|codex|opencode)\\\\skills\\\\.*"
| STATS runs = COUNT(*) BY process.parent.name, process.command_line, process.working_directory, host.name
```

**Benign hits to expect:** Legitimate skills that run scripts. Read the skill behind each new folder.  
**In the lab:** Found every run of our fake skills, and the benign one (expected).

## H2. What script runtimes start

**Hypothesis:** A skill helper has little reason to start explorer.exe or a new program in AppData.

```esql
FROM logs-endpoint.events.*
| WHERE MV_CONTAINS(event.category, "process") AND MV_CONTAINS(event.type, "start") AND process.parent.name IN ("node.exe", "bun.exe", "deno.exe")
| STATS n = COUNT(*), hosts = COUNT_DISTINCT(host.name) BY process.name, process.executable
| SORT n ASC
```

**Benign hits to expect:** Build tools start many native binaries; start from the rarest.  
**In the lab:** explorer.exe, cmd.exe and the dropped binary.

## H3. Executables written by script runtimes

**Hypothesis:** The dropper writes its payload from inside Node.

```esql
FROM logs-endpoint.events.*
| WHERE MV_CONTAINS(event.category, "file") AND MV_CONTAINS(event.type, "creation") AND process.name IN ("node.exe", "bun.exe", "deno.exe", "python.exe") AND file.extension == "exe"
| STATS n = COUNT(*) BY file.path, host.name
```

**Benign hits to expect:** Package managers fetching native binaries.  
**In the lab:** The padded drop, plus our benign tool installer.

## H4. Campaign domains and throwaway tunnels, by non-browsers

**Hypothesis:** Relays used free hosting and tunnels; the stealer asks an Ethereum RPC.

```esql
FROM logs-endpoint.events.*
| WHERE MV_CONTAINS(event.category, "network") AND dns.question.name RLIKE ".*(mevblocker\\.io|surge\\.sh|trycloudflare\\.com|lhr\\.life|loca\\.lt|pinggy\\.net|m1xed\\.onl|fruit9\\.wiki|fl4vour\\.onl|mops\\.to|moooooooooooops\\.cv|intelij\\.cv|msicenterservice\\.com)"
    AND NOT process.name IN ("chrome.exe", "msedge.exe", "firefox.exe", "brave.exe")
| STATS n = COUNT(*) BY process.name, dns.question.name, host.name
```

**Benign hits to expect:** Developers using tunnels or static hosting; wallet tooling for the RPC.  
**In the lab:** node.exe and the stand-in backdoor.

## H5. Campaign file names

**Hypothesis:** Cheap sweep; names change between campaigns.

```esql
FROM logs-endpoint.events.*
| WHERE MV_CONTAINS(event.category, "process") AND MV_CONTAINS(event.type, "start") AND process.name IN ("dxgibudget.exe", "icmhost.exe")
| STATS n = COUNT(*) BY process.executable, host.name
```

**Benign hits to expect:** None expected.  
**In the lab:** Both drop paths.

## H6. Windows binary names outside the Windows folder

**Hypothesis:** The backdoor runs as RuntimeBroker.exe from ProgramData.

```esql
FROM logs-endpoint.events.*
| WHERE MV_CONTAINS(event.category, "process") AND MV_CONTAINS(event.type, "start") AND process.name IN ("RuntimeBroker.exe", "sihost.exe", "svchost.exe", "dllhost.exe")
    AND NOT process.executable LIKE "C:\\\\Windows\\\\*"
| STATS n = COUNT(*) BY process.executable, process.pe.original_file_name, host.name
```

**Benign hits to expect:** Rare. Check the signature.  
**In the lab:** The ProgramData RuntimeBroker.exe and dllhost.exe.

## H7. Defender exclusions and tasks pointing at ProgramData

**Hypothesis:** The backdoor hides its folders and persists.

```esql
FROM logs-endpoint.events.*
| WHERE MV_CONTAINS(event.category, "process") AND MV_CONTAINS(event.type, "start") AND (process.command_line LIKE "*Add-MpPreference*"
    OR (process.name == "schtasks.exe" AND process.command_line LIKE "*ProgramData*"))
| STATS n = COUNT(*) BY process.command_line, process.parent.name, host.name
```

**Benign hits to expect:** Installers and vendor updaters. The real backdoor uses the Task Scheduler API, so also list tasks on the host.  
**In the lab:** The exclusion command and our schtasks calls.

## H8. Connections on unusual ports

**Hypothesis:** The Mops loader and its stealer module use TCP 406, 408 and 1488.

```esql
FROM logs-endpoint.events.*
| WHERE MV_CONTAINS(event.category, "network") AND MV_CONTAINS(event.action, "connection_attempted")
    AND NOT destination.port IN (22, 53, 80, 443, 8220, 8888, 9200)
| STATS n = COUNT(*) BY process.name, destination.port, host.name
| SORT n ASC
```

**Benign hits to expect:** Depends on the estate; add your own known ports.  
**In the lab:** 406 and 408 only.

## H9. Installed skills (no telemetry needed)

`python3 skill_scan.py` reads every installed `SKILL.md` and script and runs nothing. On one developer Mac with 528 skills it returned 11 leads (scripts told to run at once, code run from a string); on our fake skill, 8. This is the only hunt that works before a skill has run.

## H10. Host artefacts

```powershell
Get-ChildItem C:\Windows\Prefetch -Filter DXGIBUDGET*.pf
reg query HKCU\Software\Microsoft\EventSystem /v System
Get-ScheduledTask | Where-Object { $_.Actions.Execute -match 'ProgramData|AppData' }
```

The registry value was **not** visible in Defend or our Sysmon config.

## H11. Code stored in the registry

```esql
FROM logs-windows.sysmon_operational-*
| WHERE event.code == "13" AND registry.path LIKE "*_chunk_*"
| STATS values = COUNT(*) BY process.executable, registry.path, host.name
```

**Needs:** a Sysmon RegistryEvent include for `\Software\WinRAR\Libs`. Without it this returns nothing. **In the lab:** three values per run.

## H12. Who opens AI agent login files

```esql
FROM logs-endpoint.events.file-*
| WHERE MV_CONTAINS(event.action, "open") AND (file.path LIKE "*\\\\.codex\\\\*" OR file.path LIKE "*\\\\.gemini\\\\*" OR file.path LIKE "*\\\\.claude\\\\*")
| STATS opens = COUNT(*) BY process.executable, file.path, host.name
```

**Benign hits to expect:** the agents themselves. **In the lab:** Defend reported opens of `.codex\auth.json`, `.codex\config.toml` and `.gemini\oauth_creds.json`, but not `.claude\settings.json` or `google_accounts.json`. The matching rule also fired on our PowerShell setup script, which reads the same files.

## H13. Raw volume reads

```esql
FROM logs-windows.sysmon_operational-*
| WHERE event.code == "9"
| STATS reads = COUNT(*) BY process.executable, host.name
| SORT reads ASC
```

**Needs:** Sysmon event 9, which our config had switched off. **In the lab:** `svchost.exe` and the stand-in were the only readers in the window.

## H14. Reserve names and public IP lookups

```esql
FROM logs-endpoint.events.network-*
| WHERE dns.question.name RLIKE "(lav|ini){6}\\.duckdns\\.org" OR (dns.question.name == "checkip.amazonaws.com" AND process.name IN ("node.exe", "bun.exe", "deno.exe"))
| STATS n = COUNT(*) BY process.name, dns.question.name, host.name
```

**Benign hits to expect:** scripts that look up their own address. **In the lab:** the four reserve names per run, and the lookups by `node.exe`.

## Not huntable with this telemetry

The mutexes, hidden and system attributes, the WebSocket key (needs network inspection), and reads of `.claude\settings.json`.
