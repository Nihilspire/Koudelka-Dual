#!/bin/bash
# compiles DiscFinder (finding the four discs on first run) with its test and runs it on made-up storage trees
ROOT="$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)"
O=$(mktemp -d)
/usr/lib/jvm/java-17-openjdk-amd64/bin/javac --release 8 -nowarn -Xlint:-options -encoding UTF-8 -d $O \
  "$ROOT/app/src/com/jack/koudelka/DiscFinder.java" "$ROOT/tests/disc_find/DiscFindTest.java" && java -cp $O com.jack.koudelka.DiscFindTest
r=$?; rm -rf $O; exit $r
