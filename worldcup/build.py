#!/usr/bin/env python3
"""The World Cup Agate: the 2027 FIFA Women's World Cup in Brazil, June 24-July 25 (nicholasncarr.com/worldcup/).

Built off the final draw and FIFA's match schedule (both Dec. 11, 2026): eight groups of four and all 64 matches with
kickoff times (converted to Central) and host cities. Scores and TV fill in from ESPN's fifa.wwc scoreboard, and the
group tables are computed from the results. Stdlib only; rebuilt by the hourly site build.
AGATE_OFFLINE=1 builds the shell without fetching.
"""
import datetime as dt, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "agatekit"))
from kit import *  # noqa

HERE = os.path.dirname(os.path.abspath(__file__))
D = dt.date
PO1, PO2, PO3 = "Austria/El Salvador", "Venezuela/South Africa", "Haiti/Ghana"
GROUPS = {  # draw order (positions 1-4), per FIFA's final draw, Dec. 11, 2026
    "A": ["Brazil", "New Zealand", "North Korea", PO1],
    "B": ["England", "Morocco", "Colombia", "Denmark"],
    "C": ["Spain", "Australia", "Malawi", "Argentina"],
    "D": ["Canada", "China", "Italy", PO2],
    "E": ["Germany", PO3, "South Korea", "Norway"],
    "F": ["France", "Iceland", "Cameroon", "Jamaica"],
    "G": ["Japan", "Mexico", "Netherlands", "Algeria"],
    "H": ["United States", "Philippines", "Ireland", "Sweden"],
}
FIX = [  # (FIFA match no., date, local kickoff, city, group, home, away), from FIFA's match schedule of Dec. 11, 2026
    (1, D(2027, 6, 24), "16:00", "Rio de Janeiro", "A", 'Brazil', 'New Zealand'),
    (2, D(2027, 6, 25), "20:00", "Salvador", "A", 'North Korea', PO1),
    (3, D(2027, 6, 25), "13:00", "Brasília", "B", 'Colombia', 'Denmark'),
    (4, D(2027, 6, 25), "16:00", "São Paulo", "B", 'England', 'Morocco'),
    (5, D(2027, 6, 26), "15:00", "Belo Horizonte", "C", 'Spain', 'Australia'),
    (6, D(2027, 6, 26), "18:00", "Porto Alegre", "C", 'Malawi', 'Argentina'),
    (7, D(2027, 6, 26), "12:30", "Fortaleza", "D", 'Italy', PO2),
    (8, D(2027, 6, 26), "21:00", "Rio de Janeiro", "D", 'Canada', 'China'),
    (9, D(2027, 6, 27), "12:30", "Recife", "E", 'Germany', PO3),
    (10, D(2027, 6, 27), "21:00", "Brasília", "E", 'South Korea', 'Norway'),
    (11, D(2027, 6, 27), "15:30", "Salvador", "F", 'France', 'Iceland'),
    (12, D(2027, 6, 27), "18:00", "São Paulo", "F", 'Cameroon', 'Jamaica'),
    (13, D(2027, 6, 28), "15:00", "Fortaleza", "G", 'Netherlands', 'Algeria'),
    (14, D(2027, 6, 28), "18:00", "Belo Horizonte", "G", 'Japan', 'Mexico'),
    (15, D(2027, 6, 28), "21:00", "Porto Alegre", "H", 'United States', 'Philippines'),
    (16, D(2027, 6, 29), "16:00", "Salvador", "H", 'Ireland', 'Sweden'),
    (17, D(2027, 6, 29), "13:00", "Recife", "A", PO1, 'New Zealand'),
    (18, D(2027, 6, 29), "20:00", "São Paulo", "A", 'Brazil', 'North Korea'),
    (19, D(2027, 6, 30), "18:00", "Belo Horizonte", "B", 'England', 'Colombia'),
    (20, D(2027, 6, 30), "15:00", "Porto Alegre", "B", 'Denmark', 'Morocco'),
    (21, D(2027, 6, 30), "21:00", "Rio de Janeiro", "C", 'Argentina', 'Australia'),
    (22, D(2027, 7, 1), "14:00", "Brasília", "C", 'Spain', 'Malawi'),
    (23, D(2027, 7, 1), "20:00", "Recife", "D", PO2, 'China'),
    (24, D(2027, 7, 1), "17:00", "São Paulo", "D", 'Canada', 'Italy'),
    (25, D(2027, 7, 2), "16:00", "Fortaleza", "E", 'Germany', 'South Korea'),
    (26, D(2027, 7, 2), "19:00", "Salvador", "E", 'Norway', PO3),
    (27, D(2027, 7, 2), "13:00", "Belo Horizonte", "F", 'Jamaica', 'Iceland'),
    (28, D(2027, 7, 3), "16:00", "Porto Alegre", "F", 'France', 'Cameroon'),
    (29, D(2027, 7, 3), "13:00", "Recife", "G", 'Algeria', 'Mexico'),
    (30, D(2027, 7, 3), "20:00", "Rio de Janeiro", "G", 'Japan', 'Netherlands'),
    (31, D(2027, 7, 4), "13:00", "Fortaleza", "H", 'Sweden', 'Philippines'),
    (32, D(2027, 7, 4), "16:00", "São Paulo", "H", 'United States', 'Ireland'),
    (33, D(2027, 7, 4), "19:00", "Salvador", "A", 'New Zealand', 'North Korea'),
    (34, D(2027, 7, 4), "19:00", "Brasília", "A", PO1, 'Brazil'),
    (35, D(2027, 7, 5), "16:00", "Recife", "B", 'Morocco', 'Colombia'),
    (36, D(2027, 7, 5), "16:00", "Rio de Janeiro", "B", 'Denmark', 'England'),
    (37, D(2027, 7, 5), "19:00", "Belo Horizonte", "C", 'Argentina', 'Spain'),
    (38, D(2027, 7, 5), "19:00", "Porto Alegre", "C", 'Australia', 'Malawi'),
    (39, D(2027, 7, 6), "20:00", "Fortaleza", "D", PO2, 'Canada'),
    (40, D(2027, 7, 6), "20:00", "Brasília", "D", 'China', 'Italy'),
    (41, D(2027, 7, 7), "14:00", "Recife", "E", PO3, 'South Korea'),
    (42, D(2027, 7, 7), "14:00", "Belo Horizonte", "E", 'Norway', 'Germany'),
    (43, D(2027, 7, 7), "17:00", "Salvador", "F", 'Iceland', 'Cameroon'),
    (44, D(2027, 7, 7), "17:00", "Rio de Janeiro", "F", 'Jamaica', 'France'),
    (45, D(2027, 7, 8), "16:00", "Fortaleza", "G", 'Mexico', 'Netherlands'),
    (46, D(2027, 7, 8), "16:00", "São Paulo", "G", 'Algeria', 'Japan'),
    (47, D(2027, 7, 8), "21:00", "Brasília", "H", 'Sweden', 'United States'),
    (48, D(2027, 7, 8), "21:00", "Porto Alegre", "H", 'Philippines', 'Ireland'),
]
ALIAS = {"korea republic": "South Korea", "republic of korea": "South Korea", "korea dpr": "North Korea",
         "dpr korea": "North Korea", "china pr": "China", "republic of ireland": "Ireland", "usa": "United States",
         "united states of america": "United States"}
PLAYOFF_TEAMS = {"Austria": PO1, "El Salvador": PO1, "Venezuela": PO2, "South Africa": PO2, "Haiti": PO3, "Ghana": PO3}
RESOLVED = {}   # playoff slot -> winner, learned from ESPN fixtures
KO = [  # (FIFA match no., date, local kickoff, city, round, pairing), from the same schedule
    (49, D(2027, 7, 10), "20:00", "Fortaleza", "Round of 16", "1A vs. 2B"),
    (50, D(2027, 7, 10), "16:00", "Recife", "Round of 16", "1C vs. 2D"),
    (51, D(2027, 7, 11), "13:00", "Belo Horizonte", "Round of 16", "1B vs. 2A"),
    (52, D(2027, 7, 11), "17:00", "São Paulo", "Round of 16", "1D vs. 2C"),
    (53, D(2027, 7, 12), "16:00", "Porto Alegre", "Round of 16", "1E vs. 2F"),
    (54, D(2027, 7, 12), "20:00", "Salvador", "Round of 16", "1G vs. 2H"),
    (55, D(2027, 7, 13), "14:00", "Fortaleza", "Round of 16", "1F vs. 2E"),
    (56, D(2027, 7, 13), "18:00", "Brasília", "Round of 16", "1H vs. 2G"),
    (57, D(2027, 7, 16), "20:00", "Belo Horizonte", "Quarterfinal", "W49 vs. W50"),
    (58, D(2027, 7, 16), "16:00", "Rio de Janeiro", "Quarterfinal", "W53 vs. W54"),
    (59, D(2027, 7, 17), "17:00", "Fortaleza", "Quarterfinal", "W51 vs. W52"),
    (60, D(2027, 7, 17), "13:00", "São Paulo", "Quarterfinal", "W55 vs. W56"),
    (61, D(2027, 7, 20), "16:00", "São Paulo", "Semifinal", "W57 vs. W58"),
    (62, D(2027, 7, 21), "16:00", "Rio de Janeiro", "Semifinal", "W59 vs. W60"),
    (63, D(2027, 7, 24), "16:00", "São Paulo", "Third place", "L61 vs. L62"),
    (64, D(2027, 7, 25), "16:00", "Rio de Janeiro", "Final", "W61 vs. W62"),
]
BRT = dt.timezone(dt.timedelta(hours=-3))   # Brasília time, all eight host cities; Brazil keeps no daylight time


def kick(d, hm):
    """FIFA's local kickoff, as a Central time."""
    h, m = map(int, hm.split(":"))
    return dt.datetime(d.year, d.month, d.day, h, m, tzinfo=BRT).astimezone(CT)


def canon(n):
    n = (n or "").strip()
    n = ALIAS.get(n.lower(), n)
    return n


START, END = D(2027, 6, 24), D(2027, 7, 25)
REQ = {}
if TODAY >= D(2027, 3, 1):   # ESPN lists the fixtures once FIFA posts kickoff times; look from March
    for d in days(START, END):
        REQ[f"sb|{ymd(d)}"] = SITE + "soccer/fifa.wwc/scoreboard?limit=100&dates=" + ymd(d)
RES = fetch_all(REQ) if REQ else {}

ESPN = {}  # frozenset(teams) -> game
for ev in events(RES.values()):
    try:
        g = parse_game(ev, max_seed=0)
    except Exception:
        continue
    names = []
    for x in ev["competitions"][0].get("competitors", []):
        t = x.get("team") or {}
        names.append(canon(t.get("displayName") or t.get("location") or t.get("name")))
    for nm in names:
        if nm in PLAYOFF_TEAMS: RESOLVED[PLAYOFF_TEAMS[nm]] = nm
    g["names"] = names
    ESPN[frozenset(names)] = g


def real(n):
    return RESOLVED.get(n, n)


def team_cell(n):
    n2 = real(n)
    if n2 in (PO1, PO2, PO3):
        return f'<span class="pend">{e_(n2)}</span>'
    return e_(n2)


def fixture_line(no, d, hm, city, grp, h, a):
    g = ESPN.get(frozenset((real(h), real(a))))
    data = e_(f"{real(h)} {real(a)} Group {grp}")
    lead = f'<span class="seed">{grp}</span>'
    if g and g["state"] == "post":
        sc = {canon(nm): t["score"] for nm, t in zip(g["names"], g["teams"])}
        return f'<div class="g" data-t="{data}">{lead}{team_cell(h)} {sc.get(real(h), "")}, {team_cell(a)} {sc.get(real(a), "")}</div>'
    if g and g["state"] == "in":
        sc = {canon(nm): t["score"] for nm, t in zip(g["names"], g["teams"])}
        return f'<div class="ln g" data-t="{data}"><span>{lead}{team_cell(h)} {sc.get(real(h), "")}, {team_cell(a)} {sc.get(real(a), "")}</span><span class="live">{e_(g["detail"])}</span></div>'
    w = g["when"] if g else kick(d, hm)   # ESPN's time wins if FIFA moves a match; the city stays FIFA's
    tv = f' ({e_(g["tv"])})' if g and g["tv"] else ""
    return (f'<div class="fact g" data-t="{data} {e_(city)}"><span class="dt">{tstr(w)}</span> {lead}{team_cell(h)} vs. '
            f'{team_cell(a)}, {e_(city)}{tv}</div>')


def table_for(grp):
    rec = {n: dict(P=0, W=0, D=0, L=0, GF=0, GA=0) for n in GROUPS[grp]}
    for no, d, hm, city, gp, h, a in FIX:
        if gp != grp: continue
        g = ESPN.get(frozenset((real(h), real(a))))
        if not g or g["state"] != "post": continue
        sc = {canon(nm): t["score"] or 0 for nm, t in zip(g["names"], g["teams"])}
        hs, as_ = sc.get(real(h), 0), sc.get(real(a), 0)
        for n, f, ag in ((h, hs, as_), (a, as_, hs)):
            r = rec[n]; r["P"] += 1; r["GF"] += f; r["GA"] += ag
            r["W" if f > ag else "D" if f == ag else "L"] += 1
    played = any(r["P"] for r in rec.values())
    order = sorted(GROUPS[grp], key=lambda n: (-(3 * rec[n]["W"] + rec[n]["D"]), -(rec[n]["GF"] - rec[n]["GA"]), -rec[n]["GF"],
                                              GROUPS[grp].index(n))) if played else GROUPS[grp]
    rows = []
    for n in order:
        r = rec[n]
        rows.append([team_cell(n), str(r["P"]), str(r["W"]), str(r["D"]), str(r["L"]), f'{r["GF"]}-{r["GA"]}', str(3 * r["W"] + r["D"])])
    us = {i for i, n in enumerate(order) if n == "United States"}
    return table(f"Group {grp}", ["Team", "P", "W", "D", "L", "G", "Pts"], rows, om_rows=us)


SECTIONS = []
SECTIONS.append(("groups", "The Groups", "".join(table_for(g) for g in GROUPS) +
                 note("Through to the knockouts", "The top two in each group reach the round of 16. Tables sort by points, goal difference, then goals "
                      "once play starts; until then teams are listed in draw order. The three playoff places are settled in the "
                      "February-March international window.")))
fx = []
for d0 in sorted({f[1] for f in FIX}):
    fx.append(blk(wmd(d0), "".join(fixture_line(*f) for f in sorted(FIX, key=lambda f: (f[2], f[0])) if f[1] == d0)))
SECTIONS.append(("fixtures", "Group Stage by Date", "".join(fx)))

def ko_line(no, d, hm, city, rnd, pair):
    w = kick(d, hm)
    g = next((g for g in ESPN.values() if abs((g["when"] - w).total_seconds()) <= 5400), None)   # ESPN game in this slot
    if g and g["state"] in ("post", "in"):
        return game_line(g, seeds=False)
    if g:
        w = g["when"]
        pair = " vs. ".join(e_(canon(n)) for n in g["names"]) if len(g.get("names", [])) == 2 else pair
    return f'<div class="fact g" data-t="{e_(rnd + " " + city)}"><span class="dt">{md(w.date())}</span> {pair}, {e_(city)}, {tstr(w)}</div>'


ko_parts = []
for rnd in ("Round of 16", "Quarterfinal", "Semifinal", "Third place", "Final"):
    ms = sorted((k for k in KO if k[4] == rnd), key=lambda k: (k[1], k[2]))
    ko_parts.append(blk({"Round of 16": "Round of 16", "Quarterfinal": "Quarterfinals", "Semifinal": "Semifinals"}.get(rnd, rnd),
                        "".join(ko_line(*k) for k in ms)))
ko_parts.append(facts("Host cities", [
    ("Rio de Janeiro", "Maracanã, with the opener, a quarterfinal, a semifinal and the final"),
    ("São Paulo", "Arena Itaquera, with a semifinal and the third-place match"),
    ("Belo Horizonte, Fortaleza", "to the quarterfinals"),
    ("Brasília, Porto Alegre, Recife, Salvador", "to the round of 16")]))
us = [f for f in FIX if "United States" in (f[5], f[6])]
ko_parts.append(note("U.S. group", "The Americans play " + "; ".join(
    f'{f[6] if f[5] == "United States" else f[5]} on {wmd(f[1])}, {tstr(kick(f[1], f[2]))}, {f[3]}' for f in us) + ". Times Central."))
SECTIONS.append(("knockouts", "Knockouts and Venues", "".join(ko_parts)))

page(HERE, "The World Cup Agate", "The Agate Page · FIFA Women's World Cup, Brazil 2027", SECTIONS,
     "<b>Sources.</b> Groups, dates, kickoff times and venues: FIFA's match schedule (Dec. 11, 2026), converted from Brasília time "
     "(two hours ahead of Central in summer); FIFA says it may change after the playoffs (Feb. 23-Mar. 6). TV and scores: ESPN public data "
     "once listed, rebuilt every hour. Group letters in small type; the U.S. group line is marked. Times Central.",
     lede="Thirty-two teams in eight Brazilian cities, June 24-July 25. All 64 matches with FIFA's kickoff times in Central, "
          "and scores as they come in.",
     filter_hint="Find a team…", pdf="world-cup-agate")
