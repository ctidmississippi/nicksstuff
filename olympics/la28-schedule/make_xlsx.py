#!/usr/bin/env python3
"""Writes la28-schedule.xlsx from data.csv: one plain sheet, every session, Central Time."""
import csv, os, datetime as dt
from openpyxl import Workbook
from openpyxl.utils import get_column_letter
HERE = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(os.path.join(HERE, "data.csv"), newline="")))
rows.sort(key=lambda r: (r["date"], r["start"], r["sport"], r["session"]))
wb = Workbook(); ws = wb.active; ws.title = "LA28 Schedule"
head = ["Date", "Start", "End", "Sport", "Session", "Venue", "Event / Phase", "Notes"]
ws.append(head)
for r in rows:
    d = dt.date.fromisoformat(r["date"])
    date = f"{d.strftime('%A')}, {d.strftime('%B')} {d.day}"
    notes = []
    if r["event"] == "Reserve Day": notes.append("Surfing reserve day")
    if not r["end"]: notes.append("No end time listed")
    g = int(r["gold_medals"] or 0)
    if g: notes.append(f"{g} gold-medal event" + ("s" if g > 1 else ""))
    vals = [date, r["start"], r["end"], r["sport"], r["session"], r["venue"], r["event"], "; ".join(notes)]
    ws.append(vals)
for row in ws.iter_rows(min_row=2):
    for c in row:
        c.data_type = "s"  # all plain text, nothing read as a formula
for i, w in enumerate([20, 7, 7, 26, 9, 34, 70, 26], 1):
    ws.column_dimensions[get_column_letter(i)].width = w
ws.auto_filter.ref = f"A1:H{ws.max_row}"
wb.save(os.path.join(HERE, "la28-schedule.xlsx"))
print(ws.max_row - 1, "rows")
