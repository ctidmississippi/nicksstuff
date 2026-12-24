#!/usr/bin/env python3
"""LA28 schedule page (nicholasncarr.com/olympics/la28-schedule/).
Turns data.csv (every LA28 session from the olympics.com schedule, Central Time) into sessions.json,
which index.html loads. Surfing reserve days are left out.
Run: python3 olympics/la28-schedule/build.py
"""
import csv, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
rows = []
with open(os.path.join(HERE, "data.csv"), newline="") as f:
    for r in csv.DictReader(f):
        if r["event"] == "Reserve Day":
            continue
        rows.append([r["date"], r["start"], r["end"], r["sport"], r["session"], r["venue"], r["event"],
                     int(r["gold_medals"] or 0), int(r["bronze_matches"] or 0)])
rows.sort(key=lambda x: (x[0], x[1], x[4]))
with open(os.path.join(HERE, "sessions.json"), "w") as f:
    f.write("[\n" + ",\n".join(json.dumps(x, ensure_ascii=False) for x in rows) + "\n]\n")
print(len(rows), "sessions")
