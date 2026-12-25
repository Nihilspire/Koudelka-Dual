#!/bin/bash
# old.sh ZIP...: older versions' real app in the rig, for app_test.py's "old" and "oldkit" groups. Each "Koudelka Dual X.Y source.zip" is
# unpacked into $KD_OLD (~/.cache/kd-old) as X.Y/koudelka-dual, and its app/ built beside it as X.Y/rig with this folder's rig.
set -e
H=$(cd "$(dirname "$0")" && pwd); O=${KD_OLD:-$HOME/.cache/kd-old}
for z in "$@"; do
  v=$(basename "$z" | sed -n 's/^Koudelka Dual \([0-9.]*\) source\.zip$/\1/p'); [ -n "$v" ] || { echo "not a source zip of this app: $z"; exit 1; }
  rm -rf "${O:?}/$v"; mkdir -p "$O/$v"; (cd "$O/$v" && python3 -I -m zipfile -e "$z" .)
  KD_SRC="$O/$v/koudelka-dual/app" KD_APPDIR="$O/$v/rig" bash "$H/build.sh" > "$O/$v/build.txt" 2>&1 || { tail -20 "$O/$v/build.txt"; exit 1; }
  echo "$v: $O/$v/rig"
done