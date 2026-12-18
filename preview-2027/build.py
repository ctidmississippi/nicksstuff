#!/usr/bin/env python3
"""The 2027 Preview Agate: the year ahead in sports, month by month, with the big events, dates, places and U.S. TV,
a "Ten to watch" box, defending champions and an Ole Miss 2027 box. Researched Thu., Dec. 17, 2026 (nicholasncarr.com/preview-2027/).
All facts live in data.json. Nothing is fetched. Rebuilt hourly by site.yml, so dates already past turn gray.
Run: python3 preview-2027/build.py
"""
import json, os, sys
ME = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ME, "..", "agatekit"))
from kit import *  # noqa
from pro import span, dparse  # noqa

DATA = json.load(open(os.path.join(ME, "data.json"), encoding="utf-8"))
# The print look suppresses bold inside blocks; best bets are the one place Nick wants bold besides Ole Miss.
BB = "<style>.bb{font-weight:700!important}</style>"
DAG = "\u2020"


def row(r, om=False):
    """One agate line: date span, the event (place, time), U.S. TV in italics; a dagger marks a tentative item."""
    d0 = dparse(r.get("d"))
    past = d0 and (dparse(r.get("e")) or d0) < TODAY
    cls = "fact g" + (" om" if om else "") + (" done" if past else "")
    one = d0 and (not r.get("e") or r.get("e") == r.get("d"))
    dt_ = f'<span class="dt">{e_(wmd(d0) if one else span(r["d"], r.get("e")))}</span> ' if d0 else ""
    tvh = f' <span class="tv">({e_(r["tv"])})</span>' if r.get("tv") else ""
    x = DAG if r.get("x") else ""
    return f'<div class="{cls}" data-t="{e_(r["t"] + " " + r.get("tv", ""))}">{dt_}{e_(r["t"])}{x}{tvh}</div>'


def sections():
    w = "".join(f'<div class="fact g" data-t="{e_(k + " " + v)}"><span class="bb">{i}. {e_(k)},</span> {e_(v)}</div>'
                for i, (k, v) in enumerate(DATA["watch"], 1))
    ch = "".join(f'<div class="fact g" data-t="{e_(k + " " + v)}">{run_in(k)} {e_(v)}</div>' for k, v in DATA.get("champions") or [])
    out = [("watch", "Ten to Watch", BB + blk("Best bets", w) + (blk("Defending champions", ch) if ch else ""))]
    half = [m for m in DATA["months"]]
    out.append(("jan-jun", "January to June", "".join(blk(m["m"], "".join(row(r) for r in m["rows"])) for m in half[:6])))
    out.append(("jul-dec", "July to December", "".join(blk(m["m"], "".join(row(r) for r in m["rows"])) for m in half[6:])))
    om = "".join(blk(b["h"], "".join(row(r, om=True) for r in b["rows"])) for b in DATA["olemiss"])
    out.append(("olemiss", "Ole Miss in 2027", om))
    return out


SECTIONS = sections()
page(ME, "The 2027 Preview Agate", "The Agate Page · The year ahead", SECTIONS,
     f"{DAG} Tentative. Sources: league, event and school sites and news reports.",
     filter_hint="Find an event, place or network…", pdf="preview-2027", tz=False)
