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
fb = "".join(line(f'{CL.format(e_(c["cls"]))} {e_(c["w"])} {c["ws"]}, {e_(c["l"])} {c["ls"]} <span class="note">({e_(wmd(dparse(c["date"])))})</span>',
                  f'{c["cls"]} {c["w"]} {c["l"]}') for c in D["football_champs"])
champs = blk("MHSAA title games", fb)
stars = blk("Title-game standouts", "".join(line(f'{CL.format(e_(k))} {e_(v)}', v) for k, v in D["title_stars"]))


def rank_table(title, d):
    return table(title, ["#", "Team", "Rec"], [[f"{r[0]}.", e_(r[1]), r[2]] for r in d["rows"]], cls="rank")


rank_fb = rank_table("MaxPreps final", D["fb_rank"])

# --- Area teams
area = "".join(blk(a["team"], "".join(line(e_(x), a["team"] + " " + x) for x in a["items"])) for a in D["area"])


# --- Winter: rankings, then last season's champions, boys and girls in their own lists (unconfirmed rows left off)
def champ_list(title, rows, i):
    return blk(title, "".join(line(f'{CL.format(e_(r[0]))} {e_(r[i])}', f"{r[0]} {r[i]}") for r in rows if r[i]))


bbb = rank_table("Boys basketball (Capital Sports)", D["bb_boys"])
bbg = rank_table("Girls basketball (Capital Sports)", D["bb_girls"])
bbcl = "".join(rank_table(f"Boys {k}", {"rows": r}) for k, r in D.get("bb_class_boys", []))
bbcl += "".join(rank_table(f"Girls {k}", {"rows": r}) for k, r in D.get("bb_class_girls", []))
bbc = champ_list("2026 boys basketball champions", D["bb_champs_2026"], 1) + champ_list("2026 girls basketball champions", D["bb_champs_2026"], 2)
socc = champ_list("2026 boys soccer champions", D["soccer_champs_2026"], 1) + champ_list("2026 girls soccer champions", D["soccer_champs_2026"], 2)

# --- Key dates
dl = "".join(dated_line(x["start"], x.get("end"), e_(x["what"]), "", x["what"]) for x in D["dates"])
dl += "".join(f'<div class="fact g" data-t="{e_(w)}"><span class="dt">{e_(m)}</span> {e_(w)}</div>' for m, w in D["dates_tba"])
dates = blk("Calendar", dl)

# --- Signees (Ole Miss in bold)
om = blk("Ole Miss", "".join(
    f'<div class="fact g om" data-t="{e_(n + " " + s)}">{e_(n)}, {e_(p)}, {e_(s)}</div>' for n, p, s in D["signees_om"])
    + line(e_(D["om_class"]), "Ole Miss class"))
msu = blk("Mississippi State", "".join(
    line(f"{e_(n)}, {e_(p)}, {e_(s)}", n + " " + s) for n, p, s in D["signees_msu"])
    + line(e_(D["msu_class"]), "MSU class"))

SECTIONS = [
    ("champs", "2026 Football Champions", champs + stars),
    ("rank", "Final Football Rankings", rank_fb),
    ("area", "Area Teams", area),
    ("winter", "Winter Sports Now", bbb + bbg + bbc + socc),
    ("bbclass", "Basketball by Class", bbcl),
    ("dates", "Key Dates", dates),
    ("signees", "In-State Signees", om + msu),
]

page(HERE, "The Mississippi Prep Agate", "The Agate Page · Mississippi high school sports", SECTIONS,
     "Sources: MHSAA, MaxPreps, Capital Sports, Ole Miss, Mississippi State.",
     filter_hint="Find a school…", pdf="mississippi-prep-agate", tz=False)
