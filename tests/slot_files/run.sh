#!/bin/bash
# SlotFiles (app/src/.../SlotFiles.java, plain Java) on the PC: the slot names, dropping slots 5-8 and the boot-disc note. No Android needed.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
APP="$HERE/../../app/src/com/jack/koudelka"
O="${TMPDIR:-/tmp}/slot_files_test"; rm -rf "$O"; mkdir -p "$O"
javac -encoding UTF-8 -d "$O" "$APP/SlotFiles.java" "$HERE/SlotFilesTest.java"
java -cp "$O" com.jack.koudelka.SlotFilesTest
