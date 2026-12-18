#!/usr/bin/env python3
"""Agate Specials (nicholasncarr.com/specials/): one page that gathers the one-page print sheets made for single
events (title nights, Speedweeks, Masters week, the drafts and openers), the fun sheets (squares, ballots) and the
archive. Each sheet is a static PDF in this folder, refreshed by hand as its event nears; nothing here is fetched.

The list below says which file goes with which event. The page is rebuilt hourly by site.yml only so that a sheet
moves from "Coming up" or "Fun sheets" to "From the archive" once its event is over.
Run: python3 specials/build.py
"""
import datetime as dt, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "agatekit"))
from kit import *  # noqa

HERE = os.path.dirname(os.path.abspath(__file__))  # kit.py sets its own HERE

# (group, name, when, last day, one line, PDF in this folder). The last day decides when a sheet goes to the archive.
SHEETS = [
    ("coming", "Wild Card Weekend", "Sat., Jan. 16-Mon., Jan. 18", "2027-01-18",
     "The NFL's wild-card round and the rest of the long weekend on TV, hour by hour.",
     "wild-card-weekend-jan-16-18-2027.pdf"),
    ("coming", "Title Night: CFP National Championship", "Mon., Jan. 25", "2027-01-25",
     "The title game at Allegiant Stadium in Las Vegas, the bracket path, past champions and the rest of the night.",
     "cfp-title-night-jan-25-2027.pdf"),
    ("coming", "All-Star Agate", "NHL Feb. 5-6; NBA Feb. 19-21; MLB July 12-13; WNBA July 30-31", "2027-07-31",
     "All four All-Star weekends: Elmont, N.Y., Phoenix, Wrigley Field and San Francisco.",
     "all-star-2027.pdf"),
    ("coming", "Speedweeks Agate", "Sat., Feb. 13-Sun., Feb. 21", "2027-02-21",
     "Daytona night by night to the 500: the Clash, qualifying, the Duels, the entry list and past winners.",
     "speedweeks-feb-13-21-2027.pdf"),
    ("coming", "Title Night: Super Bowl LXI", "Sun., Feb. 14", "2027-02-14",
     "Super Bowl LXI at SoFi Stadium in Inglewood, Calif.: the road there and the last 20 Super Bowls.",
     "super-bowl-lxi-title-night-feb-14-2027.pdf"),
    ("coming", "Opening Day Agate", "College Feb. 19-21; MLB Wed., March 24-Thurs., March 25", "2027-03-25",
     "College baseball's opening weekend, Ole Miss included, and MLB's first-series openers, lockout permitting.",
     "opening-day-2027.pdf"),
    ("coming", "Masters Week Agate", "Sun., April 4-Sun., April 11", "2027-04-11",
     "Augusta National day by day, the field and the past champions.",
     "masters-week-april-2027.pdf"),
    ("coming", "NFL Draft Night Agate", "Thurs., April 29-Sat., May 1", "2027-05-01",
     "The draft on the National Mall: the projected first-round order, last year's first round and past No. 1 picks.",
     "nfl-draft-night-2027.pdf"),
    ("fun", "Super Bowl Squares", "Sun., Feb. 14", "2027-02-14",
     "A 10-by-10 pool with a payout key and the last 10 Super Bowls.",
     "super-bowl-squares-2027.pdf"),
    ("fun", "Oscars Ballot", "Sun., March 14", "2027-03-14",
     "All 24 categories with a pick box on every line and a scoring key; nominees are announced Jan. 21.",
     "oscars-ballot-2027.pdf"),
    ("fun", "The Americana Page", "Westminster Jan. 30-Feb. 2; Iditarod March 6; Spelling Bee in May; Nathan's July 4", "2027-07-04",
     "Westminster, the Iditarod, the National Spelling Bee and Nathan's hot dog contest.",
     "americana-2027.pdf"),
    ("archive", "2026 Australian Open: Men's Singles", "Jan. 18-Feb. 1, 2026", "2026-02-01",
     "The full 128-player draw with every score, through Carlos Alcaraz's four-set final win over Novak Djokovic.",
     "australian-open-2026-mens-bracket.pdf"),
]
GROUPS = [("coming", "Coming up"), ("fun", "Fun sheets"), ("archive", "From the archive")]


def entry(name, when, line, pdf, past):
    size = os.path.getsize(os.path.join(HERE, pdf)) // 1024 if os.path.exists(os.path.join(HERE, pdf)) else 0
    link = f'<a href="{e_(pdf)}">PDF, one page</a>' + (f' <span class="note">({size} KB)</span>' if size else "")
    tail = ' <span class="note">(printed before the event)</span>' if past else ""
    return blk(name, f'<div class="fact g{" done" if past else ""}" data-t="{e_(name + " " + when + " " + line)}">'
                     f'<span class="note">{e_(when)}</span><br>{e_(line)}{tail}<br>{link}</div>')


by = {k: [] for k, _ in GROUPS}
for grp, name, when, last, line, pdf in SHEETS:
    if not os.path.exists(os.path.join(HERE, pdf)):
        print("  missing", pdf)
        continue
    past = dt.date.fromisoformat(last) < TODAY
    by["archive" if past else grp].append(entry(name, when, line, pdf, past and grp != "archive"))

SECTIONS = [(k, t, "".join(by[k])) for k, t in GROUPS if by[k]]
page(HERE, "Agate Specials", "The Agate Page · Print pages for the big nights", SECTIONS,
     "<b>About these sheets.</b> Each is one page, letter landscape, in the agate look, made to print and mark up. "
     "Built from schedules and records checked Dec. 17, 2026; times Central. What isn't set yet (matchups, start times, "
     "fields, nominees) prints in gray brackets or as a blank to fill in, and the sheet is refreshed by hand as its event nears.",
     lede="Print pages for the big nights ahead, fun sheets to fill in on game day and awards night, and one from the archive.",
     filter_hint="Find an event…")
