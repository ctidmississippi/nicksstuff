"""Winter calendar as data. The page picks the right week automatically from today's date (Central);
past events drop off on their own. Add new events here (start, end, text, when-label, highlight)."""
import datetime as dt
from zoneinfo import ZoneInfo
D = lambda m, d, y=2026: dt.date(y, m, d)
# (start, end, text, label, highlight, big)  big=True also appears in "Big dates" after the near-term weeks
EV = [
 (D(12,7), D(12,13), 'Luge World Cup · PyeongChang, South Korea', 'race week Dec. 7-13', False, False),
 (D(12,9), D(12,12), 'Halfpipe World Cup · Secret Garden, China (snowboard &amp; freeski)', 'Wed.-Sat., Dec. 9-12', False, False),
 (D(12,10), D(12,13), 'Biathlon World Cup · Le Grand-Bornand, France', 'Pursuits Sat.: women 5:15 a.m., men 7:45 a.m.', False, False),
 (D(12,10), D(12,13), 'Figure skating · Grand Prix Final · Chongqing, China', 'Women’s, pairs free skates Sat. early', True, False),
 (D(12,10), D(12,13), 'Slopestyle World Cup · Breckenridge, Colo. (snowboard &amp; freeski)', 'Finals Sat. (ski), Sun. (board) · 1 p.m.', False, False),
 (D(12,11), D(12,11), 'Alpine · women’s downhill · Beaver Creek, Colo.', 'Fri., Dec. 11 · noon', True, False),
 (D(12,11), D(12,11), 'Ski jumping · men’s team · Titisee-Neustadt, Germany', 'Fri., Dec. 11 · 9:10 a.m.', False, False),
 (D(12,11), D(12,13), 'Cross-country · Davos, Switzerland (team sprint Fri., sprint Sat., 5K Sun.)', 'Fri.-Sun., Dec. 11-13', False, False),
 (D(12,11), D(12,13), 'Speedskating World Cup 4 · Stavanger, Norway', 'Fri.-Sun., Dec. 11-13', False, False),
 (D(12,11), D(12,13), 'Snowboard cross · Cervinia, Italy', 'Fri.-Sun., Dec. 11-13', False, False),
 (D(12,12), D(12,12), 'Alpine · men’s giant slalom · Val d’Isère, France', 'Sat., Dec. 12', False, False),
 (D(12,12), D(12,12), 'Alpine · women’s downhill #2 · Beaver Creek', 'Sat., Dec. 12', False, False),
 (D(12,12), D(12,13), 'Ski jumping · men’s and women’s individual · Titisee-Neustadt', 'Sat.-Sun., Dec. 12-13', False, False),
 (D(12,12), D(12,12), 'Moguls World Cup opener · Ruka, Finland', 'Sat., Dec. 12', False, False),
 (D(12,13), D(12,13), 'Alpine · men’s slalom · Val d’Isère', 'Sun., Dec. 13', False, False),
 (D(12,13), D(12,13), 'Alpine · women’s super-G · Beaver Creek', 'Sun., Dec. 13', False, False),
 (D(12,14), D(12,20), 'Luge World Cup · Yanqing, China', 'race week Dec. 14-20', False, False),
 (D(12,17), D(12,17), 'Alpine · men’s downhill (make-up) · Val Gardena, Italy', 'Thu., Dec. 17', False, False),
 (D(12,17), D(12,19), 'Halfpipe · Copper Mountain, Colo. (U.S. Grand Prix)', 'Dec. 17-19', False, False),
 (D(12,18), D(12,19), 'Alpine · men’s super-G, downhill · Val Gardena', 'Fri.-Sat., Dec. 18-19', False, False),
 (D(12,18), D(12,19), 'Alpine · women’s super-Gs · St. Moritz, Switzerland', 'Fri.-Sat., Dec. 18-19', False, False),
 (D(12,19), D(12,20), 'Ski jumping · Engelberg, Switzerland', 'Sat.-Sun., Dec. 19-20', False, False),
 (D(12,20), D(12,20), 'Alpine · women’s giant slalom · St. Moritz', 'Sun., Dec. 20', False, False),
 (D(12,20), D(12,20), 'Alpine · men’s giant slalom · Alta Badia, Italy', 'Sun., Dec. 20', False, False),
 (D(12,21), D(12,21), 'Alpine · men’s slalom · Alta Badia', 'Mon., Dec. 21', False, False),
 (D(12,22), D(12,22), 'Alpine · women’s slalom · Courchevel, France', 'Tue., Dec. 22', False, False),
 (D(12,23), D(12,23), 'Alpine · men’s slalom · Madonna di Campiglio, Italy', 'Wed., Dec. 23', False, False),
 (D(12,26), D(12,26), 'World Junior Hockey Championship opens · Edmonton &amp; Red Deer, Alta.', 'Sat., Dec. 26', True, False),
 (D(12,28), D(12,29), 'Four Hills ski jumping begins · women Oberstdorf Dec. 28; men Oberstdorf Dec. 29', 'Dec. 28-29', False, False),
 (D(12,28), D(12,29), 'Alpine · men’s downhill, super-G · Bormio, Italy', 'Mon.-Tue., Dec. 28-29', False, False),
 (D(12,28), D(12,29), 'Alpine · women’s giant slalom, slalom · Gosau, Austria', 'Mon.-Tue., Dec. 28-29', False, False),
 (D(1,1,2027), D(1,3,2027), 'Tour de Ski begins · Les Rousses, France', 'Jan. 1-3, 2027', False, True),
 (D(2,1,2027), D(2,7,2027), 'Luge World Championships · Innsbruck-Igls, Austria', 'Feb. 1-7, 2027', False, True),
 (D(2,1,2027), D(2,14,2027), 'FIS Alpine World Ski Championships · Crans-Montana, Switzerland', 'Feb. 1-14, 2027', False, True),
 (D(2,10,2027), D(2,21,2027), 'Biathlon World Championships · Otepää, Estonia', 'Feb. 10-21, 2027', False, True),
 (D(2,22,2027), D(3,7,2027), 'Nordic World Ski Championships · Falun, Sweden', 'Feb. 22-March 7, 2027', False, True),
 (D(3,12,2027), D(3,14,2027), 'Short track World Championships · Seoul', 'March 12-14, 2027', False, True),
 (D(3,19,2027), D(3,21,2027), 'Ski jumping World Cup Finals · Planica, Slovenia', 'March 19-21, 2027', False, True),
 (D(3,20,2027), D(3,25,2027), 'Alpine World Cup Finals · Sun Valley, Idaho', 'March 20-25, 2027', False, True),
 (D(2,2,2030), D(2,17,2030), 'Winter Olympics · French Alps', 'Feb. 2-17, 2030', True, True),
]

def windows(today=None):
    today = today or dt.datetime.now(ZoneInfo('America/Chicago')).date()
    w = []
    s = today
    for i in range(3):
        e = s + dt.timedelta(days=6 if i < 2 else 14)
        w.append((s, e))
        s = e + dt.timedelta(days=1)
    return today, w

def _lab(a, b):
    f = lambda d: d.strftime('%b. ') .replace('May.', 'May') + str(d.day)
    return f(a) + '-' + (str(b.day) if a.month == b.month else f(b))

def build_cal(block, sub, row, nt, pwhl_events=()):
    today, w = windows()
    rows = []
    allev = [(a, b, t, l, h, bg) for a, b, t, l, h, bg in EV] + list(pwhl_events)
    for i, (s, e) in enumerate(w):
        got = sorted([x for x in allev if not x[5] and x[1] >= s and x[0] <= e], key=lambda x: (x[0], x[1], x[2]))
        got = [x for x in got if x[1] >= today]
        if not got:
            continue
        head = ('This week' if i == 0 else 'Next week' if i == 1 else 'Later') + ' · ' + _lab(s, e)
        rows.append(sub(head))
        for a, b, t, l, h, bg in got:
            rows.append(row(t, l, 'hlr' if h else ''))
    big = sorted([x for x in allev if x[5] and x[1] >= today], key=lambda x: x[0])
    if big:
        rows.append(sub('Big dates, 2027 and beyond'))
        for a, b, t, l, h, bg in big:
            rows.append(row(t, l, 'hlr' if h else ''))
    rows.append(nt('The calendar picks the current week from today’s date and drops finished events on its own. Dates from the FIS, IBU, ISU, FIL, IBSF and PWHL calendars; weather has already cancelled or moved races, so check before travelling. Times are Central and shown only where the organizer has published them. Luge dates are race-week windows. PWHL games come from ESPN.'))
    return block('Winter Sports Calendar · ' + _lab(today, w[-1][1]), rows)
