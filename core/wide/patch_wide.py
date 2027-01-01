#!/usr/bin/env python3
"""Koudelka Dual's wide picture: its changes to pcsx_rearmed (c881679, GPL v2), 31 December 2026.

    python3 core/wide/patch_wide.py PLUGINS OUT

PLUGINS is third_party/pcsx_rearmed/plugins, which is never edited. OUT gets changed copies, and every script here that builds
the core compiles them in place of PLUGINS':
  gpulib/vout_pl.c         shows the picture with its sides while there are any (kd_wide.h); the 2x enhancement waits meanwhile
  gpu_neon/psx_gpu_if.c    draws the sides (kd_wide.c, included there) while the wide picture is on
  gpu_neon/kd_parse.c      psx_gpu_parse.c's gpu_parse, its six drawing calls sent through kd_wide.c's
How they work is in kd_wide.c. A file is written only when its text changes, so the core's objects are made again only then.
Anything that isn't found as often as it should be in PLUGINS' files stops the build.
"""
import sys
from pathlib import Path

NOTE = '/* CHANGED for Koudelka Dual on 31 December 2026 (core/wide/patch_wide.py): the wide picture. */\n'

STEPS = [
    ('gpulib/vout_pl.c',
     '#include "../../frontend/plugin_lib.h"\n',
     '#include "../../frontend/plugin_lib.h"\n#include "kd_wide.h"\n'),
    ('gpulib/vout_pl.c',       # the width the frontend is told
     '  w_out = w, h_out = h;\n',
     '  if (kd_wide_columns(gpu))\n    w = kd_wide_columns(gpu);\n  w_out = w, h_out = h;\n'),
    ('gpulib/vout_pl.c',
     '    gpu->state.enhancement_active =\n      w <= 512',
     '    gpu->state.enhancement_active = !kd_wide_columns(gpu) &&\n      w <= 512'),
    ('gpulib/vout_pl.c',
     '  if (w <= 0 || h <= 0)\n    return 0;\n\n  check_mode_change(gpu, 0);\n',
     '  if (w <= 0 || h <= 0)\n    return 0;\n\n  check_mode_change(gpu, 0);\n'
     '  if (kd_wide_columns(gpu)) {\n'
     '    cbs->pl_vout_flip(kd_wide_picture(gpu, src_x + src_x2, src_y, x, w, h), 0, 0,\n'
     '        0, y, kd_wide_columns(gpu), h, gpu->state.dims_changed);\n'
     '    gpu->state.dims_changed = 0;\n'
     '    return 1;\n'
     '  }\n'),
    ('gpu_neon/psx_gpu_if.c',
     'static psx_gpu_struct egpu __attribute__((aligned(256)));\n',
     'static psx_gpu_struct egpu __attribute__((aligned(256)));\n#include "kd_wide.c"\n'),
    ('gpu_neon/psx_gpu_if.c',
     '  if (gpu.state.enhancement_active)\n    ret = gpu_parse_enhanced(',
     '  if (kd_kind != KD_WIDE_OFF)\n'
     '    ret = gpu_parse_wide(&egpu, list, count * 4, ex_regs,\n'
     '            cycles_sum, cycles_last, (u32 *)last_cmd);\n'
     '  else if (gpu.state.enhancement_active)\n    ret = gpu_parse_enhanced('),
]

# gpu_parse's calls: the one it makes, ours, how many there are
PARSE = 'gpu_neon/psx_gpu/psx_gpu_parse.c'
CALLS = [
    ('u32 gpu_parse(', 'u32 gpu_parse_wide(', 1),
    (' do_triangle(', ' kd_triangle(', 4),
    (' do_quad(', ' kd_quad(', 4),
    (' textured_sprite(', ' kd_textured_sprite(', 5),
    (' render_sprite(', ' kd_sprite(', 4),
    (' render_line(', ' kd_line(', 4),
    (' do_fill(', ' kd_fill(', 1),
]


def swap(what, t, old, new, n=1):
    if t.count(old) != n:
        sys.exit('patch_wide: %s: %r found %d times, not %d' % (what, old[:60], t.count(old), n))
    return t.replace(old, new)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    texts = {}
    for name, old, new in STEPS:
        t = texts.get(name) or NOTE + (src / name).read_text(encoding='utf-8')
        texts[name] = swap(name, t, old, new)
    t = (src / PARSE).read_text(encoding='utf-8')
    a = t.index(CALLS[0][0])
    t = t[a:t.index('\n}\n', a) + 3]
    for old, new, n in CALLS:
        t = swap(PARSE, t, old, new, n)
    texts['gpu_neon/kd_parse.c'] = NOTE + '/* gpu_parse of ' + PARSE.split('/')[-1] + ', Copyright (C) 2011 Gilead Kutnick "Exophase", GPL v2 or later */\n' + t
    for name, t in texts.items():
        f = out / name
        if f.exists() and f.read_text(encoding='utf-8') == t:
            continue
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(t, encoding='utf-8')
        print('patch_wide: %s written' % f)


if __name__ == '__main__':
    main()
