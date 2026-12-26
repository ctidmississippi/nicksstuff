#!/usr/bin/env python3
"""The Daily Mississippian, Kindle edition.

Turns the built paper page (mississippian/build.py output) into one EPUB for the
Kindle, with the weekend viewing guide on Fridays to Sundays and the day's posts
from the newsletters listed in the KINDLE_FEEDS variable.

usage: build_kindle.py PAPER_HTML OUTDIR
Writes OUTDIR/<dated name>.epub, OUTDIR/today.epub (same book, fixed name) and
OUTDIR/edition.json (title, file name, chapter list), and prints the dated path.
Needs beautifulsoup4 and Pillow.
"""
import html, json, os, re, sys, uuid, zipfile, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from bs4 import BeautifulSoup
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
REPO = HERE.parent
CT = ZoneInfo("America/Chicago")
NOW = datetime.now(CT)
E = html.escape
UA = {"User-Agent": "Mozilla/5.0 (nicholasncarr.com Kindle edition)"}
SITE = "https://nicholasncarr.com/mississippian/"
MONTHS = ["Jan.", "Feb.", "March", "April", "May", "June", "July", "Aug.", "Sept.", "Oct.", "Nov.", "Dec."]
DAYS = ["Mon.", "Tues.", "Wed.", "Thurs.", "Fri.", "Sat.", "Sun."]
DATELINE = f"{DAYS[NOW.weekday()]}, {MONTHS[NOW.month - 1]} {NOW.day}, {NOW.year}"
TITLE = f"The Daily Mississippian — {DATELINE}"
LOG = []

# Sections of the paper page, by id, grouped into Kindle chapters. Anything not
# listed lands in "Scores & Standings"; anything in DROP is left out.
OLE_MISS = ("ole-miss",)
OXFORD = ("oxford-forecast", "on-this-date", "markets", "oxford-lafayette-county", "oxford")
DROP = ("puzzles",)

KEEP_ATTRS = {"href", "colspan", "rowspan"}
KEEP_CLASS = {"src", "dek", "kicker", "lead", "story", "sport", "pick"}
STRIP_TAGS = ["script", "style", "svg", "iframe", "form", "input", "button", "select", "textarea",
              "noscript", "canvas", "video", "audio", "picture", "source", "img", "figure", "link", "meta"]

CSS = """
body{font-family:serif;line-height:1.35;margin:0 2%}
h1{font-size:1.5em;text-align:center;border-top:3px double #000;border-bottom:3px double #000;padding:.25em 0;margin:.2em 0 .6em}
h2{font-size:1.25em;margin:1em 0 .3em}
h2.sport{font-family:sans-serif;font-size:1em;background:#000;color:#fff;padding:.15em .4em;margin:1.2em 0 .4em}
h3{font-size:1.08em;margin:.8em 0 .2em}
p{margin:.2em 0 .5em;text-indent:0}
.kicker{font-family:sans-serif;font-size:.72em;font-weight:bold;text-transform:uppercase;letter-spacing:.05em;margin-top:1em}
.dek{font-style:italic}
.src,.byline{font-family:sans-serif;font-size:.75em;color:#333}
.dateline{text-align:center;font-family:sans-serif;font-size:.8em;margin:-.3em 0 1em}
table{border-collapse:collapse;width:100%;font-family:sans-serif;font-size:.78em;margin:.3em 0 .8em}
th{text-align:left;border-bottom:1px solid #000;padding:.1em .25em}
td{border-bottom:1px solid #999;padding:.1em .25em;vertical-align:top}
tr.pick td{font-weight:bold}
ol,ul{margin:.2em 0 .6em;padding-left:1.3em}
li{margin:.15em 0}
blockquote{margin:.5em 1em;font-style:italic}
"""


def log(msg):
    LOG.append(msg)
    print(msg, file=sys.stderr)


def clean(node, base):
    """Return the node's HTML with page-only markup taken out, as Kindle-safe XHTML."""
    soup = BeautifulSoup(str(node), "html.parser")
    for t in soup.find_all(STRIP_TAGS):
        t.decompose()
    for t in soup.find_all(True):
        cls = [c for c in (t.get("class") or []) if c in KEEP_CLASS]
        for a in list(t.attrs):
            if a not in KEEP_ATTRS:
                del t.attrs[a]
        if cls:
            t["class"] = " ".join(cls)
        if t.name == "a" and t.get("href"):
            href = t["href"]
            if href.startswith("#") or href.startswith("javascript:"):
                t.unwrap()
                continue
            t["href"] = urllib.request.urljoin(base, href)
        if t.name in ("span", "font", "center", "small"):
            t.unwrap()
    for t in soup.find_all("p", class_="src"):
        if "updates hourly" in t.get_text():
            t.decompose()
    for t in soup.find_all(["div", "p", "li", "td"]):
        if not t.get_text(strip=True) and not t.find("table"):
            if t.name != "td":
                t.decompose()
    out = soup.decode(formatter="html5")
    return to_xhtml(out)


VOID = ("br", "hr", "col", "wbr")


def to_xhtml(s):
    s = re.sub(r"<(%s)(\s[^>]*)?>" % "|".join(VOID), lambda m: f"<{m.group(1)}{m.group(2) or ''}/>".replace("//>", "/>"), s)
    s = re.sub(r"</(%s)>" % "|".join(VOID), "", s)
    # Named entities other than the five XML ones are not defined in XHTML.
    s = re.sub(r"&(?!(amp|lt|gt|quot|apos|#\d+|#x[0-9a-fA-F]+);)([a-zA-Z][a-zA-Z0-9]*);",
               lambda m: html.unescape(m.group(0)), s)
    s = re.sub(r"&(?![a-zA-Z#][a-zA-Z0-9]*;)", "&amp;", s)
    return s


def page(title, body):
    return ('<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html>\n'
            '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="en-US">'
            f'<head><meta charset="utf-8"/><title>{E(title)}</title><link rel="stylesheet" type="text/css" href="style.css"/></head>'
            f'<body>{body}</body></html>')


# ---------------------------------------------------------------- the paper
def paper_chapters(path):
    soup = BeautifulSoup(Path(path).read_text(encoding="utf-8"), "html.parser")
    secs = [s for s in soup.find_all("section") if s.find_parent("section") is None]
    front, olemiss, oxford, agate, extra = [], [], [], [], []
    headline = ""
    for s in secs:
        sid = (s.get("id") or "").lower()
        cls = " ".join(s.get("class") or [])
        h = s.find(["h2", "h3"])
        name = h.get_text(" ", strip=True) if h else ""
        if any(sid.startswith(d) for d in DROP) or name.lower() == "puzzles":
            continue
        if not s.get_text(strip=True) or (h and len(s.get_text(" ", strip=True)) <= len(name) + 2):
            log(f"skipped empty section: {name or sid}")
            continue
        if "brief" in cls:
            front.insert(0, ("brief", s))
        elif sid == "front" or "front" in cls:
            lead = s.find("h2")
            headline = lead.get_text(" ", strip=True) if lead else ""
            front.append(("front", s))
        elif sid.startswith(OLE_MISS):
            olemiss.append((name, s))
        elif sid.startswith(OXFORD):
            oxford.append((name, s))
        elif "atlantic" in sid or name.lower().startswith("from the atlantic"):
            extra.append((name, s))
        else:
            agate.append((name, s))

    def body(items, sport_heads):
        parts = []
        for kind, s in items:
            inner = BeautifulSoup(str(s), "html.parser").section
            h = inner.find(["h2", "h3"]) if sport_heads else None
            if h is not None and h.get_text(" ", strip=True) == kind:
                h.name = "h2"
                h.attrs = {"class": "sport"}
            parts.append(clean(inner, SITE).replace('class="sport"', 'class="sport"'))
        return "".join(parts)

    chapters = []
    if front:
        b = []
        for kind, s in front:
            inner = BeautifulSoup(str(s), "html.parser").section
            if kind == "brief":
                h = inner.find("h3")
                if h:
                    h.name = "h2"
                    h.attrs = {"class": "sport"}
            b.append(clean(inner, SITE))
        chapters.append(("Front Page", f'<h1>The Daily Mississippian</h1><p class="dateline">{E(DATELINE)} · Oxford, Miss.</p>' + "".join(b)))
    for title, items in (("Ole Miss", olemiss), ("Oxford", oxford), ("Scores & Standings", agate), ("From The Atlantic", extra)):
        if items:
            chapters.append((title, f"<h1>{E(title)}</h1>" + body(items, True)))
    return chapters, headline


# ---------------------------------------------------------------- weekend guide
def guide_chapter():
    best = None
    for f in sorted((REPO / "guides" / "weekend").glob("*.json")):
        try:
            g = json.loads(f.read_text())
            start = datetime.strptime(g["date"], "%Y-%m-%d").date()
        except Exception:
            continue
        if start <= NOW.date() <= start + timedelta(days=2):
            best = g
    if not best:
        return None
    rows = []
    for d in best["days"]:
        trs = "".join(f'<tr{" class=\"pick\"" if r.get("pick") else ""}><td>{r["time"]}</td>'
                      f'<td><b>{"★ " if r.get("pick") else ""}{r["tag"]}</b> · {r["event"]}</td><td>{r["watch"]}</td></tr>'
                      for r in d["rows"])
        notes = "".join(f"<li>{n}</li>" for n in d.get("notes", []))
        rows.append(f'<h2 class="sport">{E(d["name"])}</h2><table><tr><th>Time</th><th>Event</th><th>Watch</th></tr>{trs}</table>'
                    + (f"<ul>{notes}</ul>" if notes else ""))
    must = "".join(f"<li>{m}</li>" for m in best["must"])
    col = "".join(f"<li>{m}</li>" for m in best.get("collide", []))
    b = (f'<h1>Weekend Viewing Guide</h1><p class="dateline">{E(best["dates"])} · All times Central</p>'
         f'<p>{best["lede"]}</p><h2 class="sport">If you watch nothing else</h2><ul>{must}</ul>'
         + (f'<h2 class="sport">Where the weekend collides</h2><ul>{col}</ul>' if col else "")
         + "".join(rows) + f'<p class="src">{E(best.get("sources", ""))}</p>')
    return ("Weekend Viewing Guide", to_xhtml(b))


# ---------------------------------------------------------------- newsletters
NS = {"content": "http://purl.org/rss/1.0/modules/content/", "dc": "http://purl.org/dc/elements/1.1/"}


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=30).read()


def load_feeds():
    """Newsletter feeds come from the KINDLE_FEEDS variable (JSON list of {name, url}),
    so the reading list stays out of this public repository."""
    raw = os.environ.get("KINDLE_FEEDS", "").strip()
    if not raw:
        return []
    try:
        data = json.loads(raw)
        return data["feeds"] if isinstance(data, dict) else data
    except Exception as e:
        log(f"KINDLE_FEEDS unreadable: {e}")
        return []


def newsletter_chapters(feeds, hours=30):
    cutoff = NOW - timedelta(hours=hours)
    out = []
    for f in feeds:
        try:
            root = ET.fromstring(fetch(f["url"]))
        except Exception as e:
            log(f"feed failed: {f['name']}: {e}")
            continue
        for item in root.iter("item"):
            try:
                when = parsedate_to_datetime(item.findtext("pubDate")).astimezone(CT)
            except Exception:
                continue
            if when < cutoff:
                continue
            title = item.findtext("title") or f["name"]
            link = item.findtext("link") or ""
            author = item.findtext("dc:creator", namespaces=NS) or ""
            content = item.findtext("content:encoded", namespaces=NS) or item.findtext("description") or ""
            soup = BeautifulSoup(content, "html.parser")
            for t in soup.select(".subscription-widget-wrap, .subscription-widget, .button-wrapper, .captioned-image-container, .image-gallery-embed, .youtube-wrap, .tweet, .instagram, .footnote-anchor"):
                t.decompose()
            body = clean(soup, link or f["url"])
            stamp = f"{DAYS[when.weekday()]}, {MONTHS[when.month - 1]} {when.day}, {when.strftime('%-I:%M %p').lower().replace('am', 'a.m.').replace('pm', 'p.m.')}"
            byline = " · ".join(x for x in (E(author), E(stamp)) if x)
            out.append((f"{f['name']}: {title}",
                        f'<div class="kicker">{E(f["name"])}</div><h2>{E(title)}</h2><p class="byline">{byline}</p>{body}'
                        + (f'<p class="src"><a href="{E(link)}">Read it on the web</a></p>' if link else "")))
            log(f"newsletter: {f['name']}: {title}")
    return out


# ---------------------------------------------------------------- cover
def font(bold, size):
    for d in ("/usr/share/fonts/truetype/liberation/", "/usr/share/fonts/truetype/liberation2/"):
        p = Path(d) / ("LiberationSerif-Bold.ttf" if bold else "LiberationSerif-Regular.ttf")
        if p.exists():
            return ImageFont.truetype(str(p), size)
    p = Path("/usr/share/fonts/truetype/dejavu/") / ("DejaVuSerif-Bold.ttf" if bold else "DejaVuSerif.ttf")
    return ImageFont.truetype(str(p), size) if p.exists() else ImageFont.load_default()


def wrap(d, text, f, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= width:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def cover(path, headline, extras):
    W, H = 1600, 2560
    im = Image.new("RGB", (W, H), (244, 239, 227))
    im.paste(Image.open(HERE / "mast.png").convert("RGB"), (0, 130))
    d = ImageDraw.Draw(im)
    ink = (17, 17, 17)

    def center(y, text, f):
        d.text(((W - d.textlength(text, font=f)) / 2, y), text, font=f, fill=ink)

    center(760, DATELINE.upper(), font(False, 52))
    d.line((520, 850, 1080, 850), fill=ink, width=3)
    y = 1000
    for line in wrap(d, headline or "Today's paper", font(True, 96), 1360)[:5]:
        center(y, line, font(True, 96))
        y += 120
    y = max(y + 120, 1900)
    for line in extras[:4]:
        center(y, line.upper(), font(False, 40))
        y += 66
    center(2370, "OXFORD, MISS. · ALL TIMES CENTRAL", font(False, 36))
    im.save(path)


# ---------------------------------------------------------------- epub
def write_epub(out, chapters, cover_png):
    uid = f"urn:uuid:{uuid.uuid5(uuid.NAMESPACE_URL, 'dm-kindle-' + NOW.strftime('%Y-%m-%d'))}"
    files = {"OEBPS/style.css": CSS, "OEBPS/cover.xhtml": page("Cover", '<div><img src="cover.png" alt="Cover" style="width:100%"/></div>')}
    nav, ncx, man, spine = [], [], [], []
    for i, (t, b) in enumerate(chapters, 1):
        fn = f"c{i:02d}.xhtml"
        files["OEBPS/" + fn] = page(t, b)
        nav.append(f'<li><a href="{fn}">{E(t)}</a></li>')
        ncx.append(f'<navPoint id="n{i}" playOrder="{i}"><navLabel><text>{E(t)}</text></navLabel><content src="{fn}"/></navPoint>')
        man.append(f'<item id="c{i}" href="{fn}" media-type="application/xhtml+xml"/>')
        spine.append(f'<itemref idref="c{i}"/>')
    files["OEBPS/nav.xhtml"] = ('<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html>\n<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">'
                                '<head><meta charset="utf-8"/><title>Contents</title><link rel="stylesheet" type="text/css" href="style.css"/></head>'
                                f'<body><nav epub:type="toc" id="toc"><h1>Contents</h1><ol>{"".join(nav)}</ol></nav></body></html>')
    files["OEBPS/toc.ncx"] = ('<?xml version="1.0" encoding="utf-8"?><ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1"><head>'
                              f'<meta name="dtb:uid" content="{uid}"/></head><docTitle><text>{E(TITLE)}</text></docTitle><navMap>{"".join(ncx)}</navMap></ncx>')
    files["OEBPS/content.opf"] = (
        '<?xml version="1.0" encoding="utf-8"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid">'
        '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
        f'<dc:identifier id="uid">{uid}</dc:identifier><dc:title>{E(TITLE)}</dc:title><dc:creator>The Daily Mississippian</dc:creator>'
        f'<dc:language>en-US</dc:language><dc:date>{NOW.strftime("%Y-%m-%d")}</dc:date>'
        f'<meta property="dcterms:modified">{datetime.now(ZoneInfo("UTC")).strftime("%Y-%m-%dT%H:%M:%SZ")}</meta><meta name="cover" content="cover-img"/></metadata>'
        '<manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
        '<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/><item id="css" href="style.css" media-type="text/css"/>'
        '<item id="cover-img" href="cover.png" media-type="image/png" properties="cover-image"/>'
        '<item id="cover" href="cover.xhtml" media-type="application/xhtml+xml"/>' + "".join(man) + '</manifest>'
        '<spine toc="ncx"><itemref idref="cover" linear="no"/><itemref idref="nav"/>' + "".join(spine) + '</spine></package>')
    files["META-INF/container.xml"] = ('<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
                                       '<rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
    # Every XHTML file has to parse as XML, or the Kindle refuses the book.
    for name, data in files.items():
        if name.endswith((".xhtml", ".opf", ".ncx", ".xml")):
            try:
                ET.fromstring(data.encode("utf-8"))
            except ET.ParseError as e:
                raise SystemExit(f"{name} is not well-formed XML: {e}")
    with zipfile.ZipFile(out, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        for name, data in files.items():
            z.writestr(name, data, compress_type=zipfile.ZIP_DEFLATED)
        z.write(cover_png, "OEBPS/cover.png", compress_type=zipfile.ZIP_DEFLATED)


def main():
    paper, outdir = sys.argv[1], Path(sys.argv[2])
    outdir.mkdir(parents=True, exist_ok=True)
    chapters, headline = paper_chapters(paper)
    if not chapters:
        raise SystemExit("The paper page had nothing to put in the Kindle edition.")
    g = guide_chapter()
    if g:
        chapters.append(g)
    feeds = load_feeds()
    news = newsletter_chapters(feeds)
    chapters += news
    names = tuple(f["name"] + ":" for f in feeds) or ("\0",)
    extras = [t for t, _ in chapters[1:] if not t.startswith(names)]
    if news:
        extras.append(f"{len(news)} newsletter post{'s' if len(news) != 1 else ''}")
    cov = outdir / "cover.png"
    cover(cov, headline, [" · ".join(extras[i:i + 3]) for i in range(0, len(extras), 3)])
    name = f"Daily_Mississippian_{NOW.strftime('%Y-%m-%d')}.epub"
    write_epub(outdir / name, chapters, cov)
    (outdir / "today.epub").write_bytes((outdir / name).read_bytes())
    (outdir / "edition.json").write_text(json.dumps({"title": TITLE, "file": name, "built": NOW.isoformat(),
                                                     "chapters": [t for t, _ in chapters], "log": LOG}, indent=1))
    print(outdir / name)


if __name__ == "__main__":
    main()
