#!/usr/bin/env python3
"""The SEC Agate: the league every day, every sport in season, Ole Miss marked (nicholasncarr.com/sec/).

ESPN public standings, scoreboard and rankings JSON -> sec/index.html. Stdlib only; rebuilt by the hourly site build.
Run: python3 sec/build.py   (AGATE_OFFLINE=1 builds the shell without fetching)
"""
import datetime as dt, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "agatekit"))
from kit import *  # noqa

HERE = os.path.dirname(os.path.abspath(__file__))
SPORTS = {  # key: (title, espn path, standings group, scoreboard group, days back, days ahead)
    "mbb": ("Men's Basketball", "basketball/mens-college-basketball", 50, 50, 3, 4),
    "wbb": ("Women's Basketball", "basketball/womens-college-basketball", 50, 50, 3, 4),
    "fb": ("Football", "football/college-football", 80, 80, 3, 10),
}
REQ = {}
for k, (_, path, sg, bg, back, ahead) in SPORTS.items():
    REQ[f"st|{k}"] = f"{STAND}{path}/standings?group={sg}"
    for o in range(-back, ahead + 1):
        d = TODAY + dt.timedelta(days=o)
        REQ[f"sb|{k}|{ymd(d)}"] = f"{SITE}{path}/scoreboard?limit=500&groups={bg}&dates={ymd(d)}"
for o in range(-3, 8):  # volleyball (NCAA tournament in December), no standings call: SEC ids come from football
    d = TODAY + dt.timedelta(days=o)
    REQ[f"sb|vb|{ymd(d)}"] = f"{SITE}volleyball/womens-college-volleyball/scoreboard?limit=500&dates={ymd(d)}"
REQ["rk|mbb"] = SITE + "basketball/mens-college-basketball/rankings"
REQ["rk|wbb"] = SITE + "basketball/womens-college-basketball/rankings"
REQ["rk|fb"] = SITE + "football/college-football/rankings"
RES = fetch_all(REQ)


def sec_child(data):
    """Find the SEC block in an ESPN standings response (any depth)."""
    def walk(node):
        nm = (node.get("name") or "") + " " + (node.get("abbreviation") or "")
        if "Southeastern" in nm or re.search(r"\bSEC\b", nm):
            return node
        for ch in node.get("children", []) or []:
            r = walk(ch)
            if r: return r
        return None
    return walk(data or {}) or {}


def entries(node):
    out = list((node.get("standings") or {}).get("entries", []) or [])
    for ch in node.get("children", []) or []:
        out += entries(ch)
    return out


def wl(s):
    m = re.match(r"\s*(\d+)-(\d+)", s or "")
    return (int(m.group(1)), int(m.group(2))) if m else (0, 0)


SEC_IDS, NAMES = set(), {}
TABLES = {}
for k in SPORTS:
    rows = []
    for en in entries(sec_child(RES.get(f"st|{k}"))):
        t = en.get("team", {}); tid = str(t.get("id", ""))
        SEC_IDS.add(tid); NAMES[tid] = t.get("location") or t.get("displayName")
        conf = sval(en, "vsconf", "vsConf", "vsconference")
        ovr = sval(en, "total", "overall")
        if not ovr:
            w, l = (num(stat(en, n).get("value")) or 0 for n in ("wins", "losses")); ovr = f"{w}-{l}"
        cw, cl = wl(conf); ow, ol = wl(ovr)
        rows.append(dict(id=tid, name=t.get("location") or t.get("displayName"), conf=conf or "0-0", ovr=ovr,
                         strk=sval(en, "streak"), key=(-(cw / (cw + cl)) if cw + cl else 0, -cw, cl, -(ow / max(1, ow + ol)), -ow)))
    rows.sort(key=lambda r: r["key"])
    TABLES[k] = rows

RANKS = {}
for k in ("mbb", "wbb", "fb"):
    for rk in (RES.get(f"rk|{k}") or {}).get("rankings", []) or []:
        nm = rk.get("name") or ""
        if nm in ("AP Top 25", "Playoff Committee Rankings"):
            for r in rk.get("ranks", []) or []:
                RANKS.setdefault(k, {})[str((r.get("team") or {}).get("id", ""))] = r.get("current")
            if nm == "Playoff Committee Rankings": break


def rank_s(k, tid):
    r = (RANKS.get(k) or {}).get(tid)
    return f'<span class="seed">{r}</span>' if r else ""


def standings_table(k, title):
    rows = TABLES.get(k) or []
    if not rows:
        return note(title, "Standings fill in from ESPN on the next hourly build.")
    om = {i for i, r in enumerate(rows) if r["id"] == OLE_MISS_ID}
    return table(title, ["Team", "SEC", "All", "Strk"],
                 [[rank_s(k, r["id"]) + e_(r["name"]), r["conf"], r["ovr"], e_(r["strk"])] for r in rows], om_rows=om)


def sec_games(k):
    gs = [parse_game(ev, max_seed=25) for ev in events(v for kk, v in RES.items() if kk.startswith(f"sb|{k}|"))]
    gs = [g for g in gs if len(g["teams"]) == 2 and any(t["id"] in SEC_IDS for t in g["teams"])]
    for g in gs:  # show AP/CFP ranks rather than ESPN's curated ranks
        for t in g["teams"]:
            r = (RANKS.get(k if k != "vb" else "") or {}).get(t["id"])
            t["seed"] = str(r) if r else ""
    return sorted(gs, key=lambda g: g["when"])


def day_blocks(gs, label=""):
    out = []
    for d0 in sorted({g["when"].date() for g in gs}):
        dg = [g for g in gs if g["when"].date() == d0]
        rel = (d0 - TODAY).days
        lab = ("Today, " if rel == 0 else "Yesterday, " if rel == -1 else "Tomorrow, " if rel == 1 else "") + wmd(d0)
        out.append(blk(lab, "".join(game_line(g, show_date=False, extra=g["head"] if g["head"] else "") for g in dg)))
    return out


def leaders(gs, cats=(("points", "Points", 10), ("rebounds", "Rebounds", 5), ("assists", "Assists", 5))):
    """Best single-game lines by SEC players in the games shown."""
    out = []
    for cat, title, n in cats:
        lines = []
        for g in gs:
            if g["state"] != "post": continue
            opp = {t["id"]: o["name"] for t, o in ((g["teams"][0], g["teams"][1]), (g["teams"][1], g["teams"][0]))}
            for t in g["teams"]:
                if t["id"] not in SEC_IDS: continue
                for L in t["leaders"]:
                    if L.get("name") != cat: continue
                    for p in (L.get("leaders") or [])[:1]:
                        v = num(p.get("value") if p.get("value") is not None else p.get("displayValue"))
                        a = p.get("athlete") or {}
                        if v is not None:
                            lines.append((v, a.get("shortName") or a.get("displayName") or "", t["name"], opp.get(t["id"]) or "", g["when"].date(), t["id"]))
        lines.sort(key=lambda x: -x[0])
        if lines:
            out.append(blk(f"{title} (best games)", "".join(
                f'<div class="ln g{" om" if x[5] == OLE_MISS_ID else ""}" data-t="{e_(x[1] + " " + x[2])}"><span>{e_(x[1])}, {e_(x[2])} <span class="note">vs. {e_(x[3])}, {e_(md(x[4]))}</span></span><span>{x[0]}</span></div>'
                for x in lines[:n])))
    return out


SECTIONS = []
PRINT = []  # the one-page PDF: a tighter cut of the same data
# --- today across the league
today_parts = []
for k, title in (("mbb", "Men's Basketball"), ("wbb", "Women's Basketball"), ("fb", "Football"), ("vb", "Volleyball")):
    gs = [g for g in sec_games(k) if g["when"].date() == TODAY]
    if gs:
        today_parts.append(blk(f"{title} ({len(gs)})", "".join(game_line(g, show_date=False) for g in gs)))
om_next = []
for k, title in (("mbb", "Men's basketball"), ("wbb", "Women's basketball"), ("fb", "Football")):
    gs = [g for g in sec_games(k) if is_om(g) and g["state"] != "post"]
    last = [g for g in sec_games(k) if is_om(g) and g["state"] == "post"]
    if last: om_next.append(f'<div class="note">{e_(title)}, last</div>' + game_line(last[-1]))
    if gs: om_next.append(f'<div class="note">{e_(title)}, next</div>' + game_line(gs[0]))
if om_next:
    today_parts.insert(0, blk("Ole Miss", "".join(om_next), "om-blk"))
if not today_parts:
    today_parts.append(note("Today", "No SEC games today in the sports ESPN carries." if not OFFLINE else "Today's games fill in from ESPN on the next hourly build."))
SECTIONS.append(("today", "Today in the SEC", "".join(today_parts)))
PRINT.append(SECTIONS[-1])

for k in ("mbb", "wbb"):
    title, *_ = SPORTS[k]
    gs = sec_games(k)
    parts = [standings_table(k, "Standings")]
    parts += day_blocks(gs)
    parts += leaders(gs)
    ap = sorted(((r, NAMES.get(t, t)) for t, r in (RANKS.get(k) or {}).items() if t in SEC_IDS))
    if ap:
        parts.append(blk("SEC in the AP Top 25", "".join(f'<div class="g{" om" if NAMES.get(OLE_MISS_ID) == n else ""}" data-t="{e_(n)}"><span class="seed">{r}</span>{e_(n)}</div>' for r, n in ap)))
    SECTIONS.append((k, title, "".join(parts)))
    near = [g for g in gs if -1 <= (g["when"].date() - TODAY).days <= 2]
    PRINT.append((k, title, "".join([standings_table(k, "Standings")] + day_blocks(near) + leaders(gs, (("points", "Points", 5),)))))

fbg = sec_games("fb")
fb_parts = [standings_table("fb", "Final standings")]
post = [g for g in fbg if g["when"].date() >= TODAY - dt.timedelta(days=3)]
fb_parts += day_blocks(post)
if not post:
    fb_parts.append(note("Bowls and playoff", "SEC bowl and CFP games appear here for the three days before each one and stay three days after. "
                         "The full slate is on the Bowl Agate and the Playoff Agate."))
SECTIONS.append(("fb", "Football", "".join(fb_parts)))
PRINT.append(("fb", "Football", "".join([standings_table("fb", "Final standings")] + day_blocks([g for g in post if (g["when"].date() - TODAY).days <= 7]))))

vb = sec_games("vb")
if vb:
    SECTIONS.append(("vb", "Volleyball", "".join(day_blocks(vb))))

SECTIONS.append(("coming", "Coming Up", "".join([
    note("Conference play", "SEC basketball play opens the first week of January; the standings above sort by league record once it starts."),
    note("SEC tournaments", "Women's basketball in early March, men's in Nashville the next week; the Bracket Agate takes over from Selection Sunday, March 14."),
    note("Spring sports", "Baseball, softball, gymnastics, track and the rest join this page as ESPN's feeds open in January-February."),
])))

page(HERE, "The SEC Agate", "The Agate Page · The Southeastern Conference, every day", SECTIONS,
     "<b>Sources.</b> Standings, scores, schedules, TV, polls and game leaders: ESPN public data, rebuilt every hour. "
     "Small numbers are AP Top 25 ranks (football: CFP rankings). Ole Miss is marked in yellow. Times Central.",
     lede="Standings, results, the day's schedule with TV, and the best individual games, for every SEC sport in season.",
     filter_hint="Find a school or player…", pdf="sec-agate", pdf_sections=PRINT)
