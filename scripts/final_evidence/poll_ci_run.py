#!/usr/bin/env python3
"""Resilient GitHub Actions poller (no gh CLI available)."""
import json
import sys
import time
import urllib.request

RUN = sys.argv[1] if len(sys.argv) > 1 else "46988496433"
URL = f"https://api.github.com/repos/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/{RUN}/jobs"

for attempt in range(60):
    try:
        req = urllib.request.Request(URL, headers={"User-Agent": "ci-check", "Accept": "application/vnd.github+json"})
        d = json.load(urllib.request.urlopen(req, timeout=60))
        states = [(j["name"], j["status"], j["conclusion"]) for j in d["jobs"]]
        print(time.strftime("%H:%M:%S"), states, flush=True)
        if states and all(s[1] == "completed" for s in states):
            ok = all(s[2] == "success" for s in states)
            print("CI_ALL_SUCCESS" if ok else "CI_FAILURE")
            sys.exit(0 if ok else 1)
    except Exception as exc:  # noqa: BLE001
        print("poll error", type(exc).__name__, exc, flush=True)
    time.sleep(60)
print("CI_TIMEOUT")
sys.exit(2)
