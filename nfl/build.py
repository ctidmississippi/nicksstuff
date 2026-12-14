#!/usr/bin/env python3
"""The NFL Agate: this week's games with the passing and rushing leaders, next week with TV, all eight divisions,
the seeds as of today, season leaders and the road to Super Bowl LXI (nicholasncarr.com/nfl/).
ESPN public JSON -> nfl/index.html and nfl-agate.pdf; rebuilt hourly by site.yml.
Run: python3 nfl/build.py   (AGATE_OFFLINE=1 builds the shell without fetching)
"""
import datetime as dt, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "agatekit"))
from pro import *  # noqa

HERE = os.path.dirname(os.path.abspath(__file__))
P = "football/nfl"
DIVS = {
    "AFC East": ("BUF", "MIA", "NE", "NYJ", "Bills", "Dolphins", "Patriots", "Jets"),
    "AFC North": ("BAL", "CIN", "CLE", "PIT", "Ravens", "Bengals", "Browns", "Steelers"),
    "AFC South": ("HOU", "IND", "JAX", "TEN", "Texans", "Colts", "Jaguars", "Titans"),
    "AFC West": ("DEN", "KC", "LV", "LAC", "Broncos", "Chiefs", "Raiders", "Chargers"),
    "NFC East": ("DAL", "NYG", "PHI", "WSH", "WAS", "Cowboys", "Giants", "Eagles", "Commanders"),
    "NFC North": ("CHI", "DET", "GB", "MIN", "Bears", "Lions", "Packers", "Vikings"),
    "NFC South": ("ATL", "CAR", "NO", "TB", "Falcons", "Panthers", "Saints", "Buccaneers"),
    "NFC West": ("ARI", "LAR", "SF", "SEA", "Cardinals", "Rams", "49ers", "Seahawks"),
}
first_res = fetch_all({"cur": f"{SITE}{P}/scoreboard", "st": f"{STAND}{P}/standings", "ld": f"{V3}{P}/leaders"})
cur = first_res.get("cur") or {}
WEEK = num((cur.get("week") or {}).get("number"))
STYPE = num((cur.get("season") or {}).get("type")) or 2
REQ = {}
if WEEK:
    for w in (WEEK - 1, WEEK, WEEK + 1):
        if w >= 1:
            REQ[f"wk|{w}"] = f"{SITE}{P}/scoreboard?seasontype={STYPE}&week={w}"
RES = dict(first_res, **fetch_all(REQ))
DATA = load_json(os.path.join(HERE, "data.json"))

TEAMS = []
for gname, ents in groups(RES.get("st")):
    for en in ents:
        m, t = statmap(en), team_of(en)
        if any(x["t"]["id"] == t["id"] for x in TEAMS):
            continue
        TEAMS.append(dict(t=t, w=first(m, "wins", "w"), l=first(m, "losses", "l"), ti=first(m, "ties", "t", default="0"),
                          pct=pct(first(m, "winpercent", "pct")), pf=first(m, "pointsfor", "pf"), pa=first(m, "pointsagainst", "pa"),
                          strk=first(m, "streak"), div_rec=first(m, "vsdiv", "divisionrecord", "div"),
                          seed=num(first(m, "playoffseed", "seed")), clinch=first(m, "clincher"),
                          div=division_of(t, DIVS)))
if TEAMS:
    print("  standings stats:", sorted(statmap(groups(RES.get("st"))[0][1][0]).keys())[:40])
    lost = [x["t"]["name"] for x in TEAMS if not x["div"]]
    if lost:
        print("  no division for:", lost)
print("  week:", WEEK, "type:", STYPE)


def tname(r):
    c = r["clinch"]
    return e_(r["t"]["name"]) + (f' <span class="note">{e_(c)}</span>' if c and c not in ("-", "--") else "")


def dkey(r):
    return (r["seed"] or 99, -pct_f(r["pct"]))


div_tables, div_print = [], []
for dname in DIVS:
    rows = sorted([x for x in TEAMS if x["div"] == dname], key=dkey)
    if not rows:
        continue
    rec = lambda r: f'{r["w"]}-{r["l"]}' + (f'-{r["ti"]}' if r["ti"] not in ("0", "", None) else "")
    div_tables.append(table(dname, ["Team", "W-L", "Pct", "PF", "PA", "Div", "Strk"],
                            [[tname(r), rec(r), r["pct"], r["pf"], r["pa"], r["div_rec"], e_(r["strk"])] for r in rows], cls="pro"))
    div_print.append(table(dname, ["Team", "W-L", "PF", "PA", "Strk"],
                           [[tname(r), rec(r), r["pf"], r["pa"], e_(r["strk"])] for r in rows], cls="pro"))

seed_blocks = []
for conf in ("AFC", "NFC"):
    rows = sorted([x for x in TEAMS if (x["div"] or "").startswith(conf) and x["seed"] and x["seed"] <= 7], key=lambda r: r["seed"])
    if len(rows) >= 7:
        seed_blocks.append(blk(f"{conf} seeds today", "".join(
            f'<div class="ln g" data-t="{e_(r["t"]["name"])}"><span><span class="seed">{r["seed"]}</span>{e_(r["t"]["name"])}'
            f'{" <span class=note>(bye)</span>" if r["seed"] == 1 else ""}</span><span>{r["w"]}-{r["l"]}{"-" + r["ti"] if r["ti"] not in ("0", "") else ""}</span></div>'
            for r in rows)))

EVS = {}
for k, v in RES.items():
    if k.startswith("wk|") or k == "cur":
        for ev in (v or {}).get("events", []) or []:
            EVS[ev.get("id")] = (k, ev)
GAMES = []
for k, ev in EVS.values():
    try:
        g = parse_game(ev, nfl=True)
        g["tv"] = short_tv(g["tv"], 2, 30)
    except Exception:
        continue
    if len(g["teams"]) == 2:
        g["wk"] = num(k.split("|")[1]) if "|" in k else WEEK
        g["lead"] = comp_leaders(ev, ("passingYards", "rushingYards")) if g["state"] != "pre" else []
        GAMES.append(g)


def line(g):
    return game_line(g, seeds=False, show_date=False, extra="; ".join(g.get("lead") or []))


this_wk = [g for g in GAMES if g["wk"] == WEEK]
last_wk = [g for g in GAMES if WEEK and g["wk"] == WEEK - 1]
next_wk = [g for g in GAMES if WEEK and g["wk"] == WEEK + 1]
# Early in a week (no game played yet), last week's results lead the page.
if this_wk and all(g["state"] == "pre" for g in this_wk) and last_wk:
    first_sec, second_sec = (f"Week {WEEK - 1} results", last_wk), (f"Week {WEEK}", this_wk)
else:
    first_sec, second_sec = (f"Week {WEEK}" if WEEK else "This week", this_wk), (f"Week {WEEK + 1}" if WEEK else "Next week", next_wk)

LEAD = [("passingYards", "Passing yards"), ("passingTouchdowns", "Passing TDs"), ("rushingYards", "Rushing yards"),
        ("rushingTouchdowns", "Rushing TDs"), ("receivingYards", "Receiving yards"), ("receptions", "Receptions"),
        ("sacks", "Sacks"), ("interceptions", "Interceptions"), ("totalTackles", "Tackles")]
lead_blocks = leaders_blocks(RES.get("ld"), LEAD)

SECTIONS = []
pend = "Games fill in from ESPN on the next hourly build."
SECTIONS.append(("week", first_sec[0], "".join(by_day(first_sec[1], line=line)) or note(first_sec[0], pend)))
SECTIONS.append(("next", second_sec[0], "".join(by_day(second_sec[1], line=line)) or note(second_sec[0], pend)))
SECTIONS.append(("standings", "Standings", "".join(div_tables + seed_blocks) or note("Standings", "Standings fill in from ESPN on the next hourly build.")))
SECTIONS.append(("leaders", "Season Leaders", "".join(lead_blocks) or note("Leaders", "Season leaders fill in from ESPN on the next hourly build.")))
cal = []
kd = key_dates(DATA.get("key_dates"), 14)
if kd:
    cal.append(facts("Road to Super Bowl LXI and beyond", kd))
for n_ in DATA.get("notes") or []:
    cal.append(f'<div class="note">{e_(n_)}</div>')
cal.append(note("Playoff picture", 'Every clinching scenario and the full seed race are on <a href="/playoffs/">the Playoff Agate</a>.'))
SECTIONS.append(("dates", "The Calendar", "".join(cal)))

PRINT = [("standings", "Standings", "".join(div_print + seed_blocks) or SECTIONS[2][2]),
         SECTIONS[0], SECTIONS[1],
         ("leaders", "Season Leaders", "".join(lead_blocks[:7])),
         ("dates", "The Calendar", "".join(cal[:-1]))]

page(HERE, "The NFL Agate", "The Agate Page · Pro football, every week", SECTIONS,
     "<b>Sources.</b> Standings, seeds, scores, schedules, TV, game and season leaders: ESPN public data, rebuilt every hour. "
     f"Key dates checked against NFL.com and news reports as of {DATA.get('as_of', '')}. Small letters after a team are ESPN's clinch marks. Times Central.",
     lede="This week's scores with the passing and rushing leaders, next week with TV, all eight divisions, today's seeds, the league leaders and the road to the Super Bowl.",
     filter_hint="Find a team or player…", pdf="nfl-agate", pdf_sections=PRINT)
