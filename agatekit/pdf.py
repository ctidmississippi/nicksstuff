"""One-page print PDF for an agate, in the Weekend Agate's print look (letter landscape, about 8-point
Roboto Condensed, Old Standard TT title, no shading). Needs WeasyPrint; without it the committed PDF stays.

The type shrinks a step at a time (never below 6.5 point) until the sheet fits one page."""
import datetime as dt, html, os, re
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
e_ = html.escape
FITS = [(10.4, 5), (9.8, 5), (9.2, 5), (8.6, 6), (8.0, 6), (7.6, 6), (7.6, 7), (7.2, 7), (6.9, 7), (6.5, 7), (6.5, 8)]


def css(fs, nc, foot):
    return f"""
@font-face{{font-family:"RC";src:url(fonts/RobotoCondensed-400.woff2);font-weight:400}}
@font-face{{font-family:"RC";src:url(fonts/RobotoCondensed-700.woff2);font-weight:700}}
@font-face{{font-family:"WSJ";src:url(fonts/OldStandardTT-700.woff2);font-weight:700}}
@font-face{{font-family:"LF";src:url(fonts/LibreFranklin-400.woff2);font-weight:100 900}}
@page{{size:letter landscape;margin:0.35in 0.35in 0.4in;
 @bottom-center{{content:"{foot}";font:700 6pt "LF";letter-spacing:.1em;color:#6e6c67}}}}
body{{margin:0;color:#161616;font-family:"RC";font-size:{fs}pt;line-height:1.16}}
.mast{{text-align:center;border-bottom:3px double #161616;padding-bottom:3pt}}
.top{{display:flex;justify-content:space-between;font:700 6.5pt "LF";letter-spacing:.08em;text-transform:uppercase;border-bottom:1px solid #161616;padding-bottom:2pt}}
h1{{font-family:"WSJ";font-weight:700;font-size:34pt;line-height:1;margin:3pt 0 1pt;letter-spacing:-.01em}}
.dl{{font:800 7.5pt "LF";letter-spacing:.12em;text-transform:uppercase;border-top:1px solid #161616;padding-top:3pt}}
.cols{{column-count:{nc};column-gap:9pt;column-rule:0.5pt solid #b9b5ab;margin-top:5pt}}
h2.sec{{font:900 7.6pt "LF";letter-spacing:.09em;text-transform:uppercase;border-top:1.5pt solid #161616;border-bottom:0.5pt solid #161616;margin:5pt 0 2pt;padding:1pt 0;break-after:avoid}}
.blk{{margin:0 0 3pt}}
.blk h3{{font-weight:700;font-size:{fs}pt;margin:2pt 0 0.5pt;border-bottom:0.5pt solid #161616;text-transform:uppercase;break-after:avoid}}
.g,.ln{{padding:0.4pt 0;border-bottom:0.4pt dotted #b9b5ab}}
.ln{{display:flex;justify-content:space-between;gap:4pt}}.ln span:first-child{{flex:1;min-width:0}}.ln span:last-child{{text-align:right;white-space:nowrap}}
.note{{font-style:italic;color:#363533}}
.seed{{font-size:{fs - 1.2:.1f}pt;margin-right:1pt}}
.tv{{font-style:italic;color:#363533}}
.pend{{font-style:italic}}
.om,.om td{{font-weight:700}}
.live{{font-weight:700}}
.hide{{display:none}}
table.st{{width:100%;border-collapse:collapse;break-inside:avoid}}
table.st th{{font-weight:700;text-align:right;font-size:{fs - 0.8:.1f}pt;border-bottom:0.5pt solid #161616}}
table.st td{{text-align:right;padding:0;border-bottom:0.4pt dotted #b9b5ab}}
table.st th:first-child,table.st td:first-child,table.st td:nth-child(2),table.st th:nth-child(2){{text-align:left}}
.fact{{padding:0.4pt 0 0.4pt 6pt;text-indent:-6pt;border-bottom:0.4pt dotted #b9b5ab}}
.fact.one{{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.wt{{font-family:"DejaVu Sans",sans-serif;font-size:{fs - 1:.1f}pt}}
.pro table.st td,.pro table.st th{{padding-left:2.2pt;white-space:nowrap}}
.pro table.st td:first-child,.pro table.st th:first-child{{padding-left:0}}
.pro table.st td:nth-child(2),.pro table.st th:nth-child(2){{text-align:right}}
.blk b,.blk strong{{font-weight:inherit}}
.done{{color:#6e6c67}}
.dt{{display:inline-block;min-width:4.4em;margin-right:2pt;text-indent:0}}
"""


def make(path, slug, title, kicker, sections, url, tz=False):
    """sections: (id, title, html) as on the web page. Writes path/slug.pdf. Returns pages or None."""
    try:
        from weasyprint import HTML
    except Exception:
        print("  (no WeasyPrint here; PDF not rebuilt)")
        return None
    now = dt.datetime.now(ZoneInfo("America/Chicago"))
    stamp = f"{now:%A}, {now:%B} {now.day}, {now.year} · updated {now:%-I:%M %p} CT"
    body = "".join(f'<h2 class="sec">{e_(t)}</h2>{h}' for _, t, h in sections)
    body = re.sub(r'<div class="filter">.*?</div>', "", body)
    foot = f"{title.upper()} · {url}"
    doc = None
    for fs, nc in FITS:
        h = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{e_(title)}</title><style>{css(fs, nc, e_(foot))}</style></head><body>
<div class="mast"><div class="top"><span>{e_(kicker)}</span>{"<span>All times Central</span>" if tz else ""}</div><h1>{e_(title)}</h1>
<div class="dl">{e_(stamp)}</div></div><div class="cols">{body}</div></body></html>"""
        doc = HTML(string=h, base_url=HERE + "/").render()
        if len(doc.pages) == 1:
            break
    out = os.path.join(path, slug + ".pdf")
    doc.write_pdf(out)
    print(f"  PDF {slug}.pdf: {len(doc.pages)} page(s) at {fs}pt, {nc} columns")
    return len(doc.pages)
