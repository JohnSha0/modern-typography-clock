#!/usr/bin/env bash
app_dir="$(cd -- "$(dirname -- "$0")" && pwd)"
log="$app_dir/clock.log"
delay=3
while true; do
  if [[ -f "$log" && $(stat -c %s "$log") -gt 1048576 ]]; then
    mv -f -- "$log" "$log.previous"
  fi
  printf '%s Starting clock\n' "$(date -Is)" >> "$log"
  /usr/bin/python3 -u "$app_dir/clock.py" >> "$log" 2>&1
  status=$?
  printf '%s Clock exited with status %s\n' "$(date -Is)" "$status" >> "$log"
  # A clean stop or an existing instance needs no restart.
  if [[ $status -eq 0 || $status -eq 75 ]]; then
    exit "$status"
  fi
  sleep "$delay"
  if (( delay < 30 )); then
    delay=$((delay * 2))
    (( delay > 30 )) && delay=30
  fi
done
