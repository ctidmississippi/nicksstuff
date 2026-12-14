"""Shared pieces for the pro-league agates built Dec. 14, 2026 (NFL, NBA, NHL).

Standings come from ESPN's v2 standings JSON (conference level; divisions are mapped here by team, since the
league alignment is fixed), season leaders from ESPN's v3 leaders JSON, games from the site scoreboard.
Every parser is defensive: a missing field drops that line, never the page.
"""
import datetime as dt, json, os, re
from kit import *  # noqa
import kit as _kit

PRO_CSS = """
.wt{color:#b3261e;font-size:11px;margin-right:1px}
"""


def page(*a, **k):
    k["extra_css"] = PRO_CSS + k.get("extra_css", "")
    return _kit.page(*a, **k)


V3 = "https://site.web.api.espn.com/apis/site/v3/sports/"


def statmap(entry):
    """name/type/abbreviation (lowercase) -> display string, for one standings entry."""
    m = {}
    for s in entry.get("stats", []) or []:
        v = s.get("displayValue")
        if v in (None, ""):
            v = s.get("summary")
        if v in (None, ""):
            v = "" if s.get("value") is None else str(s.get("value"))
        for k in (s.get("name"), s.get("type"), s.get("abbreviation"), s.get("shortDisplayName")):
            if k and k.lower() not in m:
                m[k.lower()] = v
    return m


def first(m, *keys, default=""):
    for k in keys:
        v = m.get(k.lower())
        if v not in (None, ""):
            return v
    return default


def groups(data):
    """[(group name, [entries])] for every node in the standings tree that has entries."""
    out = []

    def walk(n):
        ents = (n.get("standings") or {}).get("entries") or []
        if ents:
            out.append((n.get("name") or n.get("abbreviation") or "", ents))
        for ch in n.get("children", []) or []:
            walk(ch)
    walk(data or {})
    return out


def team_of(entry):
    t = entry.get("team") or {}
    return dict(id=str(t.get("id", "")), name=team_label(t, nfl=True), abbr=(t.get("abbreviation") or "").upper(),
                nick=t.get("name") or t.get("shortDisplayName") or "")


def division_of(team, divisions):
    for dname, members in divisions.items():
        if team["abbr"] in members or team["nick"] in members:
            return dname
    return None


def leaders_blocks(data, wanted, n=5, label=None):
    """Season leaders from ESPN v3 leaders JSON. wanted: [(category name, title)] in order."""
    cats = {}
    try:
        for c in ((data or {}).get("leaders") or {}).get("categories", []) or []:
            cats[c.get("name")] = c
    except Exception:
        return []
    out = []
    for name, title in wanted:
        c = cats.get(name)
        if not c:
            continue
        lines = []
        for L in (c.get("leaders") or [])[:n]:
            a = L.get("athlete") or {}
            t = L.get("team") or {}
            if isinstance(t, list):
                t = t[0] if t else {}
            who = a.get("shortName") or a.get("displayName") or ""
            ab = t.get("abbreviation") or ""
            if not who:
                continue
            lines.append(f'<div class="ln g" data-t="{e_(who + " " + ab + " " + (t.get("displayName") or ""))}"><span>{e_(who)}, {e_(ab)}</span><span>{e_(L.get("displayValue") or "")}</span></div>')
        if lines:
            out.append(blk(title, "".join(lines)))
    if not out and cats:
        print("  leaders: none of", [w for w, _ in wanted], "in", list(cats)[:20])
    return out


def comp_leaders(ev, names=("passingYards", "rushingYards", "receivingYards")):
    """Competition-level leaders (NFL scoreboard): 'P. Mahomes 22/31, 278 YDS' etc."""
    out = []
    try:
        c = ev["competitions"][0]
        by = {L.get("name"): L for L in c.get("leaders", []) or []}
        for nm in names:
            L = by.get(nm)
            if not L or not L.get("leaders"):
                continue
            p = L["leaders"][0]
            a = p.get("athlete") or {}
            out.append(f'{a.get("shortName") or a.get("displayName") or ""} {p.get("displayValue") or ""}'.strip())
    except Exception:
        pass
    return out


def team_leader(t, cat="points"):
    for L in t.get("leaders") or []:
        if L.get("name") == cat and L.get("leaders"):
            p = L["leaders"][0]
            a = p.get("athlete") or {}
            v = p.get("displayValue") or p.get("value")
            nm = a.get("shortName") or a.get("displayName")
            if nm and v not in (None, ""):
                return f"{nm} {v}"
    return ""


def by_day(games, label_fn=None, line=None):
    out = []
    for d0 in sorted({g["when"].date() for g in games}):
        dg = sorted([g for g in games if g["when"].date() == d0], key=lambda g: (g["when"], g["teams"][0].get("name") or ""))
        rel = (d0 - TODAY).days
        lab = ("Today, " if rel == 0 else "Yesterday, " if rel == -1 else "Tomorrow, " if rel == 1 else "") + wmd(d0)
        out.append(blk(lab, "".join((line or game_line)(g) for g in dg)))
    return out


def key_dates(items, n=12):
    """[{'date','what'}] -> fact lines for dates today or later."""
    rows = []
    for it in items or []:
        try:
            d = dt.date.fromisoformat(it["date"][:10])
        except Exception:
            continue
        if d >= TODAY:
            rows.append((d, it.get("what", ""), it.get("confirmed") is False))
    rows.sort()
    return [(md(d), e_(w) + (' <span class="note">(tentative)</span>' if t else "")) for d, w, t in rows[:n]]


def load_json(path):
    try:
        return json.load(open(path))
    except Exception as ex:
        print("  data file:", path, ex)
        return {}


def pct_f(s):
    try:
        return float(str(s).strip() or 0)
    except Exception:
        return 0.0


def pct(s):
    s = str(s or "")
    return s if not s.startswith("0.") else s[1:]


import re as _re
_RESEARCH = _re.compile(r"\bsource|secondary|\bper [A-Z]|unconfirmed|not confirmed|wikipedia|\bleak", _re.I)


def clean(text):
    """Drop research notes (about sources) from anything shown on a page."""
    return "" if not text or _RESEARCH.search(str(text)) else str(text)


def tent(it):
    return ' <span class="note">(tentative)</span>' if isinstance(it, dict) and it.get("confirmed") is False else ""


def dparse(s):
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except Exception:
        return None


def span(a, b=None):
    a, b = dparse(a), dparse(b)
    if not a:
        return ""
    if not b or b == a:
        return md(a)
    if a.month == b.month:
        return f"{md(a)}-{b.day}"
    return f"{md(a)}-{md(b)}"


def dated_line(start, end, main, rest="", key=""):
    """A fact line in plain type: the date span, then the item. Past items are set in gray (class "done")."""
    b = dparse(end) or dparse(start)
    done = b is not None and b < TODAY
    return f'<div class="fact g{" done" if done else ""}" data-t="{e_(key)}"><span class="dt">{e_(span(start, end))}</span> {main}{rest}</div>'


def short_tv(s, n=2, cap=28):
    """National TV first, then at most n names, so a game line never runs past its column."""
    names = [x.strip() for x in (s or "").split(",") if x.strip()]
    nat = [x for x in names if x.upper() in ("ESPN", "ABC", "TNT", "NBC", "PEACOCK", "PRIME VIDEO", "NBA TV", "TRUTV", "ESPN2", "NHL NETWORK", "CBS", "FOX", "NFL NETWORK", "NETFLIX")]
    out, size = [], 0
    for x in nat + [x for x in names if x not in nat]:
        if len(out) >= n or size + len(x) > cap:
            break
        out.append(x)
        size += len(x) + 2
    return ", ".join(out) or (names[0][:cap] if names else "")
