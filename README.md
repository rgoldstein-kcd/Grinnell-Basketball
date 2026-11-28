# Pioneer Hoops Archive

A browsable archive of every Grinnell College men's basketball player with a recorded stat line, from 1947-48 to the current season, plus what notable players went on to do after Grinnell.

## Views

- **Players**: all 531 players, sortable by any stat, in per-game or totals mode. Filter by era, status (former or current) and post-college outcome.
- **Seasons & Now**: a snapshot of the current season (record, results, schedule, leaders, outlook), a recap of last season, a season-history chart (win %, team scoring, 3-point attempts) and a season-by-season table.
- **Stat Lab**: a scatter plot of any two career stats, career leaderboards and the best single seasons.
- **Life After Grinnell**: documented careers (pro basketball, coaching, medicine, law, business, and more), each with its sources.
- **Player profile**: opens from anywhere. Shows the headshot (2011-12 onward), bio, outcome with sources, career tiles, a points-per-game chart and a season-by-season table.

## Run it

It's a static page that loads `data/*.json`, so serve the folder over HTTP:

```sh
python3 -m http.server 8000   # then open http://localhost:8000
```

## Data sources

All stats come from Grinnell Athletics ([pioneers.grinnell.edu](https://pioneers.grinnell.edu)):

| Seasons | Source |
|---|---|
| 1947-48 to 2002-03 | Season summary PDFs on the [season-by-season stats page](https://pioneers.grinnell.edu/sports/2012/4/14/MBB_0414121814.aspx). No 1981-82 summary is posted. |
| 2003-04 to 2010-11 | Legacy StatCrew season box scores |
| 2011-12 onward | Sidearm stats and roster pages (these also provide hometowns, high schools, positions and headshots) |

2020-21 was cancelled. Stats the program didn't track in an era show as a dash; for example, there are no 3-pointers before 1986-87, and early decades have no assists or steals.

Post-college outcomes (`data/outcomes.json`) cover about 120 players: the top career scorers, standout seasons and Grinnell Athletics Hall of Fame members. Entries come from Hall of Fame bios, Grinnell news, alumni pages and other public sources. Every entry lists its sources and a confidence level. Only professional or public information is recorded.

## Rebuild the data

```sh
scripts/fetch.sh /path/to/raw   # downloads pages, then runs build_data.py, fetch_headshots.py, build_snapshot.py
python3 scripts/merge_outcomes.py research/round*.json   # merge outcome research (research/ holds the raw findings)
```

Requires `python3` with `beautifulsoup4`, `lxml` and `Pillow`, plus `pdftotext` (poppler-utils).
