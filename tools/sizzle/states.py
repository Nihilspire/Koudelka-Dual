"""tools/sizzle: the states the takes start from: python3 states.py base, then the others, which can go side by side: red nave wash bag, tunnel bridge hall outer phone lab music wall fight credits.
They are made from ~/koudelka-work/states/save2.state, a copy of a save late in the game, and go to KD_SHOOT/states. All that is staged is written to the
copied memory only; rooms, flags and things are numbers, and a thing's name comes from the kit.
   base   out of the save's room into 81. Its door to 83 is the front door to everywhere: send() tells it, in memory, where another room's door leads
   red    9 > 6, the story at step 15, the locked door's key in the bag: red0 as the room comes in (map), red_s further in (one)
   nave   50 > 52, the story at step 20, the thing that lies there back on the floor: rel (next)
   wash   9 > 10: wsh (party)
   bag    26 > 28 with the save's own story and bag, nothing moved: bag (items)
   The second batch, all with the save's own story and bag:
   tunnel 29 > 30: tun (coming)      bridge 65 > 66: bri (fast)        hall 38 > 39: hal (lives)       outer 84 > 86: out (tour)      phone 70 > 71: pho (diary)
   lab    74 > 75: lab (cards)       music  45 > 43: mus (far)         wall 87 > 88: wal (around, saves)
   fight  ~/koudelka-work/states/rnd81.state, a random fight, played and won: fgt its first turn (spoils), lvl the level-up page it brings (level)
   credits  ~/koudelka-work/states/end_won.state, the last movie, played on into the game's own credits: crd (credits)
The next random fight is put 1400 to 2000 steps off in all the rooms."""
import json, math, os, struct, subprocess, sys, time
KDROOT = os.environ.setdefault('KDROOT', os.path.expanduser('~/.cache/koudelka-dual-sizzle')); SHOOT = os.environ.get('KD_SHOOT') or os.path.expanduser('~/kd-sizzle')
KIT = (os.environ.get('KD_APPDIR') or os.path.expanduser('~/.cache/kd-sizzle-app')) + '/kit'
sys.path.insert(0, KDROOT + '/tests/scripts')
from kd_walk import *                                                                                  # noqa: E402,F403
OUT = SHOOT + '/states/'
LATE = (102, 125, 126, 135, 91, 92)                                                                    # things of the end of the story, out of the bag where the story is put back
_doors = {}


def doors():
    """every "go to a room" call of the rooms' own scripts, read off the player's disc by doors.js"""
    if not _doors: _doors.update(json.load(open(SHOOT + '/doors.json')))
    return _doors


# ---------------------------------------------------------------- walking
def rest(w, a=40, b=20):
    """until the leader is free: a message closed, an event over. False in a fight"""
    for k in range(6):
        w.run(a)
        if w.sig()['scene'] == 2: return False
        if not w.free(): w.clear(16)
        w.run(b)
        if w.free(): return True
    return False


def steer(w, goal, up, frames=900, avoid=(), look=5, step=2, stop=None, keep=.5, ledge=False):
    """walks the leader without a stop, eight ways, as a thumb would. goal: a zone or (x, z). up: which way UP goes, by camera (the walker finds the others out).
    True when there. keep: how much nearer (in eighths of a turn) another way must be before the pad changes. ledge: CROSS with the pad where something holds the leader up"""
    fl = w.floor(); room = w.room(); near = (lambda c, z: z == goal) if isinstance(goal, int) else (lambda c, z: abs((c[0] + .5) * CELL - goal[0]) <= CELL and abs((c[1] + .5) * CELL - goal[1]) <= CELL)
    k = None; f = 0; path = None; was = None; held = 0
    while f < frames:
        if not w.free() or w.room() != room: w.c('btn 0'); return True
        if stop and stop(w): return True
        p = w.pos()
        if f % 8 == 0 or path is None: path = fl.way((p[0], w.tall(), p[1]), near, avoid)
        if not path: w.c('btn 0'); return False
        if len(path) <= 1: return True
        while len(path) > 2 and math.hypot(path[0][0] - p[0], path[0][1] - p[1]) < CELL * 1.2: path = path[1:]
        aim = path[min(len(path) - 1, look)]; a = up.get(w.cam())
        if a is None: w.c('btn 0'); w.run(4); f += 4; w.learn(fl, avoid); up.update(w.up); continue
        want = (math.atan2(aim[1] - p[1], aim[0] - p[0]) - a) / (math.pi / 4); n = round(want) % 8
        if k is None or abs(math.remainder(want - k, 8)) > keep + .12: k = n
        held = held + step if ledge and p == was else 0; was = p
        w.c('btn %x' % (KEYS[k] | CROSS if held % 12 >= 8 else KEYS[k])); w.run(step); f += step
    w.c('btn 0'); return False


# ---------------------------------------------------------------- to any room, by the front door
def live(w):
    """where the running copy of this room's script is: its code as on the disc, its data right after (without the length word), its addresses made absolute"""
    D = doors(); m = w.read(0x80000000, 0x200000); b = D['base'][str(w.room())]; mine = [d for d in D['doors'] if d['from'] == w.room()]; d = next(d for d in mine if d['id'] == 12); out = []
    pat = b''.join(b'\x17' + struct.pack('<i', v) for v in d['args'][:-1]); i = m.find(pat)
    while i >= 0:
        base = i - (d['pos'][0] - 1); at = struct.unpack_from('<I', m, i + len(pat) + 1)[0] - 0x80000000 - (base + b['data'] - 4)
        if m[i + len(pat)] == 0x24 and 0 <= at < 0x4000 and m[base + b['data'] - 4 + at:][:len(d['args'][-1])] == d['args'][-1].encode(): out.append(base)
        i = m.find(pat, i + 1)
    own = [abs(p) - 1 for d in mine for p in d['pos']]; out = [o for o in out if all(m[o + p] in (0x17, 0x24) for p in own)]     # every door call of the room in its place
    assert len(out) == 1, [hex(x) for x in out]; return out[0], b


def send(w, frm, to, old=83):
    """borrow FROM's door to TO: every call of this room that goes to `old` gets the other's arguments"""
    D = doors(); a = next(d for d in D['doors'] if d['from'] == frm and d['id'] == 15 and d['args'][7] == to)['args']
    base, b = live(w); name = a[10].encode() + b'\0'; at = 0x80000000 + base + b['spare'][0] - 4; assert len(name) <= b['spare'][1], b['spare']; w.c('poke %x %s' % (at, name.hex()))
    for d in D['doors']:
        if d['from'] != w.room() or d['id'] not in (12, 15) or d['args'][7 if d['id'] == 15 else 3] != old: continue
        for v, p in zip(a if d['id'] == 15 else a[4:], d['pos']): w.poke(0x80000000 + base + abs(p), at if isinstance(v, str) else v if p > 0 else -v, 4)


def arrive(frm, to, tag, src='a81', steps=2000):
    """TAG0 as room TO fades in, come from FROM, and TAG once the leader is free there. steps: how far off the next fight is"""
    w = Walk().begin(OUT + src + '.state', first=2); rest(w); send(w, frm, to); seen = w.rooms[to].get('seen')
    if seen is not None: w.setflag(seen if isinstance(seen, int) else seen[0], 1)                       # or the place's name comes up first
    w.poke(w.lead() + 0x218, steps, 4); w.c('btn 0'); t = 0
    if w.cam() not in w.up: w.learn(w.floor())
    k = KEYS[w.toward(4)]
    while w.u32(0x800AF410) < 3 and t < 400: w.c('btn %x' % (CROSS | k if t % 24 < 4 else k)); w.run(2); t += 2
    w.c('btn 0')
    while w.room() != to and t < 700: w.run(1); t += 1
    w.poke(w.lead() + 0x218, steps, 4); w.c('save %s%s0.state' % (OUT, tag)); n = 0
    while not (w.free() and w.u32(w.P + 0x1A4) == 0 and w.u32(0x800AF410) in (0, 1)) and n < 200: w.run(1); n += 1
    if w.sig()['msg']: w.clear(16); w.run(20); w.poke(w.lead() + 0x218, steps, 4)                       # the place's name, on coming in from another part
    w.c('save %s%s.state' % (OUT, tag)); print('%s: room %s at %s, free %s, message %s, light %.0f' % (tag, w.room(), w.pos(), w.free(), w.sig()['msg'], w.lum()), flush=True); w.close()


# ---------------------------------------------------------------- the story and the bag of the copy
def stage(w, i, rooms_seen, off=(), on=()):
    """the story at step i of guide.js (i steps done, the next is NEXT): what's done, the bosses, the rooms seen and the things taken, as a player there has them"""
    G = json.loads(subprocess.check_output(['node', '-e', 'const g=require(process.argv[1]);process.stdout.write(JSON.stringify({s:g.STEPS,b:g.BOSSES}))', KDROOT + '/app/assets/link/guide.js'])); yes, no = set(), set()
    for k, s in enumerate(G['s']): (yes if k < i else no).update(set(s['f']) | ({s['key']} if s.get('key') else set()) | {x[0] for x in s.get('need', [])})
    seen = set(rooms_seen); past = {s['r'] for s in G['s'][:i]}
    for f, r in G['b']: (yes if r in past else no).add(f)
    for id_, m in w.rooms.items():
        if m.get('seen') is not None: (yes if id_ in seen else no).add(m['seen'])
        if id_ not in seen: no.update(t['f'] for t in m['items'])
    no -= yes; yes |= set(on); no |= set(off); yes -= set(off); no -= set(on)
    for n in yes: w.setflag(n, 1)
    for n in no: w.setflag(n, 0)


def bag(w):
    """[place from 1, id, name, count, who wears it (1 to 3)] of everything carried: 48 ordinary places, and from 49 on the letters and diaries"""
    at = w.ptr(0x800B4DD0) + 0x224; b = w.read(at, 0x94 * 100); half = lambda q: b[q] | b[q + 1] << 8
    return [(k // 0x94 + 1, half(k + 0x8e), b[k + 0x1e:k + 0x3a].split(b'\0')[0].decode('latin1'), half(k + 0x8c) & 255, b[k + 0x1a]) for k in range(0, 0x94 * 100, 0x94) if b[k + 0x18]]


def drop(w, ids):
    """things out of the bag: type, count and number to 0 (RAM-MAP)"""
    at = w.ptr(0x800B4DD0) + 0x224
    for k, id_, *x in bag(w):
        if id_ in ids:
            for o in (0x18, 0x8c, 0x8e): w.poke(at + (k - 1) * 0x94 + o, 0, 2)


def give(w, id_):
    """a story thing into the first empty place, made after another one of its kind"""
    at = w.ptr(0x800B4DD0) + 0x224; b = w.read(at, 0x94 * 100); rec = lambda k: bytearray(b[k * 0x94:(k + 1) * 0x94]); r = next(rec(k) for k in range(100) if rec(k)[0x18] == 4 and rec(k)[0x8e] >= 100)
    k = next(k for k in range(100) if not rec(k)[0x18] and not rec(k)[0x8e]); r[0x1b] = r[0x8e] = id_; r[0x8f] = 0
    r[0x1e:0x3a] = json.load(open(KIT + '/manifest.json'))['items'][str(id_)].replace(' ', '_').encode().ljust(0x1c, b'\0'); w.c('poke %x %s' % (at + k * 0x94, bytes(r).hex()))


# ---------------------------------------------------------------- the states
EARLY = set(range(0, 51)) - {21, 22, 26, 27}


def s_base():
    w = Walk().begin(WORK + '/states/save2.state', first=2); rest(w, 50, 30)
    for k in range(10):
        if w.sig()['scene'] == 2: w.win(); w.watch(900, step=10, out=None, until=lambda g: w.free())
        ok = rest(w, 50, 30)
        if w.room() == 81 and ok: break
        if ok:
            here = w.room(); w.go(next(e for e in w.rooms[here]['exits'] if 81 in e['to'])['zone'], frames=200)
            if w.room() == here and w.free(): w.door(81)
            w.run(40)
    assert w.room() == 81, w.room(); w.c('save %sa81.state' % OUT); print('a81: room', w.room(), 'at', w.pos(), 'free', w.free()); w.close()


def s_red():
    w = Walk().begin(OUT + 'a81.state', first=2); rest(w); give(w, 110); stage(w, 15, set(range(0, 20)) | {20, 23, 24, 25} | set(range(28, 40)), off=(155, 222), on=(167, 163)); w.c('save %skey_red.state' % OUT); w.close()
    arrive(9, 6, 'red', src='key_red')
    w = Walk().begin(OUT + 'red.state', first=2); w.run(4); drop(w, LATE); w.poke(w.lead() + 0x10C, 0, 1); w.poke(w.lead() + 0x218, 1400, 4)      # +0x10C: fights on hold (no, so Link shows its bar), +0x218: steps to the next
    ok = steer(w, (-1000, 600), {51426: 1.5708}, avoid=(1, 2, 83), frames=300); w.run(40); w.c('save %sred_s.state' % OUT); print('red_s:', ok, w.pos(), 'free', w.free()); w.close()


def put_back(frm, to, flag, i, seen, tag):
    """room TO with the story at step i and the thing of this flag not taken yet"""
    w = Walk().begin(OUT + 'a81.state', first=2); rest(w); w.poke(w.lead() + 0x10C, 0, 1); drop(w, LATE); stage(w, i, seen, off=(flag,)); w.c('save %skey_%s.state' % (OUT, tag)); w.close(); arrive(frm, to, tag, src='key_' + tag)


def s_nave(): put_back(50, 52, 270, 20, EARLY | {52}, 'rel')
def s_wash(): put_back(9, 10, 229, 2, set(range(0, 12)), 'wsh')
def s_bag(): arrive(26, 28, 'bag')
# ---------------------------------------------------------------- the second batch
def s_tunnel(): arrive(29, 30, 'tun')
def s_bridge(): arrive(65, 66, 'bri')
def s_hall():
    """she comes in up on a ledge: down it with CROSS, then the hall is open"""
    arrive(38, 39, 'hal'); w = Walk().begin(OUT + 'hal.state', first=2); p = w.pos(); t = 0
    while math.hypot(w.pos()[0] - p[0], w.pos()[1] - p[1]) < 1300 and t < 300: w.c('btn %x' % (LEFT | CROSS if t % 12 < 4 else LEFT)); w.run(4); t += 4
    w.c('btn 0'); w.run(30); w.poke(w.lead() + 0x218, 2000, 4); w.c('save %shal.state' % OUT); print('hal: down the ledge after', t, 'at', w.pos(), 'free', w.free()); w.close()
def s_outer(): arrive(84, 86, 'out')
def s_phone(): arrive(70, 71, 'pho')
def s_lab(): arrive(74, 75, 'lab')
def s_music(): arrive(45, 43, 'mus')
def s_wall(): arrive(87, 88, 'wal')


class Fight(Walk):
    """rnd81's fight: whose turn it is, everybody's (HP, MP, x, y), and buttons by letter"""
    KEY = {'X': CROSS, 'd': DOWN, 'u': UP, 'l': LEFT, 'r': RIGHT}
    def party(s): return [s.ptr(s.P + 0xC0 + 4 * i) for i in range(3)]
    def turn(s): c = s.u32(s.u32(s.A + 0x32C) + 0xA0); q = s.party(); return q.index(c) if c in q else None
    def hp(s): return [s.u16(f + 0x410) for f in s.foes()]
    def keys(s, q, gap=14):
        for k in q: s.tap(s.KEY[k], 4, gap)


def s_fight():
    """a random fight in room 81, won as a player would: a spell each, which goes off on the caster's next turn (X the first row, d X the second: MOVE, or WAIT once a spell has gone off).
    fgt: the first turn; lvl: the level-up page it brings, for the experience the save had"""
    w = Fight().begin(WORK + '/states/rnd81.state', first=2); n = 0
    while w.turn() is None and n < 900: w.run(2); n += 2
    w.run(20); w.c('save %sfgt.state' % OUT); print('fgt: turn of', w.turn(), 'enemies', w.hp(), 'the drive', w.c('discs')); plan = {1: ['XXdXX', 'dX'], 0: ['XXddXX', 'dX'], 2: ['XXdXX']}; n = 0
    while w.sig()['scene'] == 2 and n < 6000:
        w.run(4); n += 4; p = w.turn()
        if p is not None and w.sig()['menus'] == 1:
            w.run(8)
            if w.turn() == p and w.sig()['menus'] == 1 and plan.get(p):
                last = plan[p].pop(0); w.keys(last); n += 8 + 18 * len(last)
    print('over after %d frames, enemies' % n, w.hp(), 'scene', w.sig()['scene']); page = lambda: w.u32(w.ptr(w.A + 0x358) + 0x3E0) if w.sig()['scene'] == 1 and w.ptr(w.A + 0x358) else 0; k = 0
    while not page() and k < 1500: w.run(5); k += 5
    w.run(50); w.c('save %slvl.state' % OUT); p = w.ptr(w.A + 0x358); print('lvl: the page is up after %d, points %d for %d' % (k, w.u32(p + 0x300), w.u32(0x800B4D5C))); w.close()


def s_credits(past=2000):
    """the game's own credits, `past` frames in: the cast list (the characters' names) is over by 1600, and the staff's names and jobs roll to the end, letters on black and no picture"""
    w = Walk().begin(WORK + '/states/end_won.state', first=2); n = 0
    while w.sig()['scene'] != 4 and n < 9000: w.run(20); n += 20
    w.run(past); w.c('save %scrd.state' % OUT); print('crd: %d frames of the last movie, then %d of the credits; scene' % (n, past), w.sig()['scene'], 'the drive', w.c('discs')); w.close()


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); t0 = time.time()
    for n in sys.argv[1:]: globals()['s_' + n]()
    print('%.1f s' % (time.time() - t0))
