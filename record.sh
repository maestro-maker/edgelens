#!/usr/bin/env bash
# Read-only live recorder: one scan per minute into data/live/scan_YYYYMMDD.jsonl. Stop: touch data/live/STOP (or kill the PID in data/live/recorder.pid).
cd "$(dirname "$0")"; mkdir -p data/live; echo $$ > data/live/recorder.pid
UNTIL=${1:-$(date -d "2026-12-08 12:00" +%s)}
while [ ! -f data/live/STOP ] && [ "$(date +%s)" -lt "$UNTIL" ]; do
  timeout 90 python3 -m edgelens scan --record > /dev/null 2>> data/live/recorder.err
  sleep 60
done
