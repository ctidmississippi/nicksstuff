#!/usr/bin/env python3
"""College Scoreboard: ESPN public scoreboard API -> index.html (stdlib only). Run: python3 scoreboard/build.py [YYYY-MM-DD]"""
import json, re, sys, os, html, urllib.request, datetime as dt
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__))
CT = ZoneInfo("America/Chicago"); NOW = dt.datetime.now(CT)
TODAY = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else NOW.date()
B = "https://site.api.espn.com/apis/site/v2/sports/"; STAND = "https://site.api.espn.com/apis/v2/sports/"
e_ = html.escape
def d(off): return (TODAY + dt.timedelta(days=off)).strftime("%Y%m%d")
def get(url):
    for _ in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "agate-builder"}), timeout=30) as r: return json.load(r)
        except Exception as ex: err = str(ex)[:80]
    return {"_err": err}
REQ = {}
def daily(key, path, offs, extra=""):
    for o in offs: REQ[f"{key}|{d(o)}"] = f"{B}{path}/scoreboard?limit=500&dates={d(o)}{extra}"
for g in (80, 81, 35, 58): daily(f"fb{g}", "football/college-football", range(-3, 5), f"&groups={g}")
daily("mbb", "basketball/mens-college-basketball", range(-2, 2), "&groups=50")
daily("wbb", "basketball/womens-college-basketball", range(-2, 2), "&groups=50")
daily("msoc", "soccer/usa.ncaa.m.1", range(-3, 6)); daily("wsoc", "soccer/usa.ncaa.w.1", range(-3, 6))
daily("vb", "volleyball/womens-college-volleyball", range(-2, 3))
daily("mhky", "hockey/mens-college-hockey", range(-2, 3)); daily("whky", "hockey/womens-college-hockey", range(-2, 3))
REQ["rank|fb"] = B + "football/college-football/rankings"
REQ["rank|mbb"] = B + "basketball/mens-college-basketball/rankings"
REQ["rank|wbb"] = B + "basketball/womens-college-basketball/rankings"
REQ["stand|FBS"] = STAND + "football/college-football/standings?group=80"
REQ["stand|FCS"] = STAND + "football/college-football/standings?group=81"
with ThreadPoolExecutor(12) as ex: RES = dict(zip(REQ, ex.map(get, REQ.values())))
errors = [k for k, v in RES.items() if "_err" in v]
if len(errors) > len(REQ) // 3: sys.exit("too many ESPN errors: %d" % len(errors))

def team_name(c):
    t = c["team"]; nm = t.get("location") or t.get("shortDisplayName") or t.get("displayName")
    r = (c.get("curatedRank") or {}).get("current")
    return (f"No. {r} " if r and r <= 25 else "") + nm, nm
def parse(ev):
    c = ev["competitions"][0]; st = ev["status"]["type"]
    comps = sorted(c["competitors"], key=lambda x: x.get("homeAway") != "away")
    when = dt.datetime.fromisoformat(ev["date"].replace("Z", "+00:00")).astimezone(CT)
    note = " ".join(n.get("headline", "") for n in c.get("notes", []) if n.get("headline"))
    teams = []
    for x in comps:
        disp, plain = team_name(x)
        try: sc = int(float(x.get("score") or 0))
        except Exception: sc = x.get("score")
        teams.append(dict(disp=disp, plain=plain, score=sc, win=x.get("winner"), home=x.get("homeAway") == "home", so=x.get("shootoutScore")))
    return dict(id=ev["id"], when=when, state=st.get("state"), detail=st.get("shortDetail", ""), neutral=c.get("neutralSite"), note=note, teams=teams)
def events(prefix):
    seen, out = set(), []
    for k, v in RES.items():
        if k.startswith(prefix):
            for ev in v.get("events", []):
                if ev["id"] in seen: continue
                seen.add(ev["id"])
                try:
                    g = parse(ev)
                    if len(g["teams"]) == 2 and not any(t["plain"].upper().startswith("TB") for t in g["teams"]): out.append(g)
                except Exception: pass
    return sorted(out, key=lambda g: g["when"])
def tstr(w): return w.strftime("%-I:%M").replace(":00", "") + (" a.m." if w.hour < 12 else " p.m.")
def fmt_final(g):
    a, h = g["teams"]
    w, l = (a, h) if (a["win"] or (not h["win"] and (a["score"] or 0) > (h["score"] or 0))) else (h, a)
    loc = lambda t: ("at " if t["home"] and not g["neutral"] else "") + t["disp"]
    extra = []; det = g["detail"]
    if det and det not in ("Final", "FT", "Final/0"):
        x = det.replace("Final/", "").replace("FT-", "").replace("Final", "").strip(" -/") or det
        x = {"AET": "OT", "AGT": "OT", "Pens": "PKs"}.get(x, x)
        if not (x == "PKs" and "penalt" in g["note"].lower()): extra.append(x)
    if (w.get("so") is not None or l.get("so") is not None) and "penalt" not in g["note"].lower():
        extra.append(f"{w['plain']} wins {w.get('so')}-{l.get('so')} on PKs")
    if g["note"]: extra.append(g["note"])
    ex = f' <span class="note">({e_("; ".join(x for x in extra if x))})</span>' if any(extra) else ""
    tie = w["score"] == l["score"] and not w["win"] and not l["win"]
    lead = f'{e_(loc(w))} {w["score"]}' if tie else f'<b>{e_(loc(w))} {w["score"]}</b>'
    return f'<div class="g" data-t="{e_(w["plain"]+" "+l["plain"])}">{lead}, {e_(loc(l))} {l["score"]}{ex}</div>'
def fmt_live(g):
    a, h = g["teams"]
    return (f'<div class="ln g" data-t="{e_(a["plain"]+" "+h["plain"])}"><span>{e_(a["disp"])} {a["score"]}, '
            f'{"vs." if g["neutral"] else "at"} {e_(h["disp"])} {h["score"]}</span><span class="live">{e_(g["detail"])}</span></div>')
def fmt_sched(g):
    a, h = g["teams"]
    nt = f' <span class="note">({e_(g["note"])})</span>' if g["note"] else ""
    tm = "TBA" if g["detail"] in ("TBD", "TBA") else tstr(g["when"])
    return (f'<div class="ln g" data-t="{e_(a["plain"]+" "+h["plain"])}"><span>{e_(a["disp"])} '
            f'{"vs." if g["neutral"] else "at"} {e_(h["disp"])}{nt}</span><span>{tm}</span></div>')
def day_label(dte):
    rel = (dte - TODAY).days; base = dte.strftime("%A, %b. %-d").replace("May.", "May")
    return ("Today — " if rel == 0 else "Tomorrow — " if rel == 1 else "Yesterday — " if rel == -1 else "") + base
def blk(h, body): return f'<div class="blk"><h3>{e_(h)}</h3>{body}</div>'
def blocks_by_day(evs, prefix=""):
    out, n = [], 0
    for dy in sorted({g["when"].date() for g in evs}):
        gs = [g for g in evs if g["when"].date() == dy]
        fin = [g for g in gs if g["state"] == "post"]; live = [g for g in gs if g["state"] == "in"]; pre = [g for g in gs if g["state"] == "pre"]
        lab = (prefix + " — " if prefix else "") + day_label(dy)
        if live: out.append(blk(lab + " · In progress", "".join(fmt_live(g) for g in live)))
        if fin: out.append(blk(lab + (" · Results" if pre or live else ""), "".join(fmt_final(g) for g in fin)))
        if pre:
            bad = [g for g in pre if "Postponed" in g["detail"] or "Canceled" in g["detail"]]
            out.append(blk(lab + " · Schedule", "".join(fmt_sched(g) for g in pre if g not in bad)
                + "".join(f'<div class="g note" data-t="{e_(g["teams"][0]["plain"]+" "+g["teams"][1]["plain"])}">{e_(g["teams"][0]["disp"])} at {e_(g["teams"][1]["disp"])} — {e_(g["detail"])}</div>' for g in bad)))
        n += len(gs)
    return out, n
def table(h, cols, rows, cls=""):
    th = "".join(f"<th>{c}</th>" for c in cols)
    tr = "".join(f'<tr class="g" data-t="{e_(str(r[1]))}">' + "".join(f"<td>{e_(str(c))}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class="blk {cls}"><h3>{e_(h)}</h3><table class="st"><tr>{th}</tr>{tr}</table></div>'
def note(h, text): return blk(h, f'<div class="note">{text}</div>')
def lst(h, items): return blk(h, "".join(f'<div class="g" data-t="{e_(i)}">{e_(i)}</div>' for i in items))
def rankings(key, wanted):
    out = []
    for rk in RES.get(key, {}).get("rankings", []):
        if rk.get("name") not in wanted: continue
        rows = []
        for r in rk.get("ranks", []):
            t = r["team"]; nm = t.get("location") or t.get("name")
            fp = f' ({r["firstPlaceVotes"]})' if r.get("firstPlaceVotes") else ""
            rows.append([r["current"], nm + fp, r.get("recordSummary", ""), int(r.get("points") or 0) or "", r.get("previous") or "NR"])
        if rows:
            date = re.sub(r"^\d{4} NCAA [A-Za-z' ]+Rankings - ", "", rk.get("headline") or rk.get("name"))
            out.append(table(date, ["", "Team", "Rec", "Pts", "Prv"], rows, "rank"))
    return out
def standings(key, lab):
    out = []
    for ch in RES.get(key, {}).get("children", []):
        def sv(en, typ):
            for s in en["stats"]:
                if s.get("type") == typ: return s
            return {}
        rows = []
        for en in ch.get("standings", {}).get("entries", []):
            nm = en["team"].get("location") or en["team"].get("displayName")
            conf = sv(en, "vsconf").get("displayValue") or sv(en, "vsconference").get("displayValue") or ""
            rows.append((sv(en, "leaguewinpercent").get("value") or 0, sv(en, "wins").get("value") or 0,
                         [nm, conf, sv(en, "total").get("displayValue", ""), sv(en, "streak").get("displayValue", "")]))
        rows.sort(key=lambda r: (-r[0], -r[1]))
        if rows: out.append(table(f"{lab} — {ch.get('name')}", ["Team", "Conf", "Ovr", "Strk"], [r[2] for r in rows]))
    return out

SECTIONS, COUNTS = [], {}
def section(sid, title, parts): SECTIONS.append((sid, title, "".join(parts)))
fbev = events("fb")
b, n = blocks_by_day(fbev); COUNTS["football"] = n
section("football", "Football", rankings("rank|fb", {"Playoff Committee Rankings"}) + b + standings("stand|FBS", "FBS") + standings("stand|FCS", "FCS"))
for sid, title, key, rk in (("mbb", "Men's Basketball", "mbb", "rank|mbb"), ("wbb", "Women's Basketball", "wbb", "rank|wbb")):
    b, n = blocks_by_day(events(key)); COUNTS[sid] = n
    section(sid, title, b + rankings(rk, {"AP Top 25", "Coaches Poll"}))
b, n = blocks_by_day(events("vb")); COUNTS["vb"] = n; section("vb", "Women's Volleyball", [note("NCAA Tournament", "Postseason results and schedule below.")] + b)
b, n = blocks_by_day(events("msoc")); COUNTS["msoc"] = n
section("msoc", "Men's Soccer", [note("NCAA College Cup", "Semifinals Fri., Dec. 11; final Mon., Dec. 14. Full bracket on the Brackets page.")] + b)
b, n = blocks_by_day(events("wsoc")); COUNTS["wsoc"] = n
section("wsoc", "Women's Soccer", [note("NCAA College Cup", "Semifinals Thu., Dec. 10; final Sun., Dec. 13. Full bracket on the Brackets page.")] + b)
b1, n1 = blocks_by_day(events("mhky"), "Men"); b2, n2 = blocks_by_day(events("whky"), "Women"); COUNTS["hockey"] = n1 + n2
section("hockey", "Ice Hockey", b1 + b2)
section("coming", "Coming Up", [
    note("Indoor track & field", "The 2027 indoor season is under way; NCAA Division I Championships March 12-13 at Randal Tyson Track Center, Fayetteville, Ark."),
    note("Gymnastics", "Women's and men's seasons open in January; NCAA Championships in April."),
    note("Spring sports", "Baseball, softball, lacrosse, men's volleyball, beach volleyball, rowing and outdoor track begin in January-March.")])

TODAY_SRC = [("Football", None), ("Men's Basketball", "mbb"), ("Women's Basketball", "wbb"), ("Women's Volleyball", "vb"),
             ("Men's Soccer", "msoc"), ("Women's Soccer", "wsoc"), ("Men's Hockey", "mhky"), ("Women's Hockey", "whky")]
tparts, tcount = [], 0
for label, key in TODAY_SRC:
    evs = fbev if key is None else events(key)
    gs = sorted([g for g in evs if g["when"].date() == TODAY], key=lambda g: g["when"])
    if not gs: continue
    tcount += len(gs)
    tparts.append(blk(f"{label} ({len(gs)})", "".join(fmt_live(g) if g["state"] == "in" else fmt_final(g) if g["state"] == "post" else fmt_sched(g) for g in gs)))
if tparts: SECTIONS.insert(0, ("today", "Today's Schedule", "".join(tparts)))
COUNTS["today"] = tcount

CSS = open(os.path.join(HERE, "style.css")).read()
nav = "".join(f'<a href="#{sid}">{e_(t)}</a>' for sid, t, _ in SECTIONS)
body = "".join(f'<section class="sport" id="{sid}"><h2>{e_(t)}</h2><div class="cols">{h}</div></section>' for sid, t, h in SECTIONS)
stamp = NOW.strftime("%-I:%M %p CT, %b. %-d")
page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>College Scoreboard — {TODAY.strftime('%A, %b. %-d, %Y')}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Roboto+Condensed:wght@400;700&family=Playfair+Display:wght@700;900&family=Oswald:wght@500;600&display=swap" rel="stylesheet">
<style>{CSS}</style></head><body><div class="wrap">
<header class="mast"><div class="kick">The Agate Page · Every NCAA sport in season</div><h1>College Scoreboard</h1>
<div class="dateline"><span>{TODAY.strftime('%A, %B %-d, %Y')}</span><span>All times Central</span><span>Updated {stamp}</span></div></header>
<nav><a href="/agates/" style="font-weight:700">← Hub</a>{nav}</nav>
<div class="filter"><input id="q" type="search" placeholder="Find a school (e.g., Nebraska, Duke)…" aria-label="Filter by school"></div>
<main>{body}</main>
<footer><p><b>Sources.</b> Scores, schedules, polls and football standings: ESPN public scoreboard data. Rankings shown are those listed with each game. The page rebuilds every hour; sports outside the ESPN feed return when their seasons resume.</p></footer>
</div>
<script>
const q=document.getElementById("q");
q.addEventListener("input",()=>{{const v=q.value.trim().toLowerCase();
document.querySelectorAll(".g").forEach(el=>el.classList.toggle("hide",!!v&&!(el.dataset.t||"").toLowerCase().includes(v)));
document.querySelectorAll(".blk").forEach(b=>{{const a=b.querySelectorAll(".g").length,s=b.querySelectorAll(".g:not(.hide)").length;b.classList.toggle("hide",!!v&&(a===0||s===0));}});
document.querySelectorAll("section.sport").forEach(s=>s.classList.toggle("hide",!!v&&!s.querySelector(".blk:not(.hide)")));}});
</script>{open(os.path.join(HERE, "agnav.html")).read()}</body></html>"""
open(os.path.join(HERE, "index.html"), "w").write(page)
print("games:", COUNTS, "| errors:", errors or "none", "| bytes:", len(page))
