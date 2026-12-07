#!/bin/zsh
# Hourly: merge+clean harvested contacts, rebuild the send queue, send up to the daily cap (outreach.py enforces
# the cap via sent_log.csv, skips anyone already sent, suppressed, or whose practice has replied). Runs 14 days.
cd ~/dev/atlas-authority-site/_ops/outreach
for i in $(seq 1 336); do
  if ! pgrep -f "outreach.py run" >/dev/null; then
    python3 harvest/clean.py >> autopilot.log 2>&1
    python3 leads.py >> autopilot.log 2>&1
    python3 build_queue.py >> autopilot.log 2>&1
    date >> autopilot.log
    python3 outreach.py run queue.csv --limit ${ATLAS_DAILY_CAP:-1000} --live --from-alias >> autopilot.log 2>&1
  fi
  sleep 3600
done
