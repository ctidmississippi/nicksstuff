"""Winter calendar as data. The page picks the right week automatically from today's date (Central);
past events drop off on their own. Add new events here (start, end, text, when-label, highlight)."""
import datetime as dt
from zoneinfo import ZoneInfo
D = lambda m, d, y=2026: dt.date(y, m, d)
# (start, end, text, label, highlight, big)  big=True also appears in "Big dates" after the near-term weeks
EV = [
 (D(12,10), D(12,13), 'Slopestyle World Cup · Breckenridge, Colo. (snowboard &amp; freeski)', 'Snowboard finals Sun., Dec. 13 · 1 p.m.', False, False),
 (D(12,13), D(12,13), 'Alpine · women’s super-G · Beaver Creek', 'Sun., Dec. 13 · noon', True, False),
 (D(12,15), D(12,20), 'Curling · Grand Slam Players’ Cup · Kingston, Ont.', 'Finals Sun., Dec. 20 · women 11 a.m., men 3 p.m. CT', False, False),
 (D(12,17), D(12,20), 'Halfpipe · Copper Mountain, Colo. (U.S. Grand Prix)', 'Dec. 17-20 · finals Sat.-Sun., 11 a.m. CT', False, False),
 (D(12,18), D(12,19), 'Ski cross · Innichen, Italy', 'Finals Fri., Dec. 18 and Sat., Dec. 19 (done)', False, False),
 (D(12,18), D(12,20), 'Bobsled &amp; skeleton World Cup · Cortina d’Ampezzo, Italy', 'Dec. 18-20', False, False),
 (D(12,18), D(12,19), 'Alpine · men’s downhill · Val Gardena (cancelled; Friday’s super-G also cancelled)', 'Sat., Dec. 19 · no make-up date', False, False),
 (D(12,18), D(12,19), 'Alpine · women’s super-G · St. Moritz, Switzerland (cancelled)', 'Sat., Dec. 19 · no make-up date', False, False),
 (D(12,20), D(12,20), 'Luge World Cup · Yanqing, China (mixed events)', 'Sun., Dec. 20', False, False),
 (D(12,20), D(12,20), 'Ski jumping · Engelberg, Switzerland', 'Sun., Dec. 20 · women 6:30 a.m.; men 9 a.m. CT', False, False),
 (D(12,20), D(12,20), 'Alpine · women’s giant slalom · St. Moritz', 'Sun., Dec. 20', False, False),
 (D(12,20), D(12,20), 'Alpine · men’s giant slalom · Alta Badia, Italy', 'Sun., Dec. 20', False, False),
 (D(12,21), D(12,21), 'Alpine · men’s slalom · Alta Badia', 'Mon., Dec. 21', False, False),
 (D(12,22), D(12,22), 'Alpine · women’s slalom · Courchevel, France', 'Tue., Dec. 22', False, False),
 (D(12,23), D(12,23), 'Alpine · men’s slalom · Madonna di Campiglio, Italy', 'Wed., Dec. 23', False, False),
 (D(12,21), D(12,21), 'World Juniors exhibition · United States vs. Latvia', 'Mon., Dec. 21', False, False),
 (D(12,22), D(12,22), 'World Juniors exhibition · Canada vs. Sweden · Edmonton', 'Tue., Dec. 22 · 5 p.m. CT', False, False),
 (D(12,23), D(12,23), 'World Juniors exhibition · United States vs. Czechia · Blackfalds, Alta.', 'Wed., Dec. 23 · 8 p.m. CT', False, False),
 (D(12,26), D(12,26), 'World Junior Hockey Championship opens · Edmonton &amp; Red Deer, Alta. · Czechia-Norway noon, Sweden-Finland 2:30, Canada-Switzerland 5 p.m. (Rogers Place), United States-Germany 7:30 p.m. (Red Deer)', 'Sat., Dec. 26 · times CT', True, False),
 (D(12,27), D(12,27), 'World Juniors · Czechia-Latvia noon (Edmonton), Sweden-Slovakia 2:30 (Red Deer), Switzerland-Norway 5 p.m. (Edmonton), Germany-Finland 7:30 p.m. (Red Deer)', 'Sun., Dec. 27 · times CT', False, False),
 (D(12,29), D(12,29), 'World Juniors · Switzerland-Czechia noon (Edmonton), Finland-United States 2:30 p.m. (Red Deer), Norway-Canada 5 p.m. (Edmonton), Sweden-Germany 7:30 p.m. (Red Deer)', 'Tue., Dec. 29 · times CT (done)', False, False),
 (D(12,31), D(12,31), 'World Juniors · Latvia-Switzerland noon (Edmonton), Finland-Slovakia 2:30 p.m. (Red Deer), Czechia-Canada 5 p.m. (Edmonton), United States-Sweden 7:30 p.m. (Red Deer)', 'Thu., Dec. 31 · times CT', False, False),
 (D(1,2,2027), D(1,2,2027), 'World Juniors · relegation game Norway-Germany 10 a.m. (Edmonton); quarterfinals Switzerland-Finland noon (Red Deer), Sweden-Czechia 2:30 p.m. (Edmonton), Latvia-United States 5 p.m. (Red Deer), Slovakia-Canada 7:30 p.m. (Edmonton)', 'Sat., Jan. 2 · times CT', True, False),
 (D(12,31), D(1,1,2027), 'Four Hills ski jumping · Garmisch-Partenkirchen · women Dec. 31; men Jan. 1', 'Dec. 31-Jan. 1', False, False),
 (D(1,2,2027), D(1,3,2027), 'Biathlon World Cup · Pokljuka, Slovenia', 'Jan. 2-3', False, False),
 (D(1,2,2027), D(1,3,2027), 'Four Hills ski jumping · Innsbruck · women Jan. 2; men Jan. 3', 'Jan. 2-3', False, False),
 (D(12,29), D(12,29), 'Four Hills ski jumping · men’s opening event, Oberstdorf', 'Tue., Dec. 29 · 9:30 a.m. CT', False, False),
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
    return block('Winter Sports Calendar · ' + _lab(today, w[-1][1]), rows)
