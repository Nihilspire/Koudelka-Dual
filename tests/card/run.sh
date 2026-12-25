#!/bin/bash
# The memory card's and the states' file writes when the storage fails (card_test.c), against the host core that
# tests/build_host.sh makes in work/host (nothing of it runs: psxlink.c only has to link).
set -e
ROOT="${ROOT:-$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)}"
J=/usr/lib/jvm/java-17-openjdk-amd64/include
RC="$ROOT/app/jni/rcheevos"
O=$(mktemp -d); trap 'rm -r "$O"' EXIT
mapfile -t RCS < <(find "$RC/src" -name '*.c' | LC_ALL=C sort)
gcc -O1 -w -I$J -I$J/linux -DRC_DISABLE_LUA=1 -DRC_HASH_NO_DISC -DRC_HASH_NO_ENCRYPTED -DRC_HASH_NO_ZIP -DNDEBUG -I"$ROOT/app/jni" -I"$RC/include" -I"$RC/src" \
  "$ROOT/tests/card/card_test.c" "$ROOT/app/jni/ra.c" "${RCS[@]}" -o "$O/card_test" -L"$ROOT/work/host" -lpcsx_rearmed -Wl,-rpath,"$ROOT/work/host" -lpthread -lm
"$O/card_test"
