#!/usr/bin/env python3
"""On This Date: today's calendar date in past years, like an old newspaper's "Today in sports history" agate.
Ole Miss first (football, men's basketball, baseball results on this date), then athletes born today, the big games
and moments and one old box or line score (nicholasncarr.com/on-this-date/).

The page changes every day: build.py picks today's month and day (Central time) and reads that date's entry from
data.json, which is researched once per date and checked against its sources (listed in data.json). Nothing is fetched.

Not every date is researched yet. On a date with no entry, the page shows the nearest date that has one (earlier date
on a tie) and says so in one line at the top, so it never passes off another day's facts as today's.

Run:  python3 on-this-date/build.py                       (today, writes index.html and on-this-date.pdf)
      AGATE_OFFLINE=1 AGATE_TODAY=2026-12-26 OTD_PDF=on-this-date-dec-26 python3 build.py   (a sample day)
"""
import datetime as dt, json, os, sys, types
ME = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ME, "..", "agatekit"))
from kit import *  # noqa
import pdf as pdfmod

DATA = json.load(open(os.path.join(ME, "data.json"), encoding="utf-8"))
SRC = DATA["sources"]


def covered(d):
    """The dates on file as real dates within a year of d (both sides), nearest first, earlier first on a tie."""
    out = []
    for k in DATA["dates"]:
        m, dd = int(k[:2]), int(k[3:])
        for y in (d.year - 1, d.year, d.year + 1):
            try:
                c = dt.date(y, m, dd)
            except ValueError:  # Feb. 29 outside a leap year
                continue
            out.append(c)
    return sorted(out, key=lambda c: (abs((c - d).days), c))


SHOWN = TODAY if TODAY.strftime("%m-%d") in DATA["dates"] else (covered(TODAY) or [TODAY])[0]
FILL_IN = SHOWN != TODAY            # today's date isn't researched yet; the page shows the nearest one that is
KEY = SHOWN.strftime("%m-%d")
DAY = DATA["dates"].get(KEY)
MD = md(SHOWN)                      # "Dec. 17"
ON_FILE = ", ".join(md(dt.date(2000, int(k[:2]), int(k[3:]))) for k in sorted(DATA["dates"]))  # calendar order
PDF = os.environ.get("OTD_PDF", "on-this-date")


# The print stamp reads the clock; for a sample day (AGATE_TODAY) it should read that day, as the live build would.
class _Now(dt.datetime):
    @classmethod
    def now(cls, tz=None):
        return NOW
pdfmod.dt = types.SimpleNamespace(datetime=_Now, date=dt.date, timedelta=dt.timedelta)


def yline(y, text, note="", om=False, search=""):
    """One agate line: the year, then the result (winner first) or the moment, then a short note in italics."""
    n = f' <span class="note">({e_(note)})</span>' if note else ""
    cls = "fact g" + (" om" if om else "")
    return f'<div class="{cls}" data-t="{e_(search or text)}"><span class="yr" style="display:inline-block;min-width:2.4em;text-indent:0">{y}</span> {e_(text)}{n}</div>'


def ole_miss():
    """Football and men's basketball results on this date; a sport with nothing on this date is left off."""
    om = DAY["olemiss"]
    out = []
    for h, k, tag in (("Football", "football", "Ole Miss football "), ("Men's basketball", "basketball", "Ole Miss basketball ")):
        rows = om.get(k, [])
        if rows:
            out.append(blk(h, "".join(yline(r["y"], r["t"], r.get("n", ""), True, tag + r["t"]) for r in rows), "om-blk"))
    return "".join(out) or blk("Ole Miss", f'<div class="fact g">No games on {MD}.</div>')


def born():
    rows = sorted(DAY["born"], key=lambda r: r[0])
    return blk("Athletes", "".join(yline(y, f"{n}, {d}", search=n + " " + d) for y, n, d in rows))


def moments():
    return "".join(blk(sport, "".join(yline(r["y"], r["t"], r.get("n", "")) for r in sorted(rows, key=lambda r: r["y"])))
                   for sport, rows in DAY["moments"] if rows)


def box():
    b = DAY.get("box")
    if not b:
        return ""
    th = "<th></th>" + "".join(f'<th style="padding-left:6pt">{c}</th>' for c in ("1", "2", "3", "4", "T"))
    tr = "".join(f'<tr class="g{" om" if r[6] else ""}" data-t="{e_(r[0])}">' + f"<td>{e_(r[0])}</td>" +
                 "".join(f'<td style="padding-left:6pt">{v}</td>' for v in r[1:6]) + "</tr>" for r in b["rows"])
    notes = "".join(f'<div class="fact">{e_(x)}</div>' for x in b["notes"])
    return (f'<div class="blk pro"><h3>{e_(b["title"])}</h3><div class="note">{e_(b["sub"])}</div>'
            f'<table class="st"><tr>{th}</tr>{tr}</table>{notes}</div>')


FILL_NOTE = f"{md(TODAY)} isn't on file yet; this is {MD}." if DAY and FILL_IN else ""
if DAY:
    SECTIONS = [
        ("olemiss", f"Ole Miss on {MD}", ole_miss()),
        ("born", "Born on this date", born()),
        ("moments", "Big games and moments", moments()),
        ("box", "From the box score", box()),
    ]
    used = sorted({k for _, rows in DAY["moments"] for r in rows for k in [r["src"]]} |
                  {r["src"] for k in ("football", "basketball") for r in DAY["olemiss"].get(k, [])} |
                  {DAY["born_src"]} | ({DAY["box"]["src"]} if DAY.get("box") else set()))
    names = sorted({SRC[s][0].split(",")[0] for s in used})
    foot = "Sources: " + e_(", ".join(names)) + "."
else:
    SECTIONS = [("olemiss", "On this date", note(MD, f"The entry for {MD} isn't built yet."))]
    foot = ""

page(ME, "On This Date", "The Agate Page · Today in sports history", SECTIONS, foot,
     lede=e_(FILL_NOTE), filter_hint="Find a team, name or year…", pdf=PDF, tz=False,
     pdf_sections=([("fill", f"Showing {MD}", f'<div class="fact">{e_(FILL_NOTE)}</div>')] if FILL_NOTE else []) + SECTIONS)
