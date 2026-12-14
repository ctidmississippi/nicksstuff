#!/usr/bin/env python3
"""The Offseason Agate: the leagues between seasons (MLB, WNBA, MLS, NWSL), the college calendar and the rest of
the world's sport through spring (nicholasncarr.com/offseason/). Live: ESPN headlines for MLB, WNBA and MLS and the
MLS Cup result; the rest is olympics-style curated data in offseason/data.json, date-driven so past dates drop.
Run: python3 offseason/build.py
"""
import datetime as dt, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "agatekit"))
from pro import *  # noqa

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = load_json(os.path.join(HERE, "data.json"))
MLB, WNBA, MLS, NWSL, COL, OTHER = (DATA.get(k) or {} for k in ("mlb", "wnba", "mls", "nwsl", "college", "other"))

NEWS = {"MLB": "baseball/mlb", "WNBA": "basketball/wnba", "MLS": "soccer/usa.1"}
CUP_DAY = dt.date(2026, 12, 18)
reqs = {k: SITE + p + "/news?limit=8" for k, p in NEWS.items()}
if TODAY >= CUP_DAY - dt.timedelta(days=1) and TODAY <= CUP_DAY + dt.timedelta(days=30):
    reqs["cup"] = SITE + f"soccer/usa.1/scoreboard?dates={ymd(CUP_DAY)}"
R = {} if OFFLINE else fetch_all(reqs)


def lines(items):
    return "".join(f'<div class="fact g" data-t="{e_(x)}">{e_(x)}</div>' for x in items or [] if clean(x))


def kv(items):
    """'AL MVP: Yordan Alvarez, Houston' -> bold label, then the rest."""
    out = []
    for x in items or []:
        if not clean(x):
            continue
        k, _, v = x.partition(":")
        out.append(f'<div class="fact g" data-t="{e_(x)}">{e_(k)}{"" if k.rstrip()[-1:] in ".:?!" else ":"} {e_(v.strip())}</div>' if v else f'<div class="fact g" data-t="{e_(x)}">{e_(x)}</div>')
    return "".join(out)


def dates(items, h, n=14, note_txt=""):
    rows = key_dates(items, n)
    if not rows:
        return ""
    return blk(h, "".join(f'<div class="fact g" data-t="{e_(w)}"><span class="dt">{d}</span> {w}</div>' for d, w in rows)
               + (f'<div class="note">{note_txt}</div>' if note_txt else ""))


def headlines(league, n=6):
    arts = (R.get(league) or {}).get("articles") or []
    out = []
    for a in arts:
        h = (a.get("headline") or "").strip()
        if not h or a.get("type") in ("Media", "video"):
            continue
        when_ = ""
        try:
            p = dt.datetime.fromisoformat(a["published"].replace("Z", "+00:00")).astimezone(CT).date()
            when_ = f'<span class="dt">{md(p)}</span> '
        except Exception:
            pass
        out.append(f'<div class="fact g" data-t="{e_(h)}">{when_}{e_(h)}</div>')
        if len(out) >= n:
            break
    if not out:
        return "" if not OFFLINE else note(f"{league} headlines", "ESPN's latest headlines fill in when the page is rebuilt.")
    return blk(f"{league} headlines from ESPN", "".join(out))


def mls_cup():
    evs = (R.get("cup") or {}).get("events") or []
    for ev in evs:
        try:
            c = ev["competitions"][0]
            if not any("Cup" in (x or "") for x in (ev.get("name"), ev.get("season", {}).get("slug"), c.get("notes", [{}])[0].get("headline") if c.get("notes") else "")) and len(evs) > 1:
                continue
            ts = {t["homeAway"]: t for t in c["competitors"]}
            h, a = ts["home"], ts["away"]
            st = c["status"]["type"]
            name = lambda t: e_(t["team"].get("displayName", ""))
            if st.get("state") == "pre":
                return f'<b>{name(a)} at {name(h)}</b>, {e_(st.get("shortDetail", ""))}'
            line = f'<b>{name(a)} {a.get("score", "")}, {name(h)} {h.get("score", "")}</b>'
            if st.get("state") == "in":
                return line + f' <span class="live">LIVE {e_(st.get("shortDetail", ""))}</span>'
            sh = [x for x in (a.get("shootoutScore"), h.get("shootoutScore")) if x not in (None, "")]
            return line + (f" ({a['shootoutScore']}-{h['shootoutScore']} PKs)" if len(sh) == 2 else "") + f', {e_(st.get("shortDetail", "Final"))}'
        except Exception:
            continue
    return ""


cup = mls_cup()
mlb_note = "MLB's 2027 calendar holds only if the lockout ends in time."
SECTIONS = [
    ("mlb", "MLB: The Lockout Winter",
     blk("Where it stands", lines(MLB.get("status")))
     + note("2026 World Series", e_(MLB.get("champions_2026", "")))
     + blk("2026 awards", kv(MLB.get("awards_2026")))
     + dates(MLB.get("key_dates"), "Key dates", 14, mlb_note)
     + blk("Moves before the lockout", lines(MLB.get("moves")))
     + note("Hall of Fame", e_(MLB.get("hof", "")))
     + headlines("MLB")),
    ("wnba", "WNBA",
     note("2026 champion", e_(WNBA.get("champion_2026", "")))
     + blk("2026 awards", kv(WNBA.get("awards_2026")))
     + blk("The offseason", lines((WNBA.get("status") or []) + (WNBA.get("news") or [])))
     + dates(WNBA.get("key_dates"), "Key dates")
     + headlines("WNBA")),
    ("mls", "MLS and NWSL",
     (note("MLS Cup", cup) if cup else note("MLS Cup", e_(MLS.get("cup_2026", ""))))
     + blk("MLS notes", lines(MLS.get("news")))
     + blk("MLS 2026 awards", kv(MLS.get("awards_2026")))
     + dates(MLS.get("key_dates"), "MLS key dates")
     + headlines("MLS", 5)
     + note("NWSL 2026 champion", e_(NWSL.get("champion_2026", "")))
     + dates(NWSL.get("key_dates"), "NWSL 2027")),
    ("college", "College",
     note("Heisman Trophy", e_(COL.get("heisman_2026", "")))
     + dates(COL.get("key_dates"), "The college calendar", 16,
             'Bracket and bowl results are on <a href="/playoffs/">the Playoff Agate</a> and <a href="/bowl/">the Bowl page</a>.')),
    ("world", "Around the World",
     dates(OTHER.get("key_dates"), "Darts, cricket, hockey, tennis, rugby, rally and marathons", 24)),
]
PRINT = [
    ("mlb", "MLB: The Lockout Winter",
     blk("Where it stands", lines(MLB.get("status"))) + note("2026 World Series", e_(MLB.get("champions_2026", "")))
     + blk("2026 awards", kv(MLB.get("awards_2026"))) + dates(MLB.get("key_dates"), "Key dates", 10, mlb_note)
     + blk("Moves before the lockout", lines((MLB.get("moves") or [])[:7])) + headlines("MLB", 4)),
    SECTIONS[1], SECTIONS[2], SECTIONS[3], SECTIONS[4],
]

page(HERE, "The Offseason Agate", "The Agate Page · Between seasons", SECTIONS,
     "<b>Sources.</b> MLB, MLBPA, WNBA, MLS, NWSL, NCAA and league sites, with AP and ESPN reporting, checked as of "
     f"{DATA.get('as_of', '')}. Headlines and the MLS Cup score come from ESPN and update every hour; past dates drop off. "
     "Tentative dates are marked.",
     lede="The leagues between seasons: baseball's lockout, the WNBA and MLS winters, the college calendar and the rest of the world's sport into spring.",
     filter_hint="Find a team, player or event…", pdf="offseason-agate", pdf_sections=PRINT)
