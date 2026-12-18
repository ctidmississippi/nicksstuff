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


LAB = 'style="text-transform:uppercase;font-size:.86em;letter-spacing:.04em;padding-top:2pt"'  # a small sub-head


def line(text, key, raw=False):
    return f'<div class="fact g" data-t="{e_(key)}">{text if raw else e_(text)}</div>'


# 1. Nearby clubs: one block per club, one fact per line
near = []
for t in DATA.get("nearby") or []:
    k = t["team"] + " " + t["org"] + " " + t["city"]
    op = t["opener"]
    body = line(f"Opener: {game_bit(op, '')}", k)
    if not op.get("home"):
        h = t.get("home") or {}
        body += line(f"Home opener: {game_bit(dict(h, home=True), '')}" if h else "Home opener: TBA", k)
    body += line(f"2026: {t['rec2026']}", k)
    was = f' ({t["was"]})' if t.get("was") else ""
    near.append(blk(f'{t["team"]}{was}, {t["lvl"]}, {t["org"]}', body))
near_html = "".join(near)

# 2. Champions and standings
champs = "".join(line(f"{run_in(k)} {e_(v)}", k + " " + v, raw=True) for k, v in DATA.get("champions_2026") or [])
if DATA.get("champions_2026_mvp"):
    champs = champs.replace("</div>", "</div>" + line(DATA["champions_2026_mvp"], "triple-a mvp"), 1)
stand = []
for lg in DATA.get("standings_2026") or []:
    for dname, rows in lg["divs"]:
        title = f'{lg["league"]}{" " + dname if dname else ""}'
        stand.append(table(title, ["Team", "W", "L", "Pct", "GB"], [[e_(r[0]), r[1], r[2], r[3], r[4]] for r in rows]))

# 3. Awards, leaders, prospects
awards = ""
for lg, items in DATA.get("awards_2026") or []:
    awards += f'<div class="fact g" {LAB} data-t="{e_(lg)}">{e_(lg)}</div>' + "".join(line(x, lg + " " + x) for x in items)
L = DATA.get("leaders_aaa_2026") or {}
lead = ""
if L:
    lead = (blk("Triple-A home runs", "".join(f'<div class="ln g" data-t="{e_(n + " " + t)}"><span>{e_(n)}, {e_(t)}</span><span>{v}</span></div>' for n, t, v in L.get("hr", [])))
            + blk("Triple-A ERA", "".join(f'<div class="ln g" data-t="{e_(n + " " + t)}"><span>{e_(n)}, {e_(t)}</span><span>{v}</span></div>' for n, t, v in L.get("era", []))))
pros = table("Top prospects (MLB Pipeline)", ["#", "Player", "Pos", "Org", "Lvl"],
             [[r[0], e_(r[1]), r[2], e_(r[3]), r[4]] for r in DATA.get("prospects") or []], cls="rank")

# 4. Key dates, lockout, new names
kd = "".join(dated_line(it["date"], it.get("end"), e_(it["what"]), key=it["what"]) for it in DATA.get("key_dates_2027") or [])
lock = "".join(dated_line(a, None, e_(b), key="lockout " + b) for a, b in DATA.get("lockout") or [])
newb = "".join(line(x, x) for x in DATA.get("new_for_2027") or [])

SECTIONS = [
    ("near", "Nearby Teams, 2027 Openers", near_html),
    ("champs", "2026 Champions", blk("League champions", champs)),
    ("standings", "2026 Final Standings", "".join(stand)),
    ("awards", "2026 Awards and Top Prospects", blk("MVPs and pitchers of the year", awards) + lead + pros),
    ("dates", "2027 Key Dates", blk("Calendar", kd) + (blk("MLB lockout", lock) if lock else "") + blk("New names", newb)),
]

page(HERE, "The Minor League Agate", "The Agate Page · Minor League Baseball", SECTIONS,
     "Sources: MLB Stats API, MLB Pipeline.",
     filter_hint="Find a team or player…", pdf="minor-league-agate", tz=False)
