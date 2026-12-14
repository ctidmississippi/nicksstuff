#!/usr/bin/env python3
"""The Fight Agate: UFC cards (results and the next card live from ESPN), the UFC and boxing champions, and every
significant boxing and UFC date through March (nicholasncarr.com/fights/).
Rebuilt hourly by site.yml; champions and schedules in fights/data.json.
Run: python3 fights/build.py   (AGATE_OFFLINE=1 builds the shell without fetching)
"""
import datetime as dt, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "agatekit"))
from pro import *  # noqa
import re

HERE = os.path.dirname(os.path.abspath(__file__))
rng = f"{ymd(TODAY - dt.timedelta(days=21))}-{ymd(TODAY + dt.timedelta(days=60))}"
RES = fetch_all({"ufc": f"{SITE}mma/ufc/scoreboard", "ufcr": f"{SITE}mma/ufc/scoreboard?dates={rng}"})
DATA = load_json(os.path.join(HERE, "data.json"))


def cards():
    """ESPN UFC events -> [(date, name, state, [bout lines])]."""
    seen, out = set(), []
    for key in ("ufcr", "ufc"):
        for ev in (RES.get(key) or {}).get("events") or []:
            if ev.get("id") in seen:
                continue
            seen.add(ev.get("id"))
            try:
                d = when(ev["date"]).date()
            except Exception:
                continue
            state = ((ev.get("status") or {}).get("type") or {}).get("state")
            bouts = []
            for c in reversed(ev.get("competitions") or []):  # ESPN lists the prelims first; main event last
                cs = c.get("competitors") or []
                names = [((x.get("athlete") or {}).get("displayName") or "") for x in cs]
                if len(names) != 2 or not all(names):
                    continue
                st = (c.get("status") or {}).get("type") or {}
                wc = (c.get("type") or {}).get("abbreviation") or ""
                w = next((i for i, x in enumerate(cs) if x.get("winner")), None)
                if st.get("state") == "post" and w is not None:
                    det = st.get("detail") or st.get("shortDetail") or ""
                    det = "" if det in ("Final", "FT") else det
                    bouts.append(f'<div class="fact g" data-t="{e_(" ".join(names))}"><b>{e_(names[w])}</b> def. {e_(names[1 - w])}'
                                 f'{", " + e_(det) if det else ""}{" <span class=note>" + e_(wc) + "</span>" if wc else ""}</div>')
                else:
                    bouts.append(f'<div class="fact g" data-t="{e_(" ".join(names))}">{e_(names[0])} vs. {e_(names[1])}'
                                 f'{" <span class=note>" + e_(wc) + "</span>" if wc else ""}</div>')
            if bouts:
                out.append((d, ev.get("name") or ev.get("shortName") or "UFC", state, bouts))
    out.sort(key=lambda x: x[0])
    return out


CARDS = cards()
last = [c for c in CARDS if c[2] == "post"][-2:]
nxt = [c for c in CARDS if c[2] != "post"][:1]
live_blocks = []
for d, nm, stt, bouts in last[::-1] + nxt:
    live_blocks.append(blk(f"{nm}, {md(d)}" + (" (results)" if stt == "post" else ""), "".join(bouts[:8])))
print("  UFC cards from ESPN:", len(CARDS))


def ufc_sched():
    out = []
    for it in sorted(DATA.get("ufc_upcoming") or [], key=lambda x: x.get("date", "")):
        d = dparse(it.get("date"))
        if not d or d < TODAY:
            continue
        bits = [f'<b>{e_(it.get("event", ""))}</b>', f'<span class="tv">{e_(it.get("place", ""))}</span>' if it.get("place") else ""]
        main = it.get("main") or ""
        co = it.get("co_main") or ""
        line = f'<b>{e_(md(d))}</b> ' + ", ".join(b for b in bits if b) + "."
        if main and main != "TBA":
            line += f" {e_(main)}."
        if co and co not in ("TBA", "not announced"):
            line += f' <span class="note">Co-main: {e_(co)}.</span>'
        out.append(f'<div class="fact g" data-t="{e_(it.get("event", "") + " " + main + " " + co)}">{line}</div>')
    return "".join(out)


def ufc_recent():
    return "".join(f'<div class="fact g" data-t="{e_(it.get("result", ""))}"><b>{e_(md(dparse(it.get("date"))))}</b> '
                   f'<span class="note">{e_(it.get("event", ""))}:</span> {e_(it.get("result", ""))}</div>'
                   for it in DATA.get("ufc_recent") or [] if dparse(it.get("date")))


def ufc_champs():
    rows = []
    for c in DATA.get("ufc_champions") or []:
        nt = clean(c.get("note"))
        rows.append(f'<div class="fact g" data-t="{e_(c.get("division", "") + " " + c.get("champion", ""))}"><b>{e_(c.get("division", ""))}:</b> '
                    f'{e_(c.get("champion", ""))}{" (" + e_(c.get("record")) + ")" if c.get("record") else ""}'
                    f'{". <span class=note>" + e_(nt) + "</span>" if nt else ""}</div>')
    return "".join(rows)


def box_champs():
    rows = []
    for c in DATA.get("boxing_champions") or []:
        parts = []
        for k in ("wba", "wbc", "ibf", "wbo"):
            v = c.get(k)
            if v:
                parts.append(f"<b>{k.upper()}</b> {e_(v)}")
        rows.append(f'<div class="fact g" data-t="{e_(json.dumps(c))}"><b>{e_(c.get("division", "").upper())}</b> ' + "; ".join(parts) + "</div>")
    return "".join(rows)


def box_sched():
    out = []
    for it in sorted(DATA.get("boxing_upcoming") or [], key=lambda x: x.get("date", "")):
        d = dparse(it.get("date"))
        if not d or d < TODAY:
            continue
        ti = re.sub(r"^none\b\s*", "Non-title ", it.get("titles") or "").strip()
        extra = ", ".join(x for x in (ti, it.get("place"), it.get("tv")) if x)
        out.append(f'<div class="fact g" data-t="{e_(it.get("fight", "") + " " + extra)}"><b>{e_(md(d))}</b> <b>{e_(it.get("fight", ""))}</b>'
                   f'{tent(it)}. <span class="note">{e_(extra)}</span></div>')
    return "".join(out)


SECTIONS = []
ufc = "".join(live_blocks) + (blk("UFC schedule", ufc_sched()) if ufc_sched() else "") + blk("Recent main events", ufc_recent())
SECTIONS.append(("ufc", "UFC", ufc))
SECTIONS.append(("ufcchamps", "UFC Champions", blk("Title holders", ufc_champs())))
SECTIONS.append(("boxing", "Boxing", (blk("Fights through February", box_sched()) if box_sched() else "")
                 + blk("Recent results", "".join(f'<div class="fact g" data-t="{e_(x)}">{e_(x)}</div>' for x in DATA.get("boxing_recent") or []))))
asof = DATA.get("boxing_champions_as_of") or ""
SECTIONS.append(("belts", "Boxing Champions", blk("The four sanctioning bodies", box_champs())
                 + note("As of", "Belt holders as listed by ESPN, checked through Dec. 13; a fight on any card can change them.")))

page(HERE, "The Fight Agate", "The Agate Page · UFC and boxing", SECTIONS,
     "<b>Sources.</b> UFC cards and results: ESPN public data, rebuilt every hour. Schedules, champions and boxing results: "
     f"UFC.com, ESPN and fight-news reports as of {DATA.get('as_of', '')}. Dates are U.S. dates of the main card.",
     lede="The latest UFC card and the next one, every UFC and big boxing date into 2027, and who holds every belt.",
     filter_hint="Find a fighter or division…", pdf="fight-agate")
