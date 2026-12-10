#!/usr/bin/env python3
"""College Standings & Schedule (nicholasncarr.com/standings/), automated.

FBS, FCS and men's basketball standings, KenPom by conference, and the coming
football and basketball schedules, from ESPN's public API (KenPom from
kenpom.com's free ratings page). Stdlib only; run by the hourly site build.

usage: build.py OUTFILE [PUBLISHED_URL]
  PUBLISHED_URL: the live page; its KenPom tab is reused when kenpom.com is not
  fetched this run (KENPOM_FETCH unset) or the fetch fails.
"""
import html, json, os, re, sys, urllib.request
import datetime as dt
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).parent
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "standings.html")
PUBLISHED = sys.argv[2] if len(sys.argv) > 2 else "https://nicholasncarr.com/standings/"
CT = ZoneInfo("America/Chicago")
NOW = dt.datetime.now(CT)
TODAY = NOW.date()
E = html.escape
SITE = "https://site.api.espn.com/apis/site/v2/sports/"
STAND = "https://site.api.espn.com/apis/v2/sports/"
CFB, MBB = "football/college-football", "basketball/mens-college-basketball"
UA = {"User-Agent": "Mozilla/5.0 (nicholasncarr.com standings page)"}
NOTES = []


def fetch(url, raw=False):
    err = None
    for _ in range(2):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                b = r.read()
            return b.decode("utf-8", "replace") if raw else json.loads(b)
        except Exception as e:
            err = e
    NOTES.append(f"FAILED {url}: {err}")
    return None


def day(off):
    return TODAY + dt.timedelta(days=off)


def ymd(d):
    return d.strftime("%Y%m%d")


def longdate(d):
    return f"{d:%A}, {d:%b}. {d.day}".replace("May.", "May").replace("Jun.", "June").replace("Jul.", "July").replace("Sep.", "Sept.")


def wl(s):
    m = re.match(r"\s*(\d+)-(\d+)", s or "")
    return (int(m.group(1)), int(m.group(2))) if m else (0, 0)


def pct(s):
    w, l = wl(s)
    return w / (w + l) if w + l else -1


# ---------- fetch everything in parallel ----------
REQ = {
    "st|FBS": STAND + CFB + "/standings?group=80",
    "st|FCS": STAND + CFB + "/standings?group=81",
    "st|MBB": STAND + MBB + "/standings?group=50",
}
FB_DAYS = [day(i) for i in range(8)]   # today through a week out
BB_DAYS = [day(i) for i in range(4)]   # today through three days out
for d in FB_DAYS:
    REQ[f"fb|FBS|{ymd(d)}"] = f"{SITE}{CFB}/scoreboard?groups=80&limit=500&dates={ymd(d)}"
    REQ[f"fb|FCS|{ymd(d)}"] = f"{SITE}{CFB}/scoreboard?groups=81&limit=500&dates={ymd(d)}"
for d in BB_DAYS:
    REQ[f"bb|{ymd(d)}"] = f"{SITE}{MBB}/scoreboard?groups=50&limit=500&dates={ymd(d)}"
with ThreadPoolExecutor(10) as ex:
    RES = dict(zip(REQ, ex.map(fetch, REQ.values())))


# ---------- standings ----------
CONF_NAMES = {
    "American Athletic": "American", "American": "American",
    "Mid-Eastern Athletic": "Mid-Eastern", "Metro Atlantic Athletic": "Metro Atlantic",
    "Coastal Athletic Association": "Coastal Athletic", "Colonial Athletic Association": "Coastal Athletic",
    "Missouri Valley Football": "Missouri Valley", "Pioneer Football League": "Pioneer League",
    "Metro": "Metro Atlantic", "Horizon League": "Horizon",
    "ASUN": "Atlantic Sun", "FBS Independents": "Independents", "FCS Independents": "Independents",
}


def conf_name(n):
    n = re.sub(r"\s+Conference$", "", (n or "").strip())
    n = re.sub(r"^(FBS|FCS)\s+", "", n) if "Independent" in n else n
    return CONF_NAMES.get(n, n)


def stat(en, *types):
    for s in en.get("stats", []):
        if s.get("type") in types or s.get("name") in types:
            v = s.get("displayValue") or s.get("summary")
            if v:
                return v
    return ""


def standings(key):
    """Return list of (caption, rows[name, conf, all]), conf_play_started, team ids, n teams."""
    d = RES.get(key) or {}
    out, ids = [], set()
    for ch in d.get("children", []):
        top = conf_name(ch.get("name", ""))
        subs = ch.get("children") or []
        parts = [(f"{top} · {re.sub(r'^.*?(East|West|North|South|Mountain|Pacific|Atlantic|Coastal)(\s+Division)?$', r'\1', conf_name(s.get('name', '')))}",
                  s.get("standings", {}).get("entries", [])) for s in subs] if subs else \
                [(top, ch.get("standings", {}).get("entries", []))]
        for cap, ents in parts:
            rows = []
            for en in ents:
                t = en.get("team", {})
                ids.add(str(t.get("id")))
                nm = t.get("shortDisplayName") or t.get("location") or t.get("displayName", "?")
                rows.append([nm, stat(en, "vsconf", "vsconference", "vs. Conf."), stat(en, "total", "overall")])
            if rows:
                out.append((cap, rows))
    out.sort(key=lambda g: "Independent" in g[0])
    started = any(sum(wl(r[1])) for _, rows in out for r in rows)
    for cap, rows in out:
        if any(sum(wl(r[1])) for r in rows) and "Independent" not in cap:
            rows.sort(key=lambda r: (-pct(r[1]), -wl(r[1])[0], -pct(r[2]), -wl(r[2])[0], r[0]))
        else:
            rows.sort(key=lambda r: (-pct(r[2]), -wl(r[2])[0], r[0]))
    return out, started, ids


def stand_tables(groups_, started):
    h = []
    for cap, rows in groups_:
        conf = "Independent" not in cap and any(sum(wl(r[1])) for r in rows)
        head = "<tr><th></th><th>Conf</th><th>All</th></tr>" if conf else "<tr><th></th><th>All</th></tr>"
        body = "".join(
            f"<tr><td>{E(r[0])}</td>" + (f"<td>{E(r[1] or '0-0')}</td>" if conf else "") + f"<td>{E(r[2])}</td></tr>"
            for r in rows)
        h.append(f"<table><caption>{E(cap)}</caption>{head}{body}</table>")
    return "".join(h)


THROUGH = f"Through {longdate(TODAY)}"


def stand_section(key, title, intro):
    g, started, ids = standings(key)
    n = sum(len(r) for _, r in g)
    if not g:
        return None, ids
    idle = any("Independent" not in c and not any(sum(wl(r[1])) for r in rows) for c, rows in g)
    order = ("Sorted by conference record, then overall; official tiebreakers can differ." +
             (" Conferences that have not begun league play are listed by overall record." if idle else "")) if started else \
        "Conference play has not begun, so teams are listed by overall record."
    confs = len({c.split(" · ")[0] for c, _ in g if "Independent" not in c})
    return (f'<section><h2>{E(title)}</h2><p class="d">{n} teams in {confs} conferences{intro}. {order} '
            f'{THROUGH}. Source: ESPN.</p><div class="ag">{stand_tables(g, started)}</div></section>'), ids


fbs_html, _ = stand_section("st|FBS", "FBS standings", " plus independents")
fcs_html, _ = stand_section("st|FCS", "FCS standings", "")
mbb_html, D1 = stand_section("st|MBB", "Men’s basketball standings", "")


# ---------- KenPom ----------
KP_CONF = {
    "ACC": "Atlantic Coast", "B10": "Big Ten", "B12": "Big 12", "SEC": "Southeastern", "BE": "Big East",
    "A10": "Atlantic 10", "Amer": "American", "MWC": "Mountain West", "WCC": "West Coast", "MVC": "Missouri Valley",
    "BW": "Big West", "CUSA": "Conference USA", "MAC": "Mid-American", "SB": "Sun Belt", "Horz": "Horizon",
    "CAA": "Coastal Athletic", "WAC": "Western Athletic", "UAC": "United Athletic", "ASun": "Atlantic Sun",
    "BSky": "Big Sky", "BSth": "Big South", "Ivy": "Ivy League", "MAAC": "Metro Atlantic", "MEAC": "Mid-Eastern",
    "NEC": "Northeast", "OVC": "Ohio Valley", "Pat": "Patriot League", "PL": "Patriot League", "MC": "Metro Atlantic", "SC": "Southern", "Slnd": "Southland",
    "Sum": "Summit League", "SWAC": "Southwestern Athletic", "AE": "America East", "P12": "Pac-12",
    "ind": "Independents",
}


def kenpom_live():
    page = fetch("https://kenpom.com/", raw=True)
    if not page or "ratings-table" not in page:
        return None
    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S):
        tds = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)
        if len(tds) < 4 or not re.sub(r"<[^>]+>", "", tds[0]).strip().isdigit():
            continue
        txt = [html.unescape(re.sub(r"<[^>]+>", "", t)).strip() for t in tds]
        team = re.sub(r"\s+\d+$", "", txt[1]).strip()   # drop the projected seed
        rows.append((int(txt[0]), team, txt[2], txt[3]))
    if len(rows) < 300:
        NOTES.append(f"KenPom parse found only {len(rows)} rows")
        return None
    by = {}
    for rk, team, conf, rec in rows:
        by.setdefault(KP_CONF.get(conf, conf), []).append((rk, team, rec))
    confs = sorted(by.items(), key=lambda kv: sum(r[0] for r in kv[1]) / len(kv[1]))
    tables = "".join(
        f'<table><caption>{E(c)} · avg {round(sum(r[0] for r in t) / len(t))}</caption><tr><th>#</th><th></th><th>All</th></tr>'
        + "".join(f'<tr><td class="rk">{r[0]}</td><td class="nm">{E(r[1])}</td><td>{E(r[2])}</td></tr>' for r in t)
        + "</table>" for c, t in confs)
    return (f'<section><h2>KenPom rankings by conference</h2><p class="d">All {len(rows)} Division I teams, ranked '
            f'within each conference by KenPom (kenpom.com) rating. Conferences are ordered by average team rank, shown '
            f'in each heading. Overall record. As of {longdate(TODAY)}.</p><div class="ag">{tables}</div></section>')


def kenpom_carried():
    page = fetch(PUBLISHED, raw=True)
    m = re.search(r'<div id="k" class="pg"[^>]*>(.*?)</div>\s*<div id="s"', page or "", re.S)
    return m.group(1) if m else None


kp_old = None if os.environ.get("KENPOM_FETCH") else kenpom_carried()
if kp_old and f"As of {longdate(TODAY)}" not in kp_old and NOW.hour >= 6:
    kp_old = None   # carried tab is from an earlier day: try kenpom.com once more
kp_html = kp_old or kenpom_live() or kenpom_carried() or \
    '<section><h2>KenPom rankings by conference</h2><p class="d">KenPom ratings are not available right now.</p></section>'


# ---------- schedules ----------
def tstr(w):
    return w.strftime("%-I:%M") + ("a" if w.hour < 12 else "p")


def side(c):
    t = c["team"]
    nm = t.get("shortDisplayName") or t.get("location") or t.get("displayName", "?")
    r = (c.get("curatedRank") or {}).get("current")
    return (f'<b class="r">{r}</b> ' if r and r <= 25 else "") + E(nm)


def tv(c):
    for b in c.get("broadcasts", []):
        for n in b.get("names", []):
            return n
    for g in c.get("geoBroadcasts", []):
        n = (g.get("media") or {}).get("shortName")
        if n:
            return n
    return ""


def games(prefix, d1_only=False):
    seen, out = set(), []
    for k, v in RES.items():
        if not k.startswith(prefix + "|") or not v:
            continue
        for ev in v.get("events", []):
            try:
                if ev["id"] in seen:
                    continue
                seen.add(ev["id"])
                c = ev["competitions"][0]
                cs = {x["homeAway"]: x for x in c["competitors"]}
                a, h = cs["away"], cs["home"]
                if d1_only and D1 and not (str(a["team"].get("id")) in D1 and str(h["team"].get("id")) in D1):
                    continue
                when = dt.datetime.fromisoformat(ev["date"].replace("Z", "+00:00")).astimezone(CT)
                if when.date() < TODAY:
                    continue
                st = ev["status"]["type"]
                sep = "vs." if c.get("neutralSite") else "at"
                if st.get("state") == "post":
                    if st.get("name") in ("STATUS_POSTPONED", "STATUS_CANCELED"):
                        when_s, match = st.get("shortDetail", "Ppd"), f"{side(a)} {sep} {side(h)}"
                    else:
                        w, l = (a, h) if a.get("winner") else (h, a)
                        when_s = "Final"
                        match = f"{side(w)} {E(w.get('score', ''))}, {side(l)} {E(l.get('score', ''))}"
                        if st.get("shortDetail", "Final") not in ("Final", "FT"):
                            when_s = E(st["shortDetail"].replace("Final/", "F/"))
                elif st.get("state") == "in":
                    when_s = "Live"
                    match = f"{side(a)} {E(a.get('score', ''))} {sep} {side(h)} {E(h.get('score', ''))}"
                else:
                    tbd = ev.get("timeValid") is False or st.get("detail", "").endswith("TBD")
                    when_s = "TBA" if tbd else tstr(when)
                    match = f"{side(a)} {sep} {side(h)}"
                note = " ".join(n.get("headline", "") for n in c.get("notes", []) if n.get("headline"))
                out.append((when, when_s, match, tv(c), note))
            except Exception as e:
                NOTES.append(f"skip event {ev.get('id')}: {e}")
    out.sort(key=lambda g: (g[0], g[2]))
    return out


def sched_tables(gs, notes=False):
    days = {}
    for g in gs:
        days.setdefault(g[0].date(), []).append(g)
    h = []
    for d, rows in days.items():
        body = "".join(
            f'<tr><td>{r[1]}</td><td>{r[2]}' + (f' <i>({E(r[4])})</i>' if notes and r[4] else "") +
            f'</td><td>{E(r[3])}</td></tr>' for r in rows)
        h.append(f'<table class="sc"><caption>{d:%a} {d:%b} {d.day}</caption>{body}</table>')
    return "".join(h)


def span(gs):
    ds = sorted({g[0].date() for g in gs})
    return f"{longdate(ds[0])} through {longdate(ds[-1])}" if len(ds) > 1 else longdate(ds[0])


fbs_g, fcs_g = games("fb|FBS"), games("fb|FCS")
fcs_g = [g for g in fcs_g if (g[0], g[2]) not in {(x[0], x[2]) for x in fbs_g}]
if fbs_g or fcs_g:
    parts = []
    for lab, gs in (("FBS", fbs_g), ("FCS", fcs_g)):
        if gs:
            parts.append(f'<h3>{lab} &middot; {len(gs)} game{"s" * (len(gs) != 1)}</h3><div class="ag wide">{sched_tables(gs, True)}</div>')
    fsched = (f'<section><h2>Football schedule</h2><p class="d">{span(fbs_g + fcs_g)}. Times Central; &ldquo;vs.&rdquo; '
              f'marks a neutral site. TV listing is the first network ESPN shows. Rankings as listed by ESPN. '
              f'Source: ESPN.</p>{"".join(parts)}</section>')
else:
    fsched = ('<section><h2>Football schedule</h2><p class="d">No FBS or FCS games in the next seven days. '
              'Source: ESPN.</p></section>')

bb_g = games("bb", d1_only=True)
bsched = (f'<section><h2>Men’s basketball schedule</h2><p class="d">{span(bb_g)}. Division I vs. Division I games '
          f'only; times Central; &ldquo;vs.&rdquo; marks a neutral site. TV listing is the first network ESPN shows. '
          f'Rankings as listed by ESPN. Source: ESPN.</p><div class="ag wide">{sched_tables(bb_g)}</div></section>'
          if bb_g else '<section><h2>Men’s basketball schedule</h2><p class="d">No Division I games in the next '
          'four days. Source: ESPN.</p></section>')


# ---------- page ----------
if not (fbs_html and mbb_html):
    print("Standings: ESPN standings missing; not writing a page.", *NOTES[:5], sep="\n  ")
    sys.exit(1)

css = (HERE / "style.css").read_text()
stamp = f"{longdate(TODAY)}, {NOW.year}"
upd = NOW.strftime("%-I:%M %p").replace("AM", "a.m.").replace("PM", "p.m.")
tabs = [("a", "FBS", fbs_html), ("b", "FCS", fcs_html), ("c", "Basketball", mbb_html), ("k", "KenPom", kp_html),
        ("s", "Football Schedule", fsched), ("t", "Basketball Schedule", bsched)]
tabs = [t for t in tabs if t[2]]
ON, HIDE = ' class="on"', ' style="display:none"'
buttons = "".join(f'<button{ON if i == 0 else ""} data-t="{t}">{E(lab)}</button>' for i, (t, lab, _) in enumerate(tabs))
pages = "".join(f'<div id="{t}" class="pg"{"" if i == 0 else HIDE}>{body}</div>\n'
                for i, (t, _, body) in enumerate(tabs))
page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>College Standings &amp; Schedule — {E(stamp)}</title><style>{css}</style></head><body><div class="w"><div class="mast"><h1>College Standings &amp; Schedule</h1><div>{E(stamp)} · Updated {upd} Central · FBS, FCS and men&#8217;s basketball</div></div><div class="tabs">{buttons}</div>{pages}</div><script>(function(){{var bs=document.querySelectorAll('.tabs button'),ps=document.querySelectorAll('.pg');function show(t,top){{bs.forEach(function(x){{x.classList.toggle('on',x.dataset.t===t)}});ps.forEach(function(p){{p.style.display=p.id===t?'':'none'}});if(top)window.scrollTo(0,0)}}bs.forEach(function(b){{b.onclick=function(){{show(b.dataset.t,1);history.replaceState(null,'','#'+b.dataset.t)}}}});var h=location.hash.slice(1);if(document.getElementById(h))show(h)}})();</script></body></html>"""
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(page)
print(f"Standings: wrote {OUT} ({len(page)//1024} KB); FBS/FCS games {len(fbs_g)}/{len(fcs_g)}, "
      f"MBB games {len(bb_g)}, KenPom {'live' if 'As of' in kp_html else 'carried over'}; {len(NOTES)} notes")
for n in NOTES[:10]:
    print("  " + n)
