#!/bin/bash
# tools/sizzle: makes the studio, a private copy of one version of the app with a phone that can be filmed. Nothing of the project's is changed.
#   bash setup.sh "/path/to/Koudelka Dual X.Y source.zip"          (or an unpacked koudelka-dual folder; not needed once KDROOT is there)
# KDROOT      where the copy goes          (~/.cache/koudelka-dual-sizzle; another folder for another version)
# KD_APPDIR   where the rig is built       (~/.cache/kd-sizzle-app)
# KD_SHOOT    states, takes, clips         (~/kd-sizzle)
# KD_THIRD    a third_party folder with pcsx_rearmed at c881679 (the one ~/.cache/koudelka-dual-build links to)
# KD_KIT      the pictures the launcher made from the player's own disc (~/.cache/kd-app/kit, which tests/app's group "kit" makes)
# KD_NAMES    the player's own list of the enemies' names, if there is one (Koudelka-enemies.json beside koudelka-dual); 0.16 and later have the names without it
set -e
HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
export KDROOT="${KDROOT:-$HOME/.cache/koudelka-dual-sizzle}" KD_APPDIR="${KD_APPDIR:-$HOME/.cache/kd-sizzle-app}" KD_SHOOT="${KD_SHOOT:-$HOME/kd-sizzle}"
R="$KDROOT"; A="$KD_APPDIR"; K="${KD_KIT:-$HOME/.cache/kd-app/kit}"; T="${KD_THIRD:-$(readlink -f "$HOME/.cache/koudelka-dual-build/third_party")}"
if [ ! -d "$R" ]; then
  [ -n "$1" ] || { echo "which version? give its source zip"; exit 1; }
  mkdir -p "$R.new"
  if [ -d "$1" ]; then cp -r "$1/." "$R.new/"; else python3 -I -c 'import sys,zipfile; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])' "$1" "$R.new"; mv "$R.new/koudelka-dual" "$R.new.in"; rmdir "$R.new"; mv "$R.new.in" "$R.new"; fi
  mv "$R.new" "$R"
fi
[ -e "$R/third_party" ] || ln -s "$T" "$R/third_party"
if [ ! -f "$R/work/host/libpcsx_rearmed.so" ]; then echo "the core, about a minute"; sed 's/-ge 8 \]/-ge 4 ]/' "$R/tests/build_host.sh" > "$R/build_host4.sh"; ROOT="$R" nice -n 10 bash "$R/build_host4.sh"; rm "$R/build_host4.sh"; fi
[ -f "$R/work/host/drive" ] || ROOT="$R" nice -n 10 bash "$R/tests/build_drivers.sh"
python3 -I "$HERE/patch_rig.py" "$R/tests/app"
[ -f "$A/built" ] || { nice -n 10 bash "$R/tests/app/build.sh"; touch "$A/built"; }
[ -d "$A/kit" ] || cp -r "$K" "$A/kit"
mkdir -p "$KD_SHOOT"; N="${KD_NAMES:-$HERE/../../../Koudelka-enemies.json}"
[ -f "$KD_SHOOT/Koudelka-enemies.json" ] || [ ! -f "$N" ] || cp "$N" "$KD_SHOOT/Koudelka-enemies.json"
[ -f "$KD_SHOOT/doors.json" ] || node "$HERE/doors.js" "$KD_SHOOT/doors.json"
[ -d "$KD_SHOOT/nokit" ] || python3 "$HERE/kits.py"
[ -d "$KD_SHOOT/look/cls" ] || bash "$HERE/look.sh" "$R" "$KD_SHOOT/look"
echo "the studio is ready: $R, $A, $KD_SHOOT"
