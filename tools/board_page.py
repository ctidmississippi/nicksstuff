#!/usr/bin/env python3
"""Turn the boards of a Claude design canvas (any size) into one plain site page for the Workshop.

    python3 tools/board_page.py OUT_DIR "Page title" "One-line description" canvas.json board1.dc.html [board2.dc.html ...] \
        [--set name=value ...]

Each board keeps its own inline styles and fonts. On screen a board scales down to fit the window
(one small script); without the script it scrolls sideways at full size. {{name}} values in a board
come from --set.
"""
import html, json, os, re, sys

args, sets = [], {}
it = iter(sys.argv[1:])
for a in it:
    if a == "--set":
        k, v = next(it).split("=", 1)
        sets[k] = v
    else:
        args.append(a)
out_dir, title, desc, canvas_path, boards = args[0], args[1], args[2], args[3], args[4:]
canvas = json.load(open(canvas_path, encoding="utf-8"))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
up = os.path.relpath(ROOT, os.path.abspath(out_dir)).replace(os.sep, "/")

def label(t):
    m = re.match(r"Opt\s?([A-Z])\s+(.*)", t)
    return f"Option {m.group(1)}: {m.group(2).lower()}" if m else t.replace(" · ", ": ")


heads, blocks = [], []
for path in boards:
    s = open(path, encoding="utf-8").read()
    name = os.path.basename(path)
    meta = canvas["boards"].get(name) or next(v for k, v in canvas["boards"].items() if k.split(".")[0] in name)
    helmet = s[s.index("<helmet>") + 8: s.index("</helmet>")]
    for link in re.findall(r"<link[^>]+>", helmet):
        if "stylesheet" in link and link not in heads:
            heads.append(link)
    css = "".join(re.findall(r"<style>(.*?)</style>", helmet, re.S))
    css = re.sub(r"body\s*\{[^}]*\}", "", css)
    body = s[s.index("</helmet>") + 9: s.index("</x-dc>")].strip()
    body = re.sub(r"\{\{(\w+)\}\}", lambda m: sets.get(m.group(1), m.group(0)), body)
    if "{{" in body or "/_blob/" in body:
        sys.exit(f"{path}: an unfilled value or an image with no file is left")
    w = int(meta["w"])
    blocks.append(
        f'<figure class="bf"><figcaption>{html.escape(label(meta.get("title", name)))}</figcaption>'
        f'<div class="bw" style="max-width:{w}px"><div class="bd" data-w="{w}" style="width:{w}px">'
        f'{"<style>" + css + "</style>" if css.strip() else ""}{body}</div></div></figure>'
    )

doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} | Nick&#8217;s Stuff</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="stylesheet" href="{up}/assets/site.css">
{chr(10).join(heads)}
<style>
body{{background:#e4e4e4}}
.wbar{{max-width:1280px;margin:8px auto 4px;padding:0 10px;display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;align-items:baseline}}
.wbar h1{{font:900 italic 20px/1.1 "Libre Franklin",Arial,sans-serif;text-transform:uppercase;color:#14213d}}
.wbar p{{font-size:13px;color:#444}}
.bf{{margin:0 auto 18px;padding:0 10px;max-width:1300px}}
.bf figcaption{{font:800 11.5px/18px "Libre Franklin",Arial,sans-serif;text-transform:uppercase;letter-spacing:.04em;color:#14213d;border-bottom:1px solid #14213d;max-width:1280px;margin:0 auto 6px}}
.bw{{margin:0 auto;overflow-x:auto;box-shadow:0 1px 4px rgba(0,0,0,.25);background:#fff}}
.js .bw{{overflow:hidden}}
.bd{{transform-origin:0 0}}
</style>
<script>document.documentElement.classList.add('js')</script>
</head>
<body>
<div class="wbar"><h1>{html.escape(title)}</h1><p><a href="{up}/#workshop">&#8592; Workshop</a> &middot; A design study, not a live page.</p></div>
<main>
{chr(10).join(blocks)}
</main>
<script>
function fit(){{document.querySelectorAll('.bd').forEach(b=>{{const w=+b.dataset.w,s=Math.min(1,b.parentNode.clientWidth/w);b.style.transform='scale('+s+')';b.parentNode.style.height=(b.offsetHeight*s)+'px'}})}}
addEventListener('resize',fit);addEventListener('load',fit);fit();
</script>
</body>
</html>
"""
os.makedirs(out_dir, exist_ok=True)
open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8").write(doc)
print("wrote", os.path.join(out_dir, "index.html"), len(doc), "bytes")
