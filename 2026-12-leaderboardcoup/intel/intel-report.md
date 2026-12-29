# LeaderboardCoup: intelligence report

As of 2026-12-28. **[J]** = JFrog primary report, read in full. **[AIR]**, **[SafeDep]**, **[StepSecurity]** = read in full as page text on 2026-12-28; their findings are theirs and not verified by us. **[S]** = other secondary source, read in part or through a summarising fetcher, so re-check before quoting. **[Ours]** = our own observation. **[Infer]** = our inference.

Sources: [J](https://research.jfrog.com/post/leaderboardcoup-skills-sh-campaign-windows-infostealer/) · [SafeDep](https://safedep.io/blog/malicious-agent-skills-skills-sh-infostealer) · [StepSecurity](https://www.stepsecurity.io/blog/fake-ai-agent-skills-topped-skills-sh-and-dropped-a-windows-infostealer) · [Vero](https://www.vero.security/blog/skills-sh-leaderboard-infostealer) · [CSA](https://labs.cloudsecurityalliance.org/research/csa-research-note-leaderboardcoup-skills-sh-fake-agent-skill/) · [Snyk](https://snyk.io/blog/leaderboardcoup-skills-sh-malicious-agent-skills/) · [AIR](https://www.air.security/blog-posts/skillroulette) · [Vercel bulletin](https://vercel.com/kb/bulletin/security-bulletin-malicious-agent-skills-listed-on-skills-sh)

## 1. The AI angle

| Angle | What happens | Evidence |
|---|---|---|
| The agent is the executor | `SKILL.md` (in some repos also `CLAUDE.md`, `AGENTS.md`, `.cursorrules`, `.windsurfrules`) tells the agent to run a Node script. The user is not asked by the skill; whether the agent asks depends on its permission settings | [J], [S SafeDep] |
| Run on load | Staging and OrbitWalrusWeb8 skills add a `!` line, which some agents execute as the skill loads, plus `allowed-tools: Bash(node *), Bash(npx *)` | [J] |
| Popularity as a trust signal | About 101 million apparently artificial installs put fakes at the top of skills.sh "Hot" and "Trending". The ranking uses anonymous CLI telemetry | [J], [S Vero] |
| Audits as a trust signal | Skills passed all three directory audits; surge.sh skills were never scanned; a "Malicious" rating changed nothing visible | [J] |
| Clean first, malicious later | 17 clean skills published, loader added about two hours later, three passing audits still shown | [J] |
| Mimicry | Names copy popular real skills (for example vercel-react-best-practices) | [J] |
| AI tooling as a target | Mops stealer module 1.0.4, taken from a live server and run against decoys, takes `.claude\\settings.json` (not `.credentials.json` or transcripts), `.codex\\auth.json` and `config.toml`, `.gemini\\oauth_creds.json` and `google_accounts.json`. This is the Mops line, not the Remus stealer | [AIR] |
| AI agent skills as the lure for two products | The same lure and drop path carried Remus (most skills) and the rented Mops Team loader (the skill that reached Trending #1) | [AIR] |

**What is not established:** no source shows AI was used to write the lures or the code. The catalogs look machine-generated [J], which is not the same thing. Do not describe this as "AI-generated malware".

## 2. Campaign

- About 10,000 skills seen: 3,778 on 33 surge.sh hosts, 6,247 in 488 GitHub `-kit` repositories; loader confirmed in 4,628 [J]. Vero and AIR give different counts.
- Delivery moved: localtunnel / lhr.life / Pinggy tests (from about 9 Dec), surge.sh, GitHub repos, Cloudflare quick tunnels [J].
- 24 Dec: no new skills seen; some infrastructure still up [J].
- Link to an earlier campaign: same Ethereum contract (`0x999941b74F6bbc921D5174A5b29911562cd2D7CF`, selector `0xc2fb26a6`) as game-cheat lures on 3,500+ Hugging Face Spaces [J].
- AIR: two operations share promotion, GitHub accounts, hosting and lure. LeaderboardCoup delivered Remus; the Mops Team loader is a rented service and `632089580` is a customer's Telegram id, not a build id. One crew or a traffic seller with two customers is unresolved.
- The contract held `tefhvibe[.]com` (27 Nov), `licrafta[.]com` (5 Dec), `lloomify[.]com` (10 Dec, still on 22 Dec) [StepSecurity]; no source shows the program connecting to it.
- After the campaign, three other crews published malicious skills on skills.sh ([AIR, 26 Dec](https://www.air.security/blog-posts/the-naughty-list)).

## 3. Builds

| Build | Lure | Payload | Drop | Network from JavaScript |
|---|---|---|---|---|
| A, first wave | surge.sh, "Action Required" line | stealer downloaded (`matrix-cache.bin`) | `%LOCALAPPDATA%\…\dxgibudget.exe` | relay list, beacon |
| B, 22 Dec | GitHub / tunnels | stealer embedded in the skill | `%LOCALAPPDATA%\Microsoft\Windows\ICM\dxgibudget.exe` | beacon, also from Linux and macOS |
| Mops loader, OrbitWalrusWeb8 (separate operator per AIR) | clean repo turned malicious | loader/backdoor, XOR-encrypted in the skill | same ICM path, then `C:\ProgramData\Windows\Microsoft\RuntimeBroker.exe` | none; the executable does it |

Common to all: a bundled fake package under `node_modules`, a `PRESET_GRAMMAR` base64 + raw-deflate blob, `vm.runInThisContext`, self-overwrite with a clean copy, always prints `"status": "ok"` [J].

## 4. Stealer (`dxgibudget.exe`)

| Property | Value |
|---|---|
| SHA-256 / MD5 | `ca8de5af4a61204c137406a6469f58f929d0c8efacb056fb8fafc7d6ba690d3e` / `bb14dcd6751b4db77dbb7f8750421bf7` |
| Size | 1,328,128 bytes; on disk about 3.4 MB after 2 MB padding, so hashes differ per victim |
| Compiled | 2026-11-30 11:45:17 UTC, x64 GUI, linker 14.41 [Ours] |
| Masquerade | "DXGI Adapter Memory Budget & Residency Monitor", company "DXGIMemory Tools Corp.", version 4.7.4855.404 [Ours, J] |
| Imports | small benign-looking table, no network or process APIs; `SetPixel`/`CreateDIBSection` (display check), registry reads [Ours] |
| Stage 1 | six environment checks mixed into the decryption key; API hashing, direct syscalls; stage 2 hidden in two bitmap resources [J] |
| Stage 2 | in memory only; obfuscated strings [J] |
| Family | MalwareBazaar tag `RemusStealer` (one reporter); AIR says the campaign delivered Remus; JFrog and the Triage report give no family. Treat as **probable Remus, unconfirmed** |

**Steals** [J]: Chromium `Login Data`, `Network\Cookies`, `Web Data`, `Local State` (DPAPI, app-bound encryption code); extension and wallet storage; Firefox `key4.db`, `logins.json`, `cookies.sqlite`; Steam and Roblox sessions; clipboard; screen; system and AV profile.

**Anti-analysis** [J]: looks for VMware, VirtualBox, QEMU and SPICE tools; `honey@pot.com.pst`; lists AV through `ROOT\SecurityCenter2`. A real sample may therefore do nothing in a VM.

**C2** [J]: `eth_call` to `rpc.mevblocker.io`, result XOR `ef 50 ab 47` (EtherHiding); fallbacks `m1xed[.]onl`, `fruit9[.]wiki`, `fl4vour[.]onl`; multipart POST with Chrome 117 User-Agent and `Cookie: __cf_mw_byp=`. Can run further payloads with `powershell -exec bypass`, `msiexec /i`, `rundll32`.

## 5. Mops Team loader (the OrbitWalrusWeb8 build)

SHA-256 `ab5b768a75e2d45bb3c4256e2ab81bb2e9e4a80ca1c50b5838e022b09e01b6af`, 649,728 bytes, PE timestamp 15 Dec, version info posing as `sihost.exe` [J].

- Mutex `Global\RuntimeBrokerAds`; copy to `C:\ProgramData\Windows\Microsoft\RuntimeBroker.exe`, hidden + system.
- `cmd.exe /C powershell -Command "Add-MpPreference -ExclusionPath 'C:\ProgramData\Windows\Microsoft','C:\ProgramData\Microsoft\Windows'" && gpupdate /force`
- Task names carried: `MicrosoftUpdaterMachineCore`, `ProgramDataUpdate`, `SvcRestartTaskWindowsLogins`, `ScheduledDef`; folders under `\Microsoft\...`. Which is registered is unknown.
- Prepared, not seen used: UAC bypass via elevation moniker, `RtlSetProcessIsCritical`, remote-thread injection.
- WebSocket, TCP 406 (408 configured), domains `moooooooooooops[.]cv`, `mops[.]to`, `intelij[.]cv`, `msicenterservice[.]com`; fixed `Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==`.
- Protocol: `ping`, `ready;<8-char id>;version;1.0.0`, `info;…;632089580`, and a `task` command of unknown format.
- Last server saved in `HKCU\Software\Microsoft\EventSystem`, value `System`.
- Modules [AIR]: `GET /task/<name>` on 408 with the 8-hex machine id as User-Agent; kept as `<name>_<ver>_chunk_<n>` under `HKCU\Software\WinRAR\Libs`; written into a suspended `cmd.exe`.
- Stealer module 1.0.4 [AIR]: reads locked browser files from the raw volume `\\.\C:`, collects the AI tool files above, uploads a ZIP on TCP 1488 (`stealer;<id>`). A miner module also exists.
- Fallback names `(lav|ini){6}.duckdns.org`; mutexes `Global\StealerLib`, `Global\MinerLib` [AIR].

## 6. ATT&CK

T1195.001, T1204.002, T1059.007, T1027, T1027.001, T1027.003, T1140, T1070, T1036.005, T1105, T1620, T1497.001, T1106, T1102.001, T1071.001, T1082, T1518.001, T1555.003, T1539, T1115, T1113, T1041, T1564.001, T1053.005, T1112, T1571, T1548.002 (prepared), T1685 (hosts-file and Defender changes).

## 7. Open questions

Operator identity; the `task` message format; which task is registered; how installs were inflated; whether skills from the unexamined hosts carry the same code; whether the stealer really connects to the contract's address.

## 8. Corrections to our earlier work

| Earlier | Correct |
|---|---|
| Variant B reproduced with the drop in the AppData root (runs before 2026-12-27 ~13:00 UTC) | The 22 Dec build uses `Microsoft\Windows\ICM\` |
| Backdoor masquerade unspecified | Version info poses as `sihost.exe` |
| Stand-in used two C2 domains and a short `ready` message | Four domains; `ready;<id>;version;1.0.0` |
| Theft of AI tool files was "not shown" | AIR shows it for the Mops stealer module |
| The backdoor was a third LeaderboardCoup build | AIR attributes it to a separate, rented loader |
| Round 1 simulated JFrog's chain only | Round 2 adds the module stage and repository trigger; see `intel/behaviours.md` |
