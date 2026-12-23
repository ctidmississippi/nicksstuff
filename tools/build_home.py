#!/usr/bin/env python3
"""Build the home page, the Guides page, each weekend viewing guide, sitemap.xml and robots.txt.

    python3 tools/build_home.py [OUT_DIR]      # OUT_DIR defaults to the repo itself

Everything comes from items.json (the public catalog), guides/weekend/*.json and the schedule in
olemiss/src/hub.html, so the home page never goes stale: the hourly publish rebuilds it with the
day's date, the next Ole Miss game, this weekend's picks and the newest pages.
Pages are plain HTML in the house style (assets/site.css); no JavaScript.
"""
import ast, datetime, glob, html, json, os, re, subprocess, sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else ROOT
SITE = "https://nicholasncarr.com"
NOW = datetime.datetime.now(ZoneInfo("America/Chicago"))
TODAY = NOW.date()
MON = ["Jan.", "Feb.", "March", "April", "May", "June", "July", "Aug.", "Sept.", "Oct.", "Nov.", "Dec."]
DAY = ["Mon.", "Tues.", "Wed.", "Thurs.", "Fri.", "Sat.", "Sun."]
DAYFULL = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
e = html.escape


def ap(d, weekday=False, year=False):
    s = f"{MON[d.month - 1]} {d.day}"
    if weekday:
        s = f"{DAY[d.weekday()]} {s}"
    return s + (f", {d.year}" if year else "")


def rel(page, url):
    """Relative link from a site page path ('guides/index.html') to a site URL ('/olemiss/#x')."""
    if url.startswith("http"):
        return url
    path, _, frag = url.partition("#")
    r = os.path.relpath(path.lstrip("/") or ".", os.path.dirname(page) or ".")
    if path.endswith("/"):
        r = "./" if r == "." else r + "/"
    return r + ("#" + frag if frag else "")


def git_date(path):
    try:
        out = subprocess.run(["git", "-C", ROOT, "log", "-1", "--format=%cs", "--", path],
                             capture_output=True, text=True, timeout=20).stdout.strip()
        return datetime.date.fromisoformat(out) if out else None
    except Exception:
        return None


def head(page, title, desc, extra=""):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{SITE}/{page.replace('index.html', '')}">
<link rel="icon" href="{rel(page, '/assets/favicon.svg')}" type="image/svg+xml">
<link rel="stylesheet" href="{rel(page, '/assets/site.css')}">{extra}
</head>
<body>
<a class="skip" href="#main">Skip to the pages</a>
"""


def mast(title, dateline, sub, small=False):
    return (f'<header class="mast{" sm" if small else ""}"><div class="wrap"><div class="t"><h1>{title}</h1>'
            f'<div class="d">{dateline}</div><div class="f">{sub}</div></div></div></header>')


FOOT = ('<footer class="wrap foot"><span><b>Fan-made.</b> Not affiliated with Ole Miss, the SEC or any team or league. '
        'Team names and logos belong to their owners. All times Central.</span><span>Rebuilt {stamp}</span></footer>')


def footer():
    t = NOW.strftime("%I:%M %p").lstrip("0")
    return FOOT.format(stamp=f"{t} CT, {ap(TODAY)}")


# ------------------------------------------------------------------ data
cat = json.load(open(os.path.join(ROOT, "items.json")))


def item_date(it):
    if it.get("live"):
        return None
    if it.get("date"):
        return datetime.date.fromisoformat(it["date"])
    p = it.get("path") or it["u"].split("#")[0].strip("/")
    return git_date(p) if p else None


for sec in cat["sections"]:
    for it in sec["items"]:
        it["_date"] = item_date(it)


def games():
    s = open(os.path.join(ROOT, "olemiss", "src", "hub.html"), encoding="utf-8").read()
    m = re.search(r"const games=(\[.*?\n\]);", s, re.S)
    rows = ast.literal_eval(m.group(1)) if m else []
    return [dict(date=datetime.date.fromisoformat(g[0]), opp=g[1], site=g[2], city=g[3], time=g[4], tv=g[5],
                 res=g[6], sec=g[7]) for g in rows]


def weekend_guides():
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, "guides", "weekend", "*.json"))):
        g = json.load(open(f, encoding="utf-8"))
        g["_start"] = datetime.date.fromisoformat(g["date"])
        out.append(g)
    return out


# ------------------------------------------------------------------ pieces
def rows(page, items, mark_new=False):
    li = []
    for it in items:
        if it.get("live"):
            meta = f'<span class="m live">{e(it["live"])}</span>' if it["live"] in ("Live", "Hourly") else f'<span class="m">{e(it["live"])}</span>'
        elif it["_date"]:
            new = mark_new and (TODAY - it["_date"]).days <= 3
            meta = f'<span class="m{" new" if new else ""}">{"New " if new else ""}{ap(it["_date"])}</span>'
        else:
            meta = ""
        cls = ' class="sub"' if it.get("sub") else ""
        li.append(f'<li{cls}><a href="{rel(page, it["u"])}"><span class="n">{e(it["n"])}</span>'
                  f'<span class="s">{e(it["d"])}</span>{meta}</a></li>')
    return '<ul class="rows">' + "".join(li) + "</ul>"


def next_up(page):
    gs = games()
    nxt = next((g for g in gs if not g["res"] and g["date"] >= TODAY), None)
    last = next((g for g in reversed(gs) if g["res"]), None)
    nxt_home = next((g for g in gs if not g["res"] and g["date"] >= TODAY and g["site"] == "H"), None)
    if not nxt:
        return ""
    rec_w = sum(1 for g in gs if g["res"].startswith("W"))
    rec_l = sum(1 for g in gs if g["res"].startswith("L"))
    vs = "vs." if nxt["site"] in ("H", "N") else "at"
    where = "Oxford, Miss." if nxt["site"] == "H" else {"+": "Southaven, Miss.", "%": "Jackson, Miss.", "#": "Biloxi, Miss.", "^": "Maui"}.get(nxt["city"], "Away")
    when = f'{DAYFULL[nxt["date"].weekday()]}, {ap(nxt["date"])}'
    if nxt["date"] == TODAY:
        when = "Today"
    info = ""
    if last:
        res = last["res"].replace(" ", ", ", 1)
        info += f'<div class="r"><b><i>LAST:</i></b> {e(res)} vs. {e(last["opp"])}</div>'
    if nxt_home and nxt_home is not nxt:
        info = (f'<div><b><i>NEXT HOME:</i></b> {e(nxt_home["opp"])}, {ap(nxt_home["date"], weekday=True)}, '
                f'{e(nxt_home["time"])}</div>') + info
    return (f'<section class="mu" aria-label="Next Ole Miss game"><div class="side"><span>Next up</span></div><div class="body">'
            f'<div class="hd"><b>OLE MISS</b> [{rec_w}-{rec_l}] {vs} <b>{e(nxt["opp"].upper())}</b></div>'
            f'<div class="dt">{when} | {e(nxt["time"])} CT | {where} | {e(nxt["tv"])}</div>'
            f'<a class="go" href="{rel(page, "/olemiss/")}">Season hub, programs and stats &#8594;</a>'
            f'<div class="info">{info}</div></div></section>')


def weekend_box(page, wg):
    if not wg:
        return ""
    g = wg[-1]
    picks = [(d["name"].split(",")[0][:3] + ".", r) for d in g["days"] for r in d["rows"] if r["pick"]]
    li = "".join(f'<li><span class="tm">{e(dn)} {e(r["time"].replace(":00", ""))}</span>'
                 f'<span><b>{r["event"]}</b> <span class="w">{r["watch"]}</span></span></li>' for dn, r in picks[:7])
    return (f'<section aria-label="This weekend"><h2 class="h2b"><a href="{rel(page, "/guides/weekend/" + g["date"] + "/")}">'
            f'This weekend: the picks</a></h2><ul class="picks">{li}</ul>'
            f'<a class="go" href="{rel(page, "/guides/weekend/" + g["date"] + "/")}">Every game and where to watch &#8594;</a></section>')


def newest_box(page):
    dated = [it for s in cat["sections"] for it in s["items"] if it["_date"] and "#" not in it["u"]]
    dated.sort(key=lambda it: it["_date"], reverse=True)
    return (f'<section aria-label="Newest pages"><h2 class="h2b">New on the site</h2>{rows(page, dated[:8], mark_new=True)}</section>')


# ------------------------------------------------------------------ pages
def build_home():
    page = "index.html"
    wg = weekend_guides()
    secs = {s["id"]: s for s in cat["sections"]}
    cols = {1: [next_up(page)], 2: [weekend_box(page, wg)], 3: [newest_box(page)]}
    for s in cat["sections"]:
        cols[s["col"]].append(f'<section id="{s["id"]}" aria-labelledby="h-{s["id"]}"><h2 class="h2b" id="h-{s["id"]}">{e(s["title"])}</h2>{rows(page, s["items"])}</section>')
    dateline = f'{DAYFULL[TODAY.weekday()]}, {ap(TODAY, year=True)} | Scoreboards, agate and game programs | All times Central'
    body = (head(page, "Nick’s Stuff: scoreboards, agate and game programs",
                 "Hourly college scoreboards and standings, small-type agate pages, Ole Miss basketball game programs and weekend TV guides. Fan-made.")
            + mast("Nick&#8217;s Stuff", dateline, "Fan-made sports pages, set in small type. Rebuilt every hour.")
            + '<main id="main" class="wrap"><div class="front">' + "".join(f'<div class="col">{"".join(cols[c])}</div>' for c in (1, 2, 3)) + "</div></main>"
            + footer() + "\n</body>\n</html>\n")
    write(page, body)


def build_guides_index():
    page = "guides/index.html"
    sec = next(s for s in cat["sections"] if s["id"] == "guides")
    wg = weekend_guides()
    weekend = [dict(n=f'Weekend viewing guide', u=f'/guides/weekend/{g["date"]}/', d=g["dates"], _date=g["_start"]) for g in reversed(wg)]
    rest = [it for it in sec["items"] if it.get("guide") != "weekend"]
    body = (head(page, "Guides | Nick’s Stuff", "Weekend sports viewing guides, TV guides and tournament guides. All times Central.")
            + mast("Guides", f"What&#8217;s on, when and where | {ap(TODAY, weekday=True, year=True)}", "Every time is Central.", small=True)
            + '<main id="main" class="wrap"><div class="front">'
            + f'<div class="col"><section><h2 class="h2b">Weekend viewing guides</h2>{rows(page, weekend)}</section></div>'
            + f'<div class="col"><section><h2 class="h2b">TV, calendars and tournaments</h2>{rows(page, rest)}</section></div>'
            + '<div class="col"><section><h2 class="h2b">How these are made</h2><div class="prose" style="font-size:12.5px;padding:4px 2px">'
              '<p>Each guide is checked against the leagues&#8217; and networks&#8217; own schedules the morning it goes up. '
              'Kickoff times can move; the league sites have the last word.</p></div></section></div>'
            + "</div></main>" + footer() + "\n</body>\n</html>\n")
    write(page, body)


def build_weekend(g, latest=None):
    page = f'guides/weekend/{g["date"]}/index.html'
    newer = ""
    if latest and latest["date"] != g["date"]:
        newer = (f'<section><p class="note" style="font-size:13px"><b>Newer edition:</b> '
                 f'<a href="{rel(page, "/guides/weekend/" + latest["date"] + "/")}">{e(latest["dates"])}</a></p></section>')

    def table(d):
        star = ' class="star"'
        trs = "".join(f'<tr{star if r["pick"] else ""}><td class="tm">{r["time"]}</td>'
                      f'<td><span class="tag">{r["tag"]}</span> {r["event"]}</td><td class="tv">{r["watch"]}</td></tr>' for r in d["rows"])
        notes = "".join(f"<li>{n}</li>" for n in d.get("notes", []))
        return (f'<section><h2 class="h2b l">{e(d["name"])}</h2><table class="list"><thead><tr><th scope="col">Time</th>'
                f'<th scope="col">Event</th><th scope="col">Watch</th></tr></thead><tbody>{trs}</tbody></table>'
                + (f'<ul class="note" style="margin:4px 0 0;padding-left:16px">{notes}</ul>' if notes else "") + "</section>")

    must = "".join(f'<li style="padding:3px 0;border-bottom:1px solid var(--rule)">{m}</li>' for m in g["must"])
    col = "".join(f'<li style="padding:3px 0;border-bottom:1px solid var(--rule)">{m}</li>' for m in g["collide"])
    body = (head(page, f'Weekend viewing guide, {g["dates"]} | Nick’s Stuff', f'What to watch {g["dates"]}, with times and channels. All times Central.')
            + mast("Weekend viewing guide", f'{e(g["dates"])} | All times Central', e(g["lede"]), small=True)
            + '<main id="main" class="wrap"><div class="front" style="grid-template-columns:minmax(0,1fr) minmax(0,2fr)">'
            + f'<div class="col">{newer}<section><h2 class="h2b">If you watch nothing else</h2><ul style="list-style:none;margin:0;padding:0;font-size:13px;line-height:17px">{must}</ul></section>'
            + f'<section><h2 class="h2b">Where the weekend collides</h2><ul style="list-style:none;margin:0;padding:0;font-size:13px;line-height:17px">{col}</ul></section>'
            + f'<p class="note">{e(g["sources"])}</p></div>'
            + '<div class="col">' + "".join(table(d) for d in g["days"]) + "</div>"
            + "</div></main>" + footer() + "\n</body>\n</html>\n")
    write(page, body)


def build_404():
    # Served at any missing address, so every link here is absolute.
    links = [("Home", "/"), ("The Big Board", "/bigboard/"), ("College Scoreboard", "/scoreboard/"), ("Ole Miss basketball", "/olemiss/"),
             ("Guides", "/guides/"), ("Sports Calendar 2027", "/calendar/"), ("The Daily Mississippian", "/mississippian/")]
    li = "".join(f'<li><a href="{u}"><span class="n">{e(n)}</span></a></li>' for n, u in links)
    body = (head("404.html", "Page not found | Nick’s Stuff", "That page isn’t here.").replace('href="assets/', 'href="/assets/')
            + mast("Page not found", "That address has no page", "It may have moved when the site was reorganized. Try one of these.", small=True)
            + f'<main id="main" class="wrap" style="max-width:520px;padding-top:10px">{"<ul class=\"rows\">" + li + "</ul>"}</main>'
            + footer() + "\n</body>\n</html>\n")
    write("404.html", body)


def build_seo():
    urls = sorted({it["u"].split("#")[0] for s in cat["sections"] for it in s["items"] if not it["u"].endswith(".pdf")})
    urls = ["/", "/guides/"] + [u for u in urls if u not in ("/", "/guides/")]
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    xml += "".join(f"<url><loc>{SITE}{u}</loc></url>\n" for u in urls) + "</urlset>\n"
    write("sitemap.xml", xml)
    write("robots.txt", f"User-agent: *\nDisallow: /audit/\nSitemap: {SITE}/sitemap.xml\n")


def write(page, text):
    p = os.path.join(OUT, page)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(text)


if __name__ == "__main__":
    wg = weekend_guides()
    for g in wg:
        build_weekend(g, wg[-1])
    build_guides_index()
    build_home()
    build_404()
    build_seo()
    print("home, guides, weekend guides, sitemap built for", TODAY)
