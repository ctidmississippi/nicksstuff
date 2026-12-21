#!/usr/bin/env python3
"""League Ledgers (nicholasncarr.com/ledgers/): one page that lists the soccer league ledgers, each a static PDF in this
folder (table, schedule, and every club with its crest, regulars and XI). The PDFs are built elsewhere and copied in by
hand when a ledger is refreshed; nothing here is fetched. Run: python3 ledgers/build.py
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "agatekit"))
from kit import *  # noqa

HERE = os.path.dirname(os.path.abspath(__file__))  # kit.py sets its own HERE

# (group, league, country, season, clubs, PDF in this folder)
LEDGERS = [
    ("europe", "Premier League", "England", "2026-27", 20, "premier-league-ledger.pdf"),
    ("europe", "Championship", "England", "2026-27", 24, "championship-ledger.pdf"),
    ("europe", "Bundesliga", "Germany", "2026-27", 18, "bundesliga-ledger.pdf"),
    ("europe", "2. Bundesliga", "Germany", "2026-27", 18, "2-bundesliga-ledger.pdf"),
    ("europe", "Serie A", "Italy", "2026-27", 20, "serie-a-ledger.pdf"),
    ("europe", "La Liga", "Spain", "2026-27", 20, "la-liga-ledger.pdf"),
    ("europe", "Ligue 1", "France", "2026-27", 18, "ligue-1-ledger.pdf"),
    ("europe", "Eredivisie", "Netherlands", "2026-27", 18, "eredivisie-ledger.pdf"),
    ("europe", "Scottish Premiership", "Scotland", "2026-27", 12, "scottish-premiership-ledger.pdf"),
    ("americas", "MLS", "U.S. and Canada", "2027 Sprint Season", 30, "mls-ledger.pdf"),
    ("americas", "Liga MX", "Mexico", "Clausura 2027", 18, "liga-mx-ledger.pdf"),
]
GROUPS = [("europe", "Europe"), ("americas", "North America")]


def pages_of(path):
    try:
        import pypdf
        return len(pypdf.PdfReader(path).pages)
    except Exception:
        return 0


def entry(league, country, season, clubs, pdf):
    path = os.path.join(HERE, pdf)
    n, kb = pages_of(path), os.path.getsize(path) // 1024
    pg = f"{n} pages, " if n > 1 else ""
    link = f'<a href="{e_(pdf)}">PDF</a> <span class="note">({pg}{kb:,} KB)</span>'
    return blk(league, f'<div class="fact g" data-t="{e_(league + " " + country)}">'
                       f'{e_(country)}, {e_(season)}, {clubs} clubs<br>{link}</div>')


by = {k: [] for k, _ in GROUPS}
for grp, league, country, season, clubs, pdf in LEDGERS:
    if not os.path.exists(os.path.join(HERE, pdf)):
        print("  missing", pdf)
        continue
    by[grp].append(entry(league, country, season, clubs, pdf))

SECTIONS = [(k, t, "".join(by[k])) for k, t in GROUPS if by[k]]
page(HERE, "League Ledgers", "The Agate Page · Soccer", SECTIONS,
     "", filter_hint="Find a league…")
