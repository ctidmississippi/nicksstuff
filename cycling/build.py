#!/usr/bin/env python3
"""The Cycling Agate (nicholasncarr.com/cycling/): cyclocross World Cup (schedule, podiums, standings, Worlds),
the 2027 road calendar by month (Grand Tour routes and Worlds race days under their lines), the 2026 champions
with each podium one rider per line, the final 2026 UCI rankings and U.S. TV.
Everything comes from data.json; nothing is fetched. Past races are set in gray, so a rebuild keeps the page current.
Rebuilt hourly by site.yml. Facts researched Dec. 17, 2026.
Run: python3 cycling/build.py   (AGATE_TODAY=YYYY-MM-DD to test another day)
"""
import os, sys
MYDIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(MYDIR, "..", "agatekit"))
from pro import *  # noqa  (this brings in the kit's own HERE, so this folder is MYDIR)

D = load_json(os.path.join(MYDIR, "data.json"))
CX = D.get("cx") or {}

SUB = 'style="padding-left:1.4em"'  # an indented follow-on line (stages under a tour, race days under Worlds)
PAD = lambda x: f'<span style="padding-left:3pt">{x}</span>'  # the print sheet sets table cells with no gap
LAB = 'style="text-transform:uppercase;font-size:.86em;letter-spacing:.04em;padding-top:2pt"'  # a small sub-head: race or Men/Women


def lab(text, key=""):
    return f'<div class="fact g" {LAB} data-t="{e_(key or text)}">{e_(text)}</div>'


def podium(names, key="", gray=False):
    """One rider per line: "1. Winner", then "2. ...", "3. ..."."""
    return "".join(f'<div class="fact g{" done" if gray else ""}" data-t="{e_(key + " " + n)}">{i}. {e_(n)}</div>'
                   for i, n in enumerate(names or [], 1))


# ---------- 1. Cyclocross ----------
rounds = CX.get("rounds") or []
cal = []
for r in rounds:
    d = dparse(r["date"])
    nt = f' <span class="note">({e_(r["note"])})</span>' if r.get("note") else ""
    cal.append(f'<div class="fact g{" done" if d < TODAY else ""}" data-t="{e_(r["place"])}"><span class="dt">{e_(wmd(d))}</span> {e_(r["place"])}{nt}</div>')
w = CX.get("worlds") or {}
if w:
    cal.append(f'<div class="fact g{" done" if dparse(w["end"]) < TODAY else ""}" data-t="worlds {e_(w["place"])}">'
               f'<span class="dt">{e_(span(w["start"], w["end"]))}</span> Worlds, {e_(w["place"])}</div>')
cal_blk = blk("World Cup, 2026-27", "".join(cal))

res = []
for r in rounds:
    if dparse(r["date"]) >= TODAY or not (r.get("men") or r.get("women")):
        continue
    k = r["place"]
    body = lab(f'{r["place"].split(",")[0]}, {md(dparse(r["date"]))}', k)
    for who in ("men", "women"):
        if r.get(who):
            body += f'<div class="fact g" data-t="{e_(k)}"><i>{who.title()}</i></div>' + podium(r[who], k)
    res.append(body)
res_blk = blk("World Cup podiums", "".join(res)) if res else ""

after = (CX.get("standings_after") or "").split(" (")[0]
sm = CX.get("standings_men") or []
st_blk = (table(f"Standings, men (after {after})", ["#", "Rider", "Pts"],
                [[r[0], PAD(e_(r[1])), PAD(r[2])] for r in sm], cls="rank") if sm else "")
sw = CX.get("standings_women") or []
if sw:
    st_blk += blk(f"Standings, women (after {after})",
                  "".join(f'<div class="fact g" data-t="{e_(r[1])}">{e_(r[0])}. {e_(r[1])}{(" " + e_(r[2])) if r[2] else ""}</div>' for r in sw))
cx_html = cal_blk + res_blk + st_blk

# ---------- 2. 2027 road calendar ----------
GT = {g["name"]: g for g in D.get("grand_tours_2027") or []}
W27 = D.get("worlds_2027") or {}
road = sorted(D.get("road_2027") or [], key=lambda x: (x["start"], x.get("who", "")))
by_month = {}
for it in road:
    by_month.setdefault(dparse(it["start"]).month, []).append(it)
MONTHS_FULL = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
months = []
for m in sorted(by_month):
    lines = []
    for it in by_month[m]:
        who = f' <span class="tv">({e_(it["who"])})</span>' if it.get("who") else ""
        lines.append(dated_line(it["start"], it.get("end"), e_(it["name"]), who + tent(it), it["name"] + " " + it.get("who", "")))
        g = GT.get(it["name"].split(",")[0]) if it.get("gt") else None
        subs = []
        if g:
            subs = [f'<div class="fact g" {SUB} data-t="{e_(g["name"] + " " + s)}">{e_(s)}</div>'
                    for s in ([g["route"]] if g.get("route") else []) + list(g.get("key") or [])]
        elif it["name"].startswith("World Championships") and W27:
            subs = [f'<div class="fact g" {SUB} data-t="worlds {e_(t)}">{e_(md(dparse(dd)))}: {e_(t)}</div>' for dd, t in W27.get("items") or []]
        lines += subs
    months.append(blk(MONTHS_FULL[m - 1], "".join(lines)))
road_html = "".join(months)

# ---------- 3. 2026 champions ----------
C = D.get("champions_2026") or {}
gtl = ""
for g in C.get("grand_tours") or []:
    gtl += lab(g["race"]) + podium(g.get("podium"), g["race"])
    gtl += "".join(f'<div class="fact g" data-t="{e_(g["race"] + " " + j)}">{e_(j)}</div>' for j in g.get("jerseys") or [])
mon = ""
for m in C.get("monuments") or []:
    mon += lab(m["race"])
    for who in ("men", "women"):
        if m.get(who):
            mon += f'<div class="fact g" data-t="{e_(m["race"])}"><i>{who.title()}</i></div>' + podium(m[who], m["race"])
WC = C.get("worlds") or {}
wl = "".join(lab(a) + podium(b, a) for a, b in WC.get("items") or [])
champ_html = blk("Grand Tours", gtl) + blk("Monuments", mon) + blk(f'Worlds, {WC.get("place", "")}', wl)

# ---------- 4. Rankings and TV ----------
R = D.get("rankings_2026") or {}
rk_html = (table("Men", ["#", "Rider", "Nat.", "Pts"], [[i, PAD(e_(n)), PAD(c), PAD(p)] for i, (n, c, p) in enumerate(R.get("men") or [], 1)], cls="rank")
           + table("Women", ["#", "Rider", "Nat.", "Pts"], [[i, PAD(e_(n)), PAD(c), PAD(p)] for i, (n, c, p) in enumerate(R.get("women") or [], 1)], cls="rank")
           + (blk("Top teams", "".join(f'<div class="fact g" data-t="{e_(b)}">{run_in(a)} {e_(b)}</div>' for a, b in R["teams"])) if R.get("teams") else ""))
tv_html = blk("U.S. TV", "".join(f'<div class="fact g" data-t="{e_(a + " " + b)}">{run_in(a)} {e_(b)}</div>' for a, b in D.get("tv") or []))

SECTIONS = [
    ("cx", "Cyclocross", cx_html),
    ("road", "2027 Road Calendar", road_html),
    ("champs", "2026 Champions", champ_html),
    ("rank", "Final 2026 UCI Rankings", rk_html + tv_html),
]

page(MYDIR, "The Cycling Agate", "The Agate Page · Pro cycling", SECTIONS,
     "Sources: UCI, race organizers, Cyclingnews, Cycling Weekly, NBC Sports, Warner Bros. Discovery, FloBikes.",
     filter_hint="Find a race, rider or place…", pdf="cycling-agate", tz=False)
