"""RAM from a save state, for the Link page's tests (tests/scripts/link_page_test.py): the 2 MB of main RAM as one hex line.
Usage: KDROOT=~/.cache/koudelka-dual-build python3 -I tests/scripts/kd_ramdump.py DISC(1-4) STATE OUT.hex [FRAMES]
Runs FRAMES (default 2) after loading. The dumps are test material like the states: they stay in ~/koudelka-work/ram,
out of the APK, the source zip and anything shared (they hold the game's text, the player's items among it).
Made on 2026-12-09: field.hex (Disc 4, save1.state, room 89) and battle.hex (Disc 1, newgame.state, the first battle).
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kd import *

disc, state, out = int(sys.argv[1]), sys.argv[2], sys.argv[3]
frames = int(sys.argv[4]) if len(sys.argv) > 4 else 2
d = D()
print('load', d.load(DISC[disc - 1]), 'loadstate', d.c('loadstate %s' % state))
d.run(frames)
ram = b''.join(d.read(0x80000000 + i, 0x8000) for i in range(0, 0x200000, 0x8000))
A = d.ptr(0x800AF470); P = d.ptr(A + 0x328) if A else None
print('bytes', len(ram), 'A %x' % (A or 0), 'P %x' % (P or 0), 'scene', d.u32(A + 0x368) if A else None, 'room', d.u32(P + 0x14C) if P else None)
d.close()
if len(ram) != 0x200000: sys.exit('short read')
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
with open(out, 'w') as f: f.write(ram.hex())
