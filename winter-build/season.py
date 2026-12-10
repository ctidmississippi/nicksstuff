def row(l, r='', cls=None):
    c = f' class="{cls}"' if cls else ''
    return f'<div{c}><span>{l}</span><span>{r}</span></div>'
def sub(t): return f'<div class="sub"><span>{t}</span><span></span></div>'
def nt(t): return f'<div class="nt"><span>{t}</span><span></span></div>'
def block(title, rows): return f'<div class="agblock"><h5>{title}</h5>' + ''.join(rows) + '</div>'
def R(items, done=()):
    out=[]
    for d,v in items:
        out.append(row(v,d,'done' if d in done else None))
    return out
H='hlr'
S=[]
S.append(block('Alpine Skiing · Men · 43 races', [sub('DH downhill · SG super-G · GS giant slalom · SL slalom')]+R([
 ('Oct. 25','Sölden, Austria · GS ✓'),('Nov. 15','Levi, Finland · SL ✓'),('Nov. 22','Gurgl, Austria · SL'),
 ('Nov. 28-29','Copper Mountain, Colo. · SG, GS'),('Dec. 3-6','Beaver Creek, Colo. · DH, DH, SG, GS'),
 ('Dec. 12-13',"Val d’Isère, France · GS, SL"),('Dec. 18-19','Val Gardena, Italy · SG, DH'),('Dec. 20-21','Alta Badia, Italy · GS, SL'),
 ('Dec. 23','Madonna di Campiglio, Italy · SL'),('Dec. 28-29','Bormio, Italy · DH, SG'),('Jan. 2-3','Kranjska Gora, Slovenia · GS, SL'),
 ('Jan. 9-10','Adelboden, Switzerland · GS, SL'),('Jan. 15-17','Wengen, Switzerland · SG, DH, SL'),('Jan. 22-24','Kitzbühel, Austria · SG, DH, SL'),
 ('Jan. 26-27','Schladming, Austria · GS, SL (night)'),('Feb. 1-14','World Championships · Crans-Montana, Switzerland'),
 ('Feb. 20-21','Garmisch-Partenkirchen, Germany · DH, SG'),('Feb. 27-28','Saalbach, Austria · DH, SG'),('March 6-7','Kvitfjell, Norway · DH, SG'),
 ('March 13-14','Åre, Sweden · GS, SL'),('March 20-25','Finals · Sun Valley, Idaho · DH, SG, GS (24th), SL (25th)')])))
S.append(block('Alpine Skiing · Women · 40 races', R([
 ('Oct. 24','Sölden, Austria · GS ✓'),('Nov. 14','Levi, Finland · SL ✓'),('Nov. 21','Gurgl, Austria · SL'),
 ('Nov. 28-29','Killington, Vt. · GS, SL'),('Dec. 5-6','Tremblant, Que. · GS, GS'),('Dec. 11-13','Beaver Creek, Colo. · DH, DH, SG'),
 ('Dec. 18-20','St. Moritz, Switzerland · SG, SG, GS'),('Dec. 22','Courchevel, France · SL'),('Dec. 28-29','Gosau, Austria · GS, SL'),
 ('Jan. 4-5','Flachau, Austria · GS, SL (night)'),('Jan. 9-10','Val di Fassa, Italy · DH, SG'),('Jan. 15-17',"Cortina d’Ampezzo, Italy · DH, DH, SG"),
 ('Jan. 19','Kronplatz, Italy · GS'),('Jan. 23-24','Jasná, Slovakia · GS, SL'),('Jan. 29-30','Kranjska Gora, Slovenia · GS, SL'),
 ('Feb. 1-14','World Championships · Crans-Montana, Switzerland'),('Feb. 20-21','Lenzerheide, Switzerland · SG, SG'),
 ('Feb. 27-28','Garmisch-Partenkirchen, Germany · DH, DH'),('March 6-7','Soldeu, Andorra · GS, SL'),('March 12-13','Narvik, Norway (TBC) · DH, SG'),
 ('March 20-25','Finals · Sun Valley, Idaho · DH, SG, GS (23rd), SL (25th)')])))
S.append(block('Cross-Country · 29 races', R([
 ('Nov. 27-29','Ruka, Finland · 10K classic, classic sprint, 20K mass start free'),
 ('Dec. 4-6','Trondheim, Norway · 10K classic, free sprint, 20K skiathlon'),
 ('Dec. 11-13','Davos, Switzerland · free sprint, 5K heat mass start, team sprint'),
 ('Jan. 1-3','Tour de Ski · Les Rousses, France · classic sprint, 20K classic mass start, 15K free pursuit'),
 ('Jan. 5-6','Tour de Ski · Oberstdorf, Germany · 15K classic mass start, 5K free heats'),
 ('Jan. 8-10','Tour de Ski · Val di Fiemme, Italy · 15K skiathlon, free sprint, final climb'),
 ('Jan. 22-24','Engadin, Switzerland · mixed relay, free sprint, 20K free mass start'),
 ('Jan. 29-31','Toblach, Italy · 10K free, free sprint, 20K classic mass start'),
 ('Feb. 12-14','Lahti, Finland · classic sprint, 20K skiathlon, 10K classic'),
 ('late Feb.-March 7','Nordic World Ski Championships · Falun, Sweden'),
 ('March 13-14','Oslo-Holmenkollen · 50K classic mass start (men Sat., women Sun.)'),
 ('March 16','Drammen, Norway · classic sprint'),
 ('March 19-21','Finals · Ulricehamn, Sweden · 10K free, free sprint, 20K classic mass start')])))
S.append(block('Ski Jumping', R([
 ('Nov. 20-22','Lillehammer, Norway · mixed team, M &amp; W large hill ×2'),
 ('Nov. 28-29','Men: Ruka, Finland ×2 · Women: Hinzenbach, Austria (normal hill) ×2'),
 ('Dec. 5-6','Wisła, Poland · M &amp; W ×2'),('Dec. 11-13','Titisee-Neustadt, Germany · men’s team, M &amp; W ×2'),
 ('Dec. 19-20','Engelberg, Switzerland · M &amp; W ×2'),
 ('Dec. 28-Jan. 6','Four Hills · Oberstdorf, Garmisch*, Innsbruck, Bischofshofen (men and, for the first time, women)'),
 ('Jan. 9-10','Women: Ljubno, Slovenia ×2'),('Jan. 15-17','Men: Zakopane, Poland (team, individual) · Women: Zhangjiakou, China ×2'),
 ('Jan. 19-20','Women: Zaō, Japan ×2'),('Jan. 22-24','Sapporo, Japan · mixed team, men ×2, women ×1'),
 ('Jan. 29-31','Willingen, Germany · mixed team, M &amp; W ×2'),('Feb. 6-7','Lake Placid, N.Y. · M &amp; W, mixed team'),
 ('Feb. 11-14','Lahti, Finland · women ×2, men ×1'),('Feb. 18-21','Vikersund, Norway (ski flying) · women Thu., men ×2 · Women: Villach, Austria ×2'),
 ('late Feb.-March 6','Nordic World Ski Championships · Falun, Sweden'),('March 13-14','Oslo-Holmenkollen · M &amp; W ×2'),
 ('March 18-21','Finals · Planica, Slovenia (ski flying) · Planica7, men’s team, women’s flying')])+[nt('*Garmisch-Partenkirchen’s New Year’s events are not yet confirmed for financial reasons.')]))
S.append(block('Nordic Combined', R([
 ('Nov. 27-29','Ruka, Finland (men)'),('Dec. 3-6','Trondheim, Norway (women’s opener Dec. 3)'),('Dec. 11-13','Val di Fiemme, Italy'),
 ('Dec. 18-20','Ramsau, Austria'),('Jan. 8-10','Klingenthal, Germany'),('Jan. 14-17','Otepää, Estonia'),('Jan. 22-24','Schonach, Germany'),
 ('Jan. 28-31','Seefeld, Austria (Triple)'),('Feb. 4-6','Lake Placid, N.Y.'),('Feb. 11-13','Lahti, Finland'),
 ('late Feb.-March 7','Nordic World Ski Championships · Falun, Sweden'),('March 11-13','Finals · Oslo-Holmenkollen')])))
S.append(block('Biathlon · IBU World Cup', R([
 ('Nov. 24-29','Kontiolahti, Finland'),('Dec. 1-6','Hochfilzen, Austria'),('Dec. 8-13','Annecy-Le Grand-Bornand, France'),
 ('Dec. 31-Jan. 3','Pokljuka, Slovenia'),('Jan. 5-10','Ruhpolding, Germany'),('Jan. 12-17','Antholz-Anterselva, Italy'),
 ('Jan. 19-24','Nové Město, Czechia'),('Feb. 10-21','World Championships · Otepää, Estonia'),('March 2-7','Oberhof, Germany'),
 ('March 9-14','Östersund, Sweden'),('March 16-21','Finals · Oslo-Holmenkollen')])))
S.append(block('Freestyle · Moguls, Dual Moguls, Aerials', R([
 ('Dec. 12','Ruka, Finland · moguls'),('Dec. (date TBA)','Secret Garden, China · aerials'),('Jan. 9-10','Lac-Beauport, Que. · aerials, mixed team'),
 ('Jan. 15-16','Lake Placid, N.Y. · aerials · Val St-Côme, Que. · moguls, dual'),('Jan. 22-23','Waterville Valley, N.H. · moguls, dual'),
 ('Jan. 28-30','Deer Valley, Utah · moguls, dual, aerials'),('Feb. 19-21','Almaty, Kazakhstan · aerials, moguls, dual'),
 ('Feb. 27-28','Nanto-Toyama, Japan · moguls, dual (proposed)'),('March 5-7','Shahdag, Azerbaijan · moguls, dual, aerials'),
 ('March 12-20','World Championships · Montafon, Austria · moguls 12-13, dual 15, aerials 18-19, mixed team 20')])))
S.append(block('Ski Cross', R([
 ('Dec. 10-11','Val Thorens, France'),('Dec. 14-15','Arosa, Switzerland (night)'),('Dec. 18-20','Innichen, Italy'),
 ('Jan. 16-17','Reiteralm, Austria'),('Jan. 20-23','Val di Fassa, Italy'),('Jan. 28-31','venue not yet listed'),('Feb. 4-7','venue not yet listed'),
 ('Feb. 24-27','venue not yet listed'),('March 2-5','venue not yet listed'),('March 13','World Championships final · Montafon, Austria'),('March 18-21','venue not yet listed')])))
S.append(block('Snowboard &amp; Freeski · Park and Pipe', R([
 ('Nov. 26-28','Innsbruck, Austria · big air'),('Dec. 3-5','Beijing (Shougang) · big air'),('Dec. 9-12','Secret Garden, China · halfpipe'),
 ('Dec. 10-13','Breckenridge, Colo. · slopestyle'),('Dec. 17-20','Copper Mountain, Colo. · halfpipe'),('Jan. 7-9','Kreischberg, Austria · big air'),
 ('Jan. 13-16','Laax Open, Switzerland · slopestyle, snowboard halfpipe'),('Jan. 20-22','Tignes, France · big air'),
 ('Feb. 16-18','Calgary, Alta. · halfpipe'),('Feb. 24-28','Aspen, Colo. · halfpipe, slopestyle'),
 ('March 6-21','World Championships · Montafon &amp; Kühtai, Austria · halfpipe 8, big air 12, slopestyle 19'),('April 1-4','Finals · Silvaplana, Switzerland · halfpipe, slopestyle')])))
S.append(block('Snowboard · Parallel &amp; Snowboard Cross', [sub('Parallel (PGS giant slalom · PSL slalom)')]+R([
 ('Nov. 27','Shenzhen, China · PSL'),('Dec. 5-6','Mylin, China · PGS'),("Dec. 12","Cortina d’Ampezzo, Italy · PGS ×2"),('Dec. 17','Carezza, Italy · PGS'),
 ('Dec. 19','Davos, Switzerland · PSL'),('Jan. 9','Scuol, Switzerland · PGS'),('Jan. 16-17','Bansko, Bulgaria · PGS ×2'),('Jan. 23','Rogla, Slovenia · PGS'),
 ('Jan. 26-27','Bad Gastein, Austria · PGS, team'),('Jan. 30','Ratschings, Italy · PSL (World Cup debut)'),('Feb. 27-28','Krynica, Poland · PGS ×2'),
 ('March 7-9','World Championships · Montafon · PGS 7, PSL 9'),('March 20-21','Finals · Winterberg, Germany · PGS, team')])+[sub('Snowboard cross')]+R([
 ('Dec. 11-13','Cervinia, Italy · opener'),('Jan. 15-17','Secret Garden, China'),('Jan. 22-24','France (venue TBA)'),('Feb. 19-21','Erzurum, Turkey'),
 ('March 6-21','World Championships · Montafon'),('March 26-28','Finals · Mont-Sainte-Anne, Que.')])))
S.append(block('Luge · FIL World Cup', R([
 ('Nov. 28-29','Winterberg, Germany'),('Dec. 12-13','PyeongChang, South Korea'),('Dec. 19-20','Yanqing, China (also Asian Championships)'),
 ('Jan. 9-10','Sigulda, Latvia'),('Jan. 16-17','Altenberg, Germany'),('Jan. 23-24','Oberhof, Germany'),('Feb. 5-7','World Championships · Innsbruck-Igls, Austria'),
 ('Feb. 13-14',"Cortina d’Ampezzo, Italy"),('Feb. 20-21','La Plagne, France'),('March 6-7','Finals · Königssee, Germany (track’s return)')])))
S.append(block('Bobsled &amp; Skeleton · IBSF World Cup', R([
 ('Nov. 27-29','Altenberg, Germany'),('Dec. 4-6','Innsbruck-Igls, Austria'),('Dec. 11','Innsbruck-Igls, Austria (second race)'),
 ('Dec. 18-20',"Cortina d’Ampezzo, Italy"),('Jan. 15-17','Königssee, Germany'),('Jan. 22-24','St. Moritz, Switzerland'),
 ('Jan. 29','Winterberg, Germany'),('Feb. 5-7','Sigulda, Latvia'),('Feb. 15-28','World Championships · Lillehammer, Norway')])+[nt('Dates follow the skeleton schedule; bobsled races share the tracks over the same weekends.')]))
S.append(block('Speedskating · ISU', R([
 ('Nov. 13-15','World Cup 1 · Beijing ✓'),('Nov. 20-22','World Cup 2 · Obihiro, Japan'),('Dec. 4-6','World Cup 3 · Heerenveen, Netherlands'),
 ('Dec. 11-13','World Cup 4 · Stavanger, Norway'),('Jan. 8-10','European Championships · Heerenveen'),('Jan. 29-31','World Cup 5 · Salt Lake City'),
 ('Feb. 5-7','World Cup 6 · Calgary, Alta.'),('Feb. 25-28','World Championships · Beijing')])))
S.append(block('Short Track · ISU World Tour', R([
 ('Oct. 23-25','Vancouver ✓'),('Oct. 30-Nov. 1','Montreal ✓'),('Nov. 20-22','Seoul'),('Nov. 27-29','Shanghai'),('Dec. 4-6','Beijing'),
 ('Jan. 15-17','European Championships · Dresden, Germany'),('Feb. 12-14','Tilburg, Netherlands'),('March 12-14','World Championships · Seoul')])))
S.append(block('Figure Skating · ISU', R([
 ('Oct. 23-25','Grand Prix de France · Angers ✓'),('Oct. 30-Nov. 1','Skate Canada · Kelowna ✓'),('Nov. 6-8','Cup of China · Shenzhen ✓'),
 ('Nov. 13-15','Skate America · Everett, Wash. ✓'),('Nov. 20-22','Finlandia Trophy · Helsinki'),('Nov. 27-29','NHK Trophy · Tokyo'),
 ('Dec. 10-13','Grand Prix Final · Chongqing, China'),('Jan. 4-10','U.S. Championships'),('Jan. 27-31','European Championships · Lausanne, Switzerland'),
 ('Feb. 9-14','Four Continents · Astana, Kazakhstan'),('Feb. 24-28','World Junior Championships · Sofia, Bulgaria'),
 ('March 17-21','World Championships · Tampere, Finland'),('April 8-11','World Team Trophy · Tokyo')])))
S.append(block('Curling', R([
 ('Oct. 13-18','Grand Slam · Invitational · Victoria, B.C. ✓'),('Oct. 27-Nov. 1','European Championships · Ostrava, Czechia ✓'),
 ('Nov. 3-8','Grand Slam · Masters · Medicine Hat, Alta. ✓'),('Nov. 8-13','World Championship Qualifier (men) · Aberdeen, Scotland ✓'),
 ('Nov. 17-22','Grand Slam · National · Sydney, N.S. (now playing)'),('Nov. 21-26','World Championship Qualifier (women) · Östersund, Sweden'),
 ('Dec. 1-6','Grand Slam · Open · Thunder Bay, Ont.'),('Dec. 15-20',"Grand Slam · Players’ Cup · Kingston, Ont."),
 ('Jan. 4-10','World Mixed Doubles Championship · Lohja, Finland'),('Jan. 7-10','Rock League · Moose Jaw, Sask.'),('Jan. 14-17','Rock League · Halifax'),
 ('Feb. 6-14','World Junior Championships · Aberdeen'),('Feb. 12-21','Scotties Tournament of Hearts · Charlottetown, P.E.I.'),
 ('Feb. 26-March 7',"Montana’s Brier · Saskatoon, Sask."),('March 13-21','World Women’s Championship (host TBA)'),
 ('March 27-April 4','World Men’s Championship · Saint John, N.B.'),('April 24-May 1','World Senior Championships')])+[nt('Europeans: Scotland (Grant Hardie) won the men’s title, Sweden (Isabella Wranå) the women’s. Worlds expand from 13 to 18 teams this season.')]))
S.append(block('Hockey', R([
 ('Nov. 6-16','Women’s World Championship · Herning &amp; Esbjerg, Denmark ✓'),('Nov. 22-30','PWHL preseason scrimmages'),
 ('Dec. 26-Jan. 5','World Junior Championship · Edmonton &amp; Red Deer, Alta.'),('April 2027','First European Women’s Championship'),
 ('May 14-30','Men’s World Championship · Düsseldorf &amp; Mannheim, Germany')])))
season_blocks=''.join(S)
