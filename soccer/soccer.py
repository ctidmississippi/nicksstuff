#!/usr/bin/env python3
"""Soccer agate pages from ESPN's public site API.
Usage: python3 soccer.py [both] [YYYY-MM-DD]   (date defaults to today, Central)
Writes soccer.html (Club and International tabs) next to style.css. Raw responses cached in raw/soccer_<page>.json.
Prints a one-line summary per page.

International is set by hand (WINDOW, NEXT_* below) and refreshed after each FIFA window.
Club is a rolling window: BACK days of results through AHEAD days of fixtures, plus tables."""
import json, re, sys, html, os, urllib.request, datetime as dt
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo

CT = ZoneInfo("America/Chicago")
NOW = dt.datetime.now(CT)
MODE = sys.argv[1] if len(sys.argv) > 1 else "both"
TODAY = dt.date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else NOW.date()
SB = "https://site.api.espn.com/apis/site/v2/sports/soccer/"
ST = "https://site.api.espn.com/apis/v2/sports/soccer/"
HUB = "https://nicholasncarr.com/"
e_ = html.escape

# ======================= configuration =======================
# --- International (update after each window) ---
WINDOW = ("2026-11-12", "2026-11-17")          # last FIFA men's window
WINDOW_NAME = "The November Window"
NEXT_WOMEN = ("2026-11-27", "2026-12-05")       # women's window
NEXT_MEN = ("2027-03-19", "2027-03-31")         # next men's window
NEXT_MEN_NAME = "March 2027"
# (sid, nav title, [slugs], [date ranges], standings slugs, blurb)
INTL = [
 ("u17", "U-17 World Cup", ["fifa.world.u17"], [("rel", -4, 8)], ["fifa.world.u17"],
  "In progress. Group tables update with each refresh."),
 ("uefa", "UEFA", ["uefa.nations"], [WINDOW], ["uefa.nations"],
  "Nations League league phase, matchdays 5 and 6."),
 ("concacaf", "Concacaf", ["concacaf.nations.league"], [WINDOW], ["concacaf.nations.league"],
  "Nations League quarterfinals (two legs, aggregate shown on second legs), Gold Cup play-ins and League B."),
 ("caf", "CAF", ["caf.nations_qual"], [WINDOW], ["caf.nations_qual"],
  "Africa Cup of Nations qualifying. Top two in each group reach the 2027 finals in Kenya, Tanzania and Uganda."),
 ("afc", "AFC", ["afc.saff.championship"], [WINDOW], [], "SAFF Championship."),
 ("friendlies", "Friendlies", ["fifa.friendly", "nonfifa"], [WINDOW], [], ""),
 ("u21", "Under-21", ["uefa.euro_u21_qual", "fifa.friendly_u21"], [WINDOW], ["uefa.euro_u21_qual"],
  "European U-21 Championship qualifying and U-21 friendlies."),
 ("women", "Women", ["fifa.wworldq.uefa", "fifa.friendly.w"], [NEXT_WOMEN], ["fifa.wworldq.uefa"],
  "The women's window: UEFA World Cup qualifying and friendlies."),
]


# --- Looking ahead (hand-entered from The Window's fixtures page, thewindowfootball.com/fixtures; dates only, no kickoff times published) ---
# date|competition|group/stage|first-listed team|second team|venue|N (neutral)   Host/home team is listed first by the source.
FUTURE_SRC = """
2026-12-09|Friendly||Peru|Panama|Cusco|
2026-12-13|Friendly||USA|Jamaica|Fort Lauderdale|
2026-12-31|Friendly||Oman|Yemen|Muscat|
2027-01-02|Friendly||Saudi Arabia|Jordan|Al Khobar|
2027-01-05|Friendly||Qatar|Vietnam||
2027-01-07|Asian Cup|Group A|Saudi Arabia|Palestine|Riyadh|
2027-01-08|Asian Cup|Group A|Oman|Kuwait|Riyadh|N
2027-01-08|Asian Cup|Group B|Bahrain|North Korea|Riyadh|N
2027-01-08|Asian Cup|Group B|Uzbekistan|Jordan|Jeddah|N
2027-01-09|Asian Cup|Group C|Iran|China|Riyadh|N
2027-01-09|Asian Cup|Group C|Syria|Kyrgyzstan|Riyadh|N
2027-01-09|Asian Cup|Group D|Australia|Singapore|Khobar|N
2027-01-10|Asian Cup|Group D|Iraq|Tajikistan|Riyadh|N
2027-01-10|Asian Cup|Group E|South Korea|Yemen|Jeddah|N
2027-01-10|Asian Cup|Group E|UAE|Vietnam|Riyadh|N
2027-01-11|Asian Cup|Group F|Japan|Indonesia|Jeddah|N
2027-01-11|Asian Cup|Group F|Qatar|Thailand|Riyadh|N
2027-01-12|Asian Cup|Group A|Palestine|Kuwait|Khobar|N
2027-01-12|Asian Cup|Group A|Saudi Arabia|Oman|Riyadh|
2027-01-13|Asian Cup|Group B|Jordan|Bahrain|Jeddah|N
2027-01-13|Asian Cup|Group B|Uzbekistan|North Korea|Riyadh|N
2027-01-13|Asian Cup|Group C|Iran|Kyrgyzstan|Riyadh|N
2027-01-14|Asian Cup|Group C|China|Syria|Jeddah|N
2027-01-14|Asian Cup|Group D|Australia|Iraq|Riyadh|N
2027-01-14|Asian Cup|Group D|Tajikistan|Singapore|Riyadh|N
2027-01-15|Asian Cup|Group E|South Korea|Vietnam|Riyadh|N
2027-01-15|Asian Cup|Group E|UAE|Yemen|Riyadh|N
2027-01-16|Asian Cup|Group F|Japan|Thailand|Riyadh|N
2027-01-16|Asian Cup|Group F|Qatar|Indonesia|Khobar|N
2027-01-17|Asian Cup|Group A|Oman|Palestine|Riyadh|N
2027-01-17|Asian Cup|Group A|Saudi Arabia|Kuwait|Jeddah|
2027-01-18|Asian Cup|Group B|Jordan|North Korea|Riyadh|N
2027-01-18|Asian Cup|Group B|Uzbekistan|Bahrain|Jeddah|N
2027-01-18|Asian Cup|Group C|China|Kyrgyzstan|Riyadh|N
2027-01-18|Asian Cup|Group C|Iran|Syria|Riyadh|N
2027-01-19|Asian Cup|Group D|Australia|Tajikistan|Riyadh|N
2027-01-19|Asian Cup|Group D|Iraq|Singapore|Khobar|N
2027-01-20|Asian Cup|Group E|South Korea|UAE|Riyadh|N
2027-01-20|Asian Cup|Group E|Vietnam|Yemen|Jeddah|N
2027-01-20|Asian Cup|Group F|Japan|Qatar|Riyadh|N
2027-01-20|Asian Cup|Group F|Thailand|Indonesia|Jeddah|N
2027-03-25|AFCON qualifying|Group A|Morocco|Lesotho||
2027-03-25|AFCON qualifying|Group A|Niger|Gabon||
2027-03-25|AFCON qualifying|Group B|Egypt|South Sudan||
2027-03-25|AFCON qualifying|Group B|Malawi|Angola||
2027-03-25|AFCON qualifying|Group C|Côte d'Ivoire|Somalia||
2027-03-25|AFCON qualifying|Group C|The Gambia|Ghana||
2027-03-25|AFCON qualifying|Group D|Kenya|Guinea||
2027-03-25|AFCON qualifying|Group D|South Africa|Eritrea||
2027-03-25|AFCON qualifying|Group E|DR Congo|Zimbabwe||
2027-03-25|AFCON qualifying|Group E|Sierra Leone|Equatorial Guinea||
2027-03-25|AFCON qualifying|Group F|Burkina Faso|Central African Republic||
2027-03-25|AFCON qualifying|Group F|Mauritania|Benin||
2027-03-25|AFCON qualifying|Group G|Cameroon|Congo||
2027-03-25|AFCON qualifying|Group G|Namibia|Comoros||
2027-03-25|AFCON qualifying|Group H|Botswana|Tunisia||
2027-03-25|AFCON qualifying|Group H|Libya|Uganda||
2027-03-25|AFCON qualifying|Group I|Algeria|Burundi||
2027-03-25|AFCON qualifying|Group I|Togo|Zambia||
2027-03-25|AFCON qualifying|Group J|Senegal|Ethiopia||
2027-03-25|AFCON qualifying|Group J|Sudan|Mozambique||
2027-03-25|AFCON qualifying|Group K|Mali|Liberia||
2027-03-25|AFCON qualifying|Group K|Rwanda|Cape Verde||
2027-03-25|AFCON qualifying|Group L|Nigeria|Guinea-Bissau||
2027-03-25|AFCON qualifying|Group L|Tanzania|Madagascar||
2027-03-25|Concacaf Nations League|Semifinal|Canada|Panama|Los Angeles|N
2027-03-25|Concacaf Nations League|Semifinal|USA|Mexico|Los Angeles|
2027-03-25|UEFA Nations League|A/B playoff, 1st leg|Bosnia-Herzegovina|Denmark||
2027-03-25|UEFA Nations League|A/B playoff, 1st leg|Hungary|Serbia||
2027-03-25|UEFA Nations League|B/C playoff, 1st leg|Belarus|Israel||
2027-03-25|UEFA Nations League|B/C playoff, 1st leg|Cyprus|North Macedonia||
2027-03-25|UEFA Nations League|Quarterfinal, 1st leg|Belgium|Germany||
2027-03-25|UEFA Nations League|Quarterfinal, 1st leg|Spain|France||
2027-03-27|UEFA Nations League|A/B playoff, 1st leg|Republic of Ireland|Croatia||
2027-03-27|UEFA Nations League|A/B playoff, 1st leg|Slovenia|Wales||
2027-03-27|UEFA Nations League|B/C playoff, 1st leg|Estonia|Romania||
2027-03-27|UEFA Nations League|B/C playoff, 1st leg|Faroe Islands|Georgia||
2027-03-27|UEFA Nations League|Quarterfinal, 1st leg|Netherlands|Portugal||
2027-03-27|UEFA Nations League|Quarterfinal, 1st leg|Norway|England||
2027-03-28|AFCON qualifying|Group A|Gabon|Morocco||
2027-03-28|AFCON qualifying|Group A|Lesotho|Niger||
2027-03-28|AFCON qualifying|Group B|Angola|Egypt||
2027-03-28|AFCON qualifying|Group B|South Sudan|Malawi||
2027-03-28|AFCON qualifying|Group C|Ghana|Côte d'Ivoire||
2027-03-28|AFCON qualifying|Group C|Somalia|The Gambia||
2027-03-28|AFCON qualifying|Group D|Eritrea|Kenya||
2027-03-28|AFCON qualifying|Group D|Guinea|South Africa||
2027-03-28|AFCON qualifying|Group E|Equatorial Guinea|DR Congo||
2027-03-28|AFCON qualifying|Group E|Zimbabwe|Sierra Leone||
2027-03-28|AFCON qualifying|Group F|Benin|Burkina Faso||
2027-03-28|AFCON qualifying|Group F|Central African Republic|Mauritania||
2027-03-28|AFCON qualifying|Group G|Comoros|Cameroon||
2027-03-28|AFCON qualifying|Group G|Congo|Namibia||
2027-03-28|AFCON qualifying|Group H|Botswana|Libya||
2027-03-28|AFCON qualifying|Group H|Uganda|Tunisia||
2027-03-28|AFCON qualifying|Group I|Burundi|Togo||
2027-03-28|AFCON qualifying|Group I|Zambia|Algeria||
2027-03-28|AFCON qualifying|Group J|Ethiopia|Sudan||
2027-03-28|AFCON qualifying|Group J|Senegal|Mozambique||
2027-03-28|AFCON qualifying|Group K|Cape Verde|Mali||
2027-03-28|AFCON qualifying|Group K|Liberia|Rwanda||
2027-03-28|AFCON qualifying|Group L|Guinea-Bissau|Tanzania||
2027-03-28|AFCON qualifying|Group L|Madagascar|Nigeria||
2027-03-28|UEFA Nations League|A/B playoff, 2nd leg|Denmark|Bosnia-Herzegovina||
2027-03-28|UEFA Nations League|A/B playoff, 2nd leg|Serbia|Hungary||
2027-03-28|UEFA Nations League|B/C playoff, 2nd leg|Israel|Belarus||
2027-03-28|UEFA Nations League|B/C playoff, 2nd leg|North Macedonia|Cyprus||
2027-03-28|UEFA Nations League|Quarterfinal, 2nd leg|France|Spain||
2027-03-28|UEFA Nations League|Quarterfinal, 2nd leg|Germany|Belgium||
2027-03-30|UEFA Nations League|A/B playoff, 2nd leg|Croatia|Republic of Ireland||
2027-03-30|UEFA Nations League|A/B playoff, 2nd leg|Wales|Slovenia||
2027-03-30|UEFA Nations League|B/C playoff, 2nd leg|Georgia|Faroe Islands||
2027-03-30|UEFA Nations League|B/C playoff, 2nd leg|Romania|Estonia||
2027-03-30|UEFA Nations League|Quarterfinal, 2nd leg|England|Norway||
2027-03-30|UEFA Nations League|Quarterfinal, 2nd leg|Portugal|Netherlands||
"""

# --- Club (rolling) ---
BACK, AHEAD = 4, 7
# Festive fixtures (user request Dec. 7): big five leagues over the holiday stretch, with U.S. TV.
FEST = ("2026-12-21", "2027-01-08")
FEST_LEAGUES = [("eng.1", "Premier League"), ("eng.2", "Championship"), ("esp.1", "La Liga"), ("ita.1", "Serie A"), ("ger.1", "Bundesliga")]
FEST_LABEL = {"eng.1": "EPL", "eng.2": "Champ.", "esp.1": "La Liga", "ita.1": "Serie A", "ger.1": "Bund."}
# Used only when ESPN lists no U.S. broadcaster. Premier League: NBC hasn't assigned channels yet (as of Dec. 7).
FEST_BASE = {"esp.1": ("ESPN+",), "ita.1": ("Paramount+",)}
FEST_TV_UNUSED = {"eng.1": "NBC / USA / Peacock (channel TBA)", "ger.1": "USA Network or free on Fandango", "fra.1": "beIN Sports"}
FEST_NOTES = {
 "eng.1": "Every Premier League match is on NBC, USA Network or Peacock in the U.S.; NBC had not yet assigned channels for these dates (as of Dec. 7) \u2014 check nbcsports.com. Chelsea\u2013Aston Villa (Dec. 21) could move to Sat. Dec. 19 depending on EFL Cup results.",
 "esp.1": "La Liga: every match streams on ESPN+ (English and Spanish); ESPN lists the marquee ones on ESPN Deportes.",
 "ita.1": "Serie A: every match streams on Paramount+; some air on CBS or CBS Sports Golazo.",
 "ger.1": "Bundesliga: winter break after Dec. 20 until Jan. 8. In the U.S., at least 30 matches a season are on USA Network and the rest stream free on Fandango; Telemundo/Universo/Peacock in Spanish.",
 "eng.2": "Championship: every match streams on Paramount+; selected games are on CBS Sports Network and free on CBS Sports Golazo Network. CBS sets the TV picks closer to each date.",
}
SCORERS_ALL = True
# (sid, nav title, [(slug, display name, show table)])
CLUB = [
 ("eng", "England", [("eng.1", "Premier League", True), ("eng.2", "Championship", True), ("eng.3", "League One", True), ("eng.4", "League Two", True),
                     ("eng.league_cup", "Carabao Cup", False), ("eng.fa", "FA Cup", False)]),
 ("esp", "Spain", [("esp.1", "La Liga", True), ("esp.2", "Segunda", False), ("esp.copa_del_rey", "Copa del Rey", False)]),
 ("ger", "Germany", [("ger.1", "Bundesliga", True), ("ger.2", "2. Bundesliga", False), ("ger.dfb_pokal", "DFB-Pokal", False)]),
 ("ita", "Italy", [("ita.1", "Serie A", True), ("ita.2", "Serie B", False), ("ita.coppa_italia", "Coppa Italia", False)]),
 ("fra", "France", [("fra.1", "Ligue 1", True), ("fra.2", "Ligue 2", False), ("fra.coupe_de_france", "Coupe de France", False)]),
 ("ucl", "Champions League", [("uefa.champions", "Champions League", True)]),
 ("uel", "Europa & Conference", [("uefa.europa", "Europa League", True), ("uefa.europa.conf", "Conference League", True)]),
 ("usa", "U.S. & Canada", [("usa.1", "MLS", True), ("usa.nwsl", "NWSL", False), ("usa.usl.1", "USL Championship", False),
                           ("usa.usl.l1", "USL League One", False), ("usa.w.usl.1", "USL Super League (W)", True),
                           ("usa.open", "U.S. Open Cup", False), ("can.w.nsl", "Northern Super League (W)", False)]),
 ("mex", "Mexico", [("mex.1", "Liga MX", True), ("mex.2", "Liga de Expansión", False)]),
 ("cca", "Concacaf competitions", [("concacaf.champions", "Concacaf Champions Cup", False), ("concacaf.central.american.cup", "Central American Cup", False),
                                   ("concacaf.leagues.cup", "Leagues Cup", False)]),
 ("sam", "South America", [("conmebol.libertadores", "Copa Libertadores", False), ("conmebol.sudamericana", "Copa Sudamericana", False),
                           ("conmebol.recopa", "Recopa Sudamericana", False),
                           ("bra.1", "Brasileirão", True), ("bra.copa_do_brazil", "Copa do Brasil", False),
                           ("arg.1", "Argentina", False), ("arg.copa", "Copa Argentina", False)]),
 ("eur", "More Europe", [("sco.1", "Scotland", True), ("ned.1", "Netherlands", True), ("por.1", "Portugal", True), ("bel.1", "Belgium", True),
                         ("tur.1", "Türkiye", True), ("gre.1", "Greece", False), ("aut.1", "Austria", False), ("den.1", "Denmark", False),
                         ("swe.1", "Sweden", False), ("nor.1", "Norway", False), ("rus.1", "Russia", False)]),
 ("wom", "Women", [("uefa.wchampions", "UEFA Women's Champions League", True), ("eng.w.1", "Women's Super League", True),
                   ("esp.w.1", "Liga F", False), ("fra.w.1", "Première Ligue", False)]),
 ("asia", "Asia, Oceania & Africa", [("afc.champions", "AFC Champions League Elite", False), ("afc.cup", "AFC Champions League Two", False),
                                     ("jpn.1", "J1 League", False), ("aus.1", "A-League Men", False),
                                     ("caf.champions", "CAF Champions League", False), ("caf.confed", "CAF Confederation Cup", False)]),
]
TOP_TODAY = {"ger.1": "Bundesliga", "ita.1": "Serie A", "esp.1": "La Liga", "fra.1": "Ligue 1", "usa.1": "MLS",
             "eng.1": "Premier League", "eng.2": "Championship", "eng.3": "League One", "mex.1": "Liga MX",
             "uefa.champions": "Champions League", "uefa.europa": "Europa League"}
# Liga MX U.S. TV is not in ESPN's feed. Hand-entered each weekend from WorldSoccerTalk's Liga MX TV schedule
# (worldsoccertalk.com/liga-mx-tv-schedule/): {(YYYY-MM-DD Central, home-team keyword): channels}. Update when refreshing.
LIGAMX_TV = {
 ("2026-11-20", "puebla"): ["TUDN", "DirecTV Stream", "Hulu + Live TV"],
 ("2026-11-20", "juarez"): ["FOX Deportes", "Universo", "Fubo", "Peacock"],
 ("2026-11-20", "tijuana"): ["TUDN", "ViX", "DirecTV Stream", "Hulu + Live TV"],
 ("2026-11-21", "pachuca"): ["Univision", "TUDN", "DirecTV Stream", "Hulu + Live TV"],
 ("2026-11-21", "santos"): ["ViX"],
 ("2026-11-21", "pumas"): ["Univision", "TUDN", "ViX", "DirecTV Stream"],
 ("2026-11-21", "tigres"): ["Telemundo", "Universo", "Peacock", "Fubo"],
 ("2026-11-22", "guadalajara"): ["Telemundo", "Universo", "Peacock", "Fubo"],
 ("2026-11-22", "queretaro"): ["TUDN", "DirecTV Stream", "Hulu + Live TV"],
}
BIG_TABLE = {"eng.1", "esp.1", "ger.1", "ita.1", "fra.1", "uefa.champions", "usa.1", "mex.1", "bra.1"}

# ======================= fetch =======================
def get(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "agate-builder"})
        with urllib.request.urlopen(req, timeout=30) as r: return json.load(r)
    except Exception as ex:
        return {"_err": str(ex)[:80]}

def days_in(rng):
    if rng[0] == "rel":
        a, b = TODAY + dt.timedelta(rng[1]), TODAY + dt.timedelta(rng[2])
    else:
        a, b = dt.date.fromisoformat(rng[0]), dt.date.fromisoformat(rng[1])
    return [(a + dt.timedelta(i)) for i in range((b - a).days + 1)]

def fetch(req):
    with ThreadPoolExecutor(24) as ex:
        return dict(zip(req, ex.map(get, req.values())))

# ======================= normalize =======================
def surname(a):
    s = a.get("shortName") or a.get("displayName") or "?"
    return re.sub(r"^\S{1,3}\. ", "", s)

def stage_of(ev, c):
    grp = (c.get("group") or {}).get("abbreviation")
    slug = (ev.get("season") or {}).get("slug") or ""
    st = ""
    if re.search(r"playoff|final|quarter|semi|round|knockout|play-in|liguilla|leg|relegation|promotion|reclasificacion|eliminat", slug):
        st = re.sub(r"\s+", " ", slug.replace("---", " — ").replace("-", " ")).strip()
        small = {"of", "the", "and", "a", "de", "del", "in"}
        st = " ".join(w if (w in small and i) else w[:1].upper() + w[1:] for i, w in enumerate(st.split(" ")))
        st = re.sub(r"(?i)eastern conference playoffs", "East playoffs", st); st = re.sub(r"(?i)western conference playoffs", "West playoffs", st)
        st = re.sub(r"\b(mls|usl|nwsl)\b", lambda m: m.group(1).upper(), st)
    return grp or "", st

def parse(ev, slug):
    c = ev["competitions"][0]; s = ev["status"]["type"]
    when = dt.datetime.fromisoformat(ev["date"].replace("Z", "+00:00")).astimezone(CT)
    comps = sorted(c["competitors"], key=lambda x: x.get("homeAway") != "away")  # away first
    teams = []
    for x in comps:
        t = x["team"]
        try: sc = int(float(x.get("score") or 0))
        except Exception: sc = 0
        nm0 = t.get("displayName") or t.get("shortDisplayName") or "TBD"
        if nm0.startswith("TBD"): nm0 = "TBD"
        teams.append(dict(id=t.get("id"), name=nm0, short=t.get("shortDisplayName") or t.get("displayName"),
                          abbr=t.get("abbreviation") or "", score=sc, win=x.get("winner"), adv=x.get("advance"),
                          home=x.get("homeAway") == "home", agg=x.get("aggregateScore"), so=x.get("shootoutScore")))
    goals, reds = {}, []
    for d in c.get("details", []) or []:
        typ = (d.get("type") or {}).get("text", "")
        ath = (d.get("athletesInvolved") or [{}])[0]
        tid = (d.get("team") or {}).get("id")
        clock = (d.get("clock") or {}).get("displayValue", "").replace("'", "")
        if d.get("scoringPlay") and not d.get("shootout") and "Shootout" not in typ and "Missed" not in typ:
            tag = " og" if d.get("ownGoal") else " pen" if d.get("penaltyKick") else ""
            goals.setdefault(tid, []).append((surname(ath) if ath else "?", clock + tag))
        if d.get("redCard"):
            reds.append((tid, surname(ath) if ath else "?", clock))
    tv = []
    for b in c.get("broadcasts", []) or []:
        for n in b.get("names", []) or []:
            if n not in tv: tv.append(n)
    grp, st = stage_of(ev, c)
    return dict(id=ev["id"], slug=slug, when=when, state=s.get("state"), detail=s.get("shortDetail", ""),
                clock=ev["status"].get("displayClock", ""), timevalid=c.get("timeValid", True),
                neutral=c.get("neutralSite"), teams=teams, goals=goals, reds=reds, tv=tv, group=grp, stage=st,
                venue=(c.get("venue") or {}).get("fullName", ""), city=((c.get("venue") or {}).get("address") or {}).get("city", ""))

import unicodedata
def _plain(x): return "".join(c for c in unicodedata.normalize("NFD", x.lower()) if unicodedata.category(c) != "Mn")
def _ligamx_tv(g):
    if g["slug"] != "mex.1" or g["tv"] or len(g["teams"]) != 2: return
    home = next((t["name"] for t in g["teams"] if t["home"]), "")
    for (d, kw), ch in LIGAMX_TV.items():
        if d == g["when"].date().isoformat() and kw in _plain(home): g["tv"] = list(ch); return

def events_of(RES, slug):
    seen, out = set(), []
    for k, v in RES.items():
        if k.split("|")[0] != "sb" or k.split("|")[1] != slug: continue
        for ev in v.get("events", []):
            if ev["id"] in seen: continue
            seen.add(ev["id"])
            try: out.append(parse(ev, slug))
            except Exception: pass
    for g in out: _ligamx_tv(g)
    return sorted(out, key=lambda g: g["when"])

# ======================= render =======================
def tstr(w):
    return w.strftime("%-I:%M").replace(":00", "") + (" a.m." if w.hour < 12 else " p.m.")
def day_label(d):
    rel = (d - TODAY).days
    base = d.strftime("%A, %b. %-d").replace("May.", "May").replace("June.", "June").replace("July.", "July")
    return ("Today — " if rel == 0 else "Tomorrow — " if rel == 1 else "Yesterday — " if rel == -1 else "") + base
def blk(h, body, cls=""): return f'<div class="blk {cls}"><h3>{e_(h)}</h3>{body}</div>'
def note(h, text): return blk(h, f'<div class="note">{text}</div>')

def tags(g, show_group=True):
    out = []
    if show_group and g["group"]: out.append(g["group"])
    if g["stage"]: out.append(g["stage"])
    return out

def scorers_line(g):
    if not g["goals"] and not g["reds"]: return ""
    parts = []
    for t in sorted(g["teams"], key=lambda t: -t["score"]):
        gl = g["goals"].get(t["id"], [])
        if not gl: continue
        by = {}
        for nm, mn in gl: by.setdefault(nm, []).append(mn)
        parts.append(f'<i>{e_(t["abbr"] or t["short"])}</i> ' + ", ".join(f"{e_(nm)} {', '.join(e_(m) for m in mins)}" for nm, mins in by.items()))
    if g["reds"]:
        ab = {t["id"]: t["abbr"] for t in g["teams"]}
        parts.append("Sent off: " + ", ".join(f"{e_(nm)} ({e_(ab.get(tid, ''))}) {e_(mn)}" for tid, nm, mn in g["reds"]))
    return f'<div class="sc">{". ".join(parts)}.</div>' if parts else ""

def fmt_final(g, show_group=True, scorers=True, label=""):
    if len(g["teams"]) != 2: return ""
    a, h = g["teams"]
    if a["win"] or (not h["win"] and a["score"] > h["score"]): w, l = a, h
    else: w, l = h, a
    tie = w["score"] == l["score"] and not w["win"] and not l["win"]
    if tie: w, l = a, h
    loc = lambda t: ("at " if t["home"] and not g["neutral"] else "") + t["name"]
    extra = tags(g, show_group)
    det = g["detail"]
    if det in ("AET", "FT-ET") or "ET" in det and det != "FT": extra.insert(0, "a.e.t.")
    if w.get("so") is not None or l.get("so") is not None:
        sw = max((w, l), key=lambda t: t.get("so") or 0); sl = l if sw is w else w
        extra.append(f'{sw["name"]} win {sw.get("so")}-{sl.get("so")} on penalties')
    if w.get("agg") is not None and l.get("agg") is not None:
        aw, al = int(w["agg"]), int(l["agg"])
        adv = next((t for t in (w, l) if t.get("adv")), None)
        if adv is None and aw != al: adv = w if aw > al else l
        extra.append(f"agg. {aw}-{al}" + (f', {adv["name"]} advance' if adv else ""))
    ex = f' <span class="note">({e_("; ".join(extra))})</span>' if extra else ""
    lead = f'{e_(loc(w))} {w["score"]}' if tie else f'<b>{e_(loc(w))} {w["score"]}</b>'
    lb = f'<i class="lab">{e_(label)}</i> ' if label else ""
    return (f'<div class="g" data-t="{e_(a["name"]+" "+h["name"])}">{lb}{lead}, {e_(loc(l))} {l["score"]}{ex}'
            f'{scorers_line(g) if scorers else ""}</div>')

def fmt_live(g, show_group=True, label=""):
    a, h = g["teams"]
    ex = tags(g, show_group)
    nt = f' <span class="note">({e_("; ".join(ex))})</span>' if ex else ""
    lb = f'<i class="lab">{e_(label)}</i> ' if label else ""
    return (f'<div class="g" data-t="{e_(a["name"]+" "+h["name"])}"><div class="ln"><span>{lb}{e_(a["name"])} {a["score"]}, '
            f'{"vs." if g["neutral"] else "at"} {e_(h["name"])} {h["score"]}{nt}</span><span class="live">{e_(g["clock"] or g["detail"])}</span></div>{scorers_line(g)}</div>')

def fmt_sched(g, show_group=True, show_tv=True, label=""):
    a, h = g["teams"]
    ex = tags(g, show_group)
    if show_tv and g["tv"]: ex.append(" / ".join(g["tv"][:4]))
    nt = f' <span class="note">({e_("; ".join(ex))})</span>' if ex else ""
    if any(x in g["detail"] for x in ("Postponed", "Canceled", "Cancelled", "Suspended")):
        tm = g["detail"]
    else:
        tm = "TBA" if (not g["timevalid"] or g["detail"] in ("TBD", "TBA")) else tstr(g["when"])
    lb = f'<i class="lab">{e_(label)}</i> ' if label else ""
    return (f'<div class="ln g" data-t="{e_(a["name"]+" "+h["name"])}"><span>{lb}{e_(a["name"])} '
            f'{"vs." if g["neutral"] else "at"} {e_(h["name"])}{nt}</span><span>{e_(tm)}</span></div>')

def by_day(evs, prefix="", show_group=True, scorers=True):
    out = []
    for dy in sorted({g["when"].date() for g in evs}):
        gs = [g for g in evs if g["when"].date() == dy and len(g["teams"]) == 2]
        fin = [g for g in gs if g["state"] == "post"]
        live = [g for g in gs if g["state"] == "in"]
        pre = [g for g in gs if g["state"] == "pre"]
        lab = (prefix + " — " if prefix else "") + day_label(dy)
        if live: out.append(blk(lab + " · In progress", "".join(fmt_live(g, show_group) for g in live)))
        if fin: out.append(blk(lab + (" · Results" if pre or live else ""), "".join(fmt_final(g, show_group, scorers) for g in fin)))
        if pre: out.append(blk(lab + (" · Schedule" if fin or live else ""), "".join(fmt_sched(g, show_group) for g in pre)))
    return out

def standings(RES, slug, title="", big=False, short=True):
    d = RES.get(f"st|{slug}", {})
    groups = d.get("children") or []
    out = []
    for ch in groups:
        ents = (ch.get("standings") or {}).get("entries") or []
        if not ents: continue
        rows, legend = [], {}
        def sv(en, nm):
            for s in en.get("stats", []):
                if s.get("name") == nm: return s.get("displayValue", "")
            return ""
        def rk(en):
            try: return int(sv(en, "rank"))
            except Exception: return 999
        ents = sorted(ents, key=rk)
        if not any(sv(en, "gamesPlayed") not in ("", "0") for en in ents) and len(groups) > 1 and not big:
            pass
        for en in ents:
            t = en["team"]; nm = (t.get("shortDisplayName") if short else None) or t.get("displayName") or t.get("location")
            nt = en.get("note") or {}
            col = nt.get("color") or ""
            if nt.get("description"): legend[nt["description"]] = col
            gd = sv(en, "pointDifferential")
            cells = [sv(en, "rank"), nm, sv(en, "gamesPlayed")]
            if big: cells += [sv(en, "wins"), sv(en, "ties"), sv(en, "losses"), sv(en, "pointsFor"), sv(en, "pointsAgainst")]
            else: cells += [sv(en, "wins"), sv(en, "ties"), sv(en, "losses")]
            cells += [gd, sv(en, "points")]
            style = f' style="box-shadow:inset 3px 0 0 {e_(col)}"' if col else ""
            rows.append(f'<tr class="g" data-t="{e_(t.get("displayName",""))}">' + "".join((f"<td{style}>" if i == 0 else "<td>") + f"{e_(str(x))}</td>" for i, x in enumerate(cells)) + "</tr>")
        cols = ["", "Team", "P", "W", "D", "L"] + (["GF", "GA"] if big else []) + ["GD", "Pts"]
        th = "".join(f"<th>{c}</th>" for c in cols)
        lg = "".join(f'<span class="key"><span class="sw" style="background:{e_(c)}"></span>{e_(k)}</span>' for k, c in legend.items())
        name = ch.get("name") or ""
        head = (title + " — " + name) if (title and len(groups) > 1) else (title or name)
        out.append(f'<div class="blk {"wide" if big else ""}"><h3>{e_(head)}</h3><table class="st"><tr>{th}</tr>{"".join(rows)}</table>'
                   + (f'<div class="legend">{lg}</div>' if lg else "") + "</div>")
    return out

# ======================= page shell =======================
EXTRA_CSS = """
.sc{font-size:11px;color:#3b372f;margin:0 0 3px 8px;line-height:1.25}
.sc i{font-style:normal;font-weight:700}
.lg{margin:0 0 6px}
.lgh{column-span:all;font-family:Oswald,sans-serif;font-weight:600;font-size:15px;text-transform:uppercase;letter-spacing:.04em;margin:10px 0 6px;border-bottom:2px solid var(--rule);padding-bottom:1px}
.legend{font-size:10.5px;color:var(--soft);margin-top:3px;display:flex;flex-wrap:wrap;gap:2px 10px}
.legend .sw{display:inline-block;width:8px;height:8px;margin-right:3px;vertical-align:baseline}
.blk.wide{break-inside:avoid}
table.st td:nth-child(2){text-align:left;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:120px}
table.st th:nth-child(2){text-align:left}
table.st td:last-child{font-weight:700}
table.st td:first-child{padding-left:6px;width:22px}
.legend .sw{border:1px solid #bbb}
.blk.wide table.st{font-size:12px}
.g{break-inside:avoid}
.lab{font-style:normal;font-weight:700;font-size:10px;text-transform:uppercase;letter-spacing:.04em;color:var(--soft);margin-right:3px}
.lede{column-span:all;font-size:12.5px;margin:0 0 8px;font-style:italic;color:#3b372f}
.xlinks{text-align:center;font-family:Oswald,sans-serif;font-size:12px;text-transform:uppercase;letter-spacing:.05em;margin-top:6px}
.xlinks a{color:var(--ink);margin:0 8px}
.ln>span:first-child span{white-space:normal;text-align:left}
.ln>span:first-child{min-width:0}
table.st td+td,table.st th+th{padding-left:4px}
.blk.wide{column-span:none}
"""
TAB_CSS = """
.tabs{display:flex;justify-content:center;gap:0;margin:10px 0 0}
.tabs a{font-family:Oswald,sans-serif;font-weight:600;font-size:15px;text-transform:uppercase;letter-spacing:.08em;padding:6px 26px;border:2px solid var(--rule);color:var(--ink);text-decoration:none;cursor:pointer}
.tabs a+a{border-left:none}
.tabs a.on{background:var(--ink);color:var(--paper)}
.pane{display:none}.pane.on{display:block}
.mast .dateline .tdl{display:none}.mast .dateline .tdl.on{display:inline}
"""
def page(tabs, filename):
    css = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "style.css")).read() + EXTRA_CSS + TAB_CSS
    stamp = NOW.strftime("%-I:%M %p CT, %b. %-d")
    tabbar = "".join(f'<a href="#{t["id"]}" data-tab="{t["id"]}">{e_(t["label"])}</a>' for t in tabs)
    dl = "".join(f'<span class="tdl" data-tab="{t["id"]}">{e_(t["dateline"])}</span>' for t in tabs)
    panes = ""
    for t in tabs:
        p = t["id"][0] + "-"
        nav = "".join(f'<a href="#{p}{sid}">{e_(ti)}</a>' for sid, ti, h in t["sections"] if h)
        body = "".join(f'<section class="sport" id="{p}{sid}"><h2>{e_(ti)}</h2>{h}</section>' for sid, ti, h in t["sections"] if h)
        panes += f'<div class="pane" data-tab="{t["id"]}"><nav>{nav}</nav><main>{body}</main><footer>{t["footer"]}</footer></div>'
    html_ = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Soccer — Agate</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Roboto+Condensed:wght@400;700&family=Playfair+Display:wght@700;900&family=Oswald:wght@500;600&display=swap" rel="stylesheet">
<style>{css}</style></head><body><div class="wrap">
<header class="mast"><div class="kick">The Agate Page · Club and international soccer</div><h1>Soccer</h1>
<div class="dateline"><span>{dl}</span><span>All times Central</span><span>Updated {stamp}</span></div>
<div class="tabs">{tabbar}</div>
<div class="xlinks"><a href="{HUB}" target="_top">Nick\u2019s stuff</a></div></header>
<div class="filter"><input id="q" type="search" placeholder="Find a team (e.g., Arsenal, Mexico)…" aria-label="Filter by team"></div>
{panes}
</div>
<script>
const TABS={json.dumps([t["id"] for t in tabs])};
function show(id){{if(!TABS.includes(id))id=TABS[0];
document.querySelectorAll("[data-tab]").forEach(el=>el.classList.toggle("on",el.dataset.tab===id));}}
function route(){{const h=location.hash.slice(1);if(TABS.includes(h)){{show(h);window.scrollTo(0,0);}}
else if(h){{const el=document.getElementById(h);if(el){{show(el.closest(".pane").dataset.tab);el.scrollIntoView();}}else show(TABS[0]);}}else show(TABS[0]);}}
window.addEventListener("hashchange",route);route();
document.querySelectorAll(".tabs a").forEach(a=>a.addEventListener("click",e=>{{e.preventDefault();show(a.dataset.tab);try{{history.replaceState(null,"","#"+a.dataset.tab)}}catch(_){{}}window.scrollTo(0,0);}}));
document.querySelectorAll(".pane nav a").forEach(a=>a.addEventListener("click",e=>{{const el=document.getElementById(a.getAttribute("href").slice(1));if(el){{e.preventDefault();el.scrollIntoView();}}}}));
const q=document.getElementById("q");
q.addEventListener("input",()=>{{const v=q.value.trim().toLowerCase();
document.querySelectorAll(".g").forEach(el=>el.classList.toggle("hide",!!v&&!(el.dataset.t||"").toLowerCase().includes(v)));
document.querySelectorAll(".blk").forEach(b=>{{const a=b.querySelectorAll(".g").length,s=b.querySelectorAll(".g:not(.hide)").length;b.classList.toggle("hide",!!v&&(a===0||s===0));}});
document.querySelectorAll(".lg").forEach(l=>l.classList.toggle("hide",!!v&&!l.querySelector(".blk:not(.hide)")));
document.querySelectorAll("section.sport").forEach(s=>s.classList.toggle("hide",!!v&&!s.querySelector(".blk:not(.hide)")));}});
</script></body></html>"""
    open(filename, "w").write(html_)
    return len(html_)

def fmt_range(a, b):
    a, b = dt.date.fromisoformat(a), dt.date.fromisoformat(b)
    if a.month == b.month: return f"{a.strftime('%b.')} {a.day}–{b.day}".replace("Nov.", "Nov.")
    return f"{a.strftime('%b.')} {a.day}–{b.strftime('%b.')} {b.day}"

FUT_SID = {"UEFA Nations League": "uefa", "Concacaf Nations League": "concacaf", "AFCON qualifying": "caf", "Asian Cup": "afc", "Friendly": "friendlies"}
def future_rows():
    rows = []
    for ln in FUTURE_SRC.strip().splitlines():
        d, comp, stg, a, b, ven, n = ln.split("|")
        rows.append((dt.date.fromisoformat(d), comp, stg, a, b, ven, n == "N"))
    return [r for r in rows if r[0] > TODAY]
def future_blocks(sid):
    rs = [r for r in future_rows() if FUT_SID.get(r[1]) == sid]
    out = []
    for dy in sorted({r[0] for r in rs}):
        body = ""
        for _, comp, stg, a, b, ven, neu in [r for r in rs if r[0] == dy]:
            tag = "; ".join(x for x in (stg, ven) if x) if comp != "Friendly" else ven
            line = f"{e_(a)} vs. {e_(b)}" if neu else f"{e_(b)} at {e_(a)}"
            body += f'<div class="g" data-t="{e_(a+" "+b)}">{line}' + (f' <span class="note">({e_(tag)})</span>' if tag else "") + '</div>'
        out.append(blk("Upcoming — " + dy.strftime("%A, %b. %-d"), body))
    return out

# ======================= International =======================
def build_intl():
    req = {}
    for sid, _, slugs, ranges, stand, _b in INTL:
        for s in slugs:
            for r in ranges:
                for d in days_in(r):
                    req[f"sb|{s}|{d:%Y%m%d}"] = f"{SB}{s}/scoreboard?limit=500&dates={d:%Y%m%d}"
        for s in stand: req[f"st|{s}"] = f"{ST}{s}/standings"
    RES = fetch(req)
    os.makedirs("raw", exist_ok=True); json.dump(RES, open("raw/soccer_intl.json", "w"))
    errs = [k for k, v in RES.items() if "_err" in v]
    w0, w1 = dt.date.fromisoformat(WINDOW[0]), dt.date.fromisoformat(WINDOW[1])
    sections, counts = [], {}
    # Today / coming up first
    upcoming = []
    for sid, title, slugs, ranges, stand, blurb in INTL:
        evs = [dict(g, _slug=s) for s in slugs for g in events_of(RES, s)]
        evs.sort(key=lambda g: g["when"])
        counts[sid] = len(evs)
        parts = []
        if blurb: parts.append(f'<p class="lede">{blurb}</p>')
        win = [g for g in evs if w0 <= g["when"].date() <= w1 and sid not in ("u17", "women")]
        rest = [g for g in evs if g not in win]
        cur = [g for g in rest if g["when"].date() < dt.date.fromisoformat(NEXT_MEN[0])]
        nxt = [g for g in rest if g["when"].date() >= dt.date.fromisoformat(NEXT_MEN[0])]
        body = []
        if win: body += by_day(win)
        if cur: body += by_day(cur)
        if nxt: body += by_day(nxt, NEXT_MEN_NAME)
        body += future_blocks(sid)
        tables = []
        for s in stand:
            tables += standings(RES, s, "", short=False)
        if body: parts.append('<div class="cols">' + "".join(body) + "</div>")
        if tables: parts.append(f'<h3 class="lgh">Standings</h3><div class="cols">' + "".join(tables) + "</div>")
        sections.append((sid, title, "".join(parts) if (body or tables) else ""))
        for g in evs:
            if sid == "u17" or g["_slug"] == "fifa.friendly.w": continue  # user: no U-17 or women's friendlies in upcoming
            if g["state"] != "post" and g["when"].date() >= TODAY: upcoming.append((title, g))
    # Lead block: what's on now / next
    today_g = [(t, g) for t, g in upcoming if g["when"].date() == TODAY]
    lead = []
    if today_g:
        lead.append(blk(f"Today ({len(today_g)})", "".join(
            (fmt_live(g) if g["state"] == "in" else fmt_sched(g)).replace('<span>', f'<span><i class="note">{e_(t)}</i> ', 1) for t, g in today_g)))
    nxt = sorted({(t, g["when"].date()) for t, g in upcoming if g["when"].date() > TODAY}, key=lambda x: x[1])
    firsts = {}
    for t, d in nxt: firsts.setdefault(t, d)
    _sid_title = {sid: ti for sid, ti, *_ in INTL}
    for r in sorted(future_rows(), key=lambda r: r[0]):
        firsts.setdefault(_sid_title[FUT_SID[r[1]]], r[0])
    # rest of this month: also listed here (and still in their own sections)
    month_g = sorted([(t, g) for t, g in upcoming if TODAY < g["when"].date() and g["when"].month == TODAY.month and g["when"].year == TODAY.year], key=lambda x: x[1]["when"])
    for dy in sorted({g["when"].date() for t, g in month_g}):
        lead.append(blk(day_label(dy), "".join(fmt_sched(g, label=t) for t, g in month_g if g["when"].date() == dy)))
    lead.append(blk("Coming up", "".join(f'<div class="g" data-t="{e_(t)}"><b>{e_(t)}</b> — next games {e_(d.strftime("%a., %b. %-d"))}</div>' for t, d in firsts.items())
                    + f'<div class="g note">Women\'s window: {fmt_range(*NEXT_WOMEN)}. Men\'s: Dec. 9–Jan. 20 and Mar. 25–30.</div>'))
    sections.insert(0, ("now", "Now & Next", '<div class="cols">' + "".join(lead) + "</div>"))
    ttl = sum(1 for sid in counts for _ in range(counts[sid]))
    footer = (f'<p><b>Sources.</b> Scores, goalscorers, schedules, U.S. TV and standings: ESPN public scoreboard data. '
              f'Standings are ESPN\'s order; the colored edge marks the qualification or relegation zone named under each table. '
              f'Official tiebreakers can differ. TV is shown only where ESPN lists a U.S. broadcaster.</p>'
              f'<p>This page is refreshed after each international window and while tournaments are in progress. '
              f'International games, standings and dates of the next windows are set per window.</p>')
    print("intl | games:", counts, "| errors:", len(errs))
    return dict(id="intl", label="International", dateline=f"{WINDOW_NAME}: {fmt_range(*WINDOW)}", sections=sections, footer=footer)

# ======================= Club =======================
_SHORT = {"AFC Bournemouth": "Bournemouth", "Brighton & Hove Albion": "Brighton", "Tottenham Hotspur": "Tottenham", "Manchester City": "Man City",
          "Manchester United": "Man United", "Newcastle United": "Newcastle", "Nottingham Forest": "Forest", "Crystal Palace": "Palace",
          "Wolverhampton Wanderers": "Wolves", "West Bromwich Albion": "West Brom", "Sheffield United": "Sheff. Utd", "Sheffield Wednesday": "Sheff. Wed",
          "Queens Park Rangers": "QPR", "Leicester City": "Leicester", "Blackburn Rovers": "Blackburn", "Birmingham City": "B\u2019ham",
          "Oxford United": "Oxford", "Preston North End": "Preston", "Stoke City": "Stoke", "Swansea City": "Swansea", "Norwich City": "Norwich",
          "Cardiff City": "Cardiff", "Bristol City": "Bristol City", "Derby County": "Derby", "Hull City": "Hull", "Coventry City": "Coventry",
          "Leeds United": "Leeds", "Ipswich Town": "Ipswich", "Aston Villa": "Villa", "Middlesbrough": "Boro", "Huddersfield Town": "Huddersfield",
          "Charlton Athletic": "Charlton", "Birmingham": "B\u2019ham", "Southampton": "Soton", "Portsmouth": "Pompey", "Bolton Wanderers": "Bolton", "West Ham United": "West Ham", "Wolverhampton": "Wolves", "Real Betis": "Betis", "Athletic Club": "Athletic", "Racing Santander": "Racing", "Real Sociedad": "Sociedad", "Internazionale": "Inter", "Borussia Dortmund": "Dortmund", "Atl\u00e9tico Madrid": "Atl\u00e9tico", "Rayo Vallecano": "Rayo", "Atletico Madrid": "Atl\u00e9tico", "Borussia M\u00f6nchengladbach": "M\u2019gladbach", "Eintracht Frankfurt": "Frankfurt", "Bayer Leverkusen": "Leverkusen", "Werder Bremen": "Bremen", "Real Madrid": "Real Madrid", "Hamburg SV": "Hamburg", "Millwall": "Millwall", "Sunderland": "Sunderland"}
def _short(n): return _SHORT.get(n, n)

def build_club():
    days = [TODAY + dt.timedelta(i) for i in range(-BACK, AHEAD + 1)]
    req = {}
    for sid, _, leagues in CLUB:
        for slug, nm, tbl in leagues:
            for d in days: req[f"sb|{slug}|{d:%Y%m%d}"] = f"{SB}{slug}/scoreboard?limit=500&dates={d:%Y%m%d}"
            if tbl: req[f"st|{slug}"] = f"{ST}{slug}/standings"
    f0 = max(dt.date.fromisoformat(FEST[0]), days[-1] + dt.timedelta(1)); f1 = dt.date.fromisoformat(FEST[1])
    fdays = [f0 + dt.timedelta(i) for i in range((f1 - f0).days + 1)] if f0 <= f1 else []
    for slug, _ in FEST_LEAGUES:
        for d in fdays: req[f"sb|{slug}|{d:%Y%m%d}"] = f"{SB}{slug}/scoreboard?limit=500&dates={d:%Y%m%d}"
    RES = fetch(req)
    os.makedirs("raw", exist_ok=True); json.dump(RES, open("raw/soccer_club.json", "w"))
    errs = [k for k, v in RES.items() if "_err" in v]
    sections, counts, todays = [], {}, []
    for sid, title, leagues in CLUB:
        parts = []
        for slug, nm, tbl in leagues:
            evs = [g for g in events_of(RES, slug) if days[0] <= g["when"].date() <= days[-1]]
            counts[slug] = len(evs)
            tables = standings(RES, slug, "Table", big=slug in BIG_TABLE) if tbl else []
            if not evs and not tables: continue
            for g in evs:
                if g["when"].date() == TODAY: todays.append((nm, g))
            body = by_day(evs, show_group=True, scorers=SCORERS_ALL)
            if not evs: body = [note("No games", f"No {e_(nm)} games {fmt_range(str(days[0]), str(days[-1]))}.")]
            parts.append(f'<div class="lg"><h3 class="lgh">{e_(nm)}</h3><div class="cols">{"".join(body + tables)}</div></div>')
        sections.append((sid, title, "".join(parts)))
    # Today's schedule: Top leagues (chronological, mixed), then everything else grouped by league
    def one(g, label=""):
        return fmt_live(g, label=label) if g["state"] == "in" else fmt_final(g, scorers=False, label=label) if g["state"] == "post" else fmt_sched(g, label=label)
    top = sorted([(nm, g) for nm, g in todays if g["slug"] in TOP_TODAY], key=lambda x: x[1]["when"])
    rest = [(nm, g) for nm, g in todays if g["slug"] not in TOP_TODAY]
    tsec = []
    if top:
        tsec.append(("toptoday", "Today — Top Leagues", '<div class="cols">' + "".join(one(g, TOP_TODAY[g["slug"]]) for nm, g in top) + "</div>"))
    else:
        tsec.append(("toptoday", "Today — Top Leagues", '<div class="cols">' + note("Today", "No games today in the top leagues.") + "</div>"))
    tparts, seen = [], []
    for nm, g in sorted(rest, key=lambda x: x[1]["when"]):
        if nm not in seen: seen.append(nm)
    for nm in seen:
        gs = [g for n, g in rest if n == nm]
        tparts.append(blk(f"{nm} ({len(gs)})", "".join(one(g) for g in gs)))
    tsec.append(("today", "Today — Everything Else", '<div class="cols">' + "".join(tparts or [note("Today", "No other games today.")]) + "</div>"))
    if fdays:
        fall = []
        for slug, nm in FEST_LEAGUES:
            fe = [g for g in events_of(RES, slug) if fdays[0] <= g["when"].date() <= fdays[-1] and len(g["teams"]) == 2]
            for g in fe:
                g["tv"] = [x for x in g["tv"] if x not in FEST_BASE.get(slug, ())]  # league-wide service is in the notes
                g = dict(g, teams=[dict(t, name=_short(t["name"])) for t in g["teams"]])
                fall.append((FEST_LABEL.get(slug, nm), g))
            counts["fest|" + slug] = len(fe)
        if fall:
            fall.sort(key=lambda x: x[1]["when"])
            fblks = [blk("U.S. TV", "".join(f'<div class="note"><b>{e_(nm)}.</b> {e_((lambda t: t[:1].upper() + t[1:])(FEST_NOTES[sl].split(": ", 1)[1] if FEST_NOTES[sl].split(":")[0] == nm else FEST_NOTES[sl]))}</div>' for sl, nm in FEST_LEAGUES))]
            fblks.append(blk("Printable", '<div class="note"><a href="../festive/festive-fixtures-2026-27.pdf">One-page PDF, in kickoff order</a> (as of Dec. 10; times can change).</div>'))
            for dy in sorted({g["when"].date() for _, g in fall}):
                fblks.append(blk(day_label(dy), "".join(fmt_sched(g, show_group=False, label=lb) for lb, g in fall if g["when"].date() == dy)))
            tsec.append(("festive", "Festive Fixtures", '<div class="cols">' + "".join(fblks) + "</div>"))
    sections[0:0] = tsec
    footer = (f'<p><b>Sources.</b> Scores, goalscorers, fixtures, U.S. TV and tables: ESPN public scoreboard data. '
              f'Festive fixtures ({fmt_range(*FEST)}) are the Premier League, Championship, La Liga, Serie A and Bundesliga (MLS is in its offseason); where ESPN lists no U.S. channel, the league\'s U.S. rights holder is shown from NBC Sports, USA Sports/Bundesliga, ESPN, Paramount+ and beIN announcements, so check the channel closer to kickoff. '
              f'Results cover the last {BACK} days and fixtures the next {AHEAD}. Tables are ESPN\'s order; the colored edge marks the zone named under each table. '
              f'TV is shown where ESPN lists a U.S. broadcaster; Liga MX channels are added by hand from WorldSoccerTalk\'s listing (ESPN has none), so confirm before kickoff.</p>'
              '')
    print("club | games:", sum(counts.values()), "| leagues with games:", sum(1 for v in counts.values() if v),
          "| empty:", [k for k, v in counts.items() if not v], "| errors:", len(errs))
    return dict(id="club", label="Club", dateline=TODAY.strftime("%A, %B %-d, %Y") + f" · results {BACK} days back, fixtures {AHEAD} ahead",
                sections=sections, footer=footer)

# Both tabs are always rebuilt (one page). Club first = default tab.
_tabs = [build_club(), build_intl()]
print("soccer.html bytes:", page(_tabs, "soccer.html"))
