#!/bin/bash
# tools/sizzle: builds LookShot (the app's SCREEN LOOK on this PC's GLES driver) into OUT:  look.sh KDROOT OUT
set -e
H="$1/tests/look"; O="$2"; HERE="$(cd "$(dirname "$0")" && pwd)"; JDK=/usr/lib/jvm/java-17-openjdk-amd64; [ -x "$JDK/bin/javac" ] || JDK=$(dirname "$(dirname "$(readlink -f "$(command -v javac)")")")
mkdir -p "$O/gen" "$O/cls"; python3 "$H/make_gles.py" "$O/gen"; sed -i 's/Java_com_jack_fusiondual_Shot_open/Java_com_jack_koudelka_LookTest_open/' "$O/gen/bridge.c"
gcc -O1 -w -shared -fPIC -I"$JDK/include" -I"$JDK/include/linux" -o "$O/libgles.so" "$O/gen/bridge.c" -lGLESv2 -lEGL
"$JDK/bin/javac" -nowarn -encoding UTF-8 -d "$O/cls" "$O/gen/android/opengl/GLES20.java" "$H/LookTest.java" "$1/app/src/com/jack/koudelka/ScreenLook.java" "$HERE/LookShot.java"
echo built
