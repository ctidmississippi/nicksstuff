#!/usr/bin/env python3
"""The Olympic Agate: the road to LA28 and the 2030 French Alps. Countdowns, the next 90 days in Olympic sports,
every 2027 world championship (summer and winter), the Games ahead, the key dates and the last two medal tables
(nicholasncarr.com/olympics/). Date-driven: rebuilt hourly by site.yml, so countdowns tick and past events drop.
Data in olympics/data.json (IOC, LA28 and federation sites).
Run: python3 olympics/build.py
"""
import datetime as dt, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "agatekit"))
from pro import *  # noqa

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = load_json(os.path.join(HERE, "data.json"))
GAMES = DATA.get("games") or []


def days_to(s):
    d = dparse(s)
    return (d - TODAY).days if d else None


# --- countdowns
cd = []
for g in sorted(GAMES, key=lambda g: g.get("start", "")):
    n = days_to(g.get("start"))
    e = dparse(g.get("end"))
    if n is None or (e and e < TODAY):
        continue
    cd.append(f'<div class="ln g" data-t="{e_(g.get("name", "") + " " + g.get("city", ""))}"><span><b>{e_(g.get("name", ""))}</b> '
              f'<span class="tv">{e_(span(g.get("start"), g.get("end")))}</span></span><span><b>{n:,}</b> days</span></div>')
countdown = blk("Days to go", "".join(cd))

# --- next 90 days in Olympic sport
items = []
for s in DATA.get("in_season") or []:
    for ev in s.get("events") or []:
        items.append((ev.get("start"), ev.get("end"), s.get("sport", ""), f'{ev.get("what", "")}, {ev.get("place", "")}', ev.get("confirmed")))
for w in DATA.get("worlds_2027") or []:
    if w.get("start"):
        items.append((w.get("start"), w.get("end"), w.get("sport", ""), f'{w.get("event", "")}, {w.get("city", "")}', w.get("confirmed")))
for k in DATA.get("key_dates") or []:
    items.append((k.get("date"), k.get("date"), "", k.get("what", ""), k.get("confirmed")))
seen, soon = set(), []
sports_on = {}
for a, b, sport, what, conf in items:
    if sport:
        sports_on.setdefault(a, set()).add(sport.split()[0].lower().strip(":,"))
for a, b, sport, what, conf in sorted(items, key=lambda x: (x[0] or "", not x[2])):
    da, db = dparse(a), dparse(b) or dparse(a)
    if not da or not db or db < TODAY or (da - TODAY).days > 90:
        continue
    if not sport and sports_on.get(a, set()) & {w.lower().replace("'s", "").strip(":,()") for w in what.split()}:
        continue  # a key date that repeats a championship listed the same day
    k = (a, (sport or what).split()[0].lower().strip(":,"))
    if k in seen:
        continue  # the same championship from two lists
    seen.add(k)
    live = da <= TODAY <= db
    soon.append(dated_line(a, b, (f"{e_(sport)}: " if sport else "") + e_(what),
                           (' <span class="live">ON NOW</span>' if live else "") + (' <span class="note">(tentative)</span>' if conf is False else ""),
                           f"{sport} {what}"))


# --- 2027 worlds
def worlds(season, notes=True):
    rows, undated = [], []
    for w in sorted([w for w in DATA.get("worlds_2027") or [] if w.get("season") == season], key=lambda w: w.get("start") or "9"):
        place = ", ".join(x for x in (w.get("city"), w.get("country")) if x)
        q = ' <span class="seed">Q</span>' if w.get("la28_qualifier") else ""
        nt = clean(w.get("note")) if notes else ""
        if not w.get("start"):
            undated.append(f'{e_(w.get("sport", ""))} ({e_(w.get("city") or place)})')
            continue
        rows.append(dated_line(w.get("start"), w.get("end"), e_(w.get("sport", "")),
                               f'{q}, <span class="tv">{e_(place)}</span>' + tent(w) + (f' <span class="note">{e_(nt)}</span>' if nt else ""),
                               f'{w.get("sport", "")} {w.get("event", "")} {place}'))
    out = "".join(rows)
    if undated:
        out += f'<div class="note">Dates still to be set: {"; ".join(undated)}.</div>'
    return out


def games_blocks(limit=None):
    out = []
    for g in GAMES:
        e = dparse(g.get("end"))
        if e and e < TODAY:
            continue
        fs = (g.get("facts") or [])[:limit] if limit else (g.get("facts") or [])
        out.append(blk(f'{g.get("name", "")}, {span(g.get("start"), g.get("end"))}',
                       "".join(f'<div class="fact g" data-t="{e_(g.get("name", "") + " " + f)}">{e_(f)}</div>' for f in fs if clean(f))))
    return "".join(out)


def medals(key, title, n=15):
    rows = (DATA.get(key) or [])[:n]
    if not rows:
        return ""
    body = [[e_(r.get("noc", "")), r.get("g", ""), r.get("s", ""), r.get("b", ""), f'<b>{(r.get("g") or 0) + (r.get("s") or 0) + (r.get("b") or 0)}</b>'] for r in rows]
    om = {i for i, r in enumerate(rows) if r.get("noc") in ("United States", "USA")}
    return table(title, ["Nation", "G", "S", "B", "Tot"], body, cls="pro", om_rows=om)


road = []
for _k in sorted(DATA.get("key_dates") or [], key=lambda k: k.get("date", "")):
    _d = dparse(_k.get("date"))
    if _d and _d >= TODAY:
        road.append((md(_d) + (f", {_d.year}" if _d.year > TODAY.year + (1 if TODAY.month == 12 else 0) else ""),
                     e_(_k.get("what", "")) + tent(_k)))
road = road[:30]
SECTIONS = [
    ("now", "Now and Next", countdown + (blk("The next 90 days", "".join(soon)) if soon else "")),
    ("winter", "2027 Winter Worlds", blk("Winter world championships", worlds("winter"))),
    ("summer", "2027 Summer Worlds", blk("Summer world championships", worlds("summer"))
     + note("Q", "Q marks a championship that hands out LA28 places or ranking points toward them.")),
    ("games", "The Games Ahead", games_blocks()),
    ("road", "The Road to LA28", facts("Key dates", road) if road else ""),
    ("medals", "Medal Tables", medals("medals_2026", "Milano Cortina 2026 (top 15)")
     + (note("Team USA, 2026", e_(DATA["usa_2026"])) if DATA.get("usa_2026") else "") + medals("medals_2024", "Paris 2024 (top 15)")),
]
PRINT = [("now", "Now and Next", countdown + (blk("The next 90 days", "".join(soon[:28])) if soon else "")),
         ("winter", "2027 Winter Worlds", blk("Winter world championships", worlds("winter", False))),
         ("summer", "2027 Summer Worlds", blk("Summer world championships (Q: LA28 qualifier)", worlds("summer", False))),
         ("games", "The Games Ahead", games_blocks(3)),
         ("road", "The Road to LA28", facts("Key dates", road[:14]) if road else ""),
         ("medals", "Medal Tables", medals("medals_2026", "Milano Cortina 2026", 10) + medals("medals_2024", "Paris 2024", 10))]

page(HERE, "The Olympic Agate", "The Agate Page · The road to LA28 and the French Alps", SECTIONS,
     "<b>Sources.</b> IOC, LA28, Milano Cortina and international federation sites (World Aquatics, World Athletics, FIS, IBU, ISU, "
     f"IBSF, FIL, World Curling, UCI, BWF, IJF and others), checked as of {DATA.get('as_of', '')}. Countdowns and the "
     "next-90-days list update every hour; finished events lose their bold. Dates are local to the host.",
     lede="Every world championship in every Olympic sport in 2027, what's on in the next 90 days, the countdowns to LA28 and the 2030 Winter Games, and the last two medal tables.",
     filter_hint="Find a sport, city or nation…", pdf="olympic-agate", pdf_sections=PRINT)
