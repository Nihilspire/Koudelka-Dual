"""REWIND in the real game on the PC (0.14), as the app runs it: a state every 2 frames, at most 64 MB kept.
   KDROOT=~/.cache/koudelka-dual-build python3 -I tests/scripts/kd_rewind_test.py [field | battle | movie | limits]
States from ~/koudelka-work/states (kd_load_save.py). Pictures are compared by hash and never kept. All four parts: about a minute.

  field   Disc 4, the user's save 1. Every state put together again on the way back is byte for byte the one taken (the
          driver's rwcheck); back at the start after a walk; a direction held all through REWIND walks on after it; two
          different walks rewound to the same start go on the same (main RAM's hash after the same buttons); REWIND on and
          never held changes nothing in the game; off keeps nothing.
  battle  Disc 1, a new game's first battle: the same bytes check over menus and an attack, and the battle goes on after.
  movie   Disc 1 from power-on: rewound while the opening movie plays (the disc is being read all the time); it plays on.
  limits  the history stays inside its megabytes, a loaded state, a reset and another disc start it again.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kd import *

want = sys.argv[1:] or ['field', 'battle', 'movie', 'limits']
ST = os.path.join(WORK, 'states')
OK = []
def check(n, c, x=''): OK.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n, x, flush=True)


class R(D):
    """The driver with REWIND's own commands."""
    def rewind(s, on=1, every=2, mb=64): s.c('rewind %d %d %d' % (on, every, mb))
    def info(s): return [int(v) for v in s.c('rwinfo').split()]
    def back(s, frames): s.c('rwhold 1'); s.run(frames); s.c('rwhold 0')
    def same(s): return tuple(int(v) for v in s.c('rwcheck').split())      # (states put together again, not the one taken)
    def ram(s): return s.c('ramhash')
    def hold(s, mask, frames): s.c('btn %x' % mask); s.run(frames); s.c('btn 0')
    def A(s): return s.ptr(0x800AF470)
    def scene(s): a = s.A(); return s.u32(a + 0x368) if a else None
    def place(s):
        P = s.ptr(s.A() + 0x328); c = s.ptr(P + 0xC0); t = s.ptr(c + 0x1B8)
        return tuple(v - (1 << 32) if v >= 1 << 31 else v for v in (s.u32(t + 0x34), s.u32(t + 0x3C)))
    def clock(s): return s.u32(0x800A4540)


def field():
    d = R(); d.load(DISC[3]); d.c('loadstate %s' % os.path.join(ST, 'save1.state')); d.run(4)
    for _ in range(6):                                     # the message a load ends on
        if d.u8(0x800AE630) == 0: break
        d.tap(CROSS, 6, 90)
    start = os.path.join(d.tmp, 'start.state'); d.c('save %s' % start)
    check('field: in play', d.scene() == 1 and d.u8(0x800AE630) == 0, 'scene %s menus %s' % (d.scene(), d.u8(0x800AE630)))

    # nothing held: the same RAM with REWIND on and off, over the same buttons
    def walk(on):
        d.rewind(on); d.c('loadstate %s' % start)
        d.hold(UP, 90); d.hold(RIGHT, 60); d.run(30)
        return d.ram(), d.frame()[3], d.place()
    off, off2, on = walk(0), walk(0), walk(1)
    check('field: the run itself repeats', off == off2, '%s' % (off[2],))
    check('field: REWIND on and never held changes nothing', on == off, '%s and %s' % (on[2], off[2]))
    i = d.info()
    check('field: a state every 2 frames', i[0] == 89, '%d kept over 180 frames' % i[0])
    print('  a state %d bytes, a difference %d on average, %d us to take one here' % (i[2], i[5], i[4] or i[3]))

    # there and back
    d.rewind(1); d.c('loadstate %s' % start); d.run(10)
    a = d.place()
    d.hold(UP, 60); m = d.place(); mh = d.frame()[3]; d.hold(UP, 60); b = d.place()
    d.same()
    d.back(31); mid = d.place(); midh = d.frame()[3]
    d.back(31); r = d.place(); n, bad = d.same()
    check('field: walked away', b != a, '%s to %s' % (a, b))
    check('field: every state is the one that was taken', n >= 60 and bad == 0, '%d put together again, %d wrong' % (n, bad))
    near = lambda p, q: all(abs(x - y) <= abs(v - w) / 20 + 2 for x, y, v, w in zip(p, q, a, b))
    check('field: half way back it stands where it was half way there', near(mid, m), '%s and %s' % (mid, m))
    check('field: back at the start', near(r, a), '%s, start %s' % (r, a))
    d.hold(UP, 60); check('field: it goes on from there', d.place() != r, '%s' % (d.place(),))
    d.back(400); check('field: held past the start it stops there', d.info()[8] == 0 and near(d.place(), a), 'the last step said %d' % d.info()[8])

    # the direction held all through it: the game ignores one pressed again within 2 frames (psxlink.c, RW_REST)
    d.rewind(0); d.rewind(1); d.c('loadstate %s' % start); d.run(10)
    d.c('btn %x' % UP); d.run(60); d.c('rwhold 1'); d.run(20); d.c('rwhold 0'); d.run(6); r = d.place(); d.run(60); e = d.place(); d.c('btn 0')
    check('field: UP held all through REWIND walks on after it', abs(e[0] - r[0]) + abs(e[1] - r[1]) > 800, '%s to %s' % (r, e))

    # two different walks, rewound to the same start, go on the same
    def round_trip(first, second):
        d.rewind(0); d.rewind(1); d.c('loadstate %s' % start); d.run(10)
        d.hold(first, 50); d.hold(second, 50)
        far = d.place(); d.back(90)
        d.hold(UP, 60); d.run(60)
        return far, d.ram(), d.frame()[3], d.place()
    x, y = round_trip(UP, LEFT), round_trip(DOWN, RIGHT)
    check('field: the two walks ended apart', x[0] != y[0], '%s and %s' % (x[0], y[0]))
    check('field: rewound, both go on the same', x[1:] == y[1:], '%s and %s' % (x[3], y[3]))

    d.rewind(0); d.run(20); d.c('rwhold 1'); d.run(3); d.c('rwhold 0')
    i = d.info(); check('field: off keeps nothing and does nothing', i[0] == 0 and i[1] == 0 and i[7] == 0, str(i))
    d.close()


def battle():
    d = R(); d.load(DISC[0]); d.c('loadstate %s' % os.path.join(ST, 'newgame.state')); d.run(4)
    check('battle: a battle', d.scene() == 2, 'scene %s' % d.scene())
    d.rewind(1); t0 = d.clock()
    for k in (CROSS, DOWN, CROSS, UP, CROSS, CIRCLE, CROSS): d.tap(k, 6, 40)
    t1 = d.clock(); d.same(); d.back(120); t2 = d.clock(); n, bad = d.same()
    check('battle: every state is the one that was taken', n >= 118 and bad == 0, '%d put together again, %d wrong' % (n, bad))
    check('battle: the clock went back with it', t0 < t2 < t1, '%s, %s, back to %s' % (t0, t1, t2))
    d.run(300); check('battle: it goes on', d.clock() - t2 >= 280 and d.scene() == 2, 'the clock %s' % d.clock())
    d.close()


def movie():
    d = R(); d.load(DISC[0]); d.rewind(1); on = False
    for _ in range(40):
        d.run(60)
        if d.u32(0x800AC734) == 0x00F001E0: on = True; break
    check('movie: the opening movie plays', on)
    d.run(120); seen = set()
    d.same(); d.back(60); n, bad = d.same()
    check('movie: every state is the one that was taken', n >= 58 and bad == 0, '%d put together again, %d wrong' % (n, bad))
    for _ in range(12): d.run(20); seen.add(d.frame()[3])
    check('movie: it plays on', len(seen) >= 9 and d.u32(0x800AC734) == 0x00F001E0, '%d of 12 pictures unlike' % len(seen))
    d.close()


def limits():
    d = R(); d.load(DISC[3]); s = os.path.join(ST, 'save1.state'); d.c('loadstate %s' % s)
    d.rewind(1, 1, 4); most = 0
    for _ in range(12): d.hold(UP, 20); d.hold(DOWN, 20); most = max(most, d.info()[1])
    i = d.info(); check('limits: inside 4 MB', most <= 4096 and i[0] > 4 and i[6] == 4, '%d KB at most, %d kept' % (most, i[0]))
    d.same(); d.back(30); n, bad = d.same()
    check('limits: still the states that were taken', n == 30 and bad == 0, '%d, %d wrong' % (n, bad))
    d.rewind(1, 2, 64); d.run(20); n0 = d.info()[0]; d.c('loadstate %s' % s)
    check('limits: a loaded state starts it again', n0 > 4 and d.info()[0] == 0, '%d kept before' % n0)
    d.run(20); n0 = d.info()[0]; d.c('reset')
    check('limits: a reset starts it again', n0 > 4 and d.info()[0] == 0, '%d kept before' % n0)
    d.run(20); d.back(4); check('limits: and it works after', d.info()[8] == 1 and d.same()[1] == 0)
    d.close()


for w in want: {'field': field, 'battle': battle, 'movie': movie, 'limits': limits}[w]()
print('ALL PASS' if OK and all(OK) else '%d FAILED' % OK.count(False))
sys.exit(0 if OK and all(OK) else 1)
