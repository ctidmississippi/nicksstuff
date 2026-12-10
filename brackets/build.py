#!/usr/bin/env python3
"""Builds brackets/index.html from the ESPN scoreboard API (stdlib only).
Run from anywhere:  python3 brackets/build.py   (exits non-zero on failure, so CI can fall back)."""
import json, re, html, sys, os, datetime as dt, urllib.request
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo
CT = ZoneInfo("America/Chicago"); UTC = dt.timezone.utc
HERE = os.path.dirname(os.path.abspath(__file__)); e = html.escape
BASE = "https://site.api.espn.com/apis/site/v2/sports/"

def fetch(job):
    sport, params = job
    u = BASE + sport + "/scoreboard?" + params + "&limit=300"
    for _ in range(3):
        try:
            return job, json.load(urllib.request.urlopen(u, timeout=30)).get("events", [])
        except Exception:
            pass
    raise RuntimeError("ESPN fetch failed: " + u)

def days(a, b):
    d = a
    while d <= b:
        yield d.strftime("%Y%m%d"); d += dt.timedelta(days=1)

def headline(ev):
    return " ".join(n.get("headline", "") or "" for n in ev["competitions"][0].get("notes", []))

def collect(jobs):
    out = {}
    with ThreadPoolExecutor(16) as ex:
        for job, evs in ex.map(fetch, jobs):
            out[job] = evs
    return out

# ---------- normalise ----------
def short(n):
    n = n.replace("State", "St.").replace("Saint ", "St. ")
    return n
def parse(ev, seeds=None):
    c = ev["competitions"][0]; t = ev["status"]["type"]
    tm = []
    for x in c["competitors"]:
        loc = x["team"].get("location", "") or ""
        tbd = loc.upper().startswith(("TB", "TBD")) or loc.strip() == ""
        nm = None if tbd else short(loc)
        s = (x.get("curatedRank") or {}).get("current", 99)
        sd = "" if (s in (99, 0) or tbd) else str(s)
        if seeds and nm in seeds: sd = str(seeds[nm])
        tm.append(dict(name=nm, seed=sd, score=x.get("score"), win=bool(x.get("winner")), home=x.get("homeAway")))
    # order: away first, home second (reads "A at B" / listed top-down)
    tm.sort(key=lambda z: 0 if z["home"] == "away" else 1)
    when = dt.datetime.fromisoformat(ev["date"].replace("Z", "+00:00")).astimezone(CT)
    notes = " ".join((n.get("text") or n.get("headline") or "") for n in c.get("notes", []))
    pens = re.search(r"(.+?) win (\d+-\d+) on penalties", notes)
    return dict(id=ev["id"], when=when, state=t["state"], detail=t.get("shortDetail", ""), teams=tm,
                pens=(pens.group(1), pens.group(2)) if pens else None, head=headline(ev))

def fmt_time(w):
    h = w.hour % 12 or 12; m = w.minute
    return f"{h}" + ("" if m == 0 else f":{m:02d}") + (" a.m." if w.hour < 12 else " p.m.")
def fmt_when(g):
    w = g["when"]; d = f"{w.strftime('%a')}, {w.strftime('%b')}. {w.day}"
    if g["state"] == "post":
        extra = f" · {g['pens'][0]} {g['pens'][1]} pens" if g.get("pens") else ""
        return d + " · Final" + extra
    if g["state"] == "in": return d + " · " + g["detail"] + " · live"
    return d + " · " + fmt_time(w) + " CT"

# ---------- tree ----------
def mk(g=None, teams=None, kids=None, when=""):
    n = dict(g=g, kids=kids or [], when=when, pad=0, teams=teams or [None, None])
    return n
def game_node(g, kids=None):
    return mk(g, [dict(t) for t in g["teams"]], kids, fmt_when(g))
def winner_of(n):
    if n["g"] and n["g"]["state"] == "post":
        for t in n["g"]["teams"]:
            if t["win"]: return t
        a, b = n["g"]["teams"]
        try:
            if int(a["score"]) != int(b["score"]): return a if int(a["score"]) > int(b["score"]) else b
        except Exception: pass
    return None

def link(games):
    """Participation tree: each team's previous game feeds the next one."""
    games = sorted(games, key=lambda g: (g["when"], g["id"]))
    last = {}; nodes = {}; used = set()
    for g in games:
        kids = []
        for t in g["teams"]:
            k = last.get(t["name"])
            if k: kids.append(k); used.add(k["g"]["id"])
        n = game_node(g, kids); nodes[g["id"]] = n
        for t in g["teams"]:
            if t["name"]: last[t["name"]] = n
    return [n for i, n in nodes.items() if i not in used]

def derived(kids, when):
    tm = []
    for k in kids:
        w = winner_of(k)
        tm.append(dict(name=w["name"], seed=w["seed"], score="", win=False) if w else None)
    return mk(None, tm, kids, when)

def top(roots, order, slot_times, final_when):
    """Pair surviving roots (in `order`) up to a single final. slot_times: when-strings for synthesized rounds, in order."""
    def key(n):
        names = [t["name"] or "" for t in n["g"]["teams"]] if n["g"] else []
        for i, o in enumerate(order):
            if any(o.lower() in x.lower() for x in names): return i
        return 99
    roots = sorted(roots, key=key); times = list(slot_times)
    while len(roots) > 1:
        nxt = []
        for i in range(0, len(roots), 2):
            if i + 1 >= len(roots): nxt.append(roots[i]); continue
            w = times.pop(0) if times else ""
            nxt.append(derived([roots[i], roots[i + 1]], w))
        roots = nxt
    if roots and roots[0]["g"] is None and final_when: roots[0]["when"] = final_when
    return roots[0]

def finish(n):
    """Compute level, max level, leaf padding."""
    def depth(x, L):
        x["L"] = L; return max([L] + [depth(k, L + 1) for k in x["kids"]])
    mx = depth(n, 0)
    def padit(x):
        if not x["kids"]: x["pad"] = mx - x["L"]
        for k in x["kids"]: padit(k)
    padit(n); return mx

def card(n):
    rows = ""
    g = n["g"]; w = winner_of(n) if g else None
    for i, t in enumerate(n["teams"]):
        if not t or not t.get("name"):
            rows += '<div class="t tbd"><span class="sd"></span><span class="n">TBD</span><span class="sc"></span></div>'; continue
        sc = "" if (not g or g["state"] == "pre") else (t.get("score") or "")
        cls = "t" + (" w" if w is t or (w and w["name"] == t["name"]) else (" l" if w else ""))
        if g is None and t: cls = "t"
        rows += f'<div class="{cls}"><span class="sd">{e(t.get("seed") or "")}</span><span class="n" title="{e(t["name"])}">{e(t["name"])}</span><span class="sc">{e(str(sc))}</span></div>'
    wh = f'<div class="when">{e(n["when"])}</div>' if n["when"] else ""
    return f'<div class="m">{rows}{wh}</div>'
def render(n):
    k = "".join(f'<div class="kid">{render(x)}</div>' for x in n["kids"])
    p = f'<div class="pad" style="width:{214 * n["pad"] + 14 * (n["pad"] - 1)}px"></div>' if n["pad"] else ""
    return f'<div class="node">{p}{"<div class=kids>" + k + "</div>" if k else ""}{card(n)}</div>'
def tree(root, heads):
    mx = finish(root)
    hs = heads[-(mx + 1):] if len(heads) >= mx + 1 else heads
    h = "".join(f"<span>{e(x)}</span>" for x in hs)
    return f'<div class="scroll"><div class=heads>{h}</div>{render(root)}</div>'

# ---------- build ----------
today = dt.datetime.now(CT).date()
def D(m, d, y=2026): return dt.date(y, m, d)
jobs = []
for lg in ("usa.ncaa.m.1", "usa.ncaa.w.1"):
    for d in days(D(11, 17), D(12, 20)): jobs.append((f"soccer/{lg}", f"dates={d}"))
for grp in (35, 58, 81):
    for d in days(D(11, 19), D(12, 31)): jobs.append(("football/college-football", f"dates={d}&groups={grp}"))
    for d in days(D(1, 1, 2027), D(1, 12, 2027)): jobs.append(("football/college-football", f"dates={d}&groups={grp}"))
for d in days(D(12, 17), D(12, 31)): jobs.append(("football/college-football", f"dates={d}&groups=80"))
for d in days(D(1, 1, 2027), D(1, 27, 2027)): jobs.append(("football/college-football", f"dates={d}&groups=80"))
data = collect(jobs)

def pool(pred, seeds=None, sport_prefix=None):
    seen = {}
    for (sp, p), evs in data.items():
        if sport_prefix and not sp.startswith(sport_prefix): continue
        for ev in evs:
            if ev["id"] in seen: continue
            if pred(ev, sp): seen[ev["id"]] = parse(ev, seeds)
    return list(seen.values())

def has_head(s): return lambda ev, sp: s.lower() in headline(ev).lower()
def known(g): return all(t["name"] for t in g["teams"])

secs = []
# --- soccer
def soccer(sp, order, final_when_default):
    gs = pool(lambda ev, s: s == sp)
    kn = [g for g in gs if known(g)]; ph = sorted([g for g in gs if not known(g)], key=lambda g: g["when"])
    roots = link(kn)
    fw = final_when_default or (fmt_when(ph[-1]) if ph else "")
    sem_times = []
    root = top(roots, order, [fw], fw)
    return tree(root, ["First round", "Second round", "Third round", "Quarterfinals", "Semifinals", "Final"]), len(kn)
mh, mn = soccer("soccer/usa.ncaa.m.1", [], "Mon, Dec. 14 · 6 p.m. CT")
wh, wn = soccer("soccer/usa.ncaa.w.1", [], "Sun, Dec. 13 · time TBA")
secs.append(("msoc", "Men's Soccer", "NCAA DI tournament · 48 teams · semifinals Friday, Dec. 11; final Monday, Dec. 14. Numbers are the NCAA's seeds. Times Central. Scores update with each build.", mh))
secs.append(("wsoc", "Women's Soccer", "NCAA DI tournament · 64 teams · semifinals Thursday, Dec. 10; final Sunday, Dec. 13. Numbers are the NCAA's seeds. Times Central.", wh))

# --- D2 / D3 / FCS football
def football(name, order, slot_times, final_when, seeds=None, heads=None):
    gs = pool(has_head(name), seeds)
    kn = [g for g in gs if known(g)]; ph = sorted([g for g in gs if not known(g)], key=lambda g: g["when"])
    roots = link(kn)
    times = [fmt_when(g) for g in ph] or slot_times
    # placeholders: earlier-dated ones are the semis, the last is the final
    fin = final_when
    if ph and len(roots) <= 2 and not ph: pass
    return tree(top(roots, order, times, fin), heads), len(kn)
D2H = ["First round", "Second round", "Quarterfinals", "Semifinals", "Championship"]
D2H = ["First round", "Second round", "Quarterfinals", "Semifinals", "Championship"]
d2h, _ = football("Division II Championship", [], [], "Sat, Dec. 19 · McKinney, Texas", heads=D2H)
D3H = ["First round", "Second round", "Third round", "Quarterfinals", "Semifinals", "Championship"]
d3h, _ = football("Division III Championship", ["Whitewater", "Cortland", "Wheaton", "Baldwin"], ["Sat, Dec. 19", "Sat, Dec. 19"], "Sat, Jan. 3 · Stagg Bowl · Salem, Va.", heads=D3H)
FCS_SEEDS = {"Montana St.": 1, "Tarleton St.": 2, "South Dakota St.": 3, "Lamar": 4, "Stephen F. Austin": 5, "Youngstown St.": 6, "South Dakota": 7, "Mercer": 8,
             "North Dakota": 9, "Northern Arizona": 10, "Tennessee Tech": 11, "Lehigh": 12, "Illinois St.": 13, "Weber St.": 14, "Montana": 15, "Monmouth": 16}
FH = ["First round", "Second round", "Quarterfinals", "Semifinals", "Championship"]
fcs_pool = pool(has_head("FCS Championship"), FCS_SEEDS)
kn = [g for g in fcs_pool if known(g)]; ph = sorted([g for g in fcs_pool if not known(g)], key=lambda g: g["when"])
roots = link(kn)
fcs_times = [fmt_when(g) for g in ph if "Semifinal" in g["head"]] or ["Sat, Dec. 19", "Sat, Dec. 19"]
fcs_h = tree(top(roots, ["Montana St.", "Mercer", "Stephen F. Austin", "Austin Peay", "South Dakota St.", "Youngstown", "Tarleton", "South Dakota"],
                 fcs_times + [], "Mon, Jan. 11 · 6:30 p.m. CT · Nashville"), FH)
secs.append(("d2", "Division II Football", "28-team playoff · semifinals Saturday, Dec. 12; championship Saturday, Dec. 19 in McKinney, Texas. Seeds are the NCAA's regional seeds. Times Central.", d2h))
secs.append(("d3", "Division III Football", "32-team playoff · quarterfinals Saturday, Dec. 12; semifinals Dec. 19; Stagg Bowl Saturday, Jan. 3. The semifinal pairing follows the NCAA bracket quadrants. Times Central.", d3h))
secs.append(("fcs", "FCS Football", "24-team playoff · quarterfinals Dec. 11–12; semifinals Saturday, Dec. 19; championship Monday, Jan. 11 in Nashville. Seeds 1–16 are the NCAA's. Semifinal pairings follow the standard bracket line (1/8 with 4/5, 2/7 with 3/6) and will be confirmed when the NCAA posts them.", fcs_h))

# --- CFP
cfp = pool(has_head("College Football Playoff"), None)
r1 = [g for g in cfp if "First Round" in g["head"]]; qf = [g for g in cfp if "Quarterfinal" in g["head"]]
sf = sorted([g for g in cfp if "Semifinal" in g["head"]], key=lambda g: g["when"]); ch = [g for g in cfp if "National Championship" in g["head"]]
def r1_by_home_seed(s):
    for g in r1:
        for t in g["teams"]:
            if t["home"] == "home" and t["seed"] == str(s): return g
cfp_html = ""
qs = []
for g in sorted(qf, key=lambda g: g["when"]):
    seed = next((int(t["seed"]) for t in g["teams"] if t["name"] and t["seed"]), None)
    kid = r1_by_home_seed(9 - seed) if seed else None
    kn_ = game_node(r1_by_home_seed(9 - seed)) if kid else None
    n = game_node(g, [kn_] if kn_ else [])
    # fill the open slot from the first-round winner once it's played
    for i, t in enumerate(n["teams"]):
        if not t["name"] and kn_:
            w = winner_of(kn_)
            n["teams"][i] = dict(name=w["name"], seed=w["seed"], score="", win=False) if w else None
    bowl = re.search(r"at the (.+)$", g["head"]); label = bowl.group(1) if bowl else "Quarterfinal"
    cfp_html += f"<h3>{e(label)}</h3>" + tree(n, ["First round", "Quarterfinal"])
sfc = ""
for g in sf + ch:
    bowl = re.search(r"at the (.+)$", g["head"]); label = bowl.group(1) if bowl else "National Championship"
    sfc += f'<div><div class="m" style="margin:0">{card(game_node(g))[len("<div class=\"m\">"):-len("</div>")]}</div><div class="key" style="margin:4px 0 0">{e(label)}</div></div>'
cfp_html += '<h3>Semifinals &amp; national championship</h3><div style="display:flex;gap:18px;flex-wrap:wrap">' + sfc + "</div>"
secs.append(("cfp", "College Football Playoff", "12-team field · first round Dec. 18–19 on campus; quarterfinals Dec. 30 and Jan. 1; semifinals Jan. 14–15; title game Jan. 25 in Las Vegas. Numbers are CFP seeds. The NCAA has not published which quarterfinal winners meet in which semifinal, so the semifinals are left open. Times Central.", cfp_html))

# --- field hockey (finished; kept as published)
secs.append(("fh","Field Hockey","NCAA DI tournament · Northwestern won the title Sunday, Nov. 22, at Trager Stadium, Louisville.",None))

# field hockey: reuse the existing section body verbatim
fh = open(os.path.join(HERE, "fh.html")).read()
fh_body = re.search(r'<div class="scroll">.*</div>(?=</section>)', fh, re.S).group(0)
secs[-1] = (secs[-1][0], secs[-1][1], secs[-1][2], fh_body)

css = open(os.path.join(HERE, "style.css")).read() + "\n.m{margin-left:0}.node>.m{margin-left:0}"
css += "\n.node>.kid .when{color:var(--mut);font-size:12px}\n.scroll .node>.kid{padding:0}"
navlinks = "".join(f'<a href="#{i}">{t}</a>' for i, t, _, _ in secs)
body = "".join(f'<section id="{i}"><h2>{t}</h2><div class="key">{k}</div>{h}</section>' for i, t, k, h in secs)
now = dt.datetime.now(CT).strftime("%-I:%M %p CT, %b. %-d")
agnav = open(os.path.join(HERE, "agnav.html")).read()
page = f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>College Brackets</title>
<style>{open(os.path.join(HERE, "style.css")).read()}</style></head><body><div class="wrap">
<h1>College Brackets</h1><div class="sub">Every bracket in play right now · all rounds · updated {now}</div>
<nav><a href="/agates/">Hub</a>{navlinks}<a href="/football/">Football list</a></nav>{body}
<div class="note"><b>Not yet set:</b> DII and DIII basketball brackets arrive in March. Tennis singles and doubles draws are left off because the ITA bars reuse of its draw data without permission. Sources: ESPN scoreboard (pairings, scores, times); NCAA.com (seeds, dates). Everything is Central time.</div>
</div>{agnav}</body></html>'''
open(os.path.join(HERE, "index.html"), "w").write(page)
print("ok", len(page), "men", mn, "women", wn)
