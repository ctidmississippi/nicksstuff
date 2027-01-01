import re, os
s=open('index.html').read()
head=s[:s.index('</head>')]
head=re.sub(r'<title>.*?</title>','<title>The Winter Agate</title>',head,flags=re.S)
head=head.replace('The Agate Page · Monday, November 16, 2026','The Winter Agate · Friday, January 1, 2027')
head+='<style>.agblock.watch{border:1px solid currentColor;padding:4px 6px 2px;background:rgba(127,127,127,.07)}.agblock.watch h5{margin-top:0}@media print{.seasonpage{break-before:page;margin-top:0}}</style>'+'<style id="fullwidth">/* Full screen width (Dec. 14): sport groups and long lists run on across every column instead of stacking down a few. */\n@media screen and (min-width:1100px){.wrap{max-width:none!important}html:not(.compact) .agate{column-count:auto!important;column-width:265px!important}.agate .sportgrp{break-inside:auto!important}.agate h3.sport,.agate .agblock h5,.agate .agblock div.sub,.agate table.ag caption{break-after:avoid}.agate .agblock{break-inside:auto!important}.agate .agblock>div,.agate .agblock>h5{break-inside:avoid}}</style>'+'<style id="readable">/* Readability first (Dec. 14): bold only for heads (sport, block and table captions, column heads), Ole Miss and live games. Results, winners, times and labels are plain type, as on a newspaper agate page. */\n.agate b,.agate strong,.strip b,.ticker span b,.dl b,.num b{font-weight:inherit!important}\n.g .w,.agate .g .w,.card .r.w,.card .r.w b,.agate p.bq,.agate table.lsc td,.agate table.ag tr.hl td,.agate .agblock div.hlr{font-weight:400!important}\n.agate table.ag tr.hl.om td,.agate .agblock div.hlr.om,.agate div.hl.om,.strip .card .r.om b,.strip .card .r.om span{font-weight:700!important}\n</style>'
scripts=s[s.index('<script>', s.index('<div class="colophon">')):]
exec(open('winter_more.py').read())
exec(open('season.py').read())
exec(open('watch.py').read())
exec(open('wjc.py').read())
exec(open('winter.py').read().split("new = '<div")[0].replace("src = open('/home/claude/agate.html').read()","src=''"))
exec(open('winter_new.py').read())
def grp(t,*bl): return f'<div class="sportgrp"><h3 class="sport">{t}</h3>'+watch.get(t,'')+''.join(bl)+'</div>'
def card(k,name,val,f): return f'<div class="card"><div class="k">{k}</div><div class="r w"><span>{name}</span><b>{val}</b></div><div class="f">{f}</div></div>'
import calendar_data
def _pwhl_events():
    try:
        import pwhl
        out=[]
        for g in pwhl.fetch(0,25)[0]:
            if g['state']=='pre':
                d=g['when'].date()
                out.append((d,d,'PWHL · '+pwhl._nm(g['away'])+' at '+pwhl._nm(g['home']),pwhl._day(g['when'])+' · '+pwhl._time(g['when']),False,False))
        return out
    except Exception:
        return []
cal = calendar_data.build_cal(block, sub, row, nt, _pwhl_events())
def _pwhl_card():
    try:
        import pwhl
        g=[x for x in pwhl.fetch(5,0)[0] if x['state']=='post'][-1]
        a,h=g['away'],g['home'];sa,sh=int(a['score']),int(h['score'])
        w,l=(a,h) if sa>sh else (h,a)
        return [card('PWHL',f"{pwhl._nm(w)} {max(sa,sh)}, {pwhl._nm(l)} {min(sa,sh)}",'Final',g['when'].strftime('%a.'))]
    except Exception:
        return []
strip='<section class="strip"><div class="hd">Latest Winners<span>Through Thursday, Dec. 31</span></div>'+''.join([
 card('Hockey · World Juniors','United States 6, Sweden 2','Final','Red Deer · Thu.'),
 card('Hockey · World Juniors','Finland 6, Slovakia 2','Final','Red Deer · Thu.'),
 card('Hockey · World Juniors','Canada 5, Czechia 1','Final','Edmonton · Thu.'),
 card('Hockey · World Juniors','Switzerland 7, Latvia 3','Final','Edmonton · Thu.'),
 card('Ski jumping · Four Hills women','Anna Odine Strøm, NOR','268.7','Garmisch · Thu.'),
 card('Hockey · World Juniors','Latvia 3, Norway 2','Final','Edmonton · Wed.'),
 card('Hockey · World Juniors','Slovakia 3, Germany 2 (OT)','Final','Red Deer · Wed.'),
 card('Ski jumping · Four Hills men','Marius Lindvik, NOR','308.4','Oberstdorf · Tue.'),
 card('Hockey · World Juniors','United States 2, Finland 1 (OT)','Final','Red Deer · Tue.'),
 card('Hockey · World Juniors','Canada 7, Norway 1','Final','Edmonton · Tue.'),
 card('Hockey · World Juniors','Czechia 4, Switzerland 1','Final','Tue.'),
 card('Hockey · World Juniors','Sweden 2, Germany 1','Final','Tue.'),
 card('Alpine · W slalom','Mikaela Shiffrin, USA','1:50.69','Gosau · Tue.'),
 card('Alpine · M super-G','Raphael Haaser, AUT','1:27.65','Bormio · Tue.'),
 card('Hockey · World Juniors','United States 4, Slovakia 3','Final','Red Deer · Mon.'),
 card('Hockey · World Juniors','Canada 8, Latvia 1','Final','Edmonton · Mon.'),
 card('Alpine · M downhill','Marco Odermatt, SUI','1:53.24','Bormio · Mon.'),
 card('Alpine · W giant slalom','Zrinka Ljutic, CRO','2:14.31','Gosau · Mon.'),
 card('Ski jumping · women','Eirin Maria Kvandal, NOR','294.8','Oberstdorf · Mon.'),
 card('Hockey · World Juniors','Switzerland 3, Norway 2 (OT)','Final','Edmonton · Sun.'),
 card('Hockey · World Juniors','Sweden 5, Slovakia 2','Final','Red Deer · Sun.'),
 card('Hockey · World Juniors','Finland 5, Germany 2','Final','Red Deer · Sun.'),
 card('Hockey · World Juniors','Czechia 4, Latvia 1','Final','Edmonton · Sun.'),
 card('Hockey · World Juniors','Canada 7, Switzerland 3','Final','Edmonton · Sat.'),
 card('Hockey · World Juniors','United States 6, Germany 3','Final','Red Deer · Sat.'),
 card('Hockey · World Juniors','Czechia 8, Norway 3','Final','Edmonton · Sat.'),
 card('Hockey · World Juniors','Finland 5, Sweden 2','Final','Red Deer · Sat.'),
 card('Alpine · M slalom','Paco Rassat, FRA','by 0.43','Madonna di Campiglio · Wed.'),
 card('Alpine · W slalom','Lara Colturi, ALB','by 1.07','Courchevel · Tue.'),
 card('Alpine · M slalom','Loïc Meillard, SUI','1:42.65','Alta Badia · Mon.'),
 card('Alpine · M giant slalom','Lucas Pinheiro Braathen, BRA','1:48.28','Alta Badia · Sun.'),
 card('Ski jumping · men','Marius Lindvik, NOR','335.6','Engelberg · Sun.'),
 card('Ski jumping · women','Yuki Ito, JPN','280.3','Engelberg · Sun.'),
 card('Curling · W Players’ Cup','Xenia Schwaller, SUI','Final','Kingston · Sun.'),
 card('Curling · M Players’ Cup','Grant Hardie, SCO','Final','Kingston · Sun.'),
 card('Freeski · M halfpipe','Hunter Hess, USA','93.25','Copper · Sun.'),
 card('Freeski · W halfpipe','Lainey Belle Steen, USA','97.50','Copper · Sun.'),
 card('Luge · M singles','Max Langenhan, GER','Final','Yanqing · Sun.'),
 card('Luge · mixed doubles','United States','Final','Yanqing · Sun.'),
 card('Bobsled · 2-woman','Nolte-Levi, GER','Final','Cortina · Sun.'),
 card('Bobsled · 4-man','Adam Ammour, GER','Final','Cortina · Sun.'),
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
<div class="dl"><span><b>Friday Edition</b> · January 1, 2027</span><span>Oxford, Miss. — Results through Thursday, Dec. 31 · checked Friday</span><span><b>Canada and U.S. top their World Juniors groups</b> · Canada beat Czechia 5-1 and the U.S. beat Sweden 6-2; quarterfinals Saturday · Strøm wins Four Hills women’s event in Garmisch-Partenkirchen, Prevc leads the tour</span></div>
{nav}
{strip}
<div class="agate">
{grp(names[0],cal)}{grp(names[2],alpine_m,alpine_w,alpine_sched)}{grp(names[3],nordic,xc,biath)}{grp(names[4],speed)}{grp(names[5],figure)}{grp(names[6],shorttrack)}{grp(names[7],sliding)}{grp(names[8],snow)}{grp(names[9],free)}{grp(names[10],curling)}{grp(names[11],hockey,wjc_block)}</div>
<div class="agate seasonpage">{grp(names[1],season_blocks)}</div>
<div class="colophon"><b>How this page was made.</b> Results and calendars come from FIS, IBU, ISU, FIL, IBSF and PWHL pages and from Reuters, AP, NBC Sports, CBC, Xinhua, U.S. Speedskating, U.S. Figure Skating, The Grand Slam of Curling, ProXCskiing, FasterSkier, Ski Racing and NHL.com reports, checked Friday, Jan. 1. Where a report did not give a full podium or time, the box shows what was found or says so. A companion to <a href="https://claude.ai/artifact/AEBpiEbxopYwtfHZMAaZTe"><u>The Agate Page</u></a>, <a href="https://claude.ai/artifact/3xGavDcn49S4NSbAuKtFP1"><u>The Track Agate</u></a>, <a href="https://claude.ai/artifact/L7dqn6fcaiNo9crMmxJRsf"><u>The Summer Agate</u></a> and <a href="https://claude.ai/artifact/XHn4FBXXGveWK3EDbCg7DR"><u>The Daily Mississippian</u></a>; not affiliated with the University of Mississippi student newspaper.</div>
</div>
'''
os.makedirs('out',exist_ok=True)
from declutter import declutter
open('out/index.html','w').write(declutter(head+body+scripts))
print(len(head+body+scripts))
