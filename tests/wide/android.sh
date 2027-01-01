#!/bin/bash
# wide_test.c against the very parts that make the APK's core (clang, for Android), run by qemu: a PC core and an ARM one made by gcc don't show what
# this compiler did. Needs core/build_core.sh to have run in this copy, aarch64-linux-gnu-gcc and qemu-aarch64.
set -e
ROOT="${ROOT:-$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)}"
S=$ROOT/third_party/pcsx_rearmed; O=$ROOT/core/obj; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
[ -f "$O/core_ws_gpu_ws.c.o" ] || { echo "SKIP core/build_core.sh hasn't run here"; exit 0; }
cat > "$T/assert2.c" <<'E'
#include <stdio.h>
#include <stdlib.h>
void __assert2(const char *file, int line, const char *fn, const char *what) { printf("FAIL assert %s:%d %s: %s\n", file, line, fn, what); fflush(stdout); abort(); }   /* Android's name for it */
E
aarch64-linux-gnu-gcc -O1 -g -w -DHAVE_LIBRETRO -DREARMED -DNEON_BUILD -I"$S/plugins/gpulib" -I"$S/include" -I"$ROOT/core/wide" "$ROOT/tests/wide/wide_test.c" "$T/assert2.c" \
  $O/core_ws_gpu_ws.c.o $O/plugins_gpu_neon_psx_gpu_if.c.o $O/plugins_gpu_neon_psx_gpu_psx_gpu_simd.c.o $O/plugins_gpulib_{gpu_async,prim,vout_pl}.c.o -lm -o "$T/wide_test"
qemu-aarch64 -L /usr/aarch64-linux-gnu "$T/wide_test"
