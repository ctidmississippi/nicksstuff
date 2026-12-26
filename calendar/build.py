#!/usr/bin/env python3
"""Sports Calendar data build (Dec. 14, 2026).

Run by the hourly site build from the repo root:  python3 calendar/build.py
Writes, next to this file:
  games.json      every game and event ESPN lists from yesterday through the next two weeks
                  (college basketball: the next week), times in UTC, with TV, status and scores,
                  plus Ole Miss's full schedules (football, basketball, baseball, softball, volleyball)
  olemiss.ics     Ole Miss games as a calendar feed anyone can subscribe to
  sports-calendar-agate.pdf  a one-page print agate (WeasyPrint; skipped if it is not installed)

seasons.json (season spans and key dates, researched Dec. 14, 2026) and events.json / details.json
(the older event list with detail sheets) are edited by hand and only read here.
sessions.json holds hand-kept day-by-day schedules and results for multi-day events ESPN does not carry
(squash, handball, ski World Cups); the page reads it directly and shows each session in Central time.
Golf, racing and UFC leaderboards (lb) come from ESPN here, every hour.

The page (index.html) reads these files and refreshes today's live scores straight from ESPN in the
browser. If ESPN fails here, the old games.json stays, and the page says how old it is.

Testing: CAL_FIXTURES=dir reads ESPN answers from dir/<key>.json instead of the network.
"""
import datetime as dt, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from agatekit import kit  # noqa: E402

CT = kit.CT
NOW = kit.NOW
TODAY = kit.TODAY
FIX = os.environ.get("CAL_FIXTURES")
UTC = dt.timezone.utc

# key, ESPN path, label, sport, group, mode, extra query, days ahead
# mode: range = one request for the whole window; daily = one request a day; event = tournaments (golf, tennis, racing, UFC)
LEAGUES = [
    ("nfl", "football/nfl", "NFL", "Football", "pro", "range", "", 14),
    ("cfb", "football/college-football", "College football", "Football", "college", "range", "&groups=80", 30),
    ("fcs", "football/college-football", "FCS football", "Football", "college", "range", "&groups=81", 30),
    ("nba", "basketball/nba", "NBA", "Basketball", "pro", "range", "", 14),
    ("wnba", "basketball/wnba", "WNBA", "Basketball", "pro", "range", "", 14),
    ("mcbb", "basketball/mens-college-basketball", "Men's college hoops", "Basketball", "college", "daily", "&groups=50", 7),
    ("wcbb", "basketball/womens-college-basketball", "Women's college hoops", "Basketball", "college", "daily", "&groups=50", 7),
    ("nhl", "hockey/nhl", "NHL", "Hockey", "pro", "range", "", 14),
    ("chm", "hockey/mens-college-hockey", "College hockey", "Hockey", "college", "range", "", 14),
    ("mlb", "baseball/mlb", "MLB", "Baseball", "pro", "range", "", 14),
    ("cbase", "baseball/college-baseball", "College baseball", "Baseball", "college", "range", "", 14),
    ("csoft", "baseball/college-softball", "College softball", "Softball", "college", "range", "", 14),
    ("wvb", "volleyball/womens-college-volleyball", "College volleyball", "Volleyball", "college", "range", "", 14),
    ("epl", "soccer/eng.1", "Premier League", "Soccer", "soccer", "range", "", 14),
    ("laliga", "soccer/esp.1", "La Liga", "Soccer", "soccer", "range", "", 14),
    ("seriea", "soccer/ita.1", "Serie A", "Soccer", "soccer", "range", "", 14),
    ("bund", "soccer/ger.1", "Bundesliga", "Soccer", "soccer", "range", "", 14),
    ("ligue1", "soccer/fra.1", "Ligue 1", "Soccer", "soccer", "range", "", 14),
    ("ucl", "soccer/uefa.champions", "Champions League", "Soccer", "soccer", "range", "", 14),
    ("uel", "soccer/uefa.europa", "Europa League", "Soccer", "soccer", "range", "", 14),
    ("uecl", "soccer/uefa.europa.conf", "Conference League", "Soccer", "soccer", "range", "", 14),
    ("facup", "soccer/eng.fa", "FA Cup", "Soccer", "soccer", "range", "", 14),
    ("eflc", "soccer/eng.league_cup", "Carabao Cup", "Soccer", "soccer", "range", "", 14),
    ("mls", "soccer/usa.1", "MLS", "Soccer", "soccer", "range", "", 14),
    ("nwsl", "soccer/usa.nwsl", "NWSL", "Soccer", "soccer", "range", "", 14),
    ("ligamx", "soccer/mex.1", "Liga MX", "Soccer", "soccer", "range", "", 14),
    ("aleague", "soccer/aus.1", "A-League Men", "Soccer", "soccer", "range", "", 14),
    ("alw", "soccer/aus.w.1", "A-League Women", "Soccer", "soccer", "range", "", 14),
    ("wwc", "soccer/fifa.wwc", "Women's World Cup", "Soccer", "soccer", "range", "", 14),
    ("f1", "racing/f1", "Formula 1", "Motorsport", "motor", "event", "", 14),
    ("nascar", "racing/nascar-premier", "NASCAR Cup", "Motorsport", "motor", "event", "", 14),
    ("indy", "racing/irl", "IndyCar", "Motorsport", "motor", "event", "", 14),
    ("pga", "golf/pga", "PGA Tour", "Golf", "golf", "event", "", 14),
    ("lpga", "golf/lpga", "LPGA", "Golf", "golf", "event", "", 14),
    ("liv", "golf/liv", "LIV Golf", "Golf", "golf", "event", "", 14),
    ("atp", "tennis/atp", "ATP", "Tennis", "tennis", "event", "", 14),
    ("wta", "tennis/wta", "WTA", "Tennis", "tennis", "event", "", 14),
    ("ufc", "mma/ufc", "UFC", "MMA", "combat", "event", "", 21),
]
# Ole Miss team schedules (ESPN team id 145 in every college sport)
OM = [
    ("cfb", "football/college-football"), ("mcbb", "basketball/mens-college-basketball"),
    ("wcbb", "basketball/womens-college-basketball"), ("cbase", "baseball/college-baseball"),
    ("csoft", "baseball/college-softball"), ("wvb", "volleyball/womens-college-volleyball"),
]
PRO_NAMES = {"pro"}
# leagues whose every match streams on ESPN+ in the U.S. (ESPN+ catalog, Dec. 2026); used when ESPN lists no TV
ESPN_PLUS_ONLY = {"aleague", "alw"}


def fetch(reqs):
    if not FIX:
        return kit.fetch_all(reqs)
    out = {}
    for k in reqs:
        p = os.path.join(FIX, re.sub(r"[^A-Za-z0-9_.-]", "_", k) + ".json")
        out[k] = json.load(open(p)) if os.path.exists(p) else None
    return out


def ymd(d):
    return d.strftime("%Y%m%d")


def utc(s):
    if not s:
        return None
    try:
        d = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
        if d.tzinfo is None:
            d = d.replace(tzinfo=UTC)
        return d.astimezone(UTC).strftime("%Y-%m-%dT%H:%MZ")
    except Exception:
        return None


def tv_names(comp):
    names = []
    for b in comp.get("broadcasts", []) or []:
        for n in (b.get("names") or [((b.get("media") or {}).get("shortName"))]):
            if n and n not in names:
                names.append(n)
    if not names:
        for b in comp.get("geoBroadcasts", []) or []:
            n = (b.get("media") or {}).get("shortName")
            if n and n not in names:
                names.append(n)
    return names


def score(x):
    s = x.get("score")
    if isinstance(s, dict):
        s = s.get("displayValue") or s.get("value")
    if s in (None, ""):
        return None
    try:
        f = float(s)
        return int(f) if f == int(f) else f
    except Exception:
        return str(s)


def logo_path(t):
    u = t.get("logo") or ((t.get("logos") or [{}])[0] or {}).get("href") or ""
    m = re.search(r"/i/teamlogos/(.+?\.png)", u)
    return m.group(1) if m else ""


def team(x, group):
    t = x.get("team") or x.get("athlete") or {}
    loc = t.get("location") or ""
    if group in ("pro", "soccer"):
        name = t.get("shortDisplayName") or t.get("displayName") or loc
    else:
        name = loc or t.get("shortDisplayName") or t.get("displayName") or ""
    if not name or name.upper().startswith(("TBD", "TBA")):
        name = "TBD"
    rk = (x.get("curatedRank") or {}).get("current")
    rk = rk if isinstance(rk, int) and 0 < rk <= 25 else None
    rec = ""
    for r in x.get("records") or x.get("record") or []:
        if isinstance(r, dict) and (r.get("type") in ("total", None) or r.get("name") in ("overall", "All Splits")):
            rec = r.get("summary") or r.get("displayValue") or ""
            break
    return [name, t.get("abbreviation") or "", str(t.get("id") or ""), score(x), rk, logo_path(t), rec, 1 if x.get("winner") else 0]


def link(ev):
    for l in ev.get("links") or []:
        h = l.get("href") or ""
        if h.startswith("https://www.espn.com/") and ("summary" in (l.get("rel") or []) or "desktop" in (l.get("rel") or [])):
            return h[len("https://www.espn.com/"):]
    return ""


def status(ev, comp):
    st = ((ev.get("status") or comp.get("status") or {}).get("type") or {})
    state = st.get("state") or "pre"
    det = st.get("shortDetail") or st.get("detail") or ""
    if state == "pre":
        det = "TBD" if (ev.get("timeValid") is False or "TBD" in det or "TBA" in det) else ""
    if st.get("name") in ("STATUS_POSTPONED", "STATUS_CANCELED", "STATUS_SUSPENDED"):
        state, det = "post", st.get("description") or det
    return state, det


def parse_team_game(ev, key, group):
    comp = (ev.get("competitions") or [{}])[0]
    state, det = status(ev, comp)
    cs = sorted(comp.get("competitors", []) or [], key=lambda x: x.get("homeAway") != "away")
    if len(cs) < 2:
        return None
    venue = comp.get("venue") or {}
    ad = venue.get("address") or {}
    place = ", ".join(p for p in (ad.get("city"), ad.get("state") or ad.get("country")) if p)
    notes = " ".join((n.get("headline") or n.get("text") or "") for n in comp.get("notes", []) or [] if (n.get("headline") or n.get("text")))
    g = dict(i=str(ev.get("id")), l=key, t=utc(ev.get("date") or comp.get("date")), s=state, d=det,
             a=team(cs[0], group), h=team(cs[1], group), tv=tv_names(comp))
    if not g["tv"] and key in ESPN_PLUS_ONLY:
        g["tv"] = ["ESPN+"]  # every A-League match streams on ESPN+ in the U.S.
    if comp.get("neutralSite"):
        g["x"] = 1
    if notes:
        g["n"] = notes[:80]
    if place:
        g["v"] = place
    lk = link(ev)
    if lk:
        g["u"] = lk
    return g


def parse_event(ev, key):
    comps = ev.get("competitions") or [{}]
    comp = comps[-1] if key in ("f1", "nascar", "indy") else comps[0]
    state, det = status(ev, comp)
    tvs = []
    for c in comps:
        for n in tv_names(c):
            if n not in tvs:
                tvs.append(n)
    venue = (comp.get("venue") or {}) if isinstance(comp, dict) else {}
    ad = venue.get("address") or {}
    place = ", ".join(p for p in (ad.get("city"), ad.get("state") or ad.get("country")) if p)
    g = dict(i=str(ev.get("id")), l=key, t=utc(ev.get("date")), e=utc(ev.get("endDate")), s=state, d=det,
             nm=(ev.get("shortName") or ev.get("name") or "")[:70], tv=tvs)
    if key in ("f1", "nascar", "indy") and comp.get("date"):
        g["t"] = utc(comp.get("date"))  # the race itself
        g["e"] = utc(ev.get("endDate")) or g["t"]
        g["st"] = utc(ev.get("date"))  # first session
    if place:
        g["v"] = place
    lk = link(ev)
    if lk:
        g["u"] = lk
    if state != "pre":
        try:
            lb = board(key, comps, comp)
        except Exception:  # a leaderboard is a bonus; never sink the event
            lb = []
        if lb:
            g["lb"] = lb
    if not g["t"]:
        return None
    return g


def who(c):
    a = c.get("athlete") or c.get("team") or {}
    return (a.get("displayName") or a.get("shortName") or a.get("name") or "")[:40]


def board(key, comps, comp):
    """Top of the leaderboard ESPN gives for a tournament under way or just over:
    golf (position, player, score to par), racing (finishing order), UFC (results, main event first)."""
    if key in ("pga", "lpga", "liv"):
        cs = [c for c in comp.get("competitors") or [] if who(c)]
        cs.sort(key=lambda c: (c.get("sortOrder") or c.get("order") or 999))
        def val(c):
            sc = c.get("score")
            sc = sc.get("displayValue") if isinstance(sc, dict) else sc
            return str(sc) if sc not in (None, "") else ""
        scs = [val(c) for c in cs[:11]]
        out = []
        for i, c in enumerate(cs[:10]):
            sc = scs[i]
            pos = scs.index(sc) + 1 if sc else i + 1
            tie = bool(sc) and scs.count(sc) > 1
            out.append([("T" if tie else "") + str(pos), who(c), sc])
        return out
    if key in ("f1", "nascar", "indy"):
        cs = [c for c in comp.get("competitors") or [] if who(c)]
        cs.sort(key=lambda c: (c.get("order") or 999))
        return [[str(c.get("order") or i + 1), who(c), ""] for i, c in enumerate(cs[:10])]
    if key == "ufc":
        out = []
        for c in reversed(comps):
            cs = c.get("competitors") or []
            if len(cs) < 2:
                continue
            st = ((c.get("status") or {}).get("type") or {}).get("state")
            w = [x for x in cs if x.get("winner")]
            if st == "post" and w:
                lo = [x for x in cs if x is not w[0]][0]
                out.append(["W", f"{who(w[0])} def. {who(lo)}", ""])
            else:
                out.append(["", f"{who(cs[0])} vs. {who(cs[1])}", "Live" if st == "in" else ""])
        return out[:12]
    return []


def main():
    a = TODAY - dt.timedelta(days=1)
    reqs, meta = {}, {}
    for key, path, label, sport, group, mode, extra, ahead in LEAGUES:
        b = TODAY + dt.timedelta(days=ahead)
        base = f"{kit.SITE}{path}/scoreboard?limit=500{extra}"
        # ESPN answers 400 to a date range on team scoreboards (Dec. 2026), so those go a day at a time
        if mode in ("daily", "range"):
            for d in kit.days(a, b):
                reqs[f"{key}|{ymd(d)}"] = f"{base}&dates={ymd(d)}"
        else:
            reqs[f"{key}|range"] = f"{base}&dates={ymd(a)}-{ymd(b)}"
        meta[key] = (label, sport, group, mode)
    for key, path in OM:
        reqs[f"om|{key}"] = f"{kit.SITE}{path}/teams/{kit.OLE_MISS_ID}/schedule"
    res = fetch(reqs)
    # a league whose one-request date range fails gets fetched a day at a time instead
    retry = {}
    for key, path, label, sport, group, mode, extra, ahead in LEAGUES:
        if f"{key}|range" in reqs and res.get(f"{key}|range") is None:
            b = TODAY + dt.timedelta(days=min(ahead, 14))
            for d in kit.days(a, b):
                retry[f"{key}|{ymd(d)}"] = f"{kit.SITE}{path}/scoreboard?limit=500{extra}&dates={ymd(d)}"
    if retry:
        print(f"Calendar: range fetch failed for {len({k.split('|')[0] for k in retry})} leagues; "
              f"first errors: {kit.ERRORS[:2]}")
        res.update(fetch(retry))
        for k in list(res):
            if k.endswith("|range") and res[k] is None:
                del res[k]

    games, seen, counts, failed = [], set(), {}, []
    for rk, data in res.items():
        src, _ = rk.split("|", 1)
        if src == "om":
            continue
        if data is None:
            failed.append(rk)
            continue
        label, sport, group, mode = meta[src]
        for ev in data.get("events", []) or []:
            try:
                g = parse_event(ev, src) if mode == "event" else parse_team_game(ev, src, group)
            except Exception as ex:  # one odd event must not sink the build
                print(f"  skip {src} {ev.get('id')}: {ex}")
                continue
            if not g or not g["t"] or (src, g["i"]) in seen:
                continue
            seen.add((src, g["i"]))
            games.append(g)
            counts[src] = counts.get(src, 0) + 1

    om = []
    for key, path in OM:
        data = res.get(f"om|{key}")
        if not data:
            failed.append(f"om|{key}")
            continue
        for ev in data.get("events", []) or []:
            try:
                g = parse_team_game(ev, key, "college")
            except Exception as ex:
                print(f"  skip om {key} {ev.get('id')}: {ex}")
                continue
            if g and g["t"]:
                om.append(g)
    # a live/fresh scoreboard copy beats the schedule copy of the same game
    fresh = {(g["l"], g["i"]): g for g in games}
    om = [fresh.get((g["l"], g["i"]), g) for g in om]
    games.sort(key=lambda g: (g["t"], g["l"]))
    om.sort(key=lambda g: g["t"])

    total = len(games)
    if total == 0 and not FIX:
        print("Calendar: ESPN gave no games at all; keeping the old games.json")
        return 1
    leagues = [dict(k=k, n=label, sp=sport, g=group, m=mode) for k, path, label, sport, group, mode, extra, ahead in LEAGUES]
    out = dict(asOf=NOW.astimezone(UTC).strftime("%Y-%m-%dT%H:%MZ"), from_=a.isoformat(), leagues=leagues, games=games, om=om)
    out["from"] = out.pop("from_")
    with open(os.path.join(HERE, "games.json"), "w") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(f"Calendar: {total} games/events; " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    fl = {}
    for k in failed:
        fl[k.split("|")[0]] = fl.get(k.split("|")[0], 0) + 1
    print(f"Calendar: Ole Miss schedule {len(om)} games; failed fetches: {len(failed)} " + ", ".join(f"{k} {v}" for k, v in sorted(fl.items())))
    write_ics(om)
    try:
        import calagate
        calagate.build(out)
    except Exception as ex:
        print(f"Calendar: agate PDF skipped ({ex})")
    return 0


def ics_text(s):
    return re.sub(r"([,;\\])", r"\\\1", s).replace("\n", "\\n")


def write_ics(om):
    names = dict(cfb="Football", mcbb="Men's basketball", wcbb="Women's basketball", cbase="Baseball",
                 csoft="Softball", wvb="Volleyball")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//nicholasncarr.com//Sports Calendar//EN", "CALSCALE:GREGORIAN",
             "X-WR-CALNAME:Ole Miss Rebels", "X-WR-TIMEZONE:America/Chicago", "REFRESH-INTERVAL;VALUE=DURATION:PT6H"]
    stamp = NOW.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")
    cut = (TODAY - dt.timedelta(days=60)).isoformat()
    for g in om:
        if g["t"][:10] < cut:
            continue
        a, h = g["a"], g["h"]
        om_home = h[2] == kit.OLE_MISS_ID
        opp = a if om_home else h
        sep = "vs." if (om_home or g.get("x")) else "at"
        summ = f"Ole Miss {names.get(g['l'], '')} {sep} {opp[0]}".replace("  ", " ")
        if g["s"] == "post" and a[3] is not None and h[3] is not None:
            us, them = (h[3], a[3]) if om_home else (a[3], h[3])
            summ += f" ({'W' if (isinstance(us, (int, float)) and isinstance(them, (int, float)) and us > them) else 'L' if (isinstance(us, (int, float)) and isinstance(them, (int, float)) and us < them) else ''} {us}-{them})".replace("( ", "(")
        desc = []
        if g.get("n"):
            desc.append(g["n"])
        if g.get("tv"):
            desc.append("TV: " + ", ".join(g["tv"]))
        desc.append("Sports Calendar: https://nicholasncarr.com/calendar/")
        st = dt.datetime.strptime(g["t"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=UTC)
        lines += ["BEGIN:VEVENT", f"UID:{g['l']}-{g['i']}@nicholasncarr.com", f"DTSTAMP:{stamp}"]
        if g["d"] == "TBD":
            day = st.astimezone(CT).date()
            lines += [f"DTSTART;VALUE=DATE:{day:%Y%m%d}", f"DTEND;VALUE=DATE:{day + dt.timedelta(days=1):%Y%m%d}"]
            desc.insert(0, "Time to be announced.")
        else:
            hrs = 3.5 if g["l"] == "cfb" else 3 if g["l"] in ("cbase", "csoft") else 2.25
            lines += [f"DTSTART:{st:%Y%m%dT%H%M%SZ}", f"DTEND:{st + dt.timedelta(hours=hrs):%Y%m%dT%H%M%SZ}"]
        lines += [f"SUMMARY:{ics_text(summ)}", f"DESCRIPTION:{ics_text(chr(10).join(desc))}"]
        if g.get("v"):
            lines.append(f"LOCATION:{ics_text(g['v'])}")
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    folded = []
    for ln in lines:  # RFC 5545: fold at 75 octets
        b = ln.encode()
        while len(b) > 74:
            cut_at = 74
            while (b[cut_at] & 0xC0) == 0x80:
                cut_at -= 1
            folded.append(b[:cut_at].decode())
            b = b" " + b[cut_at:]
        folded.append(b.decode())
    with open(os.path.join(HERE, "olemiss.ics"), "w", newline="") as f:
        f.write("\r\n".join(folded) + "\r\n")


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    sys.exit(main())
