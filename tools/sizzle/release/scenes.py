"""tools/sizzle/release: the release sizzle's takes: python3 scenes.py NAME... [-r]
   title map next lives coming fight turns weapon level cards items letters far one credits
Filmed as ../takes.py does it (the real app, its clocks stopped), from early.py's states, with Link at its own screen's size. Every take keeps the frames at which
things happen ("marks"), and cut.py cuts by those. -r rehearses: the game alone, no pictures. While somebody reads on Link the leader walks on above (STROLLS)."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
import takes as T                                                                                      # noqa: E402
from takes import *                                                                                    # noqa: E402,F403
from early import WAYS, War, off                                                                       # noqa: E402
T.Film = lambda device='duo', **kw: Film(device, shrink={'menu': 1 / 2, 'link': 1} if device == 'duo' else None, **kw)
class Fists(Feet, War): pass                                                                            # the walker on the app's own pad, who also knows her way about a fight
T.Feet = Fists
UPS = {int(k): v for k, v in json.load(open(SHOOT + '/ups.json')).items()} if os.path.exists(SHOOT + '/ups.json') else {}
# walks by the pad alone, each a few long legs under one camera with nothing in the way: a way and how many of the game's frames
STROLLS = {'wsh': 'd86 ul82 d74 dr56 u106', 'shr': 'ul142 ur148 dr80 u100 dl148', 'hal': 'u148 dr82 u148 dl148 u148', 'gal': 'r86 dl136 u94 ur92 dl142',
           'sta': 'd172 ur172 dr172 u172', 'tun': 'u172 dr106 u172 dr172'}
PAD = {'u': UP, 'd': DOWN, 'l': LEFT, 'r': RIGHT}; KEYS_BY = War.KEY


def begin(tag, tab, disc=2, first=60):
    """a take from one of early.py's rooms: Link has read what's there, nothing is filmed yet"""
    a, w = ready(KS + tag + '.state', disc, tab); marks = film(a, w); own = a.note; a.note = lambda s: dict(own(s), hold=w.u8(w.lead() + 0x10C), steps=w.u32(w.lead() + 0x218)); settled(a, first); a.takes['f'].clear(); return a, w, marks, lambda: len(a.takes['f'])


def walk(a, tag, until, stop=lambda: False):
    """the leader strolls on until the take has so many frames, or till stop says so"""
    at = lambda: len(a.takes['f'])
    for way, n in re.findall(r'([udlr]+)(\d+)', STROLLS[tag]):
        a.pad(sum(PAD[c] for c in way)); n = int(n) // 2
        while n and at() < until and not stop(): a.shoot(1); n -= 1
    a.pad(0)
    while at() < until and not stop(): a.shoot(1)


def reading(name, tag, tab, frames, events):
    """somebody reads on Link, things tapped at some of the frames, and the leader walks on above"""
    a, w, marks, at = begin(tag, tab); ev = events(a, w); marks['taps'] = sorted(ev); timed(a, ev); walk(a, tag, frames); print('at', w.pos(), 'free', w.free()); done(a, name, marks=marks)


# ---------------------------------------------------------------- the rooms
def t_title(): reading('title', 'sta', 'map', 110, lambda a, w: {})                                     # under the title card: Link's map gliding along
def t_map():
    """across the stairs room to the locked door, its key, and through it: Link's map is the next room's at once"""
    a, w = ready(KS + 'red0.state', 2, 'map'); marks = film(a, w); at = lambda: len(a.takes['f']); stands = lambda: w.free() and w.u32(w.P + 0x1A4) == 0
    marks['in'] = wait(a, stands, 60); ok = steer(w, (-1400, -2430), UPS, avoid=(83, 1), frames=400); marks['door'] = at()
    a.pad(KEYS[2]); a.shoot(5); marks['asked'] = at(); press(a, w, KEYS[2] | CROSS, lambda: w.sig()['msg']); a.shoot(24)
    marks['used'] = at(); press(a, w, CROSS, lambda: w.flag(155)); a.shoot(38); marks['free'] = at(); press(a, w, CROSS, w.free); a.shoot(46)
    marks['through'] = at(); press(a, w, KEYS[2] | CROSS, lambda: w.u32(w.P + 0x1A4)); wait(a, lambda: w.room() == 7, 90); marks['there'] = at(); wait(a, stands, 200); marks['stands'] = at()
    ok2 = steer(w, WAYS['liv'][0], UPS, avoid=off(w), frames=120); a.pad(0); a.shoot(6); print('walked', ok, ok2, marks, 'flag', w.flag(155), 'room', w.room(), w.pos()); done(a, 'map', marks=marks)


def t_next():
    """in from the hall, round the table to the ring on Link's map: she takes what lies there, NEXT moves on, a tap asks it for a hint"""
    a, w, marks, at = begin('liv', 'map'); ok = [steer(w, p, UPS, avoid=off(w), frames=300) for p in WAYS['liv']]; marks['there'] = at(); a.pad(0); a.shoot(8)
    k = press(a, w, CROSS, lambda: w.sig()['msg'], 70); marks['shown'] = at(); a.shoot(26); n = 0
    while not w.flag(222) and n < 4: press(a, w, CROSS, lambda: w.flag(222), 60); n += 1
    marks['got'] = at(); a.shoot(12); m = 0
    while not w.free() and m < 4: press(a, w, CROSS, w.free, 60); m += 1
    marks['free'] = at(); a.shoot(44); marks['hint'] = at(); on(a, '.next')(); a.shoot(70)
    print('walked', ok, w.pos(), marks, 'presses', k, n, m, 'flag', w.flag(222)); done(a, 'next', marks=marks)


def t_lives():
    """the map's corner on the walk through the hall with the stairs: what can attack here. Which kinds have been met is kept on the device: here all but two"""
    a, w, marks, at = begin('sta', 'map')
    if not a.mute: a.link.E("n=>{const k=KDStory.lives(S(),n);k.slice(0,-2).forEach(x=>KDStory.met(x.t));return k.length}", w.room()); settled(a, 40); a.takes['f'].clear()
    print('kinds', a.mute or a.link.E("n=>KDStory.lives(S(),n).map(x=>[x.t.toString(16),x.met])", w.room())); marks['taps'] = [40, 150]; timed(a, {40: on(a, '.foetab'), 150: shut(a)}); walk(a, 'sta', 186); print('at', w.pos()); done(a, 'lives', marks=marks)


def t_coming(steps=210):
    """the steps to the next fight run out on the walk, and Link turns to the fight by itself"""
    a, w = ready(KS + 'tun.state', 2, 'party'); marks = film(a, w); at = lambda: len(a.takes['f']); w.poke(w.lead() + 0x10C, 0, 1); w.poke(w.lead() + 0x218, steps + 40, 4); settled(a, 20); a.takes['f'].clear()
    w.poke(w.lead() + 0x218, steps, 4); still(a, 6); walk(a, 'tun', 260, lambda: w.sig()['scene'] != 1); a.pad(0); marks['fight'] = at()
    n = wait(a, lambda: w.sig()['load'] == 1, 90); n2 = wait(a, lambda: w.sig()['load'] != 1, 200); marks['there'] = at(); a.shoot(150)
    print(marks, n, n2, 'enemies', w.them()); done(a, 'coming', marks=marks)


def t_cards():
    """a tap on a tarot card opens the whole sheet, a tap shuts it, another opens the skills"""
    reading('cards', 'wsh', 'party', 200, lambda a, w: {16: on(a, '.summary', 0), 78: shut(a), 96: on(a, '.skbtn')})


def t_items():
    """a potion, a spear, a piece of armour: each with the game's own description"""
    def ev(a, w): have = [i for k, i, *x in bag(w) if k <= 48]; it = lambda i: on(a, '.it', have.index(i)); return {14: it(4), 62: shut(a, 400), 76: it(43), 124: shut(a, 400), 138: it(55), 188: shut(a, 400)}
    reading('items', 'shr', 'items', 204, ev)


def t_letters():
    """the diary among the things carried: a tap, and its pages turn"""
    def ev(a, w): n = len(bag(w)); nxt = on(a, '#popin .pg .chip', 1); return {16: on(a, '.it', n - 1), 62: nxt, 90: nxt, 118: nxt, 146: nxt, 184: shut(a)}
    reading('letters', 'hal', 'items', 200, ev)


def t_far():
    """the STORY tab: what's still open and the way there, then the progress part by part"""
    reading('far', 'gal', 'story', 204, lambda a, w: {16: on(a, '.oprow'), 88: shut(a), 104: on(a, '.prog'), 186: shut(a)})


def t_one(): T.t_one()


def t_credits():
    """from inside the game's credits, where the staff's names roll. The party on the card is the one of early.py's `late`"""
    shutil.copyfile(KS + 'late.state', KS + 'save1.state'); own = T.STATES; T.STATES = KS.rstrip('/'); T.ended('credits', KS + 'crd.state', 40); T.STATES = own


# ---------------------------------------------------------------- the fights
def quick(a, keys, gap=8):
    """buttons as somebody presses them who knows the menu: two film frames down, then up"""
    for k in keys: a.pad(KEYS_BY[k]); a.shoot(2); a.pad(0); a.shoot(gap)


def t_fight():
    """Link says what the enemy is weak to; Koudelka picks that spell, the others wait their turns, and on her next one it goes off"""
    a, w = ready(KS + 'spl.state', 2); marks = film(a, w); a.note = lambda s: (w.turn(), w.sig()['menus'], [f[1] for f in w.them()]); at = lambda: len(a.takes['f']); menu = lambda: w.turn() is not None and w.sig()['menus'] == 1; still(a); a.shoot(int(os.environ.get('KD_FIRST', 26)))
    mp = w.u16(w.party()[0] + 0x420); had = w.them(); marks['picks'] = at(); quick(a, 'XXddXX', 9); marks['picked'] = at(); a.shoot(10); n = 0; hp = lambda: [f[1] for f in w.them()]
    while n < 6:
        wait(a, menu, 200); a.shoot(4)
        if w.turn() == 0: break
        marks['last'] = at(); quick(a, 'ddX', 6); wait(a, lambda: not menu(), 60); wait(a, lambda: menu() or w.turn() == 0, 200); n += 1
        if hp() != [f[1] for f in had]: break
    marks['goes off'] = at(); wait(a, menu, 420); marks['over'] = at(); a.shoot(30); print(marks, 'waits', n, 'MP', mp, w.u16(w.party()[0] + 0x420), had, w.them(), 'scene', w.sig()['scene']); done(a, 'fight', marks=marks)


def t_turns():
    """all three and two enemies: one of the party after the other steps up and waits, an enemy strikes in between, and each time Link's row of who comes next moves on"""
    a, w = ready(KS + 'trn.state', 2); marks = film(a, w); a.note = lambda s: (w.turn(), w.sig()['menus'], w.order()); at = lambda: len(a.takes['f']); still(a); a.shoot(int(os.environ.get('KD_FIRST', 14))); marks['turns'] = []; menu = lambda: w.sig()['menus'] == 1; hp = [w.u16(c + 0x410) for c in w.party()]
    for k, step in enumerate(('dXuuX', 'dXuuX')):
        who = w.turn(); marks['turns'].append((at(), who, w.order())); quick(a, step); wait(a, menu, 160); a.shoot(5); marks['moved %d' % k] = at(); quick(a, 'ddX'); wait(a, lambda: w.turn() != who, 90); marks['passed %d' % k] = at(); wait(a, lambda: w.turn() is not None and menu(), 400); a.shoot(4)
    marks['turns'].append((at(), w.turn(), w.order())); a.shoot(50); print(marks, 'they stand at', w.who(), 'enemies', w.them(), 'HP', hp, [w.u16(c + 0x410) for c in w.party()]); done(a, 'turns', marks=marks)


def t_weapon():
    """Edward strikes, and what his claws are still good for turns red"""
    a, w = ready(KS + 'blo.state', 2); marks = film(a, w); a.note = lambda s: (w.uses(), [f[1] for f in w.them()]); at = lambda: len(a.takes['f']); still(a); a.shoot(26); had = w.uses(), w.them(); marks['strike'] = at(); quick(a, 'XXuX')
    wait(a, lambda: w.uses() != had[0], 200); marks['uses'] = at(); wait(a, lambda: [f[1] for f in w.them()] != [f[1] for f in had[1]], 100); marks['hit'] = at(); a.shoot(110); print(marks, had, w.uses(), w.them(), 'turn', w.turn()); done(a, 'weapon', marks=marks)


def t_level():
    """the level-up page the fight brought: Link says where the points do most good, and each one put there turns green"""
    a, w = ready(KS + 'lvl.state', 2); marks = film(a, w); at = lambda: len(a.takes['f']); left = lambda: w.u32(w.ptr(w.A + 0x358) + 0x300); a.note = lambda s: left(); still(a); a.shoot(30); had = [left()]
    say = lambda: a.mute or a.link.E("[...document.querySelectorAll('.lvup [data-t]')].map(e=>e.dataset.t).join(' ')"); print('Link says', say())
    for k in [KEYS_BY[c] for c in os.environ.get('KD_KEYS', 'rXXddXX')]: marks.setdefault('keys', []).append(at()); tap(a, k, 15); had.append(left())
    a.shoot(56); print(marks, 'points left', had, say()); done(a, 'level', marks=marks)


if __name__ == '__main__':
    T.REHEARSE = '-r' in sys.argv
    for n in sys.argv[1:]:
        n, _, first = n.partition(':')                                                                 # NAME:12, another moment to begin at (fight, turns)
        if first: os.environ['KD_FIRST'] = first
        if n != '-r': globals()['t_' + n]()
