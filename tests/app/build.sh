#!/bin/bash
# tests/app (0.14): builds what runs the real app on the PC, into ~/.cache/kd-app (KD_APPDIR for another):
#   sdk.jar       the SDK's android.jar with bodies that call the phone (sdk/Rewrite.java)
#   phone/        the phone (fake/), org.json
#   app/          the app's own Java, compiled as the APK build compiles it
#   lib/          libkoudelkalink.so from app/jni for this PC, and the test core
# From the build copy: bash tests/app/build.sh   (KD_SRC=folder: another version's app/ folder, for comparing)
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"
APP="${KD_SRC:-$ROOT/app}"; O="${KD_APPDIR:-$HOME/.cache/kd-app}"
J=/usr/lib/jvm/java-17-openjdk-amd64; SDK="${KD_ANDROID_JAR:-/usr/lib/android-sdk/platforms/android-23/android.jar}"
X=(--add-exports java.base/jdk.internal.org.objectweb.asm=ALL-UNNAMED --add-exports java.base/jdk.internal.org.objectweb.asm.tree=ALL-UNNAMED)
mkdir -p "$O/lib"
if [ ! -s "$O/sdk.jar" ] || [ "$HERE/sdk/Rewrite.java" -nt "$O/sdk.jar" ]; then
  mkdir -p "$O/sdk"; "$J/bin/javac" -nowarn "${X[@]}" -d "$O/sdk" "$HERE/sdk/Rewrite.java"
  "$J/bin/java" "${X[@]}" -cp "$O/sdk" Rewrite "$SDK" "$O/sdk.jar"
fi
rm -rf "$O/phone" "$O/app"; mkdir -p "$O/phone" "$O/app"
"$J/bin/javac" -nowarn -Xlint:-options --release 17 -encoding UTF-8 -cp "$O/sdk.jar" -d "$O/phone" $(find "$HERE/org" "$HERE/fake" -name '*.java') &
A=$!
"$J/bin/javac" -nowarn -Xlint:-options --release 8 -encoding UTF-8 -cp "$SDK" -d "$O/app" "$APP"/src/com/jack/koudelka/*.java &
B=$!
C=
# (24 Dec 2026) the test core whenever it differs. It used to be copied only when app/jni had changed, so a new core was never tested here.
cmp -s "$ROOT/work/host/libpcsx_rearmed.so" "$O/lib/libpcsx_rearmed.so" || { cp "$ROOT/work/host/libpcsx_rearmed.so" "$O/lib/"; echo "core updated"; }
if [ ! -s "$O/lib/libkoudelkalink.so" ] || [ -n "$(find "$APP/jni" "$HERE/glue.c" -newer "$O/lib/libkoudelkalink.so" -name '*.[ch]' | head -1)" ]; then
  RC="$APP/jni/rcheevos"; mapfile -t RCS < <(find "$RC/src" -name '*.c' | LC_ALL=C sort)
  CS=(); [ ! -f "$APP/jni/cardsig.c" ] || CS=("$APP/jni/cardsig.c")     # from 0.19: the real signal reaches the app here as well
  gcc -shared -fPIC -O1 -w -D_GNU_SOURCE -DRC_DISABLE_LUA=1 -DRC_HASH_NO_DISC -DRC_HASH_NO_ENCRYPTED -DRC_HASH_NO_ZIP -DNDEBUG -I"$J/include" -I"$J/include/linux" -I"$APP/jni" -I"$RC/include" -I"$RC/src" \
    -o "$O/lib/libkoudelkalink.so" "$APP/jni/ra.c" "$APP/jni/rajni.c" "${CS[@]}" "$HERE/glue.c" "${RCS[@]}" -L"$O/lib" -lpcsx_rearmed -Wl,-rpath,'$ORIGIN' -lpthread -lm &
  C=$!
fi
wait $A; wait $B; [ -z "$C" ] || wait $C
echo "built: $O"