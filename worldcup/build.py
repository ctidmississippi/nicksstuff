#!/usr/bin/env python3
"""The World Cup Agate: the 2027 FIFA Women's World Cup in Brazil, June 24-July 25 (nicholasncarr.com/worldcup/).

Built off the final draw (Dec. 11, 2026, in Brazil): eight groups of four, the group-stage fixtures by date, and the
knockout dates. Kickoff times, venues and scores fill in from ESPN's fifa.wwc scoreboard as they appear, and the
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
FIX = [  # (date, group, home, away) as published after the draw; times and venues come later
    (D(2027, 6, 24), "A", "Brazil", "New Zealand"), (D(2027, 6, 25), "A", "North Korea", PO1),
    (D(2027, 6, 25), "B", "England", "Morocco"), (D(2027, 6, 25), "B", "Colombia", "Denmark"),
    (D(2027, 6, 26), "C", "Spain", "Australia"), (D(2027, 6, 26), "C", "Malawi", "Argentina"),
    (D(2027, 6, 26), "D", "Canada", "China"), (D(2027, 6, 26), "D", "Italy", PO2),
    (D(2027, 6, 27), "E", "Germany", PO3), (D(2027, 6, 27), "E", "South Korea", "Norway"),
    (D(2027, 6, 27), "F", "France", "Iceland"), (D(2027, 6, 27), "F", "Cameroon", "Jamaica"),
    (D(2027, 6, 28), "G", "Japan", "Mexico"), (D(2027, 6, 28), "G", "Netherlands", "Algeria"),
    (D(2027, 6, 28), "H", "United States", "Philippines"), (D(2027, 6, 29), "H", "Ireland", "Sweden"),
    (D(2027, 6, 29), "A", PO1, "New Zealand"), (D(2027, 6, 29), "A", "Brazil", "North Korea"),
    (D(2027, 6, 30), "B", "England", "Colombia"), (D(2027, 6, 30), "B", "Denmark", "Morocco"),
    (D(2027, 6, 30), "C", "Spain", "Malawi"), (D(2027, 7, 1), "C", "Argentina", "Australia"),
    (D(2027, 7, 1), "D", "Canada", "Italy"), (D(2027, 7, 1), "D", PO2, "China"),
    (D(2027, 7, 2), "E", "Germany", "South Korea"), (D(2027, 7, 2), "E", "Norway", PO3),
    (D(2027, 7, 2), "F", "France", "Cameroon"), (D(2027, 7, 3), "F", "Jamaica", "Iceland"),
    (D(2027, 7, 3), "G", "Japan", "Netherlands"), (D(2027, 7, 3), "G", "Algeria", "Mexico"),
    (D(2027, 7, 4), "A", "New Zealand", "North Korea"), (D(2027, 7, 4), "A", PO1, "Brazil"),
    (D(2027, 7, 4), "H", "United States", "Ireland"), (D(2027, 7, 4), "H", "Sweden", "Philippines"),
    (D(2027, 7, 5), "B", "Denmark", "England"), (D(2027, 7, 5), "B", "Morocco", "Colombia"),
    (D(2027, 7, 5), "C", "Argentina", "Spain"), (D(2027, 7, 5), "C", "Australia", "Malawi"),
    (D(2027, 7, 6), "D", PO2, "Canada"), (D(2027, 7, 6), "D", "China", "Italy"),
    (D(2027, 7, 7), "E", "Norway", "Germany"), (D(2027, 7, 7), "E", PO3, "South Korea"),
    (D(2027, 7, 7), "F", "Jamaica", "France"), (D(2027, 7, 7), "F", "Iceland", "Cameroon"),
    (D(2027, 7, 8), "G", "Algeria", "Japan"), (D(2027, 7, 8), "G", "Mexico", "Netherlands"),
    (D(2027, 7, 8), "H", "Sweden", "United States"), (D(2027, 7, 8), "H", "Philippines", "Ireland"),
]
ALIAS = {"korea republic": "South Korea", "republic of korea": "South Korea", "korea dpr": "North Korea",
         "dpr korea": "North Korea", "china pr": "China", "republic of ireland": "Ireland", "usa": "United States",
         "united states of america": "United States"}
PLAYOFF_TEAMS = {"Austria": PO1, "El Salvador": PO1, "Venezuela": PO2, "South Africa": PO2, "Haiti": PO3, "Ghana": PO3}
RESOLVED = {}   # playoff slot -> winner, learned from ESPN fixtures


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


def fixture_line(d, grp, h, a):
    g = ESPN.get(frozenset((real(h), real(a))))
    data = e_(f"{real(h)} {real(a)} Group {grp}")
    lead = f'<span class="seed">{grp}</span>'
    if g and g["state"] == "post":
        sc = {canon(nm): t["score"] for nm, t in zip(g["names"], g["teams"])}
        return f'<div class="g" data-t="{data}">{lead}{team_cell(h)} {sc.get(real(h), "")}, {team_cell(a)} {sc.get(real(a), "")}</div>'
    if g and g["state"] == "in":
        sc = {canon(nm): t["score"] for nm, t in zip(g["names"], g["teams"])}
        return f'<div class="ln g" data-t="{data}"><span>{lead}{team_cell(h)} {sc.get(real(h), "")}, {team_cell(a)} {sc.get(real(a), "")}</span><span class="live">{e_(g["detail"])}</span></div>'
    right = (tstr(g["when"]) + (f' · {e_(g["city"])}' if g["city"] else "") + (f' · {e_(g["tv"])}' if g["tv"] else "")) if g else "Time TBA"
    return f'<div class="ln g" data-t="{data}"><span>{lead}{team_cell(h)} vs. {team_cell(a)}</span><span>{right}</span></div>'


def table_for(grp):
    rec = {n: dict(P=0, W=0, D=0, L=0, GF=0, GA=0) for n in GROUPS[grp]}
    for d, gp, h, a in FIX:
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
for d0 in sorted({f[0] for f in FIX}):
    fx.append(blk(wmd(d0), "".join(fixture_line(*f) for f in FIX if f[0] == d0)))
SECTIONS.append(("fixtures", "Group Stage by Date", "".join(fx)))

ko = [g for g in ESPN.values() if g["when"].date() >= D(2027, 7, 10)]
ko_parts = [facts("Knockout dates", [
    ("Round of 16", "July 10-13"), ("Quarterfinals", "July 16-17"), ("Semifinals", "July 20-21"),
    ("Third place", "Sat., July 24, São Paulo"), ("Final", "Sun., July 25, Maracanã, Rio de Janeiro")])]
if ko:
    ko_parts.append(blk("Knockout matches", "".join(game_line(g, seeds=False) for g in sorted(ko, key=lambda g: g["when"]))))
ko_parts.append(facts("Host cities", [
    ("Rio de Janeiro", "Maracanã: opener and final"), ("São Paulo", "Arena Itaquera (Neo Química Arena): semifinal, third place"),
    ("Brasília", "Estádio Nacional"), ("Belo Horizonte, Fortaleza", "to the quarterfinals"),
    ("Porto Alegre, Recife, Salvador", "to the round of 16")]))
ko_parts.append(note("U.S. group", "The Americans' Group H matches are in Porto Alegre, São Paulo and Brasília. "
                     "Kickoff times and the venue for each match follow from FIFA; they appear here when ESPN lists them."))
SECTIONS.append(("knockouts", "Knockouts and Venues", "".join(ko_parts)))

page(HERE, "The World Cup Agate", "The Agate Page · FIFA Women's World Cup, Brazil 2027", SECTIONS,
     "<b>Sources.</b> Groups and fixture dates: the final draw (FIFA, Dec. 11, 2026). Kickoff times, venues, TV and scores: ESPN public data "
     "once listed, rebuilt every hour. Group letters in small type; the U.S. group line is marked. Times Central.",
     lede="Thirty-two teams, June 24-July 25. Built off the draw: every group and every group-stage date now, with times, "
          "venues and scores as they are set.",
     filter_hint="Find a team…", pdf="world-cup-agate")
