#!/usr/bin/env python3
"""The College Agate: every NCAA sport. Polls, the week's games, Top 25 matchups, bowls, the big meets and
duals ahead, season starts, reigning champions and the 2026-27 championship calendar (nicholasncarr.com/college/).

NCAA.com rankings pages (fetched each build) for the polls in every other sport, with checked copies in data.json.

ESPN public scoreboard and rankings JSON for live data; college/data.json holds the champions and
championship calendar, checked against NCAA.com and NCAA.org (date in data.json). Stdlib only.
Run: python3 college/build.py   (AGATE_OFFLINE=1 builds the shell without fetching)
"""
import datetime as dt, html as H, json, os, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "agatekit"))
from kit import *  # noqa

HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, "data.json")))

# key: (title, espn path, extra query, days back, days ahead, keep)  keep: "ranked" = only games with an AP team
LIVE = {
    "mbb": ("Men's Basketball", "basketball/mens-college-basketball", "&groups=50", 1, 14, "ranked"),
    "wbb": ("Women's Basketball", "basketball/womens-college-basketball", "&groups=50", 1, 14, "ranked"),
    "fbs": ("Football (FBS)", "football/college-football", "&groups=80", 1, 7, "all"),
    "fcs": ("Football (FCS)", "football/college-football", "&groups=81", 1, 7, "all"),
    "vb": ("Volleyball", "volleyball/womens-college-volleyball", "", 1, 7, "all"),
    "msoc": ("Men's Soccer", "soccer/usa.ncaa.m.1", "", 1, 1, "all"),
    "mhk": ("Men's Hockey", "hockey/mens-college-hockey", "", 1, 7, "ranked"),
    "whk": ("Women's Hockey", "hockey/womens-college-hockey", "", 1, 7, "ranked"),
}
REQ = {}
for k, (_, path, q, back, ahead, _) in LIVE.items():
    for o in range(-back, ahead + 1):
        d = TODAY + dt.timedelta(days=o)
        REQ[f"sb|{k}|{ymd(d)}"] = f"{SITE}{path}/scoreboard?limit=500{q}&dates={ymd(d)}"
REQ["rk|mbb"] = SITE + "basketball/mens-college-basketball/rankings"
REQ["rk|wbb"] = SITE + "basketball/womens-college-basketball/rankings"
REQ["rk|fb"] = SITE + "football/college-football/rankings"
# Bowls and the playoffs, yesterday through each title game. ESPN answers 400 to a date range here, so a day at a time.
for k, grp, last in (("fbs", 80, dt.date(2027, 1, 25)), ("fcs", 81, dt.date(2027, 1, 11))):
    d = TODAY - dt.timedelta(days=1)
    while d <= last:
        REQ[f"bowl|{k}|{ymd(d)}"] = f"{SITE}football/college-football/scoreboard?limit=300&groups={grp}&dates={ymd(d)}"
        d += dt.timedelta(days=1)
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
# Volleyball final four semifinals: once played, the results come from ESPN unless data.json already has them.
_vb = D.get("vb_final_four") or {}
if _vb.get("semis_date") and not _vb.get("results") and dt.date.fromisoformat(_vb["semis_date"]) <= TODAY:
    REQ["vbsemi"] = f'{SITE}volleyball/womens-college-volleyball/scoreboard?limit=500&dates={_vb["semis_date"].replace("-", "")}'
RES = fetch_all(REQ)

# --- NCAA.com rankings pages (every sport's poll, as NCAA.com posts it). Server-rendered HTML:
# a title like "College wrestling rankings: NWCA Coaches poll", a "Through Games Dec. 6, 2026" line and one table.
SPORTS = [(grp, sp) for grp, rows in D["sports"] for sp in rows]
MONTHS = {m: i + 1 for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}


def fetch_html(url):
    if OFFLINE: return ""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "agate-builder (nicholasncarr.com)", "Accept": "text/html"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.read().decode("utf-8", "replace")
    except Exception as ex:
        ERRORS.append(f"{url}: {ex}")
        return ""


def strip(x):
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", x))).strip()


def parse_date(t):
    m = re.search(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(\d{1,2}),?\s+(20\d\d)", t, re.I)
    return dt.date(int(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2))) if m else None


def parse_rankings(doc):
    """{title, through, cols, rows} from an NCAA.com rankings page, or None if it doesn't look like one."""
    tbl = re.search(r"<table.*?</table>", doc, re.S | re.I)
    if not tbl: return None
    rows = [[strip(c) for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", tr, re.S | re.I)]
            for tr in re.findall(r"<tr.*?</tr>", tbl.group(0), re.S | re.I)]
    rows = [r for r in rows if r]
    if len(rows) < 6: return None
    head = [c.upper() for c in rows[0]]
    def col(*names):
        for i, c in enumerate(head):
            if any(n in c for n in names): return i
        return None
    ci = dict(rk=col("RANK", "#"), team=col("TEAM", "SCHOOL", "COLLEGE", "NAME"), rec=col("RECORD", "W-L"),
              pts=col("POINTS", "PTS", "SCORE"), prev=col("PREVIOUS", "PREV", "LAST"))
    if ci["rk"] is None or ci["team"] is None: return None
    out = []
    for r in rows[1:]:
        g = lambda k: r[ci[k]] if ci[k] is not None and ci[k] < len(r) else ""
        if not re.match(r"^T?-?\d+$", g("rk")) or not g("team"): continue
        out.append(dict(rk=g("rk").replace("-", ""), team=g("team"), rec=g("rec"), pts=g("pts"), prev=g("prev")))
    if len(out) < 5: return None
    title = re.search(r"<title>(.*?)</title>", doc, re.S | re.I)
    title = strip(title.group(1)) if title else ""
    title = re.sub(r"\s*\|\s*NCAA\.com.*$", "", title)
    label = title.split(":", 1)[1].strip() if ":" in title else re.sub(r"^.*?Rankings\s*-\s*", "", title)
    thr = re.search(r"Through[^<]{0,40}", doc, re.I)
    return dict(label=label, through=parse_date(thr.group(0)) if thr else None, rows=out)


def ncaa_poll(sp):
    doc = fetch_html("https://www.ncaa.com/rankings/" + sp["rank"])
    p = parse_rankings(doc) if doc else None
    if p and not p["through"]:
        p["through"] = parse_date(doc[:200000])  # the figure's date, when there's no "Through" line
    return p


POLL_NC = {}
with ThreadPoolExecutor(8) as ex:
    for sp, p in zip([sp for _, sp in SPORTS if sp.get("rank")],
                     ex.map(ncaa_poll, [sp for _, sp in SPORTS if sp.get("rank")])):
        if p: POLL_NC[sp["name"]] = p


def sport_poll(sp):
    """The newest poll we have for a sport, live from NCAA.com or the checked copy in data.json; None if neither is recent."""
    live = POLL_NC.get(sp["name"])
    snap = sp.get("snap")
    if snap:
        snap = dict(label=sp.get("label", ""), through=dt.date.fromisoformat(snap["through"]), word=snap.get("label", "through"),
                    rows=[dict(rk=r[0], team=r[1], rec=r[2] if len(r) > 2 else "", pts="", prev="") for r in snap["rows"]])
    best = live if live and live["through"] and (not snap or live["through"] >= snap["through"]) else snap or live
    if not best or not best.get("through") or (TODAY - best["through"]).days > 50:
        return None
    return best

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


def norm(n):
    n = re.sub(r"\(.*?\)", "", (n or "").lower()).replace("&", "and").replace("st.", "state")
    return re.sub(r"[^a-z]", "", re.sub(r"\buniversity\b|\bof\b", "", n))


HOCKEY = {"mhk": "Ice hockey (M)", "whk": "Ice hockey (W)"}
for k, nm in HOCKEY.items():
    sp = next((s for _, s in SPORTS if s["name"] == nm), None)
    p = sport_poll(sp) if sp else None
    if p:
        RANKS[k] = {norm(re.sub(r"\s*\(\d+\)$", "", r["team"])): r["rk"] for r in p["rows"]}


def games(k):
    _, _, _, _, _, keep = LIVE[k]
    gs = [parse_game(ev, max_seed=25) for ev in events(v for kk, v in RES.items() if kk.startswith(f"sb|{k}|"))]
    gs = [g for g in gs if len(g["teams"]) == 2]
    rk = RANKS.get("fb" if k == "fbs" else k, {})
    for g in gs:
        for t in g["teams"]:
            r = rk.get(t["id"]) if k in ("mbb", "wbb", "fbs") else rk.get(norm(t["name"])) if k in HOCKEY else t.get("rank")
            t["seed"] = str(r) if r and (not str(r).isdigit() or int(r) <= 25) else ""
    if keep == "ranked" and (k not in HOCKEY or k in RANKS):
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
        if is_om(g) and (g["when"].date() - TODAY).days <= 7: om_lines.append(game_line(g, extra=LIVE[k][0]))
for k, lab in (("mbb", "Men's basketball"), ("wbb", "Women's basketball"), ("fb", "Football")):
    r = RANKS.get(k, {}).get(OLE_MISS_ID)
    if r: om_lines.insert(0, f'<div class="g om" data-t="Ole Miss">{lab}: No. {r} ({"CFP" if k == "fb" else "AP"})</div>')
if om_lines:
    wk.insert(0, blk("Ole Miss", "".join(om_lines), "om-blk"))
    wk_print.insert(0, wk[0])
for k in ("fbs", "fcs", "vb", "msoc", "mhk", "whk"):
    wk += day_blocks(LIVE[k][0], games(k))
    wk_print += day_blocks(LIVE[k][0], games(k), max_ahead=2 if k in ("mhk", "whk") else 4)
if not wk:
    wk.append(note("This week", "Live games fill in from ESPN on the next hourly build."))
SECTIONS.append(("week", "This Week", "".join(wk)))
PRINT.append(("week", "This Week", "".join(wk_print)))

# --- basketball: polls, ranked games and the Top 25 matchups ahead
for k in ("mbb", "wbb"):
    title = LIVE[k][0]
    gs = games(k)
    soon = [g for g in gs if (g["when"].date() - TODAY).days <= 2]
    big = [g for g in gs if (g["when"].date() - TODAY).days > 2 and (all(t["seed"] for t in g["teams"]) or is_om(g))]
    parts = [poll_table(k, "AP Top 25")] + day_blocks("Ranked games", soon)
    if not soon and not OFFLINE:
        parts.append(note("Ranked games", "No games involving AP Top 25 teams from yesterday through the next two days."))
    if big:
        parts.append(blk("Top 25 vs. Top 25, next two weeks", "".join(game_line(g) for g in big)))
    SECTIONS.append((k, title, "".join(parts)))
    PRINT.append((k, title, "".join([poll_table(k, "AP Top 25")] + day_blocks("Ranked games", [g for g in gs if g["when"].date() >= TODAY], max_ahead=1))))


# --- football: CFP rankings, the bowls and the playoffs
def short_head(h):
    h = re.split(r"\s+(?:presented|powered|hosted|brought to you)\s+by\s+", h or "", flags=re.I)[0]
    return re.sub(r"^College Football Playoff\s*", "CFP ", h).strip(" -")


def post_games(k):
    gs = [parse_game(ev, max_seed=25) for ev in events(v for kk, v in RES.items() if kk.startswith(f"bowl|{k}|"))]
    gs = [g for g in gs if len(g["teams"]) == 2 and g["when"].date() >= TODAY - dt.timedelta(days=1)]
    for g in gs:
        for t in g["teams"]:
            r = RANKS.get("fb", {}).get(t["id"]) if k == "fbs" else t.get("rank")
            t["seed"] = str(r) if r and str(r).isdigit() and int(r) <= 25 else ""
    return sorted(gs, key=lambda g: g["when"])


fbs_post, fcs_post = post_games("fbs"), post_games("fcs")
fb = [poll_table("fb", "Playoff committee rankings")]
if fbs_post:
    fb.append(blk("Bowls and playoff (FBS)", "".join(game_line(g, extra=short_head(g["head"])) for g in fbs_post)))
if fcs_post:
    fb.append(blk("FCS playoffs", "".join(game_line(g, extra=short_head(g["head"])) for g in fcs_post)))
fb.append(facts("Postseason", [(n, e_(t)) for n, t in D["notes"] if n in ("Football playoff", "Heisman")]))
SECTIONS.append(("fb", "Football", "".join(fb)))


# --- every other sport: reigning champion, the poll, what's coming and when the season starts
def span(a, b=""):
    a = dt.date.fromisoformat(a); b = dt.date.fromisoformat(b) if b else None
    return md(a) + (f"-{md(b) if b.month != a.month else b.day}" if b else "")


def ev_line(e):
    place = f', {e_(e[3])}' if e[3] else ""
    return f'<div class="fact g" data-t="{e_(e[2])}"><span class="dt">{span(e[0], e[1])}</span> {e_(e[2])}{place}</div>'


def upcoming(sp):
    return [e for e in sp.get("events", []) if dt.date.fromisoformat(e[1] or e[0]) >= TODAY]


def poll_label(p):
    word = p.get("word", "through")
    when_ = "" if word == "preseason" else f', {"released" if word == "released" else "through"} {md(p["through"])}'
    return (p.get("label") or "Poll") + when_


def sport_poll_table(sp, p, n=None):
    n = n or sp.get("top", 25)
    rows, om = [], set()
    has_rec = any(r["rec"] for r in p["rows"]); has_prev = any(r["prev"] for r in p["rows"])
    for i, r in enumerate(p["rows"][:n]):
        m = re.match(r"^(.*?)\s*\((\d+)\)$", r["team"])
        team = e_(m.group(1)) + f' <span class="note">({m.group(2)})</span>' if m else e_(r["team"])
        rows.append([e_(r["rk"]), team] + ([e_(r["rec"])] if has_rec else []) + ([e_(r["prev"])] if has_prev else []))
        if re.match(r"^(Ole Miss|Mississippi)\b(?! State| Valley)", r["team"]): om.add(i)
    cols = ["#", "Team"] + (["Rec"] if has_rec else []) + (["Prv"] if has_prev else [])
    # one table, never cut into pieces: a poll split across columns loses its sport's name
    th = "".join(f"<th>{c}</th>" for c in cols)
    tr = "".join(f'<tr class="g{" om" if i in om else ""}" data-t="{e_(sp["name"])}">' + "".join(f"<td>{c}</td>" for c in r) + "</tr>"
                 for i, r in enumerate(rows))
    return f'<div class="blk rank"><h3>{e_(sp["name"] + ": " + poll_label(p))}</h3><table class="st"><tr>{th}</tr>{tr}</table></div>'



def sport_blocks(sp):
    lines = [f'<div class="fact">{run_in("Champion")} {e_(sp["champ"])}</div>']
    if sp.get("start") and not any(e[2] in ("Opening day", "Opening weekend", "ITA Kickoff Weekend") for e in upcoming(sp)) and "Season opener" not in " ".join(e[2] for e in upcoming(sp)):
        lines.append(f'<div class="fact">{e_(sp["start"])}.</div>')
    lines += [f'<div class="fact">{run_in("Latest")} {e_(r)}</div>' for r in sp.get("recent", [])]
    lines += [ev_line(e) for e in upcoming(sp)]
    out = [blk(sp["name"], "".join(lines))]
    p = sport_poll(sp)
    if p: out.append(sport_poll_table(sp, p))
    return "".join(out)


def sport_line(sp):
    """One print line per sport: the poll's top five (or the champion), then the next date that matters."""
    p = sport_poll(sp)
    head = ", ".join(f'{r["rk"]}. {e_(re.sub(r"\s*\(\d+\)$", "", r["team"]))}' for r in p["rows"][:5]) if p else "Champion " + e_(sp["champ"])
    nxt = upcoming(sp)
    nxt = f' <span class="note">· {e_(nxt[0][2].split(":")[0])} {span(nxt[0][0], nxt[0][1])}</span>' if nxt else ""
    return f'<div class="fact g" data-t="{e_(sp["name"])}">{run_in(sp["name"])} {head}{nxt}</div>'


# --- the two big spring events, each with its own section (expanded agate, Dec. 17, 2026)
def d_(x):
    return dt.date.fromisoformat(x)


def wspan(a, b=""):
    """Thurs., Feb. 11 / Fri.-Sun., March 12-14 / Thurs., June 3-Fri., June 11."""
    a = d_(a); b = d_(b) if b else None
    if not b: return wmd(a)
    if b.month == a.month and (b - a).days < 7: return f"{WD[a.weekday()]}-{WD[b.weekday()]}, {md(a)}-{b.day}"
    return f"{wmd(a)}-{wmd(b)}"


def fact(k, v, om=False, t=""):
    return f'<div class="fact g{" om" if om else ""}" data-t="{e_(t or k)}">{run_in(k)} {v}</div>'


def snap_table(name, label, rows, om_pat=r"^(Ole Miss|Mississippi)\b(?! State| Valley)"):
    th = "".join(f"<th>{c}</th>" for c in ["#", "Team", "Rec"])
    tr = "".join(f'<tr class="g{" om" if re.match(om_pat, r[1]) else ""}" data-t="{e_(name)}">' + "".join(f"<td>{e_(c)}</td>" for c in r) + "</tr>"
                 for r in rows)
    return f'<div class="blk rank"><h3>{e_(name + ": " + label)}</h3><table class="st"><tr>{th}</tr>{tr}</table></div>'


FF = D["frozen_four"]
def frozen_four(printed=False, polls=True):
    m, w = FF["men"], FF["women"]
    hk = {s["name"]: s for _, rows in D["sports"] for s in rows}
    men = [fact("Frozen Four", f'Semifinals {wmd(d_(m["semis"]))}, final {wmd(d_(m["final"]))}, {e_(m["site"])}', t="Frozen Four Washington"),
           fact("Regionals", f'{span(*m["regionals"])} in {e_(m["regional_sites"])}. <span class="note">{e_(m["regional_note"])}.</span>', t="Regionals"),
           fact("TV", e_(m["tv"])),
           fact("Champion", e_(m["champ"]), t="Champion Denver"),
           fact("Next", e_(m["next"]))]
    women = [fact("Frozen Four", f'Semifinals {wmd(d_(w["semis"]))}, final {wmd(d_(w["final"]))}, {e_(w["site"])}', t="Women's Frozen Four Duluth"),
             fact("Note", e_(w["note"]) + "."),
             fact("TV", e_(w["tv"])),
             fact("Champion", e_(w["champ"]), t="Champion Wisconsin")]
    if printed:
        men = men[:4]; women = [women[0], women[3]]
    out = [blk("Men's Frozen Four", "".join(men)), blk("Women's Frozen Four", "".join(women))]
    for nm, n in (("Ice hockey (M)", FF["poll_print_top"] if printed else 20), ("Ice hockey (W)", 5 if printed else 15)) if polls else ():
        p = sport_poll(hk[nm]) if nm in hk else None
        if p:
            out.append(sport_poll_table(hk[nm], p, n))
    return "".join(out)


WC = D["wcws"]
def wcws(printed=False, lean=False):
    road = "".join(f'<div class="fact g" data-t="{e_(r[2])}"><span class="dt">{span(r[0], r[1])}</span> {e_(r[2])}, {e_(r[3])}</div>' for r in WC["road"])
    head = [fact("Dates", f'{wspan(WC["start"], WC["end"])}, {e_(WC["site"])}', t="Women's College World Series Oklahoma City"),
            fact("TV", e_(WC["tv"])),
            fact("Champion", e_(WC["champ"]), t="Champion Texas")]
    om = "".join(fact(r[2], f'{wspan(r[0], r[1])}, {e_(r[3])}', om=True, t="Ole Miss " + r[2] + " " + r[3]) for r in WC["ole_miss"])
    out = [blk("Women's College World Series", "".join(head)), blk("Road to Oklahoma City", road), blk("Ole Miss softball, 2027", om)]
    if lean:  # the shortest print version: dates and Ole Miss only
        return out[0] + out[2]
    sp = next((s for _, rows in D["sports"] for s in rows if s["name"] == "Softball"), None)
    p = sport_poll(sp) if sp else None
    if p:  # a poll from the last 50 days (the 2027 preseason poll, once posted) replaces last season's final
        out.append(sport_poll_table(sp, p, 10 if printed else 25))
    elif printed:
        top = ", ".join(f"{r[0]}. {e_(r[1])}" for r in WC["poll"]["rows"])
        out.append(blk("2026 final top 10", f'<div class="fact g" data-t="Softball poll">{top} <span class="note">(ESPN.com/USA Softball, June 9; no 2027 preseason poll yet)</span></div>'))
    else:
        out.append(snap_table("Softball", WC["poll"]["label"], WC["poll"]["rows"]))
    return "".join(out)


for grp, rows in D["sports"]:
    key = "winter" if grp.startswith("Winter") else "spring"
    SECTIONS.append((key, grp, "".join(sport_blocks(sp) for sp in rows)))
    PRINT.append((key, grp, blk(grp + (": polls and next dates" if key == "winter" else ": champions and next dates"), "".join(sport_line(sp) for sp in rows))))
    if key == "winter":
        SECTIONS.append(("frozen4", "Frozen Four", frozen_four()))
        PRINT.append(("frozen4", "Frozen Four", frozen_four(True)))
    else:
        SECTIONS.append(("wcws", "Women's College World Series", wcws()))
        PRINT.append(("wcws", "Women's College World Series", wcws(True)))


# --- fall champions
def champ_line(r, with_next=True):
    won = final_result(r[0])
    nxt = "Season complete" if won and len(r) > 3 else r[2]
    tail = f' <span class="note">· {e_(nxt)}</span>' if with_next and nxt else ""
    return f'<div class="fact g" data-t="{e_(r[0] + " " + r[1])}">{run_in(r[0])} {won or e_(r[1])}{tail}</div>'
VB = D["vb_final_four"]
def vb_final_four():
    """The volleyball final four: results once played (data.json, or ESPN's final through final_result), else the matchups."""
    results = list(VB["results"])
    if not results:  # ESPN: the two finished games that day at the final four site, winner first
        arena = VB["site"].split(",")[0]
        gs = [parse_game(ev) for ev in (RES.get("vbsemi") or {}).get("events", []) or []]
        gs = [g for g in gs if g["state"] == "post" and len(g["teams"]) == 2 and arena in g["venue"]]
        if len(gs) == 2:
            for g in gs:
                a, b = sorted(g["teams"], key=lambda t: not t.get("win"))
                if a.get("win") and a.get("name") and b.get("name"):
                    results.append(f'{a["name"]} {a.get("score")}, {b["name"]} {b.get("score")}')
            if len(results) < 2: results = []
    lines = [f'<div class="fact g" data-t="Volleyball {e_(r)}">{e_(r)}</div>' for r in results]
    if len(results) < 2:
        lines.append(fact("Semifinals", f'{wmd(d_(VB["semis_date"]))}: ' + ", ".join(e_(x) for x in VB["semis"]) + ' <span class="note">(results TBA)</span>', t="Volleyball semifinals " + " ".join(VB["semis"])))
    won = final_result("Volleyball (W)") or e_(VB["final"])
    status = "not yet played" if d_(VB["final_date"]) >= TODAY else "result TBA"
    lines.append(fact("Final", won if won else f'{wmd(d_(VB["final_date"]))}, {e_(VB["site"])} <span class="note">({status})</span>', t="Volleyball final"))
    return blk("Volleyball final four", "".join(lines))


SECTIONS.append(("champs", "Fall Champions", "".join(blk(season, "".join(champ_line(r) for r in rows)) for season, rows in D["seasons"]) + vb_final_four()))
PRINT.append(("champs", "Fall Champions", "".join(blk(season, "".join(champ_line(r, False) for r in rows)) for season, rows in D["seasons"]) + vb_final_four()))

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
     "Other polls come from NCAA.com's rankings pages each build, with checked copies as a fallback; a poll older than 50 days is left off. "
     "Small numbers are ranks: AP Top 25 in basketball, the playoff committee in football, USCHO in hockey, ESPN in soccer. "
     "Softball's top 10 is the 2026 final ESPN.com/USA Softball poll until a 2027 preseason poll is posted. "
     "Ole Miss is marked in yellow. Times Central.",
     lede="Every NCAA sport: the polls, this week's games, the Top 25 matchups and bowls ahead, the big meets and duals coming up, each reigning champion, when each season starts and every 2026-27 championship date. Now with the Frozen Four and the Women's College World Series wrapped in.",
     filter_hint="Find a school or sport…")

# The one-page PDF. If a busy week of live games and polls pushes it past one page, print it again with the
# Frozen Four and softball sections cut to their dates (no polls, no road to Oklahoma City).
import pdf as pdfmod  # noqa: E402  (the kit's PDF maker, on the path set above)
LEAN = {"frozen4": frozen_four(True, polls=False), "wcws": wcws(True, lean=True)}
for secs in (PRINT, [(k, t, LEAN.get(k, h)) for k, t, h in PRINT]):
    try:
        n = pdfmod.make(HERE, "college-agate", "The College Agate", "The Agate Page · NCAA sports, every season", secs, "nicholasncarr.com/college/")
    except Exception as ex:
        print("  PDF failed:", str(ex)[:200]); break
    if not n or n <= 1:
        break
