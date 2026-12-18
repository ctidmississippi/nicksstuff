#!/usr/bin/env python3
"""The Mississippi Prep Agate (nicholasncarr.com/prep/): 2026 MHSAA football champions, final rankings, area teams (Oxford, Lafayette,
Water Valley, Tupelo, Starkville), winter sports now, key dates and in-state signees to Ole Miss and Mississippi State.
Champions and rankings only, no live scores: every fact comes from data.json (researched Dec. 17, 2026; refresh by hand).
Rebuilt hourly by site.yml. Run: python3 prep/build.py
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "agatekit"))
from pro import *  # noqa
HERE = os.path.dirname(os.path.abspath(__file__))  # pro/kit export their own HERE

D = load_json(os.path.join(HERE, "data.json"))


CL = '<span class="dt" style="min-width:2.3em">{}</span>'


def line(txt, key=None, cls=""):
    return f'<div class="fact g{(" " + cls) if cls else ""}" data-t="{e_(key or txt)}">{txt}</div>'


# --- Football champions
fb = "".join(line(f'{CL.format(e_(c["cls"]))} {e_(c["w"])} {c["ws"]}, {e_(c["l"])} {c["ls"]}'
                  f' <span class="note">({e_(wmd(dparse(c["date"])))}{"; " + e_(c["note"]) if c.get("note") else ""})</span>',
                  f'{c["cls"]} {c["w"]} {c["l"]}') for c in D["football_champs"])
champs = blk("MHSAA title games, Davis Wade Stadium, Starkville", fb)
stars = blk("Title-game standouts", "".join(line(f'{CL.format(e_(k))} {e_(v)}', v) for k, v in D["title_stars"]))
mais = blk("MAIS (private schools)", line('<span class="note">2026 MAIS champions not yet confirmed for this page.</span>', "MAIS"))


def rank_table(title, d):
    return table(title, ["#", "Team", "Rec"], [[f"{r[0]}.", e_(r[1]), r[2]] for r in d["rows"]], cls="rank")


fbr = D["fb_rank"]
rank_fb = rank_table(f"MaxPreps final, {md(dparse(fbr['updated']))}", fbr)

# --- Area teams
area = "".join(blk(a["team"], "".join(line(e_(x), a["team"] + " " + x) for x in a["items"])) for a in D["area"])

# --- Winter
bbb = rank_table(f"Boys basketball, MaxPreps {md(dparse(D['bb_boys']['updated']))}", D["bb_boys"])
bbg = rank_table(f"Girls basketball, MaxPreps {md(dparse(D['bb_girls']['updated']))}", D["bb_girls"])
bbc = blk("Defending basketball champions (2026)", "".join(
    line(f'{CL.format(e_(c))} Boys: {e_(b) if b else "TBA"}. Girls: {e_(g) + (" (score TBA)" if g and "," not in g else "")}', f"{c} {b} {g}")
    for c, b, g in D["bb_champs_2026"]))
soc = blk("Soccer", line('<span class="note">MaxPreps has posted no 2026-27 Mississippi soccer rankings yet.</span>', "soccer rankings")
          + line("Tupelo boys 9-2 (Daily Journal, Dec. 16)", "Tupelo soccer"))
socc = blk("Defending soccer champions (2026)", "".join(
    line(f'{CL.format(e_(c))} Boys: {e_(b)}. Girls: {e_(g)}', f"{c} {b} {g}") for c, b, g in D["soccer_champs_2026"]))

# --- Key dates
dl = "".join(dated_line(x["start"], x.get("end"), e_(x["what"]), "", x["what"]) for x in D["dates"])
dl += "".join(f'<div class="fact g" data-t="{e_(w)}"><span class="dt">{e_(m)}</span> {e_(w)}</div>' for m, w in D["dates_tba"])
dates = blk("Key dates", dl)

# --- Signees (Ole Miss in bold)
om = blk("Ole Miss: in-state signees", "".join(
    f'<div class="fact g om" data-t="{e_(n + " " + s)}">{e_(n)}, {e_(p)}, {e_(s)}</div>' for n, p, s in D["signees_om"])
    + line(f'<span class="note">{e_(D["om_class"])}</span>', "Ole Miss class"))
msu = blk("Mississippi State: in-state signees", "".join(
    line(f"{e_(n)}, {e_(p)}, {e_(s)}", n + " " + s) for n, p, s in D["signees_msu"])
    + line(f'<span class="note">{e_(D["msu_class"])}</span>', "MSU class"))

SECTIONS = [
    ("champs", "2026 Football Champions", champs + stars + mais),
    ("rank", "Final Football Rankings", rank_fb),
    ("area", "Area Teams", area),
    ("winter", "Winter Sports Now", bbb + bbg + bbc + soc + socc),
    ("dates", "Key Dates", dates),
    ("signees", "In-State Signees", om + msu),
]

page(HERE, "The Mississippi Prep Agate", "The Agate Page · Mississippi high school sports", SECTIONS,
     "<b>Sources.</b> Football champions and scores: MHSAA (misshsaa.com) game stories, Dec. 3-5, 2026. Rankings: MaxPreps "
     "computer rankings, updated Dec. 17, 2026. Defending basketball and soccer champions and the 2026-27 calendar: MHSAA. "
     "Signees: Ole Miss (olemisssports.com) and Mississippi State (hailstate.com) signing-day releases, Dec. 2, 2026. "
     "Tupelo's season totals: Mississippi Today, Dec. 7. Checked Dec. 17, 2026. TBA means not yet confirmed.",
     lede="Mississippi high school sports at a glance: the seven MHSAA football champions, the final rankings, "
          "Oxford-area and North Mississippi teams, the winter basketball and soccer races, the dates ahead and the "
          "state's signees bound for Oxford and Starkville.",
     filter_hint="Find a school…", pdf="mississippi-prep-agate")
