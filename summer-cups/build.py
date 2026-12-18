#!/usr/bin/env python3
"""The Summer Cups Agate: 2027's international soccer tournaments other than the Women's World Cup
(that one has its own World Cup Agate). Gold Cup, Concacaf and UEFA Nations League Finals, Africa Cup of Nations,
AFC Asian Cup, U-20 and U-17 World Cups, European U-21 Championship (Olympic qualifying), Pan American Games,
and where Copa America, the Club World Cup and the rest stand. Facts in data.json, researched Dec. 17, 2026.
Nothing is fetched yet: ESPN carries these cups once they start. Rebuilt hourly by site.yml (nicholasncarr.com/summer-cups/).
Run: python3 summer-cups/build.py
"""
import datetime as dt, html, os, re, sys
MINE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.join(MINE, "..", "agatekit")
sys.path.insert(0, KIT)
from kit import *  # noqa
import pdf as pdfmod

import json
D = json.load(open(os.path.join(MINE, "data.json")))
TENT = ' <span class="note">(tentative)</span>'


def d_(s):
    return dt.date.fromisoformat(s)


def fact(k, v, key=""):
    return f'<div class="fact g" data-t="{e_(key or k)}">{run_in(k)} {v}</div>'


def lines(h, items, key=""):
    return blk(h, "".join(f'<div class="fact g" data-t="{e_(key + " " + re.sub("<[^>]+>", "", x))}">{x}</div>' for x in items))


# ---- 2027 at a glance: a strip of months
MONTHS = ["Jan.", "Feb.", "March", "April", "May", "June", "July", "Aug.", "Sept.", "Oct.", "Nov.", "Dec."]


def strip(print_=False):
    cells = []
    for c in D["calendar"]:
        its = "".join(f'<div style="margin-top:1px">{e_(a)}: {e_(b)}{TENT if len(it) > 2 and it[2] is False else ""}</div>'
                      for it in c["items"] for a, b in [it[:2]]) or '<div class="note">—</div>'
        cells.append(f'<td class="g" data-t="{e_(" ".join(" ".join(i[:2]) for i in c["items"]))}" style="vertical-align:top;'
                     f'border-left:0.5pt solid #b9b5ab;padding:1px 3px"><div style="font-weight:700;text-transform:uppercase;'
                     f'border-bottom:0.5pt solid #161616">{MONTHS[c["m"] - 1]}</div>{its}</td>')
    rows = "".join("<tr>" + "".join(cells[i:i + 6]) + "</tr>" for i in (0, 6))
    fs = "font-size:0.92em;" if print_ else ""
    span = "" if print_ else "column-span:all;"
    return f'<table style="width:100%;box-sizing:border-box;border-collapse:collapse;table-layout:fixed;{fs}line-height:1.15;{span}">{rows}</table>'


# ---- Gold Cup
G = D["gold_cup"]
CITY = lambda v: v.split(" (")[0]


def gold(p=False):
    q = G["qualified"]
    by = {}
    for t, w in q:
        by.setdefault(w, []).append(t)
    out = [facts("Tournament", [
        ("Dates", e_(G["dates"])), ("Final", e_(G["final"])), ("Hosts", e_(G["hosts"])), ("Format", e_(G["format"])),
        ("Groups and fixtures", e_(G["draw"])), ("Defending champion", e_(G["defending"])), ("U.S. TV", e_(G["tv"]))])]
    if p:
        out.append(blk(f"Qualified ({len(q)} of 16)", "".join(fact(w[0].upper() + w[1:], e_(", ".join(ts)), " ".join(ts)) for w, ts in by.items())))
    else:
        out.append(blk(f"Qualified ({len(q)} of 16)", "".join(f'<div class="ln g" data-t="{e_(t)}"><span>{e_(t)}</span><span class="note">{e_(w)}</span></div>' for t, w in q)))
    out.append(blk("Prelims, March 2027 (7 spots)", "".join(f'<div class="ln g" data-t="{e_(a + " " + b)}"><span>{e_(b)} vs. {e_(a)}</span><span>TBA</span></div>' for a, b in G["prelims"])
                   + f'<div class="note">{e_(G["prelims_note"].replace("first-named team", "second-named team"))}</div>'))
    if p:
        out.append(blk("Stadiums (18)", fact("Cities", e_(", ".join(CITY(v) for v in G["venues"])) + ". Houston has two.", "gold cup venues")))
    else:
        out.append(lines("Stadiums", [e_(v) for v in G["venues"]], "gold cup venue"))
    return "".join(out)


# ---- Nations League Finals, Concacaf and UEFA
C = D["cnl"]
U = D["unl"]


def nl(p=False):
    days_ = []
    for d0 in sorted({g[0] for g in C["games"]}):
        gs = [g for g in C["games"] if g[0] == d0]
        days_.append(fact(wmd(d_(d0)), "; ".join(f"{e_(t)} ({e_(r.lower())}), {e_(tm)}" for _, tm, t, r in gs), " ".join(g[2] for g in gs)))
    return "".join([
        blk("Concacaf Finals", "".join(days_) + fact("Venue", e_(C["venue"])) + fact("Defending champion", e_(C["defending"]))
            + fact("U.S. TV", e_(C["tv"]))),
        lines("Concacaf quarterfinals (November)", [e_(x) for x in C["qf"]], "concacaf nations league"),
        blk("UEFA quarterfinals, March 25-30", "".join(f'<div class="fact g" data-t="{e_(a + " " + b)}">{e_(a)} vs. {e_(b)}</div>' for a, b in U["qf"])
            + f'<div class="note">{e_(U["qf_note"])}</div>'),
        facts("UEFA Finals", [("Dates", e_(U["finals"])), ("Host", e_(U["host"])), ("Defending champion", e_(U["defending"])), ("U.S. TV", e_(U["tv"]))]),
    ])


# ---- AFCON
A = D["afcon"]


def afcon(p=False):
    out = [facts("Tournament", [
        ("Dates", e_(A["dates"]) + ("" if A.get("dates_confirmed", True) else TENT)), ("Hosts", e_(A["hosts"])), ("Format", e_(A["format"])),
        ("Qualifying", e_(A["qualifying"])), ("Groups and fixtures", "Not drawn"), ("Defending champion", e_(A["defending"])), ("U.S. TV", e_(A["tv"]))])]
    if p:
        out.append(blk("Stadiums (" + A["venues_note"] + ")", fact("Cities", e_(", ".join(CITY(v) for v in A["venues"])), "afcon venues")))
    else:
        out.append(lines("Stadiums (" + A["venues_note"] + ")", [e_(v) for v in A["venues"]], "afcon venue"))
    return "".join(out)


# ---- Asian Cup
S = D["asian_cup"]


def asia(p=False):
    out = [facts("Tournament", [
        ("Dates", e_(S["dates"]) + TENT), ("Change", e_(S["dates_note"])), ("Host", e_(S["hosts"])), ("Format", e_(S["format"])),
        ("Fixtures", e_(S["fixtures"])), ("Defending champion", e_(S["defending"])), ("U.S. TV", e_(S["tv"]))]),
        blk("Groups", "".join(fact(g, e_(", ".join(t)), "asian cup group " + " ".join(t)) for g, t in S["groups"].items()))]
    if p:
        out.append(blk("Stadiums", fact("Cities", "Riyadh (5), Jeddah (2), Khobar (1)", "asian cup venues")))
    else:
        out.append(lines("Stadiums", [e_(v) for v in S["venues"]], "asian cup venue"))
    return "".join(out)


# ---- Youth: U-20, U-17, U-21 Euro, Pan Am
Y20, Y17, E21, PA = D["u20"], D["u17"], D["u21"], D["panam"]
u21_fix = []
for d0 in sorted({f[0] for f in E21["fixtures"]}):
    rows = [f for f in E21["fixtures"] if f[0] == d0]
    u21_fix.append(blk(f"U-21 Euro: {wmd(d_(d0))}", "".join(
        f'<div class="ln g" data-t="{e_(t)}"><span><span class="seed">{e_(g)}</span>{e_(t)} <span class="tv">{e_(c)}</span></span><span>{e_(tm)}</span></div>' for _, tm, g, t, c in rows)))


def youth(print_=False):
    out = [
        facts("FIFA U-20 World Cup", [("Dates", e_(Y20["dates"])), ("Hosts", e_(Y20["hosts"])), ("Format", e_(Y20["format"])),
                                      ("Qualified (11)", e_(", ".join(Y20["qualified"]))), ("Still to come", e_(Y20["pending"])),
                                      ("Defending champion", e_(Y20["defending"])), ("U.S. TV", e_(Y20["tv"]))]),
        facts("FIFA U-17 World Cup", [("Dates", e_(Y17["dates"])), ("Host", e_(Y17["hosts"])), ("Format", e_(Y17["format"])),
                                      ("Field", e_(Y17["pending"])), ("Defending champion", e_(Y17["defending"])), ("U.S. TV", e_(Y17["tv"]))]),
        facts("European U-21 Championship", [("Dates", e_(E21["dates"])), ("Hosts", e_(E21["hosts"])), ("Olympics", e_(E21["olympic"])),
                                             ("Knockouts", e_(E21["knockouts"])), ("Defending champion", e_(E21["defending"])), ("U.S. TV", e_(E21["tv"]))]
              + [(f"Group {g}", e_(", ".join(t))) for g, t in E21["groups"].items()]),
    ]
    if not print_:
        out += u21_fix
    out.append(facts("Pan American Games soccer", [("Dates", e_(PA["dates"])), ("Where", e_(PA["where"])), ("Men", e_(PA["men"])),
                                                   ("Women", e_(PA["women"])), ("U.S. TV", e_(PA["tv"]))]))
    return "".join(out)


status = blk("Where the rest stand", "".join(fact(k, e_(v), k + " " + v) for k, v in D["status"]))

SECTIONS = [
    ("cal", "2027 at a Glance", strip()),
    ("gold", "Concacaf Gold Cup", gold()),
    ("nl", "Nations League Finals", nl()),
    ("afcon", "Africa Cup of Nations", afcon()),
    ("asia", "AFC Asian Cup", asia()),
    ("youth", "Youth and Olympic Cups", youth()),
    ("rest", "Copa America and the Rest", status),
]

TITLE, KICK = "The Summer Cups Agate", "The Agate Page · International soccer, 2027"
FOOT = ("<b>Sources.</b> Concacaf.com (Gold Cup format, dates, stadiums, final venue, qualified teams, Prelims, Nations League Finals "
        "schedule, TV partners), UEFA.com (Nations League and U-21 Euro), the-AFC.com (Asian Cup date change), ESPN public data "
        "(U-17 World Cup final, Nations League semifinals) and Wikipedia (AFCON, Asian Cup groups and venues, U-20 World Cup, Pan Am "
        f"Games), checked as of {D['as_of']}. Times Central; group-stage times for the Gold Cup, AFCON and Asian Cup are not yet set. "
        "TBA where not announced; tentative where not confirmed by the organizer. The Women's World Cup has its own World Cup Agate.")
LEDE = ("Every international tournament of 2027 apart from the Women's World Cup: the Gold Cup's new two-group format and its "
        "Copa America stakes, both Nations League finals, AFCON in East Africa, the Asian Cup's move to December, and the youth "
        "World Cups and the Olympic qualifier in Albania and Serbia.")

page(MINE, TITLE, KICK, SECTIONS, FOOT, lede=LEDE, filter_hint="Find a team, city or cup…",
     extra_css="#cal .cols{column-width:auto;column-count:1}#cal td{font-size:12px}")


# ---- One-page print PDF: the kit's print look, with the month strip under the masthead, spanning the page.
def make_pdf(slug):
    try:
        from weasyprint import HTML
    except Exception:
        print("  (no WeasyPrint here; PDF not rebuilt)")
        return None
    now = dt.datetime.now(CT)
    stamp = f"{now:%A}, {now:%B} {now.day}, {now.year} · updated {now:%-I:%M %p} CT"
    PR = {"gold": gold, "nl": nl, "afcon": afcon, "asia": asia, "youth": youth}
    psec = [(s, t, PR[s](True) if s in PR else h) for s, t, h in SECTIONS if s != "cal"]
    body = "".join(f'<h2 class="sec">{e_(t)}</h2>{h}' for _, t, h in psec)
    foot = e_(f"{TITLE.upper()} · nicholasncarr.com/summer-cups/")
    doc = None
    for fs, nc in pdfmod.FITS:
        h = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{e_(TITLE)}</title><style>{pdfmod.css(fs, nc, foot)}
.strip{{margin-top:3pt;border-bottom:1.5pt solid #161616}}</style></head><body>
<div class="mast"><div class="top"><span>{e_(KICK)}</span><span>All times Central</span></div><h1>{e_(TITLE)}</h1>
<div class="dl">{e_(stamp)}</div></div><div class="strip">{strip(True)}</div><div class="cols">{body}</div></body></html>"""
        doc = HTML(string=h, base_url=KIT + "/").render()
        if len(doc.pages) == 1:
            break
    doc.write_pdf(os.path.join(MINE, slug + ".pdf"))
    print(f"  PDF {slug}.pdf: {len(doc.pages)} page(s) at {fs}pt, {nc} columns")
    return len(doc.pages)


make_pdf("summer-cups-agate")
