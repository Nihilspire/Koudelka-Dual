"""The real app, feature by feature (0.14; app.py runs it). One group a run: python3 tests/app/app_test.py GROUP, each well under two minutes, so they
can run side by side; with no group it lists them. After: bash tests/app/build.sh, and the kit once (the group "kit" makes it from Disc 1, as the
launcher does, and leaves it for the others). The states are ~/koudelka-work/states' (KD_STATES for another folder): rnd81 is a random
fight, end_won the movie after the last fight, both made in the driver."""
import atexit, datetime, glob, hashlib, json, os, re, shutil, struct, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from app import App, Checks, OUT, PAD, SCREENS, WORK
ROOT = os.environ.get('KDROOT') or os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../..')
S1, S2 = WORK + '/states/save1.state', WORK + '/states/save2.state'                  # Disc 4 room 89, Disc 3 room 83
CARD, NEWG = WORK + '/saves/koudelka.1071.mcd', WORK + '/states/newgame.state'
STATES = os.environ.get('KD_STATES') or WORK + '/states'
A, G = 0x800AF470, 0x800B4DD0
# the pad's bits as the game reads them (psxlink.c)
CROSS, SQUARE, SELECT, START, UP, DOWN, LEFT, RIGHT, CIRCLE, TRIANGLE, L1, R1 = (1 << i for i in range(12))
t = Checks()


def scene(a): p = a.u(A); return a.u(p + 0x368) if p > 0x80000000 else -1
def load(a): p = a.u(A); return a.u(p + 0x398) if p > 0x80000000 else -1
def room(a): p = a.u(a.u(A) + 0x328); return a.u(p + 0x14C) if p > 0x80000000 else -1
def leader(a): p = a.u(a.u(A) + 0x328); return a.u(p + 0xC0)
def at(a): x = a.u(leader(a) + 0x1B8); return struct.unpack('<3i', a.ram(x + 0x34, 12))
def sent(a): return a.cmd('sent')[0]
def seat(a, slot, state, boot, disc, dev=False):
    """a state put in a slot the way the app writes one: the file and its note"""
    f = '%s/states/Koudelka.%s' % (a, slot); shutil.copyfile(state, f + '.state')
    if boot is not None: json.dump(dict(boot=boot, disc=disc, **({'dev': 1} if dev else {})), open(f + '.json', 'w'), separators=(',', ':'))
def home(**slots):
    """a home folder of its own with states in it: slot1=(state, boot, disc)"""
    import tempfile
    h = tempfile.mkdtemp(prefix='run-', dir=OUT); os.makedirs(h + '/sdcard/Koudelka/states')
    if not os.environ.get('KD_KEEP'): atexit.register(shutil.rmtree, h, True)
    for n, v in slots.items(): seat(h + '/sdcard/Koudelka', n, *v)
    return h
def app(*k, **kw):
    kw.setdefault('kit', True); kw.setdefault('prefs', {}); a = App(*k, **kw); a.pause(700); return a
def begin(a, *rows):
    """from the launcher into the game"""
    a.press(*(rows or ('start',))); return a.until(a.playing, 20000)
def clean(a, name, past=(), errors=()):
    """nothing went wrong behind the screens: no fault in the app, no page error, nothing gone past the app to Android"""
    f = a.cmd('faults'); t(name + ': no fault in the app', not f, f[:3])
    e = [x for x in a.errors if not any(y in x for y in errors)]; t(name + ': no page error', not e, e[:3])
    p = [x for x in a.past() if not any(y in x for y in past)]; t(name + ': nothing went past the app to Android', not p, p[:4])
def same(a, b, pct=3): return abs(a - b) <= max(a, b) * pct / 100


# ---------------------------------------------------------------- the pictures from the disc
def g_kit():
    """the first start with discs: the launcher makes the disc's pictures itself, and Link shows them"""
    a = App(prefs={}, card=CARD); a.pause(500); t('the first start: START there, and the line says the disc is being read', a.menu.keys()[0] == 'start' and 'READING THE DISC' in a.menu.line(), a.menu.line())
    ok = a.until(lambda: a.menu.E('kitReady()'), 150000, 400); g = a.home + '/files/gen/kit'
    m = json.load(open(g + '/manifest.json')) if ok else {}; t('the kit is made in the launcher', ok and m['v'] == 7 and m['disc'] == 1 and len(m['pics']) > 850, (ok, a.menu.line(), len(m.get('pics', ()))))
    none = [k for k, p in m.get('pics', {}).items() if not p.get('none') and not os.path.getsize('%s/%s.%s' % (g, k, p.get('f', 'png')))]
    t('every picture it lists is there, with the map and the monsters', not none and all(os.path.getsize('%s/%s.json' % (g, x)) > 5000 for x in ('map', 'foes')), none[:4])
    t('no half-written file is left', not glob.glob(g + '/**/*.part', recursive=True)); a.pause(600)
    t('the launcher shows the title from it', a.menu.E("!!document.querySelector('#s-launch img.logo')&&document.querySelector('#s-launch img.logo').naturalWidth>0"), a.menu.line())
    t('the line is back to the discs', 'ALL FOUR DISCS READY' in a.menu.line() and 'PICTURES' not in a.menu.line(), a.menu.line())
    t('Link\'s quiet screen has them too, without a restart', a.until(lambda: a.link.E("[...document.querySelectorAll('#wait img')].some(e=>e.naturalWidth>0)"), 9000), a.link.E("document.getElementById('wait')&&document.getElementById('wait').innerHTML.length"))
    a.press('settings', 'system'); t('SYSTEM > DISC PICTURES: MADE', a.menu.label('kit') == 'DISC PICTURES: MADE', a.menu.label('kit'))
    clean(a, 'the kit')
    if ok and not os.path.isdir(OUT + '/kit'): shutil.copytree(g, OUT + '/kit.new'); os.rename(OUT + '/kit.new', OUT + '/kit')
    a.close()


# ---------------------------------------------------------------- the launcher and its pages
def g_launch():
    """every page and row of the launcher, on each device, worked by touch; then by the pad alone"""
    for dev in ('duo', 'thor', 'konkr'):
        a = app(dev, card=CARD, home=home(slot1=(S1, 3, 3))); m = a.menu; one = len(SCREENS[dev]) == 1
        t(dev + ': the launcher', m.cur() == 's-launch' and m.keys() == ['start', 'states', 'discs', 'settings', 'exit'], m.keys())
        a.press('states'); t(dev + ': SAVE STATES opens', m.cur() == 's-states'); a.key('BUTTON_B'); t(dev + ': B goes back', m.cur() == 's-launch')
        a.press('discs'); t(dev + ': CHANGE DISCS', m.cur() == 's-discs' and all('DISC %d: KOUDELKA' % n in m.line().upper() for n in (1, 2, 3, 4)), m.line()); a.key('BACK'); t(dev + ': Back goes back', m.cur() == 's-launch')
        a.press('settings'); rows = m.keys(); bad = []
        for k in rows[:-1]:
            a.press(k); s = m.cur(); a.key('BACK'); bad += [] if s.startswith('s-') and s != 's-settings' and m.cur() == 's-settings' else [(k, s, m.cur())]
        t(dev + ': every page of SETTINGS opens and Back leaves it', len(rows) == 9 and not bad, (rows, bad))
        a.press('sback'); t(dev + ': BACK on the page', m.cur() == 's-launch'); a.touch(5, 5); t(dev + ': a tap beside the rows does nothing', m.cur() == 's-launch' and not a.get('running'))
        clean(a, dev); a.close()
    a = app(card=CARD); m = a.menu; keys = []
    a.key('DPAD_DOWN'); keys.append(m.focus())
    for _ in range(4): a.key('DPAD_DOWN', 40, 60); keys.append(m.focus())
    t('the pad: down goes through the rows', keys[:4] and len(set(keys)) >= 4, keys)
    a.key('DPAD_UP'); a.pause(50)
    while m.focus() != 'settings': a.key('DPAD_DOWN', 40, 60)
    a.key('BUTTON_A'); t('A opens SETTINGS, the cursor on its first row', m.cur() == 's-settings' and m.focus() == 'picture', m.focus())
    a.key('BUTTON_A'); f0 = m.focus(); a.key('BUTTON_START'); t('START on a page of the launcher starts nothing', not a.get('running') and m.cur() == 's-picture', f0)
    a.axes(HAT_Y=1); a.pause(60); a.axes(HAT_Y=0); a.pause(100); f1 = m.focus(); t('a pad\'s hat moves the cursor one row', f1 != f0 and m.keys().index(f1) == m.keys().index(f0) + 1, (f0, f1))
    a.axes(Y=1); a.pause(80); a.axes(Y=0); a.pause(100); f2 = m.focus(); t('so does the stick', m.keys().index(f2) == m.keys().index(f1) + 1, (f1, f2))
    a.key('BUTTON_B'); a.key('BUTTON_B'); t('B twice: the launcher', m.cur() == 's-launch'); a.key('BUTTON_B'); a.pause(200)
    t('B on the launcher stays in the app', m.cur() == 's-launch' and not [x for x in a.past(False) if 'closes' in x or 'finish' in x], a.past(False))
    a.key('BUTTON_START'); t('START there starts the game', a.until(a.playing, 15000)); clean(a, 'the pad'); a.close()


def g_settings():
    """every setting: a press changes it, the pref is written, and as many presses as it has values bring it back"""
    a = app(card=CARD, home=home(slot1=(S1, 3, 3))); m = a.menu
    def prefs(): return a.cmd('prefs', name='koudelka')
    first = prefs(); a.press('settings')
    PAGES = {'picture': {'layout': 3, 'swap': 2, 'look': 4, 'hires': 2, 'smooth': 2, 'integer': 2, 'bezel': 2, 'fps': 2}, 'game': {'mute': 2, 'res': 2, 'rewind': 2, 'fast': 2, 'sas': 2},
             'link': {'linkon': 2}, 'controls': {'pad': 3, 'sdp': 2, 'spn': 14, 'touch': 3, 'stick': 3, 'op': 17}, 'system': {'hle': 2, 'scene': 2}}
    for p, rows in PAGES.items():
        a.press(p)
        for k, n in rows.items():
            seen = [m.label(k)]
            for i in range(n):
                a.press(k, wait=110); a.until(lambda: m.label(k) != seen[-1], 1500)
                seen.append(m.label(k))
            t('%s > %s: %d values and round again' % (p, k, n), len(set(seen[:n])) == n and seen[n] == seen[0], seen)
        a.key('BACK')
    last = prefs(); odd = {k: (first.get(k), v) for k, v in last.items() if k in first and first[k] != v}; t('nothing else changed on the way', not odd, odd)
    t('they are kept as prefs', all(k in last for k in ('layout', 'swapScreens', 'screen', 'hires', 'smooth', 'integer', 'bezel', 'showFps', 'muted', 'resume', 'rewind', 'overclock', 'showAtStart', 'link',
                                                       'padType', 'stickThreshold', 'touchMode', 'stickMode', 'opacity', 'hleBios', 'scene')), sorted(last))
    a.press('system', 'lic'); a.pause(300); lic = m.E("document.querySelector('.lic').textContent"); t('LICENCES: the texts from the app', len(lic) > 20000 and 'GNU GENERAL PUBLIC LICENSE' in lic and 'rcheevos' in lic, len(lic)); a.key('BACK'); a.key('BACK')
    a.press('buttons'); a.press('bind0'); t('CONTROLLER BUTTONS: a cell waits for its button', a.get('bindWait') == 0 and 'PRESS A BUTTON' in m.label('bind0'), m.label('bind0'))
    a.key('BUTTON_Y'); t('Y pressed: CROSS has Y and TRIANGLE has A, swapped', m.label('bind0') == 'CROSS: Y' and m.label('bind9') == 'TRIANGLE: A' and a.get('bindWait') == -1, (m.label('bind0'), m.label('bind9')))
    a.press('hot5'); a.key('BUTTON_THUMBR'); t('a hotkey on R3: SWAP SCREENS', m.label('hot5') == 'SWAP SCREENS: R3' and 'NONE' in m.label('bind15'), (m.label('hot5'), m.label('bind15')))
    a.press('hot6'); a.key('BACK'); t('Back takes the wait away, not the page', a.get('bindWait') == -1 and m.cur() == 's-buttons', (a.get('bindWait'), m.cur()))
    a.press('bindreset'); a.pause(150); t('BACK TO DEFAULTS', m.label('bind0') == 'CROSS: A' and m.label('hot5').endswith('NONE') and m.label('bind15') == 'R3: R3', (m.label('bind0'), m.label('hot5'), m.label('bind15')))
    clean(a, 'settings'); a.close()


# ---------------------------------------------------------------- playing, pausing, leaving
def g_play():
    """START, the pad in the game, the pause menu every way, and buttons that were held as it opened"""
    a = app(card=CARD); m = a.menu; t('START GAME', begin(a), a.toasts()); f0, t0 = a.frames(), time.time(); a.pause(3000)
    fps = (a.frames() - f0) / (time.time() - t0); t('60 frames a second', 57 < fps < 63, fps); t('sound is written as it plays', a.cmd('sound')['written'] > 100000, a.cmd('sound'))
    t('the game has the keys, not the pages', a.cmd('tree')[0]['focus'] == 'GameView', a.cmd('tree')[0]['focus'])
    for name, key in (('SELECT and START together', ('BUTTON_SELECT', 'BUTTON_START')), ('Back', ('BACK',)), ('the pad\'s home button', ('BUTTON_MODE',)), ('Esc', ('ESCAPE',))):
        a.down(*key); a.pause(80); a.up(*key); a.pause(250); up = a.get('menuVisible') and m.cur() == 's-pause' and a.get('emu.paused')
        a.key('BUTTON_B'); t(name + ' opens the pause menu, and B goes back to the game', up and a.playing() and not a.get('emu.paused'), (up, a.playing()))
    a.key('BACK'); a.key('BACK'); t('Back in the pause menu goes back to the game too', a.playing())
    a.key('BACK'); f0 = a.frames(); a.pause(600); t('paused: not one frame', a.frames() == f0); a.key('BUTTON_START'); t('START goes on', a.playing()); a.pause(200); t('and that START isn\'t the game\'s', not a.get('held'), a.get('held'))
    # a button held as the menu opens (0.13: it stayed pressed)
    for how, by in (('Back', lambda: a.key('BACK')), ('Link\'s PAUSE GAME', lambda: (a.link.E('openSet()'), a.pause(200), a.link.E('pauseGame()'), a.pause(200)))):
        a.down('BUTTON_A', 'DPAD_RIGHT'); a.pause(150); h = list(a.get('held')); by(); up = a.get('menuVisible'); a.up('BUTTON_A', 'DPAD_RIGHT'); a.pause(80)
        if not a.get('menuVisible'): t('%s: a held A isn\'t a press in the menu' % how, False, m.cur()); continue
        a.press('resume'); t('%s with A and right held: nothing stays pressed afterwards' % how, len(h) == 2 and up and a.playing() and not a.get('held'), (h, up, a.get('held')))
    # the menu's own row, twice asked
    a.pause(400); a.key('BACK'); fr = a.frames(); a.press('reset'); t('RESET asks first', m.label('reset') == 'SURE?' and 'PRESS AGAIN' in m.line(), m.label('reset'))
    a.pause(450); a.press('reset'); a.pause(1500); t('the second press resets and goes on playing', a.playing() and scene(a) != 1, scene(a))
    a.key('BACK'); a.press('ff'); a.press('resume'); t('FAST FORWARD from the menu', a.get('emu.fastForward')); f0, t0 = a.frames(), time.time(); a.pause(1500); t('it is faster than the game', (a.frames() - f0) / (time.time() - t0) > 90, (a.frames() - f0) / (time.time() - t0))
    a.key('BACK'); a.press('tolaunch'); a.pause(500); t('QUIT TO TITLE: the launcher with CONTINUE first', m.cur() == 's-launch' and m.keys()[0] == 'cont' and not a.get('running'), m.keys())
    t('fast forward went with the game', not a.get('emu.fastForward')); t('the card and the place are saved', 'Koudelka.resume.state' in a.files('states') and 'Koudelka.srm' in a.files('saves'), a.files('states'))
    a.press('cont'); t('CONTINUE plays on', a.until(a.playing, 15000) and not a.get('emu.fastForward')); a.key('BACK'); a.press('tolaunch'); a.pause(300)
    a.press('start'); t('START GAME asks when there is a place to go on from', m.label('start') == 'SURE?' and not a.get('running'), m.label('start')); a.pause(5300); t('the question goes by itself', m.label('start') == 'START GAME', m.label('start'))
    a.press('start'); a.pause(450); a.press('start'); t('and the second press starts it', a.until(a.playing, 15000))
    clean(a, 'play'); a.close()


def g_pad():
    """what the game gets: every button, the stick as d-pad, L3's combos and no key reaching Android"""
    a = app(card=CARD, home=home(slot1=(S1, 3, 3))); begin(a); a.pause(500); got = {}
    KEYS = {'BUTTON_A': 0, 'BUTTON_X': 1, 'BUTTON_SELECT': 2, 'BUTTON_START': 3, 'DPAD_UP': 4, 'DPAD_DOWN': 5, 'DPAD_LEFT': 6, 'DPAD_RIGHT': 7, 'BUTTON_B': 8, 'BUTTON_Y': 9, 'BUTTON_L1': 10, 'BUTTON_R1': 11,
            'BUTTON_L2': 12, 'BUTTON_R2': 13, 'BUTTON_THUMBL': 14, 'BUTTON_THUMBR': 15}
    for k, bit in KEYS.items(): a.down(k); a.pause(40); got[k] = sent(a); a.up(k); a.pause(40); got[k] = (got[k], sent(a))
    bad = {k: v for k, v in got.items() if v != (1 << KEYS[k], 0)}; t('all 16 buttons: down is its own bit, up is none', not bad, bad)
    a.axes(X=1.0, Y=-0.5); a.pause(60); r = a.cmd('sent'); a.axes(X=0.0, Y=0.0); a.pause(60); t('the left stick', r[1] == 32767 and abs(r[2] + 16384) <= 1 and a.cmd('sent')[1:] == [0] * 4, r)
    a.axes(Z=-1.0, RZ=1.0); a.pause(60); r = a.cmd('sent'); a.axes(Z=0.0, RZ=0.0); a.pause(60); t('the right stick', r[3:] == [-32767, 32767] and r[0] == 0, r)
    a.axes(X=0.1); a.pause(60); r = a.cmd('sent'); a.axes(X=0.0); t('a worn stick\'s drift isn\'t a push', r[1] == 0, r)
    a.axes(HAT_X=-1); a.pause(60); r = sent(a); a.axes(HAT_X=0); a.pause(60); t('a hat d-pad', r == 64 and sent(a) == 0, r)
    m = a.menu; a.key('BACK'); a.press('psettings', 'buttons'); a.press('hot5'); a.key('BUTTON_B'); a.press('hot5'); a.key('BUTTON_C'); w = m.label('bind8'); [a.key('BACK') for _ in range(3)]; a.pause(200); a.past()
    a.down('BUTTON_B'); a.pause(60); s = sent(a); a.up('BUTTON_B'); a.pause(200); t('B with no job: nothing in the game, and no Back from Android either', w == 'CIRCLE: NONE' and s == 0 and a.playing() and not a.get('menuVisible') and not [x for x in a.past(False) if 'became' in x], (w, s, a.past()))
    a.key('BACK'); k0 = m.focus(); bad = {}
    for k in ('BUTTON_X', 'BUTTON_Y', 'BUTTON_L1', 'BUTTON_R1', 'BUTTON_L2', 'BUTTON_R2', 'BUTTON_THUMBL', 'BUTTON_SELECT'):
        a.key(k); a.pause(60)
        if m.cur() != 's-pause' or m.focus() != k0 or [x for x in a.past(False) if 'became' in x]: bad[k] = (m.cur(), m.focus(), a.past())
    t('in the menu: a pad\'s other keys do nothing, there or in Android', not bad, bad); ks = m.keys(); a.axes(Y=1.0); a.pause(120); a.axes(Y=0.0); a.pause(80); k1 = m.focus(); a.axes(HAT_Y=1); a.pause(120); a.axes(HAT_Y=0); a.pause(80); k2 = m.focus()
    t('the stick and the hat move through the menu', [ks.index(k) - ks.index(k0) for k in (k1, k2)] == [1, 2] and sent(a) == 0, (k0, k1, k2)); a.key('BACK')
    clean(a, 'the pad'); a.close()


# ---------------------------------------------------------------- save states
def dis(a): return a.cmd('native', m='discIndex')
def slot(a, n, op, wait=300):
    """SAVE or LOAD on the SAVE STATES page, asked twice where it asks"""
    k = ('ss' if op == 'save' else 'sl') + str(n); a.press(k)
    if a.menu.E("stArm") is None: return a.pause(wait)
    a.pause(450); a.press(k); a.pause(wait)
def twice(a, k):
    """a double tap on one of the menu's buttons: how far apart the page had the two (ms, by its own clock). The app takes a second tap within 350 ms for no answer"""
    m = a.menu; m.E("window._tp=[];if(!window._tpOn){_tpOn=1;addEventListener('click',()=>{_tp.push(performance.now())},true)}")
    a.press(k, wait=0); m.pg.touchscreen.tap(*m.at(k)); g = m.E('_tp'); return g[1] - g[0] if len(g) == 2 else -1
def held(a): p = a.u(a.u(A) + 0x328); return a.u(0x800AE630, 1) or a.u(p + 0x1A4)         # a message up, or the game leading the leader
def free(a):
    """closes the message a state has up (the game takes the press only once its words are out)"""
    for _ in range(12):
        if not held(a): a.pause(200); return not held(a)
        a.key('BUTTON_A', 60, 300)
def far(p, q): return abs(q[0] - p[0]) + abs(q[2] - p[2])
def walks(a, *pads):
    """how far the leader goes: down, or the first other way that's open (up at room 83's altar has a message)"""
    free(a); p = at(a); d = 0
    for k in pads or ('DPAD_DOWN', 'DPAD_LEFT', 'DPAD_RIGHT'):
        a.down(k); a.pause(900); a.up(k); a.pause(80); d = max(d, far(p, at(a)))
        if d > 200: break
    return d
def linked(a): return a.link and not a.link.E("document.getElementById('app').classList.contains('quiet')")
def g_states():
    """the four slots from the launcher, the pause menu, Link and L3's combos, and the quick state: two saves on two different discs"""
    a = app(card=CARD, home=home(slot1=(S1, 3, 3), slot2=(S2, 2, 2))); m = a.menu
    a.press('states'); t('the launcher: SAVE dim, LOAD on the two used slots', m.off('ss1') and m.off('ss4') and not m.off('sl1') and not m.off('sl2') and m.off('sl3'), [m.off(k) for k in ('ss1', 'sl1', 'sl3')])
    g = twice(a, 'sl1'); q = m.E('stMsg'); a.pause(400); early = a.get('running')
    t('LOAD asks first, and a double tap isn\'t an answer', 0 < g < 350 and 'Tap again to load slot 1' in q and not early, ('%d ms apart' % g, q, early)); a.press('sl1')
    t('the second tap starts the game from slot 1', a.until(a.playing, 15000) and a.until(lambda: room(a) == 89, 4000), (a.toasts(False), room(a)))
    t('Disc 4 is in the drive, and the line says LOADED SLOT 1', a.get('bootSlot') == 3 and dis(a) == 0 and 'LOADED SLOT 1' in a.osd(), (a.get('bootSlot'), dis(a), a.osd()))
    f = a.frames(); a.pause(1000); t('it plays on', a.frames() - f > 40 and scene(a) == 1, (a.frames() - f, scene(a))); t('the leader walks', walks(a) > 200)
    # the other save, from another disc
    a.key('BACK'); t('PAUSED ON DISC 4', a.until(lambda: 'PAUSED ON DISC 4' in m.line(), 3000), m.line()); a.press('states'); slot(a, 2, 'load')
    t('slot 2 from the pause menu: the game starts again from Disc 3', a.until(lambda: a.playing() and room(a) == 83, 15000) and a.get('bootSlot') == 2 and dis(a) == 0, (room(a), a.get('bootSlot'), dis(a)))
    t('the leader walks within a second or two', walks(a) > 200)
    a.key('BACK'); a.press('states'); slot(a, 3, 'save', 700); t('SAVE on an empty slot at once', m.E('stMsg') == 'SAVED TO SLOT 3' and m.cur() == 's-states', m.E('stMsg'))
    n = json.load(open(a.sd + '/states/Koudelka.slot3.json')); t('its state, picture and note', {'Koudelka.slot3.state', 'Koudelka.slot3.jpg'} <= set(a.files('states')) and abs(n.pop('t') / 1000 - time.time()) < 60 and n == {'boot': 2, 'disc': 2}, (n, a.files('states')))
    t('the card shows the picture', a.until(lambda: m.E("(e=>e&&e.naturalWidth===192&&e.naturalHeight===144)([...document.querySelectorAll('#s-states .card')][2].querySelector('img'))"), 3000))
    was = os.stat(a.sd + '/states/Koudelka.slot3.state').st_mtime_ns; a.pause(30); slot(a, 3, 'save', 700); t('SAVE over it asks, then saves', os.stat(a.sd + '/states/Koudelka.slot3.state').st_mtime_ns > was and m.E('stMsg') == 'SAVED TO SLOT 3', m.E('stMsg'))
    a.press('stback'); t('BACK: the pause menu', m.cur() == 's-pause'); a.press('resume')
    # Link's four cards
    l = a.link; free(a); t('Link is linked', a.until(lambda: linked(a), 9000), l.E("document.getElementById('app').className"))
    l.E('openSet()'); a.pause(300); btn = lambda k, i: ".stc[data-slot='%d'] [aria-label='%s SLOT %d']" % (i, k, i)
    a.on(btn('SAVE', 4), 700); t('Link: SAVE on an empty slot at once', l.E('stMsg') == 'SAVED TO SLOT 4' and 'Koudelka.slot4.state' in a.files('states'), l.E('stMsg'))
    a.on(btn('LOAD', 1)); q = l.E('stMsg'); a.pause(300); a.on(btn('LOAD', 1), 900)
    t('Link: LOAD slot 1 asks, then goes to Disc 4\'s save', 'Tap again to load slot 1' in q and a.until(lambda: a.playing() and room(a) == 89 and a.get('bootSlot') == 3, 15000), (q, room(a), a.get('bootSlot'))); a.pause(500)
    t('Link is quiet while the save\'s message is up', a.until(lambda: not linked(a), 4000)); free(a)
    t('and comes back by itself on the new game', a.until(lambda: linked(a) and a.link.E("!document.getElementById('set').className"), 12000), a.link.E("document.getElementById('app').className")); t('the leader walks', walks(a) > 200)
    # the quick state and L3's combos
    a.pause(300); a.key('F7'); t('quick load with none saved says so', 'NO QUICK SAVE YET' in a.osd(), a.osd()); p = at(a); a.key('F5', wait=500); t('F5: QUICK SAVED', 'QUICK SAVED' in a.osd() and 'Koudelka.quick.state' in a.files('states'), a.osd())
    walks(a, 'DPAD_DOWN'); q = at(a); a.key('F7', wait=700); r = at(a); t('F7 goes back to it', 'QUICK LOADED' in a.osd() and q != p and abs(r[0] - p[0]) + abs(r[2] - p[2]) < 60, (a.osd(), p, q, r))
    m1 = os.stat(a.sd + '/states/Koudelka.slot1.state').st_mtime_ns; a.down('BUTTON_THUMBL'); a.pause(120); a.down('BUTTON_L1'); a.pause(80); s = sent(a)
    for i in range(1, 6): a.repeat('BUTTON_L1', i); a.pause(50)
    a.up('BUTTON_L1', 'BUTTON_THUMBL'); a.pause(500); m2 = os.stat(a.sd + '/states/Koudelka.slot1.state').st_mtime_ns
    t('L3 and L1 save slot 1, and the game doesn\'t get the L1', m2 > m1 and 'SAVED TO SLOT 1' in a.osd() and not s & L1, (a.osd(), s)); p = at(a); a.pause(600)
    t('once, however long it was held', os.stat(a.sd + '/states/Koudelka.slot1.state').st_mtime_ns == m2); walks(a, 'DPAD_DOWN'); a.down('BUTTON_THUMBL'); a.pause(120); a.key('BUTTON_L2'); a.up('BUTTON_THUMBL'); a.pause(700); r = at(a)
    t('L3 and L2 load it', 'LOADED SLOT 1' in a.osd() and abs(r[0] - p[0]) + abs(r[2] - p[2]) < 60, (a.osd(), p, r)); t('nothing stays pressed', not a.get('held') and sent(a) == 0, a.get('held'))
    clean(a, 'states'); a.close()


def g_dates():
    """when a save was made, as the launcher, SAVE STATES and Link say it, where the state file kept the date of the save it replaced, as on the Retroid's shared storage (0.15)"""
    from PIL import Image
    D, M = datetime.datetime, 'JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split(); now = D.now(); back = lambda d, h, m: (now - datetime.timedelta(d)).replace(hour=h, minute=m, second=14); old, left = back(15, 11, 17), back(7, 21, 9)
    say = lambda d: '%s %d %d:%02d' % (M[d.month - 1], d.day, d.hour, d.minute)                             # the menu's words for a day before yesterday
    h = home(resume=(S1, 3, 3), slot1=(S1, 3, 3), slot2=(S2, 2, 2)); F = lambda n, e: '%s/sdcard/Koudelka/states/Koudelka.%s.%s' % (h, n, e)
    def date(n, **to): [os.utime(F(n, e), (d.timestamp(),) * 2) for e, d in to.items()]
    for n in ('resume', 'slot1', 'slot2'): Image.new('RGB', (192, 144), (90, 80, 70)).save(F(n, 'jpg'))
    date('resume', state=old, jpg=left, json=left); date('slot1', state=old, jpg=old, json=old); date('slot2', state=old, jpg=left, json=left)
    a = app(card=CARD, home=h); m = a.menu; card = lambda i: m.E("(i)=>[...document.querySelectorAll('#s-states .card')[i-1].querySelectorAll('[data-t]')].map(e=>e.dataset.t).join(' ')", i).replace('\u00a0', ' '); today = lambda s: re.search(r'TODAY \d+:\d\d', s)
    t('CONTINUE, saved by 0.14 or before over an old place: the day its picture was made, not the state file\'s', say(left) in m.line() and say(old) not in m.line(), (m.line(), say(left)))
    a.press('states'); t('and so for the slots', say(old) in card(1) and say(left) in card(2), (card(1), card(2)))
    slot(a, 1, 'load'); a.until(a.playing, 15000); a.key('BACK'); a.press('states'); pic = lambda i: m.E("(i)=>document.querySelectorAll('#s-states .card')[i-1].querySelector('img').src", i); u = pic(1); slot(a, 1, 'save', 700); date('slot1', state=old)
    m.E('refresh()'); a.pause(300); t('a slot saved over reads TODAY, whatever date its file kept', today(card(1)) and say(left) in card(2), (card(1), card(2))); t('and its new picture isn\'t the old one\'s address', pic(1) != u, (u, pic(1)))
    a.press('stback', 'resume'); l = a.link; free(a); a.until(lambda: linked(a), 9000); l.E('openSet()'); a.pause(300); w = l.E("[1,2].map(i=>stWhen(JSON.parse(Native.stateInfo())[i-1]))"); x = l.E("[...document.querySelectorAll('.stc[data-slot] [data-t]')].map(e=>e.dataset.t).join(' ')")
    t('Link says the same', w[0][0] == 'TODAY' and ' '.join(w[1]) == say(left) and 'TODAY' in x and say(left) in x.replace('\u00a0', ' '), (w, x)); l.E('closeSet()')
    a.key('BACK'); a.press('tolaunch'); a.pause(500); date('resume', state=old); m.E('refresh()'); a.pause(200); t('left just now: CONTINUE reads TODAY', today(m.line()), m.line()); a.cmd('life', to='destroy'); a.pause(200); clean(a, 'dates'); a.close(); date('resume', state=old)
    a = app(home=h, prefs=None); a.pause(800); m = a.menu; t('and at the next start', today(m.line()), m.line()); n = json.load(open(F('resume', 'json'))); t('the note still names the discs', (n['boot'], n['disc']) == (3, 3), n); a.close()


def g_badstate():
    """slots that can't load: a broken file, a disc that isn't there, a state from 0.1 with no note; from the launcher, the pause menu, Link and the combos"""
    h = home(slot1=(S1, 3, 3), slot2=(S2, 2, 2), slot4=(S2, None, None)); f = open(h + '/sdcard/Koudelka/states/Koudelka.slot3.state', 'wb'); f.write(b'not a state' * 5000); f.close()
    json.dump({'boot': 0, 'disc': 0}, open(h + '/sdcard/Koudelka/states/Koudelka.slot3.json', 'w'))
    a = app(card=CARD, home=h, discs=(1, 2, 3), prefs={'bootDisc': 2}); m = a.menu; t('three discs: the line says which', 'DISCS 1, 2 AND 3 READY' in m.line(), m.line())
    a.press('states'); slot(a, 1, 'load', 500); t('the launcher, a state on Disc 4: PICK DISC 4 FIRST, the game off', 'PICK DISC 4 FIRST' in m.E('stMsg') and not a.get('running') and m.cur() == 's-states', (m.E('stMsg'), a.get('running')))
    slot(a, 3, 'load', 1500); t('a file that isn\'t a state: DAMAGED, the game off, the page answers', 'DAMAGED' in m.E('stMsg') and not a.get('running') and m.cur() == 's-states', (m.E('stMsg'), a.get('running'), a.toasts()))
    slot(a, 4, 'load', 500); t('a state with no note (0.1\'s) loads on the disc START boots', a.until(lambda: a.playing() and room(a) == 83, 15000), (m.E('stMsg'), room(a))); t('and the leader walks', walks(a) > 200)
    a.key('BACK'); a.press('states'); r0 = a.frames(); slot(a, 3, 'load', 900); t('the pause menu, the same file, from a game that booted another disc: DAMAGED, and the game is still there', 'DAMAGED' in m.E('stMsg') and a.get('running') and m.cur() == 's-states', (m.E('stMsg'), m.cur(), a.get('running')))
    full = open(S2, 'rb').read(); open(a.sd + '/states/Koudelka.slot3.state', 'wb').write(full[:len(full) // 2]); slot(a, 3, 'load', 700); t('half a state (a copy that was cut short): the same', 'DAMAGED' in m.E('stMsg') and a.get('running') and a.playing() is False, m.E('stMsg'))
    slot(a, 1, 'load', 700); t('a state on Disc 4: PICK DISC 4 FIRST', 'PICK DISC 4 FIRST' in m.E('stMsg') and a.get('running'), m.E('stMsg')); a.press('stback', 'resume'); t('the game plays on as it was', a.playing() and room(a) == 83 and walks(a) > 200, (a.playing(), room(a)))
    a.down('BUTTON_THUMBL'); a.pause(120); a.key('BUTTON_L2'); a.up('BUTTON_THUMBL'); a.pause(400); t('L3 and L2: the same words over the game', 'PICK DISC 4 FIRST' in a.osd(), a.osd())
    l = a.link; free(a); t('Link is there', a.until(lambda: linked(a), 9000)); l.E('openSet()'); a.pause(300)
    for i in (1, 3):
        k = ".stc[data-slot='%d'] [aria-label='LOAD SLOT %d']" % (i, i); a.on(k); a.pause(300); a.on(k, 900); t('Link, slot %d: says why' % i, ('PICK DISC 4 FIRST' if i == 1 else 'DAMAGED') in l.E('stMsg') and a.playing(), l.E('stMsg'))
    clean(a, 'bad states'); a.close()


def g_discs():
    """INSERT DISC while playing, the disc a place names after it, and what choosing a file does"""
    other = next((x for x in sorted(glob.glob(os.path.expanduser('~/*work/**/*.chd'), recursive=True)) if 'koudelka' not in os.path.realpath(x).lower() and os.path.isfile(x)), None)   # another game's disc, if this PC has one
    a = app(card=CARD, home=home(slot2=(S2, 2, 2)), prefs={}); m = a.menu; begin(a); a.pause(800); a.key('BACK')
    t('INSERT DISC 2, and OTHER DISC', m.label('disc') == 'INSERT DISC 2' and m.label('discnext') == 'OTHER DISC: DISC 3', (m.label('disc'), m.label('discnext')))
    a.press('discnext'); t('a press on OTHER DISC steps it on', m.label('disc') == 'INSERT DISC 3' and m.label('discnext') == 'OTHER DISC: DISC 4', (m.label('disc'), m.label('discnext')))
    x = m.at('disc'); a.tap(m, *x, wait=30); a.tap(m, *x, wait=700); t('INSERT DISC 3: it goes in, and a double tap doesn\'t put in the next one too', dis(a) == 2 and 'PAUSED ON DISC 3' in m.line(), (dis(a), m.line(), a.toasts()))
    t('the row steps on to the next', m.label('disc') == 'INSERT DISC 4', m.label('disc')); a.press('resume'); f = a.frames(); a.pause(500); t('the game goes on', a.playing() and a.frames() - f > 20); a.key('BACK'); a.press('states'); slot(a, 1, 'save', 700); n = json.load(open(a.sd + '/states/Koudelka.slot1.json')); n.pop('t'); t('a state notes the disc in and the disc booted', n == {'boot': 0, 'disc': 2}, n)
    a.press('stback', 'tolaunch'); a.pause(400); t('left off on Disc 3', 'LEFT OFF ON DISC 3' in m.line(), m.line()); a.press('cont'); a.until(a.playing, 15000); t('CONTINUE: Disc 1 booted, Disc 3 in', a.get('bootSlot') == 0 and dis(a) == 2, (a.get('bootSlot'), dis(a)))
    a.key('BACK'); a.press('tolaunch'); a.pause(300)
    # choosing files: the page reads the disc's own ID first
    a.press('discs', 'pick0'); a.pause(300); t('PICK DISC 1: the storage\'s own folders first', m.cur() == 's-files' and 'DISC 1' in ' '.join(m.words()) and 'Koudelka' in m.E('fileItems.map(e=>e.name)'), (m.cur(), m.E('fileItems.map(e=>e.name)')))
    row = lambda n: a.press('f%d' % m.E("(n)=>fileItems.findIndex(e=>e.name===n)", n)); row('Koudelka'); a.pause(200); names = m.E('fileItems.map(e=>e.name)')
    t('the four discs in Koudelka, and UP goes back', len([n for n in names if n.endswith('.chd')]) == 4 and not [n for n in names if n.endswith(('.srm', '.state'))], names); a.press('up'); a.pause(150); t('up', 'Koudelka' in m.E('fileItems.map(e=>e.name)')); row('Koudelka'); a.pause(200)
    def pick(name): row(name); a.until(lambda: not m.E('pk.busy'), 9000); a.pause(200); return m.line()
    d1 = a.cmd('prefs', name='koudelka')['disc1']; l = pick('Koudelka (USA) (Disc 2).chd'); t('Disc 2\'s file for Disc 1: refused, nothing changed', 'THAT IS DISC 2' in l and a.cmd('prefs', name='koudelka')['disc1'] == d1, l)
    if other:
        os.symlink(os.path.realpath(other), a.sd + '/Another game.chd'); a.press('pick1'); a.pause(200); l = pick('Another game.chd'); t('another game\'s disc: refused by name', 'NOT KOUDELKA (USA)' in l and a.cmd('prefs', name='koudelka')['disc2'].endswith('(Disc 2).chd'), l)
    open(a.sd + '/Broken.bin', 'wb').write(b'\0' * 700000); a.press('pick1'); a.pause(200); l = pick('Broken.bin'); t('a file that isn\'t a disc: refused', 'NOT CHOSEN' in l or 'NOT KOUDELKA' in l, l)
    a.press('boot'); t('START GAME BOOTS steps on', m.label('boot') == 'START GAME BOOTS: DISC 2', m.label('boot')); a.press('dback'); a.press('start'); a.pause(450); a.press('start'); a.until(a.playing, 15000); t('and it does', a.get('bootSlot') == 1 and dis(a) == 0, a.get('bootSlot'))
    clean(a, 'discs'); a.close()


# ---------------------------------------------------------------- where things are
def shown(a): return {w['js'] and ('menu' if 'App' in w['js'] else 'link'): (w['display'], w['x'], w['y'], w['w'], w['h'], w['seen']) for w in a.sync()}
def pane(a, c='GameView'):
    def find(o):
        if o.get('c') == c: return o
        for k in o.get('kids', ()):
            r = find(k)
            if r: return r
    for w in a.cmd('tree'):
        r = find(w['root'])
        if r: return w['display'], r
    return None, None
def g_two():
    """two screens: SWAP SCREENS each way, the second screen going and coming back while playing and in the menu, SCREEN LAYOUT's three"""
    a = app(card=CARD, home=home(slot1=(S1, 3, 3))); m = a.menu; s = shown(a); t('the menu on the first screen, Link on the second', s['menu'][:5] == (0, 0, 0, 1920, 1080) and s['link'][:5] == (1, 0, 0, 1280, 960), s)
    a.press('states'); slot(a, 1, 'load'); a.until(a.playing, 15000); free(a)
    def moves(): f = a.frames(); a.pause(700); return 30 < a.frames() - f < 60 and a.cmd('frame')['light'] is not None
    a.key('BACK'); a.press('psettings', 'picture', 'swap'); a.pause(400); s = shown(a); t('SWAP SCREENS: the menu stays here', m.cur() == 's-picture' and s['menu'][0] == 0 and s['menu'][5], s)
    for _ in range(3): a.key('BACK')
    a.pause(500); d, g = pane(a); s = shown(a); t('the game on the second screen, Link on the first', a.playing() and d == 1 and (g['w'], g['h']) == (1280, 960) and s['link'][:5] == (0, 0, 0, 1920, 1080), (a.playing(), d, g, s))
    t('it goes on playing there', moves()); t('its keys too', a.cmd('tree')[0]['focus'] in ('GameView', ''), [x['focus'] for x in a.cmd('tree')]); a.down('DPAD_LEFT'); a.pause(80); t('the pad reaches the game', sent(a) == LEFT, sent(a)); a.up('DPAD_LEFT')
    a.key('BACK'); s = shown(a); t('the pause menu opens on the first screen, over Link', a.get('menuVisible') and s['menu'][0] == 0 and s['menu'][3:5] == (1920, 1080), s); a.press('resume')
    a.cmd('display', remove=1); a.pause(900); d, g = pane(a); s = shown(a); t('the second screen gone: the game is back here, Link a panel over it', d == 0 and a.get('railMode') == 1 and a.playing() and moves(), (d, a.get('railMode'), s))
    a.cmd('display', add={'id': 1, 'w': 1280, 'h': 960, 'density': 2, 'hz': 60, 'name': 'Screen 1'}); a.pause(1200); d, g = pane(a); t('back again: swapped as it was', d == 1 and a.get('railMode') == 0 and a.playing() and moves(), (d, a.get('railMode')))
    t('Link comes back', a.until(lambda: linked(a), 12000)); a.key('BACK'); a.press('psettings', 'picture', 'swap'); a.pause(300); d, g = pane(a); t('SWAP off: the game here, Link there', d == 0 and shown(a)['link'][0] == 1, (d, shown(a)))
    a.press('layout'); a.pause(500); s = shown(a); t('SCREEN LAYOUT: SINGLE SCREEN: the panel', a.get('railMode') == 1 and s['link'][0] == 0 and 'SINGLE SCREEN' in m.label('layout'), (s, m.label('layout')))
    a.press('layout'); a.pause(500); t('SECOND SCREEN', a.get('railMode') == 0 and shown(a)['link'][0] == 1, shown(a)); a.press('layout'); a.pause(500); t('AUTO', a.get('railMode') == 0 and m.label('layout') == 'SCREEN LAYOUT: AUTO', m.label('layout'))
    a.cmd('display', remove=1); a.pause(700); t('a screen going while the menu is up: AUTO turns to the panel, the menu keeps its cursor', a.get('railMode') == 1 and m.cur() == 's-picture' and m.focus() is not None and a.cmd('tree')[0]['focus'] == 'WebView', (a.get('railMode'), m.cur(), m.focus(), a.cmd('tree')[0]['focus']))
    clean(a, 'two screens'); a.close()


def g_one():
    """one screen (the Konkr): the arrow, the panel, what a tap reaches, every way of shutting it, LINK ON THIS SCREEN"""
    a = app('konkr', card=CARD, home=home(slot1=(S1, 3, 3))); m = a.menu; t('AUTO: the panel', a.get('railMode') == 1); a.press('states'); slot(a, 1, 'load'); a.until(a.playing, 15000); a.pause(500); l = a.link; t('the arrow is there in play, the message up or not', a.get('railArrowW') > 0, a.get('railArrowW')); free(a)
    def out(): return a.get('railDrawerOpen') and l.E('railIsOpen')
    ax = 960 - 960 * a.get('railArrowW') / 2; r = a.touch(ax, 320, wait=500); t('a tap on the arrow: the panel is out', out() and r['web'] and r['web']['web'] == l.id, r)
    t('Link shows the party there', a.until(lambda: linked(a), 9000), l.E("document.getElementById('app').className")); a.pause(200); f = a.frames(); a.pause(500); t('the game plays on beside it', a.frames() - f > 20)
    r = a.touch(60, 320); t('a tap on the game goes past Link', not r['web'], r); t('and the panel stays', out()); a.on('#bot .btn:nth-child(3)'); t('a tap on MAP is Link\'s', l.E('tab') == 'map', l.E('tab'))
    a.key('BACK', wait=500); t('Back shuts the panel first', not a.get('railDrawerOpen') and a.playing() and not l.E('railIsOpen')); a.key('BACK'); t('Back again: the pause menu', a.get('menuVisible') and m.cur() == 's-pause')
    a.press('panel'); a.pause(500); t('LINK PANEL in the pause menu', out() and a.playing(), (a.get('railDrawerOpen'), a.playing())); a.on('#backbtn span', 500); t('BACK TO GAME', not a.get('railDrawerOpen') and a.playing())
    a.key('F4', wait=500); on = out(); a.down('BUTTON_SELECT', 'BUTTON_START'); a.pause(120); a.up('BUTTON_SELECT', 'BUTTON_START'); a.pause(200); t('the hotkey opens it; SELECT and START shut it first', on and not a.get('railDrawerOpen') and a.playing(), (on, a.get('railDrawerOpen'), a.playing())); a.pause(300)
    a.key('F4', wait=500); l.E('openSet()'); a.pause(250); l.E('pauseGame()'); a.pause(400); t('PAUSE GAME on the panel: the menu, the panel gone', a.get('menuVisible') and not a.get('railDrawerOpen') and m.cur() == 's-pause', (a.get('menuVisible'), a.get('railDrawerOpen')))
    a.press('psettings', 'link', 'linkon'); a.pause(300); t('LINK off: no page', not a.link and a.get('railMode') == 0, a.get('railMode')); a.press('linkon'); a.pause(700); t('and on', a.link and a.get('railMode') == 1)
    a.key('BACK'); a.press('picture'); a.press('layout'); a.press('layout') if 'SECOND' not in m.label('layout') else 0; a.pause(400); t('SECOND SCREEN with none there says so', 'SECOND SCREEN' in m.label('layout') and a.get('railMode') == 0, m.label('layout')); a.key('BACK'); a.press('link'); k = m.keys()
    a.press('lop'); a.pause(500); s = shown(a); t('LINK ON THIS SCREEN: half each', 'lop' in k and s['link'][3] == 480 and s['link'][1] == 480 and pane(a)[1]['w'] == 480, (k, s, pane(a)))
    for _ in range(3): a.key('BACK')
    f = a.frames(); a.pause(500); t('the game plays on its half', a.playing() and a.frames() - f > 20); clean(a, 'one screen'); a.close()


# ---------------------------------------------------------------- speed and time
def g_speed():
    """fast forward from everywhere, rewind, NO SLOWDOWN in a fight only, SOUND off"""
    a = app(card=CARD, home=home(slot1=(S1, 3, 3), slot2=(NEWG, 0, 0))); m = a.menu; a.press('states'); slot(a, 1, 'load'); a.until(a.playing, 15000); free(a); l = a.link
    ff = lambda: a.get('emu.fastForward'); t('Link is there', a.until(lambda: linked(a), 9000))
    a.key('TAB'); on = ff(); w = a.osd(); a.pause(300); t('Tab: FAST FORWARD, and Link\'s FF lights', on and 'FAST FORWARD' in w and l.E("document.querySelector('.btn.ff').classList.contains('on')"), (on, w)); a.on('.btn.ff'); t('Link\'s FF turns it off', not ff()); a.on('.btn.ff'); on = ff(); a.down('BUTTON_THUMBL'); a.pause(120); a.key('BUTTON_R1'); a.up('BUTTON_THUMBL'); a.pause(150)
    t('L3 and R1 turn it off again', on and not ff() and 'NORMAL SPEED' in a.osd(), (on, ff(), a.osd()))
    free(a); p0 = at(a); moved = walks(a); p1 = at(a)
    a.down('BUTTON_THUMBL'); a.pause(120); a.down('BUTTON_X'); a.pause(700); w = a.osd(); a.pause(900); a.up('BUTTON_X', 'BUTTON_THUMBL'); a.pause(250); back = far(p0, at(a))
    t('L3 and X held: REWIND, the leader is back where the walk began', moved > 150 and 'REWIND' in w and back < moved / 2, (moved, back, w)); t('let go: the word goes and nothing is pressed', a.osd() == '' and sent(a) == 0, (a.osd(), sent(a))); f = a.frames(); a.pause(500); t('the game plays on', a.frames() - f > 20 and walks(a) > 100)
    a.key('BACK'); a.press('psettings', 'game', 'rewind'); [a.key('BACK') for _ in range(3)]; a.down('BUTTON_THUMBL'); a.pause(120); a.down('BUTTON_X'); a.pause(200); w = a.osd(); a.up('BUTTON_X', 'BUTTON_THUMBL'); t('REWIND off: the combo says so', 'REWIND IS OFF' in w, w)
    t('NO SLOWDOWN: the usual clock in the field', a.get('emu.clockOn') == 0, a.get('emu.clockOn')); a.key('BACK'); a.press('states'); slot(a, 2, 'load'); a.until(lambda: a.playing() and a.get('bootSlot') == 0, 15000)
    t('the faster one in a fight', a.until(lambda: scene(a) == 2 and a.get('emu.clockOn') == 1, 9000), (scene(a), a.get('emu.clockOn'))); a.key('BACK'); a.press('psettings', 'game', 'fast'); [a.key('BACK') for _ in range(3)]; t('off: the usual one there too', a.until(lambda: a.get('emu.clockOn') == 0, 4000), a.get('emu.clockOn'))
    clean(a, 'speed'); a.close()


# ---------------------------------------------------------------- the memory card
def g_card():
    """IMPORT SAVE with a real DexDrive card, NO and YES, what's set aside; a card that isn't for this game; EXPORT, FORMAT; the game's own CONTINUE sees it"""
    h = home(slot1=(S1, 3, 3)); a = app(home=h); m = a.menu
    for n in (1071, 24643): open(a.sd + '/card%d.gme' % n, 'wb').write(b'123-456-STD'.ljust(3904, b'\0') + open(WORK + '/saves/koudelka.%d.mcd' % n, 'rb').read())
    a.press('settings', 'card'); t('no card yet', 'NO CARD YET' in m.line() and m.off('expc'), m.line()); a.press('imp'); a.pause(300); a.press('f%d' % m.E("fileItems.findIndex(e=>e.name==='Koudelka')")); a.pause(200); names = m.E('fileItems.map(e=>e.name)'); t('IMPORT SAVE lists card files only', m.cur() == 's-files' and sorted(n for n in names if '.' in n) == ['card1071.gme', 'card24643.gme'], names)
    pick = lambda n: a.press('f%d' % m.E("(n)=>fileItems.findIndex(e=>e.name===n)", n))
    pick('card24643.gme'); a.pause(700); t('the European card is refused with the reason', a.menu.cur() == 's-card' and 'impno' not in m.keys() and any('urope' in x or 'USA' in x for x in a.toasts(False)), (m.keys(), a.toasts()))
    a.press('imp'); a.pause(300); t('the picker opens where the last card was', 'card1071.gme' in m.E('fileItems.map(e=>e.name)'), m.E('fileItems.map(e=>e.name)')); pick('card1071.gme'); ok = a.until(lambda: 'impno' in (m.keys() or []), 5000); t('the USA one asks REPLACE SAVE AND STATES?, NO first', ok and m.focus() == 'impno' and 'REPLACE SAVE AND STATES?' in m.line(), (m.keys(), m.focus(), m.line()))
    a.press('impno'); a.pause(300); t('NO: nothing is touched', a.files('saves') in ([], ['Koudelka.srm']) and 'Koudelka.slot1.state' in a.files('states') and m.focus() == 'imp', (a.files('saves'), a.files('states')))
    a.press('imp'); a.pause(300); pick('card1071.gme'); a.until(lambda: 'impyes' in (m.keys() or []), 5000); a.pause(450); a.press('impyes'); ok = a.until(lambda: not a.get('importing') and 'Koudelka.srm' in a.files('saves'), 9000); a.pause(400)
    raw = open(a.sd + '/saves/Koudelka.srm', 'rb').read() if ok else b''; t('YES: the card is in, whole', raw == open(CARD, 'rb').read(), (ok, len(raw))); m.E('document.activeElement.blur()'); a.pause(100); t('two saves on it, by their titles', '2 OF 15 BLOCKS' in m.line() and 'SAVE 1, 18:45:12, TEMPORARY' in m.line() and 'SAVE 2, 18:17:25' in m.line(), m.line())
    b = [os.path.join(p, f) for p, _, fs in os.walk(a.home + '/files/save-backups') for f in fs]; t('the save state was set aside, not lost', 'Koudelka.slot1.state' not in a.files('states') and any('slot1.state' in x and open(x, 'rb').read() == open(S1, 'rb').read() for x in b), (a.files('states'), b))
    a.press('expc'); a.pause(500); q = a.cmd('question'); a.cmd('result', code=a.cmd('question')['code'] if q and 'code' in q else 0, ok=True, uri='content://test/out.srm'); a.pause(700); e = a.home + '/picked/out.srm'; t('EXPORT SAVE writes the same card where it was asked to', os.path.exists(e) and open(e, 'rb').read() == raw, (q, os.path.exists(e), a.toasts(False)))
    a.press('fmt'); a.pause(450); a.press('fmt'); a.pause(700); now = open(a.sd + '/saves/Koudelka.srm', 'rb').read(); b2 = [os.path.join(p, f) for p, _, fs in os.walk(a.sd + '/saves/backup') for f in fs]; t('FORMAT asks, then an empty card; the old one is in backup', now[:2] == b'MC' and now != raw and '0 OF 15' in m.line() and any(open(x, 'rb').read() == raw for x in b2 if os.path.getsize(x) == 131072), (m.line(), b2))
    clean(a, 'the card'); a.close()


def g_continue():
    """the imported card in the game itself: the title's CONTINUE lists both saves"""
    a = app(card=CARD); m = a.menu; begin(a); ok = a.until(lambda: scene(a) == 0 and load(a) != 1, 40000)
    t('the title comes up', ok, scene(a)); a.pause(2500); before = a.cmd('frame')['hash']; a.key('DPAD_RIGHT', 80, 400); a.key('BUTTON_A', 80, 3500); h = a.cmd('frame'); t('CONTINUE opens the card\'s page', h['hash'] != before, h)
    a.key('BUTTON_A', 80, 3000); a.key('BUTTON_A', 80, 6000); t('a save loads as far as the disc it wants', a.playing(), a.playing()); clean(a, 'continue'); a.close()


# ---------------------------------------------------------------- the playtest codes
def g_codes():
    """the Konami code, each code in the game, the mark, and their going with the game"""
    a = app(card=CARD, home=home(slot1=(S1, 3, 3), slot2=(NEWG, 0, 0))); m = a.menu; a.press('settings', 'game'); t('no PLAYTEST CODES row', 'dev' not in m.keys())
    def konami():
        for k in ('DPAD_UP', 'DPAD_UP', 'DPAD_DOWN', 'DPAD_DOWN', 'DPAD_LEFT', 'DPAD_RIGHT', 'DPAD_LEFT', 'DPAD_RIGHT', 'BUTTON_B', 'BUTTON_A'): a.key(k, 40, 40)
        a.pause(250)
    konami(); t('up up down down left right left right B A shows it, the page still up', m.cur() == 's-game' and 'dev' in m.keys(), (m.cur(), m.keys())); a.press('dev'); t('dimmed with no game on', m.off('dev-hp') and 'START A GAME FIRST' in m.line(), m.line()); [a.key('BACK') for _ in range(3)]
    a.press('states'); slot(a, 1, 'load'); a.until(a.playing, 15000); free(a); c = leader(a); full = a.u(c + 0x412, 2); mp = a.u(c + 0x422, 2); a.poke(c + 0x410, 100, 2); a.poke(c + 0x420, 3, 2); a.poke(c + 0x218, 500)
    a.key('BACK'); a.press('psettings', 'game', 'dev', 'dev-hp'); a.pause(150); t('PARTY HP AND MP KEPT FULL: ON', m.label('dev-hp').endswith('ON') and a.get('devUsed'), m.label('dev-hp')); a.press('dev-steps'); [a.key('BACK') for _ in range(4)]; a.pause(700)
    t('HP and MP are full', a.u(c + 0x410, 2) == full and a.u(c + 0x420, 2) == mp, (a.u(c + 0x410, 2), full, a.u(c + 0x420, 2), mp)); s0 = a.u(c + 0x218); walks(a); t('NO RANDOM FIGHTS: the steps don\'t run out', a.u(c + 0x218) >= 400 and a.playing(), (s0, a.u(c + 0x218)))
    a.key('BACK'); a.press('states'); slot(a, 3, 'save', 700); n = json.load(open(a.sd + '/states/Koudelka.slot3.json')); t('the mark goes into a state\'s note', n.get('dev') == 1, n); slot(a, 2, 'load'); a.until(lambda: a.playing() and a.get('bootSlot') == 0, 15000); a.pause(500)
    t('a game started again from another disc has neither codes nor mark', not a.get('devUsed') and not a.get('codeHp') and not a.get('codeSteps'), (a.get('devUsed'), a.get('codeHp'))); a.until(lambda: scene(a) == 2, 9000); en = [a.u(0x800AFA58 + 4 * i) for i in range(3)]; en = [e for e in en if e > 0x80000000 and a.u(e + 0x410, 2)]; a.key('BACK'); a.press('psettings', 'game', 'dev', 'dev-foes'); [a.key('BACK') for _ in range(4)]; a.pause(700)
    t('ENEMIES AT 1 HP', en and all(a.u(e + 0x410, 2) == 1 for e in en), [(hex(e), a.u(e + 0x410, 2)) for e in en]); a.key('BACK'); a.press('psettings', 'game', 'dev', 'dev-end'); a.pause(700); t('SHOW THE END CARD: Link has it', a.link.E("!!document.getElementById('endc')"), a.link.E("document.getElementById('app').innerHTML.length"))
    a.key('BACK'); konami(); t('the code again hides the row and switches them off', 'dev' not in m.keys() and not a.get('codeFoes'), (m.cur(), m.keys())); clean(a, 'codes'); a.close()


# ---------------------------------------------------------------- the app's life
def g_life():
    """away and back, in play and in the menu; the notification shade over held buttons; the five-minute save; closed, killed while away, and what the next start has"""
    a = app(card=CARD, home=home(slot1=(S1, 3, 3))); m = a.menu; h = a.home; a.press('states'); slot(a, 1, 'load'); a.until(a.playing, 15000); walks(a); p = at(a); st = a.sd + '/states/Koudelka.resume.state'
    a.cmd('life', to='pause'); f = a.frames(); a.pause(600); t('away: not one frame more', a.frames() == f and a.get('emu.paused'), a.frames() - f)
    n = json.load(open(a.sd + '/states/Koudelka.resume.json')); t('the place, its picture and its discs are kept', n['boot'] == 3 and n['disc'] == 3 and {'Koudelka.resume.state', 'Koudelka.resume.jpg'} <= set(a.files('states')), (n, a.files('states')))
    a.cmd('life', to='resume'); a.pause(700); t('back: the game goes on by itself', a.playing() and a.frames() > f + 20 and far(p, at(a)) < 40, (a.frames() - f, p, at(a)))
    a.key('BACK'); a.cmd('life', to='pause'); a.pause(200); a.cmd('life', to='resume'); a.pause(600); f = a.frames(); a.pause(300); t('away from the pause menu and back: still the pause menu, still paused', a.get('menuVisible') and m.cur() == 's-pause' and a.frames() == f); a.press('resume')
    a.down('BUTTON_A', 'DPAD_UP'); a.pause(80); was = sent(a); a.cmd('life', to='focus off'); a.pause(80); now = sent(a); a.cmd('life', to='focus on'); a.up('BUTTON_A', 'DPAD_UP'); a.pause(200); t('the notification shade over held buttons lets go of them', was == CROSS | UP and now == 0 and sent(a) == 0, (was, now))
    free(a); b = os.stat(st).st_mtime_ns; a.cmd('set', f='lastSafety', v=-40000); ok = a.until(lambda: os.stat(st).st_mtime_ns > b, 33000, 300); f = a.frames(); a.pause(500); n = json.load(open(a.sd + '/states/Koudelka.resume.json')); t('the five-minute save, while the game runs on, and its time', ok and a.playing() and a.frames() - f > 20 and abs(n['t'] / 1000 - time.time()) < 60, (ok, n)); p, r = at(a), room(a)
    a.cmd('life', to='destroy'); a.pause(400); t('closed: no page and no game left running', a.cmd('webs') == [] and not a.get('running'), (len(a.cmd('webs')), a.get('running'))); n = a.get('raTicks'); a.pause(900); t('and no clock of its own still ticking', a.get('raTicks') == n, (n, a.get('raTicks'))); clean(a, 'closed'); a.close()
    a = app(home=h, prefs=None); m = a.menu; a.pause(1500); t('the next start: CONTINUE first, LEFT OFF ON DISC 4, no crash box', m.keys()[0] == 'cont' and 'LEFT OFF ON DISC 4' in m.line() and a.cmd('box') is None, (m.keys(), m.line(), a.cmd('box')))
    a.press('cont'); t('CONTINUE: the same room, the same spot', a.until(a.playing, 15000) and a.until(lambda: room(a) == r, 5000) and far(p, at(a)) < 40, (room(a), r, p, at(a)))
    a.cmd('life', to='pause'); a.pause(300); a.p.kill(); a.p.wait(); a.close()                          # Android needed the memory
    a = app(home=h, prefs=None); m = a.menu; a.pause(1500); t('killed while away: no crash box, and CONTINUE', a.cmd('box') is None and m.keys()[0] == 'cont', (a.cmd('box'), m.keys())); a.press('settings', 'game', 'sas'); a.pause(200); a.cmd('life', to='destroy'); a.pause(200); a.close()
    a = app(home=h, prefs=None); t('SHOW LAUNCHER AT START off: straight to where you left off', a.until(a.playing, 20000) and a.until(lambda: room(a) == r, 5000), (a.get('running'), room(a), r)); a.key('BACK'); a.press('psettings', 'game', 'res'); a.cmd('life', to='destroy'); a.pause(200); a.close()
    a = app(home=h, prefs=None); t('CONTINUE WHERE YOU LEFT OFF off as well: straight to the title', a.until(a.playing, 20000) and a.until(lambda: scene(a) != 1 and a.get('bootSlot') == 0, 3000), (a.get('bootSlot'), scene(a))); clean(a, 'life'); a.close()


def g_permit():
    """storage not allowed: refused, then allowed; refused for good (Android stops asking) and allowed in its settings"""
    a = app(card=CARD, storage=False, askStorage=True); m = a.menu; q = a.cmd('question'); t('the first start asks for storage', q and 'READ_EXTERNAL_STORAGE' in q['permission'][0], q)
    t('ALLOW FILE ACCESS is first', m.keys()[0] == 'allow' and not a.get('running'), m.keys()); a.cmd('permit', yes=False); a.pause(300); t('refused: the row is still there', m.keys()[0] == 'allow', m.keys())
    a.cmd('question', clear=True); a.press('allow'); q = a.cmd('question'); t('pressed: asked again, and no settings page', q is not None and not [x for x in a.past(False) if 'opens' in x], (q, a.past(False)))
    a.cmd('permit', yes=True); ok = a.until(lambda: m.keys()[0] == 'start', 6000); t('allowed: the four discs are found', ok and 'ALL FOUR DISCS READY' in m.line(), (m.keys(), m.line())); t('START GAME', begin(a)); clean(a, 'storage'); a.close()
    a = app(card=CARD, storage=False, neverAsk=True); m = a.menu; t('refused for good: nothing opens by itself', m.keys()[0] == 'allow' and not a.past(False), (m.keys(), a.past(False))); a.press('allow'); a.pause(300); p, w = a.past(), a.toasts()
    t('ALLOW FILE ACCESS opens the app\'s page in Android\'s settings and says why', any('APPLICATION_DETAILS_SETTINGS package:com.jack.koudelka' in x for x in p) and any('Permissions' in x for x in w), (p, w))
    a.cmd('life', to='pause'); a.cmd('storage', yes=True); a.cmd('life', to='resume'); t('allowed there: the discs are found on coming back', a.until(lambda: m.keys()[0] == 'start', 6000), m.keys()); t('START GAME there too', begin(a)); clean(a, 'refused for good'); a.close()


def g_crash():
    """the app dying in play: the next start's box, the report beside the disc, the launcher's line, the keys after OK; nothing more after that"""
    a = app(card=CARD, home=home(slot1=(S1, 3, 3))); h, sd = a.home, a.sd; a.press('states'); slot(a, 1, 'load'); a.until(a.playing, 15000); a.pause(500); a.p.kill(); a.p.wait(); a.close()
    a = app(home=h, prefs=None); m = a.menu; b = a.until(lambda: a.cmd('box'), 6000); t('the next start says so', b and 'closed unexpectedly' in b['title'] and 'next to your disc' in b['text'], b)
    r = [x for x in os.listdir(sd) if re.fullmatch(r'Koudelka Dual crash \d{4}-\d\d-\d\d \d\d-\d\d-\d\d\.txt', x)]; x = open(sd + '/' + r[0]).read() if r else ''; t('one report beside the disc, a copy in reports', len(r) == 1 and a.files('reports') == r, (r, a.files('reports')))
    t('what it was doing, the device, the settings and the disc are in it', all(w in x for w in ('game running: Disc 4', 'display 0', 'showAtStart' if 'showAtStart' in x else 'defaults', 'SLUS01102')), x[:600]); t('nobody\'s folders are', os.path.expanduser('~') not in x and 'sdcard' not in x, [l for l in x.split('\n') if os.path.expanduser('~') in l or 'sdcard' in l][:4])
    a.cmd('press', b=-1); a.pause(250); t('OK: the box goes, the menu has the keys, the line says where the report is', a.cmd('box') is None and a.cmd('tree')[0]['focus'] == 'WebView' and 'CRASH REPORT SAVED BY THE DISC' in m.line(), (a.cmd('box'), a.cmd('tree')[0]['focus'], m.line()))
    begin(a, 'start'); a.key('BACK'); a.press('tolaunch'); a.pause(300); t('the line goes once a game has been on', 'CRASH' not in m.line(), m.line()); a.cmd('life', to='destroy'); a.pause(200); clean(a, 'after a crash'); a.close()
    a = app(home=h, prefs=None); a.pause(2000); t('the start after that: no box, no second report', a.cmd('box') is None and a.files('reports') == r, (a.cmd('box'), a.files('reports'))); a.close()


# ---------------------------------------------------------------- without a controller
def g_touch():
    """the pad on the screen: every part, several fingers, sliding, its menu button; a controller coming and going; TOUCH PAD on and off"""
    a = app(pads=False, card=CARD, home=home(slot1=(S1, 3, 3))); m = a.menu; a.press('states'); slot(a, 1, 'load'); a.until(a.playing, 15000); a.pause(400)
    up = lambda: bool((pane(a, 'TouchPad')[1] or {}).get('on')); t('no controller: the pad is over the game', up()); g = lambda f: a.get('pad.g.' + f); mid = lambda r: ((r[0] + r[2]) / 2, (r[1] + r[3]) / 2)
    def tap(x, y): a.fingers('down', (0, x, y)); a.pause(50); s = a.cmd('sent'); a.fingers('up', (0, x, y)); a.pause(50); return s, sent(a)
    fx, fy, o = g('faceX'), g('faceY'), g('faceR') * .6; dx, dy, dr = g('dpadX'), g('dpadY'), g('dpadR') * .7
    want = {TRIANGLE: (fx, fy - o), CIRCLE: (fx + o, fy), CROSS: (fx, fy + o), SQUARE: (fx - o, fy), L1: mid(g('rL1')), 1 << 12: mid(g('rL2')), R1: mid(g('rR1')), 1 << 13: mid(g('rR2')), SELECT: mid(g('rSel')), START: mid(g('rStart')),
            UP: (dx, dy - dr), DOWN: (dx, dy + dr), LEFT: (dx - dr, dy), RIGHT: (dx + dr, dy), UP | RIGHT: (dx + dr * .8, dy - dr * .8)}
    bad = {}
    for k, q in want.items():
        s, after = tap(*q)
        if s[0] != k or after: bad[k] = (s, after)
    t('every button, every way and a corner of the d-pad', not bad, bad)
    if up():
        x, y, r = g('stickX'), g('stickY'), g('stickR'); a.fingers('down', (0, x, y)); a.fingers('move', (0, x + r, y)); a.pause(50); s = a.cmd('sent'); a.fingers('up', (0, x + r, y)); a.pause(50); t('the stick', s[1] > 32000 and abs(s[2]) < 400 and a.cmd('sent')[1:] == [0] * 4, s) if a.get('pad.g.showStick') else None
    a.fingers('down', (0, dx + dr, dy)); a.fingers('down2', (0, dx + dr, dy), (1, fx, fy + o), i=1); a.pause(50); s = sent(a); a.fingers('move', (0, dx, dy - dr), (1, fx + o, fy)); a.pause(50); s2 = sent(a); a.fingers('up2', (0, dx, dy - dr), (1, fx + o, fy), i=1); a.pause(50); s3 = sent(a); a.fingers('up', (0, dx, dy - dr)); a.pause(50)
    t('two fingers: right and CROSS, slid to up and CIRCLE, then up alone, then nothing', (s, s2, s3, sent(a)) == (RIGHT | CROSS, UP | CIRCLE, UP, 0), (s, s2, s3, sent(a)))
    x, y = 960, 420; a.fingers('down', (0, x, y)); a.fingers('move', (0, x - 150, y)); a.pause(50); s = a.cmd('sent'); a.fingers('up', (0, x - 150, y)); a.pause(400); t('a drag on the picture is the right stick', s[3] < -20000 and s[0] == 0 and a.cmd('sent')[3:] == [0, 0], s)
    a.fingers('down', (0, x, y)); a.fingers('up', (0, x, y)); a.pause(90); a.fingers('down', (0, x, y)); s = sent(a); a.fingers('up', (0, x, y)); a.pause(400); t('a double tap there is R3, for a moment', s == 1 << 15 and sent(a) == 0, (s, sent(a)))
    q = mid(g('rMenu')); a.fingers('down', (0, dx + dr, dy)); a.pause(40); a.fingers('down2', (0, dx + dr, dy), (1, *q), i=1); a.pause(250); t('the menu button, the d-pad held: the pause menu, nothing pressed in the game', a.get('menuVisible') and m.cur() == 's-pause' and sent(a) == 0, (a.get('menuVisible'), sent(a)))
    a.fingers('up2', (0, dx + dr, dy), (1, *q), i=1); a.fingers('up', (0, dx + dr, dy)); x, y = want[CROSS]; r = a.fingers('down', (0, x, y)); s = sent(a); a.fingers('up', (0, x, y)); t('a touch on the menu is the menu\'s, not the pad\'s under it', r['web'] is not None and s == 0, (r, s)); a.press('resume') if a.get('menuVisible') else None; a.pause(200); s = tap(*want[CROSS]); t('back in the game it works as before', up() and s[0][0] == CROSS and s[1] == 0, s)
    a.cmd('pad', add=PAD); a.pause(300); hid = not up(); s = tap(*want[CROSS]); a.cmd('pad', remove=7); a.pause(300); t('a controller comes: the pad goes, and a touch is nobody\'s; it goes: the pad is back', hid and s[0][0] == 0 and up(), (hid, s, up()))
    a.key('BACK'); a.press('psettings', 'controls'); w = m.label('touch'); a.press('touch'); w2 = m.label('touch'); [a.key('BACK') for _ in range(3)]; on = up(); a.key('BACK'); a.press('psettings', 'controls', 'touch'); w3 = m.label('touch'); [a.key('BACK') for _ in range(3)]
    t('TOUCH PAD: AUTO, then its other two', 'AUTO' in w and {on, up()} == {True, False}, (w, w2, on, w3, up())); clean(a, 'touch'); a.close()
    a = app('konkr', pads=False, card=CARD, home=home(slot1=(S1, 3, 3))); m = a.menu; a.press('states'); slot(a, 1, 'load'); a.until(a.playing, 15000); a.pause(500); ax = 960 - 960 * a.get('railArrowW') / 2; g = lambda f: a.get('pad.g.' + f)
    over = [n for n, r in (('R1', g('rR1')), ('R2', g('rR2'))) if r[2] > 960 - 960 * a.get('railArrowW') and r[1] < 320 + 60 and r[3] > 320 - 60]; r = a.fingers('down', (0, ax, 320)); s = sent(a); a.fingers('up', (0, ax, 320)); t('one screen: the arrow is Link\'s, no button of the pad under it', r['web'] is not None and s == 0 and not over, (r, s, over))
    s = None; x, y = g('faceX'), g('faceY') + g('faceR') * .6; r = a.fingers('down', (0, x, y)); a.pause(50); s = sent(a); a.fingers('up', (0, x, y)); t('CROSS beside it is the game\'s', r['web'] is None and s == CROSS, (r, s)); clean(a, 'touch on one screen'); a.close()


# ---------------------------------------------------------------- Link on the running game
def ascii(a, at_, n): b = a.ram(at_, n); return b.split(b'\0')[0].decode('latin1').replace('_', ' ')
def said(p, q): return [x.replace('\u00a0', ' ').strip() for x in p.words(q)]
def pics(p, q): return p.E("q=>[...document.querySelectorAll(q+' img')].map(e=>[(e.currentSrc||e.src).split('/').slice(-2).join('/'),e.naturalWidth])", q)
def bag(a):
    """what is in the bag (RAM-MAP, "Items"): its place, 0 to 47 a thing's, 48 to 55 a letter's, with its number and name"""
    g = a.u(G) + 0x224; return {k: (a.u(g + k * 0x94 + 0x1B, 1), ascii(a, g + k * 0x94 + 0x1E, 28).strip()) for k in range(56) if a.u(g + k * 0x94 + 0x18, 1)}
def bagrow(k): return '#main .it[onclick="openPop(%d)"]' % k
def g_link():
    """Link with the disc's real pictures: every tab against the game's memory, the map as the leader walks, the NEXT hint, the progress, a battle and its enemies' names, and what's kept over a restart"""
    a = app(card=CARD, home=home(slot1=(S1, 3, 3), slot2=(STATES + '/rnd81.state', 2, 2), slot3=(S2, 2, 2))); a.press('states'); slot(a, 1, 'load'); a.until(a.playing, 15000); free(a); l = a.link
    t('Link comes up by itself', a.until(lambda: linked(a), 9000)); g = a.u(G); p = a.u(a.u(A) + 0x328); who = [a.u(p + 0xC0 + 4 * i) for i in range(a.u(g + 0x1FB, 1))]; tab = lambda n: a.on('#bot .btn:nth-child(%d)' % n, 500)
    tab(1); w = [l.E("i=>[...document.querySelectorAll('#main .card')[i].querySelectorAll('[data-t]')].map(e=>e.dataset.t.replace(/\\u00a0/g,' ').trim())", i) for i in range(len(who))]
    want = [[ascii(a, c + 0x146, 12).strip(), str(a.u(c + 0x410, 2)), '/%d' % a.u(c + 0x412, 2), str(a.u(c + 0x420, 2)), '/%d' % a.u(c + 0x422, 2)] for c in who]; t('PARTY: names, HP and MP as in the game', len(who) == 3 and all(set(x) <= set(y) for x, y in zip(want, w)), (want, w))
    x = pics(l, '#main'); t('their tarot cards from the disc', len(x) >= 3 and all(n > 0 for _, n in x), x); hp = a.u(who[0] + 0x410, 2); a.poke(who[0] + 0x410, hp - 111, 2); t('a hit shows within a second', a.until(lambda: str(hp - 111) in said(l, '#main'), 1000)); a.poke(who[0] + 0x410, hp, 2)
    a.on('#main .summary', 400); t('a tap: the details', l.E("document.getElementById('pop').className.includes('show')") and 'EXP' in said(l, '#pop'), said(l, '#pop')[:8]); a.on('#popin', 300)
    a.on('#main .skbtn', 500); sp = [ascii(a, 0x800AEBFE + k * 0x8C, 16).strip() for k in range(15)]; t('SKILLS: the spells by the game\'s own names', l.E('tab') == 'skills' and l.E('spellNames') is not None and [x.strip() for x in l.E('spellNames')] == sp, (l.E('spellNames'), sp))
    tab(1); t('PARTY\'s tab leads back to the cards', l.E('tab') == 'party' and l.E("document.querySelectorAll('#main .summary').length") == 3 and said(l, '#bot')[:4] == ['PARTY', 'ITEMS', 'MAP', 'STORY'], said(l, '#bot'))
    tab(2); b = bag(a); nrows = lambda: l.E("document.querySelectorAll('#main .it').length"); a.until(lambda: nrows() == len(b), 4000); t('ITEMS: all %d of the bag, %d letters and diaries last' % (len(b), sum(k > 47 for k in b)), nrows() == len(b) and max(b) > 47 and 'LETTERS AND DIARIES' in said(l, '#main') and all(q > 0 for _, q in pics(l, '#main')), (nrows(), len(b), said(l, '#main')[-8:]))
    a.on('#main .it', 600); x = pics(l, '#pop'); t('a tap: the game\'s own description', any('desc' in u and q > 0 for u, q in x), x); a.on('#popin', 300)
    k = next(k for k in b if b[k][0] == 115); a.on(bagrow(k), 600); x, w = pics(l, '#pop'), said(l, '#pop'); t('a tap on the diary: its first page', b[k][1] in w and '1 / 37' in w and any(u.startswith('desc/115-1.') or u.startswith('115-1.') for u, q in x if q > 0), (x, w)); got = []
    for i in range(2, 38): a.on('#pop .pg .chip:last-child', 60); a.until(lambda: any('115-%d.' % i in u and q > 0 for u, q in pics(l, '#pop')), 2000, 20); got.append(('115-%d.' % i in ' '.join(u for u, q in pics(l, '#pop') if q > 0), '%d / 37' % i in said(l, '#pop')))
    a.on('#pop .pg .chip:first-child', 200); w = said(l, '#pop'); t('NEXT turns all 37 of its pages, PREV goes back', got == [(True, True)] * 36 and '36 / 37' in w, (got, w)); a.on('#popin', 300)
    tab(3); a.pause(700); mp = lambda: l.E("()=>{const s=document.querySelector('#main .plansvg'),a=s&&[...s.querySelectorAll('path')].find(e=>e.getAttribute('fill')==='#6cf'),i=s&&s.querySelector('image.plan');if(!a)return null;const r=a.getBoundingClientRect(),b=s.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2,box:[b.x,b.y,b.width,b.height],plan:i&&(i.getAttribute('href')||'').split('/').slice(-2).join('/'),at:a.getAttribute('transform')}}")
    m0 = mp(); t('MAP: this room\'s plan, the arrow inside it', m0 and '/%d.' % room(a) in m0['plan'] and m0['box'][0] <= m0['x'] <= m0['box'][0] + m0['box'][2] and m0['box'][1] <= m0['y'] <= m0['box'][1] + m0['box'][3], (room(a), m0)); x = pics(l, '#main'); t('the camera\'s picture beside it', any('cam/' in u and q > 0 for u, q in x), x)
    tab(4); a.pause(300); w = said(l, '#main'); t('STORY: NEXT and PROGRESS', 'NEXT' in w and 'PROGRESS' in w and all(x in w for x in ('STORY', 'BOSSES', 'ITEMS', 'ROOMS')) and any(x.endswith('%') for x in w), w); a.on('#main .nextcard', 400); w = said(l, '#pop'); t('a tap: the hint', l.E("document.getElementById('pop').className.includes('show')") and len(' '.join(w)) > 40, w); a.on('#pop .sheet', 300) if l.E("!!document.querySelector('#pop.show .sheet')") else a.on('#popin', 300)
    a.on('#main .prog', 400); w = said(l, '#pop'); t('PROGRESS part by part', len(w) > 12, w[:20]); a.on('#pop .sheet', 300) if l.E("!!document.querySelector('#pop.show .sheet')") else a.on('#popin', 300)
    c0 = sum(v for k, v in a.cmd('asked').items() if k.startswith(('Native', 'Koudelka'))); a.pause(3000); c1 = sum(v for k, v in a.cmd('asked').items() if k.startswith(('Native', 'Koudelka'))); t('it asks the game no more than it must (%.0f calls a second)' % ((c1 - c0) / 3), (c1 - c0) / 3 < 40, (c1 - c0) / 3)
    a.key('BACK'); a.press('states'); slot(a, 2, 'load'); a.until(lambda: a.playing() and scene(a) == 2, 15000); l = a.link; t('a battle: Link shows it by itself', a.until(lambda: l.E("document.querySelectorAll('#main .en').length") > 0, 9000), said(l, '#main')[:12])
    en = [e for e in (a.u(0x800AFA58 + 4 * i) for i in range(3)) if e > 0x80000000 and a.u(e + 0x412, 2)]; a.pause(300); w = said(l, '#main'); t('the enemies with their HP and pictures', l.E("document.querySelectorAll('#main .pan.en').length") == len(en) and all(any(str(a.u(e + 0x410, 2)) in x for x in w) for e in en) and all(q > 0 for u, q in pics(l, '#main') if 'foe/' in u) and any('foe/' in u for u, _ in pics(l, '#main')), ([a.u(e + 0x410, 2) for e in en], w[:30], pics(l, '#main')))
    # their names: the app's own (0.16), and over them the player's file, which only the app can read
    ty = [a.u(e + 0x404, 2) for e in en]; nm = lambda: [re.sub(r'^[ABC]  ', '', x) for x in said(l, '#bat .foelabel')]; own = a.sd + '/link/Koudelka-enemies.json'; want = l.E("l=>l.map(t=>(FOE_NAMES[t]||'').normalize('NFD').replace(/[\\u0300-\\u036f]/g,''))", ty); t('and by their names, with no file of the player\'s: the app has them', not os.path.exists(own) and len(want) > 1 and all(want) and nm() == want, (ty, nm(), want))
    os.makedirs(a.sd + '/link', exist_ok=True); json.dump({str(ty[0]): 'Made-up Foe'}, open(own, 'w')); l.pg.reload(); want = ['Made-up Foe' if k == ty[0] else x for k, x in zip(ty, want)]; ok = a.until(lambda: nm() == want, 12000); t('a file of the player\'s goes over them, name by name', ok and 'Made-up Foe' in want, (nm() if not ok else 0, want))
    a.key('BACK'); a.press('states'); slot(a, 3, 'load'); a.until(lambda: a.playing() and room(a) == 83, 15000); free(a); a.until(lambda: linked(a), 9000); l = a.link; tab(3); a.pause(500); m2 = mp(); t('another save: its own room on the map', m2 and '/83.' in m2['plan'], m2)
    p0 = at(a); d = walks(a, 'DPAD_DOWN'); a.pause(400); m1 = mp(); t('the arrow follows the leader', d > 30 and m1 and (m2['x'], m2['y'], m2['at']) != (m1['x'], m1['y'], m1['at']), (p0, at(a), m2, m1))
    tab(2); b = bag(a); a.until(lambda: nrows() == len(b), 4000); a.on(bagrow(max(b)), 600); x, w = pics(l, '#pop'), said(l, '#pop'); t('its bag, the 48 places for things full: all %d there, the last letter its own' % len(b), nrows() == len(b) and sum(k < 48 for k in b) == 48 and b[max(b)][1] in w and any('%d-1.' % b[max(b)][0] in u and q > 0 for u, q in x), (nrows(), len(b), w, x)); a.on('#popin', 300)
    n = [k for k in b if not a.u(a.u(G) + 0x224 + k * 0x94 + 0x8C, 2)]; w = [l.E('q=>[...document.querySelector(q).querySelectorAll("[data-t]")].map(e=>e.dataset.t)', bagrow(k)) for k in n]; t('no "x 0" on the %d things the game doesn\'t count' % len(n), n and not any(re.match(r'x\W*0$', x) for q in w for x in q), w)
    l.E("sv('mapitems','0');0") if l.E("typeof sv==='function'") else None; was = l.E("JSON.stringify(Object.keys(localStorage).sort())"); a.key('BACK'); a.press('tolaunch'); a.pause(500); t('kept over a restart of its page', a.link.E("JSON.stringify(Object.keys(localStorage).sort())") == was, was); clean(a, 'Link'); a.close()


WIN = STATES + '/end_won.state'                                   # the movie after the last fight won, as the game got there
def g_end():
    """the real ending on two screens and on one: the card by itself, signed with a finger, kept; SIGNED CARDS in the pause menu, drawn again, deleted"""
    for dev in ('duo', 'konkr'):
        a = app(dev, card=CARD, home=home(slot1=(WIN, 3, 3))); m = a.menu; one = dev == 'konkr'; n = dev + ': '; a.press('states'); slot(a, 1, 'load'); a.until(a.playing, 15000); l = a.link; t(n + 'the last movie: the card comes by itself', a.until(lambda: scene(a) == 3 and l.E('KDEnd.shown()'), 20000), (scene(a), l.E('KDEnd.state()&&KDEnd.state().card.v')))
        w = said(l, '#endcard'); t(n + 'THE LAST FIGHT, WON, and the numbers', 'THE LAST FIGHT, WON' in w and all(x in w for x in ('TIME', 'STORY', 'BOSSES', 'ITEMS', 'ROOMS')), w)
        if one: t(n + 'the panel came out for it, the game going on beside it', a.get('railDrawerOpen') and a.playing(), a.get('railDrawerOpen'))
        a.pause(500); a.on('#sigbox', 500); t(n + 'a tap on the box: the field', a.get('padUp') and l.E('KDEnd.pad()'), a.get('padUp')); s = shown(a)['link']; t(n + 'over the whole screen', s[1:5] == ((0, 0, 960, 640) if one else (0, 0, 1280, 960)), s)
        a.key('BACK', wait=400); t(n + 'Back folds it up, not into the pause menu', not a.get('padUp') and not a.get('menuVisible') and l.E('KDEnd.shown()'), (a.get('padUp'), a.get('menuVisible'))); a.on('#sigbox', 500)
        x, y, w_, h_ = l.E("(r=>[r.x,r.y,r.width,r.height])(document.querySelector('#padbox canvas').getBoundingClientRect())"); hit = a.stroke(l, [(x + w_ * (.25 + .5 * i / 30), y + h_ * (.5 + (.12 if i % 4 < 2 else -.12))) for i in range(31)])
        k = l.E("KDEnd.state().card.s.map(q=>q.length)"); t(n + 'a stroke of a finger is on it', hit and len(k) == 1 and k[0] > 8, (hit, k)); a.on('#padbtn .echip[data-do="save"]', 900); d = a.home + '/files/signed-cards'; f = os.listdir(d) if os.path.isdir(d) else []; t(n + 'SAVE: kept by the app', len(f) == 1 and not a.get('padUp') and l.E('KDEnd.state().saved'), f)
        c = json.load(open(d + '/' + f[0])) if f else {}; t(n + 'with its date, its ending and the strokes', c.get('v') == 19 and len(c.get('s', ())) == 1 and re.match(r'\d{4}-\d\d-\d\d ', c.get('date', '')), {k: v for k, v in c.items() if k != 's'})
        if one: t(n + 'then only the small box, the game in sight', l.E("document.querySelector('#endmini')&&document.querySelector('#endmini').getBoundingClientRect().width<=innerWidth/2.6"), l.E("document.querySelector('#endmini')&&document.querySelector('#endmini').getBoundingClientRect().width"))
        a.key('BACK', wait=400); a.key('BACK', wait=400) if not a.get('menuVisible') else None; t(n + 'SIGNED CARDS in the pause menu', 'pcards' in m.keys(), m.keys()); a.press('pcards'); a.pause(300); w = said(m, '#s-cards'); ink = m.E("()=>{const c=document.querySelector('#s-cards canvas');if(!c)return 0;const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let n=0;for(let i=3;i<d.length;i+=4)n+=d[i]>80;return n}")
        t(n + 'the card there, its ink too', m.cur() == 's-cards' and 'THE LAST FIGHT, WON' in w and ink > 50, (w[:12], ink)); a.press('cddel'); q = m.label('cddel'); a.pause(450); a.press('cddel'); a.pause(400); t(n + 'DELETE asks, then it is gone, its row too', q == 'SURE?' and not os.listdir(d) and m.cur() == 's-pause' and 'pcards' not in m.keys(), (q, os.listdir(d), m.cur(), m.keys()))
        clean(a, dev); a.close()


# ---------------------------------------------------------------- RetroAchievements with no network
def g_ra():
    """ON, LOG IN's own box, a log-in that can't reach it, a log-in kept from before; the discs' hashes, and the game not minding"""
    a = app(card=CARD, home=home(slot1=(S1, 3, 3))); m = a.menu; h = a.home; a.press('settings', 'ra'); a.pause(200); t('off until it is wanted', m.label('raon') == 'RETROACHIEVEMENTS: OFF', m.label('raon')); a.press('raon'); a.pause(200); t('ON', m.label('raon') == 'RETROACHIEVEMENTS: ON', m.label('raon'))
    a.press('ralogin'); a.pause(250); b = a.cmd('box'); t('LOG IN: a box of the app\'s own, two fields', b and 'RetroAchievements' in b['title'] + b['text'] and len(b['view'].get('kids', ())) >= 2, b)
    t('both take what is typed', a.cmd('type', i=0, text='somebody') and a.cmd('type', i=1, text='not-a-real-secret')); a.cmd('press', b=-1); a.pause(200); ok = a.until(lambda: 'LOGGING' not in (m.label('ralogin') or 'LOGGING'), 30000, 200); a.pause(300); t('no network: it says so and LOG IN is there again', ok and m.label('ralogin') == 'LOG IN' and m.line().upper().count('NO RESPONSE') == 1, (m.label('ralogin'), m.line(), a.toasts(False)))
    left = [f for d, _, fs in os.walk(h) for f in (os.path.join(d, x) for x in fs) if not os.path.islink(f) and os.path.getsize(f) < 5e6 and b'not-a-real-secret' in open(f, 'rb').read()]; t('the password is kept nowhere', not left, left)
    a.press('raback', 'sback', 'start'); t('START GAME plays', a.until(a.playing, 15000)); a.pause(1500); f0, t0 = a.frames(), time.time(); a.pause(2500); fps = (a.frames() - f0) / (time.time() - t0); t('at its usual speed', 57 < fps < 63, fps); a.cmd('life', to='destroy'); a.pause(200); clean(a, 'no log-in'); a.close()
    pr = json.load(open(h + '/prefs/koudelka.json')); pr.update(raUser=['v', 'somebody'], raToken=['v', 'made-up'], raOn=['v', True]); json.dump(pr, open(h + '/prefs/koudelka.json', 'w'))
    a = app(home=h, prefs=None); m = a.menu; ok = a.until(lambda: all(a.cmd('prefs', name='koudelka').get('raHash%d' % i) for i in range(4)), 40000, 300); x = [str(a.cmd('prefs', name='koudelka').get('raHash%d' % i)) for i in range(4)]; t('each disc read for its hash in the launcher', ok and len({y[-32:] for y in x}) == 4 and all(re.search(r'[0-9a-f]{32}$', y) for y in x), x)
    a.press('settings', 'ra'); a.pause(200); t('a kept log-in, no network: TRY AGAIN and LOG OUT, not the password once more', a.until(lambda: m.keys()[:3] == ['raon', 'raagain', 'ralogout'], 30000) and 'is kept' in m.line(), (m.keys(), m.line()))
    a.press('raagain'); b = m.label('ralogin'); t('TRY AGAIN tries', b == 'LOGGING IN...' or a.get('ra.user') is not None, b); t('and says so again', a.until(lambda: 'raagain' in m.keys(), 30000) and 'NO RESPONSE' in m.line().upper(), (m.keys(), m.line())); a.key('BACK'); a.key('BACK'); a.press('states'); slot(a, 1, 'load'); a.until(a.playing, 15000); free(a); a.pause(2500); f0, t0 = a.frames(), time.time(); a.pause(2500); fps = (a.frames() - f0) / (time.time() - t0)
    t('the game plays on without it, at its usual speed', a.playing() and 57 < fps < 63, fps); a.key('BACK'); t('no ACHIEVEMENTS row with no set', 'pach' not in m.keys(), m.keys()); a.press('psettings', 'ra', 'ralogout'); a.pause(300); y = a.cmd('prefs', name='koudelka'); t('LOG OUT forgets the log-in', not y.get('raToken') and not y.get('raUser'), {k: v for k, v in y.items() if k.startswith('ra') and 'Hash' not in k}); clean(a, 'RetroAchievements'); a.close()


# ---------------------------------------------------------------- an update over an older version
OLD = os.environ.get('KD_OLD', os.path.expanduser('~/.cache/kd-old'))
def ver(v): return [int(n) for n in v.split('.')]
def olds():
    """the older versions there are, or only those named after the group (old 0.13 0.14), to run them side by side"""
    return [(v, OLD + '/' + v + '/koudelka-dual/app', OLD + '/' + v + '/rig') for v in sorted(os.listdir(OLD), key=ver) if v in sys.argv[2:] or not sys.argv[2:]] if os.path.isdir(OLD) else []
def rows(a, *path):
    """a page's rows and what they say, there and back"""
    for k in path: a.press(k); a.pause(120)
    r = {k: a.menu.label(k) for k in a.menu.keys()}
    for _ in path: a.key('BACK', wait=120)
    return r
def g_old():
    """an update over each older version there is (old.sh): its own real app makes the settings, the bindings, a state, the card and the place it was left; the new one starts on them"""
    if not olds(): print('SKIP no older version here: tests/app/old.sh makes them'); return
    for v, src, rig in olds():
        n = v + ': '; now = ver(v) >= [0, 14]; a = app(card=CARD, home=home(), rig=rig, src=src, kit=False); m = a.menu; h = a.home; a.press('settings')
        a.press(*(('picture', 'swap', 'layout') if now else ('swap', 'link', 'picture')))          # 0.14 has its settings in the pages of today
        for k in ('hires', 'smooth', 'integer'): a.press(k)
        a.key('BACK', wait=150); a.press('controls'); [a.press(k) for k in ('pad', 'sdp', 'spn', 'touch', 'stick', 'op')]; a.key('BACK', wait=150); a.press('buttons'); a.press('bind0'); a.pause(150); a.key('BUTTON_X'); a.pause(150); a.press('hot2'); a.pause(150); a.key('BUTTON_THUMBL'); a.pause(150)
        ob = rows(a) ; a.key('BACK', wait=150); a.press('system'); a.press(*(('scene',) if now else ('mute', 'scene'))); a.key('BACK', wait=150)
        if now: a.press('game', 'mute'); a.key('BACK', wait=150)
        a.key('BACK', wait=150); op, oc = rows(a, 'settings', 'picture'), rows(a, 'settings', 'controls')
        a.press('start'); ok = a.until(a.playing, 20000); a.pause(2500); a.key('BACK', wait=300); a.press('states'); a.press('ss1'); a.pause(700); f = a.files('states'); a.key('BACK', wait=150); a.key('BACK', wait=150); a.pause(500); a.cmd('life', to='pause'); a.pause(500); old = a.cmd('prefs', name='koudelka'); fr = a.u(0x800A4540); a.cmd('life', to='destroy'); a.pause(200); a.p.kill(); a.p.wait(); a.close()
        t(n + 'its app played, saved slot 1 and kept its place', ok and 'Koudelka.slot1.state' in f and os.path.isfile(h + '/sdcard/Koudelka/states/Koudelka.resume.state'), (ok, f))
        a = app(home=h, prefs=None); m = a.menu; a.pause(1500); new = a.cmd('prefs', name='koudelka'); t(n + 'the new one starts: CONTINUE first, no crash box', m.keys()[0] == 'cont' and a.cmd('box') is None, (m.keys(), a.cmd('box')))
        d = {k: (x, new.get(k)) for k, x in old.items() if new.get(k) != x}; t(n + 'every setting as it was', not d, d); p, c, g, b = rows(a, 'settings', 'picture'), rows(a, 'settings', 'controls'), rows(a, 'settings', 'game'), rows(a, 'settings', 'buttons'); y = rows(a, 'settings', 'system')
        same_ = {k: (o[k], w.get(k)) for o, w, ks in ((op, p, ('hires', 'smooth', 'integer')), (oc, c, ('pad', 'sdp', 'spn', 'touch', 'stick', 'op'))) for k in ks if o[k].split(': ')[-1] != (w.get(k) or '').split(': ')[-1]}; t(n + 'and its pages say the same', not same_ and 'SINGLE' in p['layout'] and g['mute'] == 'SOUND: OFF' and 'TITLE' in y['scene'], (same_, p, g['mute'], y['scene']))
        t(n + 'the bindings too', b['bind0'].split(': ')[-1] == ob['bind0'].split(': ')[-1] != 'NONE' and (ob['hot2'], b['hot2']) == (('FAST FORWARD: L3 / TAB',) * 2 if now else ('FAST FORWARD: THUMBL', 'FAST FORWARD: L3')), (ob['bind0'], b['bind0'], ob['hot2'], b['hot2']))
        a.press('cont'); ok = a.until(a.playing, 15000); a.pause(300); f2 = a.u(0x800A4540); t(n + 'CONTINUE: on from where it was', ok and 0 <= f2 - fr < 600, (fr, f2)); a.down('BUTTON_X'); a.pause(60); s = sent(a); a.up('BUTTON_X'); t(n + 'the button bound there is CROSS here', s == CROSS, s)
        a.key('BUTTON_THUMBL'); a.pause(150); ff = a.get('emu.fastForward'); a.key('BUTTON_THUMBL'); t(n + 'its hotkey: FAST FORWARD', ff and not a.get('emu.fastForward'), ff); a.key('BACK'); a.press('states'); a.pause(200); w = ' '.join(said(m, '#s-states')); x = pics(m, '#s-states')
        t(n + 'slot 1 is there with its picture', 'SLOT 1 TODAY' in w and any(q > 0 for _, q in x), (w, x)); slot(a, 1, 'load'); t(n + 'and loads', a.until(a.playing, 15000) and a.until(lambda: 0 <= a.u(0x800A4540) - fr + 900 < 1500, 4000), (a.u(0x800A4540), fr)); clean(a, v); a.close()


def g_oldkit():
    """the disc's pictures as 0.9's own app made them: the new one keeps them and adds only what's new"""
    o = [x for x in olds() if x[0] == '0.9']
    if not o: print('SKIP 0.9 is not here: tests/app/old.sh makes it'); return
    v, src, rig = o[0]; a = App(card=CARD, home=home(), rig=rig, src=src, kit=False, prefs={}); m = a.menu; h = a.home; K = h + '/files/gen/kit'; man = lambda: json.load(open(K + '/manifest.json')) if os.path.isfile(K + '/manifest.json') else {}
    ok = a.until(lambda: man().get('version') or man().get('v'), 120000, 500); x = man(); cnt = lambda: sum(len(f) for _, _, f in os.walk(K)); n = cnt(); t('0.9 made its pictures', ok and n > 700, (n, {k: q for k, q in x.items() if not isinstance(q, (dict, list))}))
    st = {f: os.stat(os.path.join(d, f)).st_mtime_ns for d, _, fs in os.walk(K) for f in fs if 'face' in d or 'desc' in d}; a.p.kill(); a.p.wait(); a.close(); t1 = time.time()
    a = App(home=h, prefs=None); ok = a.until(lambda: os.path.isfile(K + '/foes.json') and man() != x and not a.menu.E('kit.busy'), 60000, 500) if a.menu.E("typeof kit!=='undefined'") else a.until(lambda: os.path.isfile(K + '/foes.json') and man() != x, 60000, 500); y = man(); t('the new one adds what lives where, in %.0f s' % (time.time() - t1), ok and cnt() > n, (ok, cnt(), n, {k: q for k, q in y.items() if not isinstance(q, (dict, list))}))
    s2 = {f: os.stat(os.path.join(d, f)).st_mtime_ns for d, _, fs in os.walk(K) for f in fs if 'face' in d or 'desc' in d}; t('and keeps the rest as they were', st and all(s2.get(k) == q for k, q in st.items()), len([k for k, q in st.items() if s2.get(k) != q])); clean(a, '0.9\'s pictures'); a.close()


# ---------------------------------------------------------------- the menu music
def mst(a): return a.get('titleMusic.state')
def tries(a): return a.cmd('prefs', name='koudelka').get('musicTry1')
def heard(a): return [p for p in a.cmd('player') if p['playing']]
def md5(f): return hashlib.md5(open(f, 'rb').read()).hexdigest() if os.path.isfile(f) else None
def wavs(h): return sorted(os.path.basename(f) for f in glob.glob(h + '/files/gen/music*'))
def lastrun(a): return a.trail().split('start: Koudelka')[-1]
def cutbin(f, *spans):
    """a .bin of Disc 1 with only some of its sectors in it (from, to), the rest of the file empty or, after the last, not there"""
    if not os.path.isfile(f):
        subprocess.run(['node', '-e', """const fs=require('fs'),C=require(process.argv[1]+'/app/assets/link/chd.js'),fd=fs.openSync(process.argv[2],'r'),sync=[0,255,255,255,255,255,255,255,255,255,255,0];
            const rd=async(o,l)=>{const b=Buffer.alloc(l),n=fs.readSync(fd,b,0,l,o);return new Uint8Array(b.buffer,b.byteOffset,n)};
            (async()=>{const c=await (C.open||globalThis.CHD.open)(rd),o=fs.openSync(process.argv[3]+'.new','w');for(const [a,b] of JSON.parse(process.argv[4]))for(let i=a;i<b;i++){const s=Buffer.from(await c.sector(i));
            s.set(sync,0);fs.writeSync(o,s,0,2352,i*2352)}fs.closeSync(o);fs.renameSync(process.argv[3]+'.new',process.argv[3])})()""", ROOT, WORK + '/disc/disc1.chd', f, json.dumps(spans)], check=True)
    return f

def g_music():
    """the launcher's menu music: made from the disc in the background, heard on the launcher only, and off its two switches"""
    a = app(card=CARD, home=home()); m = a.menu; h = a.home; w = h + '/files/gen/music-1.wav'; card, t0 = md5(a.sd + '/saves/Koudelka.srm'), time.time()
    ok = a.until(lambda: mst(a) == 'ready', 60000, 100); print('  made in about %.1f s' % (time.time() - t0 + .7)); t('the first start with a disc: the music is made by itself', ok and tries(a) is None and wavs(h) == ['music-1.wav'], (mst(a), tries(a), wavs(h)))
    n, one = os.path.getsize(w), md5(w); t('82.7 seconds of it', 82000 < (n - 44) / 44.1 < 83500, (n - 44) / 44.1); a.pause(300); p = heard(a)
    t('and it plays, at 0.6', len(p) == 1 and p[0]['vol'] == 60 and p[0]['file'] == w and abs(p[0]['ms'] - (n - 44) / 44.1) < 2, p); at0 = p[0]['at'] if p else 0
    for _ in range(5): m.E('refresh();0')
    a.pause(500); q = heard(a); t('refreshes of the page don\'t start it over', q and q[0]['at'] > at0 + 300 and q[0]['starts'] == 1, (at0, q))
    t('the card is as it was, and no setting was written', md5(a.sd + '/saves/Koudelka.srm') == card and not [k for k in a.cmd('prefs', name='koudelka') if 'music' in k], a.cmd('prefs', name='koudelka'))
    a.press('settings', 'game'); t('GAMEPLAY > MENU MUSIC: TITLE THEME', m.label('music') == 'MENU MUSIC: TITLE THEME', m.label('music')); a.press('music'); a.pause(200); t('OFF: silent at once', m.label('music') == 'MENU MUSIC: OFF' and not heard(a), heard(a))
    a.press('music'); a.pause(200); t('on again: it goes on', len(heard(a)) == 1 and heard(a)[0]['at'] > at0, a.cmd('player')); a.press('mute'); a.pause(200); t('SOUND off: silent too', not heard(a)); a.press('mute'); a.pause(200); t('and on', len(heard(a)) == 1)
    a.cmd('player', near=250); ok = a.until(lambda: not heard(a), 2000, 20); t1 = time.time(); a.pause(900); m.E('refresh();0'); a.pause(300); quiet = not heard(a); back = a.until(lambda: heard(a), 3000, 20); gap = time.time() - t1
    t('once through, two seconds of silence, then from its start', ok and quiet and back and 1.8 < gap < 2.5 and back[0]['at'] < 400, (ok, quiet, round(gap, 2), back)); t('all with one player', len(a.cmd('player')) == 1)
    a.cmd('life', to='pause'); a.pause(100); t('away: silent', not heard(a)); a.pause(500); t('and stays so', not heard(a)); a.cmd('life', to='resume'); t('back: it goes on', a.until(lambda: len(heard(a)) == 1, 3000), a.cmd('player'))
    a.press('gback', 'sback', 'start'); a.until(lambda: a.get('running'), 15000, 20); t('START: silent before the game is heard', not heard(a)); a.until(a.playing, 15000); a.pause(400); t('and through the game', not heard(a))
    a.key('BACK'); a.pause(400); t('the pause menu is silent', m.cur() == 's-pause' and not heard(a))
    a.press('psettings', 'game', 'music'); a.pause(200); a.press('music'); a.pause(200); t('the switch there starts nothing', m.label('music') == 'MENU MUSIC: TITLE THEME' and not heard(a), m.label('music')); a.press('gback', 'system'); t('nor is there a RECORD row during a game', 'recmus' not in m.keys(), m.keys())
    a.press('syback', 'sback', 'tolaunch'); a.pause(500); t('QUIT TO TITLE: it plays again', len(heard(a)) == 1 and m.cur() == 's-launch', a.cmd('player'))
    a.press('settings', 'system', 'recmus'); t('SYSTEM > RECORD TITLE MUSIC asks first', m.label('recmus') == 'SURE?' and 'PRESS AGAIN TO RECORD' in m.line(), (m.label('recmus'), m.line())); a.pause(300); a.press('recmus', wait=60)
    s = (mst(a), heard(a), [x['released'] for x in a.cmd('player')], m.label('recmus')); t('then records: the old one is let go, and it\'s silent meanwhile', s[0] == 'working' and not s[1] and all(s[2]) and s[3] == 'RECORD TITLE MUSIC: RECORDING', s)
    ok = a.until(lambda: mst(a) == 'ready', 60000, 100); a.pause(300); t('the same file to the byte, with a new player', ok and md5(w) == one and wavs(h) == ['music-1.wav'] and len(heard(a)) == 1 and heard(a)[0]['at'] < 1500, (md5(w) == one, wavs(h), heard(a)))
    a.cmd('life', to='destroy'); a.pause(300); t('closed: the player is let go', not heard(a) and all(x['released'] for x in a.cmd('player')), a.cmd('player')); clean(a, 'the music'); a.close(); b = os.stat(w).st_mtime_ns
    a = app(home=h, prefs=None); a.pause(300); t('the next start: it plays at once, and nothing is made again', len(heard(a)) == 1 and os.stat(w).st_mtime_ns == b and 'reading it from the disc' not in lastrun(a), (mst(a), heard(a))); a.press('settings', 'game', 'sas'); a.cmd('life', to='destroy'); a.pause(200); a.close()
    a = app(home=h, prefs=None); a.until(a.playing, 20000); a.pause(400); t('SHOW LAUNCHER AT START off: straight into the game, and no music at all', a.playing() and not a.cmd('player'), a.cmd('player')); clean(a, 'no launcher'); a.close()

def g_musicbad():
    """the music's troubles: START or leaving in the middle, the app gone in the middle, and twice"""
    a = app(home=home()); m = a.menu; h = a.home; ok = a.until(lambda: mst(a) == 'working' and wavs(h), 20000, 10); t('being made: the try is on disk first', ok and tries(a) == 1 and wavs(h) == ['music-1.wav.part'], (mst(a), tries(a), wavs(h)))
    a.press('start', wait=0); a.until(lambda: a.get('running'), 15000, 10); t('START in the middle: the game starts, and what was written is gone', mst(a) == 'none' and not wavs(h) and tries(a) is None, (mst(a), wavs(h), tries(a)))
    a.until(a.playing, 15000); a.pause(500); t('nothing more is read', not m.E('mus.busy') and not wavs(h) and a.playing())
    a.key('BACK'); a.press('tolaunch'); ok = a.until(lambda: mst(a) == 'working', 5000, 10); t('QUIT TO TITLE: it\'s begun again', ok, mst(a)); a.cmd('life', to='pause'); a.pause(300)
    t('leaving in the middle: put off, not counted', mst(a) == 'none' and not wavs(h) and tries(a) is None and not m.E('mus.busy'), (mst(a), wavs(h), tries(a))); a.pause(600); t('and not begun while away', mst(a) == 'none')
    a.cmd('life', to='resume'); ok = a.until(lambda: mst(a) == 'working', 5000, 10); t('back: begun again', ok); a.p.kill(); a.p.wait(); a.close(); f = json.load(open(h + '/prefs/koudelka.json')); t('the app gone in the middle: one try on disk', f.get('musicTry1', [0, 0])[1] == 1, f.get('musicTry1'))
    a = app(home=h, prefs=None); ok = a.until(lambda: mst(a) == 'ready', 60000, 100); t('the next start makes it, and the half-written one is gone', ok and wavs(h) == ['music-1.wav'] and tries(a) is None, (mst(a), wavs(h), tries(a))); clean(a, 'put off'); a.close()
    a = app(home=home(), prefs={'musicTry1': 2}); m = a.menu; a.pause(900); t('gone in the middle twice: not tried again by itself', mst(a) == 'failed' and not wavs(a.home), (mst(a), wavs(a.home))); a.press('settings', 'game')
    note = lambda s, k: m.E("([s,k])=>document.querySelector('#'+s+' [data-key='+k+']').dataset.note", [s, k]); t('and GAMEPLAY says what to do', note('s-game', 'music') == 'Not recorded. SYSTEM > RECORD TITLE MUSIC tries again.', note('s-game', 'music'))
    a.press('gback', 'system', 'recmus'); a.pause(300); a.press('recmus'); ok = a.until(lambda: mst(a) == 'ready', 60000, 100); a.pause(200); t('RECORD TITLE MUSIC does it', ok and tries(a) is None and len(heard(a)) == 1, (mst(a), tries(a))); clean(a, 'given up'); a.close()

def g_musicdisc():
    """the music from other disc files: a .bin gives the same as the .chd, one cut short fails once and costs nothing else; and a phone that can't play it"""
    note = lambda s, k: m.E("([s,k])=>document.querySelector('#'+s+' [data-key='+k+']').dataset.note", [s, k]); a = app(home=home()); a.until(lambda: mst(a) == 'ready', 60000, 100); good = md5(a.home + '/files/gen/music-1.wav'); a.close()
    h = home(); f = h + '/sdcard/Koudelka/Koudelka (USA) (Disc 1).bin'; os.symlink(cutbin(OUT + '/movie.bin', (0, 16000), (106860, 121119)), f); a = app(home=h, discs=(), prefs={'disc1': f}); ok = a.until(lambda: mst(a) == 'ready', 60000, 100)
    t('from a .bin: the same file as from the .chd', ok and good and md5(h + '/files/gen/music-1.wav') == good, (mst(a), good, a.menu.E('mus.err'))); clean(a, 'a .bin'); a.close()
    h = home(); f = h + '/sdcard/Koudelka/Koudelka (USA) (Disc 1).bin'; os.symlink(cutbin(OUT + '/short.bin', (0, 16000), (106860, 107600)), f); a = app(home=h, discs=(), prefs={'disc1': f}); m = a.menu; ok = a.until(lambda: mst(a) == 'failed', 60000, 100)
    t('a disc file cut short: the music fails, once', ok and tries(a) == 9 and not wavs(h), (mst(a), tries(a), wavs(h))); t('the trail says why', 'menu music: not made: The opening\'s music isn\'t whole on that disc.' in a.trail(), a.trail()[-300:])
    a.press('settings', 'system'); t('so does the row', note('s-system', 'recmus') == 'Not recorded. The opening\'s music isn\'t whole on that disc.', note('s-system', 'recmus')); a.press('syback', 'sback', 'start'); t('and START works', a.until(lambda: a.get('running'), 15000)); a.cmd('life', to='destroy'); a.pause(200); clean(a, 'cut short'); a.close()
    a = app(home=h, discs=(), prefs=None); a.pause(1500); t('no second try at the next start', mst(a) == 'failed' and tries(a) == 9 and 'reading it from the disc' not in lastrun(a), (mst(a), tries(a))); a.close()
    a = app(home=home(), noPlayer=True); ok = a.until(lambda: mst(a) == 'ready', 60000, 100); a.pause(400); t('a phone that can\'t play it: silent, and the launcher works', ok and not heard(a) and a.cmd('player') and all(x['released'] for x in a.cmd('player')) and begin(a), a.cmd('player')); clean(a, 'no player'); a.close()


GROUPS = {k[2:]: v for k, v in list(globals().items()) if k.startswith('g_')}
if __name__ == '__main__':
    if len(sys.argv) < 2 or sys.argv[1] not in GROUPS: print('groups: ' + ' '.join(GROUPS)); sys.exit(2)
    t0 = time.time(); GROUPS[sys.argv[1]](); print('%.0f s' % (time.time() - t0)); sys.exit(t.end())
