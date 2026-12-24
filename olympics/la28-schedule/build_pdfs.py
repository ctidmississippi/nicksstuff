#!/usr/bin/env python3
"""LA28 agate PDFs: one letter-landscape page per day (July 10-30) plus the sport-by-day grid.
Reads data.csv (Central Time). Output in pdf/. Run: python3 build_pdfs.py"""
import csv, html, os, datetime as dt, collections
from weasyprint import HTML
E = html.escape
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "pdf"); os.makedirs(OUT, exist_ok=True)
rows = [r for r in csv.DictReader(open(os.path.join(HERE, "data.csv"), newline="")) if r["event"] != "Reserve Day"]
for r in rows: r["g"] = int(r["gold_medals"] or 0)
OPEN = dt.date(2028, 7, 14)

def dlong(s):
    d = dt.date.fromisoformat(s); return f"{d.strftime('%A')}, {d.strftime('%B')} {d.day}"
def dap(s):  # AP style: Sat., July 29
    d = dt.date.fromisoformat(s); a = {"Monday":"Mon.","Tuesday":"Tue.","Wednesday":"Wed.","Thursday":"Thu.","Friday":"Fri.","Saturday":"Sat.","Sunday":"Sun."}
    return f"{a[d.strftime('%A')]}, July {d.day}"
def ap(hm):
    h, m = map(int, hm.split(":"))
    if h == 12 and m == 0: return "Noon"
    if h % 24 == 0 and m == 0: return "Midnight"
    return f"{h % 12 or 12}{'' if m == 0 else ':%02d' % m} {'a.m.' if h % 24 < 12 else 'p.m.'}"

CSS = """
@font-face{font-family:"RC";src:url(fonts/RobotoCondensed-400.woff2);font-weight:100 900}
@font-face{font-family:"WSJ";src:url(fonts/OldStandardTT-700.woff2);font-weight:700}
@font-face{font-family:"LF";src:url(fonts/LibreFranklin-400.woff2);font-weight:100 900}
@page{size:letter landscape;margin:0.32in 0.32in 0.38in;@bottom-center{content:"LA28 OLYMPIC AGATE";font:700 6pt "LF";letter-spacing:.1em;color:#6e6c67}}
body{margin:0;color:#161616;font-family:"RC";font-size:%(fs)spt;line-height:%(lh)s}
.mast{text-align:center;border-bottom:3px double #161616;padding-bottom:3pt}
h1{font-family:"WSJ";font-weight:700;font-size:30pt;line-height:1;margin:2pt 0 2pt;letter-spacing:-.01em}
.dl{font:800 7.5pt "LF";letter-spacing:.12em;text-transform:uppercase;border-top:1px solid #161616;padding-top:3pt;display:flex;justify-content:space-between}
.dl span{font-weight:400}
.cols{column-count:%(nc)s;column-gap:8pt;column-rule:0.5pt solid #b9b5ab;margin-top:5pt}
h3.tm{font-family:"RC";font-weight:700;font-size:%(fs)spt;margin:2pt 0 0.5pt;border-bottom:0.5pt solid #161616;break-after:avoid}
p{margin:0;padding:0.3pt 0 0.3pt 4.5em;text-indent:-4.5em;border-bottom:0.4pt dotted #b9b5ab;break-inside:avoid}
.t{display:inline-block;width:4.5em;text-indent:0;font-variant-numeric:tabular-nums}
.sp{font-weight:700;font-size:.87em;letter-spacing:.03em;text-transform:uppercase}
.v{font-style:italic;color:#363533}
.gm{font-style:italic}
p.fin{font-weight:700}
p.fin .v{color:#161616}
"""

def day_page(date, fs, lh, nc):
    rs = [r for r in rows if r["date"] == date]
    groups = collections.OrderedDict()
    for r in sorted(rs, key=lambda r: (r["sport"] != "Ceremonies", r["sport"], r["start"], r["session"])):
        groups.setdefault(r["sport"], []).append(r)
    body = []
    for sport, items in groups.items():
        body.append(f'<h3 class="tm">{E(sport)}</h3>')
        prev = None
        for r in items:
            t = ap(r["start"]) if r["start"] != prev else ""; prev = r["start"]
            g = f' <span class="gm">({r["g"]} gold{"s" if r["g"] > 1 else ""})</span>' if r["g"] else ""
            ven = f', <span class="v">{E(r["venue"])}</span>' if r["venue"] else ""
            cls = ' class="fin"' if r["g"] else ""
            body.append(f'<p{cls}><span class="t">{t}</span>{E(r["event"])}{ven}{g}</p>')
    n = len(rs); golds = sum(r["g"] for r in rs); day = (dt.date.fromisoformat(date) - OPEN).days
    right = f'{n} sessions' + (f' <span>|</span> {golds} gold-medal events' if golds else "")
    left = f'Day {day}' if day >= 1 else ('Opening Ceremony day' if day == 0 else 'Before the Opening Ceremony')
    doc = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>LA28 Olympic Agate, {E(dlong(date))}</title><style>{CSS % dict(fs=fs, lh=lh, nc=nc)}</style></head><body>
<div class="mast"><h1>LA28 Olympic Agate</h1><div class="dl"><span>{E(left)}</span>{E(dlong(date))}<span>{right}</span></div></div>
<div class="cols">{''.join(body)}</div></body></html>"""
    return doc

def grid_page():
    days = sorted(set(r["date"] for r in rows))
    by = collections.defaultdict(lambda: [0, 0]); tot = collections.Counter()
    for r in rows: by[(r["sport"], r["date"])][0] += 1; by[(r["sport"], r["date"])][1] += r["g"]; tot[r["sport"]] += r["g"]
    sports = sorted(set(r["sport"] for r in rows), key=lambda s: (s != "Ceremonies", s))
    head = "".join(f'<th>{dt.date.fromisoformat(d).strftime("%a")[:2]}<br><b>{int(d[8:])}</b></th>' for d in days)
    body = []
    for s in sports:
        cells = []
        for d in days:
            n, g = by.get((s, d), (0, 0))
            cells.append(f'<td><span class="g">{g}</span></td>' if g else ('<td><span class="o"></span></td>' if n else "<td></td>"))
        body.append(f'<tr><th class="s">{E(s)}</th>{"".join(cells)}<td class="t">{tot[s] or ""}</td></tr>')
    dg = [sum(by[(s, d)][1] for s in sports if (s, d) in by) for d in days]
    dn = [sum(1 for r in rows if r["date"] == d) for d in days]
    body.append('<tr class="f"><th class="s">Gold-medal events</th>' + "".join(f"<td>{x or ''}</td>" for x in dg) + f'<td class="t">{sum(dg)}</td></tr>')
    body.append('<tr class="f2"><th class="s">Sessions</th>' + "".join(f"<td>{x}</td>" for x in dn) + f'<td class="t">{sum(dn)}</td></tr>')
    css = CSS % dict(fs=7, lh=1.1, nc=1) + """
table{width:100%;border-collapse:collapse;margin-top:5pt;font-variant-numeric:tabular-nums}
th,td{padding:0;text-align:center;font-weight:400;height:8.6pt}
thead th{font-size:6.5pt;color:#555;line-height:1.05;border-bottom:1pt solid #161616;padding-bottom:1.5pt}
thead th b{color:#161616;font-size:7.5pt}
th.s{text-align:left;white-space:nowrap;padding-right:6pt;width:1%}
tbody tr{border-bottom:0.4pt solid #cfcbc1}
td.t{text-align:right;padding-left:5pt;width:1%}
.g{display:inline-block;min-width:8.5pt;line-height:8pt;background:#161616;color:#fff;font-weight:700;font-size:6.3pt;border-radius:1pt}
.o{display:inline-block;width:3.6pt;height:3.6pt;border:0.8pt solid #161616;border-radius:50%}
tr.f td,tr.f th{border-top:1pt solid #161616;font-weight:700}
tr.f2 td,tr.f2 th{color:#555}
"""
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>LA28 Olympic Agate, competition schedule</title><style>{css}</style></head><body>
<div class="mast"><h1>LA28 Olympic Agate</h1><div class="dl"><span>Competition schedule</span>July 10 to 30, 2028<span>{sum(dn)} sessions <span>|</span> {sum(dg)} gold-medal events</span></div></div>
<table><thead><tr><th class="s"></th>{head}<th class="t">Golds</th></tr></thead><tbody>{''.join(body)}</tbody></table></body></html>"""

def write(doc, name):
    hp = os.path.join(HERE, name + ".html"); open(hp, "w").write(doc)
    d = HTML(hp, base_url=HERE).render(); d.write_pdf(os.path.join(OUT, name + ".pdf")); os.remove(hp)
    return len(d.pages)

from golds import pick, name

def gold_page(fs, lh, nc, lo, hi):
    days = sorted(set(r["date"] for r in rows if r["g"] and lo <= r["date"] <= hi))
    body = []; total = 0
    for d in days:
        rs = sorted([r for r in rows if r["date"] == d and r["g"]], key=lambda r: (r["start"], r["sport"], r["session"]))
        n = sum(r["g"] for r in rs); total += n
        body.append(f'<h2 class="day">{E(dap(d))} <span>{n}</span></h2>')
        prev = None
        for r in rs:
            t = ap(r["start"]) if r["start"] != prev else ""; prev = r["start"]
            ev = "; ".join(E(name(r["sport"], u)) for u in pick(r["sport"], r["event"], r["g"]))
            body.append(f'<p><span class="t">{t}</span><span class="sp">{E(r["sport"])}</span> {ev}</p>')
    css = CSS % dict(fs=fs, lh=lh, nc=nc) + """
h2.day{font:900 1em "LF";letter-spacing:.06em;text-transform:uppercase;border-top:1.5pt solid #161616;border-bottom:0.5pt solid #161616;margin:4pt 0 1.5pt;padding:1pt 0;break-after:avoid;display:flex;justify-content:space-between}
h2.day span{font-weight:400}
"""
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>LA28 Olympic Agate, gold-medal events</title><style>{css}</style></head><body>
<div class="mast"><h1>LA28 Olympic Agate</h1><div class="dl"><span>Gold-medal events</span>July {int(days[0][8:])} to {int(days[-1][8:])}, 2028<span>{total} events</span></div></div>
<div class="cols">{''.join(body)}</div></body></html>"""

for lo, hi, nm in (("2028-07-01", "2028-07-22", "la28-agate-golds-jul-15-22"), ("2028-07-23", "2028-07-31", "la28-agate-golds-jul-23-30")):
    done = False
    for nc in (5, 6):
        for fs in (7.6, 7.2, 6.9, 6.6):
            if write(gold_page(fs, 1.12, nc, lo, hi), nm) == 1:
                print(nm, "1 page at", fs, "pt,", nc, "cols"); done = True; break
        if done: break
    if not done: print(nm, "DOES NOT FIT")

print("grid", write(grid_page(), "la28-agate-grid"), "page(s)")
for date in sorted(set(r["date"] for r in rows)):
    done = False
    for nc in (4, 5, 6):
        for fs in (8, 7.6, 7.2, 6.9, 6.6):
            lh = 1.18 if fs >= 7.2 else 1.12
            if write(day_page(date, fs, lh, nc), f"la28-agate-jul-{int(date[8:]):02d}") == 1:
                print(date, "1 page at", fs, "pt,", nc, "cols"); done = True; break
        if done: break
    if not done: print(date, "DOES NOT FIT on one page")
