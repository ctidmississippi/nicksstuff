#!/usr/bin/env python3
"""Turn the boards of a Claude design canvas (816 x 1056 letter pages) into one plain site page.

    python3 tools/canvas_to_page.py OUT_DIR "Page title" "Back link text" BACK_URL board1.html [board2.html ...] \
        --blob f7b40cb6...=olemiss-logo.png --blob 9cf8a51f...=wm-logo.png

Each board's page div keeps its exact inline styles, so the program prints and reads as designed.
On screen each page scales to the window (one small script), and it prints one page per sheet.
Images referenced as /_blob/<id> are pointed at the local files named with --blob.
"""
import os, re, sys, html

args, blobs = [], {}
it = iter(sys.argv[1:])
for a in it:
    if a == "--blob":
        k, v = next(it).split("=", 1)
        blobs[k] = v
    else:
        args.append(a)
out_dir, title, back_text, back_url, boards = args[0], args[1], args[2], args[3], args[4:]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
up = os.path.relpath(ROOT, os.path.abspath(out_dir)).replace(os.sep, "/")  # e.g. ../../..
if back_url.startswith("/"):
    back_url = up + back_url


def page_div(path):
    s = open(path, encoding="utf-8").read()
    body = s[s.index("</helmet>") + len("</helmet>"): s.index("</x-dc>")].strip()
    for bid, fn in blobs.items():
        body = body.replace(f"/_blob/{bid}", fn)
    if "/_blob/" in body:
        sys.exit(f"{path}: an image has no local file: " + re.search(r"/_blob/\w+", body).group(0))
    return body


sheets = "\n".join(f'<div class="sw"><div class="sheet">{page_div(b)}</div></div>' for b in boards)
doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} | Nick&#8217;s Stuff</title>
<meta name="description" content="{html.escape(title)}. A fan-made game program, two letter-size pages.">
<link rel="stylesheet" href="{up}/assets/site.css">
<style>
body{{background:#d9d9d9}}
table{{border-collapse:collapse;width:100%}}td,th{{padding:0 2px;white-space:nowrap}}
.bar .btn{{flex:none}}.bar{{max-width:816px;margin:8px auto;display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;padding:0 6px}}
.sw{{max-width:816px;margin:0 auto 10px;height:0;padding-top:min(129.4118%,1056px);position:relative;overflow:hidden;background:#fff;box-shadow:0 1px 4px rgba(0,0,0,.25)}}
.sheet{{position:absolute;top:0;left:0;width:816px;height:1056px;transform-origin:0 0;transform:scale(var(--s,1))}}
@media print{{body{{background:#fff}}.bar,#sitebar{{display:none!important}}.sw{{max-width:none;width:816px;padding-top:0;height:1056px;box-shadow:none;margin:0;break-after:page}}.sheet{{transform:none}}@page{{size:letter;margin:0}}}}
</style>
</head>
<body>
<div class="bar"><a class="btn" href="{back_url}">&#8592; {html.escape(back_text)}</a><button class="btn" type="button" onclick="print()">Print</button></div>
<main>
{sheets}
</main>
<script>
function fit(){{document.querySelectorAll('.sw').forEach(w=>{{const s=w.clientWidth/816;if(s>0)w.firstElementChild.style.setProperty('--s',s)}})}}
addEventListener('resize',fit);fit();
</script>
</body>
</html>
"""
os.makedirs(out_dir, exist_ok=True)
open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8").write(doc)
print("wrote", os.path.join(out_dir, "index.html"), len(doc), "bytes")
