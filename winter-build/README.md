# Winter Agate build

Builds `../winter/index.html` (https://nicholasncarr.com/winter/).

    cd winter-build && python3 build_winter2.py   # writes out/index.html
    cp out/index.html ../winter/index.html

- `winter_new.py`: the sport blocks (results, schedules). Edit this each refresh.
- `build_winter2.py`: the "This Week" calendar, Latest Winners strip, dateline, colophon and section order.
- `winter.py`, `winter_more.py`, `season.py`, `watch.py`, `wjc.py`: older blocks that `winter_new.py` overrides, plus the full season calendar, where-to-watch boxes and World Junior schedule.
- `index.html`: head, styles and scripts template.

A push to `main` republishes the site (`.github/workflows/site.yml`). Times are Central.

- `calendar_data.py`: the calendar as dated data. The page picks this week / next week / later from today's date and drops finished events automatically; add new events there. PWHL games are added automatically from ESPN (`pwhl.py`).
