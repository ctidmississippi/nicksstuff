def W(rows, note=None):
    # Rows with no confirmed U.S. home and the TV caveat notes are left off (Nick, Dec. 18: no TV explanations).
    body=''.join(f'<div><span>{l}</span><span>{r}</span></div>' for l,r in rows if not r.startswith(U))
    return f'<div class="agblock watch"><h5>Where to watch · U.S.</h5>{body}</div>' if body else ''
U='<i>unconfirmed</i>'
watch={
 'This Week &amp; Calendar': W([
   ('Alpine, figure skating','NBC · Peacock'),('Speedskating','Peacock'),
   ('Cross-country, jumping, Nordic combined, freestyle, snowboard','free FIS channel · YouTube'),
   ('U.S.-hosted FIS events','NBC · Peacock'),('Curling (Grand Slams, Rock League)','ESPN+'),
   ('PWHL','ION · Scripps Sports Network'),('World Juniors','NHL Network'),
   ('Luge, bobsled, skeleton, biathlon, short track',U)],
   'Free FIS channel = “Ski &amp; Snowboard World Cup,” a free ad-supported stream on Prime Video, Fire TV, Google TV, Plex, The Roku Channel and Xumo Play. “Unconfirmed” means no U.S. deal for 2026-27 could be found; last season’s home is noted in each section.'),
 'Alpine Skiing': W([('Every World Cup race and the World Championships','Peacock (live)'),
   ('Major events: Kitzbühel, Killington, Beaver Creek, Copper, Sun Valley Finals, Crans-Montana','NBC · NBCSN'),
   ('Replays','YouTube, 24 hrs later')]),
 'Nordic': W([('Cross-country, ski jumping, Nordic combined','free FIS channel · YouTube'),
   ('Lake Placid ski jumping (Feb. 6-7)','NBC · Peacock'),
   ('Biathlon',U)],'Biathlon: last season the free U.S. option was Eurovision Sport and the IBU’s Biathlon World platform.'),
 'Speedskating': W([('World Cups','Peacock'),('Also','ISU YouTube channel')]),
 'Figure Skating': W([('Every Grand Prix event, Final, U.S. Championships, Europeans, Four Continents, Worlds','Peacock (every skater, live)'),
   ('30+ hours of broadcast coverage','NBC · some on NBCSN')]),
 'Short Track': W([('World Tour, Europeans, Worlds',U)],'Check US Speedskating’s where-to-watch page before each event.'),
 'Sliding': W([('Luge',U+' · FIL YouTube likely'),('Bobsled &amp; skeleton',U)],
   'Luge: last season NBC streamed only the two U.S. races on Peacock; the FIL streams every race on YouTube where there is no TV partner, and there are no U.S. stops this season.'),
 'Snowboard': W([('World Cups abroad','free FIS channel · YouTube'),('U.S. stops (Copper Mountain, Aspen)','NBC · Peacock')]),
 'Freestyle': W([('World Cups abroad','free FIS channel · YouTube'),('Lake Placid, Waterville Valley, Deer Valley','NBC · Peacock')]),
 'Curling': W([('Grand Slam of Curling, Rock League (300+ hours)','ESPN+'),('U.S. national championships','free on host-club YouTube'),('World Championships',U)]),
 'Hockey': W([('PWHL Saturday Game of the Week','ION'),('Two more PWHL games a week','Scripps Sports Network (free)'),
   ('PWHL, all games','league YouTube'),('World Juniors (Dec. 26-Jan. 5)','NHL Network'),('Men’s Worlds (May)',U)],
   None),
}
