#!/usr/bin/env python3
"""The Racing Agate: 2026 champions and final points (live from ESPN where it carries them), what's next in the
next 90 days, and the full 2027 calendars for Formula 1, IndyCar and NASCAR Cup (nicholasncarr.com/racing/).
Rebuilt hourly by site.yml; calendars and champions in racing/data.json.
Run: python3 racing/build.py   (AGATE_OFFLINE=1 builds the shell without fetching)
"""
import datetime as dt, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "agatekit"))
from pro import *  # noqa

HERE = os.path.dirname(os.path.abspath(__file__))
SER = [("f1", "Formula 1"), ("irl", "IndyCar"), ("nascar-premier", "NASCAR Cup")]
RES = fetch_all({k: f"{STAND}racing/{k}/standings" for k, _ in SER})
DATA = load_json(os.path.join(HERE, "data.json"))


def final_points(key, title, n=10):
    out = []
    for gname, ents in groups(RES.get(key)):
        rows = []
        for en in ents:
            m = statmap(en)
            who = ((en.get("athlete") or {}).get("displayName") or (en.get("team") or {}).get("displayName")
                   or (en.get("manufacturer") or {}).get("displayName") or "")
            pts = first(m, "championshippts", "points", "pts", "totalpoints")
            rk = num(first(m, "rank", "position", "pos"))
            if who:
                rows.append((rk or 999, who, pts, first(m, "wins")))
        if not rows:
            continue
        if ents and not out:
            print(f"  {key} standings stats:", sorted(statmap(ents[0]).keys())[:30])
        rows.sort(key=lambda r: (r[0], -(num(r[2]) or 0)))
        lab = gname or "Standings"
        wins = any(str(r[3]).strip() not in ("", "0") for r in rows[:n])  # ESPN gives no wins for some tables
        out.append(table(f"{title}: {lab}", ["#", "Driver" if "onstructor" not in lab and "anufactur" not in lab and "Owner" not in lab else "Team", "Pts"] + (["Wins"] if wins else []),
                         [[r[0] if r[0] != 999 else i + 1, e_(r[1]), r[2]] + ([r[3]] if wins else []) for i, r in enumerate(rows[:n])], cls="rank"))
    return out


champs = "".join(f'<div class="fact g" data-t="{e_(c.get("series", "") + " " + c.get("champion", ""))}"><b>{e_(c.get("series", ""))}:</b> '
                 f'{e_(c.get("champion", ""))}{". <span class=note>" + e_(clean(c.get("note"))) + "</span>" if clean(c.get("note")) else ""}</div>'
                 for c in DATA.get("champions_2026") or [])
pts_blocks = []
for k, t in SER:
    pts_blocks += final_points(k, t)

# Next 90 days across every series
nxt = []
for lab, key in (("F1", "f1_2027"), ("IndyCar", "indycar_2027"), ("NASCAR", "nascar_cup_2027")):
    for it in DATA.get(key) or []:
        nxt.append((it.get("start"), it.get("end"), lab, it.get("name", ""), it.get("place", ""), ""))
for it in DATA.get("other_2027") or []:
    nxt.append((it.get("start"), it.get("end"), it.get("series", ""), it.get("name", ""), "", clean(it.get("note"))))
HR = DATA.get("horse_racing") or {}
for it in HR.get("big_races") or []:
    nxt.append((it.get("start"), it.get("end"), "Horse racing", it.get("name", ""), it.get("place", ""), clean(it.get("note"))))
soon = []
for s_, e2, ser, nm, pl, nt in sorted(nxt, key=lambda x: x[0] or ""):
    a, b = dparse(s_), dparse(e2) or dparse(s_)
    if a and b and b >= TODAY and (a - TODAY).days <= 90:
        soon.append(dated_line(s_, e2, f"{e_(ser)}: {e_(nm)}", (f", <span class=tv>{e_(pl)}</span>" if pl else "") + (f' <span class="note">{e_(nt)}</span>' if nt else ""), f"{ser} {nm} {pl}"))


def season(key, label, show_round=True):
    rows = []
    for it in DATA.get(key) or []:
        rd = f'<span class="seed">{it.get("round")}</span>' if show_round and it.get("round") else ""
        b = dparse(it.get("end")) or dparse(it.get("start"))
        done = b is not None and b < TODAY
        nm = e_(it.get("name", ""))
        rows.append(f'<div class="ln g" data-t="{e_(it.get("name", "") + " " + it.get("place", ""))}"><span>{rd}{nm if done else nm}'
                    f'{" <span class=tv>" + e_(it.get("place", "")) + "</span>" if it.get("place") and it.get("place") not in it.get("name", "") else ""}</span>'
                    f'<span>{e_(span(it.get("start"), it.get("end")))}</span></div>')
    return blk(label, "".join(rows)) if rows else ""


SECTIONS = [
    ("next", "Next 90 Days", blk("Coming up, every series", "".join(soon)) if soon else note("Next 90 days", "Nothing on the calendar in the next 90 days.")),
    ("champs", "2026 Champions", blk("Champions", champs) + "".join(pts_blocks)),
    ("f1", "Formula 1, 2027", season("f1_2027", f"Formula 1, 2027 ({len(DATA.get('f1_2027') or [])} rounds)")),
    ("indycar", "IndyCar, 2027", season("indycar_2027", "IndyCar, 2027")),
    ("nascar", "NASCAR Cup, 2027", season("nascar_cup_2027", "NASCAR Cup, 2027", show_round=False)),
]


def last_name(x):
    return x.split()[-1] if x else ""


def horse_sections(print_=False):
    """Horse racing: the big races ahead, the Derby trail with its points, the leaderboard and recent results."""
    out = []
    big = []
    for it in HR.get("big_races") or []:
        if print_ and not it.get("tv") and "(G1)" not in it.get("name", ""):
            continue
        tv = f'. <span class="tv">TV: {e_(it["tv"])}</span>' if it.get("tv") else ""
        nt = f' <span class="note">{e_(clean(it.get("note")))}</span>' if clean(it.get("note")) and not print_ else ""
        big.append(dated_line(it.get("start"), it.get("end"), f'{e_(it.get("name", ""))}, {e_(it.get("place", ""))}', tv + nt,
                              f'horse racing {it.get("name", "")} {it.get("place", "")}'))
    if big:
        out.append(blk("Big races ahead", "".join(big)))
    preps = [p for p in HR.get("preps") or [] if (dparse(p[0]) or TODAY) >= TODAY and (not print_ or p[3] >= 100)]
    if preps:
        out.append(blk("Road to the Kentucky Derby" + (" (100-point races)" if print_ else ""),
                       "".join(dated_line(d, None, f"{e_(n)}, {e_(t)}", "" if print_ else f' <span class="seed">{pt} pts</span>', f"kentucky derby prep {n} {t}")
                               for d, n, t, pt in preps)))
    dp = HR.get("derby_points") or {}
    if dp.get("rows"):
        out.append(table(f"Derby points leaders, as of {dp.get('as_of', '')}", ["#", "Horse", "Pts"], [[r[0], e_(r[1]), r[2]] for r in dp["rows"][:6 if print_ else None]], cls="rank"))
    rec = []
    for d, race, win, jk, tr, nt in HR.get("recent") or []:
        who = f" ({e_(last_name(jk))}, {e_(last_name(tr))})" if jk and tr else ""
        rest = f' <span class="note">{e_(nt)}</span>' if nt and not print_ else ""
        dd = dparse(d)  # results carry the year, so a past race never reads as one still to come
        rec.append(f'<div class="fact g done" data-t="{e_(f"{race} {win} {jk} {tr}")}"><span class="dt">{e_(md(dd) + ", " + str(dd.year)) if dd else ""}</span> '
                   f'{e_(race)}: {e_(win)}{who}{rest}</div>')
    if rec:
        out.append(blk("Recent results", "".join(rec)))
    bc = HR.get("bc_2026") or {}
    if bc.get("rows"):
        out.append(blk(f"2026 Breeders' Cup, {bc.get('where', '')}" + (", top races" if print_ else ""),
                       "".join(f'<div class="fact g" data-t="{e_("breeders cup " + " ".join(r))}">{run_in(r[0])} {e_(r[1])} ({e_(last_name(r[2]))}, {e_(last_name(r[3]))})</div>'
                               for r in bc["rows"][:6 if print_ else None])))
    return "".join(out)


EN = DATA.get("endurance") or {}  # Endurance Racing (added Dec. 17, 2026): IMSA, WEC, Le Mans, Bathurst, Nurburgring


def en_items():
    """Every endurance date for 2027 as (start, end, series, name, place, race note), in date order."""
    out = [(it.get("start"), it.get("end"), "IMSA", it.get("name", ""), it.get("place", ""), it.get("race", "")) for it in EN.get("imsa_2027") or []]
    out += [(it.get("start"), it.get("end"), "WEC", it.get("name", ""), it.get("place", ""), it.get("race", "")) for it in EN.get("wec_2027") or []]
    out += [(it.get("start"), it.get("end"), it.get("series", ""), it.get("name", ""), it.get("place", ""), it.get("race", "")) for it in EN.get("other_2027") or []]
    return sorted(out, key=lambda x: x[0] or "")


def en_season(items, label):
    rows = []
    for it in items:
        rd = f'<span class="seed">{it.get("round")}</span>' if it.get("round") else ""
        nt = f' <span class="note">{e_(clean(it.get("race")))}</span>' if clean(it.get("race")) else ""
        rows.append(f'<div class="ln g" data-t="{e_(it.get("name", "") + " " + it.get("place", ""))}"><span>{rd}{e_(it.get("name", ""))}'
                    f'{" <span class=tv>" + e_(it.get("place", "")) + "</span>" if it.get("place") else ""}{nt}</span>'
                    f'<span>{e_(span(it.get("start"), it.get("end")))}</span></div>')
    return blk(label, "".join(rows)) if rows else ""


def endurance_sections(print_=False):
    out = []
    nu = EN.get("next_up") or {}
    if print_:
        ch = [f'<div class="fact g" data-t="{e_(c.get("series", ""))}">{run_in(c.get("series", ""))} {e_(c.get("short") or c.get("champion", ""))}</div>'
              for c in EN.get("champions_2026") or []]
        ch += [f'<div class="fact g" data-t="{e_(r.get("race", ""))}">{run_in(r.get("race", ""))} {e_(r.get("short") or r.get("winner", ""))}</div>'
               for r in EN.get("big_races_2026") or [] if r.get("print") is not False]
        if ch:
            out.append(blk("Endurance: 2026 champions", "".join(ch)))
        soon_en = []
        for s_, e2, ser, nm, pl, rc in en_items():
            a, b = dparse(s_), dparse(e2) or dparse(s_)
            if a and b and b >= TODAY and (a - TODAY).days <= 90:
                extra = f' <span class="note">{e_(nu["entry_short"])}</span>' if "Rolex 24 at Daytona" == nm and nu.get("entry_short") else ""
                soon_en.append(dated_line(s_, e2, f"{e_(ser)}: {e_(nm)}", (f", <span class=tv>{e_(pl)}</span>" if pl else "") + extra, f"{ser} {nm} {pl}"))
        if soon_en:
            out.append(blk("Endurance: next 90 days", "".join(soon_en)))
        return "".join(out)
    if nu:
        pairs = [(k, e_(clean(nu.get(f)))) for k, f in (("The Roar", "roar"), ("The race", "race"), ("Entries", "entry")) if clean(nu.get(f))]
        pairs += [(f"TV, {t[0]}", e_(clean(t[1]))) for t in EN.get("tv") or [] if t[0] == "IMSA"]
        out.append(facts("Next up: Rolex 24 at Daytona", pairs))
    ch = "".join(f'<div class="fact g" data-t="{e_(c.get("series", "") + " " + c.get("champion", ""))}">{run_in(c.get("series", ""))} '
                 f'{e_(c.get("champion", ""))}{". <span class=note>" + e_(clean(c.get("note"))) + "</span>" if clean(c.get("note")) else ""}</div>'
                 for c in EN.get("champions_2026") or [])
    if ch:
        out.append(blk("2026 endurance champions", ch))
    big = []
    for r in EN.get("big_races_2026") or []:
        cl = f' <span class="note">{e_(clean(r.get("classes")))}</span>' if clean(r.get("classes")) else ""
        if r.get("start"):
            big.append(dated_line(r.get("start"), r.get("end"), f'{e_(r.get("race", ""))}: {e_(r.get("winner", ""))}', cl, f'{r.get("race", "")} {r.get("winner", "")}'))
        else:
            big.append(f'<div class="fact g done" data-t="{e_(r.get("race", "") + " " + r.get("winner", ""))}">{e_(r.get("race", ""))}: {e_(r.get("winner", ""))}{cl}</div>')
    if big:
        out.append(blk("2026's big races, overall winners", "".join(big)))
    out.append(en_season(EN.get("imsa_2027") or [], f"IMSA WeatherTech, 2027 ({len(EN.get('imsa_2027') or [])} rounds)"))
    out.append(en_season(EN.get("wec_2027") or [], f"World Endurance Championship, 2027 ({len([x for x in EN.get('wec_2027') or [] if x.get('round')])} rounds)"))
    out.append(en_season(EN.get("other_2027") or [], "More endurance dates, 2027"))
    tv = EN.get("tv") or []
    if tv:
        out.append(facts("On TV in the U.S.", [(t[0], e_(clean(t[1]))) for t in tv]))
    return "".join(out)


if EN:
    SECTIONS.append(("endurance", "Endurance Racing", endurance_sections()))
if HR:
    SECTIONS.append(("horse", "Horse Racing", horse_sections()))
news = DATA.get("news") or []
if news:
    SECTIONS.append(("news", "Offseason Notes", blk("What's changed for 2027", "".join(f'<div class="fact g" data-t="{e_(x)}">{e_(x)}</div>' for x in news))))

# Print: horse races sit in their own section, so the 90-day list leaves them out to keep the page to one sheet.
# Endurance dates and champions sit in their own print block too, so the general lists leave them out.
EN_SER = ("IMSA", "WEC", "IGTC") if EN else ()
soon_p = [x for x in soon if not any(f"{s_}:" in x for s_ in ("Horse racing",) + EN_SER)]
champs_p = "".join(f'<div class="fact g"><b>{e_(c.get("series", ""))}:</b> {e_(c.get("champion", ""))}'
                   f'{". <span class=note>" + e_(clean(c.get("note"))) + "</span>" if clean(c.get("note")) else ""}</div>'
                   for c in DATA.get("champions_2026") or [] if not (EN_SER and c.get("series", "").startswith(EN_SER)))
# With the endurance block on the sheet, the printed points tables keep the top five (the web page keeps 10).
pts_print = [b for k, t in SER for b in final_points(k, t, 5 if EN else 10)]
PRINT = {"horse": horse_sections(print_=True),
         "endurance": endurance_sections(print_=True),
         "champs": blk("Champions", champs_p) + "".join(pts_print),
         "next": blk("Coming up, every series", "".join(soon_p)) if soon_p else SECTIONS[0][2]}
PDF_SECTIONS = [(sid, t, PRINT.get(sid, h)) for sid, t, h in SECTIONS]

page(HERE, "The Racing Agate", "The Agate Page · Motor sports and horse racing", SECTIONS,
     "<b>Sources.</b> Points tables: ESPN public data, rebuilt every hour. Champions, calendars and offseason notes: "
     f"Formula1.com, IndyCar.com, NASCAR.com, IMSA, Dakar and series sites, checked as of {DATA.get('as_of', '')}. "
     "Horse racing: NYRA, Gulfstream Park, Churchill Downs (Road to the Kentucky Derby), the Breeders' Cup, Saudi Cup and Dubai Racing Club, "
     f"checked as of {HR.get('as_of', '')}; TV shown where the network holds the rights, and 2027 post times are not yet announced. "
     f"Endurance racing: IMSA.com, FIAWEC.com, 24h-rennen.de and Bathurst12Hour.com.au, checked as of {EN.get('as_of', '')}; "
     "2026 results and full-season GTP entries from the series' published results and entry tables. "
     "Dates are race weekends; small numbers are round numbers, or first-place Derby points on the Derby trail. Past items are in gray.",
     lede="Where every major series stands: the 2026 champions, the next 90 days of racing from the Dakar to Daytona, the full 2027 F1, IndyCar and NASCAR Cup calendars, endurance racing from the Rolex 24 to Le Mans, and horse racing's road from the Pegasus to the Triple Crown and the Breeders' Cup.",
     filter_hint="Find a race, track, driver or horse…", pdf="racing-agate", pdf_sections=PDF_SECTIONS)
