#!/usr/bin/env python3
"""On This Date: today's calendar date in past years, like an old newspaper's "Today in sports history" agate.
Ole Miss first (football, men's basketball, baseball results on this date), then athletes born today, the big games
and moments, a 50/25/10-years-ago strip and one old box or line score (nicholasncarr.com/on-this-date/).

The page changes every day: build.py picks today's month and day (Central time) and reads that date's entry from
data.json, which is researched once per date and checked against its sources (listed in data.json). Nothing is fetched.
The "years ago" labels are worked out from the shown date's year, so the same entry serves every year.

Not every date is researched yet. On a date with no entry, the page shows the nearest date that has one (earlier date
on a tie), says so at the top, and names every date on file, so it never passes off another day's facts as today's.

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


def record(rows):
    w = sum(1 for r in rows if r.get("res") == "W"); l = sum(1 for r in rows if r.get("res") == "L")
    return f"{w}-{l}"


def ole_miss():
    om = DAY["olemiss"]
    out = []
    fb, bb = om.get("football", []), om.get("basketball", [])
    lines = [yline(r["y"], r["t"], r.get("n", ""), True, "Ole Miss football " + r["t"]) for r in fb]
    if not lines:
        lines = [f'<div class="note">No Ole Miss bowl game on {MD}.</div>']
    out.append(blk("Football", "".join(lines), "om-blk"))
    lines = [yline(r["y"], r["t"], r.get("n", ""), True, "Ole Miss basketball " + r["t"]) for r in bb]
    seasons = DATA["checked"]["mbb_seasons"]
    lines.append(f'<div class="note">{"No games" if not bb else "Games"} on {MD} in seasons {e_(seasons)}.</div>')
    out.append(blk("Men's basketball", "".join(lines), "om-blk"))
    out.append(blk("Baseball", f'<div class="note">No games: the season runs in the spring. Spring dates list results here.</div>'))
    tally = []
    if fb: tally.append(f"football {record(fb)}")
    if bb: tally.append(f"men's basketball {record(bb)}")
    if tally:
        out.append(blk("Record on this date", f'<div class="fact g om" data-t="Ole Miss">{"; ".join(tally).capitalize()}, in the games listed.</div>'))
    return "".join(out)


def born():
    rows = sorted(DAY["born"], key=lambda r: r[0])
    return blk(f"Born {MD}", "".join(yline(y, f"{n}, {d}", search=n) for y, n, d in rows))


def moments():
    return "".join(blk(sport, "".join(yline(r["y"], r["t"], r.get("n", "")) for r in sorted(rows, key=lambda r: r["y"])))
                   for sport, rows in DAY["moments"] if rows)


SLOTS = [(50, (60, 75, 40)), (25, (30, 20)), (10, (5, 15))]


def strip():
    """50, 25 and 10 years ago. A year with nothing on file gives its slot to the nearest round number that has one."""
    st, used, lines = DAY.get("strip", {}), set(), []
    for n, alts in SLOTS:
        for ago in (n,) + alts:
            y = SHOWN.year - ago
            if str(y) in st and y not in used:
                used.add(y)
                it = st[str(y)]
                om = len(it) > 2 and it[2]
                lines.append(f'<div class="fact g{" om" if om else ""}" data-t="{e_(it[0])}">{run_in(f"{ago} years ago ({y})")} {e_(it[0])}</div>')
                break
    return blk(f"On {MD}", "".join(lines)) if lines else ""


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


FILL_NOTE = ""
if DAY and FILL_IN:
    FILL_NOTE = (f"Today, {wmd(TODAY)}, isn't on file yet, so this page shows the nearest date that is: "
                 f"{wmd(SHOWN)}{', ' + str(SHOWN.year) if SHOWN.year != TODAY.year else ''} ({abs((SHOWN - TODAY).days)} "
                 f"day{'s' if abs((SHOWN - TODAY).days) != 1 else ''} {'ahead' if SHOWN > TODAY else 'ago'}). "
                 f"Dates on file: {ON_FILE}.")
if DAY:
    SECTIONS = [
        ("olemiss", f"Ole Miss on {MD}", ole_miss()),
        ("born", "Born on this date", born()),
        ("moments", "Big games and moments", moments()),
        ("ago", "50, 25 and 10 years ago", strip()),
        ("box", "From the box score", box()),
    ]
    used = sorted({k for _, rows in DAY["moments"] for r in rows for k in [r["src"]]} |
                  {r["src"] for k in ("football", "basketball") for r in DAY["olemiss"].get(k, [])} |
                  {DAY["born_src"]} | ({DAY["box"]["src"]} if DAY.get("box") else set()) |
                  {v[1] for v in DAY.get("strip", {}).values()})
    names = sorted({SRC[s][0].split(",")[0] for s in used})
    foot = ("<b>Sources.</b> " + e_(", ".join(names)) + f" (team, bowl, game, season and date pages), checked {e_(DATA['as_of'])}; "
            "every item's source page is listed in this page's data.json. Results are winner first. Ole Miss in bold.")
else:
    SECTIONS = [("olemiss", "On this date", note(MD, f"The entry for {MD} isn't built yet."))]
    foot = "<b>Sources.</b> Listed in this page's data.json."

page(ME, "On This Date", "The Agate Page · Today in sports history", SECTIONS, foot,
     lede=(f'{e_(FILL_NOTE)} ' if FILL_NOTE else "") +
          f"{e_(MD)} in sports history: Ole Miss results on this date, athletes born {'that day' if FILL_IN else 'today'}, the big games and moments, "
          "50, 25 and 10 years ago, and a box score from the archives." + ("" if FILL_IN else " A new date every day."),
     filter_hint="Find a team, name or year…", pdf=PDF,
     pdf_sections=([("fill", "Not today's date", note(f"Showing {MD}", e_(FILL_NOTE)))] if FILL_NOTE else []) + SECTIONS)
