#!/usr/bin/env python3
"""The College Agate: every NCAA sport in season, the polls, the week's big games,
reigning champions in every sport and the 2026-27 championship calendar (nicholasncarr.com/college/).

ESPN public scoreboard and rankings JSON for live data; college/data.json holds the champions and
championship calendar, checked against NCAA.com and NCAA.org (date in data.json). Stdlib only.
Run: python3 college/build.py   (AGATE_OFFLINE=1 builds the shell without fetching)
"""
import datetime as dt, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "agatekit"))
from kit import *  # noqa

HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, "data.json")))

# key: (title, espn path, extra query, days back, days ahead, keep)  keep: "ranked" = only games with an AP team
LIVE = {
    "mbb": ("Men's Basketball", "basketball/mens-college-basketball", "&groups=50", 1, 2, "ranked"),
    "wbb": ("Women's Basketball", "basketball/womens-college-basketball", "&groups=50", 1, 2, "ranked"),
    "fbs": ("Football (FBS)", "football/college-football", "&groups=80", 1, 7, "all"),
    "fcs": ("Football (FCS)", "football/college-football", "&groups=81", 1, 7, "all"),
    "vb": ("Volleyball", "volleyball/womens-college-volleyball", "", 1, 7, "all"),
    "msoc": ("Men's Soccer", "soccer/usa.ncaa.m.1", "", 1, 1, "all"),
    "mhk": ("Men's Hockey", "hockey/mens-college-hockey", "", 1, 1, "all"),
    "whk": ("Women's Hockey", "hockey/womens-college-hockey", "", 1, 1, "all"),
}
REQ = {}
for k, (_, path, q, back, ahead, _) in LIVE.items():
    for o in range(-back, ahead + 1):
        d = TODAY + dt.timedelta(days=o)
        REQ[f"sb|{k}|{ymd(d)}"] = f"{SITE}{path}/scoreboard?limit=500{q}&dates={ymd(d)}"
REQ["rk|mbb"] = SITE + "basketball/mens-college-basketball/rankings"
REQ["rk|wbb"] = SITE + "basketball/womens-college-basketball/rankings"
REQ["rk|fb"] = SITE + "football/college-football/rankings"
# Finals still to come: if ESPN shows the game as played, the champion is filled in from it.
PENDING = {}
for _, rows in D["seasons"]:
    for r in rows:
        if len(r) > 3:
            p = r[3]; day = dt.date.fromisoformat(p["date"])
            if day <= TODAY:
                key = f"fin|{r[0]}"
                PENDING[r[0]] = key
                REQ[key] = f'{SITE}{p["path"]}/scoreboard?limit=500{"&groups=%d" % p["groups"] if p.get("groups") else ""}&dates={ymd(day)}'
RES = fetch_all(REQ)

POLL = {"mbb": "AP Top 25", "wbb": "AP Top 25", "fb": "Playoff Committee Rankings"}
RANKS, POLLS = {}, {}
for k, want in POLL.items():
    for rk in (RES.get(f"rk|{k}") or {}).get("rankings", []) or []:
        if (rk.get("name") or "") != want:
            continue
        rows = []
        for r in rk.get("ranks", []) or []:
            t = r.get("team") or {}
            tid = str(t.get("id", ""))
            RANKS.setdefault(k, {})[tid] = r.get("current")
            rows.append(dict(rk=r.get("current"), prev=r.get("previous"), id=tid,
                             name=t.get("location") or t.get("nickname") or t.get("name") or "",
                             rec=r.get("recordSummary") or "", pts=r.get("points"), fpv=r.get("firstPlaceVotes")))
        POLLS[k] = dict(rows=sorted(rows, key=lambda x: x["rk"] or 99),
                        date=(rk.get("headline") or rk.get("shortHeadline") or rk.get("date") or ""))
        break


def games(k):
    _, _, _, _, _, keep = LIVE[k]
    gs = [parse_game(ev, max_seed=25) for ev in events(v for kk, v in RES.items() if kk.startswith(f"sb|{k}|"))]
    gs = [g for g in gs if len(g["teams"]) == 2]
    rk = RANKS.get("fb" if k == "fbs" else k, {})
    for g in gs:
        for t in g["teams"]:
            r = rk.get(t["id"]) if k in ("mbb", "wbb", "fbs") else t.get("rank")
            t["seed"] = str(r) if r and (not str(r).isdigit() or int(r) <= 25) else ""
    if keep == "ranked":
        gs = [g for g in gs if any(t["seed"] for t in g["teams"]) or is_om(g)]
    return sorted(gs, key=lambda g: g["when"])


def rel_label(d0):
    rel = (d0 - TODAY).days
    return ("Today, " if rel == 0 else "Yesterday, " if rel == -1 else "Tomorrow, " if rel == 1 else "") + wmd(d0)


def day_blocks(title, gs, max_ahead=99):
    out = []
    for d0 in sorted({g["when"].date() for g in gs}):
        if (d0 - TODAY).days > max_ahead: continue
        dg = [g for g in gs if g["when"].date() == d0]
        out.append(blk(f"{title}: {rel_label(d0)}", "".join(game_line(g, show_date=False, extra=g["head"] or "") for g in dg)))
    return out


def poll_table(k, title):
    p = POLLS.get(k)
    if not p or not p["rows"]:
        return note(title, "The poll fills in from ESPN on the next hourly build." if OFFLINE else "ESPN has no poll posted right now.")
    rows, om = [], set()
    for i, r in enumerate(p["rows"][:25]):
        mv = ""
        if r["prev"] and r["rk"] and r["prev"] != r["rk"]:
            mv = f'{"+" if r["prev"] > r["rk"] else "-"}{abs(r["prev"] - r["rk"])}'
        elif not r["prev"]:
            mv = "new"
        rows.append([str(r["rk"]), e_(r["name"]) + (f' <span class="note">({r["fpv"]})</span>' if r["fpv"] else ""), e_(r["rec"]), mv])
        if r["id"] == OLE_MISS_ID: om.add(i)
    return table(title, ["#", "Team", "Rec", "Mv"], rows, cls="rank", om_rows=om)


def final_result(sport):
    """Champion line from ESPN once a pending final has been played."""
    key = PENDING.get(sport)
    if not key: return ""
    gs = [parse_game(ev) for ev in (RES.get(key) or {}).get("events", []) or []]
    done = [g for g in gs if g["state"] == "post" and len(g["teams"]) == 2]
    if len(done) != 1:  # the final is the only game that day in these feeds; anything else is ambiguous
        return ""
    a, h = done[0]["teams"]
    w, l = (a, h) if a.get("win") or (not h.get("win") and (a.get("score") or 0) > (h.get("score") or 0)) else (h, a)
    return f'<b>{e_(w["name"] or "")} (2026)</b>, {w.get("score")}-{l.get("score")} over {e_(l["name"] or "")}'


SECTIONS, PRINT = [], []

# --- this week
wk, wk_print = [], []
cal_next = [r for r in D["calendar"] if dt.date.fromisoformat(r[1] or r[0]) >= TODAY and dt.date.fromisoformat(r[0]) <= TODAY + dt.timedelta(days=10)]
def cal_line(r):
    a = dt.date.fromisoformat(r[0]); b = dt.date.fromisoformat(r[1]) if r[1] else None
    when_ = md(a) + (f"-{md(b) if b.month != a.month else b.day}" if b else "")
    site = f' <span class="note">{e_(r[3])}</span>' if r[3] else ""
    return f'<div class="ln g" data-t="{e_(r[2])}"><span>{e_(r[2])}{site}</span><span>{when_}</span></div>'


if cal_next:
    wk.append(blk("Championships, next 10 days", "".join(cal_line(r) for r in cal_next)))
    wk_print.append(wk[-1])
om_lines = []
for k in ("mbb", "wbb", "fbs"):
    for g in games(k):
        if is_om(g): om_lines.append(game_line(g, extra=LIVE[k][0]))
for k, lab in (("mbb", "Men's basketball"), ("wbb", "Women's basketball"), ("fb", "Football")):
    r = RANKS.get(k, {}).get(OLE_MISS_ID)
    if r: om_lines.insert(0, f'<div class="g om" data-t="Ole Miss">{lab}: No. {r} ({"CFP" if k == "fb" else "AP"})</div>')
if om_lines:
    wk.insert(0, blk("Ole Miss", "".join(om_lines), "om-blk"))
    wk_print.insert(0, wk[0])
for k in ("fbs", "fcs", "vb", "msoc", "mhk", "whk"):
    wk += day_blocks(LIVE[k][0], games(k))
    wk_print += day_blocks(LIVE[k][0], games(k), max_ahead=2 if k in ("mhk", "whk") else 7)
if not wk:
    wk.append(note("This week", "Live games fill in from ESPN on the next hourly build."))
SECTIONS.append(("week", "This Week", "".join(wk)))
PRINT.append(("week", "This Week", "".join(wk_print)))

# --- basketball: polls and ranked games
for k in ("mbb", "wbb"):
    title = LIVE[k][0]
    gs = games(k)
    parts = [poll_table(k, "AP Top 25")] + day_blocks("Ranked games", gs)
    if not gs and not OFFLINE:
        parts.append(note("Ranked games", "No games involving AP Top 25 teams from yesterday through the next two days."))
    SECTIONS.append((k, title, "".join(parts)))
    PRINT.append((k, title, "".join([poll_table(k, "AP Top 25")] + day_blocks("Ranked games", [g for g in gs if g["when"].date() >= TODAY], max_ahead=1))))

# --- football: CFP rankings and the postseason
fb = [poll_table("fb", "Playoff committee rankings"),
      facts("Postseason", [(n, e_(t)) for n, t in D["notes"] if n in ("Football playoff", "Heisman")])]
SECTIONS.append(("fb", "Football", "".join(fb)))

# --- champions and what's next, by season
def champ_line(r, with_next=True):
    won = final_result(r[0])
    nxt = "Season complete" if won and len(r) > 3 else r[2]
    tail = f' <span class="note">· {e_(nxt)}</span>' if with_next and nxt else ""
    return f'<div class="fact g" data-t="{e_(r[0] + " " + r[1])}"><b>{e_(r[0])}</b> {won or e_(r[1])}{tail}</div>'
SECTIONS.append(("champs", "Champions, Every Sport", "".join(blk(season, "".join(champ_line(r) for r in rows)) for season, rows in D["seasons"])))
PRINT.append(("champs", "Champions, Every Sport", "".join(blk(season, "".join(champ_line(r, False) for r in rows)) for season, rows in D["seasons"])))

# --- the championship calendar
later = [r for r in D["calendar"] if dt.date.fromisoformat(r[1] or r[0]) >= TODAY]
SECTIONS.append(("cal", "Championship Calendar", "".join([
    blk("2026-27 championships", "".join(cal_line(r) for r in later)),
    facts("Worth knowing", [(n, e_(t)) for n, t in D["notes"]]),
])))
PRINT.append(("cal", "Championship Calendar", blk("Coming up", "".join(cal_line(r) for r in later[:22]))))

page(HERE, "The College Agate", "The Agate Page · NCAA sports, every season", SECTIONS,
     "<b>Sources.</b> Polls, rankings, scores, schedules and TV: ESPN public data, rebuilt every hour. "
     f"Champions and championship dates, as of {e_(D['as_of'])}: " + "; ".join(e_(s) for s in D["sources"]) + ". "
     "Small numbers are AP Top 25 ranks (football: playoff committee rankings; hockey and soccer: ESPN ranks). "
     "Ole Miss is marked in yellow. Times Central.",
     lede="The polls, this week's big games and finals, the reigning champion in every NCAA sport, and every 2026-27 championship date.",
     filter_hint="Find a school or sport…", pdf="college-agate", pdf_sections=PRINT)
