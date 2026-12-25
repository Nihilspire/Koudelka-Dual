"""Plays the real game in the driver: walks the leader about by the room's own floor, through its doors, and reads the signals
Link reads (0.14). A helper for the kd_*_test.py files; on its own it walks a list of rooms and prints what changes:
   KDROOT=~/.cache/koudelka-dual-build python3 -I tests/scripts/kd_walk.py STATE ROOM [ROOM...]      (save1, save2, new)

The floors are the kit's map (kdmap.js's kit/map.json), made once from the player's Disc 1 into KD_MAP (default
~/koudelka-work/map.json) by tests/kit/make_map.js. The game's directions follow the camera, so the walker learns which way
UP goes from the leader's own steps, and starts again when the camera changes. A ledge, a ladder and some doors want CROSS with
the direction, so CROSS goes with it wherever the leader gets stuck. Pictures are never kept.
"""
import heapq, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kd import *

STATES = {'save1': (3, 'save1.state'), 'save2': (2, 'save2.state'), 'new': (0, 'newgame.state'), 'title': (0, 'title.state')}
KEYS = [UP, UP | LEFT, LEFT, LEFT | DOWN, DOWN, DOWN | RIGHT, RIGHT, RIGHT | UP]       # each 45 degrees on from the last
CELL = 90
FLAGS = 0x801D93F0
def s32(v): return v - (1 << 32) if v is not None and v >= 1 << 31 else v
def s16(v): return v - 0x10000 if v is not None and v >= 0x8000 else v


def rooms():
    f = os.environ.get('KD_MAP') or os.path.join(WORK, 'map.json')
    if not os.path.exists(f): sys.exit('no map at %s: node tests/kit/make_map.js makes it' % f)
    return {int(k): v for k, v in json.load(open(f))['rooms'].items()}


class Floor:
    """A room's floor as squares on as many levels as it has (stairs wind over each other): which can be stood on, how near a
    wall each is, and the way from one place to a zone. The heights are the game's: y grows downward."""
    def __init__(s, room):
        s.tris = room['tris']; s.t3 = room['t3']; s.cells = {}; s.by = {}
        xs = [t[i] for t in s.t3 for i in (0, 3, 6)]; zs = [t[i] for t in s.t3 for i in (2, 5, 8)]
        for cx in range(min(xs) // CELL, max(xs) // CELL + 1):
            for cz in range(min(zs) // CELL, max(zs) // CELL + 1):
                lv = []
                for y, zone in s.under((cx + .5) * CELL, (cz + .5) * CELL):
                    o = next((l for l in lv if abs(l[0] - y) < 150), None)
                    if o is None: lv.append([y, zone])
                    elif zone and not o[1]: o[1] = zone                    # a zone lies over the plain floor
                for i, (y, zone) in enumerate(lv): s.cells[cx, cz, i] = (y, zone); s.by.setdefault((cx, cz), []).append((cx, cz, i))
        s.wall = {c: 0 for c in s.cells if len(list(s.near(c, False))) < 4}
        q = list(s.wall)
        for c in q:
            for n in s.near(c, False):
                if n not in s.wall: s.wall[n] = s.wall[c] + 1; q.append(n)

    def under(s, x, z):
        """(height, zone) of every walkable triangle over or under a place"""
        for x1, y1, z1, x2, y2, z2, x3, y3, z3, zone, flags, kind in s.t3:
            if flags & 0x8000: continue
            a, b, c = (x2 - x1) * (z - z1) - (z2 - z1) * (x - x1), (x3 - x2) * (z - z2) - (z3 - z2) * (x - x2), (x1 - x3) * (z - z3) - (z1 - z3) * (x - x3)
            n = a + b + c
            if n and ((a >= 0 and b >= 0 and c >= 0) or (a <= 0 and b <= 0 and c <= 0)): yield (y1 * b + y2 * c + y3 * a) / n, zone

    def near(s, c, corners=True):
        """the squares beside one that can be stepped to: at most a stair's height apart, no cutting a corner"""
        y = s.cells[c][0]
        side = lambda a, b: next((n for n in s.by.get((c[0] + a, c[1] + b), ()) if abs(s.cells[n][0] - y) < 260), None)
        four = {d: side(*d) for d in ((1, 0), (-1, 0), (0, 1), (0, -1))}
        for n in four.values():
            if n: yield n
        if corners:
            for a in (-1, 1):
                for b in (-1, 1):
                    if four[a, 0] and four[0, b]:
                        n = side(a, b)
                        if n: yield n

    def at(s, x, z, y=0):
        """the zone under a place at that height, or None off the floor"""
        u = sorted(s.under(x, z), key=lambda t: (abs(t[0] - y) > 150, not t[1], abs(t[0] - y)))
        return u[0][1] if u else None

    def way(s, frm, goal, avoid=()):
        """squares from a place (x, y, z) to the nearest one `goal(cell, zone)` is true of, keeping off the walls and the zones in avoid"""
        st = min(s.cells, key=lambda c: math.hypot((c[0] + .5) * CELL - frm[0], (c[1] + .5) * CELL - frm[2]) + 2 * abs(s.cells[c][0] - frm[1]))
        seen, h, back = {st: 0}, [(0, st)], {}
        while h:
            d, c = heapq.heappop(h)
            if d > seen[c]: continue
            if goal(c, s.cells[c][1]):
                out = [c]
                while c in back: c = back[c]; out.append(c)
                return [((a + .5) * CELL, (b + .5) * CELL) for a, b, i in reversed(out)]
            for n in s.near(c):
                if s.cells[n][1] in avoid: continue
                e = d + math.hypot(n[0] - c[0], n[1] - c[1]) * (1 + 6 / (1 + s.wall.get(n, 0)) ** 2)
                if e < seen.get(n, 1e18): seen[n] = e; back[n] = c; heapq.heappush(h, (e, n))
        return None


class Walk(D):
    def begin(s, name, first=None, **var):
        """starts a state (a name above, or a file). The drive's list is Disc 1 to 4 in order, as it was when the states were
        made: a state goes back to its disc by the place in the list, and with another disc in that place the game stops for
        good at the next thing it reads (seen here with save2 and the list 3, 1, 2, 4; MainActivity.discPlaces keeps the order).
        first: the state's disc (0-3), put in before it; without it the state is loaded twice, the second time with its disc in the
        drive (MainActivity.loadStateFile does both), or the game stands still for 11 seconds (kd_state_disc_test.py)"""
        for k, v in var.items(): s.c('var pcsx_rearmed_%s %s' % (k, v))
        st = STATES[name][1] if name in STATES else name
        s.load(DISC[0]); s.up = {}; s.rooms = rooms(); s.floors = {}
        for k in (1, 2, 3): s.c('appenddisc %s' % DISC[k])
        if first is None and name in STATES: first = STATES[name][0]
        if first: s.c('setdisc %d' % first)
        st = st if st.startswith('/') else os.path.join(WORK, 'states', st); at = s.c('discs')
        s.ok = s.c('loadstate %s' % st) == '1'
        if s.ok and s.c('discs') != at: s.ok = s.c('loadstate %s' % st) == '1'
        s.run(4); return s

    # ---- what the game says
    @property
    def A(s): return s.ptr(0x800AF470)
    @property
    def P(s): a = s.A; return s.ptr(a + 0x328) if a else None
    def lead(s): p = s.P; return s.ptr(p + 0xC0) if p else None
    def body(s): c = s.lead(); return s.ptr(c + 0x1B8) if c else None
    def pos(s): t = s.body(); return (s32(s.u32(t + 0x34)), s32(s.u32(t + 0x3C))) if t else None
    def tall(s): t = s.body(); return s32(s.u32(t + 0x38)) if t else 0
    def room(s): p = s.P; return s.u32(p + 0x14C) if p else None
    def cam(s): p = s.P; return s.u32(p + 0x168) if p else None
    def poke(s, a, v, n=4): s.c('poke %x %s' % (a, (v & ((1 << 8 * n) - 1)).to_bytes(n, 'little').hex()))
    def flag(s, n): return s.u8(FLAGS + (n >> 3)) >> (n & 7) & 1
    def setflag(s, n, on=1): a = FLAGS + (n >> 3); b = s.u8(a); s.poke(a, b | 1 << (n & 7) if on else b & ~(1 << (n & 7)), 1)
    def sig(s):
        """the signals, by name: see RAM-MAP.md, "Pointer paths" and "Scenes" """
        a, p = s.A, s.P
        if not a: return {'scene': None}
        r = {'scene': s.u32(a + 0x368), 'was': s32(s.u32(a + 0x374)), 'load': s.u32(a + 0x398), 'num': s.u32(a + 0x334), 'back': s.u32(a + 0x3AC),
             'end': s.u32(a + 0x338), 'movie': int(s.u32(0x800AC734) == 0x00F001E0), 'menus': s.u8(0x800AE630), 'msg': int(bool(s.u32(a + 0x4C0))),
             'fight': s.u32(a + 0x33C)}
        if p: r.update(room=s.u32(p + 0x14C), lead=s.u32(p + 0x1A4), lead2=s.u32(p + 0x1AC), event=s.u32(p + 0x150))
        return r
    def free(s):
        g = s.sig(); return g['scene'] == 1 and g['load'] != 1 and not g['menus'] and not g['movie'] and not g['msg']

    # ---- playing
    def hold(s, mask, frames): s.c('btn %x' % mask); s.run(frames); s.c('btn 0')
    def clear(s, tries=24):
        """answers or shuts whatever message is open (the one a loaded game starts on takes some 600 frames to go)"""
        for _ in range(tries):
            if s.free(): s.run(20); return s.free()
            s.tap(CROSS, 6, 60)
        return s.free()
    def watch(s, frames, step=4, press=None, every=60, until=None, hide=(), out=print):
        """runs on, printing each change of the signals; press: a button tapped every `every` frames; until(sig) ends it"""
        last, f, t = None, 0, 0
        while f < frames:
            if press and f >= t: s.tap(press, 4, 0); f += 4; t = f + every
            s.run(step); f += step; g = s.sig(); h = {k: v for k, v in g.items() if k not in hide}
            if h != last and out:
                d = {k: v for k, v in h.items()} if last is None else {k: '%s>%s' % (last.get(k), v) for k, v in h.items() if last.get(k) != v}
                out('   +%d  %s' % (f, ' '.join('%s=%s' % kv for kv in d.items())))
            last = h
            if until and until(g): return g
        return s.sig()
    def foes(s): return [q for q in (s.ptr(0x800AFA58 + 4 * i) for i in range(3)) if q]
    def win(s, frames=4000, step=30, out=None):
        """wins the battle that's on: every enemy's HP to 0 (the game finds them dead by itself within some seconds), then CROSS
        through what it shows after. True once the battle is over"""
        f = 0
        while f < frames:
            g = s.sig()
            if g['scene'] != 2: return True
            if g['load'] != 1:
                for q in s.foes():
                    if s.u16(q + 0x412): s.poke(q + 0x410, 0, 2)
            s.tap(CROSS, 5, step); f += step + 5
        return s.sig()['scene'] != 2
    def floor(s):
        r = s.room()
        if r not in s.floors: s.floors[r] = Floor(s.rooms[r])
        return s.floors[r]
    def toward(s, zone):
        """the direction to press for a zone, straight from where the leader stands"""
        p = s.pos(); q = min((((t[0] + t[2] + t[4]) / 3, (t[1] + t[3] + t[5]) / 3) for t in s.floor().tris if t[6] == zone), key=lambda c: math.hypot(c[0] - p[0], c[1] - p[1]))
        return round((math.atan2(q[1] - p[1], q[0] - p[0]) - s.up.get(s.cam(), 0)) / (math.pi / 4)) % 8
    def learn(s, fl, avoid=()):
        """which way UP goes under this camera: tries a direction for a moment, and the opposite one if that was a wall"""
        n = 0
        for k in (0, 4, 2, 6, 1, 5):
            cam, p = s.cam(), s.pos(); s.c('btn 0'); s.run(5); s.c('btn %x' % KEYS[k]); s.run(12); s.c('btn 0'); n += 17
            if not s.free() or s.cam() != cam: break
            q = s.pos()
            if math.hypot(q[0] - p[0], q[1] - p[1]) > 25: s.up[cam] = math.atan2(q[1] - p[1], q[0] - p[0]) - k * math.pi / 4; s.run(5); n += 5; break
        return n
    def go(s, goal, frames=3000, avoid=(), step=6):
        """walks to a zone's number or a place (x, z); True when there, or when the game took over (a door, a scene, a fight)"""
        room, fl, f, stuck, turn = s.room(), s.floor(), 0, 0, 0
        near = (lambda c, z: z == goal) if isinstance(goal, int) else (lambda c, z: abs((c[0] + .5) * CELL - goal[0]) <= CELL and abs((c[1] + .5) * CELL - goal[1]) <= CELL)
        while f < frames:
            if not s.free() or s.room() != room: s.c('btn 0'); return True
            if s.u32(s.P + 0x1A4): s.c('btn 0'); s.run(6); f += 6; stuck = turn = 0; continue      # the game is moving the leader, or changing the view
            p = s.pos(); path = fl.way((p[0], s.tall(), p[1]), near, avoid)
            if not path: s.c('btn 0'); return False
            if len(path) <= 1 and not isinstance(goal, int): s.c('btn 0'); return True
            aim = path[min(len(path) - 1, 3)]
            if len(path) <= 2 and isinstance(goal, int): aim = min(((sum(t[0:6:2]) / 3, sum(t[1:6:2]) / 3) for t in fl.tris if t[6] == goal), key=lambda q: math.hypot(q[0] - p[0], q[1] - p[1]))
            cam = s.cam(); want = math.atan2(aim[1] - p[1], aim[0] - p[0])
            if cam not in s.up:
                f += s.learn(fl, avoid)
                if cam not in s.up: stuck += 1
                continue
            up = s.up[cam]; k = round((want - up) / (math.pi / 4)) % 8
            if turn: k = (k + (turn if turn % 2 else -turn)) % 8
            s.c('btn %x' % (KEYS[k] | (CROSS if stuck % 2 else 0))); s.run(step); f += step
            if stuck % 2: s.c('btn %x' % KEYS[k]); s.run(20); f += 20
            q = s.pos(); far = math.hypot(q[0] - p[0], q[1] - p[1])
            if far > step * 4 and s.cam() == cam:
                if not turn and abs(math.remainder(math.atan2(q[1] - p[1], q[0] - p[0]) - up - k * math.pi / 4, 2 * math.pi)) > 1.2 and far > step * 12: s.up.pop(cam, None)   # not the way it was meant to go: learn again
                stuck = 0; turn = max(0, turn - 1)
            else:
                stuck += 1
                if stuck > 1: turn = turn % 4 + 1; s.c('btn 0'); s.run(4); f += 4           # a direction pressed again too soon is ignored
                if stuck > 12: s.up.pop(cam, None); stuck = 0
        s.c('btn 0'); return False
    def door(s, to, frames=3000, press=CROSS):
        """walks to the exit for room `to` and through it; the room it's in after"""
        e = next((e for e in s.rooms[s.room()]['exits'] if to in e['to']), None)
        if not e: return s.room()
        here = s.room(); s.go(e['zone'], frames, avoid=tuple(x['zone'] for x in s.rooms[here]['exits'] if x['zone'] != e['zone']))
        for _ in range(20):
            if s.room() != here and s.sig()['load'] != 1: break
            if s.free() and press: s.tap(press | KEYS[s.toward(e['zone'])], 6, 24)
            else: s.run(30)
        for _ in range(40):
            if s.sig()['load'] != 1: break
            s.run(15)
        return s.room()


if __name__ == '__main__':
    d = Walk().begin(sys.argv[1]); d.clear(); print('room', d.room(), 'at', d.pos(), d.sig())
    for r in sys.argv[2:]: print('to', r, '->', d.door(int(r)), 'at', d.pos(), d.sig(), flush=True)
    d.close()
