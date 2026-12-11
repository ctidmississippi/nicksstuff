import re, os
s=open('index.html').read()
head=s[:s.index('</head>')]
head=re.sub(r'<title>.*?</title>','<title>The Winter Agate</title>',head,flags=re.S)
head=head.replace('The Agate Page · Monday, November 16, 2026','The Winter Agate · Friday, December 11, 2026')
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
strip='<section class="strip"><div class="hd">Latest Winners<span>Through Friday morning, Dec. 11</span></div>'+''.join([
 card('Figure · men','Ilia Malinin, USA','298.23','Chongqing · Fri.'),
 card('Figure · ice dance','Fournier Beaudry-Cizeron, FRA','215.69','Chongqing · Fri.'),
 card('Biathlon · M sprint','Sebastian Samuelsson, SWE','22:55.4','Le Grand-Bornand · Fri.'),
 card('Biathlon · W sprint','Elvira Öberg, SWE','19:52.4','Le Grand-Bornand · Thu.'),
 card('Speed · W 500','Femke Kok, NED','37.58','Stavanger · Fri.'),
 card('Snowboard · M halfpipe','Ryusei Yamada, JPN','90.00','Secret Garden · Fri.'),
 card('Snowboard · W halfpipe','Patti Zhou, CHN','91.25','Secret Garden · Fri.'),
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
<div class="dl"><span><b>Friday Edition</b> · December 11, 2026</span><span>Oxford, Miss. — Results through Friday morning, Dec. 11 · checked Friday</span><span><b>Malinin wins fourth Grand Prix Final</b> · Chongqing · Women’s downhill at noon · Beaver Creek</span></div>
{nav}
{strip}
<div class="agate">
{grp(names[0],cal)}{grp(names[2],alpine_m,alpine_w,alpine_sched)}{grp(names[3],nordic,xc,biath)}{grp(names[4],speed)}{grp(names[5],figure)}{grp(names[6],shorttrack)}{grp(names[7],sliding)}{grp(names[8],snow)}{grp(names[9],free)}{grp(names[10],curling)}{grp(names[11],hockey,wjc_block)}</div>
<div class="agate seasonpage">{grp(names[1],season_blocks)}</div>
<div class="colophon"><b>How this page was made.</b> Results and calendars come from FIS, IBU, ISU, FIL, IBSF and PWHL pages and from Reuters, AP, NBC Sports, CBC, Xinhua, U.S. Speedskating, U.S. Figure Skating, The Grand Slam of Curling, ProXCskiing and FasterSkier reports, checked Friday, Dec. 11. Where a report did not give a full podium or time, the box shows what was found or says so. A companion to <a href="https://claude.ai/artifact/AEBpiEbxopYwtfHZMAaZTe"><u>The Agate Page</u></a>, <a href="https://claude.ai/artifact/3xGavDcn49S4NSbAuKtFP1"><u>The Track Agate</u></a>, <a href="https://claude.ai/artifact/L7dqn6fcaiNo9crMmxJRsf"><u>The Summer Agate</u></a> and <a href="https://claude.ai/artifact/XHn4FBXXGveWK3EDbCg7DR"><u>The Daily Mississippian</u></a>; not affiliated with the University of Mississippi student newspaper.</div>
</div>
'''
os.makedirs('out',exist_ok=True)
open('out/index.html','w').write(head+body+scripts)
print(len(head+body+scripts))
