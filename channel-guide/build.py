#!/usr/bin/env python3
"""Listings for Nick's Channel Guide iPhone widget: 24 channels, from 6 hours ago to 30 hours ahead.

    python3 channel-guide/build.py OUT.json

Reads TV Guide's public schedule feed (no key, no sign-in), the national lineup that has every channel of
the widget, and writes one small JSON file that the widget reads with a plain GET:

    {"at": <unix seconds>, "ch": {"ESPN": [[start_min, end_min, "Title"], ...], ...}}

start_min and end_min are minutes since 1970 (UTC). The network morning shows (4 to 10 a.m. Eastern on
ABC, CBS and NBC) are moved one hour later, as Central stations air them. Exits non-zero, and writes
nothing, if the feed fails or brings back too little, so the workflow keeps the published copy.
"""
import datetime, gzip, json, sys, time, urllib.request
from zoneinfo import ZoneInfo

PROVIDER = "9100001138"
FEED = "https://backend.tvguide.com/tvschedules/tvguide/" + PROVIDER + "/web?start={start}&duration=240"
HEADERS = {"Referer": "https://www.tvguide.com/", "Accept": "application/json",
           "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/133.0 Safari/537.36"}
# TV Guide's source id for each channel of the widget.
CHANNELS = {
    "9233011874": "ABC", "9200018514": "CBS", "9233009876": "NBC", "9233002271": "FOX",
    "9200006937": "ESPN", "9200012351": "ESPN2", "9233011350": "ESPNU", "9200006950": "ESPNews",
    "9233008517": "SEC Net", "9200017734": "ACC Net", "9200004533": "Big Ten", "9233008440": "FS1",
    "9200009884": "FS2", "9200004330": "NFL Net", "9200000070": "NBA TV", "9200009223": "MLB Net",
    "9233009455": "NHL Net", "9233005443": "Golf", "9200017917": "Tennis", "9233013235": "CBSSN",
    "9233011830": "TNT", "9233000403": "TBS", "9200009547": "truTV", "9233004106": "USA",
}
NETWORKS = {"ABC", "CBS", "NBC"}
# ESPN's scoreboards give each game's short name ("SA @ CLE") and the channels that carry it.
ESPN = "https://site.api.espn.com/apis/site/v2/sports/{path}/scoreboard?limit=300&dates={day}{extra}"
LEAGUES = [("football/nfl", ""), ("basketball/nba", ""), ("hockey/nhl", ""), ("football/college-football", "&groups=80"),
           ("basketball/mens-college-basketball", "&groups=50"), ("basketball/womens-college-basketball", "&groups=50"),
           ("soccer/eng.1", ""), ("soccer/uefa.champions", ""), ("baseball/mlb", "")]
# The names ESPN uses for a channel, in lower case.
ESPN_NAMES = {"abc": "ABC", "cbs": "CBS", "nbc": "NBC", "fox": "FOX", "espn": "ESPN", "espn2": "ESPN2", "espnu": "ESPNU",
              "espnews": "ESPNews", "espn news": "ESPNews", "sec network": "SEC Net", "secn": "SEC Net", "acc network": "ACC Net",
              "accn": "ACC Net", "big ten network": "Big Ten", "btn": "Big Ten", "fs1": "FS1", "fox sports 1": "FS1", "fs2": "FS2",
              "fox sports 2": "FS2", "nfl network": "NFL Net", "nfl net": "NFL Net", "nba tv": "NBA TV", "nbatv": "NBA TV",
              "mlb network": "MLB Net", "mlb net": "MLB Net", "nhl network": "NHL Net", "nhl net": "NHL Net", "golf channel": "Golf",
              "golf": "Golf", "tennis channel": "Tennis", "tennis": "Tennis", "cbssn": "CBSSN", "cbs sports network": "CBSSN",
              "tnt": "TNT", "tbs": "TBS", "trutv": "truTV", "usa network": "USA", "usa net": "USA", "usa": "USA"}
SPORT = ("Basketball", "Football", "Hockey", "Baseball", "Soccer", "Bowl", "Premier League", "Champions League", "Volleyball")
EAST = ZoneInfo("America/New_York")


def get(url):
    req = urllib.request.Request(url, headers={**HEADERS, "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=40) as r:
        body = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            body = gzip.decompress(body)
    return json.loads(body)


def title_of(p):
    t = (p.get("title") or "").strip()
    ep = (p.get("episodeTitle") or "").strip()
    # A game's own name ("Spurs at Cavaliers") says more than "NBA Basketball".
    if ep and any(w in t for w in ("Basketball", "Football", "Hockey", "Baseball", "Soccer", "Bowl")) and len(ep) <= 40:
        return ep
    return t


def name_games(ch, now):
    """Give each game slot the game's own name from ESPN; a failed scoreboard only leaves the slot as it was."""
    games = []
    for k in (-1, 0, 1):
        day = datetime.datetime.fromtimestamp(now + k * 86400, EAST).strftime("%Y%m%d")
        for path, extra in LEAGUES:
            try:
                data = get(ESPN.format(path=path, day=day, extra=extra))
            except Exception as e:
                print("channel-guide: ESPN", path, day, "failed:", e)
                continue
            for ev in data.get("events") or []:
                try:
                    start = int(datetime.datetime.fromisoformat(ev["date"].replace("Z", "+00:00")).timestamp()) // 60
                except Exception:
                    continue
                title = (ev.get("shortName") or ev.get("name") or "").strip()
                for b in ((ev.get("competitions") or [{}])[0].get("broadcasts") or []):
                    for n in b.get("names") or []:
                        name = ESPN_NAMES.get(str(n).strip().lower())
                        if name and title:
                            games.append([name, start, title[:40], False])
    named = 0
    for name, v in ch.items():
        for p in v:
            if not any(w in p[2] for w in SPORT):
                continue
            g = next((g for g in games if g[0] == name and not g[3] and abs(g[1] - p[0]) <= 30), None)
            if g:
                g[3] = True
                p[2] = g[2]
                named += 1
    print("channel-guide:", len(games), "ESPN games on these channels,", named, "slots named")


def main(out):
    now = int(time.time())
    first = (now - 6 * 3600) // 3600 * 3600
    seen, ch, misses = set(), {name: [] for name in CHANNELS.values()}, 0
    for k in range(9):  # 9 blocks of 4 hours: 36 hours
        start = first + k * 4 * 3600
        try:
            data = get(FEED.format(start=start))
        except Exception as e:
            misses += 1
            print("channel-guide: block", k, "failed:", e)
            continue
        items = (((data or {}).get("data") or {}).get("items")) or []
        if k == 0:
            print("channel-guide: block 0 has", len(items), "channels")
        for it in items:
            name = CHANNELS.get(str(((it.get("channel") or {}).get("sourceId")) or ""))
            if not name:
                continue
            for p in it.get("programSchedules") or []:
                s, e, t = p.get("startTime"), p.get("endTime"), title_of(p)
                if not (isinstance(s, (int, float)) and isinstance(e, (int, float)) and e > s and t):
                    continue
                if name in NETWORKS:
                    h = datetime.datetime.fromtimestamp(s, EAST).hour
                    if 4 <= h < 10:
                        s, e = s + 3600, e + 3600
                key = (name, int(s), t)
                if key in seen:
                    continue
                seen.add(key)
                ch[name].append([int(s) // 60, int(e) // 60, t[:40]])
    for v in ch.values():
        v.sort()
    name_games(ch, now)
    filled = sum(1 for v in ch.values() if v)
    total = sum(len(v) for v in ch.values())
    print("channel-guide:", filled, "of", len(ch), "channels,", total, "programmes,", misses, "blocks failed")
    for name, v in ch.items():
        if v:
            print("  ", name, len(v), "e.g.", v[min(len(v) - 1, 6)][2])
    if filled < 12 or misses > 3:
        sys.exit("channel-guide: too little data; keeping the published copy")
    text = json.dumps({"at": now, "ch": ch}, separators=(",", ":"), ensure_ascii=False)
    if len(text) > 400_000:
        sys.exit("channel-guide: file too large (%d bytes)" % len(text))
    with open(out, "w", encoding="utf-8") as f:
        f.write(text)
    print("channel-guide: wrote", out, len(text), "bytes")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "listings.json")
