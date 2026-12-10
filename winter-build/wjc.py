def _ct(t):
    h,rest=t.split(' ',1) if ' ' in t else (t,'')
    hh,mm=(h.split(':')+['00'])[:2]
    hh=int(hh)-1
    if hh==11 and 'p.m.' in rest: rest=rest.replace('p.m.','a.m.')
    if hh==0: hh=12
    return (f'{hh}:{mm}' if mm!='00' else f'{hh}')+' '+rest
G=[('Fri., Dec. 26',[('Czechia vs. Norway','E','2 p.m.'),('Sweden vs. Finland','R','4:30 p.m.'),('Canada vs. Switzerland','E','7 p.m.'),('United States vs. Germany','R','9:30 p.m.')]),
 ('Sat., Dec. 27',[('Latvia vs. Czechia','E','2 p.m.'),('Slovakia vs. Sweden','R','4:30 p.m.'),('Switzerland vs. Norway','E','7 p.m.'),('Germany vs. Finland','R','9:30 p.m.')]),
 ('Sun., Dec. 28',[('Slovakia vs. United States','R','4:30 p.m.'),('Canada vs. Latvia','E','7 p.m.')]),
 ('Mon., Dec. 29',[('Switzerland vs. Czechia','E','2 p.m.'),('Finland vs. United States','R','4:30 p.m.'),('Norway vs. Canada','E','7 p.m.'),('Sweden vs. Germany','R','9:30 p.m.')]),
 ('Tue., Dec. 30',[('Norway vs. Latvia','E','3 p.m.'),('Germany vs. Slovakia','R','6:30 p.m.')]),
 ('Wed., Dec. 31',[('Latvia vs. Switzerland','E','2 p.m.'),('Finland vs. Slovakia','R','4:30 p.m.'),('Czechia vs. Canada','E','7 p.m.'),('United States vs. Sweden','R','9:30 p.m.')]),
 ('Sat., Jan. 2 · playoffs',[('Relegation game','E','12 p.m.'),('Quarterfinal 1','R','2 p.m.'),('Quarterfinal 2','E','4:30 p.m.'),('Quarterfinal 3','R','7 p.m.'),('Quarterfinal 4','E','9:30 p.m.')]),
 ('Mon., Jan. 4 · semifinals',[('Semifinal 1','E','5:30 p.m.'),('Semifinal 2','E','9:30 p.m.')]),
 ('Tue., Jan. 5 · medal games',[('Bronze medal game','E','5:30 p.m.'),('<b>Gold medal game</b>','E','9:30 p.m.')]),
]
rows='<div class="sub"><span>Group A (Red Deer): Finland, Germany, Slovakia, Sweden, United States</span><span></span></div><div class="sub"><span>Group B (Edmonton): Canada, Czechia, Latvia, Norway, Switzerland</span><span></span></div>'
for d,games in G:
    rows+=f'<div class="sub"><span>{d}</span><span></span></div>'
    for m,a,t in games:
        cls=' class="hlr"' if ('United States' in m or 'Gold' in m) else ''
        rows+=f'<div{cls}><span>{m} · {"Edmonton" if a=="E" else "Red Deer"}</span><span>{_ct(t)}</span></div>'
rows+='<div class="nt"><span>All times Central. Top four in each group reach the quarterfinals; matchups set after Dec. 31. Edmonton games at Rogers Place, Red Deer at Marchant Crane Centrium. U.S. TV: NHL Network. Schedule per IIHF/NHL.com.</span><span></span></div>'
wjc_block='<div class="agblock"><h5>World Junior Championship · Edmonton &amp; Red Deer, Alta. · Dec. 26-Jan. 5</h5>'+rows+'</div>'
