#!/usr/bin/env bash
# Download raw source pages from pioneers.grinnell.edu into RAW_DIR, then rebuild data/.
# Usage: scripts/fetch.sh RAW_DIR
set -euo pipefail
RAW=${1:?usage: scripts/fetch.sh RAW_DIR}
mkdir -p "$RAW/old"
SITE=https://pioneers.grinnell.edu
# Sidearm's download service proxies files that otherwise redirect to a CDN host
PROXY="$SITE/services/download_file.ashx?file_location="
CDN=https://dxbhsrqyrr690.cloudfront.net/sidearm.nextgen.sites/grinnell.sidearmsports.com

for y in $(seq 2011 2026); do
  s="$y-$(printf %02d $(( (y + 1) % 100 )))"
  curl -sfL -o "$RAW/stats$s.html"  "$SITE/sports/mens-basketball/stats/$s"  || true
  curl -sfL -o "$RAW/roster$s.html" "$SITE/sports/mens-basketball/roster/$s" || true
done
curl -sfL -o "$RAW/sched2025-26.html" "$SITE/sports/mens-basketball/schedule/2025-26"
curl -sfL -o "$RAW/sched2026-27.html" "$SITE/sports/mens-basketball/schedule/2026-27"

# 2003-04 .. 2010-11: legacy StatCrew season box scores
for c in 0304 0405 0506 0607 0708 0809 0910 1011; do
  curl -sfL -o "$RAW/old/teamcume$c.htm" "${PROXY}https://grinnell_ftp.sidearmsports.com/custompages/mbball/$c/teamcume.htm"
done

# 1947-48 .. 2002-03: season summary PDFs linked from the season-by-season stats page
curl -sfL -o "$RAW/sbs.html" "$SITE/sports/2012/4/14/MBB_0414121814.aspx"
grep -oE '/documents/[0-9/]+/+MBB[0-9_]+\.pdf' "$RAW/sbs.html" | sed -E 's#/+#/#g' | sort -u | while read -r p; do
  f="$RAW/old/$(basename "$p")"
  [ -s "$f" ] || curl -sfL -o "$f" "${PROXY}${CDN}${p}"
  pdftotext -layout "$f" "${f%.pdf}.txt"
done

python3 scripts/build_data.py "$RAW" data
python3 scripts/fetch_headshots.py "$RAW"
python3 scripts/build_snapshot.py "$RAW"
echo "Rebuilt data/. Re-run scripts/merge_outcomes.py with research files to refresh data/outcomes.json."
