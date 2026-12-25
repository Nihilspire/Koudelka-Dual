"""Boot check: every disc's ID, the four discs queued the app's way, then Disc 1 from power-on with a timeline of the
mode signals RAM-MAP.md names (A, scene, loading, movie, menus open, card accessed) and the frame's brightness.
Usage: KDROOT=~/.cache/koudelka-dual-build python3 -I tests/scripts/kd_boot.py [frames] [card.mcd]
The card is copied first; the original is never written.
"""
import os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kd import D, DISC, GAME_IDS, START

ok = True
for i, disc in enumerate(DISC):
    d = D(); gid = d.load(disc); d.close()
    good = gid == GAME_IDS[i]; ok &= good
    print('disc %d: %s %s' % (i + 1, gid or '(no load)', 'PASS' if good else 'FAIL, want ' + GAME_IDS[i]))

# the app's order: the boot disc first, then the others from Disc 1 up (SlotFiles.places, MainActivity.discPlaces)
d = D()
d.load(DISC[2])
idx = [int(d.c('appenddisc %s' % DISC[k])) for k in (0, 1, 3)]
discs = d.c('discs')
sw = d.c('setdisc 3'); after = d.c('discs')
d.close()
good = idx == [1, 2, 3] and discs == '0 4' and sw == '1' and after == '3 4'; ok &= good
print('boot Disc 3, queue 1, 2, 4: indexes %s, discs "%s", swap to index 3 -> "%s": %s' % (idx, discs, after, 'PASS' if good else 'FAIL'))

# 0.14: a disc that isn't chosen has the boot disc's own file in its place, so a state's disc is where it was whichever are chosen
d = D()
d.load(DISC[2])
idx = [int(d.c('appenddisc %s' % DISC[k])) for k in (0, 2, 2)]
discs = d.c('discs'); sw = d.c('setdisc 1'); after = d.c('discs'); d.run(60); back = d.c('setdisc 0'); d.run(60); alive = d.c('discs')
d.close()
good = idx == [1, 2, 3] and discs == '0 4' and sw == '1' and after == '1 4' and back == '1' and alive == '0 4'; ok &= good
print('boot Disc 3 with only Disc 1 chosen besides: indexes %s, discs "%s", swap -> "%s", back -> "%s": %s' % (idx, discs, after, alive, 'PASS' if good else 'FAIL'))

frames = int(sys.argv[1]) if len(sys.argv) > 1 else 3600
d = D()
srm = os.path.join(d.save, 'card.srm')
if len(sys.argv) > 2: shutil.copyfile(sys.argv[2], srm)
print('Disc 1:', d.load(DISC[0], srm), ' card status', d.c('cardstatus'))
last = None
for f in range(0, frames, 30):
    if f and f % 300 == 0: d.tap(START, 4, 0)           # skip logos and movies
    d.run(30)
    A = d.ptr(0x800AF470)
    scene = d.u32(A + 0x368) if A else None
    load = d.u32(A + 0x398) if A else None
    row = (hex(A) if A else '-', scene, load, hex(d.u32(0x800AC734) or 0), d.u8(0x800AE630), d.u8(0x800B4C58),
           hex(d.ptr(0x800B4DD0) or 0))
    if row != last or f % 600 == 0:
        print('f%5d lum %5.1f  A %s scene %s load %s movie %s menus %s card %s G %s' % ((f + 30, d.lum()) + row))
        last = row
d.close()
print('ALL PASS' if ok else 'SOME FAILED')
