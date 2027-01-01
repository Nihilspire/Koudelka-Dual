#!/bin/bash
# BORDER: BLOODSTAINED ROOM on the PC, with the app's own class and made-up rooms: bash tests/border/run.sh
# To look at it: bash tests/border/run.sh sheet ROOM OUT.png 1920x1080 [PICTURE] (Sheet.java says what each is; the game's pictures stay out of this folder)
J="${JAVA_HOME:-/usr/lib/jvm/java-17-openjdk-amd64}/bin"; D="$(dirname "$(readlink -f "$0")")"; S="$D/../../app/src/com/jack/koudelka"
out=$(mktemp -d); trap 'rm -rf "$out"' EXIT
"$J/javac" -nowarn -Xlint:-options --release 8 -encoding UTF-8 -d "$out" "$S/RoomBorder.java" "$D/Sheet.java" "$D/BorderTest.java" || exit 1
if [ "$1" = sheet ]; then shift; "$J/java" -Djava.awt.headless=true -cp "$out" com.jack.koudelka.Sheet "$@"; else "$J/java" -cp "$out" com.jack.koudelka.BorderTest; fi
