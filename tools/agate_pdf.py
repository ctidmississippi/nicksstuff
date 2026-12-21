"""Print every agate page on the built site to a PDF and link it from the page's site bar.

Agate pages were made to be printed, so each one gets a fresh PDF on every publish (Nick, Dec. 13).
Run after tools/sitebar.py:  python3 tools/agate_pdf.py site

- The agate pages are the folders in sitebar.AGATE_DIRS (a new agate added there gets a PDF too).
- Each page is printed by headless Chrome (through Playwright, which waits for the page's own scripts,
  such as live scores, to finish) from a local web server, so its own @page and @media print rules apply. Pages with no @page rule print on
  letter paper, landscape. The site bar, menus, finders and buttons are left off the paper, and the
  page's tinted background prints white.
- A page whose print fails keeps no PDF and gets no link, so a link never points at a missing file.
- PDF_ENGINE=weasyprint uses WeasyPrint instead of Chrome (for testing without Chrome; no scripts run).
"""
import functools, http.server, os, re, shutil, subprocess, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sitebar import AGATE_DIRS  # noqa: E402

# Agate pages that sit outside the site bar's Agates group.
EXTRA_DIRS = ("scoreboard/",)

# File names people see when they download. Anything not listed is named after its folder.
NAMES = {
    "agate": "agate-page", "winter": "winter-agate", "summer": "summer-agate", "swim": "swim-agate",
    "track": "track-agate", "bowl": "bowl-agate", "soccer": "soccer-agate", "standings": "college-standings",
    "brackets": "college-brackets", "football": "this-weeks-football", "scoreboard": "college-scoreboard",
    "conference-week": "conference-championship-week", "playoffs": "playoff-agate", "sec": "sec-agate",
    "tennis": "tennis-agate", "madness": "bracket-agate", "worldcup": "world-cup-agate",
    "nfl": "nfl-agate", "nba": "nba-agate", "nhl": "nhl-agate", "golf": "golf-agate", "racing": "racing-agate",
    "fights": "fight-agate", "olympics": "olympic-agate", "offseason": "offseason-agate", "college": "college-agate",
    "cycling": "cycling-agate", "minors": "minor-league-agate", "summer-cups": "summer-cups-agate",
    "prep": "mississippi-prep-agate", "on-this-date": "on-this-date", "preview-2027": "preview-2027", "wjc": "wjc-agate",
    "afcon-qualifiers": "afcon-qualifiers-agate",
}
# Pages whose printable version lives at another address. The Bowl Agate's own page is drawn by
# script in tabs; its ledger is the full table of every game, with live scores.
SOURCE = {"bowl": "bowl/ledger/"}
QUERY = {}
# Agates that build their own one-page PDF (agatekit/pdf.py, 8 pt landscape). Keep that file; just link it.
OWN_PDF = ("playoffs", "sec", "tennis", "madness", "worldcup",
           "nfl", "nba", "nhl", "golf", "racing", "fights", "olympics", "offseason", "college",
           "cycling", "minors", "summer-cups", "prep", "on-this-date", "preview-2027", "wjc", "afcon-qualifiers")
# Agate pages that are not printed: Agate Specials and League Primers are lists of print pages, each with its own PDF.
NO_PDF = ("specials", "primers")

PRINT_CSS = """<style id="agate-pdf-css">
@media print{
 #sitebar,#agnav,.agnav,.tabs,input,button,select,.no-print,.finder,nav:not([class]):not([id]){display:none!important}
 .scroll{overflow:visible!important}
 .pg{display:block!important}
 html,body{background:#fff!important;-webkit-print-color-adjust:exact;print-color-adjust:exact}
 .cols>.blk{break-inside:auto!important}
 h2,h3{break-after:avoid}
 .g,tr{break-inside:avoid}
}
%s</style>"""
DEFAULT_PAGE = "@page{size:letter landscape;margin:.35in .35in .4in}"
# Pages built at web size print smaller, closer to agate type, and a whole bracket fits across the page.
ZOOM = {"brackets": .6, "football": .7, "conference-week": .7}


def chrome():
    for c in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        p = shutil.which(c)
        if p:
            return p
    return None


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve(root):
    handler = functools.partial(Quiet, directory=root)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def playwright_printer():
    """One Chrome for every page, driven by Playwright, so each page's own scripts (the bowl ledger's live
    ESPN scores) finish loading before it prints. Uses the runner's installed Chrome; downloads nothing."""
    try:
        from playwright.sync_api import sync_playwright
        pw = sync_playwright().start()
        browser = pw.chromium.launch(channel="chrome", args=["--no-sandbox"])
    except Exception as e:
        print("agate PDFs: Playwright not available, printing with Chrome alone:", str(e).splitlines()[0][:200])
        return None

    def run(url, out):
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        try:
            page.goto(url, wait_until="networkidle", timeout=60000)
            page.wait_for_timeout(1000)
            page.pdf(path=out, prefer_css_page_size=True, print_background=True, format="Letter")
        finally:
            page.close()

    def close():
        browser.close()
        pw.stop()
    return run, close


def print_page(engine, url, local, out):
    if callable(engine):
        engine(url, out)
        return
    if engine == "weasyprint":
        import logging
        logging.getLogger("weasyprint").setLevel(logging.ERROR)
        from weasyprint import HTML
        HTML(local, base_url=url).write_pdf(out)
        return
    cmd = [engine, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
           "--no-pdf-header-footer", "--run-all-compositor-stages-before-draw",
           "--virtual-time-budget=20000", f"--print-to-pdf={out}", url]
    subprocess.run(cmd, check=True, timeout=120, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def add_link(index, pdf_name):
    s = open(index, encoding="utf-8").read()
    if 'class="sb-pdf"' in s:
        s = re.sub(r'<a class="sb-pdf"[^>]*>.*?</a>', "", s)
    link = f'<a class="sb-pdf" href="{pdf_name}" title="Print-ready PDF of this page">PDF</a>'
    if '<span class="sb-sp"></span>' in s:
        s = s.replace('<span class="sb-sp"></span>', '<span class="sb-sp"></span>' + link, 1)
    else:
        return False
    open(index, "w", encoding="utf-8").write(s)
    return True


def main():
    site = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "site")
    made, failed = [], []
    for name in OWN_PDF:
        index, pdf_name = os.path.join(site, name, "index.html"), NAMES[name] + ".pdf"
        if os.path.isfile(index) and os.path.isfile(os.path.join(site, name, pdf_name)) and add_link(index, pdf_name):
            made.append(f"{name}/{pdf_name} (own)")
    engine, close = None, None
    if os.environ.get("PDF_ENGINE") == "weasyprint":
        engine = "weasyprint"
    elif chrome():
        pw = playwright_printer()
        engine, close = pw if pw else (chrome(), None)
    if not engine:
        print("agate PDFs: no Chrome found; skipped")
        return
    srv = serve(site)
    base = f"http://127.0.0.1:{srv.server_address[1]}/"
    start = time.time()
    for d in AGATE_DIRS + EXTRA_DIRS:
        if time.time() - start > 480:  # keep the hourly publish quick
            failed.append(f"{d}: out of time")
            continue
        name = d.strip("/")
        if name in OWN_PDF or name in NO_PDF:
            continue
        index = os.path.join(site, d, "index.html")
        src_dir = SOURCE.get(name, d)
        src = os.path.join(site, src_dir, "index.html")
        if not (os.path.isfile(index) and os.path.isfile(src)):
            continue
        html = open(src, encoding="utf-8").read()
        css = PRINT_CSS % ("" if re.search(r"@page\s*\{", html) else DEFAULT_PAGE)
        if name in ZOOM:
            css = css.replace("</style>", "@media print{html{zoom:%s}}</style>" % ZOOM[name], 1)
        html = html.replace("</head>", css + "</head>", 1) if "</head>" in html else css + html
        tmp = os.path.join(site, src_dir, "_print.html")
        pdf_name = NAMES.get(name, f"{name}-agate") + ".pdf"
        out = os.path.join(site, d, pdf_name)
        try:
            open(tmp, "w", encoding="utf-8").write(html)
            print_page(engine, base + src_dir + "_print.html" + QUERY.get(name, ""), tmp, out)
            with open(out, "rb") as f:
                ok = f.read(5) == b"%PDF-" and os.path.getsize(out) > 4000
            if not ok:
                raise RuntimeError("empty PDF")
            if not add_link(index, pdf_name):
                raise RuntimeError("no site bar to link from")
            made.append(f"{d}{pdf_name} ({os.path.getsize(out) // 1024} KB)")
        except Exception as e:  # one bad page never stops the rest
            failed.append(f"{d}: {e}")
            if os.path.exists(out):
                os.remove(out)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
    srv.shutdown()
    if close:
        close()
    print("agate PDFs made:", ", ".join(made) or "none")
    if failed:
        print("agate PDFs failed:", "; ".join(failed))


if __name__ == "__main__":
    main()
