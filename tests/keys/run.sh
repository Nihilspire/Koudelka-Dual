#!/bin/bash
# Which key does what (0.14, app/src/.../Keys.java and Triggers.java, plain Java) on the PC: bash tests/keys/run.sh
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
APP="$HERE/../../app/src/com/jack/koudelka"
O=$(mktemp -d); trap 'rm -rf "$O"' EXIT
javac -encoding UTF-8 -d "$O" "$APP/Keys.java" "$APP/Triggers.java" "$HERE/KeysTest.java"
java -cp "$O" com.jack.koudelka.KeysTest
