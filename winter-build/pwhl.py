"""PWHL results and schedule from ESPN's public scoreboard (automatic; no hand entry)."""
import datetime as dt, json, urllib.request
from zoneinfo import ZoneInfo
CT = ZoneInfo('America/Chicago')
BASE = 'https://site.api.espn.com/apis/site/v2/sports/hockey/pwhl/scoreboard?dates='
NAMES = {'VGS': 'Las Vegas', 'SJ': 'San Jose', 'NY': 'New York', 'MIN': 'Minnesota', 'MTL': 'Montréal'}

def _get(day):
    req = urllib.request.Request(BASE + day.strftime('%Y%m%d'), headers={'User-Agent': 'agate-winter/1.0', 'Accept-Encoding': 'identity'})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r).get('events', [])

def fetch(back=5, ahead=14, today=None):
    today = today or dt.datetime.now(CT).date()
    seen = {}
    for i in range(-back - 1, ahead + 2):
        try:
            for e in _get(today + dt.timedelta(days=i)):
                seen[e['id']] = e
        except Exception:
            continue
    out = []
    for e in seen.values():
        c = e['competitions'][0]
        home = next(t for t in c['competitors'] if t['homeAway'] == 'home')
        away = next(t for t in c['competitors'] if t['homeAway'] == 'away')
        when = dt.datetime.strptime(e['date'], '%Y-%m-%dT%H:%MZ').replace(tzinfo=dt.timezone.utc).astimezone(CT)
        out.append(dict(when=when, state=e['status']['type']['state'], detail=e['status']['type'].get('shortDetail', ''),
                        home=home, away=away))
    return sorted(out, key=lambda g: g['when']), today

def _nm(t):
    n = t['team']['displayName']
    return NAMES.get(t['team'].get('abbreviation'), n.rsplit(' ', 1)[0] if t['team']['abbreviation'] != 'MTL' else 'Montréal')

def _day(w):
    return w.strftime('%a., %b. ').replace('Dec.', 'Dec.') + str(w.day)

def _time(w):
    h = w.hour % 12 or 12
    return f"{h}{':%02d' % w.minute if w.minute else ''} {'a.m.' if w.hour < 12 else 'p.m.'}"

def result_rows(row, H, back=5, today=None):
    games, today = fetch(back, 0, today)
    rows = []
    for g in reversed([g for g in games if g['state'] == 'post' and g['when'].date() >= today - dt.timedelta(days=back)]):
        a, h = g['away'], g['home']
        sa, sh = int(a.get('score') or 0), int(h.get('score') or 0)
        w, l = (a, h) if sa > sh else (h, a)
        extra = ''
        d = g['detail']
        if 'OT' in d or 'SO' in d:
            extra = ' (' + d.replace('Final/', '') + ')'
        rows.append(row(f"<b>{_nm(w)} {max(sa, sh)}</b>, {_nm(l)} {min(sa, sh)}{extra}", _day(g['when'])))
    return rows

def schedule_rows(row, H, ahead=8, today=None, start=None, end=None):
    games, today = fetch(0, ahead if not end else 40, today)
    rows = []
    for g in games:
        d = g['when'].date()
        if g['state'] == 'pre' and (start or today) <= d <= (end or today + dt.timedelta(days=ahead)):
            rows.append(row(f"{_nm(g['away'])} at {_nm(g['home'])}", f"{_day(g['when'])} · {_time(g['when'])}"))
    return rows
