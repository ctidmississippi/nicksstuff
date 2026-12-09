#!/usr/bin/env python3
"""The Daily Mississippian, automated edition.

Pulls live scores, standings, rankings, the Ole Miss schedule and the Oxford
forecast from public APIs, merges in the hand-refreshed tables in data/*.json
(KenPom, prep scores), and writes one static page. Stdlib only.
usage: build.py OUTDIR
"""
import json, sys, html, urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).parent
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "public")
NOW = datetime.now(ZoneInfo("America/Chicago"))
NOTES = []
E = html.escape
SITE = "https://site.api.espn.com/apis/site/v2/sports"
WEB = "https://site.web.api.espn.com/apis/v2/sports"
UA = {"User-Agent": "Mozilla/5.0 (nicholasncarr.com daily paper)"}


def get(url, tries=2):
    for i in range(tries):
        try:
            r = urllib.request.Request(url, headers=UA)
            return json.loads(urllib.request.urlopen(r, timeout=30).read())
        except Exception as e:
            err = e
    NOTES.append(f"FAILED {url}: {err}")
    return None


def local(name):
    p = HERE / "data" / name
    try:
        return json.loads(p.read_text())
    except Exception:
        return None


# ---------- scoreboards ----------
def scoreboard(path, extra=""):
    d = get(f"{SITE}/{path}/scoreboard?limit=300{extra}")
    out = []
    for ev in (d or {}).get("events", []):
        try:
            c = ev["competitions"][0]
            st = ev["status"]["type"]
            teams = {t["homeAway"]: t for t in c["competitors"]}
            a, h = teams["away"], teams["home"]
            out.append({
                "state": st.get("state"), "detail": st.get("shortDetail", ""),
                "away": a["team"].get("shortDisplayName") or a["team"]["displayName"],
                "home": h["team"].get("shortDisplayName") or h["team"]["displayName"],
                "as": a.get("score", ""), "hs": h.get("score", ""),
                "aw": a.get("winner"), "hw": h.get("winner"),
                "ar": (a.get("curatedRank") or {}).get("current", 99),
                "hr": (h.get("curatedRank") or {}).get("current", 99),
                "ole": "Ole Miss" in (a["team"]["displayName"] + h["team"]["displayName"]),
            })
        except Exception as e:
            NOTES.append(f"skip event: {e}")
    return out


def score_table(rows, limit=40, ranked_first=True):
    if not rows:
        return '<p class="none">No games today.</p>'
    order = {"in": 0, "post": 1, "pre": 2}
    rows = sorted(rows, key=lambda r: (not r["ole"], order.get(r["state"], 3),
                                       min(r["ar"], r["hr"])))[:limit]
    h = ['<table class="sc">']
    for r in rows:
        def side(n, s, w, rk):
            rank = f'<sup>{rk}</sup> ' if rk and rk < 26 else ""
            return (f'<td class="t{" w" if w else ""}">{rank}{E(n)}</td>'
                    f'<td class="n{" w" if w else ""}">{E(str(s))}</td>')
        cls = " ole" if r["ole"] else ""
        h.append(f'<tr class="g{cls}">{side(r["away"], r["as"], r["aw"], r["ar"])}'
                 f'{side(r["home"], r["hs"], r["hw"], r["hr"])}'
                 f'<td class="st">{E(r["detail"])}</td></tr>')
    h.append("</table>")
    return "".join(h)


# ---------- standings ----------
def stat(entry, *names):
    m = {s.get("name"): s.get("displayValue", "") for s in entry.get("stats", [])}
    for n in names:
        if n in m and m[n] != "":
            return m[n]
    return ""


def standings(path, cols):
    d = get(f"{WEB}/{path}/standings?level=3") or get(f"{WEB}/{path}/standings")
    if not d:
        return '<p class="none">Standings unavailable.</p>'
    groups = []

    def walk(node):
        if node.get("standings", {}).get("entries"):
            groups.append((node.get("name", ""), node["standings"]["entries"]))
        for c in node.get("children", []):
            walk(c)
    walk(d)
    out = []
    for name, ents in groups:
        ents = sorted(ents, key=lambda e: float(stat(e, "playoffSeed", "rank") or 99)
                      if (stat(e, "playoffSeed", "rank") or "x").replace(".", "").isdigit() else 99)
        rows = "".join(
            "<tr><td class=t>{}</td>{}</tr>".format(
                E(e["team"].get("shortDisplayName") or e["team"]["displayName"]),
                "".join(f"<td class=n>{E(stat(e, *c[1]))}</td>" for c in cols))
            for e in ents)
        head = "".join(f"<th>{c[0]}</th>" for c in cols)
        out.append(f'<h4>{E(name)}</h4><table class="sd"><tr><th></th>{head}</tr>{rows}</table>')
    return "".join(out) or '<p class="none">Standings unavailable.</p>'


# ---------- polls ----------
def poll(path, label):
    d = get(f"{SITE}/{path}/rankings")
    try:
        r = d["rankings"][0]
        items = r["ranks"][:25]
        rows = "".join(
            f'<tr><td class="n">{i["current"]}</td><td class="t{" ole" if "Ole Miss" in i["team"].get("location", "")+i["team"].get("name", "") else ""}">'
            f'{E(i["team"].get("location", "")+" "+i["team"].get("name", ""))}</td>'
            f'<td class="n">{E(i.get("recordSummary", ""))}</td></tr>' for i in items)
        return f'<h4>{E(label)}</h4><table class="sd">{rows}</table>'
    except Exception as e:
        NOTES.append(f"poll {path}: {e}")
        return ""


# ---------- Ole Miss ----------
def ole_schedule(path, n=6):
    d = get(f"{SITE}/{path}/teams/145/schedule")
    rows = []
    try:
        for ev in d["events"]:
            c = ev["competitions"][0]
            opp = [t for t in c["competitors"] if t["team"]["id"] != "145"][0]
            me = [t for t in c["competitors"] if t["team"]["id"] == "145"][0]
            at = "at " if me.get("homeAway") == "away" else "vs. "
            done = ev["competitions"][0]["status"]["type"]["completed"]
            def sc(t):
                s = t.get("score")
                return s.get("displayValue") if isinstance(s, dict) else s
            res = ""
            if done:
                res = ("W " if me.get("winner") else "L ") + f"{sc(me)}-{sc(opp)}"
            dt = datetime.fromisoformat(ev["date"].replace("Z", "+00:00")).astimezone(ZoneInfo("America/Chicago"))
            rows.append((dt, f'<tr><td class="n">{dt.strftime("%b %-d")}</td><td class="t">{at}{E(opp["team"]["displayName"])}</td>'
                             f'<td class="n">{E(res) or dt.strftime("%-I:%M %p")}</td></tr>', done))
    except Exception as e:
        NOTES.append(f"schedule {path}: {e}")
    if not rows:
        return '<p class="none">Schedule unavailable.</p>'
    past = [r for r in rows if r[2]][-3:]
    nxt = [r for r in rows if not r[2]][:n]
    return '<table class="sd">' + "".join(r[1] for r in past + nxt) + "</table>"


# ---------- weather ----------
def weather():
    p = get("https://api.weather.gov/points/34.3665,-89.5192")
    try:
        f = get(p["properties"]["forecast"])
        per = f["properties"]["periods"][:4]
        return "".join(
            f'<p class="wx"><b>{E(x["name"])}:</b> {x["temperature"]}&deg; {E(x["shortForecast"])}, wind {E(x["windSpeed"])}.</p>'
            for x in per)
    except Exception as e:
        NOTES.append(f"weather: {e}")
        return '<p class="none">Forecast unavailable.</p>'


# ---------- hand-refreshed tables ----------
def kenpom():
    d = local("kenpom.json")
    if not d:
        return '<p class="none">KenPom table not loaded yet.</p>'
    rows = "".join(
        f'<tr><td class="n">{r[0]}</td><td class="t{" ole" if "Mississippi" in r[1] and "State" not in r[1] else ""}">{E(r[1])}</td>'
        f'<td class="n">{E(r[2])}</td><td class="n">{E(r[3])}</td><td class="n">{E(r[4])}</td></tr>'
        for r in d["rows"][:25])
    return (f'<table class="sd"><tr><th>#</th><th></th><th>Conf</th><th>W-L</th><th>AdjEM</th></tr>{rows}</table>'
            f'<p class="src">KenPom, as of {E(d.get("as_of", "?"))}.</p>')


def prep():
    d = local("prep.json")
    if not d:
        return '<p class="none">Prep scores not loaded yet.</p>'
    return "".join(f'<h4>{E(k)}</h4>' + "".join(f"<p class=wx>{E(x)}</p>" for x in v)
                   for k, v in d.get("groups", {}).items()) + f'<p class="src">As of {E(d.get("as_of", "?"))}.</p>'


# ---------- assemble ----------
ncaam = scoreboard("basketball/mens-college-basketball", "&groups=50")
cfb = scoreboard("football/college-football", "&groups=80")
nba = scoreboard("basketball/nba")
nhl = scoreboard("hockey/nhl")
nfl = scoreboard("football/nfl")

NBA_COLS = [("W", ("wins",)), ("L", ("losses",)), ("PCT", ("winPercent",)), ("GB", ("gamesBehind",)), ("STRK", ("streak",))]
NHL_COLS = [("GP", ("gamesPlayed",)), ("W", ("wins",)), ("L", ("losses",)), ("OT", ("otLosses",)), ("PTS", ("points",))]
NFL_COLS = [("W", ("wins",)), ("L", ("losses",)), ("T", ("ties",)), ("PCT", ("winPercent",))]

cards = [
    ("Ole Miss basketball", ole_schedule("basketball/mens-college-basketball")),
    ("Ole Miss football", ole_schedule("football/college-football", 3)),
    ("Oxford forecast", weather()),
    ("College basketball scores", score_table(ncaam, 45)),
    ("Top 25 men's basketball", poll("basketball/mens-college-basketball", "AP poll")),
    ("KenPom top 25", kenpom()),
    ("College football scores", score_table(cfb, 30)),
    ("NBA scores", score_table(nba)),
    ("NBA standings", standings("basketball/nba", NBA_COLS)),
    ("NHL scores", score_table(nhl)),
    ("NHL standings", standings("hockey/nhl", NHL_COLS)),
    ("NFL scores", score_table(nfl)),
    ("NFL standings", standings("football/nfl", NFL_COLS)),
    ("Mississippi prep scoreboard", prep()),
]

CSS = """
:root{--ink:#161616;--mute:#6e6c67;--rule:#cfccc4;--paper:#f1efea;--red:#8b1a1a}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.4 Georgia,serif}
.w{max-width:1180px;margin:0 auto;padding:0 20px 48px}
.np{text-align:center;padding:18px 0 4px}
.np h1{font-family:"UnifrakturMaguntia",Georgia,serif;font-weight:400;font-size:clamp(44px,8vw,86px);line-height:1;margin:0}
.dl{display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;border-top:1px solid var(--ink);border-bottom:3px double var(--ink);padding:7px 0;font:700 12px system-ui,sans-serif}
.dl span{font-weight:500}
.grid{columns:3 340px;column-gap:26px;margin-top:16px}
section{break-inside:avoid;margin:0 0 22px;padding-top:6px;border-top:2px solid var(--ink)}
h2{font:800 13px system-ui,sans-serif;letter-spacing:.06em;text-transform:uppercase;margin:4px 0 8px}
h4{font:700 11px system-ui,sans-serif;letter-spacing:.05em;text-transform:uppercase;color:var(--mute);margin:12px 0 3px}
table{width:100%;border-collapse:collapse;font:13px/1.35 system-ui,sans-serif}
td,th{padding:3px 4px;border-bottom:1px solid var(--rule);text-align:right}td.t,th:first-child{text-align:left}th{font-size:10px;color:var(--mute);font-weight:600}
td.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
tr.g td.t{width:36%}tr.g td.n{width:9%}td.st{color:var(--mute);font-size:11px;text-align:right;white-space:nowrap}
.w{}td.w{font-weight:700}tr.ole td,td.ole{background:#f6e3e3;color:var(--red);font-weight:700}
sup{font-size:9px;color:var(--mute)}
.wx{margin:4px 0}.none,.src{color:var(--mute);font:12px system-ui,sans-serif}
.ft{margin-top:10px;font:12px system-ui,sans-serif;color:var(--mute);border-top:1px solid var(--rule);padding-top:8px}
@media(prefers-color-scheme:dark){:root{--ink:#e8e6e0;--mute:#a09d95;--rule:#3a3935;--paper:#15140f}tr.ole td,td.ole{background:#3a1c1c;color:#f0a8a8}}
"""

body = "".join(f"<section><h2>{E(t)}</h2>{h}</section>" for t, h in cards)
page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>The Daily Mississippian</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=UnifrakturMaguntia&display=swap" rel="stylesheet">
<style>{CSS}</style></head><body><div class="w">
<header class="np"><h1>The Daily Mississippian</h1></header>
<div class="dl"><b>{NOW.strftime("%A, %B %-d, %Y")}</b><span>Oxford, Mississippi &middot; updated {NOW.strftime("%-I:%M %p")} CT, rebuilt hourly</span></div>
<div class="grid">{body}</div>
<p class="ft"><a href="../">Nick's stuff</a> &middot; <a href="../bigboard/">The Big Board</a></p>
</div></body></html>"""
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "index.html").write_text(page)
(OUT / "build_notes.txt").write_text("\n".join(NOTES) or "ok")
print("\n".join(NOTES) or "ok")
