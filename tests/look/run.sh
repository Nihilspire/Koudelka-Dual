#!/bin/bash
# tests/look (0.14): SCREEN LOOK's game side, the app's own ScreenLook.java, on this PC's GLES driver (Mesa, no window).
#   bash tests/look/run.sh          made-up pictures, then the game's own frames if the driver is built (frames.py)
#   bash tests/look/run.sh made     the made-up pictures only (KD_SHOTS=folder: corners of them as PNGs, to look at)
# The game's frames go into a folder that is deleted at the end; only their light is printed. Needs gcc, a JDK, libgles-dev, libegl-dev.
# make_gles.py is Symphony of the Night Dual's (tests/fx), which is Fusion Dual's: Android's GLES20 class over the desktop's driver.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
APP="$HERE/../../app/src/com/jack/koudelka"
JDK=/usr/lib/jvm/java-17-openjdk-amd64; [ -x "$JDK/bin/javac" ] || JDK=$(dirname "$(dirname "$(readlink -f "$(command -v javac)")")")
O=$(mktemp -d); trap 'rm -rf "$O"' EXIT
mkdir -p "$O/gen" "$O/cls" "$O/frames"
python3 "$HERE/make_gles.py" "$O/gen"
sed -i 's/Java_com_jack_fusiondual_Shot_open/Java_com_jack_koudelka_LookTest_open/' "$O/gen/bridge.c"
gcc -O1 -w -shared -fPIC -I"$JDK/include" -I"$JDK/include/linux" -o "$O/libgles.so" "$O/gen/bridge.c" -lGLESv2 -lEGL
"$JDK/bin/javac" -nowarn -encoding UTF-8 -d "$O/cls" "$O/gen/android/opengl/GLES20.java" "$HERE/LookTest.java" "$APP/ScreenLook.java"
[ "$1" = made ] || python3 "$HERE/frames.py" "$O/frames"
"$JDK/bin/java" -Xmx700m -Dgles.lib="$O/libgles.so" -cp "$O/cls" com.jack.koudelka.LookTest "$O/frames" $KD_SHOTS 2> >(grep -v -e JAVA_TOOL -e libEGL -e MESA -e '^$' >&2)
