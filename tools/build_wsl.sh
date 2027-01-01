#!/bin/bash
# Builds Koudelka Dual in WSL from a copy whose path has no spaces (the project's has, and the build scripts break on them):
# ~/.cache/koudelka-dual-build. third_party/ (pcsx_rearmed c881679, bionic 731631f) is this folder's own if setup.sh made
# one, else Xenogears Dual's (the same commits), else KOUDELKA_THIRD_PARTY. The key is never copied: the copy's app/signing
# is a link back to this folder's, and app/build.sh reads the password from its .pass file.
# Run from Windows:  wsl -e bash tools/build_wsl.sh   (in the project folder)
# Output: "<project folder>/../Koudelka Dual X.Y.apk" (X.Y from AndroidManifest.xml's versionName).
#   --jni-only  build the native library and stop (a quick compile check)
#   --java-only skip the native build (uses the last one in the copy)
set -euo pipefail
SRC="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
OUTDIR="$(cd "$SRC/.." && pwd)"
B="$HOME/.cache/koudelka-dual-build"
TP="${KOUDELKA_THIRD_PARTY:-}"
if [ -z "$TP" ]; then
  if [ -d "$SRC/third_party/pcsx_rearmed" ]; then TP="$SRC/third_party"
  else TP="$(cd "$OUTDIR/.." && pwd)/Xenogears/xenogears-dual/third_party"; fi
fi
[ -d "$TP/pcsx_rearmed" ] || { echo "no third_party/pcsx_rearmed (run setup.sh, or set KOUDELKA_THIRD_PARTY)"; exit 1; }
[ -f "$SRC/app/signing/koudelka.jks" ] || { echo "missing app/signing/koudelka.jks (a key of your own: see BUILDING.md)"; exit 1; }
# Subtitles are mended by ear in a folder of their own beside this one (tools/subs/README.md): what differs there from the app's stops the build.
SUB="$OUTDIR/Subtitles/subtitles"
if [ -d "$SUB" ]; then
  d=$(for f in "$SUB"/*.srt; do cmp -s "$f" "$SRC/app/assets/subtitles/${f##*/}" || printf '%s ' "${f##*/}"; done)
  [ -z "$d" ] || { echo "not the same in $SUB and in app/assets/subtitles: $d(copy them there, then build again)"; exit 1; }
fi

mkdir -p "$B"
rsync -a --delete --exclude /third_party --exclude /app/signing --exclude /work --exclude '*.apk' \
  --exclude /app/gen --exclude /app/obj --exclude /app/dex --exclude '/app/out/lib/arm64-v8a/libkoudelkalink.so' "$SRC/" "$B/"
ln -sfn "$TP" "$B/third_party"
ln -sfn "$SRC/app/signing" "$B/app/signing"
find "$B" -name '*.sh' -exec sed -i 's/\r$//' {} +   # in case an editor gave a script Windows line ends

case "${1:-}" in
  --java-only) ;;
  *) ROOT="$B" bash "$B/app/build_jni.sh" ;;
esac
[ "${1:-}" = "--jni-only" ] && exit 0
bash "$B/app/build.sh"
VER=$(grep -o 'versionName="[^"]*"' "$B/app/AndroidManifest.xml" | cut -d'"' -f2)
cp "$B/app/Koudelka Dual $VER.apk" "$OUTDIR/"
rm -f "$B/app/Koudelka Dual $VER.apk" "$B/app/Koudelka Dual $VER.apk.idsig"
aapt dump badging "$OUTDIR/Koudelka Dual $VER.apk" | grep -E "^package|^application-label:"
ls -l "$OUTDIR/Koudelka Dual $VER.apk"
