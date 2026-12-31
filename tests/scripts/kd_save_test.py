"""The game's own saving and loading on the memory card, in the driver with the real discs, with no BIOS file (the core's built-in BIOS, as on most
devices) and with a PlayStation's (0.22).
   KDROOT=~/.cache/koudelka-dual-build python3 tests/scripts/kd_save_test.py [builtin] [file]          (both by default; half a minute each)
CONTINUE loads save 2 of a copy of the test card (Disc 3, room 83, made at its save point). The leader steps off the save point and on again, and the
game saves in the first free place. Then a fresh start loads that save, once under each kind of BIOS. The older saves have to stay as they were. The
player's card is only read, and no picture is kept: the screens are told apart by how many menus deep they are and how bright (RAM-MAP, "Driver read-back").
"""
import os, shutil, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kd_walk import *

OK = []
def check(n, c, x=''): OK.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n, '' if c else x, flush=True)
CARD = os.path.join(WORK, 'saves', 'koudelka.1071.mcd')
rd = lambda p: open(p, 'rb').read()
clock = lambda s: '%02d:%02d:%02d' % (s // 3600, s // 60 % 60, s % 60)


def saves(b):
    """{block: (file name, title)} of a card's saves (RAM-MAP, "A save's first sector")"""
    o = {}
    for i in range(1, 16):
        f = b[128 * i:128 * i + 128]
        if f[0] == 0x51: o[i] = (f[10:30].split(b'\0')[0].decode('latin1'), b[8192 * i + 4:8192 * i + 68].decode('shift_jis', 'replace').rstrip('\0\u3000').translate({0xFF01 + k: 0x21 + k for k in range(94)}))
    return o


class Game(Walk):
    def __init__(s, kind, srm):
        s.none = tempfile.mkdtemp(prefix='kd-nobios-') if kind == 'builtin' else None      # an empty system folder: no BIOS file
        super().__init__(sysdir=s.none); s.up, s.rooms, s.floors = {}, rooms(), {}
        s.srm = os.path.join(s.save, 'card.srm'); shutil.copyfile(srm, s.srm); s.load(DISC[0], s.srm)
        for k in (1, 2, 3): s.c('appenddisc %s' % DISC[k])
    def end(s):
        s.close(); shutil.rmtree(s.tmp, True)
        if s.none: shutil.rmtree(s.none, True)
    def bios(s):
        """which BIOS runs: the first 64 KB of RAM are its own, some 21,000 bytes of them in use with a PlayStation's and 3,000 with the built-in one"""
        return 'file' if sum(1 for a in range(0x80000000, 0x80010000, 0x1000) for x in s.read(a, 0x1000) if x) > 10000 else 'builtin'
    def press(s, b, most=900):
        """a button, then on until the picture stands still for a second: (menus deep, brightness)"""
        s.tap(b, 6, 60); last, same, n = None, 0, 0
        while n < most and same < 4: s.run(15); n += 15; h = (s.u8(0x800AE630), round(s.lum())); same = same + 1 if h == last else 0; last = h
        return s.u8(0x800AE630), s.lum()
    def on(s, menus, lo, hi, tries=9):
        """CROSS until that screen is up (with the built-in BIOS there's no "reading the card" on the way)"""
        for _ in range(tries):
            m, l = s.press(CROSS)
            if m == menus and lo < l < hi: return True
        return False
    def cont(s, n, disc):
        """the title's CONTINUE, the n-th save of the card, and the disc it asks for"""
        s.run(1400); s.tap(START, 6, 400); s.tap(START, 6, 200); s.tap(RIGHT, 6, 150); up = s.on(1, 45, 63)            # the list: 55 with two saves in it, brighter with three; "reading the card" is at 37
        for _ in range(n - 1): s.press(DOWN)
        for _ in range(8):
            if not s.u8(0x800AE630): break
            s.press(CROSS)
        s.run(300); s.c('setdisc %d' % disc)
        for t in range(24):
            s.run(150)
            if s.sig()['scene'] == 1 and t > 3: break
        s.run(600); s.clear(); return up and s.sig()['scene'] == 1


def one(kind):
    n = {'builtin': 'no BIOS file', 'file': 'with a BIOS file'}[kind] + ': '; old = rd(CARD); was = saves(old)
    g = Game(kind, CARD); ok = g.cont(2, 2); at = g.u32(0x801D9490); check(n + 'CONTINUE loads save 2 from the card', ok and g.bios() == kind and g.room() == 83 and '/' + clock(at) in was[2][1], (g.bios(), g.sig(), clock(at), was))
    fl = g.floor(); z = [t for t in fl.tris if t[6] == 160]; z = [sum(t[i] + t[i + 2] + t[i + 4] for t in z) / 3 / len(z) for i in (0, 1)]; far = lambda c: math.hypot((c[0] + .5) * CELL - z[0], (c[1] + .5) * CELL - z[1])
    off = max((c for c in fl.cells if fl.cells[c][1] == 0 and 500 < far(c) < 900), key=lambda c: fl.wall.get(c, 0))
    g.go(((off[0] + .5) * CELL, (off[1] + .5) * CELL), 1500); g.go(160); m = g.sig()['msg']; up = g.on(1, 63, 65.5); check(n + 'the save point: its message, then the list of places', m and up and g.u8(0x800B4C58) == 1, g.sig())
    for b in (DOWN, DOWN, CROSS, CROSS, UP, CROSS): g.press(b)                          # the first free place, SAVE, and YES to the question, which starts on NO
    g.run(400); g.c('savecard'); new = rd(g.srm); has = saves(new); out = os.path.join(T, kind + '.srm'); shutil.copyfile(g.srm, out); g.end()
    s = has.get(3, ('', '//0:0:0')); h = [int(x) for x in s[1].split('/')[2].split(':')]; t = h[0] * 3600 + h[1] * 60 + h[2]
    check(n + 'the game writes a third save', len(has) == 3 and s[0] == 'BASLUS-01051KDL00003' and s[1].startswith('Koudelka/03/') and 0 < t - at < 600, has)
    check(n + 'the older two are as they were, and every line of the directory adds up', all(new[128 * i:128 * i + 128] == old[128 * i:128 * i + 128] and new[8192 * i:8192 * i + 8192] == old[8192 * i:8192 * i + 8192] for i in (1, 2))
          and all(not __import__('functools').reduce(lambda a, b: a ^ b, new[128 * i:128 * i + 128]) for i in range(16)))
    for k in (kind, 'file' if kind == 'builtin' else 'builtin'):
        g = Game(k, out); ok = g.cont(3, 2); at2 = g.u32(0x801D9490); check(n + 'a fresh start %s loads it' % {'builtin': 'without a file', 'file': 'with a file'}[k], ok and g.bios() == k and g.room() == 83 and 0 <= at2 - t < 60, (g.bios(), g.sig(), clock(at2 or 0), s)); g.end()


T = tempfile.mkdtemp(prefix='kd-save-')
try:
    for kind in sys.argv[1:] or ('builtin', 'file'): one(kind)
finally: shutil.rmtree(T, True)
print('ALL PASS (%d checks)' % len(OK) if all(OK) else '%d of %d FAILED' % (OK.count(False), len(OK))); sys.exit(not all(OK))
