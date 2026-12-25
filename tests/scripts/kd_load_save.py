"""Loads a save from a memory card through the game's own CONTINUE, swaps to the disc it asks for, and keeps a save
state in the field. The card is copied first; the original is never written.
Usage: KDROOT=~/.cache/koudelka-dual-build python3 -I tests/scripts/kd_load_save.py CARD.mcd SLOT(1-15) OUT.state
Then: kd_ramcheck.py DISC OUT.state (the disc this prints).

The title menu (driver, 2026-12-09): NEW GAME, then DOWN for the options screen, RIGHT for CONTINUE. CONTINUE reads the
card (0x800B4C58 goes to 1); CROSS for the card in slot 1, CROSS into its list, DOWN to the save, CROSS, then CROSS on
the confirmation. The save is in RAM from then (play time 0x801D9490 shows which). A save from a later disc waits on a
still screen, no menu open, until that disc goes in; a wrong disc sets 0x800B4C58 to 2.
"""
import os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kd import *

card, slot, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
d = D()
srm = os.path.join(d.save, 'card.srm')
shutil.copyfile(card, srm)
print('boot', d.load(DISC[0], srm), 'card status', d.c('cardstatus'))
for k in (1, 2, 3): d.c('appenddisc %s' % DISC[k])

def sig():
    A = d.ptr(0x800AF470)
    return {'scene': d.u32(A + 0x368) if A else None, 'menus': d.u8(0x800AE630), 'card': d.u8(0x800B4C58)}

d.run(1400); d.tap(START, 6, 400); d.tap(START, 6, 200)          # opening movie, then the title menu
d.tap(RIGHT, 6, 150); d.tap(CROSS, 6, 300)                       # CONTINUE
print('CONTINUE', sig())
d.tap(CROSS, 6, 300); d.tap(CROSS, 6, 300)                      # the card in slot 1, then into its list
for _ in range(slot - 1): d.tap(DOWN, 6, 120)
d.tap(CROSS, 6, 300)                                             # this save: a confirmation opens (2 menus)
for _ in range(6):                                               # CROSS on it until the menus close
    if sig()['menus'] == 0: break
    d.tap(CROSS, 6, 300)
d.run(300)
print('loaded', sig(), 'play time %d s' % d.u32(0x801D9490))
W = os.path.join(d.tmp, 'wait.state'); d.c('save %s' % W)
for idx in (0, 1, 2, 3):                                         # the disc it wants: the one that gets to the field
    d.c('loadstate %s' % W)
    if idx: d.c('setdisc %d' % idx)
    for t in range(16):
        d.run(150)
        if sig()['scene'] in (1, 2) and t > 3: break
    if sig()['scene'] in (1, 2):
        d.run(600)
        print('Disc %d: in the field' % (idx + 1), sig(), 'state', d.c('save %s' % out), out)
        break
    print('Disc %d: still waiting' % (idx + 1), sig())
else:
    print('FAIL: no disc got past the load')
d.close()
