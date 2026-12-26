"""The United Cup, for the Tennis Agate and its own one-page PDF (tennis/united-cup.pdf).

ESPN's tennis feed does not carry the United Cup, so ties, lineups, results and rosters come from the
tournament's Wikipedia page (its "United Cup box 2" and entries tables), read through Wikipedia's API on
each hourly build. The schedule and groups are in lead.py. If the page can't be read, the PDF still has
the groups, the teams from lead.py and the schedule.
"""
import datetime as dt, re, unicodedata
from kit import get, e_, blk, table, run_in, wmd, tstr, TODAY, NOW, OFFLINE  # noqa

WIKI = "https://en.wikipedia.org/w/api.php?action=parse&page={}_United_Cup&prop=wikitext&format=json&formatversion=2"
ALIAS = {"czech republic": "Czechia", "usa": "United States", "united states of america": "United States", "gbr": "Great Britain",
         "great britain": "Great Britain", "sui": "Switzerland", "swi": "Switzerland", "cze": "Czechia", "ger": "Germany",
         "pol": "Poland", "ita": "Italy", "can": "Canada", "den": "Denmark", "cro": "Croatia", "kaz": "Kazakhstan",
         "gre": "Greece", "hun": "Hungary", "fra": "France", "aus": "Australia", "bel": "Belgium", "esp": "Spain",
         "arg": "Argentina", "gbn": "Great Britain"}


def nation(s):
    s = re.sub(r"\[\[|\]\]|\{\{|\}\}", "", s or "").strip()
    return ALIAS.get(s.lower(), s)


def fold(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


# ---- reading the wikitext ---------------------------------------------------------------------
def templates(text, name):
    """Every {{name ...}} in text, as its inner text, with nested templates kept whole."""
    out, i = [], 0
    pat = re.compile(r"\{\{\s*" + re.escape(name) + r"\b", re.I)
    while True:
        m = pat.search(text, i)
        if not m: return out
        depth, j = 0, m.start()
        while j < len(text) - 1:
            two = text[j:j + 2]
            if two == "{{": depth += 1; j += 2; continue
            if two == "}}":
                depth -= 1; j += 2
                if depth == 0: break
                continue
            j += 1
        out.append(text[m.end():j - 2]); i = j


def split_top(s):
    """Split a template's inside at | signs that are not inside [[ ]] or {{ }}."""
    parts, depth, cur, i = [], 0, "", 0
    while i < len(s):
        two = s[i:i + 2]
        if two in ("{{", "[["): depth += 1; cur += two; i += 2; continue
        if two in ("}}", "]]"): depth -= 1; cur += two; i += 2; continue
        if s[i] == "|" and depth == 0: parts.append(cur); cur = ""; i += 1; continue
        cur += s[i]; i += 1
    parts.append(cur)
    return parts


def params(inner):
    named, pos = {}, []
    for p in split_top(inner)[1:]:
        m = re.match(r"\s*([A-Za-z][\w ]*?)\s*=(.*)$", p, re.S)
        if m and not p.strip().startswith(("[[", "{{")): named[m.group(1).strip()] = m.group(2).strip()
        else: pos.append(p.strip())
    return named, pos


def link_text(s):
    m = re.search(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", s or "")
    if not m: return (s or "").strip()
    return (m.group(2) or re.sub(r"\s*\([^)]*\)$", "", m.group(1))).strip()


def set_val(v):
    v = (v or "").strip()
    if not re.match(r"^\d+(\.\d+)?$", v): return None
    if "." in v:
        g, d = v.split(".")
        return int(g), int((d + "0")[:2])
    return int(v), None


def rubber(inner):
    """One TennisMatch3: players and sets for each side, who won, and whether it is mixed doubles."""
    side, players, sets = 0, {1: [], 2: []}, {1: [], 2: []}
    for p in split_top(inner)[1:]:
        m = re.match(r"\s*T([12])P[12]\s*=(.*)$", p, re.S)
        if m:
            side = int(m.group(1)); nm = link_text(m.group(2))
            if nm: players[side].append(nm)
            continue
        if re.match(r"\s*mtb\s*=", p) or side == 0: continue
        sets[side].append(set_val(p))
    pairs = [(a, b) for a, b in zip(sets[1], sets[2]) if a and b]
    won = {1: sum(1 for a, b in pairs if a[0] > b[0]), 2: sum(1 for a, b in pairs if b[0] > a[0])}
    winner = 1 if won[1] >= 2 else 2 if won[2] >= 2 else 0
    return dict(p1=players[1], p2=players[2], sets=pairs, winner=winner, mixed=len(players[1]) > 1 or len(players[2]) > 1)


def score_str(r, first):
    """The rubber's score from the side `first` (1 or 2), with tiebreak points for the side that lost the tiebreak."""
    out = []
    for a, b in r["sets"]:
        x, y = (a, b) if first == 1 else (b, a)
        s = f"{x[0]}-{y[0]}"
        tb = [t for t in (x[1], y[1]) if t is not None]
        if tb: s += f"({tb[0]})"
        out.append(s)
    return " ".join(out)


def parse(text):
    ties = []
    for inner in templates(text, "United Cup box 2"):
        named, _ = params(inner)
        rubbers = [rubber(templates(named.get(k, ""), "TennisMatch3")[0] if templates(named.get(k, ""), "TennisMatch3") else "")
                   for k in ("R1", "R2", "R3")]
        s1, s2 = named.get("score1", "").strip(), named.get("score2", "").strip()
        ties.append(dict(t1=nation(named.get("team1", "")), t2=nation(named.get("team2", "")), date=named.get("date", "").strip(),
                         s1=int(s1) if s1.isdigit() else None, s2=int(s2) if s2.isdigit() else None, rubbers=rubbers))
    rosters = {}
    for row in re.split(r"\n\|-|\|-\s*\n", text):
        m = re.search(r"\{\{flagg\|[^{}]*\|([^|{}]+)\}\}", row)
        if not m or "sortname" not in row: continue
        names = []
        for t in re.finditer(r"\{\{(sortname|sort)\|([^{}]*)\}\}", row):
            ps = [x for x in t.group(2).split("|") if "=" not in x]
            if t.group(1) == "sort": names.append(None if ps[-1].strip() in ("—", "-", "") else (ps[-1].strip(), ps[-1].split()[-1]))
            else: names.append((f"{ps[0].strip()} {ps[1].strip()}", (ps[3] if len(ps) > 3 and ps[3].strip() else ps[1]).strip()))
        if len(names) >= 6:
            men = [n for n in (names[0], names[2], names[4]) if n]
            women = [n for n in (names[1], names[3], names[5]) if n]
            rosters[nation(m.group(1))] = dict(men=men, women=women)
    return ties, rosters


# ---- building the sections ------------------------------------------------------------------
def tie_done(t):
    return t["s1"] is not None and t["s2"] is not None and max(t["s1"], t["s2"]) >= 2


def build(L):
    """Returns dict(web=[blocks for the Tennis Agate's United Cup section], print_sections=[(id, title, html)] for
    the United Cup PDF, tennis_print=[short blocks for the Tennis Agate PDF], log=str)."""
    year = L["first"].year
    data = None if OFFLINE else get(WIKI.format(year))
    text = ((data or {}).get("parse") or {}).get("wikitext") or ""
    ties, rosters = parse(text) if text else ([], {})
    groups = L["groups"]
    gof = {nat: g for g, city, teams in groups for nat, _, _ in teams}
    cityof = {g: city for g, city, _ in groups}
    surname = {}
    for nat, r in rosters.items():
        for full, last in r["men"] + r["women"]: surname[fold(full)] = last
    def sn(full):
        return surname.get(fold(full)) or (full.split()[-1] if full else "")
    sexof = {}
    for nat, r in rosters.items():
        for full, _ in r["men"]: sexof[fold(full)] = "Men"
        for full, _ in r["women"]: sexof[fold(full)] = "Women"

    group_ties = [t for t in ties if t["t1"] in gof and t["t2"] in gof and gof[t["t1"]] == gof[t["t2"]]]
    ko_ties = [t for t in ties if t not in group_ties]

    # Tie scores from the rubbers when the page has not filled in the tie's own score yet.
    for t in ties:
        if t["s1"] is None or t["s2"] is None:
            w1 = sum(1 for r in t["rubbers"] if r["winner"] == 1); w2 = sum(1 for r in t["rubbers"] if r["winner"] == 2)
            if w1 or w2: t["s1"], t["s2"] = w1, w2

    # Standings.
    st = {nat: dict(tw=0, tl=0, mw=0, ml=0, sw=0, sl=0) for nat in gof}
    for t in group_ties:
        for r in t["rubbers"]:
            if not r["winner"]: continue
            for side, nat in ((1, t["t1"]), (2, t["t2"])):
                st[nat]["mw" if r["winner"] == side else "ml"] += 1
                for a, b in r["sets"]:
                    mine, theirs = (a, b) if side == 1 else (b, a)
                    st[nat]["sw" if mine[0] > theirs[0] else "sl"] += 1
        if tie_done(t):
            win, lose = (t["t1"], t["t2"]) if t["s1"] > t["s2"] else (t["t2"], t["t1"])
            st[win]["tw"] += 1; st[lose]["tl"] += 1
    played = sum(1 for t in group_ties if tie_done(t))
    stand_blocks, stand_print = [], []
    order = sorted(groups, key=lambda g: (g[1] != "Perth", g[0]))
    for g, city, teams in order:
        seed = [n for n, _, _ in teams]
        nats = sorted(seed, key=lambda n: (-st[n]["tw"], -st[n]["mw"], -(st[n]["sw"] - st[n]["sl"]), seed.index(n))) if played else seed
        rows = [[f"{i + 1}.&nbsp;" if played else "", e_(n), f'{st[n]["tw"]}-{st[n]["tl"]}', f'{st[n]["mw"]}-{st[n]["ml"]}',
                 f'{st[n]["sw"]}-{st[n]["sl"]}'] for i, n in enumerate(nats)]
        tb = table(f"Group {g} · {city}", ["", "Nation", "Ties", "Matches", "Sets"], rows, "rank")
        stand_blocks.append(tb); stand_print.append(tb)

    # Results, newest first, one block per tie.
    def tie_block(t, label):
        head = f'{t["t1"]} {t["s1"]}, {t["t2"]} {t["s2"]}' if t["s1"] is not None else f'{t["t1"]} v {t["t2"]}'
        lines = []
        for r in t["rubbers"]:
            if not r["p1"] or not r["p2"] or not r["sets"]: continue
            kind = "Mixed" if r["mixed"] else sexof.get(fold(r["p1"][0])) or sexof.get(fold(r["p2"][0])) or "Singles"
            n1 = "/".join(sn(p) for p in r["p1"]); n2 = "/".join(sn(p) for p in r["p2"])
            if r["winner"]:
                w, l = (n1, n2) if r["winner"] == 1 else (n2, n1)
                txt = f"{w} d. {l}, {score_str(r, r['winner'])}"
            else:
                txt = f"{n1} v {n2}, {score_str(r, 1)} (in play)"
            lines.append(f'<div class="fact g" data-t="{e_(t["t1"] + " " + t["t2"] + " " + n1 + " " + n2)}">{run_in(kind)} {e_(txt)}</div>')
        title = f"{head} · {label}" if label else head
        return blk(title, "".join(lines) or '<div class="note">Lineups to come.</div>')
    def tdate(t):
        try: return dt.datetime.strptime(t["date"], "%d %B %Y").date()
        except Exception: return None
    res = [t for t in group_ties if t["s1"] is not None]
    res.sort(key=lambda t: (tdate(t) or dt.date.min), reverse=True)
    result_blocks = [tie_block(t, f'Group {gof[t["t1"]]}') for t in res]

    # Knockout: the page lists the quarterfinals, semifinals and final in that order.
    ko_labels = ["Quarterfinal 1", "Quarterfinal 2", "Quarterfinal 3", "Quarterfinal 4", "Semifinal", "Semifinal", "Final"]
    slots = ["Group A winner v best Perth runner-up", "Group C winner v Group E winner", "Group B winner v best Sydney runner-up",
             "Group D winner v Group F winner", "Winners of QF2 and QF3", "Winners of QF1 and QF4", "Winners of the semifinals"]
    ko_lines, ko_result_blocks = [], []
    for i, lab in enumerate(ko_labels):
        t = ko_ties[i] if i < len(ko_ties) else None
        if t and t["t1"] and t["t2"]:
            txt = f'{t["t1"]} {t["s1"]}, {t["t2"]} {t["s2"]}' if t["s1"] is not None else f'{t["t1"]} v {t["t2"]}'
            if t["s1"] is not None: ko_result_blocks.append(tie_block(t, lab))
        else:
            txt = slots[i]
        ko_lines.append(f'<div class="fact g" data-t="{e_(txt)}">{run_in(lab)} {e_(txt)}</div>')
    ko_block = blk("Quarterfinals, semifinals, final", "".join(ko_lines))

    # Schedule from lead.py, in Central time, from today on, leaving out ties that are finished.
    done_pairs = {frozenset((t["t1"], t["t2"])) for t in ties if tie_done(t)}
    rows = []
    for loc, ahead, city, what in L.get("sched") or []:
        ct = dt.datetime.strptime(loc, "%Y-%m-%d %H:%M") - dt.timedelta(hours=ahead)
        nats = re.match(r"(.+?) v (.+?) \(Group", what)
        if nats and frozenset((nats.group(1), nats.group(2))) in done_pairs: continue
        q = re.match(r"Quarterfinal (\d)", what)
        if q and int(q.group(1)) <= len(ko_ties):
            t = ko_ties[int(q.group(1)) - 1]
            if t["t1"] and t["t2"]:
                if tie_done(t): continue
                what = f"Quarterfinal {q.group(1)}: {t['t1']} v {t['t2']}"
        if ct.date() >= TODAY: rows.append((ct, city, what))
    rows.sort(key=lambda r: r[0])
    def sched_blocks(limit, prefix=""):
        out = []
        for d in sorted({r[0].date() for r in rows})[:limit]:
            body = "".join(f'<div class="ln g" data-t="{e_(w)}"><span>{e_(w)} <span class="note">{e_(c)}</span></span><span>{e_(tstr(ct))}</span></div>'
                           for ct, c, w in rows if ct.date() == d)
            out.append(blk(prefix + wmd(d), body))
        return out

    # Teams: the page's rosters, or the top man and woman from lead.py.
    team_blocks, team_print = [], []
    for g, city, teams in order:
        lines, plines = [], []
        for nat, man, wom in teams:
            r = rosters.get(nat)
            men = [f for f, _ in r["men"]] if r else [man]
            women = [f for f, _ in r["women"]] if r else [wom]
            lines.append(f'<div class="fact g" data-t="{e_(nat + " " + " ".join(men + women))}">{run_in(nat)} {e_(", ".join(men))}; {e_(", ".join(women))}</div>')
            plines.append(f'<div class="fact">{run_in(nat)} {e_(", ".join(sn(x) for x in men))}; {e_(", ".join(sn(x) for x in women))}</div>')
        team_blocks.append(blk(f"Group {g} · {city}", "".join(lines)))
        team_print.append(blk(f"Group {g} · {city}", "".join(plines)))

    facts_pairs = [("Dates", "Jan. 1-10 (from 8 p.m. Dec. 31 here)"), ("Where", "RAC Arena, Perth; Ken Rosewall Arena, Sydney"),
                   ("Holders", "Poland"), ("U.S. TV", "Tennis Channel"),
                   ("Ties", "a men's singles, a women's singles and a mixed doubles"),
                   ("Quarterfinals", "the six group winners and the best runner-up in each city"),
                   ("Results", "Wikipedia's United Cup page, read every hour")]
    about = blk("The event", "".join(f'<div class="fact">{run_in(k)} {e_(v)}</div>' for k, v in facts_pairs))

    started = bool(res) or TODAY >= L["first"]
    P = [("uc-glance", "The United Cup", about + ko_block)]
    P.append(("uc-stand", "Standings", "".join(stand_print)))
    if rows: P.append(("uc-next", "Coming Up (Central Time)", "".join(sched_blocks(3 if started else 4))))
    if ko_result_blocks: P.append(("uc-ko", "Knockout Results", "".join(reversed(ko_result_blocks))))
    if result_blocks: P.append(("uc-res", "Group Results", "".join(result_blocks)))
    if len(res) < 12: P.append(("uc-teams", "The Teams (Men; Women)", "".join(team_print)))

    web = {"standings": stand_blocks, "results": list(reversed(ko_result_blocks)) + result_blocks, "ko": ko_block,
           "teams": team_blocks, "schedule": sched_blocks(None, "Schedule, ")}
    log = (f"united cup wiki: {'read' if text else 'not read'}, {len(ties)} ties ({len(group_ties)} group), "
           f"{sum(1 for t in ties if t['s1'] is not None)} with scores, {len(rosters)} rosters")
    return dict(web=web, print_sections=P, standings_print=stand_print, log=log)
