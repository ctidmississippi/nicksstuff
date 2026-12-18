"""Shared helpers for the agates built Dec. 13, 2026 (Playoff, SEC, Tennis, Bracket, World Cup).

Stdlib only. Each agate's build.py imports this, fetches ESPN's public JSON, and writes its own index.html
in the College Scoreboard's agate look (agatekit/style.css). If a fetch fails, the page says what is pending
instead of failing, so the hourly site build always has something to publish.
"""
import datetime as dt, html, json, os, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo

CT = ZoneInfo("America/Chicago")
NOW = dt.datetime.now(CT)
if os.environ.get("AGATE_TODAY"):  # for testing a build as of another day
    NOW = dt.datetime.combine(dt.date.fromisoformat(os.environ["AGATE_TODAY"]), NOW.time(), CT)
TODAY = NOW.date()
SITE = "https://site.api.espn.com/apis/site/v2/sports/"
STAND = "https://site.api.espn.com/apis/v2/sports/"
HERE = os.path.dirname(os.path.abspath(__file__))
OFFLINE = os.environ.get("AGATE_OFFLINE") == "1"   # build the page shell with no fetches (for the committed copy)
e_ = html.escape
OLE_MISS_ID = "145"
ERRORS = []


def get(url):
    if OFFLINE:
        return None
    err = None
    for _ in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "agate-builder (nicholasncarr.com)"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as ex:
            err = str(ex)[:90]
    ERRORS.append(f"{url[:120]}: {err}")
    return None


def fetch_all(reqs, workers=12):
    """reqs: dict key -> url. Returns dict key -> parsed JSON or None."""
    with ThreadPoolExecutor(workers) as ex:
        return dict(zip(reqs, ex.map(get, reqs.values())))


def ymd(d):
    return d.strftime("%Y%m%d")


def days(a, b):
    d = a
    while d <= b:
        yield d
        d += dt.timedelta(days=1)


MON = ["Jan.", "Feb.", "March", "April", "May", "June", "July", "Aug.", "Sept.", "Oct.", "Nov.", "Dec."]
WD = ["Mon.", "Tues.", "Wed.", "Thurs.", "Fri.", "Sat.", "Sun."]


def md(d):
    return f"{MON[d.month - 1]} {d.day}"


def wmd(d):
    return f"{WD[d.weekday()]}, {md(d)}"


def tstr(w):
    return w.strftime("%-I:%M").replace(":00", "") + (" a.m." if w.hour < 12 else " p.m.")


def when(ev_date):
    return dt.datetime.fromisoformat(ev_date.replace("Z", "+00:00")).astimezone(CT)


def headline(comp):
    return " ".join((n.get("headline") or n.get("text") or "") for n in comp.get("notes", []) if (n.get("headline") or n.get("text")))


def tv(comp):
    names = []
    for b in comp.get("broadcasts", []) or []:
        for n in b.get("names", []) or []:
            if n not in names:
                names.append(n)
    if not names:
        for b in comp.get("geoBroadcasts", []) or []:
            n = (b.get("media") or {}).get("shortName")
            if n and n not in names:
                names.append(n)
    return ", ".join(names)


def num(x):
    try:
        return int(float(x))
    except Exception:
        return None


def seed_of(c, max_seed=16):
    s = c.get("seed")
    if s not in (None, "", 0, "0"):
        return str(s).strip()
    r = (c.get("curatedRank") or {}).get("current")
    if r and 0 < r <= max_seed:
        return str(r)
    return ""


def team_label(t, nfl=False):
    """t is an ESPN team dict."""
    loc = t.get("location") or t.get("shortDisplayName") or t.get("displayName") or "TBD"
    if nfl and loc in ("New York", "Los Angeles", "LA"):
        return ("N.Y. " if loc == "New York" else "L.A. ") + (t.get("name") or t.get("shortDisplayName") or "")
    return loc


def parse_game(ev, nfl=False, max_seed=16):
    c = ev["competitions"][0]
    st = (ev.get("status") or c.get("status") or {}).get("type", {})
    comps = sorted(c.get("competitors", []), key=lambda x: x.get("homeAway") != "away")
    teams = []
    for x in comps:
        t = x.get("team") or {}
        loc = t.get("location") or ""
        tbd = not loc or loc.upper().startswith("TBD") or loc.upper().startswith("TBA")
        teams.append(dict(id=str(t.get("id", "")), name=None if tbd else team_label(t, nfl), seed=seed_of(x, max_seed),
                          score=num(x.get("score")), win=bool(x.get("winner")), home=x.get("homeAway") == "home",
                          leaders=x.get("leaders") or [], rank=(x.get("curatedRank") or {}).get("current")))
    return dict(id=ev.get("id"), when=when(ev["date"]), state=st.get("state"), detail=st.get("shortDetail", ""),
                completed=st.get("completed"), neutral=c.get("neutralSite"), head=headline(c), tv=tv(c), teams=teams,
                venue=((c.get("venue") or {}).get("fullName") or ""),
                city=(((c.get("venue") or {}).get("address") or {}).get("city") or ""))


def events(res_values):
    seen, out = set(), []
    for r in res_values:
        for ev in (r or {}).get("events", []) or []:
            if ev.get("id") in seen:
                continue
            seen.add(ev.get("id"))
            out.append(ev)
    return out


def tn(t, seeds=True):
    if not t or not t.get("name"):
        return '<span class="pend">TBD</span>'
    s = f'<span class="seed">{e_(t["seed"])}</span>' if seeds and t.get("seed") else ""
    return s + e_(t["name"])


def is_om(g):
    return any(t.get("id") == OLE_MISS_ID for t in g["teams"])


def game_line(g, seeds=True, show_date=True, show_tv=True, extra=""):
    """One agate line: result, live score or schedule."""
    a, h = g["teams"][0], g["teams"][1] if len(g["teams"]) > 1 else {}
    sep = "vs." if g["neutral"] else "at"
    cls = "g" + (" om" if is_om(g) else "")
    dt_ = (wmd(g["when"].date()) + " · ") if show_date else ""
    data = e_(" ".join(t.get("name") or "" for t in g["teams"]))
    tvs = f' <span class="tv">{e_(g["tv"])}</span>' if show_tv and g["tv"] else ""
    ex = f' <span class="note">({e_(extra)})</span>' if extra else ""
    if g["state"] == "post":
        w, l = (a, h) if (a.get("win") or (not h.get("win") and (a.get("score") or 0) > (h.get("score") or 0))) else (h, a)
        det = g["detail"] if g["detail"] not in ("Final", "FT") else ""
        det = f' <span class="note">({e_(det)})</span>' if det else ""
        return f'<div class="{cls}" data-t="{data}">{tn(w, seeds)} {w.get("score")}, {tn(l, seeds)} {l.get("score")}{det}{ex}</div>'
    if g["state"] == "in":
        return (f'<div class="ln {cls}" data-t="{data}"><span>{tn(a, seeds)} {a.get("score")}, {sep} {tn(h, seeds)} {h.get("score")}{ex}</span>'
                f'<span class="live">{e_(g["detail"])}</span></div>')
    tm = "TBA" if g["detail"] in ("TBD", "TBA") or "TBD" in g["detail"] else tstr(g["when"])
    return (f'<div class="ln {cls}" data-t="{data}"><span>{tn(a, seeds)} {sep} {tn(h, seeds)}{ex}{tvs}</span>'
            f'<span>{dt_}{tm}</span></div>')


def blk(h, body, cls=""):
    # A long list may run on into the next column (class "flow"), so a section fills the screen's width
    # instead of stacking down one column while the others sit empty.
    if body.count('class="fact') + body.count('class="ln') + body.count("<tr") > 8 and "<table" not in body:
        cls = (cls + " flow").strip()
    return f'<div class="blk {cls}"><h3>{e_(h)}</h3>{body}</div>'


def note(h, text, cls=""):
    return blk(h, f'<div class="note">{text}</div>', cls)


def run_in(k):
    """A label run in ahead of its item, newspaper style: plain type and a colon, no bold."""
    k = e_(k)
    return k if not k or k[-1] in ".:?!" else k + ":"


def facts(h, pairs):
    return blk(h, "".join(f'<div class="fact">{run_in(k)} {v}</div>' for k, v in pairs))


def table(h, cols, rows, cls="", om_rows=()):
    th = "".join(f"<th>{e_(str(c))}</th>" for c in cols)
    tr = ""
    for i, r in enumerate(rows):
        oc = ' class="g om"' if i in om_rows else ' class="g"'
        tr += f'<tr{oc} data-t="{e_(str(r[1] if len(r) > 1 else r[0]))}">' + "".join(f"<td>{c}</td>" for c in r) + "</tr>"
    # A long, narrow table (a top-32 list) is cut into pieces of about 16 rows that run on into the
    # next columns, each with its own header row, so it fills the width instead of one long column.
    n = len(rows)
    if n > 18 and len(cols) < 8:
        k = -(-n // 16); size = -(-n // k)
        trs = re.findall(r"<tr.*?</tr>", tr, re.S)
        parts = "".join(f'<table class="st"><tr>{th}</tr>{"".join(trs[i:i + size])}</table>' for i in range(0, n, size))
        return f'<div class="blk flow {cls}"><h3>{e_(h)}</h3>{parts}</div>'
    return f'<div class="blk {cls}"><h3>{e_(h)}</h3><table class="st"><tr>{th}</tr>{tr}</table></div>'


def stat(entry, *names):
    for s in entry.get("stats", []) or []:
        if s.get("name") in names or s.get("type") in names or s.get("abbreviation") in names:
            return s
    return {}


def sval(entry, *names):
    s = stat(entry, *names)
    return s.get("displayValue") or s.get("summary") or ("" if s.get("value") is None else str(s.get("value")))


def page(path, title, kicker, sections, footer, lede="", filter_hint="Find a team…", extra_css="", pdf=None, pdf_sections=None, tz=False):
    """sections: list of (id, title, html). Writes path/index.html, and path/<pdf>.pdf (one landscape page) if pdf is given.
    tz=True adds an "All times Central" line (off by default: Nick finds it redundant)."""
    css = open(os.path.join(HERE, "style.css")).read() + extra_css
    nav = "".join(f'<a href="#{sid}">{e_(t)}</a>' for sid, t, _ in sections)
    def _cc(h):
        # A section holding a table of eight or more columns gets wider columns, so the table isn't crushed.
        return "cols wide" if any(m.count("<th") >= 8 for m in re.findall(r"<tr>.*?</tr>", h, re.S)) else "cols"
    body = "".join(f'<section class="sport" id="{sid}"><h2>{e_(t)}</h2><div class="{_cc(h)}">{h}</div></section>' for sid, t, h in sections)
    stamp = NOW.strftime("%-I:%M %p CT, %b. %-d")
    flt = (f'<div class="filter"><input id="q" type="search" placeholder="{e_(filter_hint)}" aria-label="Filter"></div>'
           if filter_hint else "")
    lede_h = f'<p class="lede">{lede}</p>' if lede else ""
    html_ = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e_(title)}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Roboto+Condensed:wght@400;700&family=Playfair+Display:wght@700;900&family=Oswald:wght@500;600&display=swap" rel="stylesheet">
<style>{css}</style></head><body><div class="wrap">
<header class="mast"><div class="kick">{e_(kicker)}</div><h1>{e_(title)}</h1>
<div class="dateline"><span>{TODAY.strftime('%A, %B %-d, %Y')}</span>{"<span>All times Central</span>" if tz else ""}<span>Updated {stamp}</span></div></header>
{lede_h}
<nav><a href="/#agates" style="font-weight:700">← Agates</a>{nav}</nav>
{flt}
<main>{body}</main>
<footer><p>{footer}</p></footer>
</div>
<script>
const q=document.getElementById("q");
if(q)q.addEventListener("input",()=>{{const v=q.value.trim().toLowerCase();
document.querySelectorAll(".g").forEach(el=>el.classList.toggle("hide",!!v&&!(el.dataset.t||"").toLowerCase().includes(v)));
document.querySelectorAll(".blk").forEach(b=>{{const a=b.querySelectorAll(".g").length,s=b.querySelectorAll(".g:not(.hide)").length;b.classList.toggle("hide",!!v&&(a===0||s===0));}});
document.querySelectorAll("section.sport").forEach(s=>s.classList.toggle("hide",!!v&&!s.querySelector(".blk:not(.hide)")));}});
</script></body></html>"""
    out = os.path.join(path, "index.html")
    open(out, "w").write(html_)
    if pdf:
        import pdf as pdfmod
        try:
            pdfmod.make(path, pdf, title, kicker, pdf_sections or sections, "nicholasncarr.com/" + os.path.basename(path.rstrip("/")) + "/", tz=tz)
        except Exception as ex:
            print("  PDF failed:", str(ex)[:200])
    print(os.path.basename(path), "bytes:", len(html_), "| fetch errors:", len(ERRORS))
    for x in ERRORS[:8]:
        print("  ", x)
    return html_
