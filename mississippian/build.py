#!/usr/bin/env python3
"""The Daily Mississippian, automated edition.

Pulls live scores, standings, rankings, the Ole Miss schedule and the Oxford
forecast from public APIs, merges in the hand-refreshed tables in data/*.json
(KenPom, prep scores), and writes one static page. Stdlib only.
usage: build.py OUTDIR
"""
import base64, json, math, re, sys, html, urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).parent
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "public")
NOW = datetime.now(ZoneInfo("America/Chicago"))
NOTES = []
E = html.escape
SITE = "https://site.api.espn.com/apis/site/v2/sports"
WEB = "https://site.web.api.espn.com/apis/v2/sports"
UA = {"User-Agent": "Mozilla/5.0 (nicholasncarr.com daily paper)"}


def get(url, tries=2):
    for i in range(tries):
        try:
            r = urllib.request.Request(url, headers=UA)
            return json.loads(urllib.request.urlopen(r, timeout=30).read())
        except Exception as e:
            err = e
    NOTES.append(f"FAILED {url}: {err}")
    return None


def local(name):
    p = HERE / "data" / name
    try:
        return json.loads(p.read_text())
    except Exception:
        return None


# ---------- scoreboards ----------
def scoreboard(path, extra=""):
    """Yesterday's finals plus the current slate, so last night's scores stay up all day."""
    url = f"{SITE}/{path}/scoreboard?limit=300{extra}"
    yday = NOW - timedelta(days=1)
    old = (get(f"{url}&dates={yday:%Y%m%d}") or {}).get("events", [])
    old = [e for e in old if e.get("status", {}).get("type", {}).get("state") == "post"]
    events = {e.get("id"): e for e in old + (get(url) or {}).get("events", [])}
    out = []
    for ev in events.values():
        try:
            c = ev["competitions"][0]
            st = ev["status"]["type"]
            teams = {t["homeAway"]: t for t in c["competitors"]}
            a, h = teams["away"], teams["home"]
            out.append({
                "state": st.get("state"),
                "detail": st.get("shortDetail", "") + (f" ({yday:%a})" if ev in old else ""),
                "away": a["team"].get("shortDisplayName") or a["team"]["displayName"],
                "home": h["team"].get("shortDisplayName") or h["team"]["displayName"],
                "as": a.get("score", ""), "hs": h.get("score", ""),
                "aw": a.get("winner"), "hw": h.get("winner"),
                "ar": (a.get("curatedRank") or {}).get("current", 99),
                "hr": (h.get("curatedRank") or {}).get("current", 99),
                "ole": "Ole Miss" in (a["team"]["displayName"] + h["team"]["displayName"]),
            })
        except Exception as e:
            NOTES.append(f"skip event: {e}")
    return out


def score_table(rows, limit=40, ranked_first=True):
    if not rows:
        return '<p class="none">No games.</p>'
    order = {"in": 0, "post": 1, "pre": 2}
    rows = sorted(rows, key=lambda r: (not r["ole"], order.get(r["state"], 3),
                                       min(r["ar"], r["hr"])))[:limit]
    h = ['<table class="sc">']
    for r in rows:
        def side(n, s, w, rk):
            rank = f'<sup>{rk}</sup> ' if rk and rk < 26 else ""
            return (f'<td class="t{" w" if w else ""}">{rank}{E(n)}</td>'
                    f'<td class="n{" w" if w else ""}">{E(str(s))}</td>')
        cls = " ole" if r["ole"] else ""
        h.append(f'<tr class="g{cls}">{side(r["away"], r["as"], r["aw"], r["ar"])}'
                 f'{side(r["home"], r["hs"], r["hw"], r["hr"])}'
                 f'<td class="st">{E(r["detail"])}</td></tr>')
    h.append("</table>")
    return "".join(h)


# ---------- standings ----------
def stat(entry, *names):
    m = {s.get("name"): s.get("displayValue", "") for s in entry.get("stats", [])}
    for n in names:
        if n in m and m[n] != "":
            return m[n]
    return ""


def standings(path, cols):
    d = get(f"{WEB}/{path}/standings?level=3") or get(f"{WEB}/{path}/standings")
    if not d:
        return '<p class="none">Standings unavailable.</p>'
    groups = []

    def walk(node):
        if node.get("standings", {}).get("entries"):
            groups.append((node.get("name", ""), node["standings"]["entries"]))
        for c in node.get("children", []):
            walk(c)
    walk(d)
    out = []
    for name, ents in groups:
        ents = sorted(ents, key=lambda e: float(stat(e, "playoffSeed", "rank") or 99)
                      if (stat(e, "playoffSeed", "rank") or "x").replace(".", "").isdigit() else 99)
        rows = "".join(
            "<tr><td class=t>{}</td>{}</tr>".format(
                E(e["team"].get("shortDisplayName") or e["team"]["displayName"]),
                "".join(f"<td class=n>{E(stat(e, *c[1]))}</td>" for c in cols))
            for e in ents)
        head = "".join(f"<th>{c[0]}</th>" for c in cols)
        out.append(f'<h4>{E(name)}</h4><table class="sd"><tr><th></th>{head}</tr>{rows}</table>')
    return "".join(out) or '<p class="none">Standings unavailable.</p>'


# ---------- polls ----------
def poll(path, label, match=""):
    d = get(f"{SITE}/{path}/rankings")
    try:
        r = next((x for x in d["rankings"] if match.lower() in (x.get("name", "") + x.get("shortName", "")).lower()), d["rankings"][0])
        items = r["ranks"][:25]
        rows = "".join(
            f'<tr><td class="n">{i["current"]}</td><td class="t{" ole" if "Ole Miss" in i["team"].get("location", "")+i["team"].get("name", "") else ""}">'
            f'{E(i["team"].get("location", "")+" "+i["team"].get("name", ""))}</td>'
            f'<td class="n">{E(i.get("recordSummary", ""))}</td></tr>' for i in items)
        return f'<h4>{E(label)}</h4><table class="sd">{rows}</table>'
    except Exception as e:
        NOTES.append(f"poll {path}: {e}")
        return ""


# ---------- Ole Miss ----------
def ole_schedule(path, n=6):
    d = get(f"{SITE}/{path}/teams/145/schedule")
    rows = []
    try:
        for ev in d["events"]:
            c = ev["competitions"][0]
            opp = [t for t in c["competitors"] if t["team"]["id"] != "145"][0]
            me = [t for t in c["competitors"] if t["team"]["id"] == "145"][0]
            at = "at " if me.get("homeAway") == "away" else "vs. "
            done = ev["competitions"][0]["status"]["type"]["completed"]
            def sc(t):
                s = t.get("score")
                return s.get("displayValue") if isinstance(s, dict) else s
            res = ""
            if done:
                res = ("W " if me.get("winner") else "L ") + f"{sc(me)}-{sc(opp)}"
            dt = datetime.fromisoformat(ev["date"].replace("Z", "+00:00")).astimezone(ZoneInfo("America/Chicago"))
            rows.append((dt, f'<tr><td class="n">{dt.strftime("%b %-d")}</td><td class="t">{at}{E(opp["team"]["displayName"])}</td>'
                             f'<td class="n">{E(res) or dt.strftime("%-I:%M %p")}</td></tr>', done))
    except Exception as e:
        NOTES.append(f"schedule {path}: {e}")
    if not rows:
        return '<p class="none">Schedule unavailable.</p>'
    past = [r for r in rows if r[2]][-3:]
    nxt = [r for r in rows if not r[2]][:n]
    return '<table class="sd">' + "".join(r[1] for r in past + nxt) + "</table>"



# ---------- soccer / results / lines / history ----------
def league_table(slug, label, cols=None):
    cols = cols or [("GP", ("gamesPlayed",)), ("W", ("wins",)), ("D", ("ties", "draws")),
                    ("L", ("losses",)), ("GD", ("pointDifferential", "goalDifference")), ("Pts", ("points",))]
    d = get(f"{WEB}/soccer/{slug}/standings")
    try:
        ents = d["children"][0]["standings"]["entries"]
        rows = "".join(
            "<tr><td class=n>{}</td><td class=t>{}</td>{}</tr>".format(
                i + 1, E(e["team"].get("shortDisplayName") or e["team"]["displayName"]),
                "".join(f"<td class=n>{E(stat(e, *c[1]))}</td>" for c in cols))
            for i, e in enumerate(ents))
        head = "".join(f"<th>{c[0]}</th>" for c in cols)
        return f'<table class="sd"><tr><th>#</th><th></th>{head}</tr>{rows}</table>'
    except Exception as e:
        NOTES.append(f"league_table {slug}: {e}")
        return '<p class="none">Table unavailable.</p>'


def recent_results(path, days=3, limit=25):
    from datetime import timedelta
    # ESPN soccer scoreboards reject date ranges (HTTP 400), so ask one day at a time.
    evs = []
    for i in range(days + 1):
        day = (NOW - timedelta(days=i)).strftime("%Y%m%d")
        d = get(f"{SITE}/{path}/scoreboard?dates={day}&limit=200", tries=1)
        evs += (d or {}).get("events", [])
    rows = []
    for ev in evs:
        try:
            c = ev["competitions"][0]
            if ev["status"]["type"]["state"] != "post":
                continue
            t = {x["homeAway"]: x for x in c["competitors"]}
            dt = datetime.fromisoformat(ev["date"].replace("Z", "+00:00")).astimezone(ZoneInfo("America/Chicago"))
            rows.append((dt, f'<tr class="g"><td class="st">{dt.strftime("%a")}</td>'
                             f'<td class="t{" w" if t["home"].get("winner") else ""}">{E(t["home"]["team"]["shortDisplayName"])}</td>'
                             f'<td class="n">{E(t["home"].get("score",""))}</td>'
                             f'<td class="t{" w" if t["away"].get("winner") else ""}">{E(t["away"]["team"]["shortDisplayName"])}</td>'
                             f'<td class="n">{E(t["away"].get("score",""))}</td></tr>'))
        except Exception:
            pass
    rows.sort(key=lambda r: r[0], reverse=True)
    return '<table class="sc">' + "".join(r[1] for r in rows[:limit]) + "</table>" if rows else '<p class="none">No recent results.</p>'


def lines(path, label_limit=20):
    d = get(f"{SITE}/{path}/scoreboard?limit=100")
    rows = []
    for ev in (d or {}).get("events", []):
        try:
            if ev["status"]["type"]["state"] != "pre":
                continue
            c = ev["competitions"][0]
            o = (c.get("odds") or [{}])[0]
            dt = datetime.fromisoformat(ev["date"].replace("Z", "+00:00")).astimezone(ZoneInfo("America/Chicago"))
            rows.append(f'<tr><td class="st">{dt.strftime("%a %-I:%M%p").replace("AM","a").replace("PM","p")}</td>'
                        f'<td class="t">{E(ev["shortName"])}</td><td class="n">{E(o.get("details",""))}</td>'
                        f'<td class="n">{E(str(o.get("overUnder","")))}</td></tr>')
        except Exception:
            pass
    return '<table class="sd"><tr><th></th><th>Game</th><th>Line</th><th>O/U</th></tr>' + "".join(rows[:label_limit]) + "</table>" if rows else '<p class="none">No upcoming lines.</p>'


def on_this_date():
    d = get(f"https://api.wikimedia.org/feed/v1/wikipedia/en/onthisday/events/{NOW.month:02d}/{NOW.day:02d}")
    try:
        ev = sorted(d["events"], key=lambda x: -len(x.get("pages", [])))[:4]
        ev = sorted(ev, key=lambda x: x["year"])
        return "".join(f'<p class="wx"><b>{x["year"]}</b> &mdash; {E(x["text"])}</p>' for x in ev)
    except Exception as e:
        NOTES.append(f"onthisdate: {e}")
        return ""


def front_page():
    d = local("front.json")
    if not d:
        return ""
    out = []
    lead = d.get("lead")
    if lead:
        out.append('<article class="lead"><div class="kicker">{}</div><h2>{}</h2><p class="dek">{}</p>{}<p class="src">{}</p></article>'.format(
            E(lead.get("kicker", "")), E(lead.get("hed", "")), E(lead.get("dek", "")),
            "".join(f"<p>{E(p)}</p>" for p in lead.get("body", [])), E(lead.get("src", ""))))
    st = ""
    for x in d.get("stories", []):
        st += '<div class="story"><div class="kicker">{}</div><h3>{}</h3>{}<p class="src">{}</p></div>'.format(
            E(x.get("kicker", "")), E(x.get("hed", "")), "".join(f"<p>{E(p)}</p>" for p in x.get("body", [])), E(x.get("src", "")))
    if d.get("wire"):
        st += '<div class="story"><div class="kicker">Around the Nation</div><ul>{}</ul></div>'.format(
            "".join(f"<li><b>{E(w.get('lead',''))}.</b> {E(w.get('text',''))}</li>" for w in d["wire"]))
    if d.get("numbers"):
        st += '<div class="story"><div class="kicker">By the Numbers</div><table class="sd">{}</table></div>'.format(
            "".join(f"<tr><td class=t><b>{E(a)}</b></td><td class=t>{E(b)}</td></tr>" for a, b in d["numbers"]))
    out.append(f'<div class="stories">{st}</div>')
    return f'<section class="front" id="front"><p class="src">Front page written {E(d.get("as_of",""))}. Everything below updates hourly.</p>{"".join(out)}</section>'


# ---------- NBA leaders ----------
def nba_leaders():
    season = NOW.year + (1 if NOW.month >= 9 else 0)
    cats = [("Points", "offensive", "avgPoints"), ("Rebounds", "general", "avgRebounds"),
            ("Assists", "offensive", "avgAssists"), ("Steals", "defensive", "avgSteals"),
            ("Blocks", "defensive", "avgBlocks")]
    out = []
    for label, grp, stat_name in cats:
        d = get("https://site.web.api.espn.com/apis/common/v3/sports/basketball/nba/statistics/byathlete"
                f"?region=us&lang=en&contentorigin=espn&isqualified=true&page=1&limit=5&season={season}"
                f"&seasontype=2&sort={grp}.{stat_name}%3Adesc")
        try:
            names = next(c["names"] for c in d["categories"] if c["name"] == grp)
            idx = names.index(stat_name)
            rows = ""
            for a in d["athletes"][:5]:
                v = next(c["values"] for c in a["categories"] if c["name"] == grp)[idx]
                rows += (f'<tr><td class="t">{E(a["athlete"]["displayName"])} '
                         f'<span class="st">{E(a["athlete"].get("teamShortName", ""))}</span></td>'
                         f'<td class="n">{v:.1f}</td></tr>')
            out.append(f'<h4>{label}</h4><table class="sd">{rows}</table>')
        except Exception as e:
            NOTES.append(f"nba leaders {label}: {e}")
    return "".join(out) or '<p class="none">Leaders unavailable.</p>'


# ---------- weather ----------
def weather():
    p = get("https://api.weather.gov/points/34.3665,-89.5192")
    try:
        f = get(p["properties"]["forecast"])
        per = f["properties"]["periods"][:4]
        return "".join(
            f'<p class="wx"><b>{E(x["name"])}:</b> {x["temperature"]}&deg; {E(x["shortForecast"])}, wind {E(x["windSpeed"])}.</p>'
            for x in per)
    except Exception as e:
        NOTES.append(f"weather: {e}")
        return '<p class="none">Forecast unavailable.</p>'


def ears():
    """Today / tomorrow boxes: low / high plus the NWS forecast sentence."""
    p = get("https://api.weather.gov/points/34.3665,-89.5192")
    try:
        per = get(p["properties"]["forecast"])["properties"]["periods"]

        def blurb(x):
            sents = [t for t in re.split(r"(?<=[.!?])\s+", x["detailedForecast"]) if "wind" not in t.lower()]
            return E(" ".join(sents[:2]))

        def box(label, hi, lo, x):
            temps = (f'<span class="big">{lo}&deg;</span> / {hi}&deg;' if lo is not None and hi is not None
                     else f'<span class="big">{x["temperature"]}&deg;</span>')
            return f'<div class="ear"><b>{E(label)}</b> {temps}<div class="eart">{blurb(x)}</div></div>'

        a = per[0]
        if a["isDaytime"]:
            left = box("Today", a["temperature"], per[1]["temperature"], a)
            j = 2
        else:
            left = box("Tonight", None, None, a)
            j = 1
        b = per[j] if per[j]["isDaytime"] else per[j + 1]
        k = per.index(b)
        lo = per[k + 1]["temperature"] if k + 1 < len(per) else None
        right = box("Tomorrow" if j <= 2 else b["name"], b["temperature"], lo, b)
        return left, right
    except Exception as e:
        NOTES.append(f"ears: {e}")
        return '<div class="ear"></div>', '<div class="ear"></div>'


def ticker(label, items, extra=""):
    if not items:
        return ""
    track = "".join(items)
    return (f'<div class="tk{extra}" aria-label="{label}"><div class="tk-in"><div class="tk-track">{track}</div>'
            f'<div class="tk-track" aria-hidden="true">{track}</div></div></div>')


def market_ticker(rows):
    items = [f'<span><b>{E(n.upper() if n in INDEXES else n)}</b> {"" if n in INDEXES else "$"}{E(last)} '
             f'<em class="{arrow(chg)[0]}">{arrow(chg)[1]} {E(pct.lstrip("+-"))}</em></span>'
             for n, last, chg, pct in rows]
    if items:
        items.insert(0, '<span><b>MARKETS</b> <i>delayed quotes, refreshed hourly</i></span>')
    return ticker("Markets", items)


def score_ticker(leagues):
    items = []
    for name, rows in leagues:
        games = []
        for r in [r for r in rows if r["state"] != "pre"][:20]:
            ra = f'{r["ar"]} ' if r["ar"] < 26 else ""
            rh = f'{r["hr"]} ' if r["hr"] < 26 else ""
            games.append(f'<span>{E(ra + r["away"])} {E(str(r["as"]))}, {E(rh + r["home"])} '
                         f'{E(str(r["hs"]))} <i>{E(r["detail"])}</i></span>')
        if games:
            items += [f'<span><b>{name}</b></span>'] + games
    if items:
        items.insert(0, '<span><b>SCORES</b> <i>latest finals and games in progress</i></span>')
    return ticker("Scores", items, " tk-sc")


# ---------- markets ----------
MARKETS = [("Dow", ".DJI", "%5EDJI"), ("S&P 500", ".SPX", "%5EGSPC"), ("Nasdaq", ".IXIC", "%5EIXIC"),
           ("Russell 2000", ".RUT", "%5ERUT"), ("10-yr yield", "US10Y", "%5ETNX"), ("Crude oil", "@CL.1", "CL%3DF")]


COMPANIES = [("Apple", "AAPL"), ("Microsoft", "MSFT"), ("Alphabet", "GOOGL"), ("Nvidia", "NVDA"), ("Amazon", "AMZN"),
             ("SpaceX", "SPCX"), ("TSMC", "TSM"), ("Meta", "META"), ("Anthropic", "ANT"), ("Broadcom", "AVGO"),
             ("Tesla", "TSLA"), ("Lilly", "LLY"), ("Berkshire", "BRK.B"), ("Walmart", "WMT"), ("JPMorgan", "JPM"),
             ("Visa", "V"), ("Micron", "MU"), ("AMD", "AMD"), ("Exxon", "XOM"), ("J&J", "JNJ"),
             ("Mastercard", "MA"), ("ASML", "ASML")]
INDEXES = {m[0] for m in MARKETS}


def quotes():
    """(label, last, change, percent) from CNBC, with Yahoo filling any gaps. No key needed."""
    got = {}
    wanted = MARKETS + [(n, s, s.replace(".", "-")) for n, s in COMPANIES]
    syms = "%7C".join(m[1].replace("@", "%40") for m in wanted)
    d = get(f"https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?symbols={syms}&output=json")
    for q in ((d or {}).get("FormattedQuoteResult") or {}).get("FormattedQuote", []):
        if q.get("last"):
            got[q.get("symbol")] = (q["last"], q.get("change", ""), q.get("change_pct", ""))
    out = []
    for label, cnbc, yahoo in wanted:
        if cnbc not in got:
            y = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{yahoo}?range=1d&interval=1d", tries=1)
            try:
                m = y["chart"]["result"][0]["meta"]
                last, prev = m["regularMarketPrice"], m["chartPreviousClose"]
                got[cnbc] = (f"{last:,.2f}", f"{last - prev:+,.2f}", f"{(last - prev) / prev:+.2%}")
            except Exception as e:
                NOTES.append(f"quote {label}: {e}")
                continue
        out.append((label, *got[cnbc]))
    return out


def arrow(change):
    c = str(change).strip()
    if c.startswith("-"):
        return "dn", "&#9660;"
    if c.strip("+0.%") and c != "UNCH":
        return "up", "&#9650;"
    return "", ""


def market_table(rows):
    if not rows:
        return '<p class="none">Quotes unavailable.</p>'
    body = "".join(
        f'<tr><td class="t">{E(n)}</td><td class="n">{E(last)}</td>'
        f'<td class="n {arrow(chg)[0]}">{E(chg)}</td><td class="n {arrow(chg)[0]}">{E(pct)}</td></tr>'
        for n, last, chg, pct in rows)
    return (f'<table class="sd"><tr><th></th><th>Last</th><th>Chg</th><th>Pct</th></tr>{body}</table>'
            f'<p class="src">As of {NOW.strftime("%-I:%M %p")} CT; quotes may be delayed.</p>')


# ---------- hand-refreshed tables ----------
def kenpom():
    d = local("kenpom.json")
    if not d:
        return '<p class="none">KenPom table not loaded yet.</p>'
    rows = "".join(
        f'<tr><td class="n">{r[0]}</td><td class="t{" ole" if "Mississippi" in r[1] and "State" not in r[1] else ""}">{E(r[1])}</td>'
        f'<td class="n">{E(r[2])}</td><td class="n">{E(r[3])}</td><td class="n">{E(r[4])}</td></tr>'
        for r in d["rows"][:25])
    return (f'<table class="sd"><tr><th>#</th><th></th><th>Conf</th><th>W-L</th><th>AdjEM</th></tr>{rows}</table>'
            f'<p class="src">KenPom, as of {E(d.get("as_of", "?"))}.</p>')


def prep():
    d = local("prep.json")
    if not d:
        return '<p class="none">Prep scores not loaded yet.</p>'
    return "".join(f'<h4>{E(k)}</h4>' + "".join(f"<p class=wx>{E(x)}</p>" for x in v)
                   for k, v in d.get("groups", {}).items()) + f'<p class="src">As of {E(d.get("as_of", "?"))}.</p>'


# ---------- written pages (data/inside.json) ----------
INSIDE = local("inside.json") or {}


def story(x):
    return '<div class="story"><div class="kicker">{}</div><h3>{}</h3>{}<p class="src">{}</p></div>'.format(
        E(x.get("kicker", "")), E(x.get("hed", "")), "".join(f"<p>{E(p)}</p>" for p in x.get("body", [])), E(x.get("src", "")))


def flag(anchor, title, note=""):
    return f'<div class="flag" id="{anchor}"><h2>{E(title)}</h2><span>{E(note)}</span></div>'


def written():
    return f'Written {INSIDE.get("as_of", "?")}'


def brief():
    items = INSIDE.get("brief")
    if not items:
        return ""
    return ('<section class="brief"><h3>If You Read Nothing Else</h3><ol>' + "".join(f"<li>{E(i)}</li>" for i in items)
            + f'</ol><p class="src">{E(written())}</p></section>')


def desk(key, title):
    xs = INSIDE.get(key)
    return flag(key, title, written()) + f'<div class="stories">{"".join(map(story, xs))}</div>' if xs else ""


# ---------- college sports on TV ----------
BIG_TV = {"ABC", "CBS", "NBC", "FOX", "ESPN", "ESPN2", "ESPNU", "FS1", "FS2", "CW", "The CW", "TNT", "TBS", "truTV",
          "SECN", "SEC Network", "ACCN", "BTN", "CBSSN", "USA Net", "NFL Net"}


def tv_day(path, extra, day, mark=""):
    d = get(f"{SITE}/{path}/scoreboard?limit=300{extra}&dates={day:%Y%m%d}", tries=1)
    rows = []
    for ev in (d or {}).get("events", []):
        try:
            c = ev["competitions"][0]
            nets = [n for b in c.get("broadcasts", []) for n in b.get("names", [])]
            if not nets:
                continue
            t = {x["homeAway"]: x for x in c["competitors"]}
            names, ranks = [], []
            for side in ("away", "home"):
                r = (t[side].get("curatedRank") or {}).get("current", 99)
                ranks.append(r)
                nm = t[side]["team"].get("shortDisplayName") or t[side]["team"]["displayName"]
                names.append(f"{r} {nm}" if 0 < r < 26 else nm)
            when = datetime.fromisoformat(ev["date"].replace("Z", "+00:00")).astimezone(ZoneInfo("America/Chicago"))
            ole = any(t[x]["team"].get("location") == "Ole Miss" for x in t)
            big = any(n in BIG_TV for n in nets)
            score = (0 if ole else 1, 0 if min(ranks) < 26 else 1, 0 if big else 1)
            rows.append((score, when, names, nets[0], ole, big, mark))
        except Exception as e:
            NOTES.append(f"tv {path}: {e}")
    return rows


def tv_list(label, rows, limit=24):
    rows = sorted(sorted(rows, key=lambda r: r[0])[:limit], key=lambda r: r[1])
    if not rows:
        return ""
    out = "".join(
        f'<div class="tvrow{" hl" if ole else ""}"><span class="tm">{when.strftime("%-I:%M %p").replace(":00", "")}</span>'
        f'<span>{E(names[0])} at {E(names[1])}{mark}</span><span class="nw{" big" if big else ""}">{E(net)}</span></div>'
        for _, when, names, net, ole, big, mark in rows)
    return f'<div class="tvday"><h4>{E(label)}</h4>{out}</div>'


def college_tv():
    cols = []
    for i, word in ((0, "Today"), (1, "Tomorrow")):
        day = NOW + timedelta(days=i)
        hoops = (tv_day("basketball/mens-college-basketball", "&groups=50", day)
                 + tv_day("basketball/womens-college-basketball", "&groups=50", day, " (W)"))
        cols.append(tv_list(f"Hoops {word}, {day:%A}", hoops))
    for i in range(7):
        day = NOW + timedelta(days=i)
        ball = (tv_day("football/college-football", "&groups=80", day)
                + tv_day("football/college-football", "&groups=81", day, " (FCS)"))
        if ball:
            cols.append(tv_list(f"Football, {day:%A, %b %-d}", ball))
            break
    body = "".join(cols)
    if not body:
        return ""
    return flag("tv", "College Sports on TV", "Times Central; national networks in bold") + f'<div class="tv">{body}</div>'


# ---------- almanac ----------
def sun_times(day, lat=34.3665, lon=-89.5192):
    """NOAA approximation; good to a couple of minutes."""
    g = 2 * math.pi / 365 * (day.timetuple().tm_yday - 1)
    eq = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g)
                   - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    dec = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g)
           + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    la = math.radians(lat)
    ha = math.degrees(math.acos(math.cos(math.radians(90.833)) / (math.cos(la) * math.cos(dec)) - math.tan(la) * math.tan(dec)))
    midnight = datetime(day.year, day.month, day.day, tzinfo=ZoneInfo("UTC"))
    at = lambda mins: (midnight + timedelta(minutes=mins)).astimezone(ZoneInfo("America/Chicago"))
    return at(720 - 4 * (lon + ha) - eq), at(720 - 4 * (lon - ha) - eq)


def moon():
    age = ((NOW - datetime(2000, 1, 6, 18, 14, tzinfo=ZoneInfo("UTC"))).total_seconds() / 86400) % 29.530588
    names = ["New moon", "Waxing crescent", "First quarter", "Waxing gibbous", "Full moon",
             "Waning gibbous", "Last quarter", "Waning crescent"]
    return names[int((age / 29.530588) * 8 + 0.5) % 8]


def almanac():
    up, down = sun_times(NOW.date())
    mins = int((down - up).total_seconds() // 60)
    fmt = lambda t: t.strftime("%-I:%M %p")
    return (f'<p class="wx">Sun rises {fmt(up)}, sets {fmt(down)}: {mins // 60} hr {mins % 60} min of daylight.</p>'
            f'<p class="wx">Moon: {moon().lower()}.</p>')


def local_pages():
    xs = INSIDE.get("local") or []
    around = "".join(f'<p class="wx"><b>{E(a)}.</b> {E(b)}</p>' for a, b in INSIDE.get("around_town", []))
    side = (f'<div class="story"><div class="kicker">Around Town</div>{around}</div>' if around else "")
    side += f'<div class="story"><div class="kicker">Almanac</div>{almanac()}</div>'
    return flag("local", "Oxford & Lafayette County", written()) + f'<div class="stories">{"".join(map(story, xs))}{side}</div>'


# ---------- puzzles ----------
def crossword():
    x = INSIDE.get("crossword") or {}
    g = x.get("rows", [])
    if len(g) != 5 or any(len(r) != 5 for r in g):
        return ""

    def letter(r, c):
        return 0 <= r < 5 and 0 <= c < 5 and g[r][c] != "#"
    n, cells, across, down = 0, "", [], []
    for r in range(5):
        for c in range(5):
            if not letter(r, c):
                cells += '<div class="blk"></div>'
                continue
            a = not letter(r, c - 1) and letter(r, c + 1)
            d = not letter(r - 1, c) and letter(r + 1, c)
            num = ""
            if a or d:
                n += 1
                num = f"<small>{n}</small>"
                across += [n] if a else []
                down += [n] if d else []
            cells += f'<div>{num}<input maxlength="1" data-a="{E(g[r][c])}" aria-label="Row {r + 1}, column {c + 1}"></div>'
    if len(across) != len(x.get("across", [])) or len(down) != len(x.get("down", [])):
        NOTES.append("crossword: clue count does not match grid")
        return ""
    clues = lambda title, nums, texts: f"<p><b>{title}</b></p>" + "".join(
        f'<p class="wx"><b>{k}</b> {E(t)}</p>' for k, t in zip(nums, texts))
    return (f'<div class="story"><div class="kicker">The Mini</div><div class="xw">{cells}</div>'
            f'<p><button type="button" id="xwc">Check</button> <button type="button" id="xwr">Reveal</button></p>'
            f'{clues("Across", across, x["across"])}{clues("Down", down, x["down"])}</div>')


def puzzles():
    out = crossword()
    q = (local("front.json") or {}).get("quiz")
    if q:
        out += ('<div class="story"><div class="kicker">News Quiz</div><p>{}</p><ol type="A">{}</ol>'
                '<details><summary>Answer</summary>{}</details></div>').format(
            E(q.get("q", "")), "".join(f"<li>{E(o)}</li>" for o in q.get("options", [])), E(q.get("answer", "")))
    return flag("puzzles", "Puzzles") + f'<div class="stories">{out}</div>' if out else ""


def atlantic():
    xs = [x for x in INSIDE.get("atlantic", []) if str(x.get("url", "")).startswith("https://www.theatlantic.com/")]
    if not xs:
        return ""
    body = "".join(
        f'<div class="story"><div class="kicker">{E(x.get("kicker", ""))}</div>'
        f'<h3><a href="{E(x["url"])}">{E(x.get("hed", ""))}</a></h3><p>{E(x.get("summary", ""))}</p>'
        f'<p class="src">By {E(x.get("by", "The Atlantic"))}</p></div>' for x in xs)
    return flag("atlantic", "From The Atlantic", written()) + f'<div class="stories">{body}</div>'


# ---------- assemble ----------
ncaam = scoreboard("basketball/mens-college-basketball", "&groups=50")
cfb = scoreboard("football/college-football", "&groups=80")
nba = scoreboard("basketball/nba")
nhl = scoreboard("hockey/nhl")
nfl = scoreboard("football/nfl")
QUOTES = quotes()

NBA_COLS = [("W", ("wins",)), ("L", ("losses",)), ("PCT", ("winPercent",)), ("GB", ("gamesBehind",)), ("STRK", ("streak",))]
NHL_COLS = [("GP", ("gamesPlayed",)), ("W", ("wins",)), ("L", ("losses",)), ("OT", ("otLosses",)), ("PTS", ("points",))]
NFL_COLS = [("W", ("wins",)), ("L", ("losses",)), ("T", ("ties",)), ("PCT", ("winPercent",))]

cards = [
    ("Ole Miss basketball", ole_schedule("basketball/mens-college-basketball")),
    ("Ole Miss women's basketball", ole_schedule("basketball/womens-college-basketball")),
    ("Ole Miss football", ole_schedule("football/college-football", 3)),
    ("Oxford forecast", weather()),
    ("On this date", on_this_date()),
    ("Markets", market_table(QUOTES)),
    ("College basketball scores", score_table(ncaam, 45)),
    ("Top 25 men's basketball", poll("basketball/mens-college-basketball", "AP poll")),
    ("KenPom top 25", kenpom()),
    ("Top 25 women's basketball", poll("basketball/womens-college-basketball", "AP poll")),
    ("College football scores", score_table(cfb, 30)),
    ("College football: AP Top 25", poll("football/college-football", "AP poll", "AP")),
    ("College football: CFP ranking", poll("football/college-football", "CFP", "playoff")),
    ("NFL lines", lines("football/nfl")),
    ("NFL scores", score_table(nfl)),
    ("NFL standings", standings("football/nfl", NFL_COLS)),
    ("NBA scores", score_table(nba)),
    ("NBA standings", standings("basketball/nba", NBA_COLS)),
    ("NBA leaders", nba_leaders()),
    ("NHL scores", score_table(nhl)),
    ("NHL standings", standings("hockey/nhl", NHL_COLS)),
    ("Premier League", league_table("eng.1", "")),
    ("Premier League results", recent_results("soccer/eng.1")),
    ("La Liga", league_table("esp.1", "")),
    ("Serie A", league_table("ita.1", "")),
    ("Bundesliga", league_table("ger.1", "")),
    ("EFL Championship", league_table("eng.2", "")),
    ("EFL League One", league_table("eng.3", "")),
    ("EFL League Two", league_table("eng.4", "")),
    ("Champions League", league_table("uefa.champions", "")),
    ("Europa League", league_table("uefa.europa", "")),
    ("Conference League", league_table("uefa.europa.conf", "")),
    ("MLS Cup playoffs", recent_results("soccer/usa.1", 7)),
    ("Mississippi prep scoreboard", prep()),
]

CSS = """
:root{--ink:#161616;--mute:#6e6c67;--rule:#cfccc4;--paper:#f1efea;--red:#8b1a1a}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.4 Georgia,serif}
.w{max-width:1180px;margin:0 auto;padding:0 20px 48px}
.dl{display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;border-top:1px solid var(--ink);border-bottom:3px double var(--ink);padding:7px 0;font:700 12px system-ui,sans-serif}
.dl span{font-weight:500}
.front{margin:14px 0 6px}.lead h2{font:900 34px/1.08 Georgia,serif;text-transform:none;letter-spacing:0;margin:2px 0 6px}.kicker{font:700 11px system-ui,sans-serif;letter-spacing:.08em;text-transform:uppercase;color:var(--red)}.dek{font-style:italic;color:var(--mute)}.stories{columns:3 300px;column-gap:26px;margin-top:10px}.story{break-inside:avoid;margin-bottom:16px;padding-top:6px;border-top:1px solid var(--rule)}.story h3{font:700 20px/1.15 Georgia,serif;margin:2px 0 6px}.lead p,.story p{margin:6px 0}.story ul{padding-left:18px;margin:4px 0}.grid{columns:3 340px;column-gap:26px;margin-top:16px}
section{break-inside:avoid;margin:0 0 22px;padding-top:6px;border-top:2px solid var(--ink)}
h2{font:800 13px system-ui,sans-serif;letter-spacing:.06em;text-transform:uppercase;margin:4px 0 8px}
h4{font:700 11px system-ui,sans-serif;letter-spacing:.05em;text-transform:uppercase;color:var(--mute);margin:12px 0 3px}
table{width:100%;border-collapse:collapse;font:13px/1.35 system-ui,sans-serif}
td,th{padding:3px 4px;border-bottom:1px solid var(--rule);text-align:right}td.t,th:first-child{text-align:left}th{font-size:10px;color:var(--mute);font-weight:600}
td.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
tr.g td.t{width:36%}tr.g td.n{width:9%}td.st{color:var(--mute);font-size:11px;text-align:right;white-space:nowrap}
.w{}td.w{font-weight:700}tr.ole td,td.ole{background:#f6e3e3;color:var(--red);font-weight:700}
sup{font-size:9px;color:var(--mute)}
.wx{margin:4px 0}.none,.src{color:var(--mute);font:12px system-ui,sans-serif}
.ft{margin-top:10px;font:12px system-ui,sans-serif;color:var(--mute);border-top:1px solid var(--rule);padding-top:8px}
.mast{display:grid;grid-template-columns:200px 1fr 200px;align-items:center;gap:14px;padding:16px 0 6px}
.mast>*{min-width:0}
.ear{border:1px solid var(--ink);padding:8px 10px;text-align:center;font:11px/1.35 system-ui,sans-serif;box-sizing:border-box}
.ear .big{font:700 20px Georgia,serif}
.index{display:flex;flex-wrap:wrap;gap:4px 18px;justify-content:center;font:11.5px system-ui,sans-serif;padding:6px 0;border-bottom:1px solid var(--rule)}
.index a{color:inherit;text-decoration:none}.index a span{color:var(--mute);margin-left:4px}
.tk{overflow:hidden;border-bottom:3px double var(--ink);font:12px system-ui,sans-serif;padding:6px 0;white-space:nowrap}
.tk-in{display:flex;width:max-content;animation:tk 180s linear infinite}.tk:hover .tk-in{animation-play-state:paused}
.tk-track{display:flex;gap:22px;padding-right:22px;flex:none}.tk-track i{color:var(--mute);font-style:normal}
@keyframes tk{to{transform:translateX(-50%)}}
.grid{columns:4 240px;column-gap:18px;column-rule:1px solid var(--ink);margin-top:10px}
section{break-inside:auto;margin:0 0 10px;padding-top:0;border-top:0}
.front{margin-top:8px}
.grid h2{font:700 13.5px/1.2 "Libre Baskerville","Century Schoolbook",Georgia,serif;text-transform:none;letter-spacing:0;text-align:center;border-bottom:1px solid var(--ink);padding:4px 0 3px;margin:0 0 3px;break-after:avoid}
.grid h4{font:700 10.5px/1.2 system-ui,sans-serif;letter-spacing:.05em;text-transform:uppercase;color:var(--ink);margin:7px 0 1px;break-after:avoid}
.grid table{font-size:11.5px;line-height:1.22}
.grid tr{break-inside:avoid}
.grid td.st{white-space:normal;min-width:66px;font-size:10.5px;line-height:1.15}.grid tr.g td.t{width:auto}
.grid td,.grid th{padding:1.5px 2px;border-bottom:1px dotted var(--rule)}
.grid th{font-size:10px;font-weight:700;color:var(--ink);border-bottom:1px solid var(--ink);text-transform:uppercase}
.grid .wx{margin:2px 0;font:11.5px/1.25 system-ui,sans-serif}
.grid .none,.grid .src{font-size:10.5px}
.ear{font:11px/1.3 system-ui,sans-serif;text-align:left}
.ear b{font-size:10px;letter-spacing:.06em;text-transform:uppercase}
.eart{margin-top:3px;color:#363533}
@media(max-width:1000px){.mast{grid-template-columns:1fr 1fr;gap:10px;padding-top:12px}.nameplate{grid-column:1/-1;order:-1}}
@media(max-width:720px){.mast{grid-template-columns:1fr}.ear{display:none}.dl{justify-content:center;text-align:center;gap:2px 12px}.dl span{order:3;width:100%}}
.up{color:#1c6b32}.dn{color:var(--red)}.tk-track i.up{color:#1c6b32}.tk-track i.dn{color:var(--red)}
@media(prefers-reduced-motion:reduce){.tk-in{animation:none}.tk{overflow-x:auto}}
@media(prefers-color-scheme:dark){.up,.tk-track i.up{color:#7fd093}.dn,.tk-track i.dn{color:#f0a8a8}:root{--ink:#e8e6e0;--mute:#a09d95;--rule:#3a3935;--paper:#15140f}tr.ole td,td.ole{background:#3a1c1c;color:#f0a8a8}}
"""

CHOMSKY = base64.b64encode((HERE / "fonts" / "Chomsky.woff2").read_bytes()).decode()
CSS = '@font-face{font-family:"Chomsky";src:url(data:font/woff2;base64,' + CHOMSKY + ') format("woff2");font-display:block}' + CSS + """
:root{--head:"Frank Ruhl Libre",Georgia,serif;--body:"Gelasio",Georgia,serif;--sans:"Libre Franklin","Helvetica Neue",Arial,sans-serif;--ink2:#363533}
body{font-family:var(--body)}
.topline{display:flex;justify-content:space-between;align-items:flex-end;gap:12px;padding:14px 0 5px;border-bottom:3px double var(--ink);font:11px var(--sans);letter-spacing:.12em;text-transform:uppercase}
.edswitch{white-space:nowrap}
.edswitch button{font:inherit;letter-spacing:inherit;text-transform:inherit;background:none;border:1px solid var(--rule);padding:1px 7px;margin-left:3px;cursor:pointer;color:var(--mute)}
.edswitch button.on{border-color:var(--ink);color:var(--ink);font-weight:700}
.mast{grid-template-columns:190px 1fr 190px;padding:0;border-bottom:1px solid var(--ink)}
.ear{border:2px solid var(--ink);padding:8px 10px;text-align:center;font:11px/1.35 var(--sans)}
.ear b{display:block}.ear .big{font:700 20px var(--head)}
.nameplate{text-align:center;min-width:0;container-type:inline-size;padding:6px 0}
.nameplate h1{font-family:"Chomsky",serif;font-weight:400;font-size:min(92px,11cqw);line-height:1;margin:0;white-space:nowrap}
.motto{border-top:1px solid var(--ink);border-bottom:1px solid var(--ink);padding:3px 0;margin:6px 24px 0;font:italic 13px "Libre Caslon Text",Georgia,serif;letter-spacing:.08em;color:var(--ink2)}
.dl,.index,.tk,table,.src,.none,.ft,.kicker,.grid h4,.grid .wx{font-family:var(--sans)}
.dl{border-top:0}
.tk{border-bottom:3px double var(--ink)}.tk:not(.tk-sc){border-bottom:1px solid var(--rule)}
.tk-in{animation-duration:150s}.tk-track b{margin-right:3px}.tk-track em{font-style:italic}
em.up,.up{color:#2f5d34}em.dn,.dn{color:var(--red)}
.lead h2,.story h3{font-family:var(--head)}
body.wsj{--head:"Source Serif 4",Georgia,serif;--body:"Source Serif 4",Georgia,serif;--sans:"Inter","Helvetica Neue",Arial,sans-serif}
body.wsj .nameplate h1{font-family:"Playfair Display",Georgia,serif;font-weight:700;letter-spacing:-.8px;font-size:min(76px,8.2cqw)}
body.wsj .motto{font-family:"Source Serif 4",Georgia,serif}
@media(max-width:1000px){.mast{grid-template-columns:1fr 1fr;padding-bottom:8px}}
@media(max-width:720px){.mast{grid-template-columns:1fr;padding-bottom:0}.motto{margin:6px 0 0;font-size:11.5px}.topline .hide-m{display:none}}
@media(prefers-color-scheme:dark){:root{--ink2:#cfccc4}em.up,.up{color:#7fd093}em.dn,.dn{color:#f0a8a8}}
"""

CSS += """
.brief{background:rgba(0,0,0,.05);border-left:4px solid var(--ink);padding:10px 16px;margin:14px 0 0}
.brief h3{font:800 12px var(--sans);letter-spacing:.08em;text-transform:uppercase;margin:0 0 6px}
.brief ol{margin:0;padding-left:20px;columns:2 340px;column-gap:28px}.brief li{margin-bottom:4px;break-inside:avoid}
.flag{display:flex;align-items:baseline;justify-content:space-between;gap:12px;border-top:4px solid var(--ink);border-bottom:1px solid var(--ink);margin-top:30px;padding:5px 0}
.flag h2{font:900 28px var(--head);text-transform:none;letter-spacing:-.3px;margin:0}.flag span{font:12px var(--sans);color:var(--mute);text-align:right}
.tv{columns:3 320px;column-gap:22px;column-rule:1px solid var(--rule);font:12.5px var(--sans)}
.tv h4{font:800 11px var(--sans);letter-spacing:.08em;text-transform:uppercase;margin:10px 0 3px;break-after:avoid}
.tvrow{display:grid;grid-template-columns:62px 1fr auto;gap:8px;padding:4px 0;border-bottom:1px dotted var(--rule);break-inside:avoid}
.tvrow .nw{color:var(--mute);text-align:right}.tvrow .nw.big{color:var(--ink);font-weight:700}.tvrow.hl{font-weight:700;color:var(--red)}
.xw{display:grid;grid-template-columns:repeat(5,48px);grid-auto-rows:48px;border:2px solid var(--ink);width:max-content}
.xw div{position:relative;border:1px solid var(--ink);background:#fbfaf7;color:#161616}.xw div.blk{background:var(--ink)}
.xw small{position:absolute;top:1px;left:3px;font:10px var(--sans)}
.xw input{width:100%;height:100%;border:0;background:transparent;color:#161616;text-align:center;text-transform:uppercase;font:700 22px var(--sans);padding-top:6px}
.xw input.ok{color:#2f5d34}.xw input.bad{color:#8b1a1a}
.story h3 a{color:inherit}
"""

XW = """<script>(function(){var i=[].slice.call(document.querySelectorAll('.xw input'));if(!i.length)return;
i.forEach(function(e,k){e.oninput=function(){e.className='';e.value=e.value.slice(-1);if(e.value&&i[k+1])i[k+1].focus()}});
document.getElementById('xwc').onclick=function(){i.forEach(function(e){if(e.value)e.className=e.value.toUpperCase()===e.dataset.a?'ok':'bad'})};
document.getElementById('xwr').onclick=function(){i.forEach(function(e){e.value=e.dataset.a;e.className='ok'})}})();</script>"""

def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


body = "".join(f'<section id="{slug(t)}"><h2>{E(t)}</h2>{h}</section>' for t, h in cards)
EAR_L, EAR_R = ears()
TICKERS = market_ticker(QUOTES) + score_ticker([("NFL", nfl), ("NBA", nba), ("NHL", nhl), ("COLLEGE HOOPS", ncaam), ("COLLEGE FOOTBALL", cfb)])
EDNO = 16 + (NOW.date() - datetime(2026, 12, 8).date()).days
SWITCH = """<script>(function(){function set(e){document.body.classList.toggle('wsj',e==='wsj');
document.querySelectorAll('.edswitch button').forEach(function(x){x.classList.toggle('on',x.dataset.ed===e)});try{localStorage.setItem('ed',e)}catch(_){}}
var s=null;try{s=localStorage.getItem('ed')}catch(_){}set(s||'nyt');
document.querySelectorAll('.edswitch button').forEach(function(x){x.onclick=function(){set(x.dataset.ed)}})})();</script>"""
page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>The Daily Mississippian</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Frank+Ruhl+Libre:wght@500;700;900&family=Gelasio:ital,wght@0,400;0,600;1,400&family=Libre+Caslon+Text:ital@1&family=Libre+Franklin:wght@400;500;700;800&family=Playfair+Display:wght@700;800&family=Source+Serif+4:wght@400;700&family=Inter:wght@400;500;700;800&display=swap" rel="stylesheet">
<style>{CSS}</style></head><body><div class="w">
<div class="topline"><span class="hide-m">Morning Edition</span><b>{NOW.strftime("%A, %B %-d, %Y")}</b><span class="edswitch">Type: <button data-ed="nyt" class="on">Times</button><button data-ed="wsj">Journal</button></span></div>
<header class="mast">{EAR_L}<div class="nameplate"><h1>The Daily Mississippian</h1><div class="motto">&ldquo;All the News That Fits Before Coffee&rdquo;</div></div>{EAR_R}</header>
<div class="dl"><b>VOL. I &middot; No. {EDNO}</b><span>Oxford, Miss. &mdash; updated {NOW.strftime("%-I:%M %p").replace("AM","a.m.").replace("PM","p.m.")} {NOW.strftime("%A")}</span><b>ONE READER</b></div>
{TICKERS}
<nav class="index" aria-label="Index"><b>Inside</b><a href="#front">Front page</a><a href="#world">World</a><a href="#business">Business</a><a href="#sports">Sports</a><a href="#markets">Markets</a><a href="#tv">College TV</a><a href="#local">Local</a><a href="#puzzles">Puzzles</a><a href="#atlantic">The Atlantic</a></nav>
{brief()}{front_page()}{desk("world", "World")}{desk("business", "Business")}{flag("sports", "Sports", "Scores and tables, rebuilt hourly")}<div class="grid">{body}</div>
{college_tv()}{local_pages()}{puzzles()}{atlantic()}
<p class="ft"><a href="../">Nick's stuff</a> &middot; <a href="../bigboard/">The Big Board</a></p>
</div>{SWITCH}{XW}</body></html>"""
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "index.html").write_text(page)
(OUT / "build_notes.txt").write_text("\n".join(NOTES) or "ok")
print("\n".join(NOTES) or "ok")
