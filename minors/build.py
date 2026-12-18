#!/usr/bin/env python3
"""The Minor League Agate (nicholasncarr.com/minors/): nearby clubs and their 2027 openers, 2026 final standings and champions for all
11 full-season leagues, 2026 awards and top prospects, and 2027 key dates. Offseason build: everything comes from
data.json (researched from MLB's Stats API, statsapi.mlb.com, and MLB Pipeline, Dec. 17, 2026). Rebuilt hourly by site.yml.
Run: python3 minors/build.py
"""
import datetime as dt, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "agatekit"))
from pro import *  # noqa
HERE = os.path.dirname(os.path.abspath(__file__))  # pro/kit export their own HERE

DATA = load_json(os.path.join(HERE, "data.json"))


def ct(utc):
    return dt.datetime.fromisoformat(utc.replace("Z", "+00:00")).astimezone(CT)


def game_bit(g, home_word):
    w = ct(g["utc"])
    d = dparse(g["date"])
    vs = ("vs. " if g.get("home", True) else "at ") + e_(g["opp"])
    return f"{wmd(d)}, {vs}, {tstr(w)}"


def sent(x, esc=True):
    """End a phrase with one period (no 'p.m..' or 'Ga..')."""
    x = e_(x) if esc else x
    return x if x.endswith(".") else x + "."


# 1. Nearby clubs
near = []
for t in DATA.get("nearby") or []:
    op = t["opener"]
    if op.get("home"):
        when_ = f"Opens at home {game_bit(op, '')}"
    else:
        h = t.get("home") or {}
        when_ = f"Opens {game_bit(op, '')}; home opener {game_bit(dict(h, home=True), '')}" if h else f"Opens {game_bit(op, '')}; home opener TBA"
    was = f' ({e_(t["was"])})' if t.get("was") else ""
    near.append(f'<div class="fact g" data-t="{e_(t["team"] + " " + t["org"] + " " + t["city"])}">{e_(t["team"])}{was}, {e_(t["lvl"])}, '
                f'{e_(t["org"])}. {e_(t["league"])}; {e_(t["park"])}, {sent(t["city"])} 2026: {sent(t["rec2026"])} {sent(when_, esc=False)}</div>')
near_html = blk("Within a day's drive of Oxford", "".join(near))

# 2. Champions and standings
champs = "".join(f'<div class="fact g" data-t="{e_(k + " " + v)}">{run_in(k)} {e_(v)}</div>' for k, v in DATA.get("champions_2026") or [])
stand = []
for lg in DATA.get("standings_2026") or []:
    for dname, rows in lg["divs"]:
        title = f'{lg["league"]}{" " + dname if dname else ""}'
        stand.append(table(title, ["Team", "W", "L", "Pct", "GB"], [[e_(r[0]), r[1], r[2], r[3], r[4]] for r in rows]))

# 3. Awards, leaders, prospects
awards = "".join(f'<div class="fact g" data-t="{e_(k + " " + v)}">{run_in(k)} {e_(v)}</div>' for k, v in DATA.get("awards_2026") or [])
L = DATA.get("leaders_aaa_2026") or {}
lead = ""
if L:
    lead = blk("2026 Triple-A leaders",
               "".join(f'<div class="ln g" data-t="{e_(n + " " + t)}"><span>HR: {e_(n)}, {e_(t)}</span><span>{v}</span></div>' for n, t, v in L.get("hr", []))
               + "".join(f'<div class="ln g" data-t="{e_(n + " " + t)}"><span>ERA: {e_(n)}, {e_(t)}</span><span>{v}</span></div>' for n, t, v in L.get("era", [])))
pros = table("MLB Pipeline Top 100: top 5", ["#", "Player", "Pos", "Org", "Lvl"],
             [[r[0], e_(r[1]), r[2], e_(r[3]), r[4]] for r in DATA.get("prospects") or []], cls="rank")

# 4. Key dates, labor, changes
kd = "".join(dated_line(it["date"], it.get("end"), e_(it["what"]), key=it["what"]) for it in DATA.get("key_dates_2027") or [])
newb = "".join(f'<div class="fact g" data-t="{e_(x)}">{e_(x)}.</div>' for x in DATA.get("new_for_2027") or [])
labor = f'<div class="fact">{e_(DATA.get("labor", ""))}</div>'

SECTIONS = [
    ("near", "Nearby Teams, 2027 Openers", near_html),
    ("champs", "2026 Champions", blk("League champions", champs)),
    ("standings", "2026 Final Standings", "".join(stand)),
    ("awards", "2026 Awards and Top Prospects", blk("League MVPs and pitchers of the year", awards) + lead + pros),
    ("dates", "2027 Key Dates", blk("Calendar", kd) + blk("MLB lockout and the minors", labor) + blk("New names for 2027", newb)),
]

page(HERE, "The Minor League Agate", "The Agate Page · Minor League Baseball", SECTIONS,
     "<b>Sources.</b> Standings, playoff results, awards, Triple-A leaders, team affiliates, ballparks and 2027 schedules: "
     f"MLB Stats API (statsapi.mlb.com), checked {DATA.get('as_of', '')}. Prospects: MLB Pipeline Top 100 (mlb.com/prospects). "
     "Lockout: league and news reports through Dec. 14. Full-season records; Triple-A and Class A leagues split the season into halves for playoff spots. "
     "First-pitch times are as scheduled, in Central time, and may change. Nearby teams are listed roughly from nearest to farthest from Oxford.",
     lede="Who plays near Oxford and when they open in 2027, how all 11 full-season leagues finished in 2026, the champions from the Triple-A title game down to the Florida State League, the award winners, the top prospects and the 2027 calendar.",
     filter_hint="Find a team or player…", pdf="minor-league-agate")
