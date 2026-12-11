// Render a page that builds itself with JavaScript into plain HTML, keeping only its small
// routing and scaling script. The page then reads fine with JavaScript off, loads faster and
// can be checked without a browser.
//   node tools/prerender.cjs olemiss/src/hub.html olemiss/index.html
// Needs jsdom (npm i --no-save jsdom@24). The script must mark where its routing code starts with
// the comment "// ---------- routing and page scaling ----------".
const fs = require("fs");
const { JSDOM } = require("jsdom");
const [src, out] = process.argv.slice(2);
const html = fs.readFileSync(src, "utf8");
const MARK = "// ---------- routing and page scaling ----------";
const dom = new JSDOM(html, { runScripts: "dangerously", pretendToBeVisual: true });
const doc = dom.window.document;
const scripts = [...doc.querySelectorAll("script")];
let keep = "";
for (const s of scripts) {
  const t = s.textContent;
  const i = t.indexOf(MARK);
  if (i >= 0) keep += t.slice(i).replace(/\}\s*$/, "");
  s.remove();
}
if (!keep) { console.error("no routing marker found"); process.exit(1); }
// The renders above already ran; route() ran too and may have toggled classes: reset them.
doc.body.className = "";
doc.querySelectorAll(".prog.on").forEach((p) => p.classList.remove("on"));
const tail = doc.createElement("script");
tail.textContent = "\n{\nconst $=id=>document.getElementById(id);\n" + keep + "\n}\n";
doc.body.appendChild(tail);
fs.writeFileSync(out, "<!DOCTYPE html>\n" + doc.documentElement.outerHTML + "\n");
console.log("prerendered", out, fs.statSync(out).size, "bytes");
