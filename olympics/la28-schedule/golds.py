"""Which events in a session are the gold-medal events. The olympics.com schedule flags how many gold-medal
events each session has (gold_medals); this picks that many event names from the session's list."""
import re
SKIP = re.compile(r"semi|quarter|repechage|bronze|small final|final [b-z]\b|final for (?!gold)|for places?|fnls for|qualif|heats?\b|round of|round [123]\b|1/\d|first round|prelim|pool|group|classification|placing|knockout|time trials", re.I)
TIERS = [
    re.compile(r"gold", re.I),
    re.compile(r"big final|laser run|points race 4/4|final race 2|medal round-rotation 2|decathlon 1500m|heptathlon 800m", re.I),
    re.compile(r"\bfinal a\b|(^|\W)final$|finals?$|final -|- final|\bfinal\b(?!,)", re.I),
    re.compile(r"marathon|race walk|10km|road race|time trial|round 4|mixed team round 2|routine|grand prix|cross-country|relay$|\d+kg$|individual final|team final", re.I),
]
def pick(sport, event, g):
    units = [u for u in event.split("; ") if u]
    if g <= 0: return []
    if sport == "Weightlifting" and len(units) == g: return units
    chosen = []
    for t in TIERS:
        for u in units:
            if u in chosen: continue
            if t is not TIERS[0] and t is not TIERS[1] and SKIP.search(u): continue
            if t.search(u): chosen.append(u)
            if len(chosen) == g: return chosen
    if len(units) == g: return units
    return None  # could not tell: caller lists the session as a whole

def name(sport, u):
    s = u
    s = re.sub(r"Mixed Team Final Medal Round-Rotation 2", "Mixed Team Final", s)
    s = re.sub(r"^(Men's|Women's) Final, Laser Run$", r"\1 Modern Pentathlon", s)
    s = re.sub(r"Decathlon 1500m.*", "Decathlon", s); s = re.sub(r"Heptathlon 800m.*", "Heptathlon", s)
    s = re.sub(r",? Points Race 4/4", "", s)
    s = re.sub(r" Final Race 2$", "", s)
    s = re.sub(r",? (Final for Gold|Finals? - For Gold|Finals - Gold|Big Final)$", " final", s)
    s = re.sub(r",? Final$", " final", s) if sport == "Cycling Track" else s
    s = re.sub(r"\s+", " ", s).strip()
    return s
