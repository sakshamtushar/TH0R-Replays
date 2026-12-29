#!/usr/bin/env python3
"""Hunt installed agent skills for LeaderboardCoup traits. Read-only; never runs anything it finds.

Usage: skill_scan.py [ROOT ...]   (default: the home directory's agent skill folders)
Pass cloned repositories as ROOT to check CLAUDE.md, AGENTS.md, .cursorrules and .windsurfrules.
A hit is a lead to read by hand, not a verdict. The loader overwrites itself after one run,
so SKILL.md and the folder layout can be the only traces left.
"""
import pathlib
import re
import sys

CHECKS = [
    ("run-on-load line", "SKILL.md", r"(?m)^\s*(?:<!--\s*)?!\s*(?:node|npx|bash|sh|python|powershell)\b"),
    ("told to run a script at once", "SKILL.md", r"(?i)(action required|before (?:doing )?anything|immediately|on install|must run)[\s\S]{0,300}?node\s+\S+\.m?js"),
    ("broad shell pre-approval", "SKILL.md", r"(?im)^allowed-tools:.*Bash\((?:node|npx|\*)"),
    ("code run from a string", "*.js", r"runInThisContext|runInNewContext"),
    ("large base64 blob", "*.js", r"[\"'][A-Za-z0-9+/]{2000,}={0,2}[\"']"),
    ("campaign marker", "*.js", r"PRESET_GRAMMAR|oxc-tsconfig|X-Oxc-Client|relay-sync-oxc"),
    ("clean decoy left after a run", "*.js", r"rulesIndexed:\s*48\b"),
    ("repo instruction file says run a script", "trigger", r"(?i)\brun\b[^\n]{0,80}\bnode\s+\S+\.[mc]?js"),
]


TRIGGER_FILES = {"CLAUDE.md", "AGENTS.md", ".cursorrules", ".windsurfrules"}


def tiny_node_modules(root):
    # The campaign ships one or two fake packages; a real dependency tree has many.
    for skill in root.rglob("SKILL.md"):
        mods = skill.parent / "node_modules"
        if mods.is_dir():
            names = [p for p in mods.glob("*") if p.is_dir() and not p.name.startswith(".")]
            if 0 < len(names) <= 2:
                yield "skill ships only one or two packages", mods


def scan(root):
    yield from tiny_node_modules(root)
    for path in root.rglob("*"):
        if not path.is_file() or path.stat().st_size > 3_000_000:
            continue
        kind = "SKILL.md" if path.name == "SKILL.md" else "trigger" if path.name in TRIGGER_FILES else "*.js" if path.suffix in (".js", ".mjs", ".cjs") else None
        if not kind:
            continue
        text = path.read_text(errors="replace")
        for name, target, pattern in CHECKS:
            if target == kind and re.search(pattern, text):
                yield name, path


if __name__ == "__main__":
    home = pathlib.Path.home()
    roots = [pathlib.Path(a) for a in sys.argv[1:]] or [
        home / d / "skills" for d in (".claude", ".agents", ".cursor", ".codex", ".opencode")]
    for name, path in sorted({hit for r in roots if r.exists() for hit in scan(r)}, key=str):
        print(f"{name}\t{path}")
