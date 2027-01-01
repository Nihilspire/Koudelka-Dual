#!/bin/bash
# The public copy for GitHub (Nihilspire/Koudelka-Dual), from a version's source zip:
#   bash tools/make_public_tree.sh 0.15 [out-dir]        (default ~/kd-publish/copy)
# Then <out-dir>.zip is the release's "Koudelka.Dual.<V>.source.zip" (the same files, under koudelka-dual/).
# It empties out-dir first, so it refuses a git clone (GitHub's is ~/kd-publish/tree). That one has a folder of its own, gifs/, the README's pictures: it isn't made here,
# so leave it where it is when these files go in.
# From 0.16 on the enemies' names are in the app and its source (app/assets/link/foenames.js), so a release
# needs no Koudelka-enemies.json beside it. From 0.27 on the subtitles are too (app/assets/subtitles): what is spoken in the game, written down.
# So a sentence on the page about nothing from the game coming with the app has to name them, and the page has to say that they are fan-made: both are looked for below.
#
# README.md = the players' page. README= names the file (default: "../GitHub draft/README.md"). Once a page is on GitHub, that
# one is the user's own: fetch it first and start from it. BUILDING.md = the project's.
# Left out: the project's working notes (docs/recovery*, docs/standards-audit*, docs/port-checklist.md), the script that pulls
# old builds off a device, and Claude's notes (no CLAUDE.md on GitHub, ever: Dual Playbook, rule 17). What the build scripts
# say about those is turned to BUILDING.md. No LICENSE: none is chosen for our own code yet (the core's GPL-2.0 text is in
# app/assets/licence).
# The source zip is make_source_zip.py's, which refuses keys, passwords and chat quotes; this only takes files away, adds the two pages and
# looks again: key files, discs, cards and states, built things, pictures but the icon, paths on this machine, the user's
# details. Those details aren't in here (this script is public too): ~/kd-publish/private.txt has them, one a line, never
# zipped. (After Wario Land 2's and Secret of Mana's scripts of the same name.)
set -euo pipefail
V=${1:?version, e.g. 0.15}
OUT=${2:-$HOME/kd-publish/copy}
[ ! -e "$OUT/.git" ] || { echo "$OUT is a git clone, and this empties its folder first: give it another"; exit 1; }
HERE=$(cd "$(dirname "$0")/.." && pwd); PROJ=$(dirname "$HERE")
SRCZIP=${SRCZIP:-"$PROJ/Koudelka Dual $V source.zip"}
README=${README:-"$PROJ/GitHub draft/README.md"}
PRIV="$HOME/kd-publish/private.txt"
for f in "$SRCZIP" "$README" "$HERE/BUILDING.md" "$PRIV"; do [ -f "$f" ] || { echo "missing: $f"; exit 1; }; done
for n in "Koudelka Dual $V" "Koudelka.Dual.$V.apk" "Koudelka.Dual.$V.source.zip"; do
  grep -qF -- "$n" "$README" || { echo "the README doesn't name $n"; exit 1; }
done
if grep -qF 'goes here:**' "$README"; then echo "the README still has GIF places to fill"; exit 1; fi
if unzip -l "$SRCZIP" | grep -q 'app/assets/subtitles/SC01\.srt'; then
  PAGE=$(tr '\n' ' ' < "$README")
  if grep -oiE 'nothing +from +the +game[^.]*\.' <<< "$PAGE" | grep -qvi subtitles; then echo "the README says what of the game comes with the app, and leaves out the subtitles"; exit 1; fi
  grep -qiE 'subtitles[^.]*fan-made|fan-made[^.]*subtitles' <<< "$PAGE" || { echo "the README doesn't say that the subtitles are fan-made"; exit 1; }
fi

rm -rf "$OUT" "$OUT.zip"; mkdir -p "$OUT"
T=$(mktemp -d); unzip -q "$SRCZIP" -d "$T"; cp -a "$T/koudelka-dual/." "$OUT/"; rm -rf "$T"
cd "$OUT"
rm -f docs/recovery*.md docs/standards-audit*.md docs/port-checklist.md tools/pull_from_device.ps1
find . \( -iname 'claude*.md' -o -iname '.claude' \) -prune -print -exec rm -rf {} + | sed 's/^/left out: /'
cp "$README" README.md; cp "$HERE/BUILDING.md" BUILDING.md

# what the build scripts say about the notes left out. Each text must be there, so that a changed script is noticed
turn() { grep -qF -- "$2" "$1" || { echo "not found in $1: $2"; exit 1; }; python3 - "$@" <<'E'
import sys
p, a, b = sys.argv[1:4]; s = open(p, encoding='utf-8', newline='').read(); open(p, 'w', encoding='utf-8', newline='').write(s.replace(a, b))
E
}
turn app/build.sh " (2026-10-22, recovered 2026-12-08: docs/recovery-2026-12-08.md)" ""
turn app/build.sh "Never make a new key here: an APK signed with another key" "To build a copy of your own, make a key as BUILDING.md says. An APK signed with it"
turn app/build.sh "(Koudelka Dual's key: see docs/recovery-2026-12-08.md)" "(a key of your own: see BUILDING.md)"
turn tools/build_wsl.sh 'echo "missing app/signing/koudelka.jks"' 'echo "missing app/signing/koudelka.jks (a key of your own: see BUILDING.md)"'
turn setup.sh ', see CLAUDE.md, \"Test material\"' ''
turn app/README.txt " (docs/standards-audit-2026-12-16.md)" ""
# RAM-MAP.md: the tables of the user's own cards and saves come out, what a save's first sector holds stays
python3 - RAM-MAP.md <<'E'
import re, sys
p = sys.argv[1]; s = open(p, encoding='utf-8', newline='').read()
m = re.search(r"^## Memory cards \(the user's, for testing\)\n.*?(^\*\*A save's first sector\*\*.*?\n\n).*?(?=^## )", s, re.S | re.M)
if not m: sys.exit("RAM-MAP.md: the part about the user's memory cards isn't as it was: look at it again")
open(p, 'w', encoding='utf-8', newline='').write(s[:m.start()] + '## Memory cards\n\n' + m[1] + s[m.end():])
E

# Windows' folders make every file runnable: only the scripts are
find . -type f -exec chmod 644 {} +
find . -type f -size -200k -print0 | while IFS= read -r -d '' f; do [ "$(head -c 2 "$f" | tr -d '\0')" != '#!' ] || chmod 755 "$f"; done
find . -type d -exec chmod 755 {} +

refuse() { [ -z "$2" ] || { echo "refusing, $1:"; echo "$2"; rm -f "$OUT.zip"; exit 1; }; }
refuse "these shouldn't be public" "$(find . -type f \( -iname '*.keystore*' -o -iname '*.jks*' -o -iname '*.p12' -o -iname '*.pfx' \
  -o -iname '*.pass' -o -iname '*.keypass' -o -iname '*.chd' -o -iname '*.cue' -o -iname '*.bin' -o -iname '*.iso' -o -iname '*.img' \
  -o -iname '*.pbp' -o -iname '*.gme' -o -iname '*.mcd' -o -iname '*.mcr' -o -iname '*.srm' -o -iname '*.sav' -o -iname '*.st' \
  -o -iname '*.state*' -o -iname '*.hex' -o -iname '*.wav' -o -iname '*.pcm' -o -iname '*.apk' -o -iname '*.idsig' -o -iname '*.dex' \
  -o -iname '*.zip' -o -iname '*.gif' -o -iname '*.mp4' -o -iname '*.jpg' -o -iname '*.webp' -o -iname '*enemies*' \))"
refuse "built things other than the core and the stub Android libraries" "$(find . -type f \( -name '*.so' -o -name '*.a' -o -name '*.o' \) \
  ! -path './app/out/lib/arm64-v8a/libpcsx_rearmed.so' ! -path './toolchain/sysroot/usr/lib/*')"
refuse "pictures other than the icon (game art?)" "$(find . -type f -iname '*.png' ! -path './app/res/drawable/icon.png')"
refuse "files over 4 MB" "$(find . -type f -size +4M)"
refuse "paths on this machine" "$(grep -rIil --exclude=make_public_tree.sh -e 'C:\\Users' -e 'C:\\\\Users' -e 'C:/Users' -e '/mnt/c/Users' -e '/home/nihilspire' . || true)"
refuse "the private file's details" "$(grep -v '^$' "$PRIV" | grep -railF -f - . || true)"

P=$(mktemp -d); ln -s "$OUT" "$P/koudelka-dual"
(cd "$P" && zip -qr -X "$OUT.zip" koudelka-dual/ -x 'koudelka-dual/.git/*'); rm -rf "$P"
# the finished zip once more, with the source zip's own look for keys, passwords, Claude's notes and chat quotes. It prints no password
PYTHONDONTWRITEBYTECODE=1 python3 - "$HERE/tools" "$OUT.zip" <<'E' || { rm -f "$OUT.zip"; exit 1; }
import sys
sys.path.insert(0, sys.argv[1]); import make_source_zip as m
pw = m.pass_values(); bad = m.problems(sys.argv[2], pw)
for b in bad: print('refusing:', b)
if not pw: print('refusing: no .pass file to look for')
sys.exit(1 if bad or not pw else print('no key, no Claude notes, no chat quote, nor the %d password(s) of the .pass files' % len(pw)))
E
echo "$OUT: $(find . -type f | wc -l) files; $OUT.zip $(( $(stat -c %s "$OUT.zip") / 1024 )) KB"
