"""Merge researched outcome files + Hall of Fame bio findings into data/outcomes.json.
Usage: python3 scripts/merge_outcomes.py outcomes0.json outcomes1.json ..."""
import json, re, sys
ids = {p["id"] for p in json.load(open("data/players.json"))}
out = {}
researched = set()
for f in sys.argv[1:]:
    for o in json.load(open(f)):
        if not re.search(r"not (yet )?(researched|searched)|budget", (o.get("details") or "") + (o.get("headline") or ""), re.I):
            researched.add(o["id"])
        if o.get("status") != "found" or o.get("category") in ("Unknown",):
            continue
        out[o["id"]] = {k: o.get(k) for k in ("category", "headline", "details", "pro_career", "sources", "confidence")}

HOF = "https://pioneers.grinnell.edu/honors/grinnell-college-athletics-hall-of-fame/"
def hof(slug, name): return {"title": f"Grinnell Athletics Hall of Fame: {name}", "url": HOF + slug}
# Findings read directly from Grinnell Athletics Hall of Fame bios
out.update({
 "dennisasby": dict(category="Medicine/Health", headline="Physician (internal medicine) in Portland, Ore.",
   details="Three-sport Hall of Famer (football, basketball, track) on the early-'60s title teams. Graduated from the University of Iowa medical school and became an internist.",
   pro_career=None, sources=[hof("dennis-asby/62", "Dennis Asby")], confidence="high"),
 "richardwemer": dict(category="Medicine/Health", headline="Surgeon (otolaryngology – head & neck surgery)",
   details="Eleven-letter athlete and football All-American who played one season of basketball. Went to medical school and did his residency in otolaryngology–head and neck surgery at the University of Kansas Medical Center.",
   pro_career=None, sources=[hof("richard-wemer/10", "Richard Wemer")], confidence="high"),
 "bobdibble": dict(category="Medicine/Health", headline="Physician; taught at Howard University medicine",
   details="Three-time conference tennis champion who lettered three years in basketball. Earned his M.D. at Howard University, taught there and ran a private practice for nearly four decades.",
   pro_career=None, sources=[hof("robert-dibble/17", "Robert Dibble")], confidence="high"),
 "bobwatt": dict(category="Law", headline="Founded D.C. law firm Watt, Tieder, Hoffar & Fitzgerald",
   details="Nine-letter athlete and 1966-67 basketball captain. Founded the construction-law firm Watt, Tieder, Hoffar and Fitzgerald in 1978 and was named one of Virginia's best lawyers.",
   pro_career=None, sources=[hof("robert-watt/29", "Robert Watt")], confidence="high"),
 "jeffpedersen": dict(category="Coaching", headline="Grinnell head football coach, then head track & field coach",
   details="Two-time football All-American who also lettered twice in basketball. After coaching at Catholic University he returned to Grinnell as head football coach for ten years (MWC Coach of the Year in his first season) and became head track and field coach in 2020.",
   pro_career=None, sources=[hof("jeff-pedersen/122", "Jeff Pedersen")], confidence="high"),
 "stevediekmann": dict(category="Business/Finance", headline="Managing director at Nomura Securities; now nonprofit director",
   details="Two-time All-American who set the D-III single-season scoring record (37.3 ppg in 1994-95). Earned a University of Chicago MBA, spent 15 years in financial markets (most recently managing director at Nomura Securities), and now works as a director for the nonprofit The Leaven.",
   pro_career=None, sources=[hof("steve-diekmann/74", "Steve Diekmann")], confidence="high"),
})
jt = out.get("jacktaylor") or {}
jt.update(category="Coaching", headline="Black River Falls (Wis.) varsity boys coach; runs Taylor Media",
          details="Set the all-time NCAA single-game record with 138 points (Nov. 20, 2012) and scored 109 in another game. Had G League and European tryouts but didn't sign. Earned a biochemistry degree, founded the video production company Taylor Media, and coaches the boys' varsity team at his old high school. Grinnell's Hall of Fame credits him with 2,025 career points; the season stat pages here add up to 1,835.",
          pro_career=None, confidence="high")
jt["sources"] = [hof("jack-taylor/134", "Jack Taylor")] + [s for s in jt.get("sources", []) if "hall-of-fame" not in s["url"]]
out["jacktaylor"] = jt
missing = [k for k in out if k not in ids]
for k in missing:
    print("dropping unknown id", k); out.pop(k)
# Troy Dougherty: football Hall of Famer; his basketball seasons (1994-95, 1997-98) match the bio's
# first year plus "two-year break", so the identity is solid
out["troydougherty"] = dict(category="Education/Academia", headline="Hall of Fame QB; semi-pro football MVP; athletics at BYU-Idaho",
   details="Grinnell Hall of Famer for football (1998 D-III first-team All-America quarterback) who also played two basketball seasons. Played semi-pro football for the Madison Lionz (league MVP 2003 and 2006), earned an M.Ed. in athletic administration from Iowa State, and helped launch the BYU-Idaho Football League.",
   pro_career=None, sources=[hof("troy-dougherty/11", "Troy Dougherty")], confidence="high")
# players who left for Division I programs rather than a post-college career
for k in ("harrisdar", "braedonbayer"):
    if k in out:
        out[k]["category"] = "Transferred"
# identity tie too weak (only a local hospital internship, no link to the college)
out.pop("brianmcmanamy", None)
for k in ("nicklundy", "gabegarcia"):  # "current player" with nothing further to report
    out.pop(k, None)
researched |= set(out)
json.dump({"researched": sorted(researched & ids), "outcomes": out}, open("data/outcomes.json", "w"), indent=1)
from collections import Counter
print(len(out), Counter(v["category"] for v in out.values()))
