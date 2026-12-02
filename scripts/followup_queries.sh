#!/bin/bash
# Capstone follow-up queries: exclusion counts and January-September comparison.
# Run in Terminal:   bash ~/Desktop/followup_queries.sh
# Takes a few minutes. Results go to ~/Desktop/ems_followup/

OUT=~/Desktop/ems_followup
mkdir -p "$OUT"
URL="https://data.cityofnewyork.us/resource/76xm-jjuj.csv"

for y in 2022 2023 2024 2025 2026; do
  ny=$((y+1))
  BASE="incident_datetime >= '$y-01-01T00:00:00' AND incident_datetime < '$ny-01-01T00:00:00' AND initial_severity_level_code IN ('1','2','3')"

  # 1. All severity 1-3 calls (before the validity filter)
  curl -s -G -m 300 "$URL" --data-urlencode "\$query=SELECT count(*) AS calls WHERE $BASE" -o "$OUT/all_sev13_$y.csv"

  # 2. Of those, calls with a valid response time
  curl -s -G -m 300 "$URL" --data-urlencode "\$query=SELECT count(*) AS calls WHERE $BASE AND valid_incident_rspns_time_indc = 'Y'" -o "$OUT/valid_$y.csv"

  # 3. Valid calls with no ZIP code
  curl -s -G -m 300 "$URL" --data-urlencode "\$query=SELECT count(*) AS calls WHERE $BASE AND valid_incident_rspns_time_indc = 'Y' AND zipcode IS NULL" -o "$OUT/nozip_$y.csv"

  # 4. January-September only, by borough: calls, average dispatch and travel seconds
  curl -s -G -m 300 "$URL" --data-urlencode "\$query=SELECT borough, count(*) AS calls, avg(dispatch_response_seconds_qy) AS dispatch_sec, avg(incident_travel_tm_seconds_qy) AS travel_sec WHERE $BASE AND valid_incident_rspns_time_indc = 'Y' AND date_extract_m(incident_datetime) <= 9 GROUP BY borough" -o "$OUT/jan_sep_$y.csv"

  echo "$y done"
done

echo ""
echo "Check: every file should be a few lines of numbers, not an error message."
ls -l "$OUT"
