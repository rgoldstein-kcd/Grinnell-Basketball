"""Download each player's most recent roster headshot to data/headshots/<id>.jpg.
Usage: python3 scripts/fetch_headshots.py RAW_DIR"""
import json, os, re, subprocess, sys
from bs4 import BeautifulSoup
sys.path.insert(0, os.path.dirname(__file__))
RAW = sys.argv[1]
players = json.load(open("data/players.json"))
idx = {}
for p in players:
    for s in p["seasons"]:
        idx[(p["name"], s)] = p["id"]
def norm(n):
    n = re.sub(r"\s+", " ", n).strip()
    return n
os.makedirs("data/headshots", exist_ok=True)
best = {}
for y in range(2011, 2027):
    season = f"{y}-{str(y+1)[2:]}"
    f = os.path.join(RAW, f"roster{season}.html")
    if not os.path.exists(f): continue
    s = BeautifulSoup(open(f, encoding="utf-8").read(), "lxml")
    if season not in s.title.get_text(): continue
    for li in s.select("li.sidearm-roster-player"):
        a = li.select_one(".sidearm-roster-player-name a[href]")
        img = li.select_one(".sidearm-roster-player-image img")
        src = img and (img.get("data-src") or img.get("src"))
        if not a or not src or "placeholder" in src.lower(): continue
        url = "https://pioneers.grinnell.edu" + a["href"]
        # image host redirects to a CDN; Sidearm's download service proxies the original file
        best[url] = ("https://pioneers.grinnell.edu/services/download_file.ashx?file_location="
                     "https://dxbhsrqyrr690.cloudfront.net/sidearm.nextgen.sites/grinnell.sidearmsports.com"
                     + src.split("?")[0])
n = 0
for p in players:
    u = p["bio"].get("url")
    # bio url points at the latest roster season; fall back to any season match by slug
    src = best.get(u)
    if not src:
        slug = u.split("/roster/")[1].split("/")[0] if u else None
        cands = [v for k, v in best.items() if slug and f"/roster/{slug}/" in k]
        src = cands[-1] if cands else None
    if not src: continue
    out = f"data/headshots/{p['id']}.jpg"
    if not os.path.exists(out):
        subprocess.run(["curl", "-sL", "-o", out, src], check=False)
    if os.path.exists(out) and os.path.getsize(out) > 2000:
        try:
            from PIL import Image, ImageOps
            im = Image.open(out).convert("RGB")
            im = ImageOps.fit(im, (240, 300), centering=(0.5, 0.25))
            im.save(out, "JPEG", quality=78, optimize=True, progressive=True)
            n += 1
        except Exception as e:
            print("bad image", p["name"], e); os.remove(out)
    elif os.path.exists(out):
        os.remove(out)
print(n, "headshots")

# flag players that have a headshot so the app doesn't request missing files
for p in players:
    p["photo"] = os.path.exists(f"data/headshots/{p['id']}.jpg")
json.dump(players, open("data/players.json", "w"), separators=(",", ":"))
