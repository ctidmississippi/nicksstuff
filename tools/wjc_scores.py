"""Fill World Juniors scores into wjc/data.json from API-Sports (hockey), before the agate builds.

Nick, Dec. 26, 2026: the World Juniors agate updates on its own. The site build runs this every hour with the
APISPORTS_KEY repository secret; without the key, or if the feed fails, it changes nothing and the committed
data.json is used as is.

- Finished games only (FT, AOT = after overtime, AP = after a shootout); OT/SO goes in "dec".
- Group games are matched by date and the two teams; medal-round games by date and start time, and their
  teams are filled in from the feed.
- Two requests a run: one to find the tournament's league and season, one for its games.

Run: python3 tools/wjc_scores.py wjc/data.json
"""
import datetime as dt
import json
import os
import sys
import urllib.parse
import urllib.request

BASE = "https://v1.hockey.api-sports.io"
MT = dt.timezone(dt.timedelta(hours=-6))  # Alberta Time (ABT), UTC-6 year-round since Nov. 1, 2026; data.json "mt" is this local time
DONE = {"FT": "", "AOT": "OT", "AP": "SO"}
ALIAS = {"usa": "United States", "united states": "United States", "czech republic": "Czechia",
         "czechia": "Czechia", "switzerland": "Switzerland", "slovakia": "Slovakia", "latvia": "Latvia",
         "norway": "Norway", "germany": "Germany", "finland": "Finland", "sweden": "Sweden", "canada": "Canada",
         "denmark": "Denmark", "kazakhstan": "Kazakhstan", "austria": "Austria", "france": "France"}


def get(path, key, **q):
    url = f"{BASE}/{path}?{urllib.parse.urlencode(q)}"
    req = urllib.request.Request(url, headers={"x-apisports-key": key, "User-Agent": "agate-site-build"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("errors"):
        raise RuntimeError(f"API-Sports error on {path}: {data['errors']}")
    return data.get("response") or []


def norm(name):
    n = (name or "").replace(" U20", "").replace(" U-20", "").strip()
    return ALIAS.get(n.lower(), n)


def find_league(key, today):
    lid = os.environ.get("APISPORTS_WJC_LEAGUE")
    leagues = get("leagues", key, search="U20")
    cands = []
    for lg in leagues:
        name = lg.get("name", "")
        country = (lg.get("country") or {}).get("name", "")
        if lid and str(lg.get("id")) != str(lid):
            continue
        if not lid and (country != "World" or any(t in name for t in (" I", "Div", " II", " III"))):
            continue
        cands.append(lg)
    if not cands:
        raise RuntimeError("World Juniors league not found in the feed")
    lg = min(cands, key=lambda x: len(x.get("name", "")))
    seasons = lg.get("seasons") or []
    pick = None
    for s in seasons:
        try:
            a, b = dt.date.fromisoformat(s["start"]), dt.date.fromisoformat(s["end"])
        except (KeyError, TypeError, ValueError):
            continue
        if a - dt.timedelta(days=3) <= today <= b + dt.timedelta(days=1):
            pick = s["season"]
    if pick is None and seasons:
        pick = max(s["season"] for s in seasons)
    return lg["id"], lg.get("name"), pick


def main(path):
    key = os.environ.get("APISPORTS_KEY", "").strip()
    if not key:
        print("WJC scores: no APISPORTS_KEY; data.json left as is")
        return
    D = json.load(open(path))
    today = dt.datetime.now(MT).date()
    lid, lname, season = find_league(key, today)
    games = get("games", key, league=lid, season=season)
    filled = 0
    for g in games:
        status = (g.get("status") or {}).get("short", "")
        home = norm(((g.get("teams") or {}).get("home") or {}).get("name"))
        away = norm(((g.get("teams") or {}).get("away") or {}).get("name"))
        sc = g.get("scores") or {}
        try:
            when = dt.datetime.fromisoformat(g["date"].replace("Z", "+00:00")).astimezone(MT)
        except (KeyError, ValueError):
            continue
        day, hm = when.date().isoformat(), when.strftime("%H:%M")
        row = None
        for r in D["games"]:
            if r["date"] != day:
                continue
            if r.get("t1") and r.get("t2"):
                if {r["t1"], r["t2"]} == {home, away}:
                    row = r
                    break
            elif r.get("mt") == hm:
                row = r
                break
        if row is None:
            continue
        if not (row.get("t1") and row.get("t2")) and home and away:
            row["t1"], row["t2"] = home, away
        if status in DONE and sc.get("home") is not None and sc.get("away") is not None:
            hs, as_ = int(sc["home"]), int(sc["away"])
            s1, s2 = (hs, as_) if row["t1"] == home else (as_, hs)
            if (row.get("s1"), row.get("s2"), row.get("dec", "")) != (s1, s2, DONE[status]):
                row["s1"], row["s2"], row["dec"] = s1, s2, DONE[status]
                filled += 1
    D["as_of"] = today.isoformat()
    json.dump(D, open(path, "w"), indent=1, ensure_ascii=False)
    print(f"WJC scores: {lname} {season}, {len(games)} games in feed, {filled} rows updated")


if __name__ == "__main__":
    try:
        main(sys.argv[1] if len(sys.argv) > 1 else "wjc/data.json")
    except Exception as ex:  # never break the site build
        print(f"WJC scores not updated: {ex}")
