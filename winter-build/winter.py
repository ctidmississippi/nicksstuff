import re, html
src = open('/home/claude/agate.html').read()

def row(l, r='', cls=None):
    c = f' class="{cls}"' if cls else ''
    return f'<div{c}><span>{l}</span><span>{r}</span></div>'
def sub(t): return f'<div class="sub"><span>{t}</span><span></span></div>'
def nt(t): return f'<div class="nt"><span>{t}</span><span></span></div>'
def block(title, rows): return f'<div class="agblock"><h5>{title}</h5>' + ''.join(rows) + '</div>'

alpine = block('Alpine World Cup · Results', [
  sub('Men · Slalom · Levi, Finland · Sun., Nov. 15'),
  row('1. Lucas Pinheiro Braathen, Brazil', 'winner', 'hlr'),
  row('2. Clément Noël, France', '+0.56'),
  row('3. Loïc Meillard, Switzerland', '+0.73'),
  sub('Women · Slalom · Levi, Finland · Sat., Nov. 14'),
  row('1. Emma Aicher, Germany', '1:52.62', 'hlr'),
  row('2. Lara Colturi, Albania', '+0.43'),
  row('3. Katharina Truppe, Austria', '+0.50'),
  row('4. Zrinka Ljutić, Croatia', '+0.83'),
  row('5. Anna Swenn Larsson, Sweden', '+1.08'),
  row('6. Marion Chevrier, France', '+1.23'),
  row('7. Marie Lamure, France', '+1.49'),
  row('8. Madison Hoffman, Australia', '+1.73'),
  row('9. Katharina Huber, Austria', '+1.89'),
  row('10. Wendy Holdener, Switzerland', '+1.92'),
  sub('Season openers · Giant slalom · Sölden, Austria'),
  row('Women (Oct. 24): 1. Paula Moltzan, USA; 2. Colturi; 3. Aicher', 'by 0.01'),
  row('Men (Oct. 25): 1. Pinheiro Braathen; 2. Meillard; 3. Marco Odermatt', '1:44.72'),
  nt('Aicher’s first World Cup slalom win came in Mikaela Shiffrin’s absence; Shiffrin plans to open her slalom season at Killington on Nov. 29. Petra Vlhova was 16th in her first World Cup slalom since January 2024. Pinheiro Braathen is 2 for 2 this season with 10 career wins.'),
])

alpine_lead = block('Alpine World Cup · Overall leaders', [
  sub('Men · after 2 races'),
  row('Lucas Pinheiro Braathen, Brazil', '200', 'hlr'),
  row('Loïc Meillard, Switzerland', '140'),
  sub('Women · after 2 races'),
  row('Emma Aicher, Germany', '160', 'hlr'),
  row('Lara Colturi, Albania', '160', 'hlr'),
  nt('Worked out from the podiums at standard World Cup points (100-80-60); no one else can be level with these totals. Full standings at fis-ski.com.'),
])

speed = block('Speedskating · World Cup 1 · Beijing · Nov. 13-15', [
  sub('Men'),
  row('500 (I): 1. Lian Ziwen, China; 2. Stefan Westenbroek, Neth.; 3. Gao Tingyu, China', '34.64'),
  row('500 (II): Gao Tingyu, China', 'winner'),
  row('1,000: Ning Zhongyan, China; 3. Lian Ziwen', 'winner'),
  row('1,500: 1. Ning Zhongyan, China; 2. Sander Eitrem, Norway; 3. Metodej Jilek, Czechia', '1:43.64', 'hlr'),
  row('5,000: Metodej Jilek, Czechia', 'winner'),
  sub('Women'),
  row('500: 1. Angel Daleman, Neth.; 2. Femke Kok, Neth.; 3. Suzanne Schulting, Neth.', '37.37', 'hlr'),
  row('1,000: Angel Daleman, Netherlands', 'winner'),
  row('1,500: 1. Ragne Wiklund, Norway; 2. Joy Beune, Neth.; 3. Han Mei, China', '1:53.84'),
  nt('China swept both men’s 500s and won the 1,000 and 1,500 at home. Canada’s Ivanie Blondin and Valérie Maltais both reached the mass start podium, and Laurent Dubreuil was second in the 500 (II). Wiklund won twice over the weekend. Times and podiums not listed were not in the reports available. Next: Obihiro, then Heerenveen, Stavanger and Salt Lake City.'),
])

figure = block('Figure Skating · Grand Prix', [
  sub('Skate America · Everett, Wash. · Nov. 13-15'),
  row('Men: 1. Ilia Malinin, USA; 2. Daniel Grassl, Italy (274.73); 3. Tamir Kuperman, Israel', '284.31', 'hlr'),
  row('Women: 1. Ami Nakai, Japan; 2. Alexandra Ignatova', '236.81', 'hlr'),
  row('Pairs: 1. Minerva Hase-Nikita Volodin, Germany; 2. Alisa Efimova-Misha Mitrofanov (191.79); 3. Katie McBeath-Balazs Nagy, USA (187.13)', '200.79'),
  row('Ice dance: Emilea Zingas-Vadym Kolesnik, USA', 'winner'),
  sub('Winners, earlier events'),
  row('France (Angers, Oct. 23-25): Adam Siao Him Fa, France (men); Ami Nakai, Japan (women, 219.74); Anastasiia Metelkina-Luka Berulava, Georgia (pairs)', ''),
  row('Skate Canada (Kelowna, Oct. 30-Nov. 1): Kevin Aymoz, France (men); Mao Shimada, Japan (women); Lilah Fear-Lewis Gibson, Britain (dance, 201.17)', ''),
  row('Cup of China (Shenzhen, Nov. 6-8): Mone Chiba, Japan (women)', ''),
  sub('Still to come'),
  row('Finlandia Trophy · Helsinki', 'Nov. 20-21'),
  row('NHK Trophy · Tokyo', 'Nov. 27-29'),
  row('Grand Prix Final · Chongqing, China', 'Dec. 10-13'),
  nt('Malinin edged Grassl overall after Grassl won the free skate; it was Malinin’s fourth Skate America title, and he skates next at NHK. Nakai, two-for-two with the season’s top women’s score, has qualified for the Final. Isabeau Levito (bronze at Skate Canada) may need to win in Finland to get in. Amber Glenn is sitting out the series. Winners of Cup of China’s other events were not in the reports available.'),
])

shorttrack = block('Short Track · World Tour', [
  sub('Montreal · Oct. 30-Nov. 1'),
  row('Women’s 500: 1. Xandra Velzeboer, Neth.; 2. Danaé Blais, Canada; 3. Courtney Sarault, Canada', '42.066'),
  row('Men’s 500: Félix Roussel, Canada', 'winner'),
  row('Men’s 1,000: 1. Jens van ’t Wout, Neth.; 2. Mathieu Pelletier, Canada; 3. Michal Niewinski, Poland', '1:26.706'),
  row('Mixed 2,000 relay: 1. Netherlands; 2. Canada; 3. China', '2:37.131'),
  row('Men’s 5,000 relay: 1. Canada; 2. China; 3. South Korea', '6:59.327', 'hlr'),
  sub('Schedule'),
  row('World Tour · Seoul', 'Nov. 20-22'),
  row('World Tour · Shanghai', 'Nov. 27-29'),
  row('World Tour · Beijing', 'Dec. 4-6'),
  row('European Championships · Dresden, Germany', 'Jan. 15-17'),
  row('World Tour · Tilburg, Netherlands', 'Feb. 12-14'),
  row('World Championships · Seoul', 'March 12-14'),
  nt('Canada won nine medals in Montreal. The season opened in Vancouver, Oct. 23-25.'),
])

cal = block('Winter Sports Calendar · 2026-27 season', [
  sub('This week'),
  row('Ski jumping World Cup opener · Lillehammer, Norway (mixed team Fri.)', 'Fri.-Sun., Nov. 20-22', 'hlr'),
  row('Figure skating · Finlandia Trophy · Helsinki', 'Fri.-Sat., Nov. 20-21'),
  row('Short track World Tour · Seoul', 'Fri.-Sun., Nov. 20-22'),
  row('Alpine · Gurgl, Austria · women’s slalom', 'Sat., Nov. 21'),
  row('Alpine · Gurgl, Austria · men’s slalom', 'Sun., Nov. 22'),
  sub('Thanksgiving week'),
  row('Luge World Cup opener · Winterberg, Germany', 'race week of Nov. 23-29'),
  row('Biathlon World Cup opener · Kontiolahti, Finland', 'Thu.-Sun., Nov. 26-29'),
  row('Snowboard & freeski big air opener · Innsbruck, Austria', 'Thu.-Sat., Nov. 26-28'),
  row('Cross-country opener · Ruka, Finland (10K classic, classic sprint, 20K mass start free)', 'Fri.-Sun., Nov. 27-29'),
  row('Bobsled & skeleton World Cup opener · Altenberg, Germany', 'Nov. 27-29'),
  row('Figure skating · NHK Trophy · Tokyo', 'Nov. 27-29'),
  row('Short track World Tour · Shanghai', 'Nov. 27-29'),
  row('Alpine · Killington, Vt. · women’s giant slalom, slalom', 'Sat.-Sun., Nov. 28-29', 'hlr'),
  row('Alpine · Copper Mountain, Colo. · men’s super-G, giant slalom', 'Sat.-Sun., Nov. 28-29'),
  row('Ski jumping · Hinzenbach, Austria · women’s normal hill', 'Sat.-Sun., Nov. 28-29'),
  sub('December'),
  row('Biathlon World Cup · Hochfilzen, Austria', 'Dec. 1-6'),
  row('Big air · Beijing (snowboard & freeski)', 'Dec. 3-5'),
  row('Alpine · Beaver Creek, Colo. · men’s downhills, super-G, giant slalom', 'Dec. 3-6'),
  row('Cross-country · Trondheim, Norway', 'Dec. 4-6'),
  row('Short track World Tour · Beijing', 'Dec. 4-6'),
  row('Alpine · Tremblant, Que. · women’s giant slaloms', 'Dec. 5-6'),
  row('Luge World Cup · PyeongChang, South Korea', 'race week of Dec. 7-13'),
  row('Halfpipe opener · Secret Garden, China', 'Dec. 9-12'),
  row('ISU Junior & Senior Grand Prix Final · Chongqing, China', 'Dec. 10-13'),
  row('Slopestyle opener · Breckenridge, Colo.', 'Dec. 10-13'),
  row('Alpine · Beaver Creek, Colo. · women’s downhills, super-G', 'Dec. 11-13'),
  row('Cross-country · Davos, Switzerland', 'Dec. 11-13'),
  row('Moguls World Cup opener · Ruka, Finland', 'Sat., Dec. 12'),
  row('Alpine · Val d’Isère, France · men’s giant slalom, slalom', 'Dec. 12-13'),
  row('Luge World Cup · Yanqing, China', 'race week of Dec. 14-20'),
  row('Halfpipe · Copper Mountain, Colo.', 'Dec. 17-20'),
  row('Alpine · St. Moritz, Switzerland · women’s super-Gs, giant slalom', 'Dec. 18-20'),
  sub('Big dates, 2027 and beyond'),
  row('Tour de Ski begins · Les Rousses, France', 'Jan. 1-3, 2027'),
  row('Aerials World Cup opener · Lac-Beauport, Que.', 'Jan. 9-10, 2027'),
  row('Luge World Championships · Innsbruck-Igls, Austria', 'Feb. 1-7, 2027'),
  row('FIS Alpine World Ski Championships · Crans-Montana, Switzerland', 'Feb. 1-14, 2027'),
  row('Biathlon World Championships · Otepää, Estonia', 'Feb. 10-21, 2027'),
  row('Nordic World Ski Championships · Falun, Sweden', '2027'),
  row('Snowboard, freestyle & freeski World Championships · Montafon, Austria', 'March 2027'),
  row('Short track World Championships · Seoul', 'March 12-14, 2027'),
  row('Ski jumping World Cup Finals · Planica, Slovenia (ski flying)', 'March 18-21, 2027'),
  row('Alpine World Cup Finals · Sun Valley, Idaho', 'March 2027'),
  row('Winter Olympics · French Alps', 'Feb. 2-17, 2030', 'hlr'),
  nt('Dates from the FIS, IBU, ISU, FIL and U.S. Ski &amp; Snowboard calendars; bobsled and skeleton from published IBSF listings. All are subject to change; start times and TV are not yet listed. Luge dates are the race-week windows the FIL publishes, not specific race days.'),
])

new = '<div class="sportgrp"><h3 class="sport">Winter Sports</h3>' + cal + alpine + alpine_lead + speed + figure + short + '</div>'
a = src.index('<div class="sportgrp"><h3 class="sport">Winter Sports</h3>')
b = src.index('<div class="sportgrp"><h3 class="sport">Miscellany</h3>')
out = src[:a] + new + src[b:]
open('/home/claude/agate_new.html','w').write(out)
print(len(src), len(out))
