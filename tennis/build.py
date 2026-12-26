#!/usr/bin/env python3
"""The Tennis Agate (nicholasncarr.com/tennis/): the ATP and WTA tours all year, week by week.

This week: every tour event in ESPN's tennis scoreboard, each in its own section with the order of play in
Central time, TV, and singles results by round. Coming up: the next events with dates, holders and announced
fields (tennis/lead.py for the run to Melbourne; ESPN's next-week scoreboard after that). Before the Australian
Open: its dates, how to watch from Central time and the likely seeds. The season race to the ATP and WTA Finals
when ESPN lists it. Stdlib only; rebuilt by the hourly site build. AGATE_OFFLINE=1 builds the shell without fetching.
"""
import datetime as dt, os, re, sys, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "agatekit"))
sys.path.insert(0, HERE)
from kit import *  # noqa
from lead import EVENTS  # noqa
import unitedcup  # noqa
HERE = os.path.dirname(os.path.abspath(__file__))   # after the kit import, which has its own HERE

D, DAY = dt.date, dt.timedelta(days=1)
AO_FIRST, AO_MAIN, AO_LAST = D(2027, 1, 11), D(2027, 1, 17), D(2027, 1, 31)   # qualifying from Jan. 11
AO_BEFORE = TODAY < AO_MAIN and TODAY >= AO_FIRST - dt.timedelta(days=60)     # the Open's glance and likely seeds
LEAD_ON = TODAY <= max(e["last"] for e in EVENTS) + DAY                       # the run to Melbourne

# Scoreboards: the past week and tomorrow (this week's events), next Monday (next week's), every day of the
# run to Melbourne once it starts, and every day of the Open while it is on.
want = set(days(TODAY - 6 * DAY, TODAY + DAY))
want.add(TODAY + (7 - TODAY.weekday()) * DAY)
lead_espn = [e for e in EVENTS if e["espn"]]
if lead_espn and min(e["first"] for e in lead_espn) - DAY <= TODAY <= AO_LAST + 14 * DAY:
    want |= set(days(min(e["first"] for e in lead_espn), min(max(e["last"] for e in lead_espn), TODAY + DAY)))
if AO_FIRST <= TODAY <= AO_LAST + 3 * DAY:
    want |= set(days(AO_FIRST, min(AO_LAST, TODAY + DAY)))
REQ = {"rk|atp": SITE + "tennis/atp/rankings", "rk|wta": SITE + "tennis/wta/rankings"}
for tour in ("atp", "wta"):
    for d in sorted(want):
        REQ[f"sb|{tour}|{ymd(d)}"] = f"{SITE}tennis/{tour}/scoreboard?dates={ymd(d)}"
RES = fetch_all(REQ)
NEXT_MON = ymd(TODAY + (7 - TODAY.weekday()) * DAY)


def nkey(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return " ".join(sorted(re.findall(r"[a-z]+", s)))


def pts(v):
    try: return f"{int(round(float(v))):,}"
    except (TypeError, ValueError): return str(v or "")


def flag_of(a):
    f = a.get("flag")
    if isinstance(f, dict) and f.get("alt"): return f["alt"]
    cc = a.get("citizenshipCountry") or a.get("citizenship") or ""
    if isinstance(cc, dict): return cc.get("abbreviation") or cc.get("name") or ""
    return cc if isinstance(cc, str) else ""


# Rankings: the main list per tour, plus a race list if ESPN gives one.
RANK, RANKS, RACE = {}, {}, {}
for tour in ("atp", "wta"):
    lists = (RES.get(f"rk|{tour}") or {}).get("rankings") or []
    if lists: print(f"  {tour} ranking lists: " + "; ".join(str(l.get("name") or l.get("type") or "?") for l in lists))
    main = next((l for l in lists if "race" not in str(l.get("name", "")).lower()), lists[0] if lists else {})
    RANKS[tour] = main.get("ranks") or []
    for r in RANKS[tour]:
        a = r.get("athlete") or {}
        RANK[(tour, nkey(a.get("displayName") or a.get("shortName")))] = (r.get("current"), flag_of(a), r.get("points"))
    race = next((l for l in lists if "race" in str(l.get("name", "")).lower()), None)
    if race and race.get("ranks"): RACE[tour] = race["ranks"]


def round_key(name):
    n = (name or "").lower()
    if "qual" in n: return 0
    for i, k in enumerate(("1st", "2nd", "3rd", "4th")):
        if k in n or f"round {i + 1}" in n or n == f"r{i + 1}": return i + 1
    if "round of 128" in n: return 1
    if "round of 64" in n: return 2
    if "round of 32" in n: return 3
    if "round of 16" in n: return 4
    if "quarter" in n: return 5
    if "semi" in n: return 6
    if "final" in n: return 7
    return 8


ROUND_NAME = {1: "First round", 2: "Second round", 3: "Third round", 4: "Fourth round",
              5: "Quarterfinals", 6: "Semifinals", 7: "Final"}


def player(c):
    a = c.get("athlete") or c.get("roster") or {}
    nm = a.get("shortName") or a.get("displayName") or c.get("displayName") or "TBD"
    sd = c.get("seed") or ""
    return dict(name=nm, flag=flag_of(a), seed=str(sd), win=bool(c.get("winner")),
                sets=[(num(ls.get("value")), num(ls.get("tiebreak"))) for ls in c.get("linescores", []) or []])


def score_str(w, l):
    out = []
    for i, (a, tb) in enumerate(w["sets"]):
        b = l["sets"][i][0] if i < len(l["sets"]) else None
        if a is None or b is None: continue
        s = f"{a}-{b}"
        ltb = l["sets"][i][1] if i < len(l["sets"]) else None
        t = min(x for x in (tb, ltb) if x is not None) if (tb is not None or ltb is not None) else None
        if t is not None and {a, b} in ({7, 6}, {6, 7}): s += f"({t})"
        out.append(s)
    return " ".join(out)


def pn(p):
    sd = f' <span class="seed">({e_(p["seed"])})</span>' if p["seed"] else ""
    fl = f' <span class="note">{e_(p["flag"])}</span>' if p["flag"] else ""
    return e_(p["name"]) + sd + fl


def clean(nm):
    return re.split(r"\s+(?:presented by|powered by|supported by)\s+", nm, flags=re.I)[0].strip()


# Every singles match ESPN lists, by event: key -> dict(name, lead, first, last, draws={draw: {id: match}}, next=bool)
EVS = {}
for key, data in RES.items():
    if not key.startswith("sb|") or not data: continue
    _, tour, day = key.split("|")
    for ev in data.get("events", []) or []:
        nm = ev.get("name") or ev.get("shortName") or ""
        low = nm.lower()
        L = next((x for x in EVENTS if x["espn"] and any(w in low for w in x["espn"])), None)
        k = L["key"] if L else ("ao" if "australian open" in low else re.sub(r"[^a-z0-9]", "", clean(low)))
        e = EVS.setdefault(k, dict(key=k, name=L["name"] if L else clean(nm), lead=L, first=None, last=None, draws={}, seen=set()))
        e["seen"].add(day)
        for f, fn in (("first", min), ("last", max)):
            v = ev.get("date" if f == "first" else "endDate")
            if v:
                d = when(v).date()
                e[f] = d if e[f] is None else fn(e[f], d)
        groups = ev.get("groupings") or [{"grouping": {"displayName": ""}, "competitions": ev.get("competitions", [])}]
        for gp in groups:
            gname = ((gp.get("grouping") or {}).get("displayName") or "").lower()
            if "doubles" in gname or "mixed" in gname: continue
            draw = "Men" if tour == "atp" else "Women"
            for c in gp.get("competitions", []) or []:
                rname = (c.get("round") or {}).get("displayName") or (c.get("type") or {}).get("text") or ""
                if "qual" in ((c.get("type") or {}).get("text") or "").lower() or round_key(rname) == 0: continue
                st = (c.get("status") or {}).get("type") or {}
                ps = [player(x) for x in sorted(c.get("competitors", []) or [], key=lambda x: x.get("order", 0))]
                if len(ps) != 2: continue
                state = st.get("state")
                tbd = sum(p["name"] == "TBD" for p in ps)
                # ESPN can list an unplayed bracket slot as final; only a match with both players and a winner is a result.
                if state == "post" and (tbd or not any(p["win"] for p in ps)): state = "pre"
                w = when(c["date"]) if c.get("date") else None
                # A time of midnight Eastern (11 p.m. here) is ESPN's stand-in for a match with no time yet.
                tba = bool(w and w.hour == 23 and w.minute == 0)
                e["draws"].setdefault(draw, {})[c.get("id")] = dict(
                    ps=ps, state=state, detail=st.get("shortDetail") or st.get("detail") or "", tbd=tbd, tba=tba,
                    day=(w.date() + DAY if tba else w.date()) if w else None,
                    when=w, rk=round_key(rname), rname=rname, tv=tv(c))


def dates_of(first, last):
    if not first: return ""
    if not last or last == first: return wmd(first)
    return f"{md(first)}-{last.day}" if first.month == last.month else f"{md(first)} - {md(last)}"


def match_line(m, show_time=True):
    a, b = m["ps"]
    data = e_(a["name"] + " " + b["name"])
    if m["state"] == "post":
        w, l = (a, b) if a["win"] or not b["win"] else (b, a)
        extra = f' <span class="note">({e_(m["detail"])})</span>' if re.search(r"ret|w/o|walkover|default", m["detail"], re.I) else ""
        return f'<div class="g" data-t="{data}">{pn(w)} d. {pn(l)}, {e_(score_str(w, l))}{extra}</div>'
    if m["state"] == "in":
        return f'<div class="ln g" data-t="{data}"><span>{pn(a)} vs. {pn(b)} {e_(score_str(a, b))}</span><span class="live">Live</span></div>'
    t = ("Time TBA" if m.get("tba") else tstr(m["when"])) if m["when"] and show_time else ""
    tvs = f' <span class="note">{e_(m["tv"])}</span>' if m["tv"] else ""
    return f'<div class="ln g" data-t="{data}"><span>{pn(a)} vs. {pn(b)}{tvs}</span><span>{e_(t)}</span></div>'


def champions(e):
    out = []
    if e["key"] == "uc": return out
    for draw, ms in sorted(e["draws"].items()):
        fin = [m for m in ms.values() if m["rk"] == 7 and m["state"] == "post"]
        if fin:
            a, b = fin[0]["ps"]
            w, l = (a, b) if a["win"] or not b["win"] else (b, a)
            out.append((draw, w, l, score_str(w, l)))
    return out


def field_table(title, names, tour, cap=None):
    rows = []
    for nm in names:
        r = RANK.get((tour, nkey(nm)))
        rows.append((r[0] if r and r[0] else 9999, nm, r[1] if r else ""))
    rows.sort(key=lambda x: (x[0], x[1]))
    shown = rows[:cap] if cap else rows
    body = [[str(r) if r < 9999 else "", e_(n), e_(f)] for r, n, f in shown]
    more = len(rows) - len(shown)
    t = table(f"{title} ({len(rows)} named)" if not cap or not more else f"{title}: top {len(shown)} of {len(rows)}", ["Rk", "Player", ""], body, "rank")
    return t


def sched_block(L, printing=False):
    """The published schedule, by Central-time day, from today on. In print, the next two days that have play."""
    rows = []
    for loc, ahead, city, what in L.get("sched") or []:
        ct = dt.datetime.strptime(loc, "%Y-%m-%d %H:%M") - dt.timedelta(hours=ahead)
        if ct.date() >= TODAY: rows.append((ct, city, what))
    if not rows: return ""
    rows.sort(key=lambda r: r[0])
    out, dates = [], sorted({r[0].date() for r in rows})
    for d in dates[: (2 if printing else None)]:
        body = "".join(f'<div class="ln g" data-t="{e_(what)}"><span>{e_(what)}'
                       + (f' <span class="note">{e_(city)}</span>' if city else "") + f'</span><span>{e_(tstr(ct))}</span></div>'
                       for ct, city, what in rows if ct.date() == d)
        out.append(blk(f"Schedule, {wmd(d)}", body))
    return "".join(out)


UC_L = next((x for x in EVENTS if x["key"] == "uc"), None)
UC = None
if UC_L and UC_L["first"] - 40 * DAY <= TODAY <= UC_L["last"] + 10 * DAY:
    try:
        UC = unitedcup.build(UC_L)
        print(" ", UC["log"])
    except Exception as ex:
        print("  United Cup build failed:", repr(ex)[:200])


def uc_section(L, printing):
    """The United Cup inside the Tennis Agate: standings, schedule, knockout, results and teams; its own PDF has more."""
    pairs = [("Dates", dates_of(L["first"], L["last"])), ("Where", e_(L["where"])), ("Holders", e_(L["holders"])),
             ("U.S. TV", e_(L["tv"]))]
    if not printing: pairs.append(("Print", '<a href="united-cup.pdf">The United Cup Agate, one page (PDF)</a>'))
    parts = [facts("The event", pairs)]
    if printing:
        return "".join(parts + UC["standings_print"]) + sched_block(L, True)
    w = UC["web"]
    return "".join(parts + w["standings"] + w["schedule"] + [w["ko"]] + w["results"] + w["teams"])


def event_section(e, L, printing=False):
    """One event: facts, then (once ESPN has its draws) live and next matches and results by round;
    before that, the announced field by ranking. printing keeps it short for the one-page PDF."""
    if L and L["key"] == "uc" and UC and not (e or {}).get("draws"): return uc_section(L, printing)
    name = (L or {}).get("name") or e["name"]
    first = (L or {}).get("first") or (e or {}).get("first")
    last = (L or {}).get("last") or (e or {}).get("last")
    pairs = [("Dates", dates_of(first, last))]
    if L:
        pairs.append(("Where", e_(L["where"])))
        pairs.append(("Event", e_(L["what"])))
        if L.get("holders"): pairs.append(("Holders", e_(L["holders"])))
        if L.get("tv"): pairs.append(("U.S. TV", e_(L["tv"])))
    for draw, w, l, sc in champions(e or {"draws": {}, "key": ""}):
        pairs.append((f"{draw}'s champion", f"{pn(w)} d. {pn(l)}, {e_(sc)}"))
    parts = [facts("The event", pairs)]
    if L and L.get("sched"): parts.append(sched_block(L, printing))
    draws = (e or {}).get("draws") or {}
    if draws:
        allm = [(d, m) for d, ms in draws.items() for m in ms.values()]
        live = [x for x in allm if x[1]["state"] == "in"]
        pre = [x for x in allm if x[1]["state"] == "pre" and x[1]["day"] and x[1]["day"] >= TODAY and x[1]["tbd"] < 2]
        nd = min((m["day"] for _, m in pre), default=None)
        nxt = sorted([x for x in pre if x[1]["day"] == nd], key=lambda x: (x[1]["tba"], x[1]["when"]))
        two = len(draws) > 1
        if live or nxt:
            body = "".join(match_line(m) for _, m in live)
            body += "".join((f'<div class="note">{e_(d)}</div>' if two else "") + match_line(m) for d, m in nxt[: (8 if printing else 40)])
            title = "Live now" if not nd else ("Live, then the order of play for " if live else "Order of play, ") + wmd(nd)
            parts.append(blk(title, body))
        for draw in sorted(draws):
            ms = [m for m in draws[draw].values() if m["state"] == "post"]
            rks = sorted({m["rk"] for m in ms}, reverse=True)
            for i, rk in enumerate(rks):
                if printing and i > 0: break
                rm = sorted([m for m in ms if m["rk"] == rk], key=lambda m: m["when"] or NOW)
                rn = ROUND_NAME.get(rk) or (rm[0]["rname"] if rm and rm[0]["rname"] else "Matches")
                head = f"{draw}'s singles: {rn}" if e["key"] != "uc" else f"{draw}: {rn}"
                parts.append(blk(head, "".join(match_line(m) for m in rm[: (6 if printing else 64)])))
    elif L:
        if L.get("groups"):
            rows = []
            for g, city, teams in L["groups"]:
                for i, (nat, man, wom) in enumerate(teams):
                    rows.append([e_(g) if i == 0 else "", e_(nat), e_(man), e_(wom)])
            parts.append(table("Groups: A, C, E in Perth; B, D, F in Sydney", ["Grp", "Nation", "Man", "Woman"], rows))
            parts.append(facts("Schedule", [(k, e_(v)) for k, v in L["schedule"]]))
        if L.get("teams"):
            parts.append(facts("Teams (men; women)", [(t, e_(p)) for t, p in L["teams"]]))
        cap = 10 if printing else None
        if L.get("men"): parts.append(field_table("Men's field" if L["key"] != "six" else "The six", L["men"], "atp", cap))
        if L.get("women"): parts.append(field_table("Women's field", L["women"], "wta", cap))
    return "".join(parts)


# ---- sections -------------------------------------------------------------------------------
SECTIONS, PRINT = [], []
glance = facts("Australian Open 2027", [
    ("Where", "Melbourne Park, Melbourne"),
    ("Qualifying", "Jan. 11-16"),
    ("Draw", "Thu., Jan. 14"),
    ("Main draw", "Sun., Jan. 17 - Sun., Jan. 31"),
    ("Sessions", "Outside courts from 6 p.m. and show courts from 7 p.m. the evening before; night session from 2 a.m."),
    ("Women's final", "Sat., Jan. 30"),
    ("Men's final", "Sun., Jan. 31"),
    ("TV", "ESPN networks, ESPN+"),
    ("2026 men's final", "Carlos Alcaraz d. Novak Djokovic"),
    ("2026 women's final", "Elena Rybakina d. Aryna Sabalenka")])
if AO_BEFORE:
    SECTIONS.append(("glance", "The Australian Open", glance)); PRINT.append(SECTIONS[-1])

# The run to Melbourne: one schedule list, grouped by week.
if LEAD_ON:
    groups = [("December exhibitions", D(2026, 12, 1), D(2026, 12, 31)), ("First week of January", D(2027, 1, 1), D(2027, 1, 10)),
              ("The week before the Open", D(2027, 1, 11), D(2027, 1, 16))]
    blocks = []
    for title, a, b in groups:
        lines = []
        for L in EVENTS:
            if not (a <= L["last"] <= b) or (TODAY > L["last"] + DAY and not L.get("result")): continue
            e = EVS.get(L["key"])
            won = "; ".join(f"{d}: {w['name']}" for d, w, l, sc in champions(e)) if e else ""
            hol = f" Holders: {e_(L['holders'])}." if L.get("holders") and L.get("brief") else ""
            lines.append(f'<div class="fact g" data-t="{e_(L["name"])}">{run_in(L["name"])} {e_(dates_of(L["first"], L["last"]))}, '
                         f'{e_(L["city"])}. {e_(L["what"])}.{hol}'
                         + (f" Champions: {e_(won)}." if won else "") + (f" Result: {e_(L['result'])}." if L.get("result") else "") + "</div>")
        if title.startswith("December"):
            lines.append('<div class="fact g" data-t="Hopman Cup">' + run_in("Hopman Cup:") +
                         " not on the road to Melbourne; it has been a July event in Bari, Italy, since 2025.</div>")
        if lines: blocks.append(blk(title, "".join(lines)))
    if blocks:
        SECTIONS.append(("road", "The Road to Melbourne", "".join(blocks))); PRINT.append(SECTIONS[-1])

# This week's events from ESPN (any tour event with a match in the past week, today or tomorrow, or under way today),
# then the coming lead-in events that ESPN does not list yet, in date order.
week_days = {ymd(d) for d in days(TODAY - 6 * DAY, TODAY + DAY)}
shown = set()
cards = []  # (sort date, key, title, page html, print html, near)
for k, e in EVS.items():
    if k == "ao" and TODAY < AO_MAIN: continue
    has = any(m["when"] and TODAY - 2 * DAY <= m["when"].date() <= TODAY + DAY for ms in e["draws"].values() for m in ms.values())
    on = e["first"] and e["last"] and e["first"] <= TODAY <= e["last"]
    if not (has or on) or not (e["seen"] & week_days): continue
    L = e["lead"]
    first = (L or {}).get("first") or e["first"] or TODAY
    if L and TODAY > L["last"] + DAY and not has: continue
    shown.add(k)
    big = sum(len(ms) for ms in e["draws"].values()) > 60
    if big:   # a major: one section per draw
        for draw in sorted(e["draws"]):
            sub = dict(e, draws={draw: e["draws"][draw]})
            cards.append((first, f"{k}-{draw.lower()}", f"{e['name']}: {draw}'s Singles", event_section(sub, L), event_section(sub, L, True), True))
    else:
        cards.append((first, k, e["name"] if not L else L["name"], event_section(e, L), event_section(e, L, True), True))
for L in EVENTS:
    if L["key"] in shown or L.get("brief") or TODAY > L["last"] + DAY: continue
    near = L["first"] - 7 * DAY <= TODAY
    cards.append((L["first"], L["key"], L["name"], event_section(EVS.get(L["key"]), L), event_section(EVS.get(L["key"]), L, True), near))
cards.sort(key=lambda c: c[0])
for first, k, title, html_, phtml, near in cards:
    SECTIONS.append((f"ev-{k}", title, html_))
    if near: PRINT.append((f"ev-{k}", title, phtml))

# Next week, from ESPN's scoreboard for next Monday: events not already here.
nxt = [e for k, e in EVS.items() if NEXT_MON in e["seen"] and k not in shown and not (e["lead"] and e["lead"]["key"] in {c[1] for c in cards})]
if nxt:
    lines = "".join(f'<div class="fact g" data-t="{e_(e["name"])}">' + (f'{run_in(e["name"])} {e_(dates_of(e["first"], e["last"]))}' if e["first"] else e_(e["name"])) + "</div>" for e in nxt)
    SECTIONS.append(("next", "Next Week", blk("On the tours next week", lines))); PRINT.append(SECTIONS[-1])

if not cards and not nxt and not LEAD_ON and not AO_BEFORE:
    SECTIONS.append(("week", "This Week", note("Off the tours", "ESPN lists no ATP or WTA events this week.")))

# The Australian Open's likely seeds, before its draw.
if AO_BEFORE:
    seeds, pseeds = [], []
    for tour in ("atp", "wta"):
        rows = [[str(r.get("current", "")), e_((r.get("athlete") or {}).get("displayName") or ""), e_(flag_of(r.get("athlete") or {})),
                 e_(pts(r.get("points")))] for r in RANKS[tour][:32]]
        if rows:
            lab = f"{'ATP' if tour == 'atp' else 'WTA'} top 32: the likely seeds"
            seeds.append(table(lab, ["", "Player", "", "Pts"], rows, "rank"))
            pseeds.append(table(f"{'ATP' if tour == 'atp' else 'WTA'} top 16", ["", "Player", "", "Pts"], rows[:16], "rank"))
    if seeds:
        SECTIONS.append(("seeds", "Australian Open: The Likely Seeds", "".join(seeds)))
        PRINT.append(("seeds", "Australian Open: The Likely Seeds", "".join(pseeds)))

# Before Melbourne: once the Open is on, the lead-in champions in one list.
if AO_MAIN <= TODAY <= AO_LAST + 3 * DAY:
    won = []
    for L in EVENTS:
        e = EVS.get(L["key"])
        for d, w, l, sc in champions(e) if e else []:
            won.append(f'<div class="g" data-t="{e_(w["name"])}">{e_(L["name"])}, {d.lower()}: {pn(w)} d. {pn(l)}, {e_(sc)}</div>')
    if won:
        SECTIONS.append(("before", "Before Melbourne", blk("Champions", "".join(won)))); PRINT.append(SECTIONS[-1])

# The season race.
if RACE:
    parts = []
    for tour, ranks in RACE.items():
        rows = [[str(r.get("current", "")), e_((r.get("athlete") or {}).get("displayName") or ""), e_(flag_of(r.get("athlete") or {})),
                 e_(pts(r.get("points")))] for r in ranks[:16]]
        parts.append(table(f"Race to the {'ATP' if tour == 'atp' else 'WTA'} Finals", ["", "Player", "", "Pts"], rows, "rank"))
    SECTIONS.append(("race", "The Race to the Finals", "".join(parts))); PRINT.append(SECTIONS[-1])

kicker = "The Agate Page · ATP and WTA tours" + (", the road to Melbourne" if LEAD_ON else "")
page(HERE, "The Tennis Agate", kicker, SECTIONS,
     "Source: ESPN, the ATP, the WTA and the tournaments; United Cup results from Wikipedia's tournament page.",
     filter_hint="Find a player…", pdf="tennis-agate", pdf_sections=PRINT)
if UC:  # The United Cup's own one-page PDF, linked from its section.
    import pdf as pdfmod
    try:
        pdfmod.make(HERE, "united-cup", "The United Cup Agate", "The Agate Page · Perth and Sydney · all times Central",
                    UC["print_sections"], "nicholasncarr.com/tennis/united-cup.pdf")
    except Exception as ex:
        print("  United Cup PDF failed:", str(ex)[:200])
