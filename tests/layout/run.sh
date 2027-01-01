#!/bin/bash
# SCREEN LAYOUT's pick (0.14, app/src/.../LayoutPick.java) and WIDESCREEN's (0.25, WidePick.java), both plain Java, on the PC: bash tests/layout/run.sh
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
APP="$HERE/../../app/src/com/jack/koudelka"
O=$(mktemp -d); trap 'rm -rf "$O"' EXIT
javac -encoding UTF-8 -d "$O" "$APP/LayoutPick.java" "$APP/WidePick.java" "$HERE/LayoutTest.java" "$HERE/WideTest.java"
java -cp "$O" com.jack.koudelka.LayoutTest; java -cp "$O" com.jack.koudelka.WideTest
