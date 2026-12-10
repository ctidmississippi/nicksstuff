#!/usr/bin/env python3
"""This Week's Football: ESPN scoreboard -> football/index.html (stdlib only)."""
import json, os, sys, html, datetime as dt, urllib.request
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__)); CT = ZoneInfo("America/Chicago"); e = html.escape
NOW = dt.datetime.now(CT); TODAY = NOW.date()
U = "https://site.api.espn.com/apis/site/v2/sports/football/college-football/scoreboard?limit=500&dates=%s&groups=%s"
def get(u):
    for _ in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "agate-builder"}), timeout=30) as r: return json.load(r)
        except Exception: pass
    return None
jobs = [U % ((TODAY + dt.timedelta(days=o)).strftime("%Y%m%d"), g) for o in range(-1, 8) for g in (80, 81, 35, 58)]
with ThreadPoolExecutor(12) as ex: res = list(ex.map(get, jobs))
if sum(r is None for r in res) > len(jobs) // 3: sys.exit("too many ESPN errors")
def tstr(w): return w.strftime("%-I:%M").replace(":00", "") + (" a.m." if w.hour < 12 else " p.m.")
def klass(note):
    n = note.lower()
    if "division iii" in n: return "D3"
    if "division ii" in n: return "D2"
    if "fcs" in n: return "FCS"
    return None
seen, rows = set(), {"FBS": [], "FCS": [], "D2": [], "D3": []}
for (u, r) in zip(jobs, res):
    grp = u.rsplit("=", 1)[1]
    for ev in (r or {}).get("events", []):
        if ev["id"] in seen: continue
        c = ev["competitions"][0]; cs = sorted(c["competitors"], key=lambda x: x.get("homeAway") != "away")
        if len(cs) != 2: continue
        note = " ".join(n.get("headline", "") for n in c.get("notes", []) if n.get("headline"))
        k = klass(note) or {"80": "FBS", "81": "FCS"}.get(grp)
        if not k: continue          # DII/DIII regular-season leakage etc.
        if k == "FBS" and grp != "80": continue
        seen.add(ev["id"])
        st = ev["status"]["type"]; w = dt.datetime.fromisoformat(ev["date"].replace("Z", "+00:00")).astimezone(CT)
        def nm(x):
            t = x["team"]; n = t.get("location") or t.get("shortDisplayName") or t.get("displayName"); rk = (x.get("curatedRank") or {}).get("current")
            return (f"No. {rk} " if rk and rk <= 25 else "") + n
        a, h = cs; sep = "vs." if c.get("neutralSite") else "at"
        if "TB" in (a["team"].get("location") or "")[:2] or "TB" in (h["team"].get("location") or "")[:2]: pass
        tv = ", ".join(sorted({n for b in c.get("broadcasts", []) for n in b.get("names", [])}))
        if st["state"] == "pre": right = "TBA" if st.get("shortDetail") in ("TBD", "TBA") else tstr(w)
        elif st["state"] == "in": right = f'{a.get("score")}-{h.get("score")} · {st.get("shortDetail")}'
        else: right = f'Final {a.get("score")}-{h.get("score")}'
        rows[k].append((w, f'<div class="g" data-t="{e(nm(a)+" "+nm(h))}"><span class="mu">{e(nm(a))} {sep} {e(nm(h))}{(" <i>"+e(note)+"</i>") if note else ""}</span><span class="tv">{e(tv)}</span><span class="tm">{e(right)}</span></div>'))
TITLES = {"FBS": "FBS · bowls and College Football Playoff", "FCS": "FCS · playoffs", "D2": "Division II · playoffs", "D3": "Division III · playoffs"}
body = nav = ""; total = 0
for k in ("FBS", "FCS", "D2", "D3"):
    rs = sorted(rows[k], key=lambda x: x[0])
    if not rs: continue
    total += len(rs); days = ""
    for d in sorted({r[0].date() for r in rs}):
        days += f'<h3>{d.strftime("%A, %b. %-d")} <span>({sum(1 for r in rs if r[0].date()==d)})</span></h3><div class="cols">' + "".join(r[1] for r in rs if r[0].date() == d) + "</div>"
    nav += f'<a href="#{k}">{k}</a>'
    body += f'<section id="{k}"><h2>{e(TITLES[k])} <span>({len(rs)} games)</span></h2>{days}</section>'
if not body: body = '<p class="sub">No games in the next week.</p>'
now = NOW.strftime("%-I:%M %p CT, %b. %-d")
css = open(os.path.join(HERE, "style.css")).read()
page = f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>This Week's Football</title>
<style>{css}</style></head><body><div class="wrap">
<h1>This Week's Football</h1><div class="sub">{total} games · yesterday through next week · all times Central · updated {now}</div>
<nav><a href="/agates/">Hub</a>{nav}<a href="/brackets/">Brackets</a><a href="/bowl/">Bowls</a></nav>
<input id="q" type="search" placeholder="Find a school…" aria-label="Filter by school">
{body}
<script>const q=document.getElementById("q");q.addEventListener("input",()=>{{const v=q.value.trim().toLowerCase();
document.querySelectorAll(".g").forEach(el=>el.classList.toggle("hide",!!v&&!(el.dataset.t||"").toLowerCase().includes(v)));
document.querySelectorAll("section").forEach(s=>{{s.classList.toggle("hide",!!v&&!s.querySelector(".g:not(.hide)"));
s.querySelectorAll(".cols").forEach(c=>{{const none=!c.querySelector(".g:not(.hide)");c.classList.toggle("hide",none);c.previousElementSibling.classList.toggle("hide",none)}})}})}});</script>
</div>{open(os.path.join(HERE, "agnav.html")).read()}</body></html>'''
open(os.path.join(HERE, "index.html"), "w").write(page); print(total, {k: len(v) for k, v in rows.items()})
