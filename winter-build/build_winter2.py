import re, os
s=open('index.html').read()
head=s[:s.index('</head>')]
head=re.sub(r'<title>.*?</title>','<title>The Winter Agate</title>',head,flags=re.S)
head=head.replace('The Agate Page · Monday, November 16, 2026','The Winter Agate · Thursday, December 10, 2026')
head+='<style>.agblock.watch{border:1px solid currentColor;padding:4px 6px 2px;background:rgba(127,127,127,.07)}.agblock.watch h5{margin-top:0}@media print{.seasonpage{break-before:page;margin-top:0}}</style>'
scripts=s[s.index('<script>', s.index('<div class="colophon">')):]
exec(open('winter_more.py').read())
exec(open('season.py').read())
exec(open('watch.py').read())
exec(open('wjc.py').read())
exec(open('winter.py').read().split("new = '<div")[0].replace("src = open('/home/claude/agate.html').read()","src=''"))
exec(open('winter_new.py').read())
def grp(t,*bl): return f'<div class="sportgrp"><h3 class="sport">{t}</h3>'+watch.get(t,'')+''.join(bl)+'</div>'
def card(k,name,val,f): return f'<div class="card"><div class="k">{k}</div><div class="r w"><span>{name}</span><b>{val}</b></div><div class="f">{f}</div></div>'
cal = block('Winter Sports Calendar · Dec. 7-31', [
  sub('This week · Dec. 7-13'),
  row('Luge World Cup · PyeongChang, South Korea', 'race week Dec. 7-13'),
    row('Halfpipe World Cup · Secret Garden, China (snowboard &amp; freeski)', 'Wed.-Sat., Dec. 9-12'),
  row('Biathlon World Cup · Le Grand-Bornand, France (women’s sprint Thu.; men’s sprint Fri.)', 'Thu.-Sun., Dec. 10-13'),
  row('Figure skating · Grand Prix Final · Chongqing, China', 'Thu.-Sun., Dec. 10-13', 'hlr'),
  row('Slopestyle World Cup · Breckenridge, Colo. (snowboard &amp; freeski)', 'Thu.-Sun., Dec. 10-13'),
  row('Alpine · women’s downhill · Beaver Creek, Colo.', 'Fri., Dec. 11 · noon', 'hlr'),
  row('Ski jumping · men’s team · Titisee-Neustadt, Germany', 'Fri., Dec. 11'),
  row('Cross-country · Davos, Switzerland (team sprint Fri., sprint Sat., 5K Sun.)', 'Fri.-Sun., Dec. 11-13'),
  row('Speedskating World Cup 4 · Stavanger, Norway', 'Fri.-Sun., Dec. 11-13'),
  row('Snowboard cross · Cervinia, Italy', 'Fri.-Sun., Dec. 11-13'),
  row('Alpine · men’s giant slalom · Val d’Isère, France', 'Sat., Dec. 12'),
  row('Alpine · women’s downhill #2 · Beaver Creek', 'Sat., Dec. 12'),
  row('Ski jumping · men’s and women’s individual · Titisee-Neustadt', 'Sat.-Sun., Dec. 12-13'),
  row('Moguls World Cup opener · Ruka, Finland', 'Sat., Dec. 12'),
    row('Alpine · men’s slalom · Val d’Isère', 'Sun., Dec. 13'),
  row('Alpine · women’s super-G · Beaver Creek', 'Sun., Dec. 13'),
  sub('Dec. 14-20'),
  row('Luge World Cup · Yanqing, China', 'race week Dec. 14-20'),
  row('Alpine · men’s downhill (make-up) · Val Gardena, Italy', 'Thu., Dec. 17'),
  row('Halfpipe · Copper Mountain, Colo. (U.S. Grand Prix)', 'Dec. 17-20'),
  row('Alpine · men’s super-G, downhill · Val Gardena', 'Fri.-Sat., Dec. 18-19'),
  row('Alpine · women’s super-Gs · St. Moritz, Switzerland', 'Fri.-Sat., Dec. 18-19'),
  row('Ski jumping · Engelberg, Switzerland', 'Sat.-Sun., Dec. 19-20'),
  row('Alpine · women’s giant slalom · St. Moritz', 'Sun., Dec. 20'),
  row('Alpine · men’s giant slalom · Alta Badia, Italy', 'Sun., Dec. 20'),
    sub('Dec. 21-31'),
  row('Alpine · men’s slalom · Alta Badia', 'Mon., Dec. 21'),
  row('Alpine · women’s slalom · Courchevel, France', 'Tue., Dec. 22'),
  row('Alpine · men’s slalom · Madonna di Campiglio, Italy', 'Wed., Dec. 23'),
  row('World Junior Hockey Championship opens · Edmonton &amp; Red Deer, Alta.', 'Sat., Dec. 26', 'hlr'),
  row('Four Hills ski jumping begins · women Oberstdorf Dec. 28; men Oberstdorf Dec. 29', 'Dec. 28-29'),
  row('Alpine · men’s downhill, super-G · Bormio, Italy', 'Mon.-Tue., Dec. 28-29'),
  row('Alpine · women’s giant slalom, slalom · Gosau, Austria', 'Mon.-Tue., Dec. 28-29'),
  sub('Big dates, 2027 and beyond'),
  row('Tour de Ski begins · Les Rousses, France', 'Jan. 1-3, 2027'),
  row('Luge World Championships · Innsbruck-Igls, Austria', 'Feb. 1-7, 2027'),
  row('FIS Alpine World Ski Championships · Crans-Montana, Switzerland', 'Feb. 1-14, 2027'),
  row('Biathlon World Championships · Otepää, Estonia', 'Feb. 10-21, 2027'),
  row('Nordic World Ski Championships · Falun, Sweden', 'Feb. 22-March 7, 2027'),
  row('Short track World Championships · Seoul', 'March 12-14, 2027'),
  row('Ski jumping World Cup Finals · Planica, Slovenia', 'March 19-21, 2027'),
  row('Alpine World Cup Finals · Sun Valley, Idaho', 'March 20-25, 2027'),
  row('Winter Olympics · French Alps', 'Feb. 2-17, 2030', 'hlr'),
  nt('Dates from the FIS, IBU, ISU, FIL, IBSF and PWHL calendars as of Dec. 7; weather has already cancelled or moved races, so check before travelling. Times are Central and shown only where the organizer has published them. Luge dates are race-week windows.'),
])
def _pwhl_card():
    try:
        import pwhl
        g=[x for x in pwhl.fetch(5,0)[0] if x['state']=='post'][-1]
        a,h=g['away'],g['home'];sa,sh=int(a['score']),int(h['score'])
        w,l=(a,h) if sa>sh else (h,a)
        return [card('PWHL',f"{pwhl._nm(w)} {max(sa,sh)}, {pwhl._nm(l)} {min(sa,sh)}",'Final',g['when'].strftime('%a.'))]
    except Exception:
        return []
strip='<section class="strip"><div class="hd">Latest Winners<span>Through Thursday morning, Dec. 10</span></div>'+''.join([
 card('Alpine · M GS','Marco Odermatt, SUI','56th win','Beaver Creek · Sun.'),
 card('Alpine · M SG','Raphael Haaser, AUT','1:09.76','Beaver Creek · Sat.'),
 card('Cross-country · M 20K','J.H. Klæbo, NOR','45:42.6','Trondheim · Sun.'),
 card('Speed · M 1,000','Jordan Stolz, USA','1:07.150','Heerenveen · Sat.'),
 card('Snowboard · M big air','Hiromu Watanabe, JPN','183.75','Beijing · Sat.'),
 card('Biathlon · M pursuit','Éric Perrot, FRA','31:32.6','Hochfilzen · Sat.'),
 card('Biathlon · W sprint','Elvira Öberg, SWE','19:52.4','Le Grand-Bornand · Thu.'),
 *_pwhl_card(),
])+'</section>'
names=['This Week &amp; Calendar','2026-27 Season Calendar','Alpine Skiing','Nordic','Speedskating','Figure Skating','Short Track','Sliding','Snowboard','Freestyle','Curling','Hockey']
navn=['This Week','Alpine','Nordic','Speed','Figure','Short Track','Sliding','Snowboard','Freestyle','Curling','Hockey','<b>Full 2026-27 Calendar</b>']
nav='<nav class="idx" id="idx">'+''.join(f'<a href="#g{i}">{n}</a>' for i,n in enumerate(navn))+'<span class="tl"><input aria-label="Find an athlete or country" id="q" placeholder="Find an athlete or country" type="search"/><span class="cnt" id="cnt"></span><button id="nx" title="Next match" type="button">Next ›</button><button id="cp" type="button" aria-pressed="false" title="Denser type and more columns">Compact</button><span class="size">A<input aria-label="Type size" id="sz" max="15" min="10" step="0.5" type="range" value="11.5"/><b style="font-size:14px">A</b></span></span></nav>'
body=f'''</head>
<body>
<div class="wrap">
<header class="amast">
<div class="over">The Daily Mississippian · Section B3</div>
<h1>The Winter Agate</h1>
<div class="motto">“Every slalom, every jump, every split. The Olympic winter sports, in small type.”</div>
</header>
<div class="dl"><span><b>Thursday Edition</b> · December 10, 2026</span><span>Oxford, Miss. — Results through Thursday morning, Dec. 10 · checked Thursday</span><span><b>Grand Prix Final opens today</b> · Chongqing · Women’s downhill Friday · Beaver Creek</span></div>
{nav}
{strip}
<div class="agate">
{grp(names[0],cal)}{grp(names[2],alpine_m,alpine_w,alpine_sched)}{grp(names[3],nordic,xc,biath)}{grp(names[4],speed)}{grp(names[5],figure)}{grp(names[6],shorttrack)}{grp(names[7],sliding)}{grp(names[8],snow)}{grp(names[9],free)}{grp(names[10],curling)}{grp(names[11],hockey,wjc_block)}</div>
<div class="agate seasonpage">{grp(names[1],season_blocks)}</div>
<div class="colophon"><b>How this page was made.</b> Results and calendars come from FIS, IBU, ISU, FIL, IBSF and PWHL pages and from Reuters, AP, NBC Sports, CBC, Xinhua, U.S. Speedskating, U.S. Figure Skating, ProXCskiing and FasterSkier reports, checked Thursday, Dec. 10. Where a report did not give a full podium or time, the box shows what was found or says so. A companion to <a href="https://claude.ai/artifact/AEBpiEbxopYwtfHZMAaZTe"><u>The Agate Page</u></a>, <a href="https://claude.ai/artifact/3xGavDcn49S4NSbAuKtFP1"><u>The Track Agate</u></a>, <a href="https://claude.ai/artifact/L7dqn6fcaiNo9crMmxJRsf"><u>The Summer Agate</u></a> and <a href="https://claude.ai/artifact/XHn4FBXXGveWK3EDbCg7DR"><u>The Daily Mississippian</u></a>; not affiliated with the University of Mississippi student newspaper.</div>
</div>
'''
os.makedirs('out',exist_ok=True)
open('out/index.html','w').write(head+body+scripts)
print(len(head+body+scripts))
