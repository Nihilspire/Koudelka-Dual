#!/bin/bash
# tests/save (0.14, Dual Playbook 16): IMPORT SAVE / EXPORT SAVE's CardFile.java (the app's own file) on the PC's JVM.
#   bash tests/save/run.sh [folder of real cards]      (default ~/koudelka-work/saves; only read, never written)
# Compiled as the APK build compiles (javac --release 8).
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
APP="$HERE/../../app/src/com/jack/koudelka"
REAL="${1:-${KOUDELKA_WORK:-$HOME/koudelka-work}/saves}"
JDK=/usr/lib/jvm/java-17-openjdk-amd64/bin; [ -x "$JDK/javac" ] || JDK=$(dirname "$(readlink -f "$(command -v javac)")")
O=$(mktemp -d); trap 'rm -rf "$O"' EXIT
mkdir -p "$O/java"
"$JDK/javac" --release 8 -nowarn -Xlint:-options -encoding UTF-8 -d "$O/java" "$APP/CardFile.java" "$HERE/CardFileTest.java"
"$JDK/java" -cp "$O/java" com.jack.koudelka.CardFileTest "$O/files" "$REAL"
