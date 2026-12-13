#!/usr/bin/env python3
"""The Playoff Agate: College Football Playoff and NFL playoffs on one sheet (nicholasncarr.com/playoffs/).

ESPN public scoreboard and standings JSON -> playoffs/index.html. Stdlib only; rebuilt by the hourly site build.
Run: python3 playoffs/build.py   (AGATE_OFFLINE=1 builds the shell without fetching)
"""
import datetime as dt, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "agatekit"))
from kit import *  # noqa

HERE = os.path.dirname(os.path.abspath(__file__))
D = dt.date
CFB = SITE + "football/college-football/scoreboard?limit=300&groups=80&dates="
NFL = SITE + "football/nfl/scoreboard?limit=100"
NFL_POST = [D(2027, 1, 16), D(2027, 1, 17), D(2027, 1, 18), D(2027, 1, 23), D(2027, 1, 24), D(2027, 1, 31), D(2027, 2, 14)]
ROUND_OF = {D(2027, 1, 16): "Wild Card", D(2027, 1, 17): "Wild Card", D(2027, 1, 18): "Wild Card",
            D(2027, 1, 23): "Divisional", D(2027, 1, 24): "Divisional", D(2027, 1, 31): "Conference Championships",
            D(2027, 2, 14): "Super Bowl LXI"}

REQ = {f"cfp|{ymd(d)}": CFB + ymd(d) for d in days(D(2026, 12, 17), D(2027, 1, 26))}
REQ["nfl|week"] = NFL
for d in NFL_POST:
    REQ[f"nflpost|{ymd(d)}"] = NFL + "&dates=" + ymd(d)
REQ["nfl|stand"] = STAND + "football/nfl/standings"
RES = fetch_all(REQ)

SECTIONS = []

# ---------- key dates ----------
SECTIONS.append(("dates", "Key Dates", "".join([
    facts("College Football Playoff", [
        ("First round", "Fri.-Sat., Dec. 18-19, on campus"),
        ("Quarterfinals", "Wed., Dec. 30, and Fri., Jan. 1"),
        ("Semifinals", "Thurs.-Fri., Jan. 14-15"),
        ("Championship", "Mon., Jan. 25, Allegiant Stadium, Las Vegas")]),
    facts("NFL playoffs", [
        ("Regular season ends", "Week 18, Jan. 9-10"),
        ("Wild Card", "Sat.-Mon., Jan. 16-18"),
        ("Divisional", "Sat.-Sun., Jan. 23-24"),
        ("Conference title games", "Sun., Jan. 31 (NFC 2 p.m. Fox; AFC 5:30 p.m. CBS)"),
        ("Super Bowl LXI", "Sun., Feb. 14, 5:30 p.m., SoFi Stadium, Inglewood, Calif. (ESPN/ABC)")]),
])))

# ---------- College Football Playoff ----------
cfp = [parse_game(ev, max_seed=12) for ev in events(v for k, v in RES.items() if k.startswith("cfp|"))
       if "college football playoff" in headline(ev["competitions"][0]).lower()]


def rnd(g):
    h = g["head"].lower()
    if "first round" in h: return 1
    if "quarterfinal" in h: return 2
    if "semifinal" in h: return 3
    if "championship" in h: return 4
    return 0


def bowl(g):
    m = re.search(r"at the (.+)$", g["head"])
    return m.group(1).strip() if m else ""


def winner(g):
    if not g or g["state"] != "post": return None
    for t in g["teams"]:
        if t["win"]: return t
    a, b = g["teams"]
    if (a["score"] or 0) != (b["score"] or 0): return a if (a["score"] or 0) > (b["score"] or 0) else b
    return None


cfp_parts = []
if cfp:
    r1 = [g for g in cfp if rnd(g) == 1]; qf = sorted([g for g in cfp if rnd(g) == 2], key=lambda g: g["when"])
    later = sorted([g for g in cfp if rnd(g) in (3, 4)], key=lambda g: g["when"])

    def r1_for(seed):
        for g in r1:
            if any(t["home"] and t["seed"] == str(9 - seed) for t in g["teams"]): return g
    used = set()
    for g in qf:
        top = next((int(t["seed"]) for t in g["teams"] if t["name"] and t["seed"].isdigit() and int(t["seed"]) <= 4), None)
        feeder = r1_for(top) if top else None
        lines = ""
        if feeder:
            used.add(feeder["id"])
            lines += f'<div class="note">First round, {e_(wmd(feeder["when"].date()))}{", " + e_(feeder["city"]) if feeder["city"] else ""}</div>' + game_line(feeder, show_date=False)
            w = winner(feeder)
            if w:
                for t in g["teams"]:
                    if not t["name"]: t.update(name=w["name"], seed=w["seed"], id=w["id"])
        lines += f'<div class="note">Quarterfinal, {e_(wmd(g["when"].date()))}</div>' + game_line(g, show_date=False)
        cfp_parts.append(blk(bowl(g) or "Quarterfinal", lines))
    for g in sorted(r1, key=lambda g: g["when"]):
        if g["id"] not in used:
            cfp_parts.append(blk("First round", game_line(g)))
    if later:
        cfp_parts.append(blk("Semifinals and championship", "".join(
            f'<div class="note">{e_(bowl(g) or ("National championship" if rnd(g) == 4 else "Semifinal"))}</div>' + game_line(g) for g in later)))
    cfp_parts.append(note("How the bracket works", "Twelve teams. Seeds 1-4 (the top conference champions) get byes and play in the quarterfinals; "
                          "5 plays 12, 6 plays 11, 7 plays 10 and 8 plays 9 at the higher seed's stadium. Numbers are CFP seeds. "
                          "Semifinal pairings fill in as the quarterfinals finish."))
else:
    cfp_parts.append(note("Bracket pending", "The bracket fills in from ESPN on the next hourly build."))
SECTIONS.append(("cfp", "College Football Playoff", "".join(cfp_parts)))

# ---------- NFL standings / playoff picture ----------
st = RES.get("nfl|stand") or {}
nfl_parts, proj = [], []


def conf_entries(ch):
    ents = list((ch.get("standings") or {}).get("entries", []) or [])
    for sub in ch.get("children", []) or []:
        ents += (sub.get("standings") or {}).get("entries", []) or []
    return ents


for ch in st.get("children", []) or []:
    cname = ch.get("abbreviation") or ("AFC" if "American" in ch.get("name", "") else "NFC" if "National" in ch.get("name", "") else ch.get("name", ""))
    rows = []
    for en in conf_entries(ch):
        t = en.get("team", {})
        seed = num(stat(en, "playoffSeed").get("value")) or 99
        w, l, ti = (num(stat(en, n).get("value")) or 0 for n in ("wins", "losses", "ties"))
        pct = stat(en, "winPercent").get("value") or (w + ti / 2) / max(1, w + l + ti)
        clin = sval(en, "clincher")
        nt = ((en.get("note") or {}).get("description") or "")
        rows.append(dict(seed=seed, name=team_label(t, nfl=True), rec=f"{w}-{l}" + (f"-{ti}" if ti else ""), pct=pct,
                         clin=clin, note=nt, strk=sval(en, "streak"), diff=sval(en, "differential", "pointDifferential")))
    rows.sort(key=lambda r: (r["seed"], -r["pct"]))
    if not rows: continue
    seeded = [r for r in rows if r["seed"] <= 7]
    out = [[str(r["seed"]), e_(r["name"]) + (f' <span class="note">{e_(r["clin"])}</span>' if r["clin"] else ""), r["rec"], e_(r["strk"]), e_(r["diff"])] for r in seeded]
    nfl_parts.append(table(f"{cname} — in the field now", ["", "Team", "W-L", "Strk", "Diff"], out, "rank"))
    hunt = [r for r in rows if r["seed"] > 7][:9]
    if hunt:
        nfl_parts.append(table(f"{cname} — chasing", ["", "Team", "W-L", "Strk", "Diff"],
                               [[str(r["seed"]) if r["seed"] < 99 else "", e_(r["name"]) + (f' <span class="note">{e_(r["clin"])}</span>' if r["clin"] else ""), r["rec"], e_(r["strk"]), e_(r["diff"])] for r in hunt]))
    if len(seeded) >= 7:
        by = {r["seed"]: r for r in seeded}
        proj.append(blk(f"{cname} wild-card round if it ended today",
                        "".join(f'<div class="g" data-t="{e_(by[a]["name"] + " " + by[b]["name"])}"><span class="seed">{a}</span>{e_(by[a]["name"])} at <span class="seed">{b}</span>{e_(by[b]["name"])}</div>'
                                for a, b in ((7, 2), (6, 3), (5, 4))) + f'<div class="note">Bye: {e_(by[1]["name"])}</div>'))
if nfl_parts:
    nfl_parts.append(note("Key", "Seeds 1-4 are division leaders; 5-7 are wild cards. Letters are ESPN's clinching marks "
                          "(z: first-round bye, y: division, x: playoff spot, e: eliminated)."))
    if TODAY < D(2027, 1, 11):
        nfl_parts += proj
else:
    nfl_parts.append(note("Standings pending", "The playoff picture fills in from ESPN on the next hourly build."))
SECTIONS.append(("nfl", "NFL Playoff Picture", "".join(nfl_parts)))

# ---------- NFL playoffs (January) ----------
post = [parse_game(ev, nfl=True, max_seed=7) for ev in events(v for k, v in RES.items() if k.startswith("nflpost|"))]
post = [g for g in post if g["when"].date() in ROUND_OF]
# ESPN posts placeholder "TBD at TBD" games well ahead; show the round only once a team is in it
if not any(t["name"] not in ("TBD", "") for g in post for t in g["teams"]):
    post = []
if post:
    parts = []
    for rd in ("Wild Card", "Divisional", "Conference Championships", "Super Bowl LXI"):
        gs = sorted([g for g in post if ROUND_OF[g["when"].date()] == rd], key=lambda g: g["when"])
        if gs:
            parts.append(blk(rd, "".join(game_line(g, extra=g["head"] if rd == "Super Bowl LXI" else "") for g in gs)))
    SECTIONS.append(("nflpost", "NFL Playoffs", "".join(parts)))

# ---------- this week in the NFL ----------
wk = RES.get("nfl|week") or {}
wgames = sorted((parse_game(ev, nfl=True, max_seed=0) for ev in wk.get("events", []) or []), key=lambda g: g["when"])
if wgames and not (post and TODAY >= D(2027, 1, 12)):
    label = (wk.get("week") or {}).get("number")
    parts = []
    for d0 in sorted({g["when"].date() for g in wgames}):
        gs = [g for g in wgames if g["when"].date() == d0]
        parts.append(blk(wmd(d0), "".join(game_line(g, show_date=False) for g in gs)))
    SECTIONS.append(("week", f"NFL Week {label}" if label else "NFL This Week", "".join(parts)))

page(HERE, "The Playoff Agate", "The Agate Page · College Football Playoff and NFL playoffs", SECTIONS,
     "<b>Sources.</b> Pairings, scores, times, TV, seeds and NFL standings: ESPN public data, rebuilt every hour. "
     "Dates: the CFP and the NFL. Seeds in small type. Times Central.",
     lede="The bracket, the scores and the TV for both playoffs. The CFP fills in round by round; the NFL side shows "
          "the playoff picture until the field is set on Jan. 10, then the games.", pdf="playoff-agate")
