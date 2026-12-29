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
