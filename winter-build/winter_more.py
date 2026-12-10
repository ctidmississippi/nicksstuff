def row(l, r='', cls=None):
    c = f' class="{cls}"' if cls else ''
    return f'<div{c}><span>{l}</span><span>{r}</span></div>'
def sub(t): return f'<div class="sub"><span>{t}</span><span></span></div>'
def nt(t): return f'<div class="nt"><span>{t}</span><span></span></div>'
def block(title, rows): return f'<div class="agblock"><h5>{title}</h5>' + ''.join(rows) + '</div>'

hockey = block('Hockey', [
  sub('Women’s World Championship · Herning, Denmark · Mon., Nov. 16'),
  row('<b>United States 6, Canada 2</b> (gold)', 'Final', 'hlr'),
  row('U.S.: Hilary Knight 2, Kelly Pannek 2 · Canada: Sarah Fillier 2', ''),
  row('Semifinal: United States 5, Finland 0', ''),
  nt('The U.S. repeated as champion for its 12th world title, one behind Canada; Knight, 37, won her 11th gold in 16 world championships. First women’s worlds held in November, a permanent move.'),
  sub('Milan Cortina Olympics · gold medal games'),
  row('Men: United States 2, Canada 1 (OT) · Jack Hughes winner, Connor Hellebuyck 41 saves', 'Feb. 22', 'hlr'),
  row('Men’s bronze: Finland 6, Slovakia 1', ''),
  row('Women: United States 2, Canada 1 (OT) · Megan Keller winner', 'Feb. 19', 'hlr'),
  row('Women’s bronze: Switzerland 2, Sweden 1 (OT)', ''),
  sub('PWHL · 2026-27'),
  row('Training camps open', 'Wed., Nov. 18'),
  row('Preseason scrimmages, all 12 teams', 'Nov. 22-30'),
  row('Defending Walter Cup champion', 'Montréal Victoire'),
  nt('First U.S. men’s gold since 1980, and the first U.S. sweep of both Olympic hockey golds. The PWHL adds Detroit, Hamilton, Las Vegas and San Jose and splits into two conferences; Montréal captain Marie-Philip Poulin will miss the start after knee surgery.'),
])

curling = block('Curling', [
  sub('Grand Slam · Masters · Medicine Hat, Alta.'),
  row('Men’s final: Matt Dunstone, Canada 7, Bruce Mouat, Scotland 6', 'Nov. 8'),
  sub('2026 world champions'),
  row('Women (Calgary): Switzerland (Xenia Schwaller) 7, Canada (Kerri Einarson) 5', 'March 22'),
  row('Women’s bronze: Sweden 8, Japan 5', ''),
  row('Men (Ogden, Utah): Sweden', 'March-April'),
  sub('Milan Cortina Olympic champions'),
  row('Men: Canada (Brad Jacobs) 9, Britain (Mouat) 6', 'gold', 'hlr'),
  row('Women: Sweden; silver Switzerland, bronze Canada', 'gold', 'hlr'),
  row('Mixed doubles: Sweden (Isabella &amp; Rasmus Wranå) 6, USA (Cory Thiesse-Korey Dropkin) 5', 'gold'),
  nt('Dunstone repeated as Masters champion. The new men’s World Championship Qualifier was played Nov. 8-13 in Aberdeen, Scotland; the women’s is Nov. 21-26 in Östersund, Sweden. The National Grand Slam is under way this week in Sydney, N.S. Thiesse became the first American woman to win an Olympic curling medal.'),
])

nordic = block('Nordic · Ski Jumping, Cross-Country, Nordic Combined, Biathlon', [
  sub('Ski jumping · 2025-26 overall champions'),
  row('Men: Domen Prevc, Slovenia', '1st title'),
  row('Women: Nika Prevc, Slovenia', '3rd title'),
  row('2026-27 opener · Lillehammer, Norway', 'Nov. 20-22', 'hlr'),
  row('Finals · Planica, Slovenia (ski flying)', 'March 18-21'),
  nt('The Prevcs were the first siblings to lead both World Cups at once. New this season: the first women’s Four Hills Tournament and a rookie ranking for under-23s.'),
  sub('Cross-country · 2025-26 overall champions'),
  row('Men: Johannes Høsflot Klæbo, Norway', '6th title'),
  row('Women: Jessie Diggins, USA', '4th title'),
  row('Opener · Ruka, Finland', 'Nov. 27-29', 'hlr'),
  row('Tour de Ski starts · Les Rousses, France (first French stage)', 'Jan. 1-3'),
  sub('Nordic combined · 2025-26 overall champions'),
  row('Men: Johannes Lamparter, Austria', '2nd title'),
  row('Women: Ida Marie Hagen, Norway', 'champion'),
  sub('Biathlon · 2025-26 overall champions'),
  row('Men: Éric Perrot, France', '1st title'),
  row('Women: Lou Jeanmonnot, France', '1st title'),
  row('Opener · Kontiolahti, Finland', 'Nov. 26-29', 'hlr'),
  row('World Championships · Otepää, Estonia', 'Feb. 10-21'),
  nt('Perrot and Jeanmonnot were the first French pair to win both big crystal globes in the same season; both had finished second the previous two winters.'),
])

sliding = block('Sliding · Luge, Bobsled, Skeleton', [
  sub('Luge · 2025-26 overall champions'),
  row('Men’s singles: Felix Loch, Germany', '8th title'),
  row('Women’s singles: Julia Taubitz, Germany (634 pts, 4 ahead of Merle Fräbel)', '6th title'),
  row('Men’s doubles: Tobias Wendl-Tobias Arlt, Germany', '7th title'),
  row('Women’s doubles: Selina Egle-Lara Kipp, Austria', '2nd title'),
  row('Opener · Winterberg, Germany', 'week of Nov. 23', 'hlr'),
  row('World Championships · Innsbruck-Igls, Austria', 'Feb. 1-7'),
  sub('Bobsled · 2025-26 overall champions'),
  row('Men (combined, two-man, four-man): Johannes Lochner, Germany', 'sweep'),
  row('Women (combined, monobob, two-woman): Laura Nolte, Germany', 'sweep'),
  row('Olympic two-woman: Laura Nolte-Deborah Levi, Germany', 'gold'),
  sub('Skeleton · 2025-26 overall champions'),
  row('Men: Matt Weston, Britain', '3rd title'),
  row('Women: Kim Meylemans, Belgium', '1st title'),
  row('Bobsled &amp; skeleton opener · Altenberg, Germany', 'Nov. 27-29', 'hlr'),
  nt('Germany swept the Olympic two-man podium at Cortina; Switzerland’s Michael Vogt took four-man bronze, its first medal in the event since 2006.'),
])

snow = block('Snowboard', [
  sub('2025-26 crystal globe winners · Men / Women'),
  row('Park &amp; pipe overall: Yuto Totsuka, Japan / Gaon Choi, S. Korea', ''),
  row('Halfpipe: Totsuka / Choi', ''),
  row('Slopestyle: Su Yiming, China / Lily Dhawornvej, USA', ''),
  row('Big air: Su Yiming / Miyabi Onitsuka, Japan', ''),
  row('Snowboard cross: Leon Ulbricht, Germany / Charlotte Bankes, Britain', ''),
  row('Parallel overall: Maurizio Bormolini, Italy / Tsubaki Miki, Japan', ''),
  sub('2026-27 openers'),
  row('Big air · Innsbruck, Austria', 'Nov. 26-28', 'hlr'),
  row('Parallel slalom · Shenzhen, China', 'Fri., Nov. 27'),
  row('Halfpipe · Secret Garden, China', 'Dec. 9-12'),
  row('Slopestyle · Breckenridge, Colo.', 'Dec. 10-13'),
  row('Snowboard cross · Cervinia, Italy', 'Dec. 11-13'),
  nt('Totsuka (Olympic halfpipe champion) won a record fifth park and pipe globe; Choi, 17, won Olympic halfpipe gold. Bankes added the cross globe to her Olympic gold.'),
])

free = block('Freestyle Skiing', [
  sub('2025-26 crystal globe winners · Men / Women'),
  row('Moguls overall: Ikuma Horishima, Japan / Olivia Giaccio, USA', ''),
  row('Moguls: Horishima / Jakara Anthony, Australia', ''),
  row('Dual moguls: Horishima / Jaelin Kauf, USA', ''),
  row('Ski cross: Reece Howden, Canada / Sandra Näslund, Sweden', ''),
  row('Freeski overall: Henry Sildaru, Estonia / Kirsty Muir, Britain', ''),
  row('Freeski slopestyle: Birk Ruud, Norway / Muir', ''),
  row('Freeski halfpipe: Finley Melville Ives, N.Z. / Zoe Atkin, Britain', ''),
  row('Aerials: China swept the globes', ''),
  sub('2026-27 openers'),
  row('Freeski big air · Innsbruck', 'Fri., Nov. 27', 'hlr'),
  row('Moguls · Ruka, Finland', 'Sat., Dec. 12'),
  row('Aerials · Lac-Beauport, Que.', 'Jan. 9-10'),
  nt('Eileen Gu won Olympic halfpipe gold on the final day in Livigno, making her six-for-six in Olympic medal events. Dual moguls made its Olympic debut. Canada won its 17th Nations Cup.'),
])
