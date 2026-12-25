#!/bin/bash
# The L3 combos (0.14, app/src/.../Combos.java, plain Java) on the PC: bash tests/combos/run.sh
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
APP="$HERE/../../app/src/com/jack/koudelka"
O=$(mktemp -d); trap 'rm -rf "$O"' EXIT
javac -encoding UTF-8 -d "$O" "$APP/Combos.java" "$HERE/CombosTest.java"
java -cp "$O" com.jack.koudelka.CombosTest
