#!/bin/bash
# The wide picture's sides against the same pieces drawn in one wide picture (wide_test.c), with the PC core's own GPU objects.
# Needs tests/build_host.sh to have run; a changed core/wide is built here first (it takes a second).
set -e
ROOT="${ROOT:-$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)}"
S=$ROOT/third_party/pcsx_rearmed; O=$ROOT/work/host/obj; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
bash "$ROOT/tests/build_host.sh" > /dev/null
gcc -O1 -g -w -DHAVE_LIBRETRO -DREARMED -DNEON_BUILD -I"$S/plugins/gpulib" -I"$S/include" -I"$ROOT/core/wide" "$ROOT/tests/wide/wide_test.c" \
  $O/core_ws_gpu_ws.c.o $O/plugins_gpu_neon_psx_gpu_if.c.o $O/plugins_gpu_neon_psx_gpu_psx_gpu_simd.c.o $O/plugins_gpulib_{gpu_async,prim,vout_pl}.c.o -lm -o "$T/wide_test"
"$T/wide_test"
