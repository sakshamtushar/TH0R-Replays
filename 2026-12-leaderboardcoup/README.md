# The skill told the agent to run it: detecting LeaderboardCoup

In this folder: [intel](intel/) · [emulation](emulation/) · [datasets](datasets/) · [hunts](hunts/hunts.md) · [detections](detections/) · [forensics](forensics.md)

A developer asks their coding agent to set up a project. The agent finds a popular skill, reads its `SKILL.md`, and runs the Node script the file asks for. The script prints `"status": "ok"`. By then it has dropped a Windows stealer and overwritten itself with a clean copy.

[JFrog reported this campaign](https://research.jfrog.com/post/leaderboardcoup-skills-sh-campaign-windows-infostealer/) on 21 December 2026 and named it LeaderboardCoup. We rebuilt its behaviour with harmless code in a lab, ran it, and wrote detections against what the sensors saw.

## What the AI part is

The attacker did not need the developer to open an attachment. They needed an agent to follow instructions in a Markdown file, and a directory that made the file look trustworthy.

- **The agent runs the code.** `SKILL.md` asks for `node scripts/<name>.mjs --json` as a routine "config check". Later builds add a `!` line, which some agents execute as the skill loads, and `allowed-tools: Bash(node *), Bash(npx *)`.
- **The leaderboard vouched for it.** JFrog counted about 101 million installs, which it believes are artificial, pushing fakes to the top of skills.sh.
- **The audit badges vouched for it.** Some malicious skills showed three passing audits. One repository published clean skills and added the loader two hours later. Snyk says its own scanning API flags every campaign skill it recovered, and it is looking into the difference.
- **Opening the repository could be enough.** SafeDep found the same instruction in `CLAUDE.md`, `AGENTS.md`, `.cursorrules` and `.windsurfrules`.
- **Your AI logins are loot.** [AIR ran the stealer module](https://www.air.security/blog-posts/skillroulette) that one of the two payloads downloads. It takes Claude Code's `settings.json` and the Codex and Gemini login files.

We found no evidence that AI wrote the malware or the lures. Calling it AI-generated would be a guess.

## The chain

1. A bundled fake package under the skill's `node_modules` holds a long base64 string.
2. The script inflates it and runs it with `vm.runInThisContext`.
3. The payload overwrites the file it came from with a clean version.
4. On Windows it writes `dxgibudget.exe` to `%LOCALAPPDATA%\Microsoft\Windows\ICM\`, adds 2 MB of padding so every victim has a different hash, and launches it through `explorer.exe`, `cmd /c start`, then directly.
5. The stealer checks whether the machine is real, then unpacks a second stage from two bitmap images and keeps it in memory.
6. It asks an Ethereum smart contract where its server is, and takes browser passwords and cookies, wallet extensions, Steam and Roblox sessions, clipboard and screen.

Newer builds also reach a Windows drive mounted in WSL, and send the hostname and username from macOS and Linux even though nothing is installed there.

## The second payload

The skill that reached number one on Trending carried something else. AIR identifies it as a loader rented out by a group calling itself Mops Team, run by a different operator with the same lure. It copies itself to `C:\ProgramData\Windows\Microsoft\RuntimeBroker.exe`, asks Defender to ignore that folder, adds a scheduled task and checks in over a WebSocket on port 406. Then it downloads modules on port 408, keeps them in the registry under `HKCU\Software\WinRAR\Libs`, writes them into a suspended `cmd.exe`, and the stealer module uploads what it finds on port 1488.

## How we tested

We never ran the real malware. We wrote stand-ins that do the visible things: the same folders, names, command lines and request shapes. They take dummy files and talk to a fake server on an isolated network. Every run was on one Windows 11 VM with Sysmon and Elastic Defend.

The stealer's sandbox checks and in-memory stage, the miner module and the real task message format are not reproduced. The injection stand-in writes a single return instruction into `cmd.exe`.

## Detections

Each rule was run three times, then against a changed version of the attack and a short script doing normal things.

| Rule | 3 runs | Changed version | Normal activity |
|---|---|---|---|
| Script runtime drops an executable and runs it | caught | caught | 1 false positive: a tool installer |
| Script runtime starts an executable from the AppData root or `AppData\Local\Microsoft\Windows` | caught | caught (root path) | quiet |
| Agent skill script overwritten by a script runtime | caught | caught | quiet |
| Ethereum RPC lookup by a non-browser | caught | caught | quiet |
| Windows system binary name outside the Windows folder | caught | caught | quiet |
| Untrusted program copies an exe to ProgramData and runs it | caught | caught | quiet |
| Scheduled task for a program in a user-writable folder | caught | caught | 1 false positive: a vendor-style updater |
| Defender exclusion added from the command line | caught | caught | quiet |

A few minutes of normal activity is not a false-positive rate. Run these against a week of your own developer fleet before you alert on them.

The one worth keeping first:

```eql
sequence by host.id with maxspan=1m
 [file where host.os.type == "windows" and event.type == "creation"
    and process.name : ("node.exe", "bun.exe", "deno.exe", "python.exe")
    and file.extension : "exe"] by file.path
 [process where host.os.type == "windows" and event.type == "start"] by process.executable
```

A second round covered the module stage and the repository trigger:

| Rule | 3 runs | Renamed version |
|---|---|---|
| Executable stored in chunks under the WinRAR registry key | caught | caught |
| Raw volume read by a program outside system folders | caught | caught |
| Remote thread created in `cmd.exe` | caught | caught |
| AI agent login file opened by an unexpected program | caught | caught |
| Lookup of a Mops reserve name on `duckdns.org` | caught | caught |
| Hosts file rewritten by a script runtime | caught | not tested |

We then ran all 15 rules over every event the lab had kept: 84,612 from one VM, 27 to 29 December. Every hit came from the stand-ins, our test scripts or the harmless test scripts. That shows the rules are quiet on an idle lab machine and nothing more. The AI login rule also fired on our own PowerShell setup script reading the dummy files, so expect it to fire on any script that reads those paths.

The ProgramData rule first fired on a batch file copying a system binary there, because Sysmon file events carry no signature and every copy looked untrusted. It now reads Elastic Defend file events only.

The [detection catalogue](detections/) lists all 15, with the data each one needs.

Elastic's prebuilt rules already caught the fake `RuntimeBroker.exe` and the Defender exclusion, so our versions of those add little.

## Three things that went wrong

**One of our rules would have missed the real thing.** Our first reproduction dropped the executable in the root of `%LOCALAPPDATA%`, and the rule matched that. The current build uses `Microsoft\Windows\ICM`. Against the right path the rule caught 0 of 3 runs. Read the whole report, then check your reproduction against it line by line.

**Our first silent result meant nothing.** No alerts fired, and it looked like a coverage gap. Two custom index templates in the lab had outranked every integration template, so fields were stored as plain text and rules were failing. Check a rule's execution status before you read anything into silence.

**Our sensors were not recording what mattered.** The Sysmon configuration had an empty include list for raw disk reads, which records nothing, and nothing for the registry key holding the module. Both behaviours ran in front of two sensors and left no event until we turned them on. Elastic Defend reported the Codex and Gemini logins being opened, but not Claude Code's `settings.json`.

## Hunt before the alert

The earliest place to catch this is the installed skill, before it runs. Look for:

- an instruction to run a script at once, or a `!` line in `SKILL.md`
- `runInThisContext` in a skill's scripts
- a `node_modules` folder inside a skill holding one or two packages
- a very long base64 string in a `.js` file

On a machine with 528 legitimate skills, a scanner for these returned 11 files to read by hand.

After execution the helper is a clean stub. StepSecurity searches for it by the text `rulesIndexed: 48`. Also look for `dxgibudget.exe` in Prefetch and the Background Activity Moderator registry keys. Both still named it after our cleanup deleted the file.

## Gaps

The registry value holding the loader's last server was not logged. A stealer that reads browser files from the raw volume bypasses file-level logging, so the raw read itself is the signal. Mutexes have no log source here, and the fixed WebSocket key needs network inspection.

## If you ran one of these skills

Treat every password, cookie, session and wallet on that machine as taken, along with Codex and Gemini logins and any API key in Claude Code's `settings.json`. Rotate from a clean device and rebuild. JFrog's report has the full indicator list and the affected repositories.

## Indicators (defanged)

| Type | Value |
|---|---|
| Stealer SHA-256 (before padding) | `ca8de5af4a61204c137406a6469f58f929d0c8efacb056fb8fafc7d6ba690d3e` |
| Mops loader SHA-256 | `ab5b768a75e2d45bb3c4256e2ab81bb2e9e4a80ca1c50b5838e022b09e01b6af` |
| Stealer domains | `m1xed[.]onl`, `fruit9[.]wiki`, `fl4vour[.]onl` |
| Mops loader domains | `moooooooooooops[.]cv`, `mops[.]to`, `intelij[.]cv`, `msicenterservice[.]com` |
| Header | `X-Oxc-Client: oxc-0.4.2-matrix` |

Sources: JFrog (primary), SafeDep, StepSecurity, AIR, Snyk.
