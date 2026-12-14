#!/usr/bin/env python3
"""The NHL Agate: division standings and the wild-card race, the last two nights, the next three, season leaders,
and the hockey calendar (World Juniors, Winter Classic, PWHL) (nicholasncarr.com/nhl/).
ESPN public JSON -> nhl/index.html and nhl-agate.pdf; rebuilt hourly by site.yml.
Run: python3 nhl/build.py   (AGATE_OFFLINE=1 builds the shell without fetching)
"""
import datetime as dt, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "agatekit"))
from pro import *  # noqa

HERE = os.path.dirname(os.path.abspath(__file__))
P = "hockey/nhl"
DIVS = {  # fixed alignment, by ESPN abbreviation and nickname
    "Atlantic": ("BOS", "BUF", "DET", "FLA", "MTL", "OTT", "TB", "TOR", "Bruins", "Sabres", "Red Wings", "Panthers", "Canadiens", "Senators", "Lightning", "Maple Leafs"),
    "Metropolitan": ("CAR", "CBJ", "NJ", "NYI", "NYR", "PHI", "PIT", "WSH", "Hurricanes", "Blue Jackets", "Devils", "Islanders", "Rangers", "Flyers", "Penguins", "Capitals"),
    "Central": ("CHI", "COL", "DAL", "MIN", "NSH", "STL", "UTAH", "UTA", "WPG", "Blackhawks", "Avalanche", "Stars", "Wild", "Predators", "Blues", "Mammoth", "Jets"),
    "Pacific": ("ANA", "CGY", "EDM", "LA", "SJ", "SEA", "VAN", "VGK", "Ducks", "Flames", "Oilers", "Kings", "Sharks", "Kraken", "Canucks", "Golden Knights"),
}
CONF_OF = {"Atlantic": "East", "Metropolitan": "East", "Central": "West", "Pacific": "West"}
REQ = {"st": f"{STAND}{P}/standings", "ld": f"{V3}{P}/leaders"}
for o in range(-2, 4):
    d = TODAY + dt.timedelta(days=o)
    REQ[f"sb|{ymd(d)}"] = f"{SITE}{P}/scoreboard?dates={ymd(d)}&limit=50"
RES = fetch_all(REQ)
DATA = load_json(os.path.join(HERE, "data.json"))

TEAMS = []
for gname, ents in groups(RES.get("st")):
    for en in ents:
        m, t = statmap(en), team_of(en)
        if any(x["t"]["id"] == t["id"] for x in TEAMS):
            continue
        gp, pts = num(first(m, "gamesplayed", "gp")), num(first(m, "points", "pts"))
        w, l, ot = first(m, "wins", "w"), first(m, "losses", "l"), first(m, "otlosses", "overtimelosses", "otl")
        if gp is None:
            gp = sum(num(x) or 0 for x in (w, l, ot))
        TEAMS.append(dict(t=t, gp=gp or 0, w=w, l=l, ot=ot, pts=pts or 0, gf=first(m, "pointsfor", "goalsfor", "gf"),
                          ga=first(m, "pointsagainst", "goalsagainst", "ga"), l10=first(m, "lasttengames", "last ten games", "l10"),
                          strk=first(m, "streak"), rw=num(first(m, "regwins", "rw", "regulationwins")) or 0,
                          div=division_of(t, DIVS), conf="East" if "East" in gname else "West" if "West" in gname else ""))
if TEAMS:
    print("  standings stats:", sorted(statmap(groups(RES.get("st"))[0][1][0]).keys())[:40])
    lost = [x["t"]["name"] for x in TEAMS if not x["div"]]
    if lost:
        print("  no division for:", lost)


def key(r):
    return (-r["pts"], r["gp"], -r["rw"])


def row(r, seed=""):
    s = f'<span class="seed">{seed}</span>' if seed else ""
    return [s + e_(r["t"]["name"]), r["gp"], r["w"], r["l"], r["ot"], f"<b>{r['pts']}</b>", r["gf"], r["ga"], re.sub(r",.*", "", str(r["l10"] or "")), e_(r["strk"])]


COLS = ["Team", "GP", "W", "L", "OT", "Pts", "GF", "GA", "L10", "Strk"]
PCOLS = ["Team", "GP", "W", "L", "OT", "Pts", "Strk"]


def prow(r, seed=""):
    s = f'<span class="seed">{seed}</span>' if seed else ""
    return [s + e_(r["t"]["name"]), r["gp"], r["w"], r["l"], r["ot"], f"<b>{r['pts']}</b>", e_(r["strk"])]


div_tables, div_print, wc_blocks = [], [], []
for conf in ("East", "West"):
    rest = []
    for dname in [d for d, c in CONF_OF.items() if c == conf]:
        rows = sorted([x for x in TEAMS if x["div"] == dname], key=key)
        if not rows:
            continue
        div_tables.append(table(dname, COLS, [row(r, i + 1) for i, r in enumerate(rows)], cls="pro"))
        div_print.append(table(dname, PCOLS, [prow(r, i + 1) for i, r in enumerate(rows)], cls="pro"))
        rest += rows[3:]
    rest.sort(key=key)
    if rest:
        cut = rest[1]["pts"] if len(rest) > 1 else 0
        wrows = []
        for i, r in enumerate(rest[:8]):
            wrows.append([(f'<span class="seed">WC{i + 1}</span>' if i < 2 else "") + e_(r["t"]["name"]), r["gp"], f"<b>{r['pts']}</b>",
                          "" if i < 2 else str(r["pts"] - cut)])
        wc_blocks.append(table(f"{conf}ern wild card", ["Team", "GP", "Pts", "Back"], wrows, cls="pro"))

GAMES = [parse_game(ev, nfl=True) for ev in events(v for k, v in RES.items() if k.startswith("sb|"))]
for _g in GAMES:
    _g["tv"] = short_tv(_g["tv"])
GAMES = [g for g in GAMES if len(g["teams"]) == 2]


def line(g):
    ex = ""
    if g["state"] in ("post", "in"):
        bits = []
        for t in g["teams"]:
            x = team_leader(t, "goals") or team_leader(t, "points")
            if x:
                bits.append(x)
        ex = "; ".join(bits)
    if g["head"]:
        ex = g["head"] + ("; " if ex else "") + ex
    return game_line(g, seeds=False, show_date=False, extra=ex)


past = [g for g in GAMES if g["state"] in ("post", "in") and (TODAY - g["when"].date()).days <= 2]
ahead = [g for g in GAMES if g["state"] == "pre" and 0 <= (g["when"].date() - TODAY).days <= 3]
LEAD = [("points", "Points"), ("goals", "Goals"), ("assists", "Assists"), ("plusMinus", "Plus/minus"),
        ("powerPlayGoals", "Power-play goals"), ("wins", "Goalie wins"), ("goalsAgainstAverage", "Goals-against average"),
        ("savePct", "Save percentage"), ("savePercentage", "Save percentage"), ("shutouts", "Shutouts")]
lead_blocks = leaders_blocks(RES.get("ld"), LEAD)

SECTIONS = []
res = by_day(past, line=line) or [note("Results", "Results fill in from ESPN on the next hourly build.")]
SECTIONS.append(("results", "Results", "".join(res)))
sch = by_day(ahead, line=line) or [note("Schedule", "The schedule fills in from ESPN on the next hourly build.")]
SECTIONS.append(("schedule", "Schedule", "".join(sch)))
how = note("How the playoffs work", "The top three in each division make it, plus two wild cards per conference: the two best "
           "point totals among everyone else. Ties go to fewer games played, then regulation wins. First 84-game season.")
SECTIONS.append(("standings", "Standings", "".join(div_tables + wc_blocks + [how]) if div_tables else note("Standings", "Standings fill in from ESPN on the next hourly build.")))
SECTIONS.append(("leaders", "Season Leaders", "".join(lead_blocks) or note("Leaders", "Season leaders fill in from ESPN on the next hourly build.")))
cal = []
kd = key_dates(DATA.get("key_dates"))
if kd:
    cal.append(facts("NHL dates", kd))
other = key_dates(DATA.get("other"))
if other:
    cal.append(facts("World Juniors and PWHL", other))
for n_ in DATA.get("notes") or []:
    cal.append(f'<div class="note">{e_(n_)}</div>')
SECTIONS.append(("dates", "The Calendar", "".join(cal)))

PRINT = [("standings", "Standings", "".join(div_print + wc_blocks) or SECTIONS[2][2]),
         ("results", "Results", "".join(by_day([g for g in past if (TODAY - g["when"].date()).days <= 1], line=line) or res[:1])),
         ("schedule", "Schedule", "".join(by_day([g for g in ahead if (g["when"].date() - TODAY).days <= 1], line=line) or sch[:1])),
         ("leaders", "Season Leaders", "".join(lead_blocks[:6])),
         ("dates", "The Calendar", "".join(cal))]

page(HERE, "The NHL Agate", "The Agate Page · Pro hockey, every night", SECTIONS,
     "<b>Sources.</b> Standings, scores, schedules, TV, game and season leaders: ESPN public data, rebuilt every hour. "
     f"Wild-card order is computed here from points, games played and regulation wins. Calendar checked against NHL.com, "
     f"IIHF and PWHL as of {DATA.get('as_of', '')}. Times Central.",
     lede="Every NHL score from the last two nights, the next three nights with TV, division standings, the wild-card race and the league leaders.",
     filter_hint="Find a team or player…", pdf="nhl-agate", pdf_sections=PRINT)
