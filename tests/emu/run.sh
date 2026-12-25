#!/bin/bash
# tests/emu (0.14): the app's own Emu.java, the frame loop, on the PC's JVM with stand-ins for Android's sound output and the core.
#   bash tests/emu/run.sh
# Pacing and sound over ten simulated minutes at six refresh rates; fast forward, REWIND, pause; NO SLOWDOWN's clock; the memory card's autosave;
# work run between frames; a sound output Android refuses. Compiled as the APK build compiles (javac --release 8).
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
APP="$HERE/../../app/src/com/jack/koudelka"
JDK=/usr/lib/jvm/java-17-openjdk-amd64/bin; [ -x "$JDK/javac" ] || JDK=$(dirname "$(readlink -f "$(command -v javac)")")
O=$(mktemp -d); trap 'rm -rf "$O"' EXIT
"$JDK/javac" --release 8 -nowarn -Xlint:-options -encoding UTF-8 -d "$O" "$APP/Emu.java" $(find "$HERE" -name '*.java')
"$JDK/java" -cp "$O" com.jack.koudelka.EmuTest
