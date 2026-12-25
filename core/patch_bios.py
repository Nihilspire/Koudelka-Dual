#!/usr/bin/env python3
"""Koudelka Dual's change to pcsx_rearmed's built-in BIOS (c881679, GPL v2), 24 December 2026.

    python3 core/patch_bios.py PSXBIOS_C OUT

PSXBIOS_C is third_party/pcsx_rearmed/libpcsxcore/psxbios.c, which is never edited. OUT is the changed copy that every script here that
builds the core compiles in its place.

With no PlayStation BIOS file added, games open, list, rename and delete their saves through the BIOS inside the core. It took any
directory frame in use (0x50 to 0x5F) with the save's name. The middle and last frames of a longer file can still hold the name of a
save deleted long ago, so a game could load another game's file, and saving then wrote over it. Now only a file's first frame (0x51)
counts, as with a PlayStation BIOS. The test is Mega Man Legends Dual's: mml-dual/tests/save/bios_calls.py takes any Dual's PC core.

OUT is written only when its text changes, so the core's object is made again only then. A line that isn't found exactly once in
PSXBIOS_C stops the build.
"""
import sys
from pathlib import Path

NOTE = '''\
		/* Koudelka Dual, 24 Dec 2026 (core/patch_bios.py): only a file's first directory frame (0x51) here and in bufile,
		   burename and budelete. Any 0x5x frame with the name used to do, so a deleted save's name left in the middle or last frame
		   of another game's file opened that file, and saving wrote over it. */
'''

STEPS = [
    ('open',
     '\t\tif ((*fptr & 0xF0) != 0x50) continue;\n\t\tif (strcmp(FDesc[1 + mcd].name, fptr+0xa)) continue;\n',
     NOTE + '\t\tif (*fptr != 0x51) continue;\n\t\tif (strcmp(FDesc[1 + mcd].name, fptr+0xa)) continue;\n'),
    ('firstfile, nextfile',
     '\t\tif ((data[0] & 0xF0) != 0x50) continue;\n',
     '\t\tif (data[0] != 0x51) continue;\n'),
    ('a listed file\'s size (its middle and last frames count, also with an old name left in them)',
     '\t\tconst char *name = (const char *)data2 + 0x0a;\n\t\tif ((data2[0] & 0xF0) != 0x50 || name[0])\n\t\t\tbreak;\n',
     '\t\tif (data2[0] != 0x52 && data2[0] != 0x53)\n\t\t\tbreak;\n'),
    ('rename',
     '\t\tif ((*ptr & 0xF0) != 0x50) continue; \\\n\t\tif (strcmp(pa0+5, ptr+0xa)) continue; \\\n',
     '\t\tif (*ptr != 0x51) continue; \\\n\t\tif (strcmp(pa0+5, ptr+0xa)) continue; \\\n'),
    ('delete',
     '\t\tif ((*ptr & 0xF0) != 0x50) continue; \\\n\t\tif (strcmp(Ra0+5, ptr+0xa)) continue; \\\n',
     '\t\tif (*ptr != 0x51) continue; \\\n\t\tif (strcmp(Ra0+5, ptr+0xa)) continue; \\\n'),
]


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    t = src.read_text(encoding='utf-8')
    for what, old, new in STEPS:
        if t.count(old) != 1:
            sys.exit('patch_bios: %s: %s: found %d times, not once' % (src, what, t.count(old)))
        t = t.replace(old, new)
    if out.exists() and out.read_text(encoding='utf-8') == t:
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(t, encoding='utf-8')
    print('patch_bios: %s written' % out)


if __name__ == '__main__':
    main()
