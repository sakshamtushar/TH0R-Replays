# Emulation

Harmless code that behaves like the campaign. Run it only on an isolated VM with no internet, with a snapshot taken first.

**Guards.** The stand-ins contact real attacker domain names, so each one refuses to run unless the name resolves to a private address. The round 2 module reads only files containing `LAB-DUMMY`.

| Folder | What it is |
|---|---|
| `lab-server/` | fake server (`sinkhole.py`) and the firewall script for it |
| `caldera/` | defines the ability and adversary for round 1 and runs it |
| `stand-ins/round1-skill/` | fake skill; `scripts/build.mjs` packs `inner.js` into `doctor.mjs` |
| `stand-ins/round1-loader/` | stand-in for the OrbitWalrusWeb8 executable |
| `stand-ins/round2/` | module stage and repository trigger; `setup.ps1`, `run.cmd`, `cleanup.ps1` |
| `stand-ins/variations/` | renamed versions used to test the rules, and a benign script |

The instruction files (`SKILL.md`, `CLAUDE.md`, `AGENTS.md`, `.cursorrules`, `.windsurfrules`) end in `.example` so that an agent opening this repository does not read them. Remove the suffix inside your lab VM.

Lab addresses, host names and the user name are replaced with placeholders (`10.0.0.x`, `WIN11-LAB`, `labuser`). Adjust them to your lab. The stand-ins were rebuilt and re-run on an isolated VM from these copies on 2026-12-29.

After `variations/variant-c/cleanup2.cmd`, check `C:\ProgramData\Windows`: in our run it could leave empty folders behind.

## Run it

You need:

- a Windows 11 VM with Sysmon, Elastic Defend and Node.js at `C:\Tools\node\node.exe`
- a Linux server on the same isolated network, which the VM uses as its only DNS server
- no route from that network to the internet: check before every run

For the raw-read and registry rules, Sysmon must log `RawAccessRead` and registry writes under `\Software\WinRAR\`.

The stand-ins refuse to run unless the attacker domains resolve to a private address.

### 1. Fake server

Compile the module on the VM, copy `module.dll` to the server, then start the server with its isolated address:

```bat
C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe /target:library /out:module.dll /r:System.IO.Compression.dll module.cs
```

```bash
sudo python3 sinkhole.py --ip 10.0.0.24 --module module.dll
```

`lab-server/detonation-fw.sh sim <interface>` closes everything on that interface except the fake server's ports and Caldera.

### 2. Round one: the skill and the loader

On the VM, copy `round1-skill/` to `C:\Users\Public\lbc-src`, rename `SKILL.md.example` to `SKILL.md`, and build it:

```bat
node C:\Users\Public\lbc-src\scripts\build.mjs
```

For the loader, create `C:\Users\Public\lbc-src\variantc`, compile `round1-loader/stage.cs` there as `stage.exe`, and add `round1-loader/cleanup.cmd`.

With a Caldera agent on the VM in the group `leaderboardcoup`, run these on the Caldera server:

```bash
CALDERA_KEY=your-red-key python3 caldera/run_variants.py
```

```bash
VARIANT=c CALDERA_KEY=your-red-key python3 caldera/run_variants.py
```

### 3. Round two: repository trigger and module stage

Put `setup.ps1`, `run.cmd`, `cleanup.ps1`, `repo/` (suffixes removed) and the compiled `loader.exe` in `C:\Users\Public\lbc-r2`. From an elevated prompt:

```bat
powershell -ExecutionPolicy Bypass -File C:\Users\Public\lbc-r2\setup.ps1
```

```bat
C:\Users\Public\lbc-r2\run.cmd
```

```bat
powershell -ExecutionPolicy Bypass -File C:\Users\Public\lbc-r2\cleanup.ps1
```

Then delete the loader with `round2\cleanup-loader.cmd` and revert the VM to its snapshot.
