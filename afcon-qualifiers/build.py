#!/usr/bin/env python3
"""The AFCON Qualifying Agate: qualifying for the 2027 Africa Cup of Nations (Kenya, Tanzania, Uganda).
Everything comes from data.json; nothing is fetched. Each match in "matches" has home, away, hs, as (scores),
date and time (Central, "YYYY-MM-DD" and "HH:MM"; null = TBA). Enter a score and rebuild: the results lines,
all 12 tables (P W D L GF GA GD Pts) and the qualified/eliminated lists follow from the scores.
"qualified" in data.json holds teams CAF has declared qualified (kept even if the points math alone can't show it).
Run: AGATE_OFFLINE=1 python3 build.py   (AGATE_TODAY=YYYY-MM-DD to test another day)
"""
import os, sys, itertools, datetime as dt
MYDIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(MYDIR, "..", "agatekit"))
sys.dont_write_bytecode = True  # keep _kit/ free of new files
from pro import *  # noqa  (brings in the kit's own HERE; this folder is MYDIR, passed explicitly below)

D = load_json(os.path.join(MYDIR, "data.json"))
FIN = D["finals"]
GROUPS = D["groups"]
MATCHES = D["matches"]
SHORT = {"Central African Republic": "Cent. Afr. Rep.", "Equatorial Guinea": "Equat. Guinea"}
HOSTS = [g["host"] for g in GROUPS.values() if g.get("host")]


def played(m):
    return m.get("hs") is not None and m.get("as") is not None


def sn(t):
    return SHORT.get(t, t)


def when(m):
    if not m.get("date"):
        return "TBA"
    d = dparse(m["date"])
    if not m.get("time"):
        return "" if HDR_DATE.get(m["md"]) == m["date"] else wmd(d)
    h, mi = map(int, m["time"].split(":"))
    w = dt.datetime.combine(d, dt.time(h, mi))
    return f"{wmd(d)}, " + ("Noon" if (h, mi) == (12, 0) else tstr(w))


def result(m, short=False):
    """Winner first, plain type; a draw keeps the home side first."""
    a, b, x, y = m["home"], m["away"], m["hs"], m["as"]
    if y > x:
        a, b, x, y = b, a, y, x
    f = sn if short else (lambda t: t)
    return f"{e_(f(a))} {x}, {e_(f(b))} {y}"


# ---------- standings, computed from the scores ----------
def tally(gk, ms):
    T = {t: dict(p=0, w=0, d=0, l=0, gf=0, ga=0, pts=0) for t in GROUPS[gk]["teams"]}
    for m in ms:
        if not played(m):
            continue
        for me, f, a in ((m["home"], m["hs"], m["as"]), (m["away"], m["as"], m["hs"])):
            r = T[me]
            r["p"] += 1; r["gf"] += f; r["ga"] += a
            if f > a:
                r["w"] += 1; r["pts"] += 3
            elif f == a:
                r["d"] += 1; r["pts"] += 1
            else:
                r["l"] += 1
    return T


def order_of(gk):
    """CAF order: points; then among tied teams head-to-head points, goal difference, goals, away goals;
    then overall goal difference and goals; then the draw order (seeding) as a stand-in for lots."""
    teams = GROUPS[gk]["teams"]
    ms = [m for m in MATCHES if m["group"] == gk]
    T = tally(gk, ms)
    seed = {t: i for i, t in enumerate(teams)}

    def h2h(tied):
        h = {t: [0, 0, 0, 0] for t in tied}
        for m in ms:
            if played(m) and m["home"] in h and m["away"] in h:
                for me, f, a, away in ((m["home"], m["hs"], m["as"], 0), (m["away"], m["as"], m["hs"], 1)):
                    h[me][0] += 3 if f > a else 1 if f == a else 0
                    h[me][1] += f - a; h[me][2] += f; h[me][3] += f * away
        return h

    out, srt = [], sorted(teams, key=lambda t: -T[t]["pts"])
    for _, grp in itertools.groupby(srt, key=lambda t: T[t]["pts"]):
        grp = list(grp)
        if len(grp) > 1:
            h = h2h(grp)
            grp.sort(key=lambda t: (-h[t][0], -h[t][1], -h[t][2], -h[t][3],
                                    -(T[t]["gf"] - T[t]["ga"]), -T[t]["gf"], seed[t]))
        out += grp
    return out, T, ms


STAND = {k: order_of(k) for k in GROUPS}


# ---------- who is in, who is out (points math over every win/draw/loss still possible) ----------
def status(gk):
    order, T, ms = STAND[gk]
    host = GROUPS[gk].get("host")
    spots = 1 if host else 2
    field = [t for t in order if t != host]
    left = [m for m in ms if not played(m)]
    if not left:
        return set(field[:spots]), set(field[spots:])
    clinched, out = set(field), set(field)
    for outcome in itertools.product((3, 1, 0), repeat=len(left)):
        pts = {t: T[t]["pts"] for t in field}
        for m, r in zip(left, outcome):
            if m["home"] in pts:
                pts[m["home"]] += r
            if m["away"] in pts:
                pts[m["away"]] += {3: 0, 1: 1, 0: 3}[r]
        for t in field:
            if sum(pts[o] >= pts[t] for o in field if o != t) >= spots:
                clinched.discard(t)  # a tie counts against: not yet safe
            if sum(pts[o] > pts[t] for o in field if o != t) < spots:
                out.discard(t)       # still has a way in (a tie counts for it)
    return clinched, out


QUAL, ELIM = [], []
for k in GROUPS:
    c, o = status(k)
    order = STAND[k][0]
    QUAL += [t for t in order if t in c or t in (D.get("qualified") or [])]
    ELIM += [t for t in order if t in o]
missing = set(D.get("qualified") or []) - set(QUAL)
if missing:
    print("  note: CAF-qualified teams not in any group:", missing)

# ---------- 1. The tournament ----------
fin = [
    f'<div class="fact g" data-t="finals dates hosts">{e_(span(FIN["start"], FIN["end"]))}, {e_(FIN["hosts"])}.</div>',
    f'<div class="fact g" data-t="format">{FIN["teams"]} teams. Top two in each group qualify; in Groups D, H and L, '
    f'the top team other than the host.</div>',
    f'<div class="fact g" data-t="matchdays 5 6 march">Matchdays 5 and 6: {e_(D["window"])}.</div>',
]
if D.get("tv_us"):
    fin.append(f'<div class="fact g" data-t="tv">TV: {e_(D["tv_us"])}.</div>')
one = lambda ts, tag="": "".join(f'<div class="fact g" data-t="{e_(t)} {tag}">{e_(t)}</div>' for t in ts)
q_html = one([f"{h} (host)" for h in HOSTS], "qualified") + one(QUAL, "qualified")
elim = ELIM + list(D.get("prelim_out") or [])
about_html = blk(FIN["name"], "".join(fin)) + blk(f"Qualified ({len(HOSTS) + len(QUAL)})", q_html)
if elim:
    about_html += blk("Eliminated", one(elim, "eliminated"))


# ---------- 2. Standings ----------
def st_table(k):
    order, T, ms = STAND[k]
    host = GROUPS[k].get("host")
    rows = []
    for t in order:
        r = T[t]
        nm = e_(sn(t)) + (" (host)" if t == host else "")
        gd = r["gf"] - r["ga"]
        rows.append([nm, r["p"], r["w"], r["d"], r["l"], r["gf"], r["ga"], f"+{gd}" if gd > 0 else gd, r["pts"]])
    return table(f"Group {k}", ["Team", "P", "W", "D", "L", "GF", "GA", "GD", "Pts"], rows, cls="rank pro")


st_html = "".join(st_table(k) for k in GROUPS)


# ---------- 3. Remaining matches, by matchday ----------
def fx_line(m):
    key = f'{m["home"]} {m["away"]} group {m["group"]}'
    return (f'<div class="ln g fx" data-t="{e_(key)}"><span><var class="grp">{e_(m["group"])}</var>'
            f'{e_(sn(m["home"]))} vs. {e_(sn(m["away"]))}</span><span>{when(m)}</span></div>')


left = [m for m in MATCHES if not played(m)]
HDR_DATE = {}
for _n in {m["md"] for m in left}:
    _ds = [m["date"] for m in left if m["md"] == _n and m.get("date")]
    if _ds and len(set(_ds)) == 1:
        HDR_DATE[_n] = _ds[0]
fx_html = ""
for mdn in sorted({m["md"] for m in left}):
    ms = sorted((m for m in left if m["md"] == mdn), key=lambda m: (m.get("date") or "9", m.get("time") or "99", m["group"]))
    _h = f"Matchday {mdn}" + (f" · {wmd(dparse(HDR_DATE[mdn]))}" if mdn in HDR_DATE else "")
    fx_html += blk(_h, "".join(fx_line(m) for m in ms))


# ---------- 4. Results, by group ----------
def res_line(m):
    key = f'{m["home"]} {m["away"]} group {m["group"]}'
    return f'<div class="fact g" data-t="{e_(key)}"><span class="dt">{e_(md(dparse(m["date"])))}</span>{result(m)}</div>'


res_html = ""
for k in GROUPS:
    ms = sorted((m for m in MATCHES if m["group"] == k and played(m)), key=lambda m: (m["date"], m["time"] or ""))
    if ms:
        res_html += blk(f"Group {k}", "".join(res_line(m) for m in ms))

SECTIONS = [
    ("finals", "The Finals", about_html),
    ("standings", "Group Standings", st_html),
    ("remaining", "Remaining Matches", fx_html),
    ("results", "Results", res_html),
]
TITLE, KICK = "The AFCON Qualifying Agate", "The Agate Page · Africa Cup of Nations qualifying"
EXTRA_CSS = (".rank table.st td,.rank table.st th{padding-left:2.6pt}"
             ".grp{display:inline-block;width:1.3em;font-style:normal;text-indent:0}"
             ".fx>span:first-child{padding-left:1.3em;text-indent:-1.3em}")
PRINT_CSS = ".blk:not(.flow){break-inside:avoid}.rank table.st{font-size:.92em}"

page(MYDIR, TITLE, KICK, SECTIONS, f"Checked {wmd(dparse(D.get('as_of')))}." if D.get("as_of") else "",
     filter_hint="Find a team…", extra_css=EXTRA_CSS)

# web page: drop the kit's "All times Central" dateline item (Nick's clutter rule)
ix = os.path.join(MYDIR, "index.html")
_h = open(ix).read().replace("<span>All times Central</span>", "", 1)
open(ix, "w").write(_h)


# ---------- One-page print PDF (kit print look, no "All times Central" line) ----------
FITS = [(9.6, 5), (9.2, 5), (8.8, 5), (8.6, 6), (8.2, 6), (8.0, 6), (7.6, 6), (7.2, 7), (6.9, 7), (6.6, 7)]


def make_pdf(slug, sections):
    import pdf as pdfmod
    from weasyprint import HTML
    now = dt.datetime.now(CT)
    stamp = f"{now:%A}, {now:%B} {now.day}, {now.year} · updated {now:%-I:%M %p} CT"
    body = "".join(f'<h2 class="sec">{e_(t)}</h2>{h}' for _, t, h in sections)
    foot = e_(f"{TITLE.upper()} · nicholasncarr.com/afcon-qualifiers/")
    doc, used = None, None
    for fs, nc in FITS:
        h = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{e_(TITLE)}</title><style>{pdfmod.css(fs, nc, foot)}{EXTRA_CSS}{PRINT_CSS}</style></head><body>
<div class="mast"><div class="top"><span>{e_(KICK)}</span></div><h1>{e_(TITLE)}</h1>
<div class="dl">{e_(stamp)}</div></div><div class="cols">{body}</div></body></html>"""
        doc = HTML(string=h, base_url=pdfmod.HERE + "/").render()
        used = (fs, nc)
        if len(doc.pages) == 1:
            break
    doc.write_pdf(os.path.join(MYDIR, slug + ".pdf"))
    print(f"  PDF {slug}.pdf: {len(doc.pages)} page(s) at {used[0]}pt, {used[1]} columns")
    return len(doc.pages), used


# All 96 results with the 12 tables only fit at about 7 pt in seven columns, where the tables are clipped,
# so the print page carries the finals facts, standings and remaining matches; results stay on the web page.
make_pdf("afcon-qualifiers-agate", SECTIONS[:3])
print("qualified:", HOSTS + QUAL)
print("eliminated:", ELIM)
