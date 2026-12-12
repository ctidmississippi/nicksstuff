import re, os
s=open('index.html').read()
head=s[:s.index('</head>')]
head=re.sub(r'<title>.*?</title>','<title>The Winter Agate</title>',head,flags=re.S)
head=head.replace('The Agate Page · Monday, November 16, 2026','The Winter Agate · Saturday, December 12, 2026')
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
strip='<section class="strip"><div class="hd">Latest Winners<span>Through Saturday morning, Dec. 12</span></div>'+''.join([
 card('Alpine · M giant slalom','Lucas Pinheiro Braathen, BRA','2:06.66','Val d’Isère · Sat.'),
 card('Alpine · W downhill','Cornelia Hütter, AUT','1:06.82','Beaver Creek · Fri.'),
 card('Biathlon · M pursuit','Sturla Holm Lægreid, NOR','29:53.9','Le Grand-Bornand · Sat.'),
 card('Biathlon · W pursuit','Maren Kirkeeide, NOR','27:14.3','Le Grand-Bornand · Sat.'),
 card('Ski jumping · men','Marius Lindvik, NOR','307.9','Titisee-Neustadt · Sat.'),
 card('Ski jumping · women','Nika Prevc, SLO','279.5','Titisee-Neustadt · Sat.'),
 card('Figure · women','Mao Shimada, JPN','247.42','Chongqing · Sat.'),
 card('Figure · pairs','Hase-Volodin, GER','214.76','Chongqing · Sat.'),
 card('Speed · M 1,000','Ning Zhongyan, CHN','1:07.92','Stavanger · Sat.'),
 card('Moguls · women','Jaelin Kauf, USA','78.42','Ruka · Sat.'),
 card('Luge · women','Ashley Farquharson, USA','by 0.082','PyeongChang · Sat.'),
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
<div class="dl"><span><b>Saturday Edition</b> · December 12, 2026</span><span>Oxford, Miss. — Results through Saturday morning, Dec. 12 · checked Saturday</span><span><b>Braathen wins Val d’Isère giant slalom</b> · Japan sweeps women at Grand Prix Final · Women’s downhill at noon · Beaver Creek</span></div>
{nav}
{strip}
<div class="agate">
{grp(names[0],cal)}{grp(names[2],alpine_m,alpine_w,alpine_sched)}{grp(names[3],nordic,xc,biath)}{grp(names[4],speed)}{grp(names[5],figure)}{grp(names[6],shorttrack)}{grp(names[7],sliding)}{grp(names[8],snow)}{grp(names[9],free)}{grp(names[10],curling)}{grp(names[11],hockey,wjc_block)}</div>
<div class="agate seasonpage">{grp(names[1],season_blocks)}</div>
<div class="colophon"><b>How this page was made.</b> Results and calendars come from FIS, IBU, ISU, FIL, IBSF and PWHL pages and from Reuters, AP, NBC Sports, CBC, Xinhua, U.S. Speedskating, U.S. Figure Skating, The Grand Slam of Curling, ProXCskiing and FasterSkier reports, checked Saturday, Dec. 12. Where a report did not give a full podium or time, the box shows what was found or says so. A companion to <a href="https://claude.ai/artifact/AEBpiEbxopYwtfHZMAaZTe"><u>The Agate Page</u></a>, <a href="https://claude.ai/artifact/3xGavDcn49S4NSbAuKtFP1"><u>The Track Agate</u></a>, <a href="https://claude.ai/artifact/L7dqn6fcaiNo9crMmxJRsf"><u>The Summer Agate</u></a> and <a href="https://claude.ai/artifact/XHn4FBXXGveWK3EDbCg7DR"><u>The Daily Mississippian</u></a>; not affiliated with the University of Mississippi student newspaper.</div>
</div>
'''
os.makedirs('out',exist_ok=True)
open('out/index.html','w').write(head+body+scripts)
print(len(head+body+scripts))
