#!/usr/bin/env python3
"""The Bracket Agate: the 2027 NCAA basketball tournaments, men's and women's (nicholasncarr.com/madness/).

Until Selection Sunday (March 14, 2027): the dates and sites, and the AP polls. From then on: every region,
seed and score by round, from ESPN's scoreboard. Stdlib only; rebuilt by the hourly site build.
AGATE_OFFLINE=1 builds the shell without fetching.
"""
import datetime as dt, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "agatekit"))
from kit import *  # noqa

HERE = os.path.dirname(os.path.abspath(__file__))
D = dt.date
MBB, WBB = "basketball/mens-college-basketball", "basketball/womens-college-basketball"
T_START, T_END = D(2027, 3, 16), D(2027, 4, 5)
REQ = {"rk|m": SITE + MBB + "/rankings", "rk|w": SITE + WBB + "/rankings"}
if TODAY >= D(2027, 3, 13):
    for key, path in (("m", MBB), ("w", WBB)):
        for d in days(T_START, min(T_END, TODAY + dt.timedelta(days=4))):
            REQ[f"sb|{key}|{ymd(d)}"] = f"{SITE}{path}/scoreboard?limit=500&groups=50&dates={ymd(d)}"
RES = fetch_all(REQ)

ROUNDS = ["First Four", "1st Round", "2nd Round", "Sweet 16", "Elite 8", "Final Four", "National Championship"]
ROUND_TITLE = {"First Four": "First Four", "1st Round": "First round", "2nd Round": "Second round", "Sweet 16": "Sweet 16",
               "Elite 8": "Elite Eight", "Final Four": "Final Four", "National Championship": "Championship"}
SLOT = {1: 0, 16: 0, 8: 1, 9: 1, 5: 2, 12: 2, 4: 3, 13: 3, 6: 4, 11: 4, 3: 5, 14: 5, 7: 6, 10: 6, 2: 7, 15: 7}


def classify(head):
    """'Men's Basketball Championship - East Region - 2nd Round' -> (region, round). None if not the NCAA tournament."""
    h = head or ""
    if "Basketball Championship" not in h or re.search(r"\bNIT\b|Invitation|CBI|Crown|Division I[I]", h):
        return None
    parts = [p.strip() for p in re.split(r"\s+-\s+", h)]
    region = next((p for p in parts if re.search(r"Region", p)), "")
    region = re.sub(r"\s*Region(al)?\b", "", region).strip() or region
    low = h.lower()
    rnd = ("First Four" if "first four" in low else "National Championship" if "national championship" in low or "championship game" in low
           else "Final Four" if "final four" in low else "Elite 8" if "elite" in low else "Sweet 16" if "sweet" in low
           else "2nd Round" if "2nd round" in low or "second round" in low else "1st Round" if "1st round" in low or "first round" in low else None)
    return (region, rnd) if rnd else None


def tourney(key):
    out = []
    for ev in events(v for k, v in RES.items() if k.startswith(f"sb|{key}|")):
        c = ev["competitions"][0]
        cl = classify(headline(c))
        if not cl: continue
        g = parse_game(ev, max_seed=16)
        g["region"], g["round"] = cl
        out.append(g)
    return out


def slot(g):
    ss = [int(t["seed"]) for t in g["teams"] if t["seed"].isdigit()]
    return min(SLOT.get(s, 9) for s in ss) if ss else 9


def bracket(key, label, regions_info, ff_info):
    gs = tourney(key)
    parts = []
    if not gs:
        return None
    ff = [g for g in gs if g["round"] == "First Four"]
    if ff:
        parts.append(blk("First Four", "".join(game_line(g, extra=g["region"]) for g in sorted(ff, key=lambda g: g["when"]))))
    regions = sorted({g["region"] for g in gs if g["round"] not in ("First Four", "Final Four", "National Championship") and g["region"]})
    for rg in regions:
        body = ""
        for rd in ROUNDS[1:5]:
            rg_g = sorted([g for g in gs if g["region"] == rg and g["round"] == rd], key=lambda g: (slot(g), g["when"]))
            if rg_g:
                body += f'<div class="note">{e_(ROUND_TITLE[rd])}</div>' + "".join(game_line(g) for g in rg_g)
        site = regions_info.get(rg, "")
        parts.append(blk(f"{rg} Region" + (f" · {site}" if site else ""), body))
    last = sorted([g for g in gs if g["round"] in ("Final Four", "National Championship")], key=lambda g: g["when"])
    if last:
        parts.append(blk(f"Final Four · {ff_info}", "".join(game_line(g) for g in last)))
    return "".join(parts)


def poll(key, sport):
    out = []
    for rk in (RES.get(f"rk|{key}") or {}).get("rankings", []) or []:
        if rk.get("name") != "AP Top 25": continue
        rows, om = [], set()
        for i, r in enumerate(rk.get("ranks", []) or []):
            t = r.get("team") or {}
            if str(t.get("id")) == OLE_MISS_ID: om.add(i)
            rows.append([str(r.get("current")), e_(t.get("location") or t.get("name") or ""), e_(r.get("recordSummary") or "")])
        if rows:
            out.append(table(f"{sport}: AP Top 25 now", ["", "Team", "Rec"], rows, "rank", om_rows=om))
    return "".join(out)


MEN_REG = {"South": "San Antonio, March 25 & 27", "West": "Los Angeles, March 25 & 27",
           "Midwest": "Kansas City, March 26 & 28", "East": "New York, March 26 & 28"}
SECTIONS = []
SECTIONS.append(("dates", "Dates and Sites", "".join([
    facts("Men's tournament", [
        ("Selection Sunday", "March 14"),
        ("First Four", "March 16-17, Dayton, Ohio, and Wichita, Kan."),
        ("First and second rounds", "March 18 & 20: Pittsburgh, Omaha, Fort Worth, Spokane. March 19 & 21: Charlotte, Minneapolis, Louisville, Sacramento"),
        ("Regionals", "South, San Antonio, and West, Los Angeles, March 25 & 27; Midwest, Kansas City, and East, New York (Madison Square Garden), March 26 & 28"),
        ("Final Four", "Ford Field, Detroit: semifinals Sat., April 3; final Mon., April 5")]),
    facts("Women's tournament", [
        ("First and second rounds", "On the campuses of the top 16 seeds, the weekend after Selection Sunday"),
        ("Regionals", "Philadelphia (Xfinity Mobile Arena) and Las Vegas (T-Mobile Arena), March 26-29"),
        ("Final Four", "Nationwide Arena, Columbus, Ohio: semifinals Fri., April 2; final Sun., April 4")]),
    note("How it fills in", "Sixty-eight teams a side. When the brackets come out on Selection Sunday, every region appears here "
         "with seeds and tip times, then the scores, round by round, rebuilt every hour."),
])))
for key, sport, reg, ffi in (("m", "Men's", MEN_REG, "Detroit, April 3 & 5"), ("w", "Women's", {}, "Columbus, April 2 & 4")):
    b = bracket(key, sport, reg, ffi)
    if b:
        SECTIONS.append((key + "br", f"{sport} Bracket", b))
# Both polls share one section so they sit side by side across the width.
polls = "".join(poll(key, sport) for key, sport in (("m", "Men"), ("w", "Women")))
if polls and TODAY < D(2027, 3, 15):
    SECTIONS.append(("poll", "The Polls", polls + note("Seeding", "The committee seeds from its own S-curve, not the poll; "
                                                         "the poll is a guide to who is on the top lines.")))
if not any(s[0] == "poll" or s[0].endswith("br") for s in SECTIONS):
    SECTIONS.append(("poll", "The Polls", note("Polls pending", "The AP polls fill in from ESPN on the next hourly build.")))

page(HERE, "The Bracket Agate", "The Agate Page · NCAA basketball tournaments, men's and women's", SECTIONS,
     "<b>Sources.</b> Brackets, seeds, scores, times, TV and polls: ESPN public data, rebuilt every hour. Dates and sites: the NCAA. "
     "Seeds in small type. Ole Miss is marked in yellow. Times Central.",
     lede="March Madness on one sheet. The dates and sites now; from Selection Sunday, March 14, every region, seed and score.",
     filter_hint="Find a team…", pdf="bracket-agate")
