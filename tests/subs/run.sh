#!/bin/bash
# The subtitles on the PC: bash tests/subs/run.sh
# SubsTest: app/src/.../Subs.java, plain Java (0.26; the app's own files behind the player's: 0.27). OwnTest: the app's own files, app/assets/subtitles (0.27).
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
APP="$HERE/../../app"
O=$(mktemp -d); trap 'rm -rf "$O"' EXIT
javac -encoding UTF-8 -d "$O" "$APP/src/com/jack/koudelka/Subs.java" "$HERE/SubsTest.java" "$HERE/OwnTest.java"
java -cp "$O" com.jack.koudelka.SubsTest
java -Djava.awt.headless=true -cp "$O" com.jack.koudelka.OwnTest "$APP/assets/subtitles"
