"""WIDESCREEN in the real game, in the driver (0.25): which pictures are wide, where that changes, and that the game itself never notices.
   KDROOT=~/.cache/koudelka-dual-build python3 tests/scripts/kd_wide_test.py [title] [disc] [fight] [over] [rule] [same] [rewind] [hires]      (all by default; each 5 to 50 seconds)

  title   from power-on: the game's own shape up to the title, the movie too; the title wide, black at its left and its painting going on at its right;
          NEW GAME's way into the first fight
  disc    CONTINUE: its screens, and the one that waits for a disc, wide; the right disc in, and the room it leads to is 4:3
  fight   a fight: its sides are drawn and go on where the picture ends; won, and back in the room, 4:3; into the next one. The shape changes while it's black
  over    GAME OVER, and the credits after the last movie: wide, with black sides
  rule    the rule itself (psxlink.c, wide_kind): a room's own words for scene, loading and number written over, one after another
  same    two games side by side, one with WIDESCREEN off and one with it on, the same buttons: the same RAM, the same saved states (video memory and the
          processor in them), and the middle of the wide picture is the other's whole picture, dot for dot
  rewind  REWIND brings the sides back with the picture, and a state loaded in a fight has them again at once
  hires   with HIGH-RES 3D on, a fight is 428 x 240 while WIDESCREEN is on, and everything else in twice the dots

What the sides hold, piece by piece, is tests/wide's. Pictures are only measured here, never kept."""
import os, random, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kd_walk import *

OK = []
def check(n, c, x=''): OK.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n, '' if c else x, flush=True)
CARD = os.path.join(WORK, 'saves', 'koudelka.1071.mcd')
OFF, FIGHT, TITLE, BLACK = range(4)                     # kd_wide.h
S = 54                                                  # columns a side, of 428
light = lambda p: round(float((p.astype(float) @ (.299, .587, .114)).mean()), 1) if p.size else 0.


class G(Walk):
    def __init__(s, wide=428, **var):
        super().__init__(); s.c('wide %d' % wide)
        for k, v in var.items(): s.c('var pcsx_rearmed_%s %s' % (k, v))
    def boot(s, card=False):
        s.up = {}; srm = os.path.join(s.save, 'card.srm')
        if card: shutil.copyfile(CARD, srm)
        s.load(DISC[0], srm); [s.c('appenddisc %s' % DISC[k]) for k in (1, 2, 3)]; return s
    def begin(s, name, **k): return super().begin(name if name in STATES else name + '.state', **k)
    def pic(s):
        f = os.path.join(s.tmp, 'p.ppm'); w, h = [int(x) for x in s.c('shot ' + f).split()]
        with open(f, 'rb') as fh: b = fh.read()
        os.remove(f); return np.frombuffer(b[len(b) - w * h * 3:], np.uint8).reshape(h, w, 3)
    def info(s): return [int(x) for x in s.c('wide').split()]              # room, kind, columns beside the last picture
    def raw(s):
        f = os.path.join(s.tmp, 's'); s.c('statebytes ' + f)
        with open(f, 'rb') as fh: b = fh.read()
        os.remove(f); return b
    def log(s, frames, press=0, every=40, until=None, look=True):
        """runs on a frame at a time. s.turns gets each change of the picture's shape: (frame, what it was, what it is, the light of the last pictures before and the first after, the signals then)"""
        for i in range(frames):
            if press and i % every == 0: s.c('btn %x' % press)
            if press and i % every == 5: s.c('btn 0')
            s.run(1); s.f += 1; p = s.pic(); side = s.info()[2]; l = light(p[:, side // 2:p.shape[1] - side // 2]); now = p.shape[1::-1]
            if s.last and now != s.last[0]: s.turns.append([s.f, s.last[0], now, s.last[1], l, s.sig()])
            elif s.turns and s.f - s.turns[-1][0] < 3: s.turns[-1][4] = max(s.turns[-1][4], l)
            s.last = (now, max(l, s.last[2]) if s.last and s.last[0] == now else l, l); s.seen.add(now)
            if until and until(): break
        s.c('btn 0'); return s
    def lit(s, most=400):
        """runs on until there is something to see"""
        for _ in range(most // 10):
            if light(s.pic()) > 3: break
            s.run(10)
        return s.pic()
    def fresh(s): s.f = 0; s.last = None; s.turns = []; s.seen = set(); return s
    def hp(s, who, v):
        for q in s.foes() if who == 'foes' else [q for q in (s.ptr(s.P + 0xC0 + 4 * i) for i in range(3)) if q]:
            if s.u16(q + 0x412): s.poke(q + 0x410, v if v >= 0 else s.u16(q + 0x412), 2)


def sides(p): return light(p[:, :S]), light(p[:, S:S + 320]), light(p[:, S + 320:])
def dark(turns): return all(max(a, b) < 1 for _, _, _, a, b, _ in turns)
def short(turns): return [(f, '%dx%d to %dx%d' % (*a, *b), x, y, g.get('scene'), g.get('load')) for f, a, b, x, y, g in turns]


def title():
    d = G().boot().fresh(); d.run(190); d.f = 190; d.log(1100); g = d.sig()
    check('from power-on into the opening movie: never wide, though the title\'s scene is there before it, with a second of black', (428, 240) not in d.seen and g['scene'] == 0 and g['movie'] and len(d.seen) >= 2, (d.seen, g))
    d.turns = []; d.log(110, START, 400); t = d.turns
    check('the movie cut off: the title is wide from its first picture on, a black one', len(t) == 1 and t[0][1:3] == [(320, 240), (428, 240)] and t[0][4] < 1 and d.info()[1] == TITLE, (d.info(), short(t)))
    d.log(150); p = d.pic(); l, m, r = sides(p); near, far = light(p[:, S + 320:S + 330]), light(p[:, -8:]); check('its left side is black, its painting goes on at the right and fades out', p.shape == (240, 428, 3) and not p[:, :S].any() and m > 10 and near > 1 and far < near / 3, (p.shape, l, m, r, near, far))
    o = G(0).boot().fresh(); o.run(d.f); q = o.pic()                        # the same run with WIDESCREEN off needs the same buttons: compared below, in `same`
    check('with WIDESCREEN off the title is 320 wide', q.shape[1] == 320 and o.info()[1:] == [OFF, 0], (q.shape, o.info())); o.close()
    d.turns = []; d.log(700, CROSS, 60, lambda: d.sig()['scene'] == 2 and d.sig()['load'] != 1 and d.info()[2] and light(d.pic()) > 2); t = d.turns
    check('NEW GAME, and its movie skipped: every change of shape is in the black', dark(t) and t, short(t)); d.close()


def disc():
    d = G().boot(True).fresh(); d.run(1400); d.tap(START, 6, 400); d.tap(START, 6, 200); d.tap(RIGHT, 6, 150); shapes = set(); k = set()
    for _ in range(9):                                                       # the card's list, a save, YES
        d.tap(CROSS, 6, 120); g = d.sig(); shapes.add(d.pic().shape[:2]); k.add((g['scene'], d.info()[1]))
        if g['menus'] == 0 and _ > 2: break
    d.run(300); p = d.pic(); l, m, r = sides(p); g = d.sig()
    check('CONTINUE\'s screens are wide', shapes == {(240, 428)} and k == {(0, TITLE)}, (shapes, k))
    check('the one that waits for a disc: both sides from its own painting, darker outward', g['scene'] == 0 and l > 5 and r > 5 and light(p[:, 44:S]) > 1.3 * light(p[:, :10]) and light(p[:, S + 320:S + 330]) > 1.3 * light(p[:, -10:]), (g['scene'], l, m, r))
    d.c('setdisc 3'); d.log(900, 0, 40, lambda: d.sig()['scene'] == 1); d.log(420); t = d.turns
    check('the right disc in: 4:3 from then on, and the change is in the black', len(t) == 1 and t[0][2] == (320, 240) and dark(t) and d.sig()['scene'] == 1, short(t))
    d.clear(); p = d.lit(); check('the room is 4:3', p.shape == (240, 320, 3) and d.info()[1:] == [OFF, 0] and light(p) > 3, (p.shape, d.info(), light(p))); d.close()


def seam(p, x):
    """how much more the picture jumps between columns x - 1 and x than between the columns beside them"""
    p = p.astype(int); j = lambda c: np.abs(p[:, c] - p[:, c - 1]).sum(-1).mean(); return j(x) / max(.5, np.mean([j(c) for c in (x - 4, x - 3, x - 2, x + 2, x + 3, x + 4)]))


def fight():
    d = G().begin('rnd81'); d.fresh(); n = one = two = 0; jump = []; d.run(200)
    for i in range(30):                                                      # a look every second or so, menus and attacks among them, nobody dies
        d.hp('foes', -1); d.hp('party', -1); d.tap((CROSS, CROSS, DOWN, CROSS, RIGHT, CROSS, UP)[i % 7], 4, 40); p = d.pic(); l, m, r = sides(p)
        if p.shape != (240, 428, 3) or d.sig()['scene'] != 2: continue
        n += 1; one += max(l, r) > 2; two += min(l, r) > 1; jump += [seam(p, S), seam(p, S + 320)]
    print('   %d looks: something at either side in %d, at both in %d; over the old edges the picture steps %.2f times as much as beside them, %.2f at the most' % (n, one, two, np.mean(jump), max(jump)))
    check('a fight is wide, and something is drawn at its sides', n >= 29 and one == n and two >= n * .8, (n, one, two))
    check('the picture goes on over its old edges without a step', np.mean(jump) < 1.35 and np.median(jump) < 1.3, 'mean %.2f, median %.2f, most %.2f' % (np.mean(jump), np.median(jump), max(jump)))
    d.turns = []; d.last = None; gone = 0
    for _ in range(90):                                                      # won, and what it shows after
        g = d.sig()
        if g['scene'] == 1 and g['load'] != 1: break
        if g['scene'] == 2 and g['load'] != 1: d.hp('foes', 0)
        d.log(40, CROSS)
    d.log(60); t = list(d.turns); check('won: wide to the end of it, then 4:3, and the change is in the black', len(t) == 1 and t[0][1:3] == [(428, 240), (320, 240)] and dark(t), short(t))
    d.clear(); p = d.lit(); check('the room after it is 4:3', d.sig()['scene'] == 1 and p.shape == (240, 320, 3) and light(p) > 3, (d.sig(), p.shape, light(p)))
    d.turns = []
    for i in range(60):                                                      # about the room until the next one comes
        g = d.sig()
        if g['scene'] == 2: break
        if d.free(): d.poke(d.lead() + 0x218, 1, 4); d.c('btn %x' % KEYS[i * 3 % 8]); d.log(12); d.c('btn 0')
        else: d.log(20, CROSS)
    early = len(d.turns); d.log(450, 0, 40, lambda: len(d.turns) > 0 and d.f - d.turns[-1][0] > 60); t = d.turns
    check('into the next one: the room fades out in 4:3, and it is wide from the black on', early == 0 and len(t) == 1 and t[0][2] == (428, 240) and dark(t) and d.sig()['scene'] == 2, (early, short(t)))
    up = False
    for _ in range(40):                                                      # its opening lays the room's picture turned over the new one
        d.run(6); l, m, r = sides(d.pic())
        if m > 15: up = up or (l > 3 and r > 3)
    check('its opening has both sides too', up, (l, m, r)); d.close()


def over():
    d = G().begin('rnd81'); d.fresh(); d.run(60)
    for _ in range(100):
        g = d.sig()
        if g['scene'] == 5 and g['load'] != 1 and light(d.pic()) > 5: break
        if g['scene'] == 2 and g['load'] != 1: d.hp('party', 0)
        d.log(40, CROSS if g['scene'] != 5 else 0)
    p = d.pic(); check('GAME OVER: wide, its sides black', d.sig()['scene'] == 5 and p.shape == (240, 428, 3) and light(p) > 5 and not p[:, :S].any() and not p[:, S + 320:].any(), (d.sig(), p.shape, sides(p)))
    check('and from the fight to there the shape never changes, not even while it loads', not d.turns, short(d.turns)); d.close()
    d = G().begin('end_won'); d.fresh(); film = d.pic().shape[:2]
    for _ in range(90):
        g = d.sig()
        if g['scene'] == 4 and g['num'] == 22 and light(d.pic()) > 1: break
        d.log(30, START, 30)
    p = d.pic(); g = d.sig(); check('the movie after the last fight is 4:3, the credits after it wide with black sides', film == (240, 320) and g['scene'] == 4 and p.shape == (240, 428, 3) and light(p) > 1 and not p[:, :S].any() and not p[:, S + 320:].any(), (film, g, p.shape, sides(p)))
    d.close()


def rule():
    d = G().begin('save1'); d.run(30); a = d.A; bad = []
    def ask(scene, load, num=0):
        for o, v in ((0x368, scene), (0x398, load), (0x334, num)): d.poke(a + o, v)
        d.run(1); return d.info()[1]
    for scene, load, num, want, what in ((1, 2, 0, OFF, 'a room'), (4, 2, 3, OFF, 'a story scene'), (4, 1, 22, OFF, 'the credits, loading after one'), (4, 2, 22, BLACK, 'the credits'), (4, 1, 22, BLACK, 'loading, after a wide one'), (4, 2, 21, OFF, 'the scene before them'),
            (2, 1, 0, OFF, 'a fight, loading'), (2, 2, 0, FIGHT, 'a fight'), (5, 1, 0, BLACK, 'GAME OVER, loading after it'), (0, 1, 0, TITLE, 'the title after that'), (2, 1, 0, OFF, 'a fight, loading after the title'), (3, 2, 19, OFF, 'a movie'), (0, 1, 0, OFF, 'the title, loading after a movie'),
            (5, 1, 0, OFF, 'the end, loading after one'), (5, 2, 1, BLACK, 'THE END'), (0xFFFFFFFF, 0, 0, OFF, 'power-on')):
        k = ask(scene, load, num)
        if k != want: bad.append((what, k))
    check('which scene is wide, and while which one loads', not bad, bad); bad = []
    for v in (0, 0x1000, 0x801FFFF0, 0xFFFFFFFF, a & 0x1FFFFF, a + 0x200000, a + 2):      # the last ones lead to the same words by a wrong address, and to the like by a crooked one
        if ask(2, 2) != FIGHT: bad.append('a fight')
        if v == a + 2: [d.poke(v + o, 2) for o in (0x368, 0x398)]
        d.poke(0x800AF470, v); d.run(1)
        if d.info()[1] != OFF: bad.append(hex(v))
        d.poke(0x800AF470, a)
    check('and with no scene to read, none', not bad, bad); d.close()


def same():
    R_ = random.Random(25); K = (CROSS, CROSS, CROSS, DOWN, RIGHT, LEFT, UP, TRIANGLE, CIRCLE)
    for st, rounds, least in (('rnd81', 16, 15), ('newgame', 16, 15), ('last_fight', 14, 6), ('title', 10, 3), ('save1', 10, 0)):
        a, b = [G(w, drc_thread='disabled') for w in (0, 428)]; [x.begin(st) for x in (a, b)]; bad = []; wide = 0      # a device's core compiles the game's code on a thread of its own, and no two runs are the same with it
        for i in range(rounds):
            k, n = R_.choice(K), R_.randrange(8, 50); [x.tap(k, 4, n) for x in (a, b)]; p, q = a.pic(), b.pic(); w = q.shape[1] == 428; wide += w
            if a.c('ramhash') != b.c('ramhash'): bad.append((i, 'RAM'))
            if a.raw() != b.raw(): bad.append((i, 'state'))
            if p.shape[1] != 320 or not (p == (q[:, S:S + 320] if w else q)).all(): bad.append((i, 'picture'))
        check('%s: the game runs the same with WIDESCREEN on and off%s' % (st, ', and the middle is the 4:3 picture' if least else ''), not bad and wide >= least and (wide or not least), (bad[:5], wide)); a.close(); b.close()


def rewind():
    d = G().begin('rnd81'); d.run(200); d.c('rewind 1 2 64'); h = {}; order = []
    for i in range(160):
        if i % 50 == 0: d.c('btn %x' % CROSS)
        if i % 50 == 5: d.c('btn 0')
        d.run(1); p = d.pic(); k = hash(p.tobytes()); order.append(k); h.setdefault(k, i)
    d.c('btn 0'); d.c('rwcheck'); d.c('rwhold 1'); back = []
    for _ in range(60): d.run(1); back.append(d.pic())
    d.c('rwhold 0'); n, bad = [int(x) for x in d.c('rwcheck').split()]; at = [h.get(hash(p.tobytes())) for p in back]
    check('REWIND in a fight: every picture on the way back is one seen on the way there, sides and all', None not in at and all(p.shape[1] == 428 for p in back) and at[0] > 130 and at[-1] < 60 and all(x >= y for x, y in zip(at, at[1:])), at)
    check('and every state is the one that was taken', n >= 58 and bad == 0, (n, bad)); check('their sides aren\'t black', all(sides(p)[0] > .5 and sides(p)[2] > .5 for p in back), [sides(p) for p in back[:3]])
    d.c('wide 0'); d.run(1); w = d.pic().shape[1]; d.c('wide 428'); d.c('rwhold 1'); p = []
    for _ in range(3): d.run(1); p.append(d.pic())
    d.c('rwhold 0'); check('the same right after WIDESCREEN was off for a moment', w == 320 and all(hash(q.tobytes()) in h for q in p), (w, [sides(q) for q in p]))
    kb = d.c('rwinfo').split()
    f = os.path.join(d.tmp, 'x.state'); d.run(40); d.c('save ' + f); d.run(100); d.c('loadstate ' + f); n = 0
    while n < 30 and not (d.pic().shape[1] == 428 and sides(d.pic())[0] > .5): d.run(1); n += 1
    check('a state loaded in a fight has its sides within a few pictures', n <= 6, n); first = []
    for more in (100, 37): d.run(more); d.c('loadstate ' + f); d.run(1); first.append(d.pic())
    check('and nothing beside it of what ran before the load', first[0].shape == first[1].shape == (240, 428, 3) and (first[0] == first[1]).all(), [sides(p) for p in first])
    d.close(); kb = []
    for w in (0, 428):
        o = G(w).begin('rnd81'); o.run(200); o.c('rewind 1 2 64'); o.run(160); i = o.c('rwinfo').split(); kb.append(int(i[1]) / max(1, int(i[0]))); o.close()
    print('   a state kept for REWIND takes %.0f KB, %.0f with the sides' % tuple(kb)); check('the sides make REWIND\'s history little longer', kb[1] < kb[0] * 1.25 + 4, kb)


def hires():
    d = G(neon_enhancement_enable='enabled').begin('rnd81'); d.run(200); p = d.pic(); check('HIGH-RES 3D and WIDESCREEN: a fight is 428 x 240', p.shape == (240, 428, 3) and min(sides(p)) > 2, (p.shape, sides(p)))
    d.c('wide 0'); d.run(8); p = d.pic(); check('WIDESCREEN off while it runs: the fight in twice the dots', p.shape == (480, 640, 3) and light(p) > 3, (p.shape, light(p)))
    d.c('wide 428'); d.run(8); p = d.pic(); check('and on again', p.shape == (240, 428, 3) and min(sides(p)) > .5, (p.shape, sides(p))); d.win(); d.clear(); p = d.lit()
    check('the room in twice the dots, as without WIDESCREEN', d.sig()['scene'] == 1 and p.shape == (480, 640, 3) and light(p) > 3, (d.sig(), p.shape, light(p))); d.close()


want = sys.argv[1:] or ['title', 'disc', 'fight', 'over', 'rule', 'same', 'rewind', 'hires']
for w in want: {'title': title, 'disc': disc, 'fight': fight, 'over': over, 'rule': rule, 'same': same, 'rewind': rewind, 'hires': hires}[w]()
print('ALL PASS' if OK and all(OK) else '%d FAILED' % OK.count(False))
sys.exit(0 if OK and all(OK) else 1)
