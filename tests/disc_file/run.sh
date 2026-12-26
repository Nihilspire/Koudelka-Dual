#!/bin/bash
# compiles DiscFile (a .cue, .m3u or .ccd followed to the file with the disc's sectors) with its test and runs it on made-up files
ROOT="$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)"
O=$(mktemp -d)
/usr/lib/jvm/java-17-openjdk-amd64/bin/javac --release 8 -nowarn -Xlint:-options -encoding UTF-8 -d $O \
  "$ROOT/app/src/com/jack/koudelka/DiscFile.java" "$ROOT/tests/disc_file/DiscFileTest.java" && java -cp $O com.jack.koudelka.DiscFileTest
r=$?; rm -rf $O; exit $r
