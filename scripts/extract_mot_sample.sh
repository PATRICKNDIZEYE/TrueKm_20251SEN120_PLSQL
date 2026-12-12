#!/usr/bin/env bash
# Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm – Vehicle Inspection History and Odometer Fraud Detection System
# Reproducible raw extract of the DfT anonymised MOT dataset for TrueKm.
# Selection: every test row (2022 and 2023 result files) whose vehicle_id % MOD == REM.
# Rows are copied byte-for-byte (no edits); header kept once. Then every test-item (RfR)
# row whose test_id is among the selected tests. Streams with curl|funzip; nothing big is saved.
# Usage: scripts/extract_mot_sample.sh [MOD] [REM]   (default 20000 7)
set -euo pipefail
MOD=${1:-20000}; REM=${2:-7}
B=https://data.dft.gov.uk/anonymised-mot-test
OUT=data/raw; mkdir -p "$OUT/lookup"
R="$OUT/mot_test_result_sample.txt"; I="$OUT/mot_test_item_sample.txt"
: > "$R.tmp"
for y in 2022 2023; do
  curl -sf "$B/test_data/dft_test_result_$y.zip" | funzip | \
    awk -F'|' -v m="$MOD" -v r="$REM" -v y="$y" 'NR==1{ if(y=="2022") print; next } ($2+0)%m==r' >> "$R.tmp"
done
mv "$R.tmp" "$R"
cut -d'|' -f1 "$R" | tail -n +2 | sort -u > /tmp/mot_sel_test_ids.txt
: > "$I.tmp"
for y in 2022 2023; do
  curl -sf "$B/test_data/dft_test_item_$y.zip" | funzip | \
    awk -F'|' -v y="$y" 'FNR==NR{s[$1]=1; next} FNR==1{ if(y=="2022") print; next } ($1 in s)' /tmp/mot_sel_test_ids.txt - >> "$I.tmp"
done
mv "$I.tmp" "$I"
# lookup tables, extracted unchanged
curl -sf "$B/lookup.zip" -o /tmp/mot_lookup.zip && unzip -oq /tmp/mot_lookup.zip -d "$OUT/lookup" && rm /tmp/mot_lookup.zip
wc -l "$R" "$I"
