#!/usr/bin/env bash
# Copies the app's API log (api_log.txt, written on every non-prod flavor)
# from a running device into logs/api_log.txt in this project.
#
#   fship api-log [dev|qa|uat] [android|ios] [--clear]
# App id base defaults to com.brownsgroup.leads; override with FSHIP_APP_ID_BASE.
#
# android: a debug build on a device or emulator (uses adb run-as).
# ios:     the booted iOS simulator.
# --clear: empties the log on the device after copying it.
set -euo pipefail

flavor="${1:-dev}"
platform="${2:-android}"
clear="${3:-}"
app_id="${FSHIP_APP_ID_BASE:-com.brownsgroup.leads}.${flavor}"
root="$(pwd)"
out="$root/logs/api_log.txt"
mkdir -p "$root/logs"

case "$platform" in
  android)
    # exec-out hides run-as failures in the output, so check the file first.
    if ! adb shell run-as "$app_id" ls app_flutter/api_log.txt > /dev/null 2>&1; then
      echo "No api_log.txt for $app_id. Is a debug $flavor build installed," >&2
      echo "restarted with this code, and has it made an API call?" >&2
      exit 1
    fi
    adb exec-out run-as "$app_id" cat app_flutter/api_log.txt > "$out"
    if [[ "$clear" == "--clear" ]]; then
      adb shell run-as "$app_id" sh -c "': > app_flutter/api_log.txt'"
    fi
    ;;
  ios)
    data="$(xcrun simctl get_app_container booted "$app_id" data)"
    cp "$data/Documents/api_log.txt" "$out"
    if [[ "$clear" == "--clear" ]]; then
      : > "$data/Documents/api_log.txt"
    fi
    ;;
  *)
    echo "Unknown platform: $platform (use android or ios)" >&2
    exit 1
    ;;
esac

echo "Saved $(wc -l < "$out" | tr -d ' ') lines to $out"

# One file per API in logs/apis/, named after the path:
# /web/leads/get-lead-by-id -> logs/apis/web_leads_get-lead-by-id.txt
apis="$root/logs/apis"
rm -rf "$apis"
mkdir -p "$apis"
awk -v dir="$apis" '
  function flush() {
    if (entry == "" || name == "") return
    printf "%s", entry >> (dir "/" name ".txt")
    close(dir "/" name ".txt")
  }
  /^={72}$/ { flush(); entry = ""; name = ""; line = 0 }
  {
    entry = entry $0 "\n"
    line++
    if (line == 3) {
      path = $0
      sub(/\?.*/, "", path)
      sub(/^https?:\/\/[^\/]+/, "", path)
      sub(/^\/leads\/api\/v[0-9.]+/, "", path)
      sub(/^\//, "", path)
      gsub(/\//, "_", path)
      name = path
    }
  }
  END { flush() }
' "$out"
echo "Split into $(ls "$apis" | wc -l | tr -d ' ') API files in $apis"
