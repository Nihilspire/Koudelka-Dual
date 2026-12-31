"""tools/sizzle/release: the states the release takes start from: python3 early.py base, then the others, which can go side by side:
   red living stairs tunnel workshop shrine hall gallery store, fight spell, blows level, credits
All of them early in the story, in the first house and the dungeon: nobody who hasn't played on sees anything of what comes. They begin from a copy of a save
late in the game (../states.py's a81), and the copy's party, its bag and how far the story has got are made up here, by the game's own rules (RAM-MAP, "Party"):
four points a level on what each starts with, what's worn added to them, the most HP the square of VIT, the most MP a tenth of the square of PIE, and a level's
experience between 100 times the square of the last level and 100 times its own.
   base      a81, then e10 (the story at step 10, on the way to the shrine), e11 (one step on, the Guard's Diary found), e15 (step 15, back in the first house with the
             Red Key) and e15o (its door open)
   red       9 > 6: red0 as the room comes in (map), red_s further in (one)
   living    6 > 7: liv, the statue still there (next)          stairs    5 > 4: sta (lurks)
   tunnel    26 > 28: tun (coming)                              workshop  13 > 10: wsh (cards)
   shrine    29 > 31: shr (items)                               hall      38 > 39: hal, with the diary (letters)
   gallery   3 > 4: gal, the stairs room again from its other side, with three things left behind (far)
   fight     a random fight in the tunnel, all three in it: trn at its first turn (turns)
   spell     another, off 34 > 32 (store: sto): one enemy, weak to water, and spl at Koudelka's turn (fight)
   blows     Edward has stepped up to one of them: blo, his claws good for six blows more (weapon)
   level     won, with the experience of Koudelka's level all but there: lvl, the level-up page it brings (level)
   credits   ../states.py's crd, from inside the game's credits, and late, the party the end card shows, both with made-up levels and time (ending)
   ways TAG...   the walks the takes make in those rooms (WAYS), once by themselves: which way UP goes under each camera, kept in KD_SHOOT/ups.json, and how light it is there"""
import fcntl, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import states as S                                                                                     # noqa: E402
from states import *                                                                                   # noqa: E402,F403
RED = set(range(0, 20)) | {20, 23, 24, 25} | set(range(28, 40)); DEEP = set(range(1, 21)) | {24, 25, 26, 28, 29}      # the rooms seen by step 15; by step 10


class Copy:
    """a state file with the game's memory in it as it is: what stage, bag and give ask of a walker, without the game"""
    def __init__(s, f):
        b = bytearray(open(f, 'rb').read()); at = -1; o = 36901; fits = lambda o: o >= 0 and b[o + 0xAF473] == 0x80 and b[o + 0xB4DD3] == 0x80
        while not fits(o): at = b.find(b'Koudelka\0', at + 1); assert at >= 0, 'no memory in ' + f; o = at - 0x1D10FE     # her name, in her own object (0x801D0FB8 + 0x146)
        s.b, s.o, s.rooms = b, o, rooms()
    def read(s, a, n): o = s.o + (a & 0x1FFFFF); return bytes(s.b[o:o + n])
    def write(s, a, d): o = s.o + (a & 0x1FFFFF); s.b[o:o + len(d)] = d
    def u8(s, a): return s.read(a, 1)[0]
    def u16(s, a): return int.from_bytes(s.read(a, 2), 'little')
    def u32(s, a): return int.from_bytes(s.read(a, 4), 'little')
    ptr = u32
    def poke(s, a, v, n=4): s.write(a, (v & (1 << 8 * n) - 1).to_bytes(n, 'little'))
    def c(s, cmd): q = cmd.split(); assert q[0] == 'poke', cmd; s.write(int(q[1], 16), bytes.fromhex(q[2]))
    def setflag(s, n, on=1): a = 0x801D93F0 + (n >> 3); v = s.u8(a); s.poke(a, v | 1 << (n & 7) if on else v & ~(1 << (n & 7)), 1)
    def people(s): P = s.u32(s.u32(0x800AF470) + 0x328); return {s.u8(c + 0x404): c for c in (s.u32(P + 0xC0 + 4 * i) for i in range(3))}
    def save(s, name): open(OUT + name + '.state', 'wb').write(s.b)


# ---------------------------------------------------------------- the party
# level; STR VIT AGL DEX PIE MND INT LUC: 100, 97 and 98 to begin with and 4 a level; experience; how practised with weapons (fists clubs knives swords, two-handed
# ones, axes spears gloves guns pistols) and with magic (Heal, the eight Fortifies, Revive Flare Geyser Tornado Megalith Reflect); what each wears
PEOPLE = {0: (14, (13, 20, 17, 16, 30, 17, 28, 11), 18240, (60, 0, 720, 0, 0, 0, 0, 0, 0, 480), (610, 0, 0, 0, 0, 0, 0, 120, 0, 0, 1290, 560, 240, 380, 0), ('Combat Knife', 'Water C_Mail', 'Water Rosario')),
          1: (14, (36, 28, 23, 21, 9, 9, 8, 15), 17630, (1410, 180, 0, 640, 0, 90, 260, 0, 340, 60), (150, 0, 0, 0, 0, 0, 0, 0, 0, 0, 80, 0, 0, 0, 0), ('Normal Claws', 'Earth P_Mail', 'Water Badge')),
          2: (13, (14, 26, 15, 14, 26, 27, 16, 8), 15980, (0, 820, 0, 0, 0, 0, 0, 0, 120, 200), (1180, 0, 0, 0, 0, 0, 0, 0, 90, 40, 210, 0, 160, 0, 60), ('Rod', 'Fire C_Mail', 'Air J_Ring'))}
START = {0: 100, 1: 97, 2: 98}
# the bag, in its order: a name, how many (or uses, or rounds), which one of that name. All of them kinds a player has by then
BAG = (('Pistol_Rounds', 34), ('Potion', 6), ('Listel', 4), ('Dried_Food', 3), ('Antidote', 3), ('Combat Knife', 21), ('Water C_Mail', None), ('Normal Claws', 23), ('Earth P_Mail', None), ('Rod', 22), ('Fire C_Mail', None),
       ('Water Rosario', None), ('Water Badge', None), ('Air J_Ring', None), ('Vital Lance', 15), ('Mace', 12), ('Rifle_Rounds', 18), ('Rifle_RD', 4), ('Cheese', 2), ('Bread', 5), ('Whiskey', 2), ('Earth Rosario', None))


LIGHT = ('Listel', 'Mace', 'Rifle_Rounds', 'Rifle_RD', 'Cheese', 'Whiskey', 'Earth Rosario')             # left out where a letter is to be seen under the rest without scrolling


def early(w, letters=(), without=()):
    """the party and what it carries"""
    G = w.ptr(0x800B4DD0); at = G + 0x224; Z = 0x94; have = [bytearray(w.read(at + k * Z, Z)) for k in range(56)]; name = lambda r: bytes(r[0x1e:0x3a]).split(b'\0')[0].decode('latin1'); new = Copy(WORK + '/states/newgame.state'); none = new.read(at + 20 * Z, Z)
    assert none[0x18] == 0, 'an empty place that isn\'t'; keep = []
    for n, count in (b for b in BAG if b[0] not in without):
        r = bytearray(next(r for r in have if r[0x18] and name(r) == n)); r[0x1a] = next((i + 1 for i, p in PEOPLE.items() if n in p[5]), 0)
        if count is not None: r[0x8c] = count
        keep.append(r)
    paper = [next(r for r in have if r[0x18] and r[0x8e] == i) for i in letters]
    for k in range(48): w.write(at + k * Z, bytes(keep[k]) if k < len(keep) else none)
    for k in range(8): w.write(at + (48 + k) * Z, bytes(paper[k]) if k < len(paper) else none)
    where = {name(r): at + k * Z for k, r in enumerate(keep)}; bare = 0x800AE984                       # what an empty hand, chest and finger point at: no weapon, no armour, no accessory twice
    for i, c in w.people().items():
        lv, own, xp, arms, magic, worn = PEOPLE[i]; assert sum(own) == START[i] + 4 * (lv - 1) and 100 * (lv - 1) ** 2 <= xp < 100 * lv * lv, i; gear = [where[n] for n in worn] + [bare + 3 * Z] * (4 - len(worn)); add = [0] * 8
        for n in worn:
            for k in range(8): v = next(r for r in keep if name(r) == n)[k]; add[k] += v - 256 if v > 127 else v
        now = [a + b for a, b in zip(own, add)]; hp, mp = now[1] ** 2, now[4] ** 2 // 10
        w.poke(c + 0x477, lv, 1); w.poke(c + 0x54C, xp, 4); w.write(c + 0x424, bytes(own)); w.write(c + 0x42C, bytes(v & 255 for v in add)); w.write(c + 0x43C, bytes(now)); w.poke(c + 0x46D, 0, 1)
        for o, v in ((0x410, hp), (0x412, hp), (0x420, mp), (0x422, mp)): w.poke(c + o, v, 2)
        for k, v in enumerate(gear): w.poke(c + 0x550 + 4 * k, v, 4)
        for k, v in enumerate(arms): w.poke(c + 0x560 + 2 * k, v, 2)
        for k, v in enumerate(magic): w.poke(c + 0x578 + 2 * k, v, 2)
    w.poke(G + 0x1F9, 0, 2); w.poke(G + 0x1FD, 0, 1); w.poke(G + 0x1C4, 4 * 3600 + 11 * 60, 4)       # every spell learned (a bit each for those that aren't, in the order of the fight's own list); no map of the monastery; four hours in


def base(name, step, seen, off=(), on=(), things=(), letters=(), without=()):
    w = Copy(OUT + 'a81.state'); stage(w, step, seen, off=off, on=on); early(w, letters, without)
    at = w.ptr(0x800B4DD0) + 0x224; b = w.read(at, 0x94 * 48); free = next(k for k in range(48) if not b[k * 0x94 + 0x18])
    if things:                                                                                         # the story's things last, after a record of their kind out of the save
        kind = next(r for r in (bytearray(Copy(OUT + 'a81.state').read(at + k * 0x94, 0x94)) for k in range(100)) if r[0x18] == 4 and r[0x8e] >= 100); names = json.load(open(KIT + '/manifest.json'))['items']
        for k, i in enumerate(things): r = bytearray(kind); r[0x1a] = 0; r[0x1b] = r[0x8e] = i; r[0x8f] = 0; r[0x1e:0x3a] = names[str(i)].replace(' ', '_').encode().ljust(0x1c, b'\0'); w.write(at + (free + k) * 0x94, bytes(r))
    L = w.people(); w.poke(L[0] + 0x10C, 0, 1); w.poke(L[0] + 0x218, 2000, 4); w.save(name)
    print(name, 'step', step, [(i, w.u16(c + 0x410), w.u16(c + 0x420)) for i, c in sorted(L.items())], 'in the bag', len(bag(w)), flush=True)


def s_base():
    if not os.path.exists(OUT + 'a81.state'): S.s_base()
    base('e10', 10, DEEP, off=(158, 310)); base('e11', 11, DEEP | {31}, on=(158,), off=(310,), letters=(115,))
    base('e15', 15, RED, off=(155, 222, 158, 310), on=(167, 163), things=(110,)); base('e15o', 15, RED, off=(222, 158, 310), on=(167, 163, 155), things=(110,)); base('e15d', 15, RED, off=(155, 222, 310), on=(167, 163, 158), things=(110,), letters=(115,), without=LIGHT)


# ---------------------------------------------------------------- the rooms
def s_red():
    arrive(9, 6, 'red', src='e15'); w = Walk().begin(OUT + 'red.state', first=2); w.run(4); w.poke(w.lead() + 0x218, 1400, 4)
    ok = steer(w, (-1000, 600), {51426: 1.5708}, avoid=(1, 2, 83), frames=300); w.run(40); w.c('save %sred_s.state' % OUT); print('red_s:', ok, w.pos(), 'free', w.free()); w.close()
def s_living(): arrive(6, 7, 'liv', src='e15o')
def s_stairs(): arrive(5, 4, 'sta', src='e10')
def s_tunnel(): arrive(26, 28, 'tun', src='e10')
def s_workshop(): arrive(13, 10, 'wsh', src='e10')
def s_gallery(): arrive(3, 4, 'gal', src='e15')
def s_store(): arrive(34, 32, 'sto', src='e15d')


def s_shrine():
    arrive(29, 31, 'shr', src='e11'); w = Walk().begin(OUT + 'shr.state', first=2); w.run(4); ok = steer(w, (0, -4400), {58892: math.pi / 2}, avoid=off(w), frames=200); w.run(40); w.poke(w.lead() + 0x218, 2000, 4); w.c('save %sshr.state' % OUT)
    print('shr: up from the door', ok, w.pos(), 'free', w.free()); w.close()


def s_hall():
    """she comes in up on a ledge: down it with CROSS, then the hall is open"""
    arrive(38, 39, 'hal', src='e15d'); w = Walk().begin(OUT + 'hal.state', first=2); p = w.pos(); t = 0
    while math.hypot(w.pos()[0] - p[0], w.pos()[1] - p[1]) < 1300 and t < 300: w.c('btn %x' % (LEFT | CROSS if t % 12 < 4 else LEFT)); w.run(4); t += 4
    w.c('btn 0'); w.run(30); w.poke(w.lead() + 0x218, 2000, 4); w.c('save %shal.state' % OUT); print('hal: down the ledge after', t, 'at', w.pos(), 'free', w.free()); w.close()


def s_credits():
    """the credits, and the state in play that Link sees before them: its levels and the time played are made up in both"""
    S.s_credits()
    for f, to in ((OUT + 'crd.state', 'crd'), (WORK + '/states/save1.state', 'late')):
        w = Copy(f); L = w.people()
        for i, lv in ((0, 48), (1, 47), (2, 47)): w.poke(L[i] + 0x477, lv, 1); w.poke(L[i] + 0x54C, 100 * (lv - 1) ** 2 + 2300, 4)
        w.poke(w.ptr(0x800B4DD0) + 0x1C4, 14 * 3600 + 26 * 60, 4); w.save(to); print(to, 'levels', [w.u8(c + 0x477) for i, c in sorted(L.items())])


# ---------------------------------------------------------------- the walks
WAYS = {'liv': [(1550, 350), (1000, 900), (380, 900)], 'red': [(-1000, 600)], 'shr': [(0, 0)], 'sta': [(-500, 1000)], 'tun': [(0, -2850)]}
EVENTS = {28: (112,), 31: (160,)}                                                                       # spots of these rooms where something happens: round them


def off(w): r = w.room(); return tuple(e['zone'] for e in w.rooms[r]['exits']) + EVENTS.get(r, ())


class Compass(Walk):
    """a walker that finds out which way UP goes by a few steps each of the eight ways: along a wall they're shorter and aslant, so only the longest count"""
    say = False
    def learn(s, fl=None, avoid=(), n=10):
        t = '%scompass%d.state' % (OUT, os.getpid()); s.c('btn 0'); s.run(60); c = s.cam(); s.c('save ' + t); L = []           # another camera's picture takes a moment to come up, and she stands still for it
        for k, key in enumerate(KEYS):
            s.c('loadstate ' + t); s.run(4); s.c('btn %x' % key); s.run(16); p = s.pos(); s.run(n); q = s.pos(); s.c('btn 0')     # she turns for 12 frames first
            if s.cam() == c and s.free(): L.append((math.hypot(q[0] - p[0], q[1] - p[1]), math.atan2(q[1] - p[1], q[0] - p[0]) - k * math.pi / 4))
        s.c('loadstate ' + t); s.run(4); os.remove(t); top = max((d for d, a in L), default=0); good = [round(a / (math.pi / 2)) % 4 for d, a in L if d > .93 * top]
        if s.say: print('   camera', c, 'at', s.pos(), 'steps', [round(d) for d, a in L], 'UP', [round(math.remainder(a, 2 * math.pi), 2) for d, a in L])
        if good and top > 60: s.up[c] = math.remainder(max(set(good), key=good.count) * math.pi / 2, 2 * math.pi)       # every camera looks along the room or across it


def s_ways(only=()):
    f = SHOOT + '/ups.json'
    for tag in only or WAYS:
        w = Compass().begin(OUT + tag + '.state', first=2); w.say = True; w.run(4); w.poke(w.lead() + 0x10C, 0, 1); w.poke(w.lead() + 0x218, 20000, 4); z = off(w); room = w.room(); seen = {}; up = {}
        for p in WAYS[tag]:
            n = 0; was = None
            while n < 900:
                here = steer(w, p, up, avoid=z, frames=20); n += 20; seen.setdefault(w.cam(), []).append((w.pos(), round(w.lum())))
                if here or not w.free() or w.pos() == was: break
                was = w.pos()
            print(tag, 'to', p, 'there' if here else 'NOT there', 'in %d frames' % n, w.pos(), 'free', w.free(), '' if w.room() == room else 'ROOM %d' % w.room(), flush=True)
        for c, v in seen.items(): L = [q[1] for q in v]; print('  %s camera %d: UP %.3f, light %d to %d, from %s to %s' % (tag, c, up.get(c, 9), min(L), max(L), v[0][0], v[-1][0]))
        w.close(); fd = os.open(f, os.O_RDWR | os.O_CREAT)                                                # rooms can go side by side: one at a time into the file
        with os.fdopen(fd, 'r+') as h: fcntl.lockf(h, fcntl.LOCK_EX); have = json.loads(h.read() or '{}'); have.update({str(c): round(u, 3) for c, u in up.items()}); h.seek(0); h.truncate(); json.dump(have, h)


# ---------------------------------------------------------------- the fight
class War(Fight):
    """the battle's own menu: ACTION, MOVE, the end of a turn; in ACTION first ATTACK, once somebody is in reach (../states.py's Fight has the buttons by letter)"""
    def who(s): return [(s.u8(c + 0x4C6), s.u8(c + 0x4CA)) for c in s.party()]
    def them(s): return [(hex(s.u16(q + 0x404)), s.u16(q + 0x410), s.u16(q + 0x412), (s.u8(q + 0x4C6), s.u8(q + 0x4CA))) for q in s.foes()]
    def uses(s): return [s.u8(s.u32(c + 0x550) + 0x8C) for c in s.party()]
    def order(s): b = s.u32(s.A + 0x32C); return [v for v in s.read(b + 0x1B4, 28)[3::4] if v != 0xFF]
    def people(s): return {s.u8(c + 0x404): c for c in s.party()}
    def next(s, most=2400):
        """on until somebody of the party has the menu; None once the fight is over"""
        n = 0
        while n < most:
            if s.sig()['scene'] != 2: return None
            if s.turn() is not None and s.sig()['menus'] == 1: s.run(10); return s.turn()
            s.run(2); n += 2
        return None


def meet(w, most=600):
    """walks about until the fight is on, then to its first turn"""
    w.poke(w.lead() + 0x10C, 0, 1); w.poke(w.lead() + 0x218, 3, 4); n = 0
    while w.sig()['scene'] != 2 and n < most: w.c('btn %x' % (UP if n % 60 < 30 else DOWN)); w.run(2); n += 2
    w.c('btn 0'); return w.next()


def s_fight(tag='trn', room='tun', wait=40):
    """which of the room's groups comes hangs on the moment: so many frames more before it (or KD_WAIT)"""
    w = War().begin(OUT + room + '.state', first=2); w.run(4 + int(os.environ.get('KD_WAIT', wait))); p = meet(w); w.run(10); w.c('save %s%s.state' % (OUT, tag))
    print('%s: turn of %s, they stand at %s, against %s, order %s, uses %s, light %.0f' % (tag, p, w.who(), w.them(), w.order(), w.uses(), w.lum()), flush=True); w.close()


def s_spell():
    """Edward waits, the enemy has its turn, and then it's Koudelka's"""
    s_fight('spl', 'sto', 21); w = War().begin(OUT + 'spl.state', first=2); n = 0
    while w.next() not in (0, None) and n < 6: w.keys('ddX', 14); w.run(20); n += 1
    w.c('save %sspl.state' % OUT); print('spl: turn of', w.turn(), 'they stand at', w.who(), 'against', w.them(), 'weak to %04x' % w.u16(w.foes()[0] + 0x46A), 'order', w.order(), 'light %.0f' % w.lum()); w.close()


def s_blows():
    """Edward steps up to the first of them; his claws are good for six blows more"""
    w = War().begin(OUT + 'trn.state', first=2); assert w.turn() == 1, w.turn(); w.keys('dXuuX', 16); n = 0
    while w.sig()['menus'] != 1 and n < 600: w.run(2); n += 2
    w.poke(w.u32(w.party()[1] + 0x550) + 0x8C, 6, 1); w.run(12); w.c('save %sblo.state' % OUT); print('blo: turn of', w.turn(), 'they stand at', w.who(), 'against', w.them(), 'uses', w.uses(), 'light %.0f' % w.lum()); w.close()


def s_level():
    """the same fight won, forty points of experience short of Koudelka's next level before it. The points come with each enemy that falls: the first, weak already, falls to Edward, and
    that's the level; the other one is taken off the field"""
    w = War().begin(OUT + 'trn.state', first=2); c = w.people()[0]; lv = w.u8(c + 0x477); w.poke(c + 0x54C, 100 * lv * lv - 40, 4); w.poke(w.foes()[0] + 0x410, 300, 2); n = k = 0; at = lambda: w.ptr(w.A + 0x358)
    w.keys('dXuuX', 16)
    while w.sig()['menus'] != 1 and n < 600: w.run(2); n += 2
    w.run(10); w.keys('XXX', 16); w.run(420); print('lvl: the first has', w.them()[0][1], 'HP left, experience', w.u32(c + 0x54C)); won = w.win()
    while not (w.sig()['scene'] == 1 and at() and w.u32(at() + 0x3E0)) and k < 1500: w.run(5); k += 5
    w.run(50); w.c('save %slvl.state' % OUT); p = at(); print('lvl: won', won, 'the page is up after %d, points %d for %d; experience %d' % (k, w.u32(p + 0x300), w.u32(0x800B4D5C), w.u32(c + 0x54C))); w.close()


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); t0 = time.time()
    q = sys.argv[1:]
    if q and q[0] == 'ways': s_ways(q[1:]); q = []
    for n in q: globals()['s_' + n]()
    print('%.1f s' % (time.time() - t0))
