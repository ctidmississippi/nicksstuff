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
# The road to Melbourne: what is played between now and the Open. ESPN names the tour events, so their results
# come from its scoreboard; the exhibitions are not in ESPN's data and appear as dates only.
# Dates: the ATP and WTA 2027 calendars and the events' own announcements.
LEAD_FIRST, LEAD_LAST = D(2027, 1, 1), D(2027, 1, 16)
LEADIN = [  # (ESPN name words or None, name, first day, last day, where, what)
    (None, "World Tennis League", D(2026, 12, 17), D(2026, 12, 20), "Bengaluru, India",
     "Exhibition, four mixed teams; among them Nick Kyrgios, Alexander Bublik, Elina Svitolina, Belinda Bencic and Paula Badosa"),
    (None, "Six Kings Slam", D(2026, 12, 27), D(2026, 12, 30), "ANB Arena, Riyadh",
     "Exhibition, six men; announced: Carlos Alcaraz, Novak Djokovic, Alexander Zverev, Taylor Fritz, Alex de Minaur, Learner Tien"),
    (("united cup",), "United Cup", D(2027, 1, 1), D(2027, 1, 10), "Perth and Sydney",
     "Mixed teams, 18 nations; final in Sydney, Sun., Jan. 10"),
    (("brisbane",), "Brisbane International", D(2027, 1, 3), D(2027, 1, 10), "Brisbane", "ATP 250 and WTA 500"),
    (("hong kong",), "Hong Kong Open", D(2027, 1, 4), D(2027, 1, 10), "Hong Kong", "ATP 250"),
    (("asb classic", "auckland"), "ASB Classic", D(2027, 1, 4), D(2027, 1, 16), "Auckland, New Zealand",
     "WTA 250, Jan. 4-10; ATP 250, Jan. 11-16"),
    (("adelaide",), "Adelaide International", D(2027, 1, 11), D(2027, 1, 16), "Adelaide", "ATP 250 and WTA 500"),
    (("hobart",), "Hobart International", D(2027, 1, 11), D(2027, 1, 16), "Hobart", "WTA 250"),
    (None, "Kooyong Classic", D(2027, 1, 12), D(2027, 1, 14), "Kooyong club, Melbourne", "Exhibition"),
    (None, "Australian Open qualifying", D(2027, 1, 11), D(2027, 1, 16), "Melbourne Park",
     "Opening Week; 128 players a side play for 16 places in each main draw"),
]
if LEAD_FIRST - dt.timedelta(days=1) <= TODAY <= END + dt.timedelta(days=14):
    for tour in ("atp", "wta"):
        for d in days(LEAD_FIRST, min(LEAD_LAST, TODAY + dt.timedelta(days=1))):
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


LEAD = {}  # (event name, draw) -> {competition id: match}
for key, data in RES.items():
    if not key.startswith("sb|") or not data: continue
    tour = key.split("|")[1]
    for ev in data.get("events", []) or []:
        evn = (ev.get("name") or ev.get("shortName") or "").lower()
        hit = next((x for x in LEADIN if x[0] and any(w in evn for w in x[0])), None)
        if not hit: continue
        groups = ev.get("groupings") or [{"grouping": {"displayName": ""}, "competitions": ev.get("competitions", [])}]
        for gp in groups:
            gname = ((gp.get("grouping") or {}).get("displayName") or "").lower()
            if "doubles" in gname or "mixed" in gname: continue
            draw = "Men" if tour == "atp" else "Women"
            for c in gp.get("competitions", []) or []:
                if "qual" in ((c.get("type") or {}).get("text") or "").lower(): continue
                rname = (c.get("round") or {}).get("displayName") or (c.get("type") or {}).get("text") or ""
                if "qual" in rname.lower(): continue
                st = (c.get("status") or {}).get("type") or {}
                ps = [player(x) for x in sorted(c.get("competitors", []) or [], key=lambda x: x.get("order", 0))]
                if len(ps) != 2: continue
                LEAD.setdefault((hit[1], draw), {})[c.get("id")] = dict(
                    ps=ps, state=st.get("state"), detail=st.get("shortDetail") or st.get("detail") or "",
                    when=when(c["date"]) if c.get("date") else None, rk=round_key(rname), rname=rname)


def lead_results(name, cap):
    """Results for one tour event: the champion once a final is played; otherwise the latest day's matches."""
    out, champs = [], []
    for draw in ("Men", "Women"):
        ms = list((LEAD.get((name, draw)) or {}).values())
        if not ms: continue
        fin = [m for m in ms if m["rk"] == 7 and m["state"] == "post" and name != "United Cup"]
        if fin:
            a, b = fin[0]["ps"]
            w, l = (a, b) if a["win"] or not b["win"] else (b, a)
            champs.append(f'<div class="g" data-t="{e_(w["name"] + " " + l["name"])}">{draw}: {pn(w)} d. {pn(l)}, {e_(score_str(w, l))}</div>')
            continue
        played = [m for m in ms if m["state"] in ("post", "in") and m["when"]]
        if played:
            day = max(m["when"].date() for m in played)
        else:
            day = min((m["when"].date() for m in ms if m["when"]), default=None)
        if day is None: continue
        sel = [m for m in ms if m["when"] and m["when"].date() == day]
        sel.sort(key=lambda m: (-m["rk"] if m["rk"] < 8 else 0, m["state"] != "in", m["when"]))
        rn = sel[0]["rname"] if len({m["rname"] for m in sel}) == 1 and sel[0]["rname"] else ""
        head = f'{draw}, {wmd(day)}' + (f', {ROUND_NAME[sel[0]["rk"]].lower()}' if rn and sel[0]["rk"] < 8 else "")
        out.append(f'<div class="note">{e_(head)}</div>' + "".join(match_line(m) for m in sel[:cap]))
    return champs, out


def road(cap, champions_only=False):
    """The road to Melbourne, grouped by when; each event in a line, with results under the tour events."""
    groups = [("December exhibitions", D(2026, 12, 1), D(2026, 12, 31)),
              ("First week of January", D(2027, 1, 1), D(2027, 1, 10)),
              ("The week before the Open", D(2027, 1, 11), D(2027, 1, 16))]
    blocks, won = [], []
    for title, a, b in groups:
        lines = []
        for words, name, first, last, where, what in LEADIN:
            if not (a <= first <= b): continue
            champs, res = lead_results(name, cap) if words else ([], [])
            if champs: won.append(f'<div class="note">{e_(name)}</div>' + "".join(champs))
            if champions_only or (TODAY > last + dt.timedelta(days=1) and not res): continue
            dates = f"{md(first)}-{last.day}" if first.month == last.month else f"{md(first)} - {md(last)}"
            lines.append(f'<div class="fact g" data-t="{e_(name)}">{run_in(name)} {e_(dates)}, {e_(where)}. {e_(what)}.</div>'
                         + "".join(champs) + ("" if champs else "".join(res)))
        if lines: blocks.append(blk(title, "".join(lines)))
    if champions_only:
        return blk("Champions before Melbourne", "".join(won)) if won else ""
    return "".join(blocks)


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

MAIN_ON = TODAY >= START + dt.timedelta(days=6)   # main draw under way (Jan. 17)
ROAD, ROAD_PRINT = road(16, MAIN_ON), road(4, MAIN_ON)
PRINT = list(SECTIONS)
if ROAD:
    at = len(SECTIONS) if MAIN_ON else 1
    SECTIONS.insert(at, ("road", "Before Melbourne" if MAIN_ON else "The Road to Melbourne", ROAD))
    PRINT.insert(at, ("road", "Before Melbourne" if MAIN_ON else "The Road to Melbourne", ROAD_PRINT))

page(HERE, "The Tennis Agate", "The Agate Page · Australian Open and the road to Melbourne", SECTIONS,
     "<b>Sources.</b> Rankings, draws, results and times: ESPN public tennis data, rebuilt every hour. "
     "Dates: Tennis Australia, the ATP and WTA calendars and the exhibitions' organizers. Seeds in parentheses. Times Central.",
     lede="The first major of 2027 and what comes before it: the exhibitions and tour events between now and Melbourne, with results as they are played; then, from Jan. 17, every singles match by round, newest round first.",
     filter_hint="Find a player…", pdf="tennis-agate", pdf_sections=PRINT)
