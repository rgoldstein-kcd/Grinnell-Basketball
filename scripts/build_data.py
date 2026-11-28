"""Build data/players.json and data/seasons.json from Grinnell athletics stat archives.

Sources (all from pioneers.grinnell.edu, saved locally first by scripts/fetch.sh):
  * 1947-48 .. 2002-03  season summary PDFs  -> converted with `pdftotext -layout` to old/MBBxxxx_yy.txt
  * 2003-04 .. 2010-11  legacy StatCrew pages  -> old/teamcumeYYYY.htm
  * 2011-12 .. present  Sidearm stats + roster pages -> statsYYYY-YY.html, rosterYYYY-YY.html

Usage: python3 scripts/build_data.py RAW_DIR OUT_DIR
"""
import html as htmllib
import json
import os
import re
import sys
import unicodedata

from bs4 import BeautifulSoup

RAW, OUT = sys.argv[1], sys.argv[2]
OLD = os.path.join(RAW, "old")

COUNT_KEYS = ["gp", "gs", "min", "fgm", "fga", "tpm", "tpa", "ftm", "fta",
              "pts", "oreb", "dreb", "reb", "pf", "ast", "to", "stl", "blk"]


def season_label(y):
    return f"{y}-{str(y + 1)[2:]}"


def norm_name(n):
    n = unicodedata.normalize("NFKD", n).encode("ascii", "ignore").decode()
    n = re.sub(r"\.{2,}", "", n)
    n = re.sub(r"\s+", " ", n).strip()
    if "," in n and not re.search(r",\s*(Jr|Sr|II|III|IV)\.?$", n):
        last, first = [x.strip() for x in n.split(",", 1)]
        n = f"{first} {last}"
    return n


# spelling / nickname variants of the same player across source files
ALIASES = {
    "Matt Brown": "Matthew Brown", "Wood Piirto": "Woody Piirto", "Adams": "Mel Adams",
    "Patrcik Choquette": "Patrick Choquette", "Nate Wineinger": "Nathan Wineinger",
}
SKIP_NAMES = {"Others", "Team", "TEAM"}


def name_key(n):
    n = norm_name(n)
    n = ALIASES.get(n, n).lower()
    n = re.sub(r"\b(jr|sr|ii|iii|iv)\b\.?", "", n)
    return re.sub(r"[^a-z]", "", n)


def num(v):
    v = (v or "").strip()
    if v in ("", "-", "--"):
        return None
    try:
        return float(v) if "." in v else int(v)
    except ValueError:
        return None


def pair(v):
    a, b = v.split("-")
    return int(a), int(b)


players = {}        # key -> player dict
seasons_meta = {}   # season -> {coach, record, conf_record}


def get_player(raw_name, season):
    """Find/create player. Same name >6 years apart is treated as a different person."""
    raw_name = ALIASES.get(norm_name(raw_name), norm_name(raw_name))
    base = name_key(raw_name)
    y = int(season[:4])
    i = 0
    while True:
        k = base if i == 0 else f"{base}{i + 1}"
        p = players.get(k)
        if p is None:
            p = players[k] = {"id": k, "name": norm_name(raw_name), "seasons": {}, "bio": {}}
            return p
        years = [int(s[:4]) for s in p["seasons"]]
        if not years or min(abs(y - x) for x in years) <= 6:
            return p
        i += 1


def put_stats(p, season, st, src):
    e = p["seasons"].setdefault(season, {})
    st = {k: v for k, v in st.items() if v is not None}
    gp = st.get("gp") or 0
    if gp:
        st["ppg"] = round(st.get("pts", 0) / gp, 1)
        st["rpg"] = round(st.get("reb", 0) / gp, 1) if "reb" in st else None
        st["apg"] = round(st.get("ast", 0) / gp, 1) if "ast" in st else None
        if st.get("min"):
            st["mpg"] = round(st["min"] / gp, 1)
    for a, b, c in (("fgm", "fga", "fgpct"), ("tpm", "tpa", "tppct"), ("ftm", "fta", "ftpct")):
        st[c] = round(st[a] / st[b], 3) if st.get(b) else None
    e["stats"] = {k: v for k, v in st.items() if v is not None}
    e["source"] = src


# ---------------------------------------------------------------- 1947-2003 PDFs
PDF_ROW = re.compile(r"^\s*(?P<name>[A-Za-z][A-Za-z .'\-,]+?)\s+(?P<gpgs>\d+-\d+)\s+(?P<rest>.+)$")
for fn in sorted(os.listdir(OLD)):
    m = re.match(r"MBB(\d{4})_(\d{2,4})\.txt$", fn)
    if not m:
        continue
    season = season_label(int(m.group(1)))
    src = f"Grinnell season summary PDF ({season})"
    txt = open(os.path.join(OLD, fn), encoding="utf-8", errors="ignore").read()
    meta = seasons_meta.setdefault(season, {})
    cm = re.search(r"Head Coach:\s*(.+)", txt)
    if cm:
        meta["coach"] = cm.group(1).strip()
    rm = re.search(r"Overall:\s*(\d+-\d+).*?Conference:\s*(\d+-\d+)", txt)
    if rm:
        meta["record"], meta["conf_record"] = rm.group(1), rm.group(2)
    block = txt.split("\nPlayer", 1)[1] if "\nPlayer" in txt else ""
    for line in block.splitlines()[1:]:
        if re.match(r"\s*(Team|Opp) totals", line) or not line.strip():
            if "totals" in line:
                if line.strip().startswith("Opp"):
                    break
                continue
            continue
        rm = PDF_ROW.match(line)
        if not rm:
            continue
        toks = [rm.group("gpgs")] + rm.group("rest").split()
        if len(toks) != 20:
            print("skip pdf row", season, line.strip()[:80], len(toks))
            continue
        gp, gs = pair(toks[0])
        fgm, fga = pair(toks[2]); tpm, tpa = pair(toks[4]); ftm, fta = pair(toks[6])
        st = dict(gp=gp, gs=gs or None, min=num(toks[1]) or None, fgm=fgm, fga=fga,
                  tpm=tpm if season >= "1986-87" else None, tpa=tpa if season >= "1986-87" else None,
                  ftm=ftm, fta=fta, reb=num(toks[10]), pf=num(toks[12]),
                  ast=num(toks[14]), to=num(toks[15]), blk=num(toks[16]), stl=num(toks[17]),
                  pts=num(toks[18]))
        # older PDFs pad untracked stats with zeros and placeholder off/def splits; drop all-zero categories later
        put_stats(get_player(rm.group("name"), season), season, st, src)

# ---------------------------------------------------------------- 2003-2011 StatCrew
SC_ROW = re.compile(r"^\s*\d+\s+(?P<name>.+?)\.{2,}\s+(?P<rest>\d+-\d+\s+.+)$")
for fn in sorted(os.listdir(OLD)):
    m = re.match(r"teamcume(\d{2})(\d{2})\.htm$", fn)
    if not m:
        continue
    y = 2000 + int(m.group(1))
    season = season_label(y)
    src = f"Grinnell StatCrew season box score ({season})"
    t = open(os.path.join(OLD, fn), encoding="latin-1").read()
    t = htmllib.unescape(re.sub(r"<[^>]+>", " ", t))
    meta = seasons_meta.setdefault(season, {})
    rm = re.search(r"ALL GAMES\.+\s*\((\d+-\d+)\)", t)
    if rm:
        meta["record"] = rm.group(1)
    rm = re.search(r"CONFERENCE\.+\s*\((\d+-\d+)\)", t)
    if rm:
        meta["conf_record"] = rm.group(1)
    meta["coach"] = "David Arseneault"
    # first "Season Box Score" table = all games
    part = t.split("## Player", 1)[1].split("Total....", 1)[0]
    for line in part.splitlines():
        rm = SC_ROW.match(line)
        if not rm:
            continue
        toks = rm.group("rest").split()
        if len(toks) != 21:
            print("skip sc row", season, line.strip()[:80], len(toks))
            continue
        gp, gs = pair(toks[0])
        fgm, fga = pair(toks[3]); tpm, tpa = pair(toks[5]); ftm, fta = pair(toks[7])
        st = dict(gp=gp, gs=gs, min=num(toks[1]), fgm=fgm, fga=fga, tpm=tpm, tpa=tpa, ftm=ftm, fta=fta,
                  oreb=num(toks[9]), dreb=num(toks[10]), reb=num(toks[11]), pf=num(toks[13]),
                  ast=num(toks[15]), to=num(toks[16]), blk=num(toks[17]), stl=num(toks[18]), pts=num(toks[19]))
        put_stats(get_player(rm.group("name"), season), season, st, src)

# ---------------------------------------------------------------- 2011+ Sidearm
SIDEARM_KEYS = ["gp", "gs", "min", "mpg", "fgm", "fga", "fgpct", "tpm", "tpa", "tppct", "ftm", "fta", "ftpct",
                "pts", "ppg", "oreb", "dreb", "reb", "rpg", "pf", "ast", "to", "stl", "blk"]


def txt_of(el, sel):
    e = el.select_one(sel)
    return re.sub(r"\s+", " ", e.get_text(" ", strip=True)).strip() if e else None


for y in range(2011, 2030):
    season = season_label(y)
    sp = os.path.join(RAW, f"stats{season}.html")
    if os.path.exists(sp):
        s = BeautifulSoup(open(sp, encoding="utf-8").read(), "lxml")
        title = s.title.get_text() if s.title else ""
        tbl = [t for t in s.select("table") if t.find("caption")
               and t.find("caption").get_text(strip=True) == "Overall Individual Statistics"]
        if season in title and tbl:
            src = f"pioneers.grinnell.edu stats {season}"
            for tr in tbl[0].select("tbody tr"):
                a = tr.select_one("a[data-player-id]")
                if not a:
                    continue
                tds = [td for td in tr.find_all("td") if td.get("data-label") and td["data-label"] != "BIO"]
                vals = [num(td.get_text(strip=True)) for td in tds]
                if len(vals) != len(SIDEARM_KEYS):
                    print("skip sidearm row", season, a.get_text(strip=True), len(vals))
                    continue
                st = {k: v for k, v in zip(SIDEARM_KEYS, vals) if k not in ("mpg", "fgpct", "tppct", "ftpct", "ppg", "rpg")}
                p = get_player(a.get_text(strip=True), season)
                put_stats(p, season, st, src)
                bio = tr.select_one("a[href*='/roster/']")
                if bio:
                    p["bio"]["url"] = "https://pioneers.grinnell.edu" + bio["href"]
            # team record from game-by-game table
            gbg = [t for t in s.select("table") if t.find("caption")
                   and "Game By Game - Team" in t.find("caption").get_text()]
            if gbg:
                wl = [td.get_text(strip=True) for tr in gbg[0].select("tbody tr")
                      for td in tr.find_all("td")[3:4]]
                w, l = wl.count("W"), wl.count("L")
                if w + l:
                    seasons_meta.setdefault(season, {})["record"] = f"{w}-{l}"
    rp = os.path.join(RAW, f"roster{season}.html")
    if os.path.exists(rp):
        s = BeautifulSoup(open(rp, encoding="utf-8").read(), "lxml")
        lis = s.select("li.sidearm-roster-player")
        if season not in (s.title.get_text() if s.title else "") or len(lis) < 5:
            continue
        coach = s.select_one(".sidearm-roster-coach-title")
        for li in lis:
            nm = txt_of(li, ".sidearm-roster-player-name h3") or txt_of(li, ".sidearm-roster-player-name")
            nm = re.sub(r"^\d+\s+", "", nm or "")
            if not nm:
                continue
            p = get_player(nm, season)
            e = p["seasons"].setdefault(season, {})
            for f, sel in (("class", ".sidearm-roster-player-academic-year"),
                           ("pos", ".sidearm-roster-player-position-long-short"),
                           ("height", ".sidearm-roster-player-height"),
                           ("weight", ".sidearm-roster-player-weight"),
                           ("jersey", ".sidearm-roster-player-jersey-number")):
                v = txt_of(li, sel)
                if v:
                    e[f] = v
            for f, sel in (("hometown", ".sidearm-roster-player-hometown"),
                           ("highschool", ".sidearm-roster-player-highschool")):
                v = txt_of(li, sel)
                if v:
                    p["bio"][f] = v
            a = li.select_one(".sidearm-roster-player-name a[href]")
            if a:
                p["bio"]["url"] = "https://pioneers.grinnell.edu" + a["href"]

# ---------------------------------------------------------------- untracked categories
# Old PDFs print 0 for stats nobody kept that year; drop a stat when every player in the season has 0.
from collections import defaultdict
by_season = defaultdict(list)
for p in players.values():
    for se, e in p["seasons"].items():
        if e.get("stats"):
            by_season[se].append(e["stats"])
for se, rows in by_season.items():
    for k in ("min", "gs", "ast", "to", "blk", "stl", "oreb", "dreb", "reb", "pf", "tpm", "tpa"):
        if all(not r.get(k) for r in rows):
            for r in rows:
                r.pop(k, None)
                if k == "ast": r.pop("apg", None)
                if k == "reb": r.pop("rpg", None)
                if k == "tpa": r.pop("tppct", None)
                if k == "min": r.pop("mpg", None)
    for r in rows:
        if "mpg" in r and not r.get("min"):
            r.pop("mpg")

# ---------------------------------------------------------------- surname-only rows (1940s PDFs)
for k, p in list(players.items()):
    if " " in p["name"]:
        continue
    ys = [int(s[:4]) for s in p["seasons"]]
    cands = [q for q in players.values() if q is not p and q["name"].split()[-1] == p["name"]
             and min(abs(a - int(s[:4])) for a in ys for s in q["seasons"]) <= 1
             and not set(q["seasons"]) & set(p["seasons"])]
    if len(cands) == 1:
        cands[0]["seasons"].update(p["seasons"])
        del players[k]

# ---------------------------------------------------------------- derive careers
CLASS_LEFT = {"Fr.": 4, "So.": 3, "Jr.": 2, "Sr.": 1, "Gr.": 1}
CURRENT = season_label(2026)
out = []
for p in players.values():
    if p["name"] in SKIP_NAMES:
        continue
    ss = sorted(p["seasons"])
    if not any(p["seasons"][x].get("stats") for x in ss) and ss[-1] != season_label(2026):
        continue  # roster-only entries (team managers, never appeared in a game)
    with_stats = [s for s in ss if p["seasons"][s].get("stats")]
    if not ss:
        continue
    tot = {k: 0 for k in COUNT_KEYS}
    tracked = {k: False for k in COUNT_KEYS}
    best = None
    for se in with_stats:
        st = p["seasons"][se]["stats"]
        for k in COUNT_KEYS:
            if k in st:
                tracked[k] = True
            tot[k] += st.get(k) or 0
        if best is None or st.get("ppg", 0) > best[1]:
            best = (se, st.get("ppg", 0))
    career = {}
    if with_stats:
        gp = tot["gp"] or 1
        career = {k: v for k, v in tot.items() if tracked[k] or k in ("gp", "pts", "fgm", "fga", "ftm", "fta")}
        career.update(seasons=len(with_stats), ppg=round(tot["pts"] / gp, 1),
                      best_ppg=best[1], best_season=best[0])
        for k, kk in (("reb", "rpg"), ("ast", "apg"), ("stl", "spg"), ("blk", "bpg"), ("min", "mpg")):
            if tracked[k]:
                career[kk] = round(tot[k] / gp, 1)
        for a, b, c in (("fgm", "fga", "fgpct"), ("tpm", "tpa", "tppct"), ("ftm", "fta", "ftpct")):
            if tracked[a] and tot[b]:
                career[c] = round(tot[a] / tot[b], 3)
    last = ss[-1]
    cls = p["seasons"][last].get("class")
    grad = int(last[:4]) + CLASS_LEFT.get(cls, 1)
    meta = p["seasons"][last]
    out.append({
        "id": p["id"], "name": p["name"],
        "first_season": ss[0], "last_season": last, "grad_year": grad,
        "active": last == CURRENT,
        "decade": f"{(int(ss[0][:4]) // 10) * 10}s",
        "pos": next((p["seasons"][s].get("pos") for s in reversed(ss) if p["seasons"][s].get("pos")), None),
        "height": next((p["seasons"][s].get("height") for s in reversed(ss) if p["seasons"][s].get("height")), None),
        "bio": p["bio"], "career": career, "seasons": p["seasons"],
    })

out.sort(key=lambda x: -(x["career"].get("pts") or 0))
os.makedirs(OUT, exist_ok=True)
json.dump(out, open(os.path.join(OUT, "players.json"), "w"), separators=(",", ":"))
json.dump(dict(sorted(seasons_meta.items())), open(os.path.join(OUT, "seasons.json"), "w"), indent=1)
print(len(out), "players;", sum(1 for x in out if x["career"]), "with stats;",
      len({s for x in out for s in x["seasons"]}), "seasons")
