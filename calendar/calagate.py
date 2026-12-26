"""The Sports Calendar Agate: a one-page print sheet made from games.json and seasons.json.

Called by calendar/build.py after games.json is written. Uses agatekit/pdf.py (WeasyPrint, letter
landscape, agate type). Writes calendar/sports-calendar-agate.pdf.
"""
import datetime as dt, html, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from agatekit import kit, pdf  # noqa: E402

e_ = html.escape
CT = kit.CT
UTC = dt.timezone.utc
OM = kit.OLE_MISS_ID
# Networks you can watch on ordinary TV or a main streaming service (not ESPN+, conference streams or local only).
NATIONAL = {"ESPN", "ESPN2", "ESPNU", "ESPNEWS", "ABC", "CBS", "CBSSN", "CBS Sports Network", "FOX", "FS1", "FS2",
            "Fox Sports 1", "NBC", "USA Net", "USA Network", "USA", "Peacock", "TNT", "TBS", "truTV", "tru TV", "Max", "HBO Max",
            "Prime Video", "Amazon Prime Video", "Apple TV", "Apple TV+", "Netflix", "NFL Net", "NFL Network", "NBA TV",
            "NHL Network", "NHL Net", "MLB Network", "MLB Net", "SEC Network", "SECN", "ACC Network", "ACCN", "BTN",
            "Big Ten Network", "Golf Channel", "GOLF", "Tennis Channel", "The CW", "CW", "ION", "CBS Sports",
            "Universo", "Telemundo", "UNIVISION", "Univision", "TUDN", "Fox Deportes", "ESPN Deportes", "NBCSN", "FOX Sports 1"}
SHORT = {"cfb": "CFB", "fcs": "FCS", "mcbb": "MBB", "wcbb": "WBB", "chm": "CHKY", "cbase": "BSB", "csoft": "SB",
         "wvb": "WVB", "epl": "EPL", "laliga": "LIGA", "seriea": "SA", "bund": "BUN", "ligue1": "L1", "ucl": "UCL",
         "uel": "UEL", "uecl": "UECL", "facup": "FAC", "eflc": "EFL", "ligamx": "LMX", "aleague": "ALM", "alw": "ALW", "wwc": "WWC"}


def ct(t):
    return dt.datetime.strptime(t, "%Y-%m-%dT%H:%MZ").replace(tzinfo=UTC).astimezone(CT)


def national(g):
    # A-League (ESPN+ only) is always listed: Nick asked for it Dec. 26
    return g.get("l") in ("aleague", "alw") or any(n in NATIONAL for n in g.get("tv") or [])


def is_om(g):
    return OM in (g.get("a", [None] * 3)[2], g.get("h", [None] * 3)[2]) and g["l"] not in ("nfl", "nba", "nhl", "mlb", "wnba")


def nm(t):
    return (f'<span class="seed">{t[4]}</span>' if t[4] else "") + e_(t[0])


def line(g, show_day=False):
    lg = SHORT.get(g["l"], g["l"].upper())
    w = ct(g["t"])
    tm = "TBA" if g.get("d") == "TBD" else kit.tstr(w)
    if show_day:
        tm = f"{kit.WD[w.weekday()]} {tm}"
    tvs = f' <span class="tv">{e_(", ".join(g["tv"][:2]))}</span>' if g.get("tv") else ""
    cls = "ln g om" if is_om(g) else "ln g"
    if "nm" in g:
        body = e_(g["nm"])
    else:
        sep = "vs." if g.get("x") else "at"
        body = f'{nm(g["a"])} {sep} {nm(g["h"])}'
        if g["s"] == "post" and g["a"][3] is not None:
            body = f'{nm(g["a"])} {g["a"][3]}, {nm(g["h"])} {g["h"][3]}'
            tm = g.get("d") or "Final"
    return f'<div class="{cls}"><span><b>{lg}</b> {body}{tvs}</span><span>{e_(tm)}</span></div>'


def build(data):
    today = kit.TODAY
    seasons = json.load(open(os.path.join(HERE, "seasons.json")))["seasons"]
    games = data["games"]
    secs = []
    for off, title in ((0, "Today on national TV"), (1, "Tomorrow on national TV")):
        d = today + dt.timedelta(days=off)
        gs = [g for g in games if ct(g["t"]).date() == d and (national(g) or is_om(g))]
        gs = [g for g in gs if not (g.get("e") and g["s"] == "post")]
        body = "".join(line(g) for g in gs[:60]) or '<div class="note">No games on national TV.</div>'
        more = f'<div class="note">and {len(gs) - 60} more at nicholasncarr.com/calendar</div>' if len(gs) > 60 else ""
        secs.append((f"d{off}", f"{title} · {kit.wmd(d)}", body + more))
    om = [g for g in data.get("om", []) if ct(g["t"]).date() >= today][:8]
    if om:
        secs.append(("om", "Ole Miss next", "".join(line(g, True) for g in om)))
    end = today + dt.timedelta(days=30)
    rows = []
    for s in seasons:
        for k in s.get("keys") or []:
            d0 = dt.date.fromisoformat(k["d"])
            d1 = dt.date.fromisoformat(k.get("e") or k["d"])
            if d1 >= today and d0 <= end:
                rows.append((d0, d1, s["name"], k["label"]))
    rows.sort()
    groups = {}
    for d0, d1, name, label in rows[:70]:
        span = f" (thru {kit.md(d1)})" if d1 != d0 else ""
        hd = "Under way" if d0 < today else kit.wmd(d0)
        groups.setdefault(hd, []).append(f'<div class="fact"><b>{e_(name)}:</b> {e_(label)}{e_(span)}</div>')
    body = "".join(kit.blk(h, "".join(v)) for h, v in groups.items())
    secs.append(("keys", "Key dates · next 30 days", body))
    now_in = []
    for s in seasons:
        ph = s.get("phases") or []
        if not ph:
            continue
        cur = [p for p in ph if p["start"] <= today.isoformat() <= p["end"]]
        if cur:
            p = cur[-1]
            now_in.append((s["name"], p["label"], dt.date.fromisoformat(p["end"])))
    now_in.sort(key=lambda x: x[2])
    secs.append(("now", "In season now", "".join(
        f'<div class="ln g"><span><b>{e_(n)}</b> {e_(l)}</span><span>thru {e_(kit.md(d))}</span></div>' for n, l, d in now_in[:60])))
    la = (dt.date(2028, 7, 14) - today).days
    secs.append(("oly", "Olympic countdown",
                 f'<div class="ln g"><span><b>LA 2028</b> Summer Games, July 14-30, 2028</span><span>{la} days</span></div>'
                 f'<div class="ln g"><span><b>French Alps 2030</b> Winter Games, Feb. 1-17, 2030</span><span>{(dt.date(2030, 2, 1) - today).days} days</span></div>'))
    pdf.make(HERE, "sports-calendar-agate", "The Sports Calendar", "Agate · nicholasncarr.com", secs, "nicholasncarr.com/calendar")
