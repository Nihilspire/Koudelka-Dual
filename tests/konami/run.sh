#!/bin/bash
# Konami.java (0.9, the playtest codes) on the PC, with a stand-in for Android's KeyEvent (its key codes only).
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
APP="$HERE/../../app/src/com/jack/koudelka"
O="${TMPDIR:-/tmp}/konami_test"; rm -rf "$O"; mkdir -p "$O"
javac -encoding UTF-8 -d "$O" "$HERE/android/view/KeyEvent.java" "$APP/Konami.java" "$HERE/KonamiTest.java"
java -cp "$O" com.jack.koudelka.KonamiTest
