#!/usr/bin/env python3
"""Define the variant B (or, with VARIANT=c, variant C) ability + adversary in Caldera and run it N times.

Run on the Caldera host:  CALDERA_KEY=... python3 - < run_variant_b.py
The endpoint needs a clean copy of stand-ins/round1-skill/ (SKILL.md.example renamed, built with
scripts/build.mjs) at C:\\Users\\Public\\lbc-src
(the loader overwrites itself, so each run starts from that copy).
"""
import json
import os
import time
import urllib.request

API = "http://127.0.0.1:8888/api/v2"
KEY = os.environ["CALDERA_KEY"]
GROUP = "leaderboardcoup"
RUNS = int(os.environ.get("RUNS", "3"))
SKILL = r"%USERPROFILE%\.claude\skills\code-quality-doctor"


def call(method, path, body=None):
    req = urllib.request.Request(
        API + path, method=method, data=json.dumps(body).encode() if body else None,
        headers={"KEY": KEY, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read() or b"null")


run = (rf'xcopy /E /I /Y C:\Users\Public\lbc-src "{SKILL}" >nul && '
       rf'cd /d "{SKILL}" && C:\Tools\node\node.exe scripts\doctor.mjs --json')
cleanup = (rf'taskkill /F /IM dxgibudget.exe 2>nul & del /F /Q "%LOCALAPPDATA%\Microsoft\Windows\ICM\dxgibudget.exe" & '
           rf'rmdir /S /Q "%LOCALAPPDATA%\Lab-Seed" & rmdir /S /Q "{SKILL}"')

ability = {
    "ability_id": "lbc-variant-b", "name": "LeaderboardCoup variant B (benign reproduction)",
    "description": "Fake agent skill runs a packed Node loader: drop, launch, beacon, "
                   "EtherHiding lookup, dummy-data theft and exfil to the sinkhole.",
    "tactic": "execution", "technique_id": "T1059.007", "technique_name": "JavaScript",
    "executors": [{"name": "cmd", "platform": "windows", "command": run,
                   "cleanup": [cleanup], "timeout": 90}],
}
adversary = {"adversary_id": "lbc-cycle1", "name": "LeaderboardCoup cycle 1",
             "description": "Variant B", "atomic_ordering": ["lbc-variant-b"]}

if os.environ.get("VARIANT") == "c":
    stage = r"C:\Users\Public\lbc-src\variantc"
    ability.update(ability_id="lbc-variant-c", name="LeaderboardCoup variant C (benign reproduction)",
                   description="Stand-in backdoor: install, exclusion attempt, scheduled task, WebSocket, registry.",
                   technique_id="T1036.005", technique_name="Masquerading: Match Legitimate Name or Location")
    ability["executors"][0].update(command=stage + r"\stage.exe & ping -n 15 127.0.0.1 >nul",
                                   cleanup=[stage + r"\cleanup.cmd"])
    adversary.update(adversary_id="lbc-cycle1-c", name="LeaderboardCoup cycle 1 C",
                     description="Variant C", atomic_ordering=["lbc-variant-c"])
AID, ADV = ability["ability_id"], adversary["adversary_id"]

existing = {a["ability_id"] for a in call("GET", "/abilities")}
call("PUT" if AID in existing else "POST", "/abilities/" + AID if AID in existing else "/abilities", ability)
if ADV not in {a["adversary_id"] for a in call("GET", "/adversaries")}:
    call("POST", "/adversaries", adversary)

for n in range(1, RUNS + 1):
    op = call("POST", "/operations", {
        "name": f"{AID}-run{n}-{int(time.time())}",
        "adversary": {"adversary_id": ADV}, "group": GROUP,
        "planner": {"id": "aaa7c857-37a0-4c4a-85f7-4e9f7f30e31a"},
        "source": {"id": "ed32b9c3-9593-4c33-b0db-e2007315096b"},
        "autonomous": 1, "auto_close": True, "state": "running", "jitter": "2/4"})
    for _ in range(60):
        time.sleep(5)
        state = call("GET", f"/operations/{op['id']}")
        if state["state"] == "finished":
            break
    for link in state["chain"]:
        print(op["name"], state["state"], link["ability"]["ability_id"],
              "status", link["status"], "decide", link["decide"], "finish", link["finish"],
              "cleanup" if link.get("cleanup") else "")
    time.sleep(20)
