#!/bin/bash
# Builds jni/psxlink.c into out/lib/arm64-v8a/libkoudelkalink.so, and copies in the core if core/ has a newer build.
# From 0.49 RetroAchievements (softcore) is in it too: jni/ra.c, jni/rajni.c and rcheevos 12.3.0 (jni/rcheevos, MIT), with
# rcheevos' own build switches (Dual Playbook 13). No disc hashing in C: the menu page works the hash out (menu/rahash.js).
# From 0.14 jni/crashlog.c too (Dual Playbook 15); -fno-omit-frame-pointer gives a crash report its call chain. From 0.19 jni/cardsig.c.
set -e
ROOT="${ROOT:-$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)}"
cd "$ROOT/app"
J=/usr/lib/jvm/java-17-openjdk-amd64/include
CORE="$ROOT/core/pcsx_rearmed_libretro_android.so"
if [ -f "$CORE" ] && [ "$CORE" -nt out/lib/arm64-v8a/libpcsx_rearmed.so ]; then cp "$CORE" out/lib/arm64-v8a/libpcsx_rearmed.so; echo "core updated"; fi
mapfile -t RCS < <(find jni/rcheevos/src -name '*.c' | LC_ALL=C sort)
RC_DEFS="-DRC_DISABLE_LUA=1 -DRC_HASH_NO_DISC -DRC_HASH_NO_ENCRYPTED -DRC_HASH_NO_ZIP -DNDEBUG"
"$ROOT/toolchain/android-clang" -O2 -fno-omit-frame-pointer -w -shared $RC_DEFS -I$J -I$J/linux -Ijni -Ijni/rcheevos/include -Ijni/rcheevos/src \
  jni/psxlink.c jni/crashlog.c jni/cardsig.c jni/ra.c jni/rajni.c "${RCS[@]}" -o out/lib/arm64-v8a/libkoudelkalink.so \
  -Wl,-soname,libkoudelkalink.so -Lout/lib/arm64-v8a -lpcsx_rearmed -llog -lm -lc -ldl -Wl,-z,max-page-size=16384 -Wl,-z,defs
# 0.14: nothing in either library that a device with the lowest Android we install on doesn't have
python3 "$ROOT/tools/symcheck.py" "$ROOT" out/lib/arm64-v8a/libkoudelkalink.so src/com/jack/koudelka/Native.java
python3 "$ROOT/tools/symcheck.py" "$ROOT" out/lib/arm64-v8a/libpcsx_rearmed.so
echo "built out/lib/arm64-v8a/libkoudelkalink.so"
