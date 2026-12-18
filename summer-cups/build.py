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
LAB = 'style="text-transform:uppercase;font-size:.86em;letter-spacing:.04em;padding-top:2pt"'  # a small sub-head
G = D["gold_cup"]


def one(items, key=""):
    """One name or item per line."""
    return "".join(f'<div class="fact g" data-t="{e_(key + " " + re.sub("<[^>]+>", "", x))}">{x}</div>' for x in items)


def sub(text, key=""):
    return f'<div class="fact g" {LAB} data-t="{e_(key or text)}">{e_(text)}</div>'


def where(vs, key):
    return one([f"{e_(c)}: {e_(v)}" for c, v in vs], key)


def gold(p=False):
    return "".join([
        blk(f"Gold Cup, {G['dates']}", "".join(fact(k, e_(v), "gold cup " + v) for k, v in G["schedule"])
            + fact("Defending champion", e_(G["defending"])) + fact("TV", e_(G["tv"]))),
        blk(f"Qualified ({len(G['qualified'])} of 16)", one([e_(t) for t in G["qualified"]], "gold cup")),
        blk("Prelims, March", one([f"{e_(b)} vs. {e_(a)}" for a, b in G["prelims"]], "gold cup prelims")),
        blk("Stadiums", where(G["venues"], "gold cup venue")),
    ])


# ---- Nations League Finals, Concacaf and UEFA
C = D["cnl"]
U = D["unl"]


def nl(p=False):
    days_ = ""
    for d0 in sorted({g[0] for g in C["games"]}):
        days_ += sub(wmd(d_(d0)))
        for _, tm, t, r in [g for g in C["games"] if g[0] == d0]:
            t = t if r == "Semifinal" else r
            days_ += f'<div class="fact g" data-t="{e_(t)}">{e_(t)}, {e_(tm)}</div>'
    return "".join([
        blk(f"Concacaf Finals, {C['venue'].split(',')[0]}", days_ + fact("Defending champion", e_(C["defending"])) + fact("TV", e_(C["tv"]))),
        blk("Concacaf quarterfinals", one([e_(x) for x in C["qf"]], "concacaf nations league")),
        blk("UEFA quarterfinals, March 25-30", one([f"{e_(a)} vs. {e_(b)}" for a, b in U["qf"]], "uefa nations league")),
        blk("UEFA Finals, June 9-13", "".join(fact(k, e_(v), "uefa " + v) for k, v in U["schedule"]) + fact("Defending champion", e_(U["defending"]))),
    ])


# ---- AFCON
A = D["afcon"]


def afcon(p=False):
    return (blk(f"AFCON, {A['dates']}", ("" if A.get("dates_confirmed", True) else f'<div class="fact g" data-t="afcon">{TENT.strip()}</div>')
                + "".join(fact(k, e_(v), "afcon " + v) for k, v in A["lines"]))
            + blk("Stadiums", where(A["venues"], "afcon venue")))


# ---- Asian Cup
S = D["asian_cup"]


def asia(p=False):
    return (blk(f"Asian Cup, {S['dates']}", f'<div class="fact g" data-t="asian cup">{TENT.strip()}</div>'
                + "".join(fact(k, e_(v), "asian cup " + v) for k, v in S["lines"]))
            + blk("Groups", "".join(fact(g, e_(", ".join(t)), "asian cup group " + " ".join(t)) for g, t in S["groups"].items()))
            + blk("Stadiums", where(S["venues"], "asian cup venue")))


# ---- Youth: U-20, U-17, U-21 Euro, Pan Am
Y20, Y17, E21, PA = D["u20"], D["u17"], D["u21"], D["panam"]
u21_fix = []
for d0 in sorted({f[0] for f in E21["fixtures"]}):
    rows = [f for f in E21["fixtures"] if f[0] == d0]
    u21_fix.append(blk(f"U-21 Euro: {wmd(d_(d0))}", "".join(
        f'<div class="ln g" data-t="{e_(t)}"><span>{e_(t)} <span class="tv">{e_(c)}</span></span><span>{e_(tm)}</span></div>' for _, tm, g, t, c in rows)))


def youth(print_=False):
    out = [
        blk(f"U-20 World Cup, {Y20['dates']}", sub(Y20["hosts"]) + fact("Defending champion", e_(Y20["defending"]))
            + sub(f"Qualified ({len(Y20['qualified'])} of 24)") + one([e_(t) for t in Y20["qualified"]], "u-20")),
        blk(f"U-17 World Cup, {Y17['hosts']}", fact("Defending champion", e_(Y17["defending"]))),
        blk(f"U-21 Euro, {E21['dates']}", sub(E21["hosts"]) + "".join(fact(f"Group {g}", e_(", ".join(t)), "u-21 " + " ".join(t)) for g, t in E21["groups"].items())
            + "".join(fact(k, e_(v), "u-21 " + v) for k, v in E21["knockouts"]) + fact("Defending champion", e_(E21["defending"]))),
    ]
    if not print_:
        out += u21_fix
    out.append(blk(f"Pan Am Games, {PA['dates']}", sub(PA["where"]) + sub("Men") + one([e_(t) for t in PA["men"]], "pan am men")
                   + sub("Women") + one([e_(t) for t in PA["women"]], "pan am women")))
    return "".join(out)


status = "".join(blk(k, f'<div class="fact g" data-t="{e_(k + " " + v)}">{e_(v)}</div>' + (fact("Defending champion", e_(dc), k) if dc else ""))
                 for k, v, dc in D["status"])

SECTIONS = [
    ("cal", "2027 at a Glance", strip()),
    ("gold", "Concacaf Gold Cup", gold()),
    ("nl", "Nations League Finals", nl()),
    ("afcon", "Africa Cup of Nations", afcon()),
    ("asia", "AFC Asian Cup", asia()),
    ("youth", "Youth Cups and Pan Am Games", youth()),
    ("rest", "Copa America and the Rest", status),
]

TITLE, KICK = "The Summer Cups Agate", "The Agate Page · International soccer, 2027"
FOOT = "Sources: Concacaf, UEFA, the AFC, CAF, FIFA, ESPN."

page(MINE, TITLE, KICK, SECTIONS, FOOT, filter_hint="Find a team, city or cup…", tz=False,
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
<div class="mast"><div class="top"><span>{e_(KICK)}</span></div><h1>{e_(TITLE)}</h1>
<div class="dl">{e_(stamp)}</div></div><div class="strip">{strip(True)}</div><div class="cols">{body}</div></body></html>"""
        doc = HTML(string=h, base_url=KIT + "/").render()
        if len(doc.pages) == 1:
            break
    doc.write_pdf(os.path.join(MINE, slug + ".pdf"))
    print(f"  PDF {slug}.pdf: {len(doc.pages)} page(s) at {fs}pt, {nc} columns")
    return len(doc.pages)


make_pdf("summer-cups-agate")
