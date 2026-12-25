#!/bin/bash
# The signed end cards' files (0.14, app/src/.../SignedCards.java, plain Java) on the PC: bash tests/cards/run.sh
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
APP="$HERE/../../app/src/com/jack/koudelka"
O=$(mktemp -d); trap 'rm -rf "$O"' EXIT
javac -encoding UTF-8 -d "$O" "$APP/CardFile.java" "$APP/SignedCards.java" "$HERE/SignedCardsTest.java"
java -cp "$O" com.jack.koudelka.SignedCardsTest
