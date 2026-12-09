import urllib.request, json
def get(u):
    r=urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"})
    try:
        b=urllib.request.urlopen(r,timeout=30).read(); return len(b), b[:120]
    except Exception as e: return "ERR", str(e)
for u in ["https://kenpom.com/","https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/scoreboard","https://site.web.api.espn.com/apis/v2/sports/basketball/nba/standings","https://api.weather.gov/points/34.3665,-89.5192","https://mississippigridiron.com/"]:
    print(u, get(u))
