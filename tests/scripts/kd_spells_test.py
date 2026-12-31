"""Which spells are learned, asked of the game itself (0.23): the word at G+0x1F9 against the list Koudelka gets in the first battle, and Link's table for it
(SPBIT in app/assets/link/index.html) against both.
   KDROOT=~/.cache/koudelka-dual-build python3 tests/scripts/kd_spells_test.py [JOBS]          (31 fights, one to three seconds each; four at a time by default)
A new game's first battle has the word as the game sets it: nine spells learned, six still to come. On Koudelka's second turn a row of her list is cast, and the
practice that rises says which spell it was: the practice is in the order of the names Link shows. The list is made before the turn's menu opens, so another word
is put there as the battle starts. One row casts nothing here, the spell for somebody who is down: the game stays on the list. Needs newgame.state and the discs.
"""
import os, re, shutil, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kd_walk import *

OK = []
def check(n, c, x=''): OK.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n, '' if c else x, flush=True)
KEY = {'X': CROSS, 'd': DOWN, 't': TRIANGLE}
WORD, NAMES, NEW = 0x1F9, 0x800AEBFE, 0x7E
IDLE = -1                                                                                               # nothing was cast, the list is still up


def cast(word, row):
    """with that word (None: the game's own) the spell the row casts: its place among the names, IDLE, or None; and the word as it was, and the names"""
    w = Walk().begin('new')
    try:
        G, c = w.ptr(0x800B4DD0), w.lead(); menu = lambda: w.u32(w.u32(w.A + 0x32C) + 0xA0) == c and w.u8(0x800AE630); practice = lambda: [w.u16(c + 0x578 + 2 * k) for k in range(15)]
        keys = lambda q: [w.tap(KEY[k], 4, 14) for k in q]; w.run(12); own = w.u16(G + WORD); names = [w.read(NAMES + k * 0x8C, 16).split(b'\0')[0].decode('latin1') for k in range(15)]
        if word is not None: w.poke(G + WORD, word, 2)
        keys('tdXXXX'); n = 0                                                                           # the first turn: a step
        while menu() != 1 and n < 900: w.run(4); n += 4
        w.run(10); w.poke(c + 0x420, 90, 2); w.poke(c + 0x422, 90, 2); w.poke(c + 0x410, 160, 2); was = practice(); keys('XdX' + 'd' * row + 'XX'); n = 0          # ACTION, past ATTACK, MAGIC
        while practice() == was and n < 1500 and not (n > 60 and menu() == 3): w.run(4); n += 4         # the spell goes off on her next turn, before or after the enemy's
        up = [k for k, (a, b) in enumerate(zip(was, practice())) if a != b]; return (up[0] if len(up) == 1 else IDLE if not up and menu() == 3 else None), own, names
    finally: w.close(); shutil.rmtree(w.tmp, True)


def main():
    page = open(os.path.join(KDROOT, 'app', 'assets', 'link', 'index.html'), encoding='utf-8').read(); m = re.search(r'var SPBIT=\[([\d,]+)\]', page)
    bit = [int(v) for v in m.group(1).split(',')] if m else list(range(15)); check('Link has a table: the bit of each of the 15 spells, every bit once', m and sorted(bit) == list(range(15)), bit)
    lone = [NEW & ~(1 << b) for b in range(1, 7)]; cases = [(None, r) for r in range(10)] + [(0, r) for r in range(15)] + [(v, 1) for v in lone]
    with ThreadPoolExecutor(int((sys.argv[1:] or ['4'])[0])) as pool: got = dict(zip(cases, pool.map(lambda q: cast(*q), cases)))
    names = got[None, 0][2]; own = got[None, 0][1]; nobody = [k for k in range(15) if (0, bit[k]) in got and got[0, bit[k]][0] == IDLE]
    def right(word, row):
        """what Link's table says that row is; the list goes round after its last"""
        left = [b for b in range(15) if not (NEW if word is None else word) >> b & 1]; k = bit.index(left[row % len(left)]); return k, got[word, row][0]
    def wrong(q): return ['row %d: %s by the table, %s in the game' % (r, names[a], 'nothing' if b == IDLE else names[b] if b is not None else '?') for (_, r), (a, b) in ((c, right(*c)) for c in q) if a != b and not (b == IDLE and nobody == [a])]
    check('the names are where Link reads them', len({n for n in names if 3 < len(n) < 16}) == 15, len(set(names))); check('a new game\'s word: six still to be learned', own == NEW, '%04x' % own)
    bad = wrong(cases[:10]); check('a new game\'s list: the nine Link shows, in the table\'s order, then round again', not bad, bad)
    bad = wrong(cases[10:25]); check('with all learned, each of the 15 rows', not bad and len(nobody) == 1, (bad, nobody))
    bad = wrong(cases[25:]); check('with one of the six learned: that one comes second', not bad, bad)


if __name__ == '__main__': main(); print('%d of %d' % (sum(OK), len(OK))); sys.exit(0 if all(OK) else 1)
