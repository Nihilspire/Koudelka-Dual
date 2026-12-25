#!/bin/bash
# tools/sizzle: everything, four things at a time, some ten minutes for the lot. One step at a time: bash all.sh setup | states | takes | clips | check
#   bash all.sh all "/path/to/Koudelka Dual X.Y source.zip" ["FOLDER for the finished GIFs"]
# Each part writes its own log in KD_SHOOT/log; a part that fails stops the rest.
set -e
HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
export KDROOT="${KDROOT:-$HOME/.cache/koudelka-dual-sizzle}" KD_APPDIR="${KD_APPDIR:-$HOME/.cache/kd-sizzle-app}" KD_SHOOT="${KD_SHOOT:-$HOME/kd-sizzle}" LC_ALL=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 HERE
mkdir -p "$KD_SHOOT/log"
side() {                                                                       # side SCRIPT PART...: the parts side by side
  local s="$1"; shift
  printf '%s\n' "$@" | S="$s" xargs -P 4 -I{} bash -c 'l="$KD_SHOOT/log/$S-$1.log"; nice -n 10 python3 "$HERE/$S.py" "$1" > "$l" 2>&1 && ! grep -q "NOTHING CAME" "$l" || { echo "$S $1 FAILED:"; tail -n 5 "$l"; exit 255; }; tail -n 1 "$l" | cut -c1-240' _ {}
}
steps="$1"; [ "$steps" = all ] && steps="setup states takes clips check"
for s in $steps; do
  t=$SECONDS
  case "$s" in
    setup)  bash "$HERE/setup.sh" "$2";;
    states) side states base; side states credits fight red nave wash bag tunnel bridge hall outer phone lab music wall;;
    takes)  side takes slots map fight rewind; side takes tour ending credits coming around party items next one launch night lives far cards diary spoils level saves fast buttons;;
    clips)  side clips ending credits map fight look rewind party items next launch one night coming lives around spoils level cards diary far saves fast tour buttons
            side clips reel:0 reel:1 reel:2 reel:3 reel:4 reel:5 reel:6 reel:7 reel:8; side clips join; [ -z "$3" ] || python3 "$HERE/clips.py" deliver "$3";;
    check)  python3 "$HERE/check.py" "${3:-$KD_SHOOT/clips}";;
    *) echo "setup, states, takes, clips, check or all"; exit 1;;
  esac
  echo "== $s: $((SECONDS - t)) s"
done
