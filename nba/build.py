#!/usr/bin/env python3
"""The NBA Agate: standings, the last two nights, the next three, season leaders and key dates
(nicholasncarr.com/nba/). ESPN public JSON -> nba/index.html and nba-agate.pdf; rebuilt hourly by site.yml.
Run: python3 nba/build.py   (AGATE_OFFLINE=1 builds the shell without fetching)
"""
import datetime as dt, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "agatekit"))
from pro import *  # noqa

HERE = os.path.dirname(os.path.abspath(__file__))
P = "basketball/nba"
REQ = {"st": f"{STAND}{P}/standings", "ld": f"{V3}{P}/leaders"}
for o in range(-2, 4):
    d = TODAY + dt.timedelta(days=o)
    REQ[f"sb|{ymd(d)}"] = f"{SITE}{P}/scoreboard?dates={ymd(d)}&limit=50"
RES = fetch_all(REQ)
DATA = load_json(os.path.join(HERE, "data.json"))

# ---- standings
CONF = []
for gname, ents in groups(RES.get("st")):
    rows = []
    for en in ents:
        m, t = statmap(en), team_of(en)
        seed = num(first(m, "playoffseed")) or 99
        rows.append(dict(t=t, seed=seed, w=first(m, "wins", "w"), l=first(m, "losses", "l"), pct=pct(first(m, "winpercent", "pct")),
                         gb=first(m, "gamesbehind", "gb"), l10=first(m, "lasttengames", "last ten games", "l10"),
                         strk=first(m, "streak", "strk"), home=first(m, "home"), road=first(m, "road", "away"),
                         clinch=first(m, "clincher")))
    rows.sort(key=lambda r: (r["seed"], -pct_f(r["pct"])))
    CONF.append(("East" if "East" in gname else "West" if "West" in gname else gname, rows))
if CONF and not OFFLINE:
    print("  standings stats:", sorted(statmap(groups(RES.get("st"))[0][1][0]).keys())[:40])


def stand_table(name, rows, wide=True):
    cols = ["Team", "W", "L"] + (["Pct"] if wide else []) + ["GB", "L10", "Strk"] + (["Home", "Road"] if wide else [])
    body = []
    for i, r in enumerate(rows):
        tm = f'<span class="seed">{i + 1}</span>' + e_(r["t"]["name"])
        if r["clinch"] and r["clinch"] not in ("-", "--"):
            tm += f' <span class="note">{e_(r["clinch"])}</span>'
        body.append([tm, r["w"], r["l"]] + ([r["pct"]] if wide else []) + [r["gb"], r["l10"], e_(r["strk"])] + ([r["home"], r["road"]] if wide else []))
    return table(f"{name}ern Conference" if name in ("East", "West") else name, cols, body, cls="pro")


# ---- games
GAMES = [parse_game(ev, nfl=True) for ev in events(v for k, v in RES.items() if k.startswith("sb|"))]
for _g in GAMES:
    _g["tv"] = short_tv(_g["tv"])
GAMES = [g for g in GAMES if len(g["teams"]) == 2]


def line(g):
    ex = ""
    if g["state"] in ("post", "in"):
        a, h = g["teams"]
        win, lose = (a, h) if (a.get("score") or 0) > (h.get("score") or 0) else (h, a)
        bits = [x for x in (team_leader(win), team_leader(lose)) if x]
        ex = "; ".join(bits)
    if g["head"]:
        ex = (g["head"] + ("; " if ex else "")) + ex
    return game_line(g, seeds=False, show_date=False, extra=ex)


past = [g for g in GAMES if g["state"] == "post" or g["state"] == "in"]
past = [g for g in past if (TODAY - g["when"].date()).days <= 2]
ahead = [g for g in GAMES if g["state"] == "pre" and 0 <= (g["when"].date() - TODAY).days <= 3]

# best games of the last two nights
best = []
for g in past:
    if g["state"] != "post":
        continue
    for t in g["teams"]:
        for L in t.get("leaders") or []:
            if L.get("name") == "points" and L.get("leaders"):
                p = L["leaders"][0]
                v = num(p.get("value") if p.get("value") is not None else p.get("displayValue"))
                a = p.get("athlete") or {}
                if v:
                    best.append((v, a.get("shortName") or a.get("displayName") or "", t["name"], g["when"].date()))
best.sort(key=lambda x: -x[0])

LEAD = [("pointsPerGame", "Points per game"), ("avgPoints", "Points per game"), ("reboundsPerGame", "Rebounds per game"),
        ("avgRebounds", "Rebounds per game"), ("assistsPerGame", "Assists per game"), ("avgAssists", "Assists per game"),
        ("stealsPerGame", "Steals per game"), ("blocksPerGame", "Blocks per game"), ("fieldGoalPercentage", "Field goal pct."),
        ("threePointFieldGoalPercentage", "3-point pct."), ("threePointFieldGoalsMade", "3-pointers made")]
lead_blocks = leaders_blocks(RES.get("ld"), LEAD)
# drop duplicate titles (two names for one stat)
_lb, _seen = [], set()
for b in lead_blocks:
    h = b.split("<h3>")[1].split("</h3>")[0]
    if h not in _seen:
        _seen.add(h); _lb.append(b)
lead_blocks = _lb

SECTIONS, PRINT = [], []
res_blocks = by_day(past, line=line) or [note("Results", "Results fill in from ESPN on the next hourly build." if OFFLINE or not RES.get("st") else "No games in the last two nights.")]
if best:
    res_blocks.append(blk("Top scorers, last two nights", "".join(
        f'<div class="ln g" data-t="{e_(x[1] + " " + x[2])}"><span>{e_(x[1])}, {e_(x[2])} <span class="note">{e_(md(x[3]))}</span></span><span>{x[0]}</span></div>' for x in best[:8])))
SECTIONS.append(("results", "Results", "".join(res_blocks)))
sched = by_day(ahead, line=line) or [note("Schedule", "The schedule fills in from ESPN on the next hourly build.")]
SECTIONS.append(("schedule", "Schedule", "".join(sched)))
st_blocks = [stand_table(n, r) for n, r in CONF] or [note("Standings", "Standings fill in from ESPN on the next hourly build.")]
st_blocks.append(note("Reading the table", "Seeds 1-6 go straight to the playoffs; 7-10 play in for the last two spots (April 13-16). "
                       "Clinch marks are ESPN's."))
SECTIONS.append(("standings", "Standings", "".join(st_blocks)))
SECTIONS.append(("leaders", "Season Leaders", "".join(lead_blocks) or note("Leaders", "Season leaders fill in from ESPN on the next hourly build.")))
kd = key_dates(DATA.get("key_dates"))
cal = []
if DATA.get("cup_2026"):
    cal.append(note("NBA Cup", e_(DATA["cup_2026"])))
if kd:
    cal.append(facts("Key dates", kd))
for n_ in DATA.get("notes") or []:
    cal.append(f'<div class="note">{e_(n_)}</div>')
SECTIONS.append(("dates", "The Calendar", "".join(cal)))

# print: same data, standings first, slimmer tables, two days each way
PRINT = [("standings", "Standings", "".join([stand_table(n, r, wide=False) for n, r in CONF] or st_blocks)),
         ("results", "Results", "".join(by_day([g for g in past if (TODAY - g["when"].date()).days <= 1], line=line) or res_blocks[:1]) + (res_blocks[-1] if best else "")),
         ("schedule", "Schedule", "".join(by_day([g for g in ahead if (g["when"].date() - TODAY).days <= 1], line=line) or sched[:1])),
         ("leaders", "Season Leaders", "".join(lead_blocks[:6])),
         ("dates", "The Calendar", "".join(cal))]

page(HERE, "The NBA Agate", "The Agate Page · Pro basketball, every night", SECTIONS,
     "<b>Sources.</b> Standings, scores, schedules, TV, game and season leaders: ESPN public data, rebuilt every hour. "
     f"Key dates checked against NBA.com and news reports as of {DATA.get('as_of', '')}. Times Central.",
     lede="Every NBA score from the last two nights with the top scorers, the next three nights with TV, the standings with seeds, and the league leaders.",
     filter_hint="Find a team or player…", pdf="nba-agate", pdf_sections=PRINT)
