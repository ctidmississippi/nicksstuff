#!/usr/bin/env python3
"""Put the one site bar on every page of the assembled site, and tidy what every page needs.

Run by the publish workflow after "Assemble the site", over the folder that gets uploaded:

    python3 hub/tools/sitebar.py site

It works on the built copy only, so the routines that edit pages in this repo never see a merge
conflict. For each HTML page it:
  * removes the old "agnav" strip (style, nav and the script that moved it),
  * inserts the navy site bar right after <body>, with its CSS inlined (no JavaScript needed),
    except on pages under NO_BAR_DIRS (the Big Board stands on its own),
  * points links to Claude artifacts that now live on the site at the site page, and turns
    links to other Claude artifacts (which open only for Nick) into plain text,
  * adds lang="en", a viewport tag and the favicon where a page lacks them.

--explicit-index writes links as folder/index.html, for previews served without folder indexes.
"""
import datetime, json, os, re, sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

NAV = [
    ("Big Board", "/bigboard/"),
    ("Scores", "/scoreboard/"),
    ("Ole Miss", "/olemiss/"),
    ("Agates", "/#agates"),
    ("Guides", "/guides/"),
    ("Calendar", "/calendar/"),
    ("Politics", "/#politics"),
    ("Mississippian", "/mississippian/"),
]
# Pages that count as "Agates" for the highlighted tab.
AGATE_DIRS = ("agate/", "winter/", "summer/", "swim/", "track/", "bowl/", "soccer/",
              "standings/", "brackets/", "football/", "conference-week/",
              "playoffs/", "sec/", "tennis/", "madness/", "worldcup/",
              "nfl/", "nba/", "nhl/", "golf/", "racing/", "fights/", "olympics/", "offseason/", "college/",
              "cycling/", "minors/", "summer-cups/", "prep/", "on-this-date/", "preview-2027/", "specials/", "ledgers/", "wjc/", "afcon-qualifiers/")
SKIP_DIRS = ("audit/", "assets/", ".task-notes/")
SKIP_NAMES = ("agnav.html",)
# Pages that stand on their own: they get the link fixes and basics, but no site bar (Nick, Dec. 13).
NO_BAR_DIRS = ("bigboard/",)

MONTHS = ["Jan.", "Feb.", "March", "April", "May", "June", "July", "Aug.", "Sept.", "Oct.", "Nov.", "Dec."]
DAYS = ["Mon.", "Tues.", "Wed.", "Thurs.", "Fri.", "Sat.", "Sun."]

AGNAV_RES = [
    re.compile(r"<!--agnav-->.*?<!--/agnav-->", re.S),
    re.compile(r"<style>#agnav\{.*?</style>", re.S),
    re.compile(r'<nav id="agnav".*?</nav>\s*(<script>document\.body\.prepend\(document\.getElementById\("agnav"\)\)</script>)?', re.S),
]
OLD_BAR_RES = [re.compile(r'<style id="sitebar-css">.*?</style>', re.S),
               re.compile(r'<nav id="sitebar".*?</nav>', re.S)]
ART_LINK = re.compile(r'<a\b([^>]*?)\bhref=(["\'])https://claude\.ai/(?:artifact|public/artifacts)/([A-Za-z0-9-]+)[^"\']*\2([^>]*)>(.*?)</a>', re.S)


def today_central():
    now = datetime.datetime.now(ZoneInfo("America/Chicago"))
    return f"{DAYS[now.weekday()]} {MONTHS[now.month - 1]} {now.day}, {now.year}"


def rel(page, target, explicit):
    """Link from site-relative page path (e.g. 'olemiss/index.html') to an absolute site path."""
    path, _, frag = target.partition("#")
    if explicit and path.endswith("/"):
        path += "index.html"
    here = os.path.dirname(page)
    r = os.path.relpath(path.lstrip("/") or ".", here or ".")
    if path.endswith("/") and not r.endswith("/"):
        r = "./" if r == "." else r + "/"
    if r == "." and explicit:
        r = "index.html"
    return r + ("#" + frag if frag else "")


def current(page):
    if page.startswith("olemiss/"):
        return "/olemiss/"
    if page.startswith("guides/"):
        return "/guides/"
    if page.startswith("politics/"):
        return "/#politics"
    if page.startswith(AGATE_DIRS):
        return "/#agates"
    for _, href in NAV:
        if href.endswith("/") and href != "/" and page.startswith(href.lstrip("/")):
            return href
    return None


def bar_html(page, explicit, date):
    cur = current(page)
    links = [f'<a class="sb-home" href="{rel(page, "/", explicit)}">Nick&#8217;s Stuff</a>']
    for name, href in NAV:
        mark = ' aria-current="page"' if href == cur else ""
        links.append(f'<a href="{rel(page, href, explicit)}"{mark}>{name}</a>')
    links.append(f'<span class="sb-sp"></span><span class="sb-date">{date}</span>')
    return f'<nav id="sitebar" aria-label="Site"><div class="sb-in">{"".join(links)}</div></nav>'


def process(text, page, css, amap, explicit, date, stats):
    if "<body" not in text:
        return None
    for r in AGNAV_RES + OLD_BAR_RES:
        text = r.sub("", text)

    def fix(m):
        pre, q, aid, post, inner = m.groups()
        if aid in amap:
            stats["relinked"] += 1
            attrs = re.sub(r'\s*target=(["\'])_blank\1', "", pre + post)
            return f'<a{attrs} href="{rel(page, amap[aid], explicit)}">{inner}</a>'
        stats["unlinked"] += 1
        return f"<span>{inner}</span>"
    text = ART_LINK.sub(fix, text)

    if not re.search(r"<html\b[^>]*\blang=", text, re.I):
        text = re.sub(r"<html\b", '<html lang="en"', text, count=1, flags=re.I)
    head_add = ""
    if not re.search(r'<meta[^>]+name=["\']viewport', text, re.I):
        head_add += '<meta name="viewport" content="width=device-width, initial-scale=1">'
    if not re.search(r'<link[^>]+rel=["\'](?:shortcut )?icon', text, re.I):
        head_add += f'<link rel="icon" href="{rel(page, "/assets/favicon.svg", False)}" type="image/svg+xml">'
    bar = not page.startswith(NO_BAR_DIRS)
    if bar:
        fonts = rel(page, "/assets/fonts/", False).rstrip("/")
        head_add += '<style id="sitebar-css">' + css.replace("__FONTS__", fonts) + "</style>"
    if head_add and re.search(r"</head>", text, re.I):
        text = re.sub(r"</head>", lambda _: head_add + "</head>", text, count=1, flags=re.I)
    elif head_add:
        text = re.sub(r"(<body\b[^>]*>)", lambda m: head_add + m.group(1), text, count=1, flags=re.I)
    if bar:
        text = re.sub(r"(<body\b[^>]*>)", lambda m: m.group(1) + bar_html(page, explicit, date), text, count=1, flags=re.I)
    return text


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    explicit = "--explicit-index" in sys.argv
    site = args[0] if args else "site"
    css = open(os.path.join(ROOT, "assets", "sitebar.css")).read()
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r"\s*\n\s*", "", css)
    amap = {k: v for k, v in json.load(open(os.path.join(HERE, "artifact_map.json"))).items() if not k.startswith("_")}
    date = today_central()
    stats = {"pages": 0, "relinked": 0, "unlinked": 0}
    for dirpath, dirs, files in os.walk(site):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for f in files:
            if not f.endswith(".html") or f in SKIP_NAMES:
                continue
            full = os.path.join(dirpath, f)
            page = os.path.relpath(full, site).replace(os.sep, "/")
            if page.startswith(SKIP_DIRS):
                continue
            text = open(full, encoding="utf-8", errors="surrogateescape").read()
            out = process(text, page, css, amap, explicit, date, stats)
            if out is not None and out != text:
                open(full, "w", encoding="utf-8", errors="surrogateescape").write(out)
                stats["pages"] += 1
    print(f"sitebar: {stats['pages']} pages, {stats['relinked']} artifact links pointed at the site, "
          f"{stats['unlinked']} private artifact links made plain text")


if __name__ == "__main__":
    main()
