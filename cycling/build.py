#!/usr/bin/env python3
"""The Cycling Agate (nicholasncarr.com/cycling/): cyclocross now (World Cup results, standings, next up, Worlds in Ostend),
the 2027 road calendar by month, the 2026 champions, the final 2026 UCI rankings and a U.S. TV guide.
Everything comes from data.json; nothing is fetched. Past races are set in gray and carry their winners;
"Next up" and its day count are worked out from the build date, so a rebuild keeps the page current.
Rebuilt hourly by site.yml. Facts researched Dec. 17, 2026 (sources in the footer).
Run: python3 cycling/build.py   (AGATE_TODAY=YYYY-MM-DD to test another day)
"""
import os, sys
MYDIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(MYDIR, "..", "agatekit"))
from pro import *  # noqa  (this brings in the kit's own HERE, so this folder is MYDIR)

D = load_json(os.path.join(MYDIR, "data.json"))
CX = D.get("cx") or {}


SUB = 'style="padding-left:1.4em"'  # an indented follow-on line (results under a round, key stages under a tour)
PAD = lambda x: f'<span style="padding-left:3pt">{x}</span>'  # the print sheet sets table cells with no gap


def until(d):
    n = (d - TODAY).days
    return "today" if n == 0 else "tomorrow" if n == 1 else f"in {n} days"


def first_last(line):
    """Winner of a results line: the text before the first semicolon."""
    return (line or "").split(";")[0].strip()


# ---------- 1. Cyclocross now ----------
rounds = CX.get("rounds") or []
done = [r for r in rounds if dparse(r["date"]) < TODAY]
ahead = [r for r in rounds if dparse(r["date"]) >= TODAY]

nxt = []
if ahead:
    d0 = dparse(ahead[0]["date"])
    wk = [r for r in ahead if (dparse(r["date"]) - d0).days <= 2]  # a weekend double counts as one "next up"
    for r in wk:
        d = dparse(r["date"])
        nxt.append(f'<div class="fact g" data-t="{e_(r["place"])}"><span class="dt">{e_(wmd(d))}</span> World Cup, {e_(r["place"])} <span class="note">({until(d)})</span></div>')
w = CX.get("worlds") or {}
if w and dparse(w["end"]) >= TODAY:
    a = dparse(w["start"])
    nxt.append(f'<div class="fact g" data-t="worlds {e_(w["place"])}"><span class="dt">{e_(span(w["start"], w["end"]))}</span> Worlds, {e_(w["place"])} <span class="note">({until(a)})</span></div>')
nxt_blk = blk("Next up", "".join(nxt) + '<div class="note">Start times TBA.</div>') if nxt else ""

cal = []
for i, r in enumerate(rounds, 1):
    d = dparse(r["date"])
    past = d < TODAY
    nt = f' <span class="note">({e_(r["note"])})</span>' if r.get("note") else ""
    res = ""
    if past and (r.get("men") or r.get("women")):
        res = (f'<div class="fact g done" {SUB} data-t="{e_(r["place"] + " " + r.get("men", "") + " " + r.get("women", ""))}">'
               f'Men: {e_(r.get("men") or "TBA")}. Women: {e_(r.get("women") or "TBA")}.</div>')
    cal.append(f'<div class="fact g{" done" if past else ""}" data-t="{e_(r["place"])}"><span class="dt">{e_(wmd(d))}</span> '
               f'<span class="seed">{i}</span>{e_(r["place"])}{nt}</div>' + res)
cal_blk = blk(f"World Cup, 2026-27 ({len(done)} of {len(rounds)} done)", "".join(cal))

sm = CX.get("standings_men") or []
st_blk = (table(f"World Cup men, after {CX.get('standings_after', '')}", ["#", "Rider", "Pts"], [[r[0], PAD(e_(r[1])), PAD(r[2])] for r in sm], cls="rank")
          if sm else "")
if CX.get("standings_women_note"):
    st_blk += blk("World Cup women", f'<div class="fact g" data-t="world cup women">{e_(CX["standings_women_note"])}</div>')

cx_extra = []
if w:
    cx_extra.append(f'<div class="fact g" data-t="worlds ostend"><span class="dt">{e_(span(w["start"], w["end"]))}</span> '
                    f'World Championships, {e_(w["place"])}{". <span class=note>" + e_(w["note"]) + "</span>" if w.get("note") else ""}</div>')
if CX.get("tv"):
    cx_extra.append(f'<div class="fact g" data-t="tv streaming flobikes hbo max">U.S. streaming: {e_(CX["tv"])}</div>')
cx_html = nxt_blk + cal_blk + st_blk + (blk("Worlds and streaming", "".join(cx_extra)) if cx_extra else "")

# ---------- 2. 2027 road calendar ----------
road = sorted(D.get("road_2027") or [], key=lambda x: (x["start"], x.get("who", "")))
by_month = {}
for it in road:
    by_month.setdefault(dparse(it["start"]).month, []).append(it)
months = []
MONTHS_FULL = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
for m in sorted(by_month):
    lines = []
    for it in by_month[m]:
        who = f' <span class="tv">({e_(it["who"])})</span>' if it.get("who") else ""
        mark = "*" if it.get("monument") else ""
        lines.append(dated_line(it["start"], it.get("end"), e_(it["name"]) + mark, who + tent(it), it["name"] + " " + it.get("who", "")))
    months.append(blk(MONTHS_FULL[m - 1], "".join(lines)))
road_key = blk("Key", '<div class="note">M, men; W, women. *Monument.</div>')

gts = []
for g in D.get("grand_tours_2027") or []:
    head = f'<div class="fact g" data-t="{e_(g["name"])}"><span class="dt">{e_(span(g["start"], g["end"]))}</span> {e_(g["name"])}{tent(g)}. {e_(g["route"])}.</div>'
    keys = "".join(f'<div class="fact g" {SUB} data-t="{e_(g["name"] + " " + k)}">{e_(k)}</div>' for k in g.get("key") or [])
    gts.append(head + keys)
gt_blk = blk("Grand Tours, 2027", "".join(gts))
W27 = D.get("worlds_2027") or {}
w27_blk = ""
if W27:
    rows = "".join(f'<div class="fact g" data-t="worlds {e_(t)}"><span class="dt">{e_(wmd(dparse(d)))}</span> {e_(t)}</div>' for d, t in W27.get("items") or [])
    w27_blk = blk(f'Worlds, {span(W27["start"], W27["end"])}', f'<div class="fact g" data-t="worlds haute-savoie">{e_(W27["name"])}. <span class="note">{e_(W27.get("note", ""))}.</span></div>' + rows)
road_html = "".join(months) + road_key + gt_blk + w27_blk

# ---------- 3. 2026 champions ----------
C = D.get("champions_2026") or {}
gtl = []
for g in C.get("grand_tours") or []:
    extra = " ".join(x for x in (g.get("jerseys"), g.get("note")) if x)
    gtl.append(f'<div class="fact g" data-t="{e_(g["race"] + " " + g["line"])}">{run_in(g["race"])} {e_(g["line"])}.'
               f'{" <span class=note>" + e_(extra) + "</span>" if extra else ""}</div>')
mon = []
for m in C.get("monuments") or []:
    wtxt = f' Women: {e_(m["women"])}.' if m.get("women") else ""
    nt = f' <span class="note">{e_(m["note"])}.</span>' if m.get("note") else ""
    mon.append(f'<div class="fact g" data-t="{e_(m["race"] + " " + m["men"] + " " + m.get("women", ""))}">{run_in(m["race"])} Men: {e_(m["men"])}.{wtxt}{nt}</div>')
WC = C.get("worlds") or {}
wl = "".join(f'<div class="fact g" data-t="worlds {e_(a + " " + b)}">{run_in(a)} {e_(b)}.{" <span class=note>" + e_(n) + ".</span>" if n else ""}</div>'
             for a, b, n in WC.get("items") or [])
champ_html = blk("Grand Tours", "".join(gtl)) + blk("Monuments", "".join(mon)) + blk(f'World Championships, {WC.get("place", "")}', wl)

# ---------- 4. Rankings ----------
R = D.get("rankings_2026") or {}
rk_html = (table("Men", ["#", "Rider", "Nat.", "Pts"], [[i, PAD(e_(n)), PAD(c), PAD(p)] for i, (n, c, p) in enumerate(R.get("men") or [], 1)], cls="rank")
           + table("Women", ["#", "Rider", "Nat.", "Pts"], [[i, PAD(e_(n)), PAD(c), PAD(p)] for i, (n, c, p) in enumerate(R.get("women") or [], 1)], cls="rank")
           + (blk("Teams", f'<div class="fact g" data-t="teams">{e_(R["teams"])}</div>') if R.get("teams") else ""))

# ---------- 5. U.S. TV ----------
tv_html = blk("Who carries what", "".join(f'<div class="fact g" data-t="{e_(a + " " + b)}">{run_in(a)} {e_(b)}.</div>' for a, b in D.get("tv") or []))

SECTIONS = [
    ("cx", "Cyclocross Now", cx_html),
    ("road", "2027 Road Calendar", road_html),
    ("champs", "2026 Champions", champ_html),
    ("rank", "Final 2026 UCI Rankings", rk_html),
    ("tv", "U.S. TV Guide", tv_html),
]

page(MYDIR, "The Cycling Agate", "The Agate Page · Pro cycling", SECTIONS,
     "<b>Sources.</b> UCI Cyclo-cross World Cup site and results; UCI 2027 calendar and Worlds releases; Tour de France, Giro and Vuelta routes; "
     "final 2026 UCI rankings (Oct. 2026); Cyclingnews, Cycling Weekly and race sites for results; NBC Sports, Warner Bros. Discovery and FloBikes for TV. "
     f"Checked as of {D.get('as_of', '')}. Dates are race days in local time; start times are not yet set. Past races are in gray with their winners. "
     "Small numbers in the World Cup list are round numbers.",
     lede=("Cyclocross is in the thick of its Belgian holiday block, with Worlds in Ostend at the end of January. Then the road: "
           if dparse(w.get("end")) and TODAY <= dparse(w["end"]) else "The cyclocross season and then the road: ")
          + "every major 2027 race by month, the Grand Tours, Worlds in Haute-Savoie, and how 2026 ended.",
     filter_hint="Find a race, rider or place…", pdf="cycling-agate")
