"""tools/sizzle: the takes: python3 takes.py NAME... [-r]
   map fight rewind party items next one slots launch night     (slots before launch, and before saves)
   coming lives around spoils level cards diary far saves fast tour buttons ending     the second batch, and credits: the end card without the ending
Each films the app from a copy of one of states.py's states and comes out the same every time, to the frame (a fight's sparks may fall another way). -r rehearses: the game alone, no pictures.
KD_FAKE=1 films the pages with made-up pictures (kits.py), into KD_SHOOT/fake, to look at a layout."""
import sys, time
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from film import *                                                                                     # noqa: E402,F403
from states import bag, steer                                                                          # noqa: E402
KS = SHOOT + '/states/'
P = {'integer': True, 'smooth': False}                                                                  # whole dots, for the clips' sake
KEYS = kd_walk.KEYS
REHEARSE = False
FAKE = SHOOT + '/fakekit' if os.environ.get('KD_FAKE') else None
NAMES = SHOOT + '/Koudelka-enemies.json'                                                                # setup.sh's copy of the list the app reads from its link folder; without it 0.15's enemies are A, B and C (0.16 has the names itself)


# ---------------------------------------------------------------- hands
def ready(state, disc, tab=None, device='duo', clear=(), names=False):
    """the app in the game with the state in slot 1, the clocks stopped, the state loaded as a player would (L3 & L2). disc: 0 to 3, as listed. names: with the player's own list of the enemies' names"""
    a = Film(device, prefs=dict(P), clear=clear, kitdir=FAKE); a.put(state, 1, 0, disc)
    if names and os.path.isfile(NAMES): os.makedirs(a.sd + '/link', exist_ok=True); shutil.copyfile(NAMES, a.sd + '/link/Koudelka-enemies.json')
    ok = a.begin(); a.pause(400)
    if tab: a.link.E('t=>setTab(t)', tab); a.pause(300)
    a.roll(); load(a); a.pages_on(20); w = Feet(a); a.t0 = time.time(); a.shoot(0)
    print('playing', ok, 'room', w.room(), 'scene', a.scene(), 'osd', a.osd(), flush=True); return a, w


def load(a):
    a.pad(0)
    for k in ('BUTTON_THUMBL', 'BUTTON_L2'): a.cmd('key', k=k); a.cmd('step', n=1)
    for k in ('BUTTON_L2', 'BUTTON_THUMBL'): a.cmd('key', k=k, down=False)
    a.mem.clear()


def done(a, name, **info):
    f = a.wrap(name, **info); T = pickle.load(open(f, 'rb')); n = len(T['f'])
    print('%s: %d frames (%.1f s of film) in %.1f s; %d game pictures, %d page pictures, %.0f MB; errors %s faults %s' % (name, n, n / 30, time.time() - a.t0, len(T['g']), len(T['p']), os.path.getsize(f) / 1e6, a.errors[:2], T['info']['faults'][:1]), flush=True); a.close()


def note(w):
    def f(s): g = w.sig(); return dict(msg=g['msg'], room=g.get('room'), free=w.free(), door=w.u32(0x800AF410), scene=g['scene'], pos=w.pos())
    return f


def film(a, w):
    """the walker's steps on film too, every frame with its note"""
    w.cam_on = True; a.note = note(w); a.mute = REHEARSE; shoot = a.shoot; a.shoot = lambda n=1, do=None, note=None: shoot(n, do, note or a.note); return {}


def wait(a, until, most=600, n=1):
    k = 0
    while not until() and k < most: a.shoot(n, note=a.note); k += n
    return k


def press(a, w, mask, until, most=40):
    """a button until the game has taken it: two film frames down, then up; again if nothing came of it"""
    for k in range(4):
        a.pad(mask); a.shoot(2); a.pad(0)
        if wait(a, until, most) < most: return k
    print('   NOTHING CAME of the button', hex(mask), flush=True)


def buttons(a, *masks):
    for m in masks: a.pad(m); a.shoot(2); a.pad(0); a.shoot(20)


def play(a, n, events):
    """n film frames, with things to do at some of them: {frame: a function}"""
    for i in range(n):
        if i in events: events[i]()
        a.shoot(1)


def still(a, polls=24):
    """Link reads what's there while the game stands still"""
    for k in range(0 if a.mute else polls): a.pages_on(100)


def settled(a, frames):
    """on for a while without pictures, so that Link has read what's there"""
    if a.mute: a.dry(frames * 2)
    else: a.run(frames * 2)


def on(a, sel, i=0):
    """a finger on something on Link's page, as an event"""
    def f():
        if a.mute: return
        x, y = a.spot(sel, a.link, i); a.finger(a.link, x, y)
    return f


def key(a, k):
    """a button on the launcher, as an event: down now, up two film frames on"""
    def f(): a.cmd('key', k=k); a.up_at = (len(a.takes['f']) + 2, k)
    return f


# ---------------------------------------------------------------- the field
def t_map():
    """in by one door of the stairs room, over to the locked one, its key, and through"""
    a, w = ready(KS + 'red0.state', 2, 'map'); marks = film(a, w); at = lambda: len(a.takes['f'])
    marks['in'] = wait(a, lambda: w.free() and w.u32(w.P + 0x1A4) == 0, 60)
    ok = steer(w, (-1400, -2430), {51426: 1.5708}, avoid=(83, 1), frames=400); marks['door'] = at()
    a.pad(KEYS[2]); a.shoot(5); marks['asked'] = at(); press(a, w, KEYS[2] | CROSS, lambda: w.sig()['msg']); a.shoot(24)
    marks['used'] = at(); press(a, w, CROSS, lambda: w.flag(155)); a.shoot(38)
    marks['free'] = at(); press(a, w, CROSS, w.free); a.shoot(46)
    marks['through'] = at(); press(a, w, KEYS[2] | CROSS, lambda: w.u32(w.P + 0x1A4)); wait(a, lambda: w.room() == 7, 90); a.shoot(1)
    print('walked', ok, marks, 'flag', w.flag(155), 'room', w.room()); done(a, 'map', marks=marks)


def t_next():
    """NEXT's spot is on the map: the leader takes what lies there, NEXT and the story's meter move on; the hint, the STORY tab"""
    a, w = ready(KS + 'rel.state', 2, 'map'); marks = film(a, w); at = lambda: len(a.takes['f'])
    a.dry(48); a.run(40) if not a.mute else a.dry(40)                                                   # Link reads the room first
    a.shoot(12); ok = steer(w, 96, {64633: 1.5708}, frames=300, stop=lambda w: not w.free()); marks['there'] = at(); a.pad(0); a.shoot(8)
    k = press(a, w, CROSS, lambda: w.sig()['msg'], 70); marks['shown'] = at(); a.shoot(30)               # she stands still first (a button pressed on the walk is lost), then goes over and bends down
    press(a, w, CROSS, lambda: w.flag(270), 60); marks['got'] = at(); a.shoot(12); press(a, w, CROSS, w.free, 60); marks['free'] = at(); a.shoot(40)
    if not a.mute:
        on(a, '.next')(); a.shoot(52); marks['hint'] = at(); a.finger(a.link, 320, 420); a.shoot(16); on(a, '#bot .btn', 3)(); a.shoot(62); marks['story'] = at()
    print('walked', ok, w.pos(), marks, 'presses', k, 'flag', w.flag(270)); done(a, 'next', marks=marks)


def t_party():
    """PARTY, the SKILLS button under its cards, back by the PARTY tab"""
    a, w = ready(KS + 'wsh.state', 2, 'party'); marks = film(a, w); settled(a, 60); print(w.pos(), w.free())
    play(a, 170, {38: on(a, '.skbtn'), 114: on(a, '#bot .btn')}); done(a, 'party', marks=marks)


def t_items():
    """ITEMS, the bag as the save has it: a potion, a weapon, somebody's armour. A tap opens each with the game's own description, a tap closes it"""
    a, w = ready(KS + 'bag.state', 2, 'items'); marks = film(a, w); settled(a, 200); have = [id_ for k, id_, *x in bag(w) if k <= 48]
    shown = 0 if a.mute else a.link.E("document.querySelectorAll('.it').length"); print('carried', len(bag(w)), 'in the ordinary places', len(have), 'on the page', shown, w.pos(), w.free())
    shut = lambda: a.mute or a.finger(a.link, 320, 400)
    play(a, 214, {20: on(a, '.it', have.index(5)), 68: shut, 84: on(a, '.it', have.index(43)), 132: shut, 148: on(a, '.it', have.index(55)), 196: shut}); done(a, 'items', marks=marks)


def t_one():
    """one screen: the arrow, Link's panel over the game, the leader walking on under it, and away again"""
    a, w = ready(KS + 'red_s.state', 2, 'map', device='konkr', clear=('link',)); marks = film(a, w); settled(a, 60); at = []
    walk = {6: lambda: a.pad(DOWN), 82: lambda: a.pad(UP), 158: lambda: a.pad(0)}; mute = a.mute; a.mute = True
    for k in range(2): at.append(w.pos()); play(a, 176, walk)                                              # twice before, so she stands at the start as she will at the end
    walk.update({34: lambda: a.pad(DOWN | RIGHT), 37: lambda: a.pad(DOWN), 110: lambda: a.pad(UP | RIGHT), 113: lambda: a.pad(UP)})     # she turns round in an arc: a few steps aside bring her back to where she began
    a.mute = mute; at.append(w.pos()); settled(a, 30); a.takes['f'].clear(); arrow = on(a, '#railBtn')
    play(a, 176, {**walk, 20: arrow, 76: on(a, '#bot .btn', 0), 132: arrow}); at.append(w.pos()); print('where she stood', at); done(a, 'one', marks=marks)


# ---------------------------------------------------------------- the first battle of a new game
HER = 0x801D0FB8
def turn(w): b = w.u32(w.A + 0x32C); return w.u32(b + 0xA0) if b else 0


def fnote(w):
    def f(s): return dict(turn=turn(w), hp=w.u16(HER + 0x410), mp=w.u16(HER + 0x420), at=(w.u8(HER + 0x4C6), w.u8(HER + 0x4CA)), foes=[(w.u16(q + 0x410), w.u8(q + 0x4C6), w.u8(q + 0x4CA)) for q in w.foes()], scene=w.sig()['scene'])
    return f


STEP_UP, STRIKE = (CROSS, UP, CROSS, CROSS, UP), (CROSS, CROSS, UP, CROSS)


def t_fight(first=24):
    """she steps up, it comes on and strikes, she strikes back. What the enemy does hangs on the moment the first button goes down: t_scan finds the good ones"""
    a, w = ready(STATES + '/newgame.state', 0); marks = film(a, w); a.note = fnote(w); at = lambda: len(a.takes['f'])
    a.shoot(first); marks['first'] = at(); buttons(a, *STEP_UP)
    wait(a, lambda: turn(w) != HER, 60); marks['its turn'] = at(); hp = w.u16(HER + 0x410); n = wait(a, lambda: w.u16(HER + 0x410) != hp, 200); marks['struck'] = at() if n < 200 else None
    if n < 200:
        wait(a, lambda: turn(w) == HER, 300); marks['her turn'] = at(); a.shoot(6); e = w.foes()[0]; ehp = w.u16(e + 0x410); buttons(a, *STRIKE)
        wait(a, lambda: w.u16(e + 0x410) != ehp, 200); marks['hit'] = at(); a.shoot(50)
    print(marks, a.takes['f'][-1]['note']); done(a, 'fight', marks=marks)


def t_scan():
    """KD_FIRSTS=24,25,...: which starting moments make the enemy strike and her answer land (no pictures)"""
    a, w = ready(STATES + '/newgame.state', 0); film(a, w); a.mute = True; a.note = lambda s: None; at = lambda: len(a.takes['f']); t0 = time.time()
    for k, first in enumerate(int(x) for x in os.environ['KD_FIRSTS'].split(',')):
        if time.time() - t0 > 42: print('no time for', first, 'and on'); break
        if k: load(a)
        a.takes['f'].clear(); a.shoot(first); buttons(a, *STEP_UP)
        wait(a, lambda: turn(w) != HER, 60); its = at(); hp = w.u16(HER + 0x410); n = wait(a, lambda: w.u16(HER + 0x410) != hp, 175)
        if n >= 175: print(first, 'its turn', its, '-', fnote(w)(a)['foes'], flush=True); continue
        hit = at(); now = w.u16(HER + 0x410); wait(a, lambda: turn(w) == HER, 260, 2); her = at(); a.shoot(6); e = w.foes()[0]; ehp = w.u16(e + 0x410); buttons(a, *STRIKE)
        n = wait(a, lambda: w.u16(e + 0x410) != ehp, 120); print(first, 'its turn', its, 'STRUCK at', hit, hp, '->', now, 'her turn', her, 'she hits' if n < 120 else 'nothing', at(), ehp, '->', w.u16(e + 0x410), flush=True)
    a.takes['f'] or a.shoot(0); done(a, 'scan')


def t_rewind(start=170, long=106):
    """the same battle: the enemy's blow lands, and L3 & X take it back to where the clip began"""
    a, w = ready(STATES + '/newgame.state', 0); marks = film(a, w); a.note = fnote(w); at = lambda: len(a.takes['f']); mute = a.mute
    a.mute = True; a.shoot(24); buttons(a, *STEP_UP); a.shoot(start - 134); a.mute = mute; a.takes['f'].clear(); pics = []; own = a.note
    for k in range(0 if mute else 24): a.pages_on(100)                                                  # the game stands still while Link reads it
    def see(s): g = s.cmd('pic', had=-1); pics.append(hash(g.get('d'))); return own(s)
    a.note = see; a.shoot(long); marks['back'] = at(); a.cmd('key', k='BUTTON_THUMBL'); a.shoot(1); a.cmd('key', k='BUTTON_X'); n = 0
    while n < long and pics[-1] != pics[0]: a.shoot(1); n += 1
    marks['there'] = at(); print('osd', a.osd(), 'rewound', n, 'frames, the first picture again:', pics[-1] == pics[0], a.takes['f'][0]['note'], a.takes['f'][marks['back'] - 1]['note'], a.takes['f'][-1]['note'])
    for k in ('BUTTON_X', 'BUTTON_THUMBL'): a.cmd('key', k=k, down=False)
    done(a, 'rewind', marks=marks)


# ---------------------------------------------------------------- the second batch
def shut(a, y=440): return lambda: a.mute or a.finger(a.link, 320, y)


def tap(a, k, frames=14):
    """a button of the pad, down for two film frames, and what comes of it"""
    a.pad(k); a.shoot(2); a.pad(0); a.shoot(frames)


def exits(w): return tuple(e['zone'] for e in w.rooms[w.room()]['exits'])


def timed(a, ev):
    """things to do at some film frames of the take, whoever is filming then (the walker, say): {frame: a function}"""
    shoot = a.shoot; a.shoot = lambda n=1, do=None, note=None: shoot(n, lambda i: ev.pop(len(a.takes['f']), lambda: 0)(), note); return ev


def stroll(a, way, n):
    """a few steps one way, so the picture above is alive, and a stop"""
    a.pad(way); a.shoot(n); a.pad(0); return len(a.takes['f'])


def t_coming(steps=236):
    """the steps to the next fight run out on the walk, and Link turns to the fight by itself"""
    a, w = ready(KS + 'tun.state', 2, 'party', names=True); marks = film(a, w); at = lambda: len(a.takes['f']); w.poke(w.lead() + 0x218, steps + 124, 4); up = {58730: 1.5708}; go = (2745, 4275); mute = a.mute; a.mute = True
    steer(w, go, up, avoid=exits(w), frames=120); a.mute = mute; still(a, 12); a.takes['f'].clear(); marks['steps'] = w.u32(w.lead() + 0x218)
    ok = steer(w, go, up, avoid=exits(w), frames=700, stop=lambda w: w.sig()['scene'] != 1); a.pad(0); marks['fight'] = at(); n = wait(a, lambda: w.sig()['load'] == 1, 90); n2 = wait(a, lambda: w.sig()['load'] != 1, 200); marks['there'] = at(); a.shoot(165)
    print('walked', ok, marks, n, n2, 'enemies', [(hex(w.u16(q + 0x404)), w.u16(q + 0x410)) for q in w.foes()]); done(a, 'coming', marks=marks)


def t_spoils():
    """a fight with all three: what each of the two enemies can leave behind"""
    a, w = ready(KS + 'fgt.state', 2, names=True); marks = film(a, w); a.note = lambda s: tuple(w.u16(q + 0x410) for q in w.foes()); still(a); print('lists on the page', a.mute or a.link.E("document.querySelectorAll('.drops').length"))
    play(a, 196, {32: on(a, '.drops', 1), 94: shut(a), 112: on(a, '.drops', 0), 164: shut(a)}); done(a, 'spoils', marks=marks)


def t_level():
    """the level-up page the fight brought: Link says where the points do most good, and each one put there turns green"""
    a, w = ready(KS + 'lvl.state', 2); marks = film(a, w); at = lambda: len(a.takes['f']); left = lambda: w.u32(w.ptr(w.A + 0x358) + 0x300); a.note = lambda s: left(); still(a); a.shoot(34); had = [left()]
    for k in (DOWN, CROSS, CROSS, DOWN, CROSS, CROSS): marks.setdefault('keys', []).append(at()); tap(a, k, 15); had.append(left())
    a.shoot(56); print(marks, 'points left', had, a.mute or a.link.E("[...document.querySelectorAll('.lvup [data-t]')].map(e=>e.dataset.t).join(' ')")); done(a, 'level', marks=marks)


def t_lives():
    """the map's corner on the walk: what can attack in this room. The kinds met are kept on the device; here all but two are put down as met"""
    a, w = ready(KS + 'hal.state', 2, 'map', names=True); marks = film(a, w); a.link.E("n=>{const k=KDStory.lives(S(),n);k.slice(0,-2).forEach(x=>KDStory.met(x.t));return k.length}", w.room()) if not a.mute else 0; settled(a, 60)
    print('kinds', a.mute or a.link.E("n=>KDStory.lives(S(),n).map(x=>[x.t.toString(16),x.met])", w.room())); timed(a, {34: on(a, '.foetab'), 122: shut(a)})
    ok = steer(w, (-1800, 700), {60888: 1.5708}, avoid=exits(w), frames=320); a.pad(0); marks['stood'] = len(a.takes['f']); a.shoot(max(4, 164 - len(a.takes['f']))); print('walked', ok, w.pos(), marks); done(a, 'lives', marks=marks)


def t_around():
    """the map's three sizes, the view going along with the leader; a finger looks round, and the view goes back by itself; then the camera's picture and the map trade places, and back"""
    a, w = ready(KS + 'wal.state', 2, 'map'); marks = film(a, w); at = lambda: len(a.takes['f']); settled(a, 60); size = on(a, '.ztag'); swap = on(a, '#main .thumb'); ev = timed(a, {20: size, 50: size})
    walk = lambda n: (steer(w, (-4300, 6900), {76048: -1.5708}, avoid=exits(w), frames=n, ledge=True), a.pad(0)); walk(220); marks['stood'] = at(); a.shoot(6); marks['drag'] = at()
    ev[at()] = lambda: a.mute or a.drag(a.link, [(130 + 250 * (1 - (1 - k / 26) ** 2), 300 - 130 * (1 - (1 - k / 26) ** 2)) for k in range(27)]); a.shoot(42); marks['wait'] = at(); a.run(200) if not a.mute else 0; marks['back'] = at(); a.shoot(32)
    marks['view'] = at(); ev[at()] = swap; a.shoot(12); walk(60); a.shoot(12); marks['map'] = at(); ev[at()] = swap; a.shoot(30)
    print('at', w.pos(), marks, a.mute or a.link.E('KDMapLive.state()')); done(a, 'around', marks=marks)


def t_diary(item=118):
    """a diary in the room's list on the MAP: its pages, one by one"""
    a, w = ready(KS + 'pho.state', 2, 'map'); marks = film(a, w); settled(a, 60); n = [i['item'] for i in w.rooms[w.room()]['items']].index(item); nxt = on(a, '#popin .pg .chip', 1); prv = on(a, '#popin .pg .chip', 0)
    play(a, 210, {24: on(a, '.mitem', n), 64: nxt, 86: nxt, 108: nxt, 130: nxt, 152: prv, 184: shut(a)}); done(a, 'diary', marks=marks)


def t_cards():
    """DETAILS: a tap on somebody's card opens their sheet"""
    a, w = ready(KS + 'lab.state', 2, 'party'); marks = film(a, w); settled(a, 60); marks['stood'] = stroll(a, DOWN, 44)
    play(a, 186, {6: on(a, '.summary', 0), 50: shut(a), 62: on(a, '.summary', 1), 106: shut(a), 118: on(a, '.summary', 2), 164: shut(a)}); print(w.pos(), w.free()); done(a, 'cards', marks=marks)


def t_saves():
    """save states from Link's own page: SAVE on an empty slot at once, LOAD after a second tap, and the game is somewhere else"""
    a, w = ready(KS + 'wal.state', 2, 'party'); marks = film(a, w); f = '%s/states/Koudelka.slot2' % a.sd; ago = int((time.time() - 26 * 3600) * 1000)
    for x in ('state', 'jpg', 'json'): shutil.copyfile('%s/slots/3.%s' % (SHOOT, x), f + '.' + x)
    j = json.load(open(f + '.json')); j['t'] = ago; json.dump(j, open(f + '.json', 'w'), separators=(',', ':')); FAKE and madeup(3, f + '.jpg')
    a.dry(60); a.combo('BUTTON_THUMBL', 'BUTTON_L1'); time.sleep(.6); FAKE and madeup(2, '%s/states/Koudelka.slot1.jpg' % a.sd); settled(a, 120); chip = lambda k, i: ".stc[data-slot='%d'] [aria-label='%s SLOT %d']" % (i, k, i)
    play(a, 214, {16: on(a, '#gearbtn span'), 46: on(a, chip('SAVE', 3)), 104: on(a, chip('LOAD', 2)), 128: on(a, chip('LOAD', 2))}); print('room', w.room(), a.osd()); done(a, 'saves', marks=marks)


def t_fast():
    """Link's FF tab: three times as fast, and back"""
    a, w = ready(KS + 'bri.state', 2, 'map'); marks = film(a, w); at = lambda: len(a.takes['f']); go = (3825, 11565); up = {k: 1.5708 for k in (68396, 68504, 68777)}; z = exits(w); mute = a.mute; a.mute = True; steer(w, go, up, avoid=z, frames=60); a.mute = mute; still(a, 12); a.takes['f'].clear()
    timed(a, {40: on(a, '#bot .ff'), 128: on(a, '#bot .ff')}); ok = steer(w, go, up, avoid=z, frames=2 * 170); a.pad(0); a.shoot(6)
    print('walked', ok, w.pos(), at()); done(a, 'fast', marks=marks)


def t_tour(stay=38):
    """APP TOUR on Link: a frame goes from part to part, each with its words; a tap on NEXT goes on"""
    a, w = ready(KS + 'out.state', 2, 'party'); marks = film(a, w); a.note = lambda s: a.mute or s.link.E("(document.querySelector('#tour .thd [data-t]')||{dataset:{}}).dataset.t||''"); settled(a, 60); a.mute or a.link.E('KDTour.again()'); still(a, 4); marks['steps'] = []; seen = []
    for k in range(16):
        marks['steps'].append(len(a.takes['f'])); a.shoot(stay); seen.append(a.mute or a.link.E("[...document.querySelectorAll('#tour .thd [data-t], #tour .tbn')].map(e=>e.dataset.t||e.textContent).join('/')"))
        if not a.mute and a.link.E("!!document.querySelector('#tour.on')"): on(a, '#tour .tbn.go')()
        else: break
    print(seen); done(a, 'tour', marks=marks)


def t_far():
    """the STORY tab as the save has it: what is still open, and the progress part by part"""
    a, w = ready(KS + 'mus.state', 2, 'story'); marks = film(a, w); settled(a, 60); marks['stood'] = stroll(a, DOWN, 42)
    play(a, 172, {6: on(a, '.oprow'), 68: shut(a), 84: on(a, '.prog'), 150: shut(a)}); print(w.pos(), w.free()); done(a, 'far', marks=marks)


def sign(a, marks):
    """the end card's field under a finger, a made-up name on the whole screen, and SAVE"""
    from signature import strokes
    if a.mute: return
    at = lambda: len(a.takes['f']); on(a, '#sigbox')(); a.shoot(16); marks['field'] = at(); x, y, W, H = a.link.E("(r=>[r.x,r.y,r.width,r.height])(document.querySelector('#padbox canvas').getBoundingClientRect())"); S = strokes(x + W * .13, y + H * .62, W * .745); marks['strokes'] = []
    for s, per in zip(S, (6, 8, 13)): a.drag(a.link, s, per, 15); marks['strokes'].append(at()); a.shoot(len(s) // per + 4)
    ink = [q for s in a.link.E('KDEnd.state().card.s') for q in s]; own = [((px - x) / H, (py - y) / H) for s in S for px, py in s]; off = max((abs(p - q) * H for a_, b_ in zip(ink, own) for p, q in zip(a_, b_)), default=0); print('points of ink', len(ink), 'of', len(own), 'farthest off the finger\'s way %.1f' % off, '' if len(ink) == len(own) and off < 1 else 'NOT THE FINGER\'S OWN: film it again')
    a.shoot(10); marks['save'] = at(); on(a, '#padbtn .echip[data-do="save"]')(); a.shoot(74)
    print(marks, 'scene', a.scene(), a.link.E('(e=>[e.saved,e.card.date,e.card.s.length])(KDEnd.state())'), os.listdir(a.home + '/files/signed-cards'))


def ended(name, state, first):
    """the end card, signed. The game is in play for a while before the state is loaded, as it would be: the card shows the party as Link last saw them"""
    a, w = ready(STATES + '/save1.state', 3); marks = film(a, w); settled(a, 90); a.put(state, 1, 0, 3); load(a); a.mute or a.pages_on(20); a.note = lambda s: (s.scene(), a.mute or s.link.E('KDEnd.shown()'))
    wait(a, lambda: a.mute or a.link.E('KDEnd.shown()'), 120); marks['card'] = len(a.takes['f']); a.shoot(first); sign(a, marks)
    print('the card says', a.mute or a.link.E("[...document.querySelectorAll('#endcard .kdhd [data-t], #endcard .kdparty [data-t]')].map(e=>e.dataset.t).join(' / ')"), 'scenes on film', {f['note'][0] for f in a.takes['f'] if f.get('note')}); done(a, name, marks=marks)


def t_ending():
    """SPOILER: the last movie, the card that comes by itself, and a finger that signs it"""
    ended('ending', STATES + '/end_won.state', 72)


def t_credits():
    """no spoiler: from inside the game's credits, where the staff's names roll. Link has seen no ending's movie, so its card says THE STORY IS OVER and names no ending"""
    ended('credits', KS + 'crd.state', 40)


# ---------------------------------------------------------------- the launcher
def t_slots():
    """four save states with the app's own pictures, for the launcher, in KD_SHOOT/slots"""
    d = SHOOT + '/slots'; os.makedirs(d, exist_ok=True); L = [(STATES + '/newgame.state', 0, 160), (KS + 'red_s.state', 2, 40), (KS + 'wsh.state', 2, 40), (KS + 'bag.state', 2, 40)]
    a, w = ready(*L[0][:2])
    for n, (st, disc, run) in enumerate(L):
        if n: a.put(st, 1, 0, disc); load(a)
        a.dry(run); a.cmd('key', k='BUTTON_THUMBL'); a.dry(1); a.cmd('key', k='BUTTON_L1'); a.dry(2); a.cmd('key', k='BUTTON_L1', down=False); a.cmd('key', k='BUTTON_THUMBL', down=False); a.dry(4); time.sleep(.5)
        for x in ('state', 'jpg', 'json'): shutil.copyfile('%s/states/Koudelka.slot1.%s' % (a.sd, x), '%s/%d.%s' % (d, n + 1, x))
        print(n + 1, 'room', w.room(), a.osd(), os.path.getsize('%s/%d.jpg' % (d, n + 1)), 'bytes of picture', flush=True)
    a.close()


def madeup(n, f):
    from PIL import Image, ImageDraw
    im = Image.new('RGB', (320, 240), [(60, 70, 110), (110, 80, 60), (60, 100, 80), (100, 70, 110)][n - 1]); ImageDraw.Draw(im).ellipse((90, 50, 230, 190), fill=[(150, 160, 200), (200, 170, 150), (150, 190, 170), (190, 160, 200)][n - 1]); im.save(f)


def t_launch(name='launch', kit=True):
    """the launcher's night, down to SAVE STATES, along the pictures and back. Without the kit: nothing saved, no title picture, up and down the menu"""
    a = Film('duo', shrink={'menu': 1, 'link': 2 / 3}, prefs=dict(P), kitdir=FAKE if kit else SHOOT + '/nokit'); now = time.time()
    if kit:
        for n, ago in ((1, .4), (2, 1.6), (3, 25), (4, 73)):                                              # when each was "saved": hours before now
            for x in ('state', 'jpg', 'json'): shutil.copyfile('%s/slots/%d.%s' % (SHOOT, n, x), '%s/states/Koudelka.slot%d.%s' % (a.sd, n, x))
            f = '%s/states/Koudelka.slot%d' % (a.sd, n); j = json.load(open(f + '.json')); at = int((now - ago * 3600) * 1000); j.update({k: at for k in j if k in ('t', 'time', 'at')}); json.dump(j, open(f + '.json', 'w'), separators=(',', ':'))
            for x in ('state', 'jpg', 'json'): os.utime(f + '.' + x, (at / 1000, at / 1000))
            if FAKE: madeup(n, f + '.jpg')
        a.menu.E('refresh()')
    a.pause(700)
    if a.menu.focus() is None: a.key('DPAD_DOWN', wait=300)                                               # the first press only wakes the pointer
    a.pause(500); print('the pointer on', a.menu.focus()); a.roll(); a.t0 = time.time(); a.pages_on(400); a.up_at = None; a.shoot(0); seen = []
    D, U = 'DPAD_DOWN', 'DPAD_UP'                                                                         # SAVE STATES is dim, and passed over, while there are none
    ev = {44: key(a, D), 60: key(a, 'BUTTON_A'), 84: key(a, 'DPAD_RIGHT'), 104: key(a, D), 124: key(a, 'DPAD_LEFT'), 146: key(a, 'BUTTON_B'), 164: key(a, U)} if kit else {40: key(a, D), 56: key(a, D), 112: key(a, U), 128: key(a, U)}
    for i in range(210 if kit else 150):
        if a.up_at and len(a.takes['f']) >= a.up_at[0]: a.cmd('key', k=a.up_at[1], down=False); a.up_at = None
        if i in ev: ev[i]()
        a.shoot(1)
        if i % 20 == 0: seen.append((i, a.menu.cur()[2:], a.menu.focus()))
    print(seen); done(a, name)


def t_night(): t_launch('night', False)


def t_buttons():
    """CONTROLLER BUTTONS from the launcher, with nothing of the game on show: a hotkey gets another button, and one in use swaps"""
    a = Film('duo', shrink={'menu': 1, 'link': 2 / 3}, prefs=dict(P), kitdir=SHOOT + '/nokit'); a.pause(700); a.press('settings', 'buttons'); a.pause(300)
    if a.menu.focus() is None: a.key('DPAD_DOWN', wait=300)
    print('page', a.menu.cur(), 'the pointer on', a.menu.focus(), a.menu.keys()); a.roll(); a.t0 = time.time(); a.pages_on(400); a.up_at = None; a.shoot(0); seen = []; D, R = 'DPAD_DOWN', 'DPAD_RIGHT'
    ev = {24: key(a, R), 40: key(a, D), 54: key(a, D), 72: key(a, 'BUTTON_A'), 104: key(a, 'BUTTON_R2')}
    for i in range(170):
        if a.up_at and len(a.takes['f']) >= a.up_at[0]: a.cmd('key', k=a.up_at[1], down=False); a.up_at = None
        if i in ev: ev[i]()
        a.shoot(1)
        if i % 10 == 0: seen.append((i, a.menu.focus(), a.menu.label(a.menu.focus()) if a.menu.focus() else ''))
    print(seen); done(a, 'buttons')


if __name__ == '__main__':
    REHEARSE = '-r' in sys.argv
    for n in sys.argv[1:]:
        if n != '-r': globals()['t_' + n]()
