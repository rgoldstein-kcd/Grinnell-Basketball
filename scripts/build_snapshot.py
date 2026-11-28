"""Build data/snapshot.json (current-season schedule/results + last-season recap) and
fill modern-era coaches into data/seasons.json.
Usage: python3 scripts/build_snapshot.py RAW_DIR"""
import json, os, re, sys
from bs4 import BeautifulSoup

RAW = sys.argv[1]
CUR, PREV = "2026-27", "2025-26"
MWC = {"Beloit", "Cornell", "Illinois College", "Knox", "Lake Forest", "Lawrence", "Monmouth", "Ripon", "Luther"}


def games(season):
    s = BeautifulSoup(open(os.path.join(RAW, f"sched{season}.html"), encoding="utf-8").read(), "lxml")
    out = []
    for g in s.select("li.sidearm-schedule-game"):
        t = lambda sel: re.sub(r"\s+", " ", g.select_one(sel).get_text(" ", strip=True)) if g.select_one(sel) else ""
        opp = t(".sidearm-schedule-game-opponent-name")
        if opp.lower().startswith("tournament") or "Tournament is" in opp:
            opp = "Midwest Conference Tournament"
        res = t(".sidearm-schedule-game-result")
        m = re.match(r"([WL]),?\s*(\d+)-(\d+)(\s*\(OT\))?", res)
        out.append({
            "date": t(".sidearm-schedule-game-opponent-date").split(")")[0] + ")",
            "home": "sidearm-schedule-home-game" in g.get("class", []),
            "opponent": opp,
            "conf": any(opp.startswith(c) for c in MWC) and "(" not in opp,  # postseason games carry "(Semifinal)" etc.
            "post": bool(re.search(r"\((Semifinal|Championship|Regional|First Round|Second Round)", opp)),
            "result": m.group(1) if m else None,
            "us": int(m.group(2)) if m else None,
            "them": int(m.group(3)) if m else None,
            "ot": bool(m and m.group(4)),
            "note": "Postponed" if "Postponed" in res else None,
        })
    return out


def record(gs, conf=False):
    w = sum(1 for g in gs if g["result"] == "W" and (g["conf"] or not conf))
    l = sum(1 for g in gs if g["result"] == "L" and (g["conf"] or not conf))
    return f"{w}-{l}"


cur, prev = games(CUR), games(PREV)
players = json.load(open("data/players.json"))


def leaders(season, n=6):
    rows = []
    for p in players:
        st = p["seasons"].get(season, {}).get("stats")
        if st:
            rows.append({"id": p["id"], "name": p["name"], "photo": p.get("photo"), "class": p["seasons"][season].get("class"),
                         **{k: st.get(k) for k in ("gp", "pts", "ppg", "rpg", "apg", "tpm", "fgpct", "tppct", "stl", "blk")}})
    rows.sort(key=lambda r: -(r["ppg"] or 0))
    return rows[:n]


roster_cur = [p["id"] for p in players if CUR in p["seasons"]]
departed = [{"id": p["id"], "name": p["name"], "ppg": p["seasons"][PREV].get("stats", {}).get("ppg")}
            for p in players if PREV in p["seasons"] and CUR not in p["seasons"] and p["seasons"][PREV].get("stats")]
departed.sort(key=lambda r: -(r["ppg"] or 0))

played = [g for g in cur if g["result"]]
snap = {
    "season": CUR,
    "as_of": played[-1]["date"] if played else None,
    "record": record(cur), "conf_record": record(cur, True),
    "ppg": round(sum(g["us"] for g in played) / len(played), 1) if played else None,
    "opp_ppg": round(sum(g["them"] for g in played) / len(played), 1) if played else None,
    "games": cur,
    "leaders": leaders(CUR),
    "returning": len(roster_cur),
    "prev": {
        "season": PREV, "record": record(prev), "conf_record": record(prev, True),
        "ppg": round(sum(g["us"] for g in prev if g["result"]) / sum(1 for g in prev if g["result"]), 1),
        "opp_ppg": round(sum(g["them"] for g in prev if g["result"]) / sum(1 for g in prev if g["result"]), 1),
        "games": prev, "leaders": leaders(PREV), "departed": departed,
        "highlights": [
            {"text": "Won the Midwest Conference regular-season title outright at 15-1, Grinnell's first MWC regular-season crown since 2009.",
             "url": "https://pioneers.grinnell.edu/news/2026/2/21/mens-basketball-grinnell-secures-first-midwest-conference-mens-basketball-crown-in-17-years-with-victory-at-cornell.aspx"},
            {"text": "Won the MWC Tournament at Darby Gymnasium, beating Illinois College 94-73 and Monmouth 85-56.",
             "url": "https://pioneers.grinnell.edu/news/2026/2/28/mens-basketball-grinnell-mens-basketball-team-cruises-to-another-midwest-conference-title.aspx"},
            {"text": "Set a school record with 22 wins, then lost 118-86 to John Carroll in the NCAA Division III Tournament first round.",
             "url": "https://pioneers.grinnell.edu/news/2026/3/6/mens-basketball-cold-shooting-plagues-pioneers-in-ncaa-tourney-opening-round-loss-to-john-carroll.aspx"},
            {"text": "Scored 161 points against Greenville, a school record for field-goal percentage in a game.",
             "url": "https://pioneers.grinnell.edu/news/2025/11/12/mens-basketball-grinnell-mens-basketball-team-sets-school-mark-for-field-goal-percentage-in-161-130-win-over-greenville.aspx"},
        ],
    },
    "sources": [
        {"title": f"Grinnell men's basketball schedule {CUR}", "url": f"https://pioneers.grinnell.edu/sports/mens-basketball/schedule/{CUR}"},
        {"title": f"Grinnell men's basketball schedule {PREV}", "url": f"https://pioneers.grinnell.edu/sports/mens-basketball/schedule/{PREV}"},
        {"title": "Season opener recap: Grinnell 120, Greenville 117", "url": "https://pioneers.grinnell.edu/news/2026/11/6/mens-basketball-grinnell-emerges-with-120-117-victory-at-greenville-in-battle-of-high-scoring-squads.aspx"},
    ],
}
json.dump(snap, open("data/snapshot.json", "w"), indent=1)

# modern-era coaches: David Arseneault coached 1989-90 through 2017-18; his son took over for 2018-19
seasons = json.load(open("data/seasons.json"))
for y in range(2011, 2027):
    se = f"{y}-{str(y + 1)[2:]}"
    if se in seasons:
        seasons[se].setdefault("coach", "David Arseneault" if y < 2018 else "David Arseneault Jr.")
seasons[PREV]["record"] = record(prev); seasons[PREV]["conf_record"] = record(prev, True)
seasons[PREV]["note"] = "MWC regular-season & tournament champions; NCAA Tournament"
seasons[CUR] = {**seasons.get(CUR, {}), "record": snap["record"], "conf_record": snap["conf_record"],
                "coach": "David Arseneault Jr.", "note": "In progress"}
json.dump(dict(sorted(seasons.items())), open("data/seasons.json", "w"), indent=1)
print(snap["record"], snap["conf_record"], snap["ppg"], snap["opp_ppg"], "| prev", snap["prev"]["record"], snap["prev"]["conf_record"])
print([l["name"] for l in snap["leaders"]], [d["name"] for d in departed][:6])
