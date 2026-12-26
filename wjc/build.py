#!/usr/bin/env python3
"""The World Juniors Agate 2027: 2027 IIHF World Junior Championship, Edmonton and Red Deer.
Everything comes from data.json; nothing is fetched. Enter a final score in data.json (s1, s2 for t1, t2;
dec "OT" or "SO" when it went past regulation) and rebuild: results lines, the group tables, the relegation
game and quarterfinal pairings fill in from the scores. Semifinal teams (reseeded) are entered by hand
(t1/t2 on games 26-27); the medal games fill from the semifinal scores.
Run: AGATE_OFFLINE=1 python3 build.py   (AGATE_TODAY=YYYY-MM-DD to test another day)
"""
import os, sys, datetime as dt
MYDIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(MYDIR, "..", "agatekit"))
sys.dont_write_bytecode = True
from pro import *  # noqa  (brings in the kit's own HERE; this folder is MYDIR, passed explicitly below)

D = load_json(os.path.join(MYDIR, "data.json"))
EV = D["event"]
SHORT = D.get("short") or {}
GROUPS = D["groups"]
GAMES = D["games"]
SEED = {t: i for g in GROUPS.values() for i, t in enumerate(g["teams"])}


PAD = lambda x: f'<span style="padding-left:3pt">{x}</span>'  # the print sheet sets table cells with no gap


def sn(t):
    return SHORT.get(t, t)


def ct(date, mt):
    """Local Alberta time -> Central. Alberta Time (ABT) has been UTC-6 year-round since Nov. 1, 2026, so a
    start in Edmonton or Red Deer is the same clock time in Central (the field keeps its old name, "mt")."""
    h, m = map(int, mt.split(":"))
    w = dt.datetime.combine(dparse(date), dt.time(h, m))
    return "Noon" if (w.hour, w.minute) == (12, 0) else tstr(w)


def played(g):
    return g.get("s1") is not None and g.get("s2") is not None


def result(g, short=False):
    """Winner first, plain type: 'Sweden 4, Finland 2 (OT)'."""
    a, b, x, y = g["t1"], g["t2"], g["s1"], g["s2"]
    if y > x:
        a, b, x, y = b, a, y, x
    f = sn if short else (lambda t: t)
    dec = f' <span class="note">({e_(g["dec"])})</span>' if g.get("dec") else ""
    return f"{e_(f(a))} {x}, {e_(f(b))} {y}{dec}"


# ---------- standings, computed from the scores ----------
def table_for(gk):
    teams = GROUPS[gk]["teams"]
    T = {t: dict(gp=0, w=0, otw=0, otl=0, l=0, gf=0, ga=0, pts=0) for t in teams}
    gs = [g for g in GAMES if g["round"] == gk]
    for g in gs:
        if not played(g):
            continue
        ot = bool(g.get("dec"))
        for me, op, f, a in ((g["t1"], g["t2"], g["s1"], g["s2"]), (g["t2"], g["t1"], g["s2"], g["s1"])):
            r = T[me]
            r["gp"] += 1; r["gf"] += f; r["ga"] += a
            if f > a:
                r["otw" if ot else "w"] += 1; r["pts"] += 2 if ot else 3
            else:
                r["otl" if ot else "l"] += 1; r["pts"] += 1 if ot else 0

    def mini(tied):
        m = {t: [0, 0, 0] for t in tied}  # pts, gd, gf among the tied teams only
        for g in gs:
            if played(g) and g["t1"] in m and g["t2"] in m:
                ot = bool(g.get("dec"))
                for me, f, a in ((g["t1"], g["s1"], g["s2"]), (g["t2"], g["s2"], g["s1"])):
                    m[me][0] += (2 if ot else 3) if f > a else (1 if ot else 0)
                    m[me][1] += f - a; m[me][2] += f
        return m

    order = sorted(teams, key=lambda t: -T[t]["pts"])
    out, i = [], 0
    while i < len(order):
        j = i
        while j < len(order) and T[order[j]]["pts"] == T[order[i]]["pts"]:
            j += 1
        grp = order[i:j]
        if len(grp) > 1:
            m = mini(grp)
            grp.sort(key=lambda t: (-m[t][0], -m[t][1], -m[t][2], SEED[t]))
        out += grp
        i = j
    complete = all(played(g) for g in gs) and len(gs) == 10
    return out, T, complete


STAND = {k: table_for(k) for k in GROUPS}


def placed(code):
    """'A1' -> team name once Group A is complete, else None."""
    order, _, complete = STAND[code[0]]
    return order[int(code[1:]) - 1] if complete else None


# fill the playoff teams that can be worked out from the scores
for g in GAMES:
    if g["round"] == "REL" and not g.get("t1"):
        g["t1"], g["t2"] = placed("A5"), placed("B5")
    if g["round"] == "QF" and g.get("pair") and not g.get("t1"):
        a, b = g["pair"].split("-")
        g["t1"], g["t2"] = placed(a), placed(b)
by_n = {g["n"]: g for g in GAMES}


def winner(g):
    if not played(g):
        return None, None
    return (g["t1"], g["t2"]) if g["s1"] > g["s2"] else (g["t2"], g["t1"])


for n, pick in ((28, 1), (29, 0)):
    g = by_n.get(n)
    if g and not g.get("t1"):
        a, b = winner(by_n[26]), winner(by_n[27])
        g["t1"], g["t2"] = a[pick], b[pick]


# ---------- lines ----------
def game_ln(g, show_venue=True):
    d = dparse(g["date"])
    venue = f' <span class="note">{e_(g["venue"])}</span>' if show_venue else ""
    key = " ".join(x for x in (g.get("t1"), g.get("t2"), g.get("label"), g["venue"]) if x)
    if g.get("t1") and played(g):
        return f'<div class="fact g" data-t="{e_(key)}">{result(g)}{venue}</div>'
    if g.get("t1") and g.get("t2"):
        mt = f"{e_(sn(g['t1']))} vs. {e_(sn(g['t2']))}"
    else:
        lab = g.get("label") or ""
        pr = g.get("pair")
        mt = e_(lab) + (f" ({e_(pr[:2])} vs. {e_(pr[3:])})" if pr else "")
    nt = f' <span class="note">({e_(g["note"])})</span>' if g.get("note") and not g.get("t1") else ""
    past = d < TODAY
    return (f'<div class="ln g{" done" if past else ""}" data-t="{e_(key)}"><span>{mt}{venue}{nt}</span>'
            f'<span>{"TBA" if past else ct(g["date"], g["mt"])}</span></div>')


def by_date(games, **kw):
    out = []
    for d0 in sorted({g["date"] for g in games}):
        rows = [g for g in games if g["date"] == d0]
        rel = (dparse(d0) - TODAY).days
        lab = ("Today, " if rel == 0 else "Tomorrow, " if rel == 1 else "") + wmd(dparse(d0))
        out.append(blk(lab, "".join(game_ln(g, **kw) for g in rows)))
    return out


# ---------- 1. The tournament ----------
champ = winner(by_n[29])[0]
top = []
if champ:
    top.append(f'<div class="fact g" data-t="champion {e_(champ)}">Champion: {e_(champ)}. Final: {result(by_n[29])}.</div>')
top += [
    f'<div class="fact g" data-t="dates">{e_(span(EV["start"], EV["end"]))}, {e_(EV["hosts"])}.</div>',
    f'<div class="fact g" data-t="tv nhl network tsn">TV: {e_(EV["tv_us"])} (U.S.); {e_(EV["tv_can"])} (Canada).</div>',
    f'<div class="fact g" data-t="sweden 2026 final">{e_(D["defending"]["line"])}</div>',
]
grp_lines = "".join(
    f'<div class="fact g" data-t="group {k} {e_(" ".join(v["teams"]))}">Group {k} ({e_(v["venue"])}): {e_(", ".join(v["teams"]))}.</div>'
    for k, v in GROUPS.items())
fmt = "".join(f'<div class="fact g" data-t="format">{e_(x)}</div>' for x in EV["format"])
about_html = blk("2027 World Juniors", "".join(top)) + blk("Groups", grp_lines) + blk("Format", fmt)

# ---------- 2. Standings ----------
def st_rows(k):
    order, T, complete = STAND[k]
    rows = []
    for t in order:
        r = T[t]
        rows.append([e_(sn(t))] + [x for x in (r["gp"], r["w"], r["otw"], r["otl"], r["l"], f'{r["gf"]}-{r["ga"]}', r["pts"])])
    return rows, complete


st_html = ""
for k in GROUPS:
    rows, complete = st_rows(k)
    st_html += table(f"Group {k}" + (", final" if complete else ""), ["Team", "GP", "W", "OTW", "OTL", "L", "G", "Pts"], rows, cls="rank pro")

# ---------- 3. Schedule and results ----------
prelim = [g for g in GAMES if g["round"] in GROUPS]
sch_html = "".join(by_date(prelim, show_venue=False))

# ---------- 4. Medal round ----------
po = [g for g in GAMES if g["round"] not in GROUPS]
pairs = []
for p in ("A1-B4", "A2-B3", "B1-A4", "B2-A3"):
    a, b = p.split("-")
    na, nb = placed(a), placed(b)
    txt = f"{e_(na)} vs. {e_(nb)}" if na and nb else f"{a} vs. {b}"
    pairs.append(f'<div class="fact g" data-t="quarterfinal {p}">{txt}</div>')
po_html = "".join(by_date(po)) + blk("Quarterfinal pairings", "".join(pairs))

# ---------- 5. Exhibitions ----------
def ex_ln(x):
    d = dparse(x["date"])
    key = f'{x["t1"]} {x["t2"]} {x["place"]}'
    place = f' <span class="note">{e_(x["place"])}</span>'
    if played(x):
        return f'<div class="fact g done" data-t="{e_(key)}">{result(x, True)}{place}</div>'
    tm = "Result TBA" if d < TODAY else ct(x["date"], x["mt"])
    return f'<div class="ln g" data-t="{e_(key)}"><span>{e_(sn(x["t1"]))} vs. {e_(sn(x["t2"]))}{place}</span><span>{tm}</span></div>'


EXS = sorted(D.get("exhibitions") or [], key=lambda x: (x["date"], x["mt"]))
ex_html = "".join(blk(wmd(dparse(d0)), "".join(ex_ln(x) for x in EXS if x["date"] == d0))
                  for d0 in sorted({x["date"] for x in EXS}))

# ---------- 6. Rosters: one player a line ----------
def roster_lines(rows, can=False):
    out = []
    for r in rows:
        num, nm, cl, rt = (r if can else ("", *r))
        lead = f"{e_(num)} " if num else ""
        out.append(f'<div class="fact g" data-t="{e_(nm + " " + cl)}">{lead}{e_(nm)}, {e_(cl)} <span class="tv">({e_(rt)})</span></div>')
    return "".join(out)


CA, US = D["canada"], D["usa"]
POS = (("G", "Goalies"), ("D", "Defense"), ("F", "Forwards"))
us_tag = f' ({US["tag"]})' if US.get("tag") else ""
ros_html = "".join(blk(f"U.S.{us_tag}: {lab}", roster_lines(US[p])) for p, lab in POS)
ros_html += "".join(blk(f"Canada: {lab}", roster_lines(CA[p], True)) for p, lab in POS)

# ---------- 7. Medalists: a clean table, one year a line ----------
med_rows = "".join(
    f'<tr class="g" data-t="{y} {e_(g + " " + s_ + " " + b)}"><td>{y}</td><td>{e_(sn(g))}</td><td>{e_(sn(s_))}</td><td>{e_(sn(b))}</td></tr>'
    for y, g, s_, b in D.get("medalists") or [])
med_html = f'<div class="blk med"><table class="st"><tr><th>Year</th><th>Gold</th><th>Silver</th><th>Bronze</th></tr>{med_rows}</table></div>'

SECTIONS = [
    ("standings", "Group Standings", st_html),
    ("schedule", "Preliminary Round", sch_html),
    ("medal", "Relegation and Medal Round", po_html),
    ("event", "The Tournament", about_html),
    ("rosters", "Rosters", ros_html),
    ("history", "Recent Medalists", med_html),
]
TITLE, KICK = "The World Juniors Agate", "The Agate Page · IIHF World Junior Championship"
MED_CSS = (".med table.st td,.med table.st th{text-align:left!important;padding-right:4pt}"
           ".rank table.st td,.rank table.st th{padding-left:2.6pt}")
PRINT_CSS = ".blk:not(.flow){break-inside:avoid}.rank table.st{font-size:.88em}"
FITS = [(10.4, 5), (9.8, 5), (9.4, 5), (9.4, 6), (9.2, 6), (9.0, 6), (8.8, 6), (8.6, 6), (8.0, 6), (7.6, 6), (7.2, 7)]

page(MYDIR, TITLE, KICK, SECTIONS, f"Checked {wmd(dparse(D.get('as_of')))}." if D.get("as_of") else "",
     filter_hint="Find a team or player…", extra_css=MED_CSS)

# web page: drop the kit's "All times Central" dateline item (Nick's clutter rule)
ix = os.path.join(MYDIR, "index.html")
_h = open(ix).read().replace("<span>All times Central</span>", "", 1)
open(ix, "w").write(_h)


# ---------- One-page print PDF (kit print look, no "All times Central" line) ----------
def make_pdf(slug):
    import re
    import pdf as pdfmod
    from weasyprint import HTML
    now = dt.datetime.now(CT)
    stamp = f"{now:%A}, {now:%B} {now.day}, {now.year} · updated {now:%-I:%M %p} CT"
    body = "".join(f'<h2 class="sec">{e_(t)}</h2>{h}' for _, t, h in SECTIONS)
    foot = e_(f"{TITLE.upper()} · nicholasncarr.com/wjc/")
    doc = None
    for fs, nc in FITS:
        h = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{e_(TITLE)}</title><style>{pdfmod.css(fs, nc, foot)}{MED_CSS}{PRINT_CSS}</style></head><body>
<div class="mast"><div class="top"><span>{e_(KICK)}</span></div><h1>{e_(TITLE)}</h1>
<div class="dl">{e_(stamp)}</div></div><div class="cols">{body}</div></body></html>"""
        doc = HTML(string=h, base_url=pdfmod.HERE + "/").render()
        if len(doc.pages) == 1:
            break
    doc.write_pdf(os.path.join(MYDIR, slug + ".pdf"))
    print(f"  PDF {slug}.pdf: {len(doc.pages)} page(s) at {fs}pt, {nc} columns")


make_pdf("wjc-agate")
