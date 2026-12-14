#!/usr/bin/env python3
"""The Tennis Agate: the Australian Open, Jan. 17-31, 2027, draws and results by round (nicholasncarr.com/tennis/).

Before the draw: dates, how to watch from Central time, defending champions and the top 32 in the rankings
(the likely seeds). During the event: every singles match by round from ESPN's tennis scoreboard.
Stdlib only; rebuilt by the hourly site build. AGATE_OFFLINE=1 builds the shell without fetching.
"""
import datetime as dt, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "agatekit"))
from kit import *  # noqa

HERE = os.path.dirname(os.path.abspath(__file__))
D = dt.date
EVENT = "Australian Open"
START, END = D(2027, 1, 11), D(2027, 1, 31)     # qualifying from Jan. 11; main draw Sun., Jan. 17
REQ = {"rk|atp": SITE + "tennis/atp/rankings", "rk|wta": SITE + "tennis/wta/rankings"}
if START - dt.timedelta(days=10) <= TODAY <= END + dt.timedelta(days=14):
    for tour in ("atp", "wta"):
        for d in days(START, min(END, TODAY + dt.timedelta(days=1))):
            REQ[f"sb|{tour}|{ymd(d)}"] = f"{SITE}tennis/{tour}/scoreboard?dates={ymd(d)}"
RES = fetch_all(REQ)

ROUND_ORDER = ["Qualifying", "Round 1", "Round 2", "Round 3", "Round 4", "Quarterfinal", "Semifinal", "Final"]


def round_key(name):
    n = (name or "").lower()
    if "qual" in n: return 0
    for i, k in enumerate(("1st", "2nd", "3rd", "4th")):
        if k in n or f"round {i + 1}" in n or n == f"r{i + 1}": return i + 1
    if "round of 128" in n: return 1
    if "round of 64" in n: return 2
    if "round of 32" in n: return 3
    if "round of 16" in n: return 4
    if "quarter" in n: return 5
    if "semi" in n: return 6
    if "final" in n: return 7
    return 8


ROUND_NAME = {0: "Qualifying", 1: "First round", 2: "Second round", 3: "Third round", 4: "Fourth round",
              5: "Quarterfinals", 6: "Semifinals", 7: "Final", 8: "Other matches"}


def pts(v):
    try: return f"{int(round(float(v))):,}"
    except (TypeError, ValueError): return str(v or "")


def flag_of(a):
    f = a.get("flag")
    if isinstance(f, dict) and f.get("alt"): return f["alt"]
    cc = a.get("citizenshipCountry") or a.get("citizenship") or ""
    if isinstance(cc, dict): return cc.get("abbreviation") or cc.get("name") or ""
    return cc if isinstance(cc, str) else ""


def player(c):
    a = c.get("athlete") or c.get("roster") or {}
    nm = a.get("shortName") or a.get("displayName") or c.get("displayName") or "TBD"
    flag = flag_of(a)
    sd = c.get("seed") or ""
    if not sd:
        r = (c.get("curatedRank") or {}).get("current")
        sd = str(r) if r and r <= 32 else ""
    return dict(name=nm, flag=flag, seed=str(sd), win=bool(c.get("winner")),
                sets=[(num(ls.get("value")), num(ls.get("tiebreak"))) for ls in c.get("linescores", []) or []])


def score_str(w, l):
    out = []
    for i, (a, tb) in enumerate(w["sets"]):
        b = l["sets"][i][0] if i < len(l["sets"]) else None
        if a is None or b is None: continue
        s = f"{a}-{b}"
        ltb = l["sets"][i][1] if i < len(l["sets"]) else None
        t = min(x for x in (tb, ltb) if x is not None) if (tb is not None or ltb is not None) else None
        if t is not None and {a, b} in ({7, 6}, {6, 7}): s += f"({t})"
        out.append(s)
    return " ".join(out)


def pn(p):
    sd = f' <span class="seed">({e_(p["seed"])})</span>' if p["seed"] else ""
    fl = f' <span class="note">{e_(p["flag"])}</span>' if p["flag"] else ""
    return e_(p["name"]) + sd + fl


MATCHES = {}  # (draw, round) -> list
for key, data in RES.items():
    if not key.startswith("sb|") or not data: continue
    tour = key.split("|")[1]
    for ev in data.get("events", []) or []:
        if EVENT.lower() not in (ev.get("name") or ev.get("shortName") or "").lower(): continue
        groups = ev.get("groupings") or [{"grouping": {"displayName": ""}, "competitions": ev.get("competitions", [])}]
        for gp in groups:
            gname = ((gp.get("grouping") or {}).get("displayName") or "")
            if "doubles" in gname.lower() or "mixed" in gname.lower(): continue
            draw = "Men's singles" if tour == "atp" else "Women's singles"
            for c in gp.get("competitions", []) or []:
                rname = (c.get("round") or {}).get("displayName") or (c.get("type") or {}).get("text") or ""
                if "qual" in (c.get("type") or {}).get("text", "").lower(): rname = "Qualifying"
                rk = round_key(rname)
                if rk == 0: continue
                st = (c.get("status") or {}).get("type") or {}
                ps = [player(x) for x in sorted(c.get("competitors", []) or [], key=lambda x: x.get("order", 0))]
                if len(ps) != 2: continue
                MATCHES.setdefault((draw, rk), {})[c.get("id")] = dict(ps=ps, state=st.get("state"), detail=st.get("shortDetail") or st.get("detail") or "",
                                                                       when=when(c["date"]) if c.get("date") else None)


def match_line(m):
    a, b = m["ps"]
    if m["state"] == "post":
        w, l = (a, b) if a["win"] or not b["win"] else (b, a)
        extra = ""
        if re.search(r"ret|w/o|walkover|default", m["detail"], re.I): extra = f' <span class="note">({e_(m["detail"])})</span>'
        return f'<div class="g" data-t="{e_(a["name"] + " " + b["name"])}"><b>{pn(w)}</b> d. {pn(l)}, {e_(score_str(w, l))}{extra}</div>'
    if m["state"] == "in":
        return f'<div class="ln g" data-t="{e_(a["name"] + " " + b["name"])}"><span>{pn(a)} vs. {pn(b)} {e_(score_str(a, b))}</span><span class="live">Live</span></div>'
    t = wmd(m["when"].date()) + " " + tstr(m["when"]) if m["when"] else ""
    return f'<div class="ln g" data-t="{e_(a["name"] + " " + b["name"])}"><span>{pn(a)} vs. {pn(b)}</span><span>{e_(t)}</span></div>'


SECTIONS = []
SECTIONS.append(("glance", "At a Glance", "".join([
    facts("Australian Open 2027", [
        ("Where", "Melbourne Park, Melbourne"),
        ("Qualifying", "Opening Week, Jan. 11-16"),
        ("Main draw", "Sun., Jan. 17 - Sun., Jan. 31"),
        ("Finals", "Women's Sat., Jan. 30; men's Sun., Jan. 31"),
        ("Draws", "128 players a side; 32 seeds"),
        ("Holders", "Carlos Alcaraz (beat Novak Djokovic in the 2026 final); Elena Rybakina (beat Aryna Sabalenka)"),
        ("Surface", "Hard court")]),
    note("Watching from Central time", "Melbourne is 17 hours ahead in January. A night match at 7 p.m. there starts at 2 a.m. here; "
         "the 11 a.m. day session begins at 6 p.m. the evening before. Finals are at 7:30 p.m. Melbourne, 2:30 a.m. here. "
         "In the U.S., the tournament is on ESPN's channels and ESPN+."),
])))

SEEDS = []  # before the draw both seed lists share one section, side by side
for draw, tour in (("Men's singles", "atp"), ("Women's singles", "wta")):
    rounds = sorted(k[1] for k in MATCHES if k[0] == draw)
    parts = []
    for rk in sorted(rounds, reverse=True):
        ms = list(MATCHES[(draw, rk)].values())
        ms.sort(key=lambda m: (m["state"] != "in", m["when"] or NOW))
        done = sum(1 for m in ms if m["state"] == "post")
        parts.append(blk(f"{ROUND_NAME[rk]} ({done} of {len(ms)} played)" if done < len(ms) else ROUND_NAME[rk], "".join(match_line(m) for m in ms)))
    if not parts:
        rk = RES.get(f"rk|{tour}") or {}
        rows = []
        for r in ((rk.get("rankings") or [{}])[0].get("ranks") or [])[:32]:
            a = r.get("athlete") or {}
            rows.append([str(r.get("current", "")), e_(a.get("displayName") or a.get("shortName") or ""),
                         e_(flag_of(a)),
                         e_(pts(r.get("points")))])
        if rows:
            SEEDS.append(table(f"{'ATP' if tour == 'atp' else 'WTA'} top 32: the likely seeds", ["", "Player", "", "Pts"], rows, "rank"))
        continue
    SECTIONS.append(("men" if tour == "atp" else "women", draw.replace("singles", "Singles"), "".join(parts)))
if SEEDS or len(SECTIONS) < 3:
    SEEDS.append(note("Seeds", "The 32 seeds follow the rankings on the Monday before the tournament, minus withdrawals; "
                      "these lists move with the rankings until then."))
    SEEDS.append(note("Draw", "The draw is made the week before play begins; every first-round match appears here then, "
                      "with results by round as they come in."))
    SECTIONS.insert(1, ("seeds", "The Likely Seeds", "".join(SEEDS)))

page(HERE, "The Tennis Agate", "The Agate Page · Australian Open, Melbourne", SECTIONS,
     "<b>Sources.</b> Rankings, draws, results and times: ESPN public tennis data, rebuilt every hour. "
     "Dates: Tennis Australia. Seeds in parentheses. Times Central.",
     lede="The first major of 2027. Until the draw, the likely seeds; from Jan. 17, every singles match by round, newest round first.",
     filter_hint="Find a player…", pdf="tennis-agate")
