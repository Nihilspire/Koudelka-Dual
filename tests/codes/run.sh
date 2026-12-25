#!/bin/bash
# The playtest codes (0.14, app/src/.../PlayCodes.java, plain Java) over memory dumped from the game: bash tests/codes/run.sh [ram folder]
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
APP="$HERE/../../app/src/com/jack/koudelka"
RAM="${1:-${KOUDELKA_WORK:-$HOME/koudelka-work}/ram}"
O=$(mktemp -d); trap 'rm -rf "$O"' EXIT
javac -encoding UTF-8 -d "$O" "$APP/PlayCodes.java" "$HERE/PlayCodesTest.java"
java -cp "$O" com.jack.koudelka.PlayCodesTest "$RAM"
