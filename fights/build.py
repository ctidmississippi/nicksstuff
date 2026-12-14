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

STAR = '<span class="wt" title="World title fight">\u2605</span> '
_BODY = re.compile(r"\b(WBA|WBC|IBF|WBO|undisputed|unification|unified)\b", re.I)
_LESSER = re.compile(r"\b(interim|regular|silver|eliminator|BMF|symbolic)\b", re.I)


def world_box(titles):
    """A boxing fight for a full world title (WBA, WBC, IBF or WBO, or undisputed); interim, regular and silver belts don't count."""
    return bool(titles and _BODY.search(titles) and not _LESSER.search(titles))


def world_ufc(text):
    """A UFC fight for an undisputed division title; interim and BMF belts don't count."""
    return bool(text and " vs. " in text and re.search(r"\btitle\b", text, re.I) and not _LESSER.search(text))


CHAMP_DIV = {(c.get("champion") or "").lower(): (c.get("division") or "").lower() for c in DATA.get("ufc_champions") or []
             if not _LESSER.search(c.get("division") or "")}
TITLE_NAMES = {n.strip().lower() for it in DATA.get("ufc_upcoming") or [] for k in ("main", "co_main")
               if world_ufc(it.get(k)) for n in re.sub(r"\(.*?\)", "", it.get(k) or "").split(" vs. ")}


def ufc_bout_is_title(names, wc):
    """An ESPN bout is for a UFC title when it was announced as one, or the division's champion fights in that division."""
    low = [n.lower() for n in names]
    if all(n in TITLE_NAMES for n in low):
        return True
    return any(CHAMP_DIV.get(n) and CHAMP_DIV[n] == (wc or "").lower() for n in low)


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
                star = STAR if ufc_bout_is_title(names, wc) else ""
                if st.get("state") == "post" and w is not None:
                    det = st.get("detail") or st.get("shortDetail") or ""
                    det = "" if det in ("Final", "FT") else det
                    bouts.append(f'<div class="fact g" data-t="{e_(" ".join(names))}">{star}<b>{e_(names[w])}</b> def. {e_(names[1 - w])}'
                                 f'{", " + e_(det) if det else ""}{" <span class=note>" + e_(wc) + "</span>" if wc else ""}</div>')
                else:
                    # a finished bout with no winner is a no contest or a draw; say so rather than leave it blank
                    nc = ""
                    if st.get("state") == "post":
                        det = st.get("detail") or st.get("shortDetail") or ""
                        nc = ", " + (e_(det) if det and det not in ("Final", "FT") else "no contest or draw")
                    bouts.append(f'<div class="fact g" data-t="{e_(" ".join(names))}">{star}{e_(names[0])} vs. {e_(names[1])}{nc}'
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
        line = f'<span class="dt">{e_(md(d))}</span> ' + ", ".join(b for b in bits if b) + "."
        if main and main != "TBA":
            line += f" {STAR if world_ufc(main) else ''}{e_(main)}."
        if co and co not in ("TBA", "not announced"):
            line += f' <span class="note">Co-main: {STAR if world_ufc(co) else ""}{e_(co)}.</span>'
        out.append(f'<div class="fact g" data-t="{e_(it.get("event", "") + " " + main + " " + co)}">{line}</div>')
    return "".join(out)


def ufc_recent():
    return "".join(f'<div class="fact g" data-t="{e_(it.get("result", ""))}"><span class="dt">{e_(md(dparse(it.get("date"))))}</span> '
                   f'<span class="note">{e_(it.get("event", ""))}:</span> {STAR if world_ufc(it.get("result")) else ""}{e_(it.get("result", ""))}</div>'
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
        rows.append(f'<div class="fact g" data-t="{e_(json.dumps(c))}">{e_(c.get("division", "").upper())}: ' + "; ".join(parts) + "</div>")
    return "".join(rows)


def box_sched():
    out = []
    for it in sorted(DATA.get("boxing_upcoming") or [], key=lambda x: x.get("date", "")):
        d = dparse(it.get("date"))
        if not d or d < TODAY:
            continue
        ti = re.sub(r"^none\b\s*", "Non-title ", it.get("titles") or "").strip()
        extra = ", ".join(x for x in (ti, it.get("place"), it.get("tv")) if x)
        out.append(f'<div class="fact g" data-t="{e_(it.get("fight", "") + " " + extra)}"><span class="dt">{e_(md(d))}</span> {STAR if world_box(it.get("titles")) else ""}<b>{e_(it.get("fight", ""))}</b>'
                   f'{tent(it)}. <span class="note">{e_(extra)}</span></div>')
    return "".join(out)


_FIGHT = re.compile(r"\b(def\.|dec\.|TKO|KO|stops|wins|keeps|regains|retains)\b")


def box_recent():
    return "".join(f'<div class="fact g" data-t="{e_(x)}">{STAR if world_box(x) and _FIGHT.search(x) else ""}{e_(x)}</div>'
                   for x in DATA.get("boxing_recent") or [])


KEY = note("\u2605", "A world title fight: a WBA, WBC, IBF or WBO belt, or an undisputed UFC title. Interim, regular and BMF belts are not marked.")
SECTIONS = [
    ("boxing", "Boxing", (blk("Fights through February", box_sched()) if box_sched() else "") + blk("Recent results", box_recent()) + KEY),
    ("belts", "Boxing Champions", blk("The four sanctioning bodies", box_champs())
     + note("As of", "Belt holders as listed by ESPN, checked through Dec. 13; a fight on any card can change them.")),
    ("ufc", "UFC", "".join(live_blocks) + (blk("UFC schedule", ufc_sched()) if ufc_sched() else "") + blk("Recent main events", ufc_recent())),
    ("ufcchamps", "UFC Champions", blk("Title holders", ufc_champs())),
]

page(HERE, "The Fight Agate", "The Agate Page · Boxing and UFC", SECTIONS,
     "<b>Sources.</b> UFC cards and results: ESPN public data, rebuilt every hour. Schedules, champions and boxing results: "
     f"UFC.com, ESPN and fight-news reports as of {DATA.get('as_of', '')}. Dates are U.S. dates of the main card.",
     lede="Every big boxing and UFC date into 2027, the latest UFC results and who holds every belt. \u2605 marks a world title fight.",
     filter_hint="Find a fighter or division…", pdf="fight-agate")
