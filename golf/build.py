#!/usr/bin/env python3
"""The Golf Agate: every tour's latest leaderboard (live from ESPN), the December slate, world rankings,
the 2027 majors with countdowns, the early-2027 PGA Tour and LPGA schedules and 2026 in review
(nicholasncarr.com/golf/). Rebuilt hourly by site.yml; schedules and rankings in golf/data.json.
Run: python3 golf/build.py   (AGATE_OFFLINE=1 builds the shell without fetching)
"""
import datetime as dt, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "agatekit"))
from pro import *  # noqa

HERE = os.path.dirname(os.path.abspath(__file__))
TOURS = [("pga", "PGA Tour"), ("lpga", "LPGA"), ("eur", "DP World Tour"), ("liv", "LIV Golf"), ("champions-tour", "PGA Tour Champions")]
RES = fetch_all({k: f"{SITE}golf/{k}/scoreboard" for k, _ in TOURS})
DATA = load_json(os.path.join(HERE, "data.json"))


def dparse(s):
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except Exception:
        return None


def span(a, b):
    a, b = dparse(a), dparse(b)
    if not a:
        return ""
    if not b or b == a:
        return md(a)
    if a.month == b.month:
        return f"{md(a)}-{b.day}"
    return f"{md(a)}-{md(b)}"


def score_s(c):
    s = c.get("score")
    if isinstance(s, dict):
        s = s.get("displayValue") or s.get("value")
    s = "" if s is None else str(s)
    return "E" if s in ("0", "E", "+0") else s


def to_par(s):
    try:
        return 0 if s == "E" else int(str(s).replace("+", ""))
    except Exception:
        return None


def leaderboard(key, tour):
    d = RES.get(key) or {}
    evs = d.get("events") or []
    if not evs:
        return None, None
    # prefer an event in progress, else the most recent finished one, else the next
    def st(ev):
        return ((ev.get("status") or {}).get("type") or {}).get("state") or (((ev.get("competitions") or [{}])[0].get("status") or {}).get("type") or {}).get("state")
    ev = next((e for e in evs if st(e) == "in"), None) or next((e for e in evs if st(e) == "post"), None) or evs[0]
    state = st(ev)
    name = ev.get("name") or ev.get("shortName") or ""
    when = span((ev.get("date") or "")[:10], (ev.get("endDate") or "")[:10])
    comp = (ev.get("competitions") or [{}])[0]
    rows = []
    for c in comp.get("competitors") or []:
        a = c.get("athlete") or {}
        who = a.get("displayName") or a.get("shortName") or ""
        if not who:
            continue
        rounds = [str(int(x["value"])) for x in (c.get("linescores") or []) if isinstance(x, dict) and isinstance(x.get("value"), (int, float)) and x.get("value") > 50]
        pos = ((c.get("status") or {}).get("position") or {}).get("displayName") or ""
        thru = (c.get("status") or {}).get("thru")
        rows.append(dict(order=num(c.get("order")) or 999, who=who, ctry=((a.get("flag") or {}).get("alt") or ""), score=score_s(c),
                         rounds=rounds, pos=pos, thru=thru))
    rows.sort(key=lambda r: (r["order"], to_par(r["score"]) if to_par(r["score"]) is not None else 99))
    if rows and not any(r["pos"] for r in rows):  # positions from scores, with ties
        last, place = None, 0
        for i, r in enumerate(rows):
            if r["score"] != last:
                place, last = i + 1, r["score"]
            r["pos"] = str(place)
        counts = {}
        for r in rows:
            counts[r["pos"]] = counts.get(r["pos"], 0) + 1
        for r in rows:
            if counts[r["pos"]] > 1:
                r["pos"] = "T" + r["pos"]
    status = ((ev.get("status") or {}).get("type") or {}).get("detail") or ""
    head = f"{tour}: {name}"
    end = dparse((ev.get("endDate") or ev.get("date") or "")[:10])
    if end and (TODAY - end).days > 30:
        return None, None  # the tour is between seasons; its schedule is below
    if state == "pre" or not rows or all(not r["score"] for r in rows):
        if state != "pre":
            return None, None  # nothing to show yet from a finished event
        return head, note(head, e_(when) + (f". {e_(status)}" if status else "") + ". Tee times and the field post here once the event starts.")
    n = 12 if state == "post" else 20
    lines = []
    for r in rows[:n]:
        rd = "-".join(r["rounds"])
        thru = f' <span class="note">thru {r["thru"]}</span>' if state == "in" and r["thru"] not in (None, "", 18, "18", "F") else ""
        lines.append(f'<div class="ln g" data-t="{e_(r["who"] + " " + r["ctry"])}"><span><span class="seed">{e_(r["pos"])}</span>{e_(r["who"])}{thru}</span>'
                     f'<span>{e_(rd)}{" " if rd else ""}<b>{e_(r["score"])}</b></span></div>')
    sub = f'<div class="note">{e_(when)}{" · " + e_(status) if status else ""}</div>'
    return head, blk(head, sub + "".join(lines))


boards = []
for k, t in TOURS:
    h, b = leaderboard(k, t)
    if b:
        boards.append(b)
if not boards:
    boards = [note("Leaderboards", "Leaderboards fill in from ESPN on the next hourly build.")]


def ev_lines(items, show_winner=True, future_only=False, n=40):
    """One fact line per event: date, event (bold if still to come), course and place, then winner or note."""
    out = []
    for it in sorted(items or [], key=lambda x: x.get("start", "")):
        b = dparse(it.get("end")) or dparse(it.get("start"))
        if future_only and b and b < TODAY:
            continue
        done = b is not None and b < TODAY
        ev = e_(it.get("event", ""))
        where = ", ".join(x for x in (it.get("course"), it.get("place")) if x)
        w = it.get("winner") if show_winner else ""
        extra = f" <b>Won:</b> {e_(w)}" if w else (f' <span class="note">{e_(it.get("note"))}</span>' if it.get("note") else "")
        out.append(f'<div class="fact g" data-t="{e_(it.get("event", "") + " " + where)}"><span class="dt">{e_(span(it.get("start"), it.get("end")))}</span> '
                   f'{ev}{", <span class=tv>" + e_(where.rstrip(".")) + "</span>" if where else ""}.{extra}</div>')
        if len(out) >= n:
            break
    return "".join(out)


def sched_lines(items):
    """The 2027 schedule, one event to a line: dates, event, place; the course and any note show on hover."""
    out = []
    for it in sorted(items or [], key=lambda x: x.get("start", "")):
        b = dparse(it.get("end")) or dparse(it.get("start"))
        if b and b < TODAY:
            continue
        tip = " · ".join(x for x in (it.get("course"), it.get("place"), it.get("note")) if x)
        note = f' <span class="note">({e_(it["note"])})</span>' if it.get("note") else ""
        out.append(f'<div class="fact g one" title="{e_(tip)}" data-t="{e_(it.get("event", "") + " " + tip)}">'
                   f'<span class="dt">{e_(span(it.get("start"), it.get("end")))}</span> {e_(it.get("event", ""))}, '
                   f'<span class="tv">{e_((it.get("place") or "").rstrip("."))}</span>{note}</div>')
    return "".join(out)


ONE_CSS = """
.fact.one{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#sched .cols{column-width:340px}
"""


def majors():
    out = []
    for it in sorted(DATA.get("majors_2027") or [], key=lambda x: x.get("start", "")):
        a = dparse(it.get("start"))
        cd = f' <span class="note">({(a - TODAY).days} days)</span>' if a and a >= TODAY else ""
        where = ", ".join(x for x in (it.get("course"), it.get("place")) if x)
        tour = it.get("tour", "")
        out.append(f'<div class="fact g" data-t="{e_(it.get("event", "") + " " + where + " " + tour)}"><span class="dt">{e_(span(it.get("start"), it.get("end")))}</span> '
                   f'{e_(it.get("event", ""))}{" (" + e_(tour) + ")" if tour and tour != "Men" else ""}, <span class="tv">{e_(where)}</span>{cd}</div>')
    return "".join(out)


def ranking(key, title):
    r = DATA.get(key) or {}
    lst = r.get("list") or []
    if not lst:
        return ""
    asof = dparse(r.get("as_of"))
    return table(f"{title}" + (f" ({md(asof)})" if asof else ""), ["#", "Player", "Ctry"],
                 [[x.get("rank", ""), e_(x.get("name", "")), e_(x.get("country", ""))] for x in lst], cls="rank")


SECTIONS = []
SECTIONS.append(("now", "Leaderboards", "".join(boards)))
dec = ev_lines(DATA.get("dec_2026"))
if dec:
    SECTIONS.append(("dec", "December", blk("The rest of 2026", dec)))
SECTIONS.append(("rank", "World Rankings", ranking("owgr_top20", "Official World Golf Ranking") + ranking("rolex_top10", "Rolex Women's World Ranking")))
SECTIONS.append(("majors", "The 2027 Majors", blk("Majors and team events", majors())))
SECTIONS.append(("sched", "2027 Schedules", blk("PGA Tour, January to the Masters", sched_lines(DATA.get("pga_2027_early")))
                 + blk("LPGA, to the Chevron", sched_lines(DATA.get("lpga_2027_early")))
                 + note("No Hawaii swing", "The PGA Tour dropped its two Hawaii events for 2027, so the season starts at La Quinta; "
                        "the Sony Open at Waialae is now a PGA Tour Champions stop and the Sentry moved to Torrey Pines.")))
rev = DATA.get("season_2026") or []
if rev:
    SECTIONS.append(("review", "2026 in Review", blk("Champions", "".join(f'<div class="fact g" data-t="{e_(x)}">{e_(x)}</div>' for x in rev))))

page(HERE, "The Golf Agate", "The Agate Page · Golf, every tour", SECTIONS,
     "<b>Sources.</b> Leaderboards: ESPN public data, rebuilt every hour. Schedules, majors, rankings and the 2026 review: "
     f"PGA Tour, LPGA, DP World Tour, OWGR and Rolex Rankings sites, checked as of {DATA.get('as_of', '')}. "
     "Bold events are still to come. Times Central.",
     lede="The latest leaderboard on every major tour, the rest of December, the world rankings, the 2027 majors with countdowns and the early-season schedules.",
     filter_hint="Find a player, event or course…", pdf="golf-agate", extra_css=ONE_CSS)
