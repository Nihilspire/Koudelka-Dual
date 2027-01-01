"""The real app, feature by feature (0.14; app.py runs it). One group a run: python3 tests/app/app_test.py GROUP, each well under two minutes, so they
can run side by side; with no group it lists them. After: bash tests/app/build.sh, and the kit once (the group "kit" makes it from Disc 1, as the
launcher does, and leaves it for the others). The states are ~/koudelka-work/states' (KD_STATES for another folder): rnd81 is a random
fight, end_won the movie after the last fight, both made in the driver."""
import atexit, datetime, glob, hashlib, json, os, re, shutil, signal, struct, subprocess, sys, time, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from app import App, Checks, OUT, PAD, SCREENS, WORK, gone, storage
from menu_discs_test import iso, raw          # made-up discs with an ID of our choosing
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
    h = tempfile.mkdtemp(prefix='run-', dir=OUT); storage(h); os.makedirs(h + '/sdcard/Koudelka/states')
    if not os.environ.get('KD_KEEP'): atexit.register(gone, h)
    for n, v in slots.items(): seat(h + '/sdcard/Koudelka', n, *v)
    return h
OPEN = []
def app(*k, **kw):
    kw.setdefault('kit', True); kw.setdefault('prefs', {}); a = App(*k, **kw); OPEN.append(a); a.pause(700); return a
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
    m = json.load(open(g + '/manifest.json')) if ok else {}; t('the kit is made in the launcher', ok and m['v'] == 8 and m['disc'] == 1 and len(m['pics']) > 850, (ok, a.menu.line(), len(m.get('pics', ()))))
    none = [k for k, p in m.get('pics', {}).items() if not p.get('none') and not os.path.getsize('%s/%s.%s' % (g, k, p.get('f', 'png')))]
    t('every picture it lists is there, with the map and the monsters', not none and all(os.path.getsize('%s/%s.json' % (g, x)) > 5000 for x in ('map', 'foes')), none[:4])
    t('no half-written file is left', not glob.glob(g + '/**/*.part', recursive=True)); a.pause(600)
    t('the launcher shows the title from it', a.menu.E("!!document.querySelector('#s-launch img.logo')&&document.querySelector('#s-launch img.logo').naturalWidth>0"), a.menu.line())
    t('the line is back to the discs', 'ALL FOUR DISCS READY' in a.menu.line() and 'PICTURES' not in a.menu.line(), a.menu.line())
    t('Link\'s quiet screen has them too, without a restart', a.until(lambda: a.link.E("[...document.querySelectorAll('#wait img')].some(e=>e.naturalWidth>0)"), 9000), a.link.E("document.getElementById('wait')&&document.getElementById('wait').innerHTML.length"))
    a.press('settings', 'system'); t('SYSTEM > DISC PICTURES: MADE', a.menu.label('kit') == 'DISC PICTURES: MADE', a.menu.label('kit'))
    clean(a, 'the kit')
    if ok and (not os.path.isdir(OUT + '/kit') or json.load(open(OUT + '/kit/manifest.json'))['v'] != m['v']): shutil.copytree(g, OUT + '/kit.new'); shutil.rmtree(OUT + '/kit', True); os.rename(OUT + '/kit.new', OUT + '/kit')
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
    PAGES = {'picture': {'layout': 3, 'swap': 2, 'wide': 2, 'look': 4, 'hires': 2, 'smooth': 2, 'integer': 2, 'bezel': 3, 'fps': 2}, 'game': {'mute': 2, 'subs': 2, 'res': 2, 'rewind': 2, 'fast': 2, 'sas': 2},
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
    t('they are kept as prefs', all(k in last for k in ('layout', 'swapScreens', 'wide', 'screen', 'hires', 'smooth', 'integer', 'bezel', 'showFps', 'muted', 'subs', 'resume', 'rewind', 'overclock', 'showAtStart', 'link',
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
    """INSERT DISC while playing, the disc a place names after it, and what choosing a file does (in the app's own list, as on a device without a file picker)"""
    other = next((x for x in sorted(glob.glob(os.path.expanduser('~/*work/**/*.chd'), recursive=True)) if 'koudelka' not in os.path.realpath(x).lower() and os.path.isfile(x)), None)   # another game's disc, if this PC has one
    a = app(card=CARD, home=home(slot2=(S2, 2, 2)), prefs={}, noFileBox=True); m = a.menu; begin(a); a.pause(800); a.key('BACK')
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


# ---------------------------------------------------------------- finding the discs, and choosing them in Android's own file picker (0.17)
ID, ES = '1234-5678', 'content://com.android.externalstorage.documents/document/'
def addr(vol, path):
    """a file's address as Android's picker hands it over"""
    return ES + urllib.parse.quote(vol + ':' + path, safe="!'()*")
def put(h, folder, discs=(1, 2, 3, 4), name='Koudelka (USA) (Disc %d).chd'):
    """the real discs in a folder of the phone's: links to this PC's"""
    d = h + '/' + folder; os.makedirs(d, exist_ok=True)
    for n in discs: os.symlink(os.path.realpath(WORK + '/disc/disc%d.chd' % n), d + '/' + name % n)
def chosen(a): p = a.cmd('prefs', name='koudelka'); return [p.get('disc%d' % n, '').replace(a.home, '') for n in (1, 2, 3, 4)]
def looked(a): return a.until(lambda: a.menu.E('fd.n>0&&!fd.on'), 25000)
def answer(a, code, *uris, away=True):
    """the picker's answer: with the app away meanwhile, as it is on a device"""
    n = a.menu.E('pk.n')
    if away: a.cmd('life', to='pause'); a.pause(150)
    a.cmd('result', code=code, **({'uri': uris[0]} if len(uris) == 1 else {'uris': list(uris)} if uris else {'ok': False}))
    if uris: a.until(lambda: a.menu.E('(n)=>pk.n!==n&&!discsBusy()', n), 20000)
    a.pause(250); return a.menu.line()

def g_find():
    """the discs found by themselves: on an SD card only (the Thor's), whatever they're called and however Android tells of the card"""
    h = home(); put(h, 'storage/1234-5678/ROMs/psx'); a = app('thor', home=h, discs=(), vols=[ID]); m = a.menu; ok = a.until(lambda: all(chosen(a)), 20000); a.pause(300)
    t('on an SD card only: all four found at the first start', ok and chosen(a) == ['/storage/1234-5678/ROMs/psx/Koudelka (USA) (Disc %d).chd' % n for n in (1, 2, 3, 4)] and 'ALL FOUR DISCS READY' in m.line() and m.keys()[0] == 'start' and not m.off('start'), (chosen(a), m.line()))
    w = a.toasts(); t('said once, with the place', w == ['Found all four discs on the SD card, in ROMs/psx'], w); t('the game plays from the card', begin(a) and a.until(lambda: a.frames() > 90, 9000)); a.key('BACK'); a.press('disc'); a.pause(300); t('and so does INSERT DISC 2', dis(a) == 1, dis(a)); clean(a, 'from a card'); a.close()
    for what, shut, kw in (('Android 11 and later: no app may list /storage', True, {}), ('a card Android gives the app no folder on: by its ID', True, {'noDirs': True}), ('Android 6: by listing /storage', False, {'noDirs': True, 'noVolumes': True, 'sdk': 23})):
        h = home(); put(h, 'storage/1234-5678/Stuff/more', name='KDL-%d.chd')
        if shut: os.chmod(h + '/storage', 0o311)
        a = app('thor', home=h, discs=(), vols=[ID], **kw); ok = a.until(lambda: all(chosen(a)), 20000); t(what + ', discs called KDL-1.chd', ok and chosen(a) == ['/storage/1234-5678/Stuff/more/KDL-%d.chd' % n for n in (1, 2, 3, 4)], (chosen(a), a.menu.line())); clean(a, what); a.close()

def g_findmore():
    """FIND MY DISCS: a card put in later, some of them there already, discs that were moved; what it says when there are none, another version's, a packed one"""
    h = home(); a = app(home=h, discs=()); m = a.menu; looked(a); t('no disc anywhere: the launcher says so and what to do', re.search(r"NO KOUDELKA DISCS IN \d+ FOLDERS\. PICK THEM IN ANDROID'S FILE PICKER\.", m.line()) and not a.toasts(), m.line())
    put(h, 'storage/1234-5678/Games', name='KDL-%d.chd'); a.cmd('vols', ids=[ID]); a.press('discs', 'find'); ok = a.until(lambda: all(chosen(a)) and not m.E('fd.on'), 15000); a.pause(100)
    t('a card put in, FIND MY DISCS: all four, by their own IDs', ok and chosen(a) == ['/storage/1234-5678/Games/KDL-%d.chd' % n for n in (1, 2, 3, 4)] and 'FOUND ALL FOUR DISCS ON THE SD CARD, IN GAMES.' in m.line() and m.off('find') and not a.toasts(), (chosen(a), m.line())); clean(a, 'none, then a card'); a.close()
    h = home(); put(h, 'storage/1234-5678/psx'); one = h + '/sdcard/Koudelka/Koudelka (USA) (Disc 1).chd'; a = app(home=h, discs=(1,), vols=[ID], prefs={'disc1': one}); m = a.menu; a.pause(600); t('Disc 1 chosen: nothing is looked for by itself', m.E('fd.n') == 0 and 'DISC 1 READY' in m.line(), m.line())
    a.press('discs', 'find'); a.until(lambda: all(chosen(a)) and not m.E('fd.on'), 15000); a.pause(100); t('FIND MY DISCS fills the three empty places; the one that was chosen stays', chosen(a)[0] == '/sdcard/Koudelka/Koudelka (USA) (Disc 1).chd' and chosen(a)[1:] == ['/storage/1234-5678/psx/Koudelka (USA) (Disc %d).chd' % n for n in (2, 3, 4)] and 'FOUND DISCS 2, 3 AND 4 ON THE SD CARD, IN PSX.' in m.line(), (chosen(a), m.line())); clean(a, 'three missing'); a.close()
    h = home(); put(h, 'storage/1234-5678/new place'); a = app(home=h, discs=(), vols=[ID], prefs={'disc%d' % n: h + '/storage/1234-5678/old place/Koudelka (USA) (Disc %d).chd' % n for n in (1, 2, 3, 4)}); ok = a.until(lambda: all('new place' in x for x in chosen(a)), 15000); a.pause(300)
    t('the discs moved to another folder: found again at the start', ok and 'ALL FOUR DISCS READY' in a.menu.line(), (chosen(a), a.menu.line())); a.close()
    h = home(); f = h + '/storage/emulated/0/Download'; os.makedirs(f); open(f + '/Koudelka (Europe) (Disc 1).iso', 'wb').write(iso('SLES_028.97', 600)); a = app(home=h, discs=()); m = a.menu; looked(a); a.pause(100)
    t('the European game: named, with its number, and not chosen', 'FOUND KOUDELKA, BUT NOT THE USA DISCS: ' in m.line() and 'IS SLES02897.' in m.line() and not any(chosen(a)), (m.line(), chosen(a))); os.remove(f + '/Koudelka (Europe) (Disc 1).iso')
    with open(f + '/Koudelka (USA) (Disc 1).7z', 'wb') as z: z.truncate(400 << 20)
    a.press('discs', 'find'); a.pause(300); looked(a); a.pause(100); t('a packed disc: what to do with it', 'Koudelka (USA) (Disc 1).7z IS PACKED. UNPACK IT, THEN PRESS FIND MY DISCS.' in m.line(), m.line()); clean(a, 'none of use'); a.close()

def g_findbig():
    """a card with more folders than the search goes through; STOP LOOKING; a game started meanwhile"""
    h = home(); c = h + '/storage/1234-5678'
    for i in range(41):
        for k in range(500): os.makedirs('%s/set %d/one %d' % (c, i, k))
    a = app(home=h, discs=(), vols=[ID]); m = a.menu; looked(a); a.pause(100); w = m.line(); t('20,541 folders on it: it stops at 20,000 and says that wasn\'t all', 'NO KOUDELKA DISCS IN 20,000 FOLDERS (NOT ALL OF THEM).' in w, w)
    # this PC is through 20,000 empty folders in a second or two, so what comes in the middle of a search is asked for in one breath with it (menu_pick_test.py has the page's side)
    last = lambda: a.trail().split('looking for the discs (FIND MY DISCS)')[-1]; off = lambda: a.until(lambda: 'the search ended' in last() and ', called off' in last(), 5000)
    a.press('discs'); m.E('App.findDiscs();App.findStop()'); t('STOP LOOKING ends it at once', off() and not a.until(lambda: m.E('fd.on'), 700), last())
    put(h, 'sdcard/Koudelka', (1,)); a.press('pick0'); answer(a, 32, addr('primary', 'Koudelka/Koudelka (USA) (Disc 1).chd')); t('Disc 1 picked', chosen(a)[0].endswith('(Disc 1).chd'), (chosen(a), m.line()))
    m.E('App.findDiscs();App.start()'); ok = a.until(a.playing, 20000); t('START in the middle of one: the game starts and the search ends', ok and off(), (ok, last()[-400:])); a.pause(500); a.key('BACK'); a.press('tolaunch'); a.pause(600); t('back on the launcher: not a word of it', 'LOOKING' not in m.line() and 'FOLDERS' not in m.line() and 'LEFT OFF ON DISC 1' in m.line(), m.line()); clean(a, 'many folders'); a.close()

def g_pick():
    """PICK DISC in Android's own picker: what it's asked for; a disc on a card and the rest beside it; none, a wrong one, several; from Downloads and a file manager"""
    h = home(); a = app('thor', home=h, discs=()); m = a.menu; looked(a); put(h, 'storage/1234-5678/My stuff/K & x', name='KDL-%d.chd'); a.cmd('vols', ids=[ID]); on = 'My stuff/K & x/KDL-%d.chd'; INIT = 'android.provider.extra.INITIAL_URI'
    a.press('discs', 'pick0'); q = a.cmd('question'); x = q['extras']; t('PICK DISC 1 opens Android\'s own picker: any kind of file, several at once, at the card', q['action'] == 'android.intent.action.OPEN_DOCUMENT' and q['code'] == 32 and q['type'] == '*/*' and 'OPENABLE' in str(q['cats']) and x['android.intent.extra.ALLOW_MULTIPLE'] is True and x[INIT] == ES + '1234-5678%3A', q)
    w = answer(a, 32, addr(ID, on % 1)); t('Disc 1 picked on the card: played from where it is, and the three beside it come along', chosen(a) == ['/storage/1234-5678/' + on % n for n in (1, 2, 3, 4)] and 'DISC 1 CHOSEN, AND DISCS 2, 3 AND 4 BESIDE IT.' in w and m.cur() == 's-discs', (chosen(a), w))
    a.press('dback'); t('the game plays from there', begin(a) and a.until(lambda: a.frames() > 90, 9000)); a.key('BACK'); a.press('tolaunch', 'discs', 'pick1'); q = a.cmd('question'); t('the next time it opens in that disc\'s folder', q['code'] == 33 and q['extras'][INIT] == ES + '1234-5678%3AMy%20stuff%2FK%20%26%20x', q)
    was = chosen(a); w = answer(a, 33); t('closed without a pick: nothing said, nothing changed', chosen(a) == was and w.startswith('DISC 1: KDL-1.chd') and not m.off('pick1'), (chosen(a), w)); a.press('pick1'); w = answer(a, 33, addr(ID, on % 4)); t('Disc 4 for Disc 2: it is chosen already', chosen(a) == was and 'THAT IS DISC 4, WHICH IS CHOSEN ALREADY. DISC 2 IS AS IT WAS.' in w, w)
    open(h + '/storage/1234-5678/other.iso', 'wb').write(iso('SLUS_901.01', 600)); a.press('pick0'); w = answer(a, 32, addr(ID, 'other.iso')); t('another game: refused by its number', chosen(a) == was and 'NOT KOUDELKA (USA): THAT DISC IS SLUS90101. DISC 1 IS AS IT WAS.' in w, w)
    put(h, 'sdcard/Download', name='dl%d.chd'); a.press('pick0'); w = answer(a, 32, *[addr('primary', 'Download/dl%d.chd' % n) for n in (3, 1, 4, 2)]); t('all four picked at once: each in its own place', chosen(a) == ['/storage/emulated/0/Download/dl%d.chd' % n for n in (1, 2, 3, 4)] and 'ALL FOUR DISCS CHOSEN.' in w, (chosen(a), w))
    dl = 'content://com.android.providers.downloads.documents/document/'; real = h + '/storage/1234-5678/' + on
    a.cmd('docs', map={dl + 'msf%3A1000000033': {'file': real % 1, 'name': 'KDL-1.chd', 'link': '/mnt/user/0/1234-5678/' + on % 1}, dl + 'raw%3A%2Fstorage%2F1234-5678%2FMy%20stuff%2FK%20%26%20x%2FKDL-2.chd': {'file': real % 2, 'name': 'KDL-2.chd'},
                       'content://org.made.up.files/root/storage/1234-5678/My%20stuff/K%20&%20x/KDL-3.chd': {'file': real % 3, 'noRow': True, 'pipe': True, 'link': 'pipe:[1234]'}})
    for n, u in ((1, dl + 'msf%3A1000000033'), (2, dl + 'raw%3A%2Fstorage%2F1234-5678%2FMy%20stuff%2FK%20%26%20x%2FKDL-2.chd'), (3, 'content://org.made.up.files/root/storage/1234-5678/My%20stuff/K%20&%20x/KDL-3.chd')):
        a.press('pick%d' % (n - 1)); w = answer(a, 31 + n, u); t(('Downloads, by where the open file is', 'Downloads, by its path', 'a file manager that gives neither name nor size')[n - 1], chosen(a)[n - 1] == '/storage/1234-5678/' + on % n, (chosen(a), w))
    for f, want in (('Koudelka (USA) (Disc 1).zip', 'IS PACKED. UNPACK IT FIRST.'), ('holiday.jpg', 'IS NOT A DISC IMAGE (.CHD, .BIN, .CUE, .ISO, .IMG OR .PBP).')):
        open(h + '/storage/1234-5678/' + f, 'wb').write(b'x' * 5000); was = chosen(a); a.press('pick0'); w = answer(a, 32, addr(ID, f)); t(f + ': the line says what it is', f + ' ' + want in w and chosen(a) == was, w)
    x = a.trail(); t('the trail has what happened, and nobody\'s folders', 'picked for Disc 1: 1 file, 1 with a path, 1 on a card' in x and 'My stuff' not in x and 'KDL' not in x, [l for l in x.split('\n') if 'My stuff' in l or 'KDL' in l][:3]); clean(a, 'the picker'); a.close()

def g_pickplace():
    """0.18: where Android's picker opens once the discs are gone: not at a place that's gone too; and coming back to the app with a card pulled out"""
    INIT = 'android.provider.extra.INITIAL_URI'; no = "NO KOUDELKA DISCS IN"
    def at(a, row='pick0'):
        """PICK DISC, where the picker opens, and closed again"""
        a.press(row); q = a.cmd('question'); answer(a, q['code']); return urllib.parse.unquote(q['extras'].get(INIT) or '').replace(urllib.parse.unquote(ES), '')
    h = home(); os.makedirs(h + '/sdcard/ROMs/psx'); open(h + '/sdcard/ROMs/psx/other.txt', 'w').write('x'); a = app('thor', home=h, discs=(), vols=[ID]); m = a.menu; looked(a); put(h, 'storage/1234-5678/My stuff', name='KDL-%d.chd'); mine = h + '/storage/1234-5678/My stuff'
    a.press('discs'); w = at(a); t('nothing picked yet: in the PlayStation folder the search came across', w == 'primary:ROMs/psx', w); a.press('pick0'); answer(a, 32, addr(ID, 'My stuff/KDL-1.chd')); t('picked on the card', all(chosen(a)), chosen(a)); os.rename(mine, h + '/storage/1234-5678/away'); m.E('refresh()'); w = at(a)
    t('the discs moved, their folder gone: in the PlayStation folder, not at a place that isn\'t there', w == 'primary:ROMs/psx', w); os.makedirs(mine); w = at(a); t('their folder is there without them: in it', w == '1234-5678:My stuff', w); os.rmdir(mine); os.rename(h + '/storage/1234-5678/away', mine); w = at(a, 'pick2'); t('the discs back: in their folder', w == '1234-5678:My stuff', w)
    # the card pulled out while the app is away: the page shows it without a press
    a.press('dback'); t('ready', 'ALL FOUR DISCS READY' in m.line() and not m.off('start'), m.line()); a.cmd('life', to='pause'); a.pause(200); os.rename(h + '/storage/1234-5678', h + '/pulled'); a.cmd('vols', ids=[]); a.cmd('life', to='resume'); a.pause(300)
    t('back in the app with the card gone: START GAME is dim, by itself', m.cur() == 's-launch' and m.off('start') and 'CHOOSE THE DISCS AGAIN' in m.line(), (m.off('start'), m.line())); a.press('discs'); w = at(a); t('and the picker opens in the PlayStation folder', w == 'primary:ROMs/psx', w)
    a.press('dback'); a.cmd('life', to='pause'); a.pause(200); os.rename(h + '/pulled', h + '/storage/1234-5678'); a.cmd('vols', ids=[ID]); a.cmd('life', to='resume'); a.pause(300); t('the card in again: ready again', 'ALL FOUR DISCS READY' in m.line() and not m.off('start'), m.line())
    # "Downloads" gives a number: the folder is remembered by the path that the open file has
    put(h, 'sdcard/Download/new', name='dl%d.chd'); dl = 'content://com.android.providers.downloads.documents/document/msf%3A1000000033'; real = h + '/sdcard/Download/new/dl1.chd'; a.cmd('docs', map={dl: {'file': real, 'name': 'dl1.chd', 'link': '/mnt/user/0/emulated/0/Download/new/dl1.chd'}})
    [m.E("(i)=>App.setDisc(i,'')", i) for i in range(4)]; m.E('refresh()'); a.press('discs', 'pick0'); answer(a, 32, dl); t('picked through Downloads, by its number', chosen(a)[0].endswith('Download/new/dl1.chd'), chosen(a)); d = h + '/sdcard/Download/new'; [os.remove(d + '/dl%d.chd' % n) for n in (1, 2, 3, 4)]; w = at(a); t('the files gone: in the folder they were in', w == 'primary:Download/new', w)
    os.rmdir(d); w = at(a); t('and the folder too: in the PlayStation folder', w == 'primary:ROMs/psx', w); a.press('dback'); a.press('settings', 'system', 'bios'); q = a.cmd('question'); f = h + '/sdcard/tmp/x.bin'; os.makedirs(h + '/sdcard/tmp'); open(f, 'wb').write(b'x'); u = addr('primary', 'tmp/x.bin'); a.cmd('docs', map={u: {'file': f}}); a.cmd('result', code=q['code'], uri=u); a.pause(400); a.toasts()
    b = lambda: (a.press('bios'), urllib.parse.unquote(a.cmd('question')['extras'].get(INIT) or '').replace(urllib.parse.unquote(ES), ''), a.cmd('result', code=17, ok=False))[1]; w = b(); os.remove(f); x = b(); os.rmdir(h + '/sdcard/tmp'); y = b(); t('BIOS the same: its folder while that is there, then the top of the storage', (w, x, y) == ('primary:tmp', 'primary:tmp', 'primary:'), (w, x, y)); clean(a, 'where it opens'); a.close()
    # a drive that Android keeps to itself: the app can't look, so it goes by whether Android still has the drive
    h = home(); os.makedirs(h + '/away'); open(h + '/away/one.iso', 'wb').write(iso('SLUS_010.51', 600)); u = addr('AAAA-BBBB', 'psx/one.iso'); a = app(home=h, discs=(), drives=['AAAA-BBBB'], docs={u: {'file': h + '/away/one.iso', 'link': '/mnt/media_rw/AAAA-BBBB/psx/one.iso'}}); m = a.menu; looked(a); a.press('discs', 'pick0'); answer(a, 32, u); a.press('farno'); w = at(a); t('a drive apps can\'t read: there again, while it\'s in', w == 'AAAA-BBBB:psx', w)
    a.cmd('drives', ids=[]); w = at(a); t('and not once it\'s out', w == 'primary:', w); cl = 'content://org.made.up.cloud/document/acc%3D1%3Bdoc%3D99'; a.cmd('docs', map={cl: {'file': h + '/away/one.iso', 'name': 'one.iso', 'link': 'pipe:[99]'}}); a.press('pick0'); answer(a, 32, cl); a.press('farno'); w = at(a); t('a cloud: only Android can tell, so its address as it was', w == urllib.parse.unquote(cl), w); clean(a, 'drives'); a.close()

def g_pickcopy():
    """a disc on a drive that apps can't read: asked about, copied in, played; stopped, broken off, no room, another game's; the app closed in the middle"""
    h = home(); d = h + '/away'; os.makedirs(d); U = lambda f: addr('AAAA-BBBB', f); sd = h + '/storage/emulated/0/Koudelka/'
    for f, i in (('one.iso', 'SLUS_010.51'), ('two.iso', 'SLUS_011.00'), ('three.iso', 'SLUS_011.01'), ('other.iso', 'SLUS_901.01')): open(d + '/' + f, 'wb').write(iso(i, 600))
    os.symlink(os.path.realpath(WORK + '/disc/disc1.chd'), d + '/real.chd'); D = lambda f, **k: {U(f): dict({'file': d + '/' + f, 'link': '/mnt/media_rw/AAAA-BBBB/' + f}, **k)}; halves = lambda: glob.glob(sd + '*.copying')
    a = app(home=h, discs=(), drives=['AAAA-BBBB'], docs={**D('one.iso', kbps=500), **D('two.iso'), **D('three.iso', breaks=600000), **D('other.iso'), **D('real.chd')}); m = a.menu; looked(a); a.press('discs', 'pick0'); w = answer(a, 32, U('one.iso'))
    t('a drive Android keeps to itself: the page asks before it copies', m.keys() == ['faryes', 'farno'] and m.label('faryes') == 'COPY IT (1 MB)' and "one.iso IS WHERE THE APP CAN'T PLAY FROM. COPY IT INTO ITS FOLDER?" in w and ' FREE.' in w and not any(chosen(a)), (m.keys(), m.label('faryes'), w))
    a.key('BACK'); t('Back is NO', m.keys()[0] == 'pick0' and 'NOT COPIED, SO NOT CHOSEN.' in m.line() and m.cur() == 's-discs', m.line()); a.press('pick0'); answer(a, 32, U('one.iso')); a.press('faryes'); seen = set(); a.until(lambda: seen.add(m.line()) or chosen(a)[0], 15000, 60); a.pause(200)
    t('COPY IT: the count, then it is chosen from the app\'s folder, the same to the byte', any(re.search(r'COPYING one\.iso \d+%, \d+ [KM]B OF 1 MB', x) for x in seen) and chosen(a)[0] == '/storage/emulated/0/Koudelka/one.iso' and open(sd + 'one.iso', 'rb').read() == open(d + '/one.iso', 'rb').read() and not halves(), (sorted(seen)[:3], chosen(a), halves()))
    a.press('pick0'); answer(a, 32, U('one.iso')); t0 = time.time(); a.press('faryes'); a.until(lambda: m.keys()[0] == 'pick0' and not m.E('discsBusy()'), 9000); t('picked again: the copy that\'s there is used', time.time() - t0 < 2 and len(glob.glob(sd + 'one*')) == 1, (time.time() - t0, glob.glob(sd + 'one*')))
    open(sd + 'two.iso', 'wb').write(b'something else'); a.press('pick1'); answer(a, 33, U('two.iso')); a.press('faryes'); a.until(lambda: chosen(a)[1], 9000); t('another file of that name is there: it stays, and the copy gets a number', chosen(a)[1] == '/storage/emulated/0/Koudelka/two (2).iso' and open(sd + 'two.iso', 'rb').read() == b'something else', chosen(a))
    a.press('pick2'); answer(a, 34, U('three.iso')); a.press('faryes'); a.until(lambda: 'NOT COPIED' in m.line(), 9000); t('a drive pulled out in the middle: said, and no half of it left', 'NOT COPIED: THE FILE COULD NOT BE READ TO THE END.' in m.line() and not chosen(a)[2] and not halves() and not os.path.exists(sd + 'three.iso'), (m.line(), halves()))
    a.press('pick2'); answer(a, 34, U('other.iso')); a.press('faryes'); a.until(lambda: 'NOT KOUDELKA' in m.line(), 9000); t('a copy that turns out to be another game is thrown away', 'THAT DISC IS SLUS90101. DISC 3 IS STILL TO PICK.' in m.line() and not os.path.exists(sd + 'other.iso'), m.line())
    a.press('pick2'); answer(a, 34, U('one.iso')); a.press('faryes'); a.until(lambda: 'THAT IS DISC 1' in m.line(), 9000); t('Disc 1 copied in once more, for Disc 3: said, and the copy that Disc 1 plays from stays', 'WHICH IS CHOSEN ALREADY. DISC 3 IS STILL TO PICK.' in m.line() and os.path.exists(sd + 'one.iso') and chosen(a)[0].endswith('/one.iso'), (m.line(), glob.glob(sd + '*.iso')))
    twice = 'content://org.made.up.files/id/77'; a.cmd('docs', map={**D('three.iso'), twice: {'file': d + '/three.iso', 'name': 'three.iso', 'link': '/mnt/media_rw/AAAA-BBBB/three.iso'}}); a.press('pick2'); answer(a, 34, U('three.iso'), twice); a.press('faryes'); ok = a.until(lambda: chosen(a)[2] and not m.E('discsBusy()'), 9000); a.pause(200)
    t('one file picked under two addresses: one copy, chosen, and it stays', ok and chosen(a)[2] == '/storage/emulated/0/Koudelka/three.iso' and glob.glob(sd + 'three*') == [sd + 'three.iso'], (chosen(a), glob.glob(sd + 'three*'), m.line())); m.E("App.setDisc(2,'')"); os.remove(sd + 'three.iso'); m.E('refresh()'); a.pause(200)
    a.cmd('docs', map={**D('three.iso', kbps=200), **D('one.iso', size=9 << 50), **D('real.chd')}); a.press('pick2'); answer(a, 34, U('three.iso')); a.press('faryes'); a.until(lambda: m.label('find') == 'STOP COPYING', 3000); a.pause(500); a.press('find'); a.until(lambda: 'STOPPED' in m.line(), 5000); t('STOP COPYING does, and leaves nothing', 'THE COPY WAS STOPPED.' in m.line() and a.until(lambda: not halves(), 3000) and not os.path.exists(sd + 'three.iso'), (m.line(), halves()))
    a.press('pick2'); answer(a, 34, U('one.iso')); a.press('faryes'); a.until(lambda: 'NOT COPIED' in m.line(), 5000); t('no room for it: how much is needed and how much there is', re.search(r'NOT COPIED: NOT ENOUGH ROOM: [\d.]+ GB NEEDED, [\d.]+ GB FREE\.', m.line()) and not halves(), m.line())
    cl = 'content://org.made.up.cloud/document/acc%3D1%3Bdoc%3D99'; a.cmd('docs', map={cl: {'file': d + '/three.iso', 'name': 'three.iso', 'link': 'pipe:[99]', 'holds': 9000}, **D('real.chd')}); a.press('pick2'); t0 = time.time(); answer(a, 34, cl); took = time.time() - t0
    t('a cloud that fetches the whole file before it opens: not waited for, the page asks after six seconds', m.keys() == ['faryes', 'farno'] and 5 < took < 9, (took, m.keys(), m.line())); a.press('faryes'); a.until(lambda: m.label('find') == 'STOP COPYING', 3000); a.pause(450); t0 = time.time(); a.press('find', wait=0); a.until(lambda: 'STOPPED' in m.line(), 5000)
    t('STOP COPYING doesn\'t wait for it either', 'THE COPY WAS STOPPED.' in m.line() and time.time() - t0 < 2 and not m.off('pick2'), (time.time() - t0, m.line()))
    a.press('pick0'); answer(a, 32, U('real.chd')); a.press('faryes'); ok = a.until(lambda: chosen(a)[0].endswith('real.chd') and not m.E('discsBusy()'), 60000, 100); a.press('dback'); t('the real Disc 1 copied in: the game plays from it', ok and begin(a) and a.until(lambda: a.frames() > 90, 9000), (chosen(a), m.line())); a.pause(6500); t('and the one that was stopped leaves nothing when it opens at last', not halves() and not os.path.exists(sd + 'three.iso'), glob.glob(sd + '*')); clean(a, 'copies'); a.cmd('life', to='destroy'); a.pause(200); a.close()
    a = app(home=h, discs=(), prefs=None, drives=['AAAA-BBBB'], docs=D('three.iso', kbps=200)); m = a.menu; a.press('discs', 'pick2'); answer(a, 34, U('three.iso')); a.press('faryes'); a.until(halves, 5000); a.p.kill(); a.p.wait(); t('the app gone in the middle: half a copy is there', len(halves()) == 1, halves()); a.close()
    a = app(home=h, discs=(), prefs=None); a.pause(400); t('the next start throws it away, and the finished ones stay', not halves() and os.path.exists(sd + 'one.iso') and os.path.exists(sd + 'two.iso'), glob.glob(sd + '*')); a.close()

def g_pickno():
    """without what the picker needs: no picker, only the older kind, no permission to read the storage; the app closed by Android while the picker is up; the BIOS"""
    h = home(); a = app('thor', home=h, discs=(), noFileBox=True); m = a.menu; looked(a); put(h, 'storage/1234-5678/deep', name='KDL-%d.chd'); a.cmd('vols', ids=[ID]); a.press('discs', 'pick0'); a.pause(300); names = lambda: m.E('fileItems.map(e=>e.name)'); row = lambda n: (a.press('f%d' % names().index(n)), a.pause(200))
    t('no picker on the device: the app\'s own list, and the card is in it', m.cur() == 's-files' and names() == ['THIS DEVICE', 'SD CARD 1234-5678'] and 'STORAGES' in m.words() and m.off('up'), (m.cur(), names(), m.words()[:4])); row('SD CARD 1234-5678'); t('into the card; UP goes back to the storages', 'deep' in names() and not m.off('up'), names()); a.press('up'); a.pause(150); ok = names() == ['THIS DEVICE', 'SD CARD 1234-5678']; row('SD CARD 1234-5678'); row('deep')
    row('KDL-2.chd'); a.until(lambda: all(chosen(a)), 9000); a.pause(200); t('Disc 2 for Disc 1 there: its own place, and the rest beside it', ok and chosen(a) == ['/storage/1234-5678/deep/KDL-%d.chd' % n for n in (1, 2, 3, 4)] and 'DISC 2 CHOSEN, AND DISCS 1, 3 AND 4 BESIDE IT.' in m.line(), (chosen(a), m.line())); clean(a, 'no picker'); a.close()
    a = app(home=home(), discs=(), noAction='android.intent.action.OPEN_DOCUMENT'); a.press('discs', 'pick0'); q = a.cmd('question'); t('only the older kind of picker: that one', q and q['action'] == 'android.intent.action.GET_CONTENT' and q['code'] == 32, q); a.close()
    h = home(); f = h + '/away.iso'; open(f, 'wb').write(iso('SLUS_010.51', 600)); u = addr(ID, 'psx/one.iso'); a = app(home=h, discs=(), vols=[ID], storage=False, askStorage=True, docs={u: {'file': f, 'name': 'one.iso', 'link': '/storage/1234-5678/psx/one.iso'}}); m = a.menu; a.cmd('permit', yes=False); a.pause(300); a.cmd('question', clear=True)
    a.press('discs', 'pick0'); q = a.cmd('question'); t('no file access: PICK DISC asks for it first', q and 'READ_EXTERNAL_STORAGE' in q.get('permission', [''])[0], q); a.cmd('permit', yes=False); a.pause(200); q = a.cmd('question'); t('refused: the picker opens all the same', q.get('action') == 'android.intent.action.OPEN_DOCUMENT', q)
    w = answer(a, 32, u); t('and the page says what allowing it would save', 'OR ALLOW FILE ACCESS AND PICK AGAIN: NO COPY IS NEEDED THEN.' in w and m.keys() == ['faryes', 'farno'], w); a.press('farno'); a.toasts(); a.press('find'); a.cmd('permit', yes=False); a.pause(200); w = a.toasts(); t('FIND MY DISCS asks too, and says why it can\'t', any('Allow file access first' in x for x in w), w)
    put(h, 'storage/1234-5678/psx', name='KDL-%d.chd'); a.press('find'); a.cmd('permit', yes=True); ok = a.until(lambda: all(chosen(a)), 15000); t('allowed: found', ok and chosen(a)[0] == '/storage/1234-5678/psx/KDL-1.chd', (chosen(a), m.line())); clean(a, 'no file access'); a.close()
    a = app(home=home(), discs=(), storage=False, neverAsk=True); a.pause(300); a.past(); a.press('discs', 'pick0'); a.pause(300); q, p = a.cmd('question'), a.past(); t('refused for good: straight to the picker, no settings page', q.get('action') == 'android.intent.action.OPEN_DOCUMENT' and not [x for x in p if 'opens' in x], (q, p)); a.close()
    # Android needed the memory while its picker was up: the app is made anew, with what it had kept, and gets the answer then
    h = home(); put(h, 'storage/1234-5678/psx', name='KDL-%d.chd'); one = h + '/sdcard/Koudelka/Koudelka (USA) (Disc 1).chd'; a = app(home=h, discs=(1,), vols=[ID], prefs={'disc1': one, 'showAtStart': False, 'resume': False}); a.until(a.playing, 20000); a.key('BACK'); a.press('tolaunch', 'discs', 'pick1'); a.cmd('life', to='pause'); b = a.cmd('keep'); a.p.kill(); a.p.wait(); a.close(); t('what it keeps meanwhile', b.get('picking') is True, b)
    a = app(home=h, discs=(1,), vols=[ID], prefs=None, saved=b, result={'code': 33, 'ok': True, 'uri': addr(ID, 'psx/KDL-2.chd')}); m = a.menu; ok = a.until(lambda: all(chosen(a)), 15000); a.pause(300); t('made anew: the pick isn\'t lost, and DISCS says so, with SHOW LAUNCHER AT START off too', ok and m.cur() == 's-discs' and not a.get('running') and chosen(a)[1] == '/storage/1234-5678/psx/KDL-2.chd' and 'DISC 2 CHOSEN, AND DISCS 3 AND 4 BESIDE IT.' in m.line(), (m.cur(), a.get('running'), chosen(a), m.line())); a.close()
    a = app(home=home(slot1=(S1, 3, 3)), saved={'picking': True}, result={'code': 18, 'ok': True, 'uri': 'content://test/c.gme'}, docs={'content://test/c.gme': {'file': one2(OUT + '/c.gme')}}); m = a.menu; ok = a.until(lambda: 'impno' in (m.keys() or []), 9000); t('the same with IMPORT SAVE: the page asks as soon as it is there', ok and m.cur() == 's-card', (m.cur(), m.keys())); a.close()
    h = home(); os.makedirs(h + '/picked'); shutil.copyfile(WORK + '/host/sys/scph5501.bin', h + '/picked/My BIOS.bin'); open(h + '/picked/zeros.bin', 'wb').write(bytes(512 << 10)); a = app(home=h, bios=False); m = a.menu; a.toasts()
    for f, want, val in (('zeros.bin', 'That isn\u2019t a 512 KB PlayStation BIOS file', 'BIOS: BUILT-IN'), ('My BIOS.bin', 'BIOS added', 'BIOS: My BIOS.bin')):
        if f == 'zeros.bin': a.press('settings', 'system')
        a.press('bios'); q = a.cmd('question'); a.cmd('result', code=q['code'], uri='content://test/' + urllib.parse.quote(f)); a.pause(500); w = a.toasts(); t('BIOS, %s: %s' % (f, want), q['code'] == 17 and w == [want] and m.label('bios') == val, (q, w, m.label('bios')))
    clean(a, 'the BIOS'); a.close()
def one2(f): gme(f, 1071); return f

def g_nobios():
    """no PlayStation BIOS file, as on most devices: the core reports that as a lack at every start of the app, and the app says nothing of it, since one is built in (0.22); what else the core has to say still shows"""
    for n, bios, more in (('no file', False, {}), ('no file, BUILT-IN BIOS ONLY on', False, {'hleBios': True}), ('a file added', True, {})):
        a = app(card=CARD, bios=bios, prefs=dict(more, padType=2)); m = a.menu; w = a.toasts()
        def said(*rows): ok = begin(a, *rows); f = a.frames(); return a.toasts() if ok and a.until(lambda: a.frames() > f + 150, 9000) else None      # None: it didn't start
        r = said(); t(n + ': the launcher and START GAME say nothing of it', not any('BIOS' in x for x in w) and r == [], (w, r)); log = m.E('App.diagnostics()'); t(n + ': a report has it all the same', ('No BIOS files found' in log) == (not bios), log[-1500:])
        a.down('BUTTON_THUMBL', 'BUTTON_THUMBR'); a.pause(200); a.up('BUTTON_THUMBL', 'BUTTON_THUMBR'); a.pause(200); w = a.toasts(); t(n + ': the core\'s other messages come (L3 and R3 on a DualShock)', w in (['ANALOG ON'], ['ANALOG OFF']), w)
        a.key('BACK'); a.press('reset'); a.pause(450); a.press('reset'); f = a.frames(); ok = a.until(lambda: a.playing() and a.frames() > f + 150, 9000); w = a.toasts(); t(n + ': nor does RESET', ok and w == [], (ok, w))
        a.key('BACK'); a.press('tolaunch'); a.pause(300); a.toasts(); r = said('cont'); t(n + ': nor CONTINUE', r == [], r); a.key('BACK'); a.press('psettings', 'system'); w = (m.label('bios'), m._q('bios', "e.dataset.note||''"))
        t(n + ': SETTINGS > SYSTEM says which one there is', w == (('BIOS: scph5501.bin', 'Press to add a 512 KB PlayStation BIOS file.') if bios else ('BIOS: BUILT-IN', 'One is built in, so no file is needed. Press to add your own 512 KB PlayStation BIOS.')), w); clean(a, n); a.close()

# ---------------------------------------------------------------- a card that goes out, or comes in, while the app is open (0.19)
MEDIA, WENT, KEPT = 'android.intent.action.MEDIA_', 'THE SD CARD CAME OUT, SO THE GAME WAS CLOSED.', ' YOUR PLACE IS KEPT.'
def part(f):
    """one scene of a group: what stops it is a failed check of its own, and the next scene still runs"""
    n = len(OPEN)
    try: f()
    except Exception as e: t('%s: to its end' % f.__doc__, False, '%s: %s' % (type(e).__name__, str(e)[:300]))
    for a in OPEN[n:]: a.close()
def oncard(h, discs, folder='psx', own=()):
    """discs whose files are on the card itself, so that an open one is open there: the same files as in ~/.cache/kd-discs (copied once: WORK's lead to the PC's drive), and for `own` a copy of this card's alone, to cut short"""
    real = os.path.expanduser('~/.cache/kd-discs'); d = '%s/storage/%s/%s' % (h, ID, folder); os.makedirs(real, exist_ok=True); os.makedirs(d, exist_ok=True)
    for n in discs:
        s, f, p = os.path.realpath(WORK + '/disc/disc%d.chd' % n), '%s/disc%d.chd' % (real, n), '%s/.%d' % (real, os.getpid())
        if not os.path.isfile(f) or os.path.getsize(f) != os.path.getsize(s): shutil.copyfile(s, p); os.replace(p, f)
        (shutil.copyfile if n in own else os.link)(f, '%s/Koudelka (USA) (Disc %d).chd' % (d, n))
    return d
def alive(a): return a.p.poll() is None
def rest(a, ms):
    try: a.pause(ms)
    except OSError: time.sleep(ms / 1000)
def there(a, vol=ID):
    """the app's files on the card, open or mapped: what Android's volume daemon looks for in /proc before it takes a card away"""
    if not alive(a): return []
    p, tops, l = '/proc/%d' % a.p.pid, ('%s/storage/%s/' % (a.home, vol), a.home + '/pulled/'), []
    for n in os.listdir(p + '/fd'):
        try: l.append(os.readlink(p + '/fd/' + n))
        except OSError: pass
    l += [x.split(None, 5)[5].strip() for x in open(p + '/maps') if a.home in x]
    return sorted({os.path.basename(x) for x in l if x.startswith(tops)})
def tell(a, what, state=None, vol=ID, path=True):
    """Android's word of a card: what it answers when it's asked about it, and the message to the apps that listen (since Android 7 with the volume in it). How many heard"""
    if state: a.cmd('volstate', id=vol, state=state)
    return a.cmd('say', a=MEDIA + what, uri='file://%s/storage/%s' % (a.home, vol) if path else 'file:///dev/null', **({} if getattr(a, 'six', False) else {'uuid': vol}))
def takes(a, say=True, sig=True, watch=1500):
    """Android takes the card, as its volume daemon does: the word of it (say), SIGINT to whoever has a file open there (sig), a second look five seconds later, SIGTERM for whoever still has. What was open, for how long (s), and what was opened there again in the time after"""
    was, t0, again = there(a), time.time(), []; a.cmd('volstate', id=ID, state='ejecting')
    if say: tell(a, 'EJECT')
    if sig and alive(a): os.kill(a.p.pid, signal.SIGINT)
    while alive(a) and there(a) and time.time() - t0 < 5: rest(a, 40)
    took, end = round(time.time() - t0, 2), time.time() + watch / 1000
    while alive(a) and time.time() < end: again += there(a); rest(a, 60)
    if there(a): a.p.terminate(); a.p.wait(10)
    return was, took, again
def out(a, pulled=False):
    """and it's gone. It's still in the slot and in Android's list then ("unmounted"), or pulled out of it"""
    os.rename('%s/storage/%s' % (a.home, ID), a.home + '/pulled'); tell(a, 'UNMOUNTED', 'unmounted')
    if pulled: a.cmd('vols', ids=[]); tell(a, 'BAD_REMOVAL', path=False)
    a.pause(300)
def back(a):
    if os.path.isdir(a.home + '/pulled'): os.rename(a.home + '/pulled', '%s/storage/%s' % (a.home, ID))
    a.cmd('vols', ids=[ID]); tell(a, 'MOUNTED', 'mounted')
def fromcard(what, card, slots=True, **kw):
    """the app with these discs on the card and the others on the device's own storage, found by itself; with slots, 0.14's save from Disc 3 (room 83) loaded and played for a moment"""
    h = home(**({'slot2': (S2, 2, 2)} if slots else {})); oncard(h, card); a = app(card=CARD, home=h, discs=[n for n in (1, 2, 3, 4) if n not in card], vols=[ID], **kw)
    ok = a.until(lambda: all(chosen(a)), 20000); a.pause(200); a.toasts()
    if slots: a.press('states'); slot(a, 2, 'load'); ok = ok and a.until(a.playing, 15000) and a.until(lambda: room(a) == 83, 5000); free(a); a.pause(200)
    t(what + ': found there' + (' and played from there' if slots else ''), ok, (chosen(a), a.menu.line())); return a, a.menu
def closed(a, n, r, *open_):
    """what the five seconds are for"""
    t(n + ': the files open on it are closed in time, none is opened again, and the app is still there', r[0] == ['Koudelka (USA) (Disc %d).chd' % i for i in open_] and r[1] < 3 and not r[2] and alive(a), r + (alive(a),))

def g_cardout():
    """the card with the game's disc goes out in play: the game is closed with the place kept, the launcher says why, and with the card back CONTINUE goes on from there"""
    def real():
        """the card out in play"""
        n = real.__doc__; a, m = fromcard(n, (3, 4)); h = a.home; walks(a); a.pause(300); p = at(a); r = takes(a); closed(a, n, r, 3)
        t(n + ': the launcher, which says why and that the place is kept', a.until(lambda: m.cur() == 's-launch' and not a.get('running'), 3000) and WENT + KEPT + ' PUT THE SD CARD BACK TO CONTINUE' in m.line() and m.keys()[0] == 'cont' and m.off('cont') and not m.off('start') and not a.toasts(False), (m.cur(), m.line(), m.off('cont'), m.off('start'), a.toasts())); t(n + ': the pointer waits on CONTINUE', m.focus() == 'cont', m.focus())
        q = json.load(open(a.sd + '/states/Koudelka.resume.json')); t(n + ': the place, its picture and its discs are kept', q['boot'] == 2 and q['disc'] == 2 and abs(q['t'] / 1000 - time.time()) < 60 and {'Koudelka.resume.state', 'Koudelka.resume.jpg'} <= set(a.files('states')), (q, a.files('states')))
        a.press('states'); slot(a, 2, 'load'); w = a.toasts(); t(n + ': a slot of that disc\'s says what it needs', m.E('stMsg') == 'PUT THE SD CARD BACK FIRST' and w == ['Disc 3 is on the SD card, which is out. Put the card back first.'], (m.E('stMsg'), w))
        a.key('BACK'); a.press('discs'); t(n + ': DISCS says which are on it', 'DISCS 3 AND 4 ARE ON THE SD CARD, WHICH IS OUT.' in m.line(), m.line()); a.press('dback'); out(a); t(n + ', and gone: the launcher as before', WENT + KEPT + ' PUT THE SD CARD BACK TO CONTINUE' in m.line() and m.off('cont'), m.line())
        back(a); ok = a.until(lambda: not m.off('cont'), 6000); t(n + ', and in again: ready by itself, and not a word more of it', ok and 'LEFT OFF ON DISC 3' in m.line() and WENT not in m.line() and 'CARD' not in m.line(), m.line())
        was = m.focus(); [a.key('DPAD_UP') for _ in range(3) if m.focus() != 'cont']; t(n + ': back from DISCS the pointer is on its row, and the pad gets up to CONTINUE', (was, m.focus()) == ('discs', 'cont'), (was, m.focus())); a.key('BUTTON_A'); t(n + ': CONTINUE, the same room, the same spot', a.until(a.playing, 15000) and a.until(lambda: room(a) == 83, 5000) and far(p, at(a)) < 40, (room(a), p, at(a))); a.pause(500); f = a.frames(); a.pause(1000); t(n + ': it plays on', a.frames() - f > 40, a.frames() - f)
        x = a.trail(); t(n + ': the trail has it, and neither the card nor a folder by name', all(w in x for w in ('a card is going out, with a file of ours open on it', 'the card with Disc 3 goes out: the game was closed, the place kept', 'a card is out', 'a card is in')) and ID not in x and 'psx' not in x, x[-900:]); clean(a, n)
        # if Android ends the app after all, that's no crash
        tell(a, 'EJECT', 'ejecting'); a.p.kill(); a.p.wait(); a.close(); a = app(home=h, prefs=None, discs=(), vols=[ID]); a.pause(1500); t(n + ', the app ended all the same: the next start has no crash box and no report', a.cmd('box') is None and not a.files('reports') and a.menu.keys()[0] == 'cont', (a.cmd('box'), a.files('reports'), a.menu.keys()))
    def paused():
        """the signal alone, with the pause menu's PICTURE page up"""
        n = paused.__doc__; a, m = fromcard(n, (3,)); a.key('BACK'); a.press('psettings', 'picture'); r = takes(a, say=False); closed(a, n, r, 3)
        t(n + ': the launcher, the pointer on CONTINUE', a.until(lambda: m.cur() == 's-launch' and not a.get('running'), 3000) and m.E('stack.length') == 1 and m.focus() == 'cont' and WENT + KEPT in m.line(), (m.cur(), m.E('stack.length'), m.focus(), m.line()))
        out(a, pulled=True); t(n + ', and pulled out of the slot: the same', 'PUT THE SD CARD BACK TO CONTINUE' in m.line() and m.off('cont'), m.line()); a.press('start'); a.pause(450); a.press('start'); t(n + ': START GAME from another disc works', a.until(a.playing, 15000) and a.get('bootSlot') == 0, a.toasts())
        a.pause(500); a.key('BACK'); a.press('tolaunch'); a.pause(300); t(n + ': once a game has been on, the line only says what CONTINUE needs', WENT not in m.line() and 'PUT THE SD CARD BACK TO CONTINUE' in m.line(), m.line()); clean(a, n)
    def away():
        """the app away, the game waiting in it"""
        n = away.__doc__; a, m = fromcard(n, (3,)); a.cmd('life', to='pause'); a.pause(300); r = takes(a); closed(a, n, r, 3); a.cmd('life', to='resume'); a.pause(500)
        t(n + ': back in the app, the launcher says it', m.cur() == 's-launch' and not a.get('running') and a.get('menuVisible') and WENT + KEPT in m.line(), (m.cur(), a.get('running'), m.line())); out(a); a.cmd('life', to='pause'); a.pause(200); back(a); a.pause(900); a.cmd('life', to='resume'); a.pause(400)
        t(n + ': the card in again meanwhile, ready, the pointer on CONTINUE', not m.off('cont') and WENT not in m.line() and m.focus() == 'cont', (m.line(), m.focus())); a.key('BUTTON_A'); t(n + ': A, and it goes on', a.until(a.playing, 15000), a.toasts()); clean(a, n)
    part(real); part(paused); part(away)

def g_cardout2():
    """the same: a game begun a moment ago; Disc 2 put in from the card; a list that leads to a disc on it"""
    def short():
        """a game begun a moment ago over an older place"""
        n = short.__doc__; h = home(resume=(S2, 2, 2)); oncard(h, (1,)); a = app(card=CARD, home=h, discs=(2, 3, 4), vols=[ID]); m = a.menu; f = a.sd + '/states/Koudelka.resume.state'; a.until(lambda: all(chosen(a)), 20000); a.pause(200); one = md5(f)
        a.press('start'); a.pause(450); a.press('start'); ok = a.until(a.playing, 15000) and a.until(lambda: a.frames() > 150, 9000); r = takes(a); closed(a, n, r, 1)
        t(n + ': the older one stays, and nothing is said of a place kept', ok and md5(f) == one and WENT in m.line() and KEPT not in m.line() and 'LEFT OFF ON DISC 3' in m.line() and not m.off('cont') and m.off('start'), (ok, md5(f) == one, m.line(), m.off('cont'), m.off('start')))
        a.press('cont'); t(n + ': CONTINUE goes there', a.until(a.playing, 15000) and a.until(lambda: room(a) == 83, 5000), (room(a), a.toasts())); clean(a, n)
    def swap():
        """Disc 2 put in from the card, Disc 1 on the device"""
        n = swap.__doc__; a, m = fromcard(n, (2,), slots=False); begin(a); a.until(lambda: a.frames() > 200, 9000); a.key('BACK'); a.press('disc'); a.pause(300); ok = dis(a) == 1; a.press('resume'); a.pause(400); r = takes(a); closed(a, n, r, 2)
        q = json.load(open(a.sd + '/states/Koudelka.resume.json')); t(n + ': the place is kept with both discs', ok and (q['boot'], q['disc']) == (0, 1) and WENT + KEPT in m.line() and m.off('cont') and not m.off('start'), (ok, q, m.line()))
        out(a); back(a); a.until(lambda: not m.off('cont'), 6000); a.press('cont'); t(n + ': CONTINUE has Disc 2 in the drive', a.until(a.playing, 15000) and dis(a) == 1 and there(a) == ['Koudelka (USA) (Disc 2).chd'], (dis(a), there(a), a.toasts())); clean(a, n)
    def listed():
        """a list (.m3u) on the device that leads to a disc on the card"""
        n = listed.__doc__; h = home(); d = oncard(h, (1,)); f = h + '/sdcard/Koudelka/k.m3u'; open(f, 'w').write(d + '/Koudelka (USA) (Disc 1).chd\n'); a = app(card=CARD, home=h, discs=(), vols=[ID], prefs={'disc1': f}); m = a.menu; ok = begin(a) and a.until(lambda: a.frames() > 200, 9000); r = takes(a); closed(a, n, r, 1)
        t(n + ': the launcher says why', ok and a.until(lambda: m.cur() == 's-launch' and not a.get('running'), 3000) and WENT + KEPT in m.line(), (ok, m.line())); out(a); a.toasts(); a.press('cont'); a.pause(400); w = a.toasts(); t(n + ', and gone: still, and CONTINUE says that it can\'t be loaded', WENT + KEPT in m.line() and w == ['Couldn\'t load k.m3u'] and not a.get('running'), (m.line(), w)); back(a); t(n + ', and in again: no more', a.until(lambda: WENT not in m.line(), 6000), m.line())
        a.press('cont'); t(n + ': CONTINUE', a.until(a.playing, 15000) and a.until(lambda: a.frames() > 60, 5000), a.toasts()); clean(a, n)
    part(short); part(swap); part(listed)

def g_cardstay():
    """what a card's going leaves alone: a game whose disc is elsewhere; a card that stays after all; a signal that's about no card. And Android 6, which can't be asked"""
    def other():
        """another disc's card goes"""
        n = other.__doc__; a, m = fromcard(n, (2,), slots=False); begin(a); a.until(lambda: a.frames() > 200, 9000); r = takes(a, sig=False); f = a.frames(); a.pause(700); t(n + ': the game goes on', not r[0] and not r[2] and a.playing() and a.frames() - f > 25, (r, a.playing(), a.frames() - f))
        m.E('App.insertDisc(1)'); a.pause(300); w = a.toasts(); t(n + ': INSERT DISC 2 meanwhile: said, and Disc 1 stays in the drive', w == ['Disc 2 is on the SD card, which is out. Put the card back first.'] and dis(a) == 0 and a.playing(), (w, dis(a))); out(a); a.key('BACK'); t(n + ': the pause menu has the discs that are there', m.label('disc') == 'INSERT DISC 3', m.label('disc'))
        back(a); ok = a.until(lambda: m.E('S.discs[1].ok'), 6000); a.press('discnext'); a.press('discnext') if m.label('disc') != 'INSERT DISC 2' else None; a.press('disc'); a.pause(400); w = a.toasts(); t(n + ', and is back: INSERT DISC 2 works', ok and w == ['Disc 2 inserted'] and dis(a) == 1, (ok, w, dis(a))); a.press('resume'); f = a.frames(); a.pause(600); t(n + ': and it plays on', a.frames() - f > 20, a.frames() - f); clean(a, n)
    def late():
        """a disc whose card came in after the game started"""
        n = late.__doc__; h = home(); d = oncard(h, (2,)); os.rename(h + '/storage/' + ID, h + '/pulled'); a = app(card=CARD, home=h, discs=(1, 3, 4), vols=[], prefs={**{'disc%d' % i: '%s/sdcard/Koudelka/Koudelka (USA) (Disc %d).chd' % (h, i) for i in (1, 3, 4)}, 'disc2': d + '/Koudelka (USA) (Disc 2).chd'}); m = a.menu
        t(n + ': the launcher knows where it is', 'DISCS 1, 3 AND 4 READY' in m.line() and m.E('S.discs[1].out'), m.line()); begin(a); a.until(lambda: a.frames() > 200, 9000); back(a); a.pause(900); m.E('App.insertDisc(1)'); a.pause(300); w = a.toasts()
        t(n + ': what to do, and the game goes on with its own', w == ['Disc 2 wasn\'t there when the game started. QUIT TO TITLE and CONTINUE, then insert it.'] and dis(a) == 0 and a.playing(), (w, dis(a))); a.key('BACK'); t(n + ': that row is called so', m.label('tolaunch') == 'QUIT TO TITLE', m.keys()); a.press('tolaunch', 'cont'); ok = a.until(a.playing, 15000); a.pause(400); m.E('App.insertDisc(1)'); a.pause(300); w = a.toasts(); t(n + ': and then it works', ok and w == ['Disc 2 inserted'] and dis(a) == 1, (ok, w, dis(a))); clean(a, n)
    def stays():
        """a card that stays after all"""
        n = stays.__doc__; a, m = fromcard(n, (1, 2, 3, 4), slots=False, prefs={'music': False}); takes(a, sig=False, watch=500); d = m.off('start'); a.cmd('volstate', id=ID, state='mounted'); ok = a.until(lambda: not m.off('start'), 7000); t(n + ': its discs are away for a few seconds, then back', d and ok and 'ALL FOUR DISCS READY' in m.line(), (d, ok, m.line())); t(n + ': and play', begin(a)); clean(a, n)
    def nocard():
        """a signal that is about no card"""
        n = nocard.__doc__; a = app(card=CARD, home=home()); a.pause(300); t0 = time.time(); os.kill(a.p.pid, signal.SIGINT)
        try: c = a.p.wait(6)
        except subprocess.TimeoutExpired: c = None
        t(n + ': ends the app, as it always did', c == -signal.SIGINT and time.time() - t0 < 3, (c, round(time.time() - t0, 2)))
    def six():
        """Android 6"""
        n = six.__doc__; a, m = fromcard(n, (3,), noDirs=True, noVolumes=True, sdk=23); a.six = True; r = takes(a, say=False); closed(a, n, r, 3); t(n + ': the launcher says why', a.until(lambda: m.cur() == 's-launch', 3000) and WENT + KEPT in m.line() and m.off('cont'), m.line()); tell(a, 'EJECT'); out(a); t(n + ', and gone', 'PUT THE SD CARD BACK TO CONTINUE' in m.line(), m.line())
        back(a); t(n + ', and in again', a.until(lambda: not m.off('cont'), 6000) and WENT not in m.line(), m.line()); a.press('cont'); t(n + ': CONTINUE', a.until(a.playing, 15000) and a.until(lambda: room(a) == 83, 5000), room(a)); clean(a, n)
    part(other); part(late); part(stays); part(nocard); part(six)

def g_cardpull():
    """a card pulled out of the slot: its files can't be read any more before Android says a word, in the middle of a movie or while the game loads. The place kept then still goes on with the card back"""
    def pull(n, a, m, d, i, ms):
        """cuts the disc's file short under the running game, as a read past a pulled card's end; then Android takes the card, and it's put back whole"""
        f = '%s/Koudelka (USA) (Disc %d).chd' % (d, i); os.truncate(f, 1 << 20); a.pause(ms); f0 = a.frames(); r = takes(a); closed(a, n, r, i); t(n + ': the place is kept', a.until(lambda: m.cur() == 's-launch', 3000) and WENT + KEPT in m.line(), m.line()); out(a, pulled=True)
        os.remove(f.replace('/storage/' + ID, '/pulled')); os.link(os.path.expanduser('~/.cache/kd-discs/disc%d.chd' % i), f.replace('/storage/' + ID, '/pulled')); back(a); a.until(lambda: not m.off('cont'), 6000); a.press('cont'); return a.until(a.playing, 15000)
    def movie():
        """pulled out in a movie"""
        n = movie.__doc__; h = home(slot1=(WIN, 3, 3)); d = oncard(h, (4,), own=(4,)); a = app(card=CARD, home=h, discs=(1, 2, 3), vols=[ID]); m = a.menu; a.until(lambda: all(chosen(a)), 20000); a.press('states'); slot(a, 1, 'load'); a.until(a.playing, 15000); a.pause(1500); ok = pull(n, a, m, d, 4, 700)
        t(n + ': CONTINUE, and the movie goes on to its end', ok and a.until(lambda: scene(a) == 3 and a.link.E('KDEnd.shown()'), 30000), (ok, scene(a), a.toasts())); clean(a, n)
    def loading(at_):
        def f():
            h = home(); d = oncard(h, (1,), own=(1,)); n = f.__doc__; a = app(card=CARD, home=h, discs=(2, 3, 4), vols=[ID]); m = a.menu; a.until(lambda: all(chosen(a)), 20000); begin(a); a.until(lambda: a.frames() > at_, 30000, 10); ok = pull(n, a, m, d, 1, 700)
            t(n + ': CONTINUE, and the title comes up', ok and a.until(lambda: scene(a) == 0 and load(a) != 1, 45000), (ok, scene(a), load(a), a.toasts())); clean(a, n)
        f.__doc__ = 'pulled out %d s into the start' % (at_ / 60); return f
    part(movie); part(loading(600)); part(loading(900))

def g_cardmenu():
    """the card goes out and comes in with the launcher up: the page follows by itself; the picker isn't sent there; nothing stays open there after a game; FIND MY DISCS with nothing missing"""
    def opens(a, row='pick0'):
        """PICK DISC: where Android's picker opens; it's closed again"""
        a.press(row); q = a.cmd('question'); answer(a, q['code']); return urllib.parse.unquote(q['extras'].get('android.provider.extra.INITIAL_URI') or '').replace(urllib.parse.unquote(ES), '')
    def launcher():
        """the launcher up"""
        n = launcher.__doc__; h = home(); os.makedirs(h + '/sdcard/ROMs/psx'); open(h + '/sdcard/ROMs/psx/other.txt', 'w').write('x'); oncard(h, (1, 2, 3, 4), 'My stuff'); a = app('thor', card=CARD, home=h, discs=(), vols=[ID]); m = a.menu; a.until(lambda: all(chosen(a)), 20000); a.pause(300); a.toasts()
        r = takes(a, sig=False); t(n + ': START GAME dims by itself as the card goes, and the line says what to do', r[1] < 3 and not r[2] and m.off('start') and 'PUT THE SD CARD BACK, OR CHOOSE THE DISCS AGAIN' in m.line() and not a.toasts(False), (r, m.off('start'), m.line(), a.toasts())); out(a); a.press('discs'); t(n + ': DISCS says where they are', 'ALL FOUR DISCS ARE ON THE SD CARD, WHICH IS OUT.' in m.line(), m.line())
        w = opens(a); t(n + ': Android\'s picker isn\'t sent to a card that is out, though it\'s still in the slot', w == 'primary:ROMs/psx', w); a.press('dback'); back(a); t(n + ', and in again: ready by itself', a.until(lambda: not m.off('start'), 6000) and 'ALL FOUR DISCS READY' in m.line(), m.line()); a.press('discs'); w = opens(a); t(n + ': the picker opens in their folder again', w == '1234-5678:My stuff', w); a.press('dback')
        # Android's word that says only which card, not where
        tell(a, 'EJECT', 'ejecting', path=False); a.pause(200); d = m.off('start'); a.cmd('volstate', id=ID, state='mounted'); tell(a, 'MOUNTED', path=False); t(n + ': a word with no folder in it does as well', d and a.until(lambda: not m.off('start'), 6000), (d, m.line())); clean(a, n)
    def silent():
        """gone without a word, and START pressed"""
        n = silent.__doc__; a, m = fromcard(n, (1, 2, 3, 4), slots=False, prefs={'music': False}); a.cmd('volstate', id=ID, state='unmounted'); os.rename(a.home + '/storage/' + ID, a.home + '/pulled'); a.press('start'); a.pause(300); w = a.toasts()
        t(n + ': it says so, and the page is right again', w == ['Disc 1 is on the SD card, which is out. Put the card back first.'] and m.off('start') and 'PUT THE SD CARD BACK, OR CHOOSE THE DISCS AGAIN' in m.line(), (w, m.off('start'), m.line())); clean(a, n)
    def found():
        """a card put in while no disc is there"""
        n = found.__doc__; h = home(); oncard(h, (1, 2, 3, 4)); os.rename(h + '/storage/' + ID, h + '/pulled'); a = app(card=CARD, home=h, discs=(), vols=[]); m = a.menu; looked(a); a.pause(100); ok = 'NO KOUDELKA DISCS IN' in m.line(); a.toasts(); back(a); got = a.until(lambda: all(chosen(a)), 15000); a.pause(400); w = a.toasts()
        t(n + ': its discs are found by themselves', ok and got and 'ALL FOUR DISCS READY' in m.line() and not m.off('start') and w == ['Found all four discs on the SD card, in psx'], (ok, chosen(a), m.line(), w)); clean(a, n)
    def played():
        """a game played from the card and closed"""
        n = played.__doc__; a, m = fromcard(n, (1, 3), prefs={'music': False}); l = [there(a)]; a.key('BACK'); a.press('tolaunch'); a.pause(300); l.append(there(a)); a.press('start'); a.pause(450); a.press('start'); a.until(a.playing, 15000); a.pause(800); l.append(there(a)); a.key('BACK'); a.press('states'); slot(a, 2, 'load'); a.until(lambda: a.playing() and room(a) == 83, 15000); l.append(there(a)); a.key('BACK'); a.press('tolaunch'); a.pause(300); l.append(there(a))
        t(n + ': only the disc that\'s in is open, and after QUIT TO TITLE none', l == [['Koudelka (USA) (Disc 3).chd'], [], ['Koudelka (USA) (Disc 1).chd'], ['Koudelka (USA) (Disc 3).chd'], []], l); clean(a, n)
    def whole():
        """FIND MY DISCS with the discs back in their places"""
        n = whole.__doc__; h = home(); a = app(card=CARD, home=h, discs=(1, 2, 3, 4)); m = a.menu; d = h + '/sdcard/Koudelka'; f = [x for x in os.listdir(d) if x.endswith('.chd')]; a.until(lambda: all(chosen(a)), 20000); os.makedirs(h + '/away'); [os.rename(d + '/' + x, h + '/away/' + x) for x in f]; m.E('refresh()'); a.press('discs'); off = 'ALL' not in m.line() and not m.off('find')
        [os.rename(h + '/away/' + x, d + '/' + x) for x in f]; a.press('find'); a.until(lambda: not m.E('fd.on'), 20000); a.pause(300); t(n + ': it says that they\'re there', off and 'ALL FOUR DISCS ARE THERE.' in m.line() and 'NO MORE' not in m.line() and m.off('find') and m.focus() == 'dback', (off, m.line(), m.focus())); clean(a, n)
    part(launcher); part(silent); part(found); part(played); part(whole)

def g_cardread():
    """the card goes while the launcher reads from it: the pictures, the music, the discs' hashes, a copy, a search. Closed in time, no failure of any of them, and it goes on by itself once the card is back"""
    def pictures():
        """the disc's pictures being made"""
        n = pictures.__doc__; a, m = fromcard(n, (1, 2, 3, 4), slots=False, kit=False); ok = a.until(lambda: m.E('kit.busy') and there(a), 20000, 20); a.pause(1500); r = takes(a); closed(a, n, r, 1); out(a); a.pause(3500); t(n + ': no failure', ok and m.E('kit.err') == '' and not m.E('kit.busy') and 'kitretry' not in m.keys() and 'NOT MADE' not in m.line(), (ok, m.E('[kit.err,kit.busy]'), m.keys(), m.line()))
        back(a); ok = a.until(lambda: m.E('kitReady()'), 150000, 400); t(n + ', the card back: made', ok, (m.E('[kit.n,kit.of,kit.err]'), m.line())); clean(a, n)
    def music():
        """the menu music being made"""
        n = music.__doc__; a, m = fromcard(n, (1, 2, 3, 4), slots=False); ok = a.until(lambda: mst(a) == 'working' and there(a), 20000, 10); r = takes(a); closed(a, n, r, 1); out(a); a.pause(3000); t(n + ': put off, not failed', ok and mst(a) == 'none' and tries(a) is None and not wavs(a.home) and not m.E('mus.err'), (ok, mst(a), tries(a), wavs(a.home), m.E('mus.err')))
        back(a); t(n + ', the card back: made', a.until(lambda: mst(a) == 'ready', 60000, 100) and tries(a) is None, (mst(a), tries(a))); clean(a, n)
    def hashes():
        """the discs' hashes for RetroAchievements"""
        n = hashes.__doc__; a, m = fromcard(n, (1, 2, 3, 4), slots=False, prefs={'music': False, 'raUser': 'somebody', 'raToken': 'made-up'}); got = lambda: [i for i in range(4) if a.cmd('prefs', name='koudelka').get('raHash%d' % i)]
        m.E('(()=>{const r=App.raDiscRead;App.raDiscRead=function(){const t=performance.now();while(performance.now()-t<60);return r.apply(App,arguments)}})()'); m.E('App.raOn(true)'); t0 = time.time(); ok = False     # this PC reads all four in a moment: slower here
        while not ok and time.time() - t0 < 5: ok = bool(there(a)); time.sleep(.01)      # asked from outside: the page doesn't answer while it reads one
        r = takes(a); g = got(); out(a); a.pause(3000)
        t(n + ': closed in time, and none is given up', ok and r[1] < 3 and not r[2] and alive(a) and not m.E('rh.busy') and m.E('Object.keys(rh.done).length') == len(got()), (ok, r, g, got(), m.E('Object.keys(rh.done).length'))); back(a); t(n + ', the card back: all four', a.until(lambda: len(got()) == 4, 60000, 200), got()); clean(a, n)
    def copy():
        """a disc being copied in from a drive"""
        n = copy.__doc__; V = 'AAAA-BBBB'; h = home(); d = h + '/away'; os.makedirs(d); U = addr(V, 'one.iso'); open(d + '/one.iso', 'wb').write(iso('SLUS_010.51', 600)); sd = h + '/storage/emulated/0/Koudelka/'; D = lambda **k: {U: dict({'file': d + '/one.iso', 'link': '/mnt/media_rw/%s/one.iso' % V}, **k)}
        a = app(card=CARD, home=h, discs=(), drives=[V], docs=D(kbps=200)); m = a.menu; looked(a); a.press('discs', 'pick0'); answer(a, 32, U); a.press('faryes'); ok = a.until(lambda: m.label('find') == 'STOP COPYING', 3000); a.pause(500); tell(a, 'EJECT', 'ejecting', V); a.until(lambda: 'NOT COPIED' in m.line(), 4000); half = not a.until(lambda: not glob.glob(sd + '*.copying'), 3000)
        t(n + ', which goes out: said, and no half of it left', ok and 'NOT COPIED: THE SD CARD OR DRIVE CAME OUT.' in m.line() and not half and not os.path.exists(sd + 'one.iso'), (ok, m.line(), half)); tell(a, 'UNMOUNTED', 'removed', V); a.cmd('drives', ids=[]); a.pause(300)
        a.cmd('drives', ids=[V]); a.cmd('volstate', id=V, state='mounted'); a.cmd('docs', map=D(breaks=600000)); a.press('pick0'); answer(a, 32, U); a.cmd('volstate', id=V, state='ejecting'); a.press('faryes'); a.until(lambda: 'NOT COPIED' in m.line(), 9000); t(n + ', the read failing before Android\'s word: the same', 'NOT COPIED: THE SD CARD OR DRIVE CAME OUT.' in m.line(), m.line()); clean(a, n)
    def search():
        """a search through the card"""
        n = search.__doc__; h = home(); c = h + '/storage/' + ID; [os.makedirs('%s/set %d/one %d' % (c, i, k)) for i in range(20) for k in range(500)]; a = app(card=CARD, home=h, discs=(), vols=[ID], prefs={'music': False}); m = a.menu; looked(a); oncard(h, (1, 2, 3, 4), 'zz/yy/deep'); a.press('discs'); m.E('App.findDiscs()'); tell(a, 'EJECT', 'ejecting'); a.pause(300); ok = a.until(lambda: not m.E('fd.on'), 20000); a.pause(300)
        t(n + ', which goes out in the middle: none of its discs is chosen, none open', ok and not any(chosen(a)) and not there(a), (ok, chosen(a), there(a), m.line())); out(a); back(a); t(n + ', and is back: found by themselves', a.until(lambda: all(chosen(a)), 20000), (chosen(a), m.line())); clean(a, n)
    part(pictures); part(music); part(hashes); part(copy); part(search)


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


# ---------------------------------------------------------------- the border (0.24)
def rim(a):
    """the game's pane as the app draws it, by numbers: the picture's place, whether the border shows, how many of the picture's dots it covers, how light it is on the whole and at its brightest,
    how many colours it has, the line at the picture's edge (the dot next to it and the last of the room's line), and a mark of all of it"""
    from PIL import Image
    import numpy as np
    f = a.home + '/pane.png'; p = a.cmd('pane', f=f); x = np.asarray(Image.open(f).convert('RGB')).astype(int); os.remove(f); X, Y, W, H = p['pic']
    pic = np.zeros(x.shape[:2], bool); pic[max(0, Y):Y + H, max(0, X):X + W] = True; out = x[~pic]; n = max(2, int(2 * H / 240 + .5)); p.update(over=int((pic & (x != (255, 0, 255)).any(2)).sum()), light=0, top=0, colours=0, line=None, mark='')
    if len(out):
        p.update(light=round(float((out @ (299, 587, 114)).mean()) / 1000, 1), top=int(out.max()), colours=len(np.unique(out @ (65536, 256, 1))), mark=hashlib.md5(out.astype('uint8').tobytes()).hexdigest()[:8])
        p['line'] = [tuple(int(v) for v in (x[Y + H // 2, X - d] if X > n else x[Y - d, X + W // 2] if Y > n else x[Y + H - 1 + d, X + W // 2])) for d in (1, n, n + 1)]      # to its left, else above it, else below
    return p
def isroom(p): return p['on'] and not p['over'] and 16 <= p['light'] <= 23 and p['top'] < 150 and p['colours'] > 500 and p['line'][:2] == [(14, 10, 6), (78, 57, 38)] and max(p['line'][2]) < 40
def isgold(p): return p['on'] and not p['over'] and p['top'] > 200
def isbare(p): return not p['over'] and p['light'] == 0
def shut(a):
    """the app put away, then ended by Android: the way it's mostly left"""
    a.cmd('life', to='pause'); a.pause(200); a.p.kill(); a.p.wait(); a.close()
def isown(p): return p['on'] and p['top'] == 200 and p['light'] > 50 and p['over'] <= 4 * p['pic'][2]      # stretched, so its middle has a soft edge: two of the picture's lines above and below
def shows(a, kind, ms=4000): a.until(lambda: kind(rim(a)), ms, 100); p = rim(a); return kind(p), p
def borderline(m): return m.E("document.querySelector('.screen.on [data-key=bezel]').dataset.note")
def png(f, hole=(60, 10, 420, 260), size=(480, 270), colour=(200, 30, 30)):
    """a border as a player would make one: a plain colour with a see-through middle"""
    from PIL import Image
    im = Image.new('RGBA', size, colour + (255,)); im.paste((0, 0, 0, 0), hole); os.makedirs(os.path.dirname(f), exist_ok=True); im.save(f)
def g_border():
    """PICTURE > BORDER: a room of the game's own unless something else is chosen, and never over the picture; the gold frame, OFF, a player's own PNG; swapped screens and INTEGER SCALING; in the game"""
    a = app(card=CARD, home=home(slot1=(S1, 3, 3))); m = a.menu; ok, r = shows(a, isroom); t('the room by itself, there before the game starts, the picture as large as without a border', ok and r['pic'] == [240, 0, 1440, 1080], r)
    a.press('settings', 'picture'); t('BORDER: BLOODSTAINED ROOM, and its line', m.label('bezel') == 'BORDER: BLOODSTAINED ROOM' and 'wherever the screen leaves space' in borderline(m), (m.label('bezel'), borderline(m)))
    a.press('bezel'); ok, p = shows(a, isgold); t('GAME WINDOW: the gold frame, the picture smaller inside it', ok and p['pic'] == [300, 45, 1320, 990] and m.label('bezel') == 'BORDER: GAME WINDOW', (m.label('bezel'), p))
    a.press('bezel'); a.pause(200); p = rim(a); t('OFF: none', isbare(p) and not p['on'] and p['pic'] == r['pic'] and m.label('bezel') == 'BORDER: OFF', (m.label('bezel'), p))
    a.press('bezel'); ok, p = shows(a, isroom); t('and the room again, dot for dot', ok and p['mark'] == r['mark'] and a.cmd('prefs', name='koudelka')['bezel'] == 'room', p)
    a.press('swap'); a.pause(500); p = rim(a); t('the game on the second screen, 4:3: all of it is the picture\'s', isbare(p) and [p['w'], p['h']] == [1280, 960] and p['pic'] == [0, 0, 1280, 960], p); a.press('swap'); ok, p = shows(a, isroom); t('and back', ok and p['mark'] == r['mark'], p)
    f = a.sd + '/bezels/Mine.png'; png(f); m.E('refresh()'); a.press('bezel'); a.press('bezel'); a.pause(200); p = rim(a); t('a player\'s own PNG: over all of the pane, the picture in its middle', m.label('bezel') == 'BORDER: Mine' and isown(p) and p['pic'] == [293, 40, 1333, 1000], (m.label('bezel'), p))
    clean(a, 'the borders'); h = a.home; shut(a); os.rename(f, f + '.away')
    a = app(home=h, prefs=None); m = a.menu; ok, p = shows(a, isroom); t('that PNG gone at the next start: the room', ok and p['mark'] == r['mark'] and m.E('S.bezel') == 'room', (m.E('S.bezel'), p)); shut(a); os.rename(f + '.away', f)
    a = app(home=h, prefs=None); m = a.menu; p = rim(a); t('and back in the folder: the player\'s own again', isown(p) and m.E('S.bezel') == 'Mine.png', p); a.press('settings', 'picture', 'bezel', 'bezel'); shows(a, isroom); [a.key('BACK') for _ in range(2)]
    t('START', begin(a)); a.pause(500); n = len(a.get('bezel.sheets')); f0, t0 = a.frames(), time.time(); a.pause(3000); fps = (a.frames() - f0) / (time.time() - t0); p = rim(a); t('in the game: the room beside it, not made again, and as many pictures a second', isroom(p) and p['mark'] == r['mark'] and len(a.get('bezel.sheets')) == n <= 2 and 55 < fps < 65, (fps, n, p))
    a.key('BACK'); a.press('psettings', 'picture', 'swap'); a.pause(400); [a.key('BACK') for _ in range(3)]; a.pause(300); p = rim(a); a.key('BACK'); a.press('psettings', 'picture', 'swap'); [a.key('BACK') for _ in range(3)]; ok, q = shows(a, isroom); t('swapped there and back while it runs', isbare(p) and p['w'] == 1280 and ok and q['mark'] == r['mark'] and a.playing(), (p, q))
    a.key('BACK'); a.press('psettings', 'picture', 'integer'); ok, p = shows(a, lambda p: isroom(p) and p['pic'] == [320, 60, 1280, 960]); a.press('integer'); ok2, q = shows(a, lambda p: isroom(p) and p['mark'] == r['mark'])
    t('INTEGER SCALING: on all four sides of the smaller picture, there while the menu is still up; and off again', ok and ok2 and p['mark'] != r['mark'], (p, q)); [a.key('BACK') for _ in range(3)]; t('and the game goes on', a.playing()); clean(a, 'in the game'); a.close()
def g_borderfit():
    """the border on other screens, beside the picture or above and below it, with the touch pad under it; what an older version's setting becomes"""
    # the pane, and the picture in it: with the touch pad on an upright screen the picture is at the top, and the pad starts under the line round it
    for dev, pads, pic, what in (('konkr', True, [53, 0, 853, 640], 'one screen of 960 x 640'), ('pocket-s', True, [320, 0, 1920, 1440], 'one screen of 2560 x 1440'), ('tablet', True, [0, 0, 1024, 768], 'a 4:3 screen'), ([(2340, 1080, 2.75)], True, [450, 0, 1440, 1080], 'a phone on its side'),
                                 ([(1080, 2340, 2.75)], True, [0, 765, 1080, 810], 'a phone upright'), ([(1080, 2340, 2.75)], False, [0, 0, 1080, 810], 'a phone upright with the touch pad')):
        a = app(dev, pads=pads, card=CARD, home=home()); four = pic[2:] == [1024, 768]; ok, p = shows(a, isbare if four else isroom); t(what + (': no border, the picture fills it' if four else ': the room beside the picture'), ok and p['pic'] == pic, p)
        if not pads:
            n = a.get('pad.gameBottom'); a.press('settings', 'picture', 'bezel'); shows(a, isgold); q = rim(a); w = a.get('pad.gameBottom'); a.press('bezel'); a.pause(200); o = a.get('pad.gameBottom')
            t('  the pad starts under the picture and what is round it', n == 810 + 7 and w == q['pic'][1] + q['pic'][3] + 34 and o == 810, (n, w, o, q['pic']))
        clean(a, what); a.close()
    # what an older version kept: GAME WINDOW was the default, so it becomes the room, once; anything else stays, and so does what is chosen from then on
    for was, now, kind in ((None, 'room', isroom), ('window', 'room', isroom), ('off', 'off', isbare), ('Mine.png', 'Mine.png', isown)):
        h = home(); png(h + '/sdcard/Koudelka/bezels/Mine.png'); a = app(home=h, prefs=dict({'defaults': 14, 'touchMode': 0, 'stickMode': 0, 'opacity': 45}, **({'bezel': was} if was else {}))); ok, p = shows(a, kind); q = a.cmd('prefs', name='koudelka')
        t('an update from 0.14 to 0.23 with BORDER %s: %s' % (was or 'never touched', now), ok and a.menu.E('S.bezel') == now and q['defaults'] == 24 and q['opacity'] == 45 and q.get('bezel') == (was if was != 'window' else None), (q, p))
        if was == 'window':
            a.press('settings', 'picture', 'bezel'); a.pause(200); shut(a); a = app(home=h, prefs=None); ok, p = shows(a, isgold); t('  GAME WINDOW chosen after it: it stays at the next start', ok and a.menu.E('S.bezel') == 'window', p)
        a.close()
def g_borderart():
    """where the border's room comes from: the gold frame until a disc is there, then the first thing read from it; the map's JPEG of it from an older kit until then; damaged files, and making them again"""
    def discs(a, h): put(h, 'Koudelka discs'); a.press('discs', 'find')
    K = lambda h: h + '/files/gen/kit'
    h = home(); os.makedirs(h + '/Koudelka discs', exist_ok=True); shutil.rmtree(h + '/Koudelka discs'); a = app(home=h, discs=(), kit=False); m = a.menu; looked(a); ok, p = shows(a, isgold)
    t('no disc: the gold frame stands in', ok and p['pic'] == [300, 45, 1320, 990] and m.E('S.bezel') == 'room' and m.E('S.borderArt') is False, p); a.press('settings', 'picture'); t('and the line under BORDER says when the room comes', m.label('bezel') == 'BORDER: BLOODSTAINED ROOM' and 'once the app has read your disc' in borderline(m), borderline(m)); [a.key('BACK') for _ in range(2)]
    put(h, 'storage/emulated/0/Koudelka discs'); a.press('discs', 'find'); ok = a.until(lambda: m.E('S.borderArt'), 20000, 30); w = m.E('[kit.busy,kit.n]'); k = os.path.isfile(K(h) + '/manifest.json'); ok2, p = shows(a, isroom)
    t('the discs are there: the room is the first thing made, long before the rest', ok and w[0] and w[1] < 20 and not k and ok2 and p['pic'] == [240, 0, 1440, 1080], (ok, w, k, p)); r = p['mark']
    [a.key('BACK') for _ in range(2)]; t('START with the rest still to do', begin(a) and not os.path.isfile(K(h) + '/manifest.json') and isroom(rim(a)), rim(a)); clean(a, 'the first start'); a.close()

    # 0.14's to 0.23's kit: everything but the border's own picture
    h = home(); shutil.copytree(OUT + '/kit', K(h)); os.remove(K(h) + '/border.png'); man = json.load(open(K(h) + '/manifest.json')); man['v'] = 7; del man['pics']['border']; json.dump(man, open(K(h) + '/manifest.json', 'w'))
    a = app(home=h, discs=(), kit=False); m = a.menu; looked(a); ok, p = shows(a, isroom); j = p['mark']; t('a kit of 0.14 to 0.23: the room at once, out of the map\'s JPEG', ok and m.E('S.borderArt') is True and j != r, p)
    was = {os.path.join(d, x): os.stat(os.path.join(d, x)).st_mtime_ns for d, _, fs in os.walk(K(h)) for x in fs}; put(h, 'storage/emulated/0/Koudelka discs'); t0 = time.time(); a.press('discs', 'find'); ok = a.until(lambda: json.load(open(K(h) + '/manifest.json'))['v'] == 8, 20000, 60); s = time.time() - t0
    now = {os.path.join(d, x): os.stat(os.path.join(d, x)).st_mtime_ns for d, _, fs in os.walk(K(h)) for x in fs}; new = sorted(os.path.relpath(f, K(h)) for f in now if now[f] != was.get(f)); ok2, p = shows(a, lambda p: isroom(p) and p['mark'] == r)
    t('with a disc its own picture is made, that one alone (%.1f s), and the border is the better one' % s, ok and new == ['border.png', 'manifest.json'] and ok2, (new, p)); clean(a, 'an older kit'); a.close()

    # damaged files
    b = open(K(h) + '/border.png', 'rb').read(); open(K(h) + '/border.png', 'wb').write(b[:len(b) // 2]); a = app(home=h, prefs=None, kit=False); ok, p = shows(a, isroom); t('half a file: the JPEG instead', ok and p['mark'] == j, p); a.close()
    open(K(h) + '/cam/67727.jpg', 'wb').write(b'\xff\xd8\xff nothing'); a = app(home=h, prefs=None, kit=False); m = a.menu; ok, p = shows(a, isgold); t('both damaged: the gold frame', ok and m.E('S.borderArt') is False, p)
    a.press('settings', 'system', 'kit'); ok = a.until(lambda: m.E('S.borderArt'), 20000, 30); w = m.E('kit.busy'); ok2, p = shows(a, lambda p: isroom(p) and p['mark'] == r); t('SYSTEM > DISC PICTURES brings the room back at once', ok and w and ok2, (ok, w, p)); clean(a, 'damaged files'); a.close()


# ---------------------------------------------------------------- the wide picture (0.25)
RND = STATES + '/rnd81.state'                                     # a random fight, Disc 3
def look(a):
    """the newest picture the game gave the screen, by numbers: its shape, how light its own 320 columns are, and what lies to their left and right"""
    from PIL import Image
    import numpy as np
    f = a.home + '/look.png'; p = a.cmd('frame', f=f); x = np.asarray(Image.open(f).convert('RGB')).astype(float) @ (.299, .587, .114); os.remove(f); s = (p['w'] - 320) // 2 if p['h'] == 240 and p['w'] > 320 else 0
    mean = lambda q: round(float(q.mean()), 1) if q.size else None; return dict(size=(p['w'], p['h']), mid=mean(x[:, s:p['w'] - s]), left=mean(x[:, :s]), right=mean(x[:, p['w'] - s:]) if s else None, across=x.mean(0))
def told(q): return {k: v for k, v in q.items() if k != 'across'}
def drawn(a, cols, ms=9000):
    """waits for a picture of so many columns with something in it; a wide one's sides too"""
    def ok(): q = look(a); return q['size'] == (cols, 240) and q['mid'] > 3 and (cols == 320 or q['left'] > .5 and q['right'] > .5)
    return bool(a.until(ok, ms, 60)), look(a)
def film(a): return a.u(0x800AC734) == 0x00F001E0                 # a movie plays
def fight(a, n=2): a.key('BACK'); a.press('states'); slot(a, n, 'load'); a.until(a.playing, 15000)
def backs(a, n): [a.key('BACK') for _ in range(n)]
def g_wide():
    """WIDESCREEN on the Pocket Duo's top screen: the title and fights over all of it, the border gone meanwhile, rooms as before; the switch in the middle of a fight; a state's picture"""
    FULL, FOUR = [-3, 0, 1926, 1080], [240, 0, 1440, 1080]; a = app(card=CARD, home=home(slot1=(S1, 3, 3), slot2=(RND, 2, 2))); m = a.menu; ok, r = shows(a, isroom); a.press('settings', 'picture'); note = lambda k='wide': m.E("(k)=>document.querySelector('.screen.on [data-key='+k+']').dataset.note", k)
    t('WIDESCREEN is on by itself, and its line says what is wide', ok and m.label('wide') == 'WIDESCREEN: ON' and 'Fights show more at both sides' in note() and 'wide' not in a.cmd('prefs', name='koudelka'), (m.label('wide'), note())); backs(a, 2)
    seen = set(); marks = set(); begin(a)
    looks = []
    def until_film(): q = a.cmd('frame'); seen.add((q['w'], q['h'])); marks.add(rim(a)['mark']); looks.append(1); return film(a)
    t('START: up to the opening movie nothing is wide, and the border stays', a.until(until_film, 15000, 20) and (428, 240) not in seen and len(looks) > 4 and marks == {r['mark']}, (seen, len(looks), marks, r['mark'])); a.pause(700); q = look(a); p = rim(a); t('the movie is 4:3, the border beside it', q['size'] == (320, 240) and isroom(p) and p['mark'] == r['mark'] and p['pic'] == FOUR, (told(q), p))
    a.key('BUTTON_START'); ok = a.until(lambda: look(a)['size'] == (428, 240) and look(a)['mid'] > 8, 9000); q = look(a); p = rim(a); t('the title goes over the whole screen, black at its left, no border', ok and q['left'] == 0 and q['right'] > .2 and p['pic'] == FULL and isbare(p), (told(q), p))
    fight(a); ok, q = drawn(a, 428); p = rim(a); t('a fight: 428 columns over the whole screen, something at both sides, no border', ok and scene(a) == 2 and p['pic'] == FULL and isbare(p), (told(q), p)); fps = []
    while len(fps) < 4 and not (fps and 55 < fps[-1] < 65): f0, t0 = a.frames(), time.time(); a.pause(1500); fps.append((a.frames() - f0) / (time.time() - t0))          # asked again on a full PC
    t('at the game\'s own speed', 55 < fps[-1] < 65, fps)
    for _ in range(8):                                            # the fight has a few black pictures of its own about a second after this state
        drawn(a, 428); a.key('BACK'); a.pause(200); q = look(a)
        if q['mid'] > 3 and q['left'] > .5: break
        a.key('BACK'); a.pause(250)
    p = rim(a); a.press('states'); slot(a, 3, 'save', 700); from PIL import Image; import numpy as np; j = Image.open(a.sd + '/states/Koudelka.slot3.jpg'); x = np.asarray(j.convert('RGB')).astype(float) @ (.299, .587, .114); off = [round(float(np.abs(x.mean(0) - np.interp((np.arange(x.shape[1]) + .5) * n / x.shape[1] - .5 + at_, np.arange(428), q['across'])).mean()), 2) for at_, n in ((54, 320), (0, 320), (108, 320), (0, 428))]     # its columns against the middle of the wide picture, its left and right part, all of it
    t('the pause menu over it; a state saved there has the 4:3 part for its picture', p['pic'] == FULL and abs(j.width / j.height - 4 / 3) < .01 and off[0] < .7 and off[0] * 2 < min(off[1:]) and q['mid'] > 3, (p['pic'], j.size, off, told(q))); size = j.size; a.key('BACK')
    a.press('psettings', 'picture'); hr = note('hires'); was = a.get('wideN'); a.press('wide'); a.pause(200); w = (m.label('wide'), note(), note('hires'), was, a.get('wideN')); backs(a, 3); ok, q = drawn(a, 320); ok2, p = shows(a, isroom)
    t('switched off in the middle of the fight: 4:3 with the border, as before 0.25', w[0] == 'WIDESCREEN: OFF' and w[1] == 'Off: all of the game in 4:3, as it was made.' and w[3:] == (428, 0) and a.cmd('prefs', name='koudelka')['wide'] is False and ok and ok2 and scene(a) == 2 and p['pic'] == FOUR and p['mark'] == r['mark'], (w, told(q), p)); t('HIGH-RES 3D\'s line says that fights go without it, only while it is on', 'Fights go without it' in hr and 'Fights' not in w[2], (hr, w[2]))
    a.key('BACK'); a.press('psettings', 'picture', 'wide'); backs(a, 3); ok, q = drawn(a, 428); p = rim(a); t('and on again: wide at once', ok and p['pic'] == FULL and isbare(p), (told(q), p))
    fight(a, 1); ok, q = drawn(a, 320); ok2, p = shows(a, isroom); t('a room: 4:3, the same border as ever', ok and ok2 and scene(a) == 1 and p['pic'] == FOUR and p['mark'] == r['mark'] and len(a.get('bezel.sheets')) <= 2, (told(q), p, len(a.get('bezel.sheets'))))
    a.key('BACK'); a.press('states'); slot(a, 4, 'save', 700); j = Image.open(a.sd + '/states/Koudelka.slot4.jpg'); t('and its state\'s picture is as large as the fight\'s', j.size == size, (j.size, size)); t('the trail has it, for a crash report', 'widescreen with 428 columns' in a.trail(), a.trail()[-300:]); clean(a, 'the wide picture'); a.close()
def g_widemore():
    """a wide picture with the other settings of PICTURE: INTEGER SCALING, the looks, the gold frame and a player's own border, the game on the second screen; and the launcher after a fight"""
    FULL = [-3, 0, 1926, 1080]; a = app(card=CARD, home=home(slot1=(S1, 3, 3), slot2=(RND, 2, 2))); m = a.menu; note = lambda k='wide': m.E("(k)=>document.querySelector('.screen.on [data-key='+k+']').dataset.note", k); a.press('states'); slot(a, 1, 'load'); a.until(a.playing, 15000)
    # INTEGER SCALING: four times the game's lines; all 432 columns there are, and the room round them
    a.key('BACK'); a.press('psettings', 'picture', 'integer'); backs(a, 3); ok, p = shows(a, lambda p: isroom(p) and p['pic'] == [320, 60, 1280, 960]); fight(a); ok2, q = drawn(a, 432); ok3, w = shows(a, lambda p: isroom(p) and p['pic'] == [96, 60, 1728, 960])
    t('INTEGER SCALING: 432 columns, four dots each, and the border round that', ok and ok2 and ok3 and w['mark'] != p['mark'], (p, told(q), w)); a.key('BACK'); a.press('psettings', 'picture', 'integer')
    # the looks, and the borders that are made for a 4:3 picture
    for _ in range(4): a.press('look'); a.pause(120)
    a.press('bezel'); backs(a, 3); ok, q = drawn(a, 428); p = rim(a); fight(a, 1); ok2, q2 = drawn(a, 320); ok3, w = shows(a, isgold); t('the gold frame stays away from a wide picture, and is there in a room', ok and p['pic'] == FULL and isbare(p) and ok2 and ok3 and w['pic'] == [300, 45, 1320, 990], (told(q), p, w))
    png(a.sd + '/bezels/Mine.png'); a.key('BACK'); m.E('refresh()'); a.press('psettings', 'picture', 'bezel'); w = note('bezel'); backs(a, 3); ok2, p = shows(a, isown); fight(a); ok, q = drawn(a, 428); g = rim(a); t('a player\'s own border the same, and its line says so', ok2 and ok and g['pic'] == FULL and isbare(g) and w.endswith('Wide pictures go without it.'), (p, told(q), g, w))
    # the other screen is 4:3
    a.key('BACK'); a.press('psettings', 'picture', 'swap'); a.pause(300); w = note(), note('bezel'), m.label('wide'); backs(a, 3); ok, q = drawn(a, 320); p = rim(a); t('the game on the second screen, 4:3: no wide picture, and the line says why', ok and [p['w'], p['h']] == [1280, 960] and 'needs a wide screen' in w[0] and 'Wide' not in w[1] and w[2] == 'WIDESCREEN: ON', (told(q), p, w))
    a.key('BACK'); a.press('psettings', 'picture', 'swap'); backs(a, 3); ok, q = drawn(a, 428); p = rim(a); t('and back: wide', ok and p['pic'] == FULL and a.playing(), (told(q), p))
    a.key('BACK'); a.press('tolaunch'); a.pause(500); a.press('start'); a.pause(450); a.press('start') if not a.get('running') else None; ok = a.until(a.playing, 20000); ok2 = a.until(lambda: look(a)['size'] != (428, 240), 5000); ok3, p = shows(a, isown); t('QUIT TO TITLE out of a fight, and another start: 4:3 with its border', ok and ok2 and ok3, (ok, told(look(a)), p)); clean(a, 'wide with the other settings'); a.close()
def g_widefit():
    """WIDESCREEN on other screens: as many columns as there is room for, the border beside them where the screen is wider still, and none on a 4:3 screen or an upright one; with HIGH-RES 3D; off from the start"""
    DEV = (('konkr', True, 360, [0, 0, 960, 640], [53, 0, 853, 640], 'one screen of 960 x 640'), ('pocket-s', True, 428, [-4, 0, 2568, 1440], [320, 0, 1920, 1440], 'one screen of 2560 x 1440'), ('tablet', True, 320, [0, 0, 1024, 768], [0, 0, 1024, 768], 'a 4:3 screen'), ([(2340, 1080, 2.75)], True, 432, [198, 0, 1944, 1080], [450, 0, 1440, 1080], 'a phone on its side'),
           ([(2340, 1080, 2.75)], False, 432, [198, 0, 1944, 1080], [450, 0, 1440, 1080], 'a phone on its side with the touch pad'), ([(1080, 2340, 2.75)], True, 320, [0, 765, 1080, 810], [0, 765, 1080, 810], 'a phone upright'))
    for dev, pads, cols, wide, four, what in DEV:
        a = app(dev, pads=pads, card=CARD, home=home(slot1=(S1, 3, 3), slot2=(RND, 2, 2))); a.press('states'); slot(a, 2, 'load'); a.until(a.playing, 15000); ok, q = drawn(a, cols); free_ = wide[2] * wide[3] < (wide[2] + 2 * wide[0]) * (wide[3] + 2 * wide[1]); ok2, p = shows(a, isroom if free_ else isbare)
        t(what + ': a fight of %d columns%s' % (cols, ', the border where there is space left' if free_ else ''), ok and ok2 and p['pic'] == wide, (told(q), p)); here = a.menu.E('refresh(),S.wideHere'); t('  and the menu knows', here is (cols > 320), here)
        fight(a, 1); ok, q = drawn(a, 320); p = rim(a); ok2 = a.until(lambda: rim(a)['pic'] == four, 3000); t('  a room is 4:3', ok and ok2, (told(q), p)); clean(a, what); a.close()
    a = app(card=CARD, home=home(slot1=(S1, 3, 3), slot2=(RND, 2, 2)), prefs={'hires': True}); a.press('states'); slot(a, 2, 'load'); a.until(a.playing, 15000); ok, q = drawn(a, 428); p = rim(a); fight(a, 1); ok2 = a.until(lambda: look(a)['size'] == (640, 480) and look(a)['mid'] > 3, 9000); ok3, w = shows(a, isroom)
    t('with HIGH-RES 3D: a fight in the game\'s own dots, wide, and a room in twice as many, 4:3', ok and p['pic'] == [-3, 0, 1926, 1080] and ok2 and ok3 and w['pic'] == [240, 0, 1440, 1080], (told(q), p, told(look(a)), w)); clean(a, 'HIGH-RES 3D'); a.close()
    a = app(card=CARD, home=home(slot1=(S1, 3, 3), slot2=(RND, 2, 2)), prefs={'wide': False}); m = a.menu; ok, r = shows(a, isroom); a.press('states'); slot(a, 2, 'load'); a.until(a.playing, 15000); ok2, q = drawn(a, 320); p = rim(a); t('switched off and started again: fights in 4:3 with the border', ok and ok2 and isroom(p) and p['mark'] == r['mark'] and a.get('wideN') == 0 and m.E('refresh(),S.opts.wide') is False, (told(q), p)); t('and nothing of it in the trail', 'widescreen' not in a.trail()); clean(a, 'off'); a.close()


# ---------------------------------------------------------------- the subtitles (0.26)
# The words in these tests are made up. The app's own are looked up in its files as they're needed, and a check that fails tells the numbers of lines, no words.
def srt(h, film_, lines):
    """a file of lines for one film: (from, to, words), in seconds"""
    d = h + '/sdcard/Koudelka/subtitles'; os.makedirs(d, exist_ok=True); w = lambda s: '%02d:%02d:%02d,%03d' % (s // 3600, s // 60 % 60, s % 60, round(s % 1 * 1000))
    with open('%s/%s.srt' % (d, film_), 'w') as f: f.write(''.join('%d\n%s --> %s\n%s\n\n' % (i + 1, w(a), w(b), x) for i, (a, b, x) in enumerate(lines)))
def counting(n): return [(s, s + 1, 'second %d' % s) for s in range(n)]
MOVIE, SCENE = 0x800B6AE4, 0x800B1A48                            # the clocks: pictures from 1 on, 15 a second
def words(a): return a.get('subView.text')
def fits(a, clock=MOVIE, late=4):
    """the words on the screen are the ones for the second the film is at (it runs on between the looks, and the app looks 30 times a second)"""
    x = a.u(clock, 2); w = words(a); y = a.u(clock, 2); return w in {'second %d' % ((k - 1) // 15) for k in range(min(x, y) - late, max(x, y) + 1)}, (x, w, y)
def samples(a, n, every=70, **k):
    r = []
    for _ in range(n): r.append(fits(a, **k)); a.pause(every)
    return [x[1] for x in r if not x[0]], [x[1][0] for x in r]
def shipped(a, film_):
    """a film's lines as they are in the app: (from, to, words), in seconds"""
    sec = lambda x: sum(float(v.replace(',', '.')) * 60 ** i for i, v in enumerate(reversed(x.strip().split(':')))); r = []
    for b in re.split(r'\n\s*\n', open('%s/assets/subtitles/%s.srt' % (a.src, film_), encoding='utf-8-sig').read().strip()):
        l = b.split('\n'); i = next(i for i, x in enumerate(l) if '-->' in x); f, e = map(sec, l[i].split('-->')); r.append((f, e, '\n'.join(x.strip() for x in l[i + 1:])))
    return r
def says(a, lines, clock=MOVIE, late=4):
    """is the line on the screen the one for the moment the film is at? With the film's clock, and which line it is (0: none; -1: none of these)"""
    x = a.u(clock, 2); w = words(a); y = a.u(clock, 2); fit = set()
    for k in range(min(x, y) - late, max(x, y) + 1): on = [q for f, e, q in lines if f <= (k - 1) / 15 < e]; fit.add(on[-1] if on else None)
    return w in fit, x, 0 if w is None else next((i + 1 for i, l in enumerate(lines) if l[2] == w), -1)
def follow(a, lines, till, clock=MOVIE, late=4, ms=60000, every=90):
    """looks on until the film's clock is at `till`: what didn't fit, and the lines that came up"""
    bad, seen, end = [], [], time.time() + ms / 1000
    while time.time() < end:
        ok, x, n = says(a, lines, clock, late)
        if not ok: bad.append((x, n))
        if n and (not seen or seen[-1] != n): seen.append(n)
        if x >= till and x < 60000: break
        a.pause(every)
    return bad, seen
def g_subs():
    """the words go by the film's own clock: the opening and movie 19, paused, fast forward, REWIND, a loaded state; the switch; none outside a film, none from the last film's clock"""
    h = home(slot1=(S1, 3, 3), slot2=(STATES + '/end_won.state', 3, 3)); srt(h, 'SC00', counting(95)); srt(h, 'SC19', counting(106)); a = app(card=CARD, home=h); m = a.menu; note = lambda: m.E("()=>document.querySelector('.screen.on [data-key=subs]').dataset.note")
    a.press('settings', 'game'); t('SUBTITLES is on by itself, and its line counts the player\'s files', m.label('subs') == 'SUBTITLES: ON' and note().endswith('2 files of your own in the subtitles folder come first.') and 'subs' not in a.cmd('prefs', name='koudelka'), (m.label('subs'), note())); backs(a, 2)
    begin(a); said = set(); ok = a.until(lambda: (said.add(words(a)), film(a))[1], 20000, 20); t('START: no words before the opening movie', ok and said == {None}, said)
    ok = a.until(lambda: words(a), 6000, 20); bad, at_ = samples(a, 25); t('the opening runs, and its words with it', ok and not bad and at_[-1] - at_[0] > 15, (bad[:3], at_[0], at_[-1]))
    a.key('BACK'); a.pause(100); w, c = words(a), a.u(MOVIE, 2); a.pause(600); t('paused: the words stay, as the picture does', w and words(a) == w and a.u(MOVIE, 2) == c, (w, words(a), c, a.u(MOVIE, 2)))
    a.press('psettings', 'game', 'subs'); a.pause(150); t('switched off: gone at once', m.label('subs') == 'SUBTITLES: OFF' and words(a) is None and a.cmd('prefs', name='koudelka')['subs'] is False and note().startswith('Off'), (m.label('subs'), words(a), note())); backs(a, 3); a.pause(900); t('and they stay away', words(a) is None and film(a), words(a))
    a.key('BACK'); a.press('psettings', 'game', 'subs'); backs(a, 3); ok = a.until(lambda: words(a), 2000, 20); bad, _ = samples(a, 6); t('on again: back, at the right place', ok and not bad, (ok, bad[:3]))
    a.key('TAB'); x = a.u(MOVIE, 2); bad, at_ = samples(a, 15, late=12); a.key('TAB'); t('fast forward: they keep up', not bad and at_[-1] - x > 45, (bad[:3], x, at_[-1])); a.pause(300); bad, _ = samples(a, 6); t('and after it', not bad, bad[:3])
    x = a.u(MOVIE, 2); a.down('BUTTON_THUMBL'); a.pause(120); a.down('BUTTON_X'); a.pause(1500); a.up('BUTTON_X', 'BUTTON_THUMBL'); a.pause(200); y = a.u(MOVIE, 2); bad, _ = samples(a, 8); t('REWIND: the words go back with the movie', y < x - 10 and not bad, (x, y, bad[:3]))
    a.key('BACK'); a.press('states'); slot(a, 3, 'save', 700); c = a.u(MOVIE, 2); a.key('BACK'); a.key('BACK') if a.get('menuVisible') else None; a.pause(3000); x = a.u(MOVIE, 2); a.key('BACK'); a.press('states'); slot(a, 3, 'load', 0); a.until(a.playing, 5000, 20); said = [fits(a, late=6) for _ in range(20)]; t('a state from earlier in the movie: its words, and no others on the way', x - c > 30 and not [s for s in said if not s[0] and s[1][1] is not None] and said[-1][0] and abs(a.u(MOVIE, 2) - c) < 60, (c, x, [s[1] for s in said if not s[0]][:3]))
    a.key('BUTTON_START'); ok = a.until(lambda: not film(a), 9000, 30); a.pause(400); t('skipped: no words on the title', ok and words(a) is None, words(a))
    # movie 19: what its clock holds before it starts again is another film's
    fight(a, 2); a.poke(MOVIE, 700, 2); said = set(); c = []
    def first(): w = words(a); x = a.u(MOVIE, 2); said.add((w, x)) if w else None; c.append(x); return w
    ok = a.until(first, 15000, 10); t('movie 19: nothing from the number the last film left in the clock', ok and 700 in c and scene(a) == 3 and all(x < 60 for _, x in said), (sorted(said, key=str)[:4], c[:3], c[-1])); bad, _ = samples(a, 12); t('then its own words', not bad, bad[:3])
    a.cmd('life', to='pause'); a.pause(200); x = a.u(MOVIE, 2); a.cmd('life', to='resume'); a.pause(300); bad, at_ = samples(a, 10); t('the app away for a moment: they go on with the movie', not bad and at_[-1] > x + 8, (bad[:3], x, at_[-1]))
    a.key('BACK'); k = ink(a); a.press('psettings', 'picture', 'integer'); a.pause(200); n = ink(a); a.press('integer'); a.pause(200); z = ink(a); backs(a, 3); t('INTEGER SCALING while they are up: they move with the picture, and back', words(a) and n['pic'] != k['pic'] and n['rows'] == k['rows'] == 1 and abs(n['bottom'] - k['bottom']) < 1.5 and n['px'] < k['px'] and z == k, (k, n, z))
    fight(a, 1); a.pause(500); t('a room: none, though the film\'s number is left there', scene(a) == 1 and words(a) is None, (scene(a), words(a)))
    fight(a, 2); ok = a.until(lambda: words(a), 15000, 20); a.key('BACK'); w = words(a); a.press('tolaunch'); a.pause(300); t('QUIT TO TITLE in the middle of a line: gone', ok and w and words(a) is None and not a.get('running'), (ok, w, words(a))); clean(a, 'the subtitles'); a.close()
def g_subsown():
    """the app's own lines (0.27), with nothing in the folder: what the menu says of them, the disclaimer in the opening, all of a movie's"""
    h = home(slot2=(STATES + '/end_won.state', 3, 3)); a = app(card=CARD, home=h); m = a.menu; note = lambda: m.E("()=>document.querySelector('.screen.on [data-key=subs]').dataset.note"); one = lambda s_: ' '.join(s_.split())
    a.press('settings', 'game'); n = note(); t('nothing in the folder, which is there for the player\'s files: SUBTITLES is on, and its line says that they are fan-made', os.path.isdir(a.sd + '/subtitles') and not a.files('subtitles') and m.label('subs') == 'SUBTITLES: ON' and 'Fan-made, not official: they can have mistakes.' in n and 'of your own' not in n, (m.label('subs'), n)); backs(a, 1)
    a.press('system', 'lic'); a.pause(300); lic = one(m.E("document.querySelector('.lic').textContent")); about = one(open(a.src + '/assets/subtitles/ABOUT.txt', encoding='utf-8').read().split('\n\n')[1]); t('LICENCES has their disclaimer, word for word as beside the files, before the licences', about.startswith('The subtitles are fan-made') and 0 < lic.find(about) < lic.find('PCSX-ReARMed'), (lic.find(about), about[:60])); backs(a, 3)
    L = shipped(a, 'SC00'); w = L[0][2]; t('the opening has one line in the app, and that is the disclaimer', len(L) == 1 and 'Fan-made' in w and 'not official' in w and 'mistakes' in w, len(L)); begin(a); said = set(); ok = a.until(lambda: (said.add(words(a)), film(a) and 1 <= a.u(MOVIE, 2) < 100)[1], 20000, 20)
    bad, seen = follow(a, L, 15 * L[0][0] + 9); t('it comes up at its time, and nothing before it', ok and said == {None} and not bad and seen == [1], (ok, bad[:3], seen))
    import numpy as np; from PIL import Image
    paused(a, True); k = ink(a); f = a.home + '/foot.png'; a.cmd('frame', f=f); y = np.asarray(Image.open(f).convert('RGB')).astype(int); os.remove(f); c = a.u(MOVIE, 2); t('  two rows in the foot of the picture', words(a) == w and k['rows'] == 2 and k['edged'] and abs(k['left'] - k['right']) < 2.5 and k['top'] > 180, (c, k))
    t('  with nothing of the movie behind them', words(a) == w and y.shape[:2] == (240, 320) and y[180:].max() < 12, (c, y.shape, int(y[180:].max()))); paused(a, False); bad, seen = follow(a, L, 330, ms=40000); t('  away again at its time, and no more words after it', not bad and seen in ([], [1]) and words(a) is None, (bad[:3], seen))
    L = shipped(a, 'SC19'); quiet(a, 15 * L[0][0] - 60); bad, seen = follow(a, L, 15 * L[-1][1] + 20, ms=90000); t('movie 19: the app\'s own lines, every one in its time', not bad and seen == list(range(1, len(L) + 1)), (bad[:3], seen)); clean(a, 'the app\'s own lines'); a.close()
def quiet(a, till):
    """movie 19 from its start, fast forward up to there: where nobody speaks yet"""
    fight(a, 2); ok = a.until(lambda: film(a) and 1 <= a.u(MOVIE, 2) < 90, 15000, 15); a.key('TAB'); said = set(); a.until(lambda: (said.add(words(a)), a.u(MOVIE, 2) >= till)[1], 40000, 30); a.key('TAB'); a.pause(300); return ok and said == {None}
def g_subsmine():
    """a file of the player's comes before the app's own (0.27), for its film alone and from that film's next start on; one that is no subtitles doesn't count, and the trail says why"""
    h = home(slot2=(STATES + '/end_won.state', 3, 3)); srt(h, 'SC00', counting(30)); a = app(card=CARD, home=h); m = a.menu; L = shipped(a, 'SC19'); f = h + '/sdcard/Koudelka/subtitles/SC19.srt'; till = 15 * L[0][0] - 45; last = lambda: ([x for x in a.trail().split('\n') if 'subtitles: ' in x] or [''])[-1]
    begin(a); a.until(lambda: film(a) and words(a), 20000, 20); bad, _ = samples(a, 8); t('the opening goes by the player\'s file', not bad, bad[:3]); ok = quiet(a, till); a.until(lambda: words(a), 9000, 15); r = says(a, L); t('movie 19, which has none there, by the app\'s', ok and r[0] and r[2] == 1 and not last(), (ok, r, last()))
    srt(h, 'SC19', counting(30)); a.pause(300); r = says(a, L); fight(a, 2); ok = a.until(lambda: words(a), 20000, 15); bad, _ = samples(a, 8); t('a file of the player\'s put in while it runs: from its next start on', r[0] and ok and not bad, (r, ok, bad[:3]))
    for what, b, why in (('a file that is no subtitles', bytes((1 << 20) + 1), 'subtitles: SC19.srt: IOException'), ('one with no lines in it', b'made up, and without times\n', 'subtitles: SC19.srt: no lines in it')):
        open(f, 'wb').write(b); ok = quiet(a, till); a.until(lambda: words(a), 9000, 15); r = says(a, L); t(what + ': the app\'s own instead, and the trail says why without a path', ok and r[0] and r[2] == 1 and last().endswith(why) and '/' not in last().split('subtitles: ')[1], (ok, r, last()))
    a.key('BACK'); a.press('tolaunch'); a.pause(300); a.press('settings', 'game'); n = m.E("()=>document.querySelector('.screen.on [data-key=subs]').dataset.note"); t('SUBTITLES counts the files there, and still says what the app\'s are', n.endswith('2 files of your own in the subtitles folder come first.') and 'Fan-made, not official' in n, n); clean(a, 'the player\'s files'); a.close()
def ink(a):
    """the subtitles as the app draws them over the picture, by numbers in the game's own dots: how far from the picture's left, top, right and bottom edge, how many rows, how tall a row's letters are
    in the screen's dots, whether the white of them has dark all round it, and a mark of all that is outside the picture"""
    from PIL import Image
    import numpy as np
    f = a.home + '/ink.png'; p = a.cmd('pane', f=f); x = np.asarray(Image.open(f).convert('RGB')).astype(int); os.remove(f); X, Y, W, H = p['pic']; d = H / 240; on = (x[Y:Y + H, X:X + W] != (255, 0, 255)).any(2); white = (x[Y:Y + H, X:X + W].min(2) > 200)
    out = x.copy(); out[Y:Y + H, X:X + W] = 0; mark = hashlib.md5(out.astype('uint8').tobytes()).hexdigest()[:8]
    if not on.any(): return dict(pic=p['pic'], rows=0, mark=mark)
    r, c = np.where(on.any(1))[0], np.where(on.any(0))[0]; line = white.any(1).astype(int); k = np.where(np.diff(np.r_[0, line, 0]))[0].reshape(-1, 2); k = [z for z in k if z[1] - z[0] > 3]
    dark = x[Y:Y + H, X:X + W].max(2) < 40; bare = sum(int((np.roll(white, s, ax) & ~on).sum()) for ax in (0, 1) for s in (-1, 1))      # white dots with the game's picture right beside them
    q = lambda v: round(float(v) / d, 1); tall = max((int(z[1] - z[0]) for z in k), default=0); return dict(pic=p['pic'], left=q(c[0]), right=q(W - 1 - c[-1]), top=q(r[0]), bottom=q(H - 1 - r[-1]), rows=len(k), px=tall, edged=bare == 0 and int(dark.sum()) > .3 * int(white.sum()), mark=mark)
def inked(a, rows):
    """what is drawn as soon as it has so many rows: a change of the words comes up with the next frame, not at once"""
    k = []; a.until(lambda: k.append(ink(a)) or k[-1]['rows'] == rows, 2500, 40); return k[-1]
def paused(a, on):
    """the pause menu up, or away, by Back: on one screen Link's panel can be out, and then the first one shuts that"""
    for _ in range(4):
        if bool(a.get('menuVisible')) == on: return True
        a.key('BACK'); a.until(lambda: bool(a.get('menuVisible')) == on, 700, 20)
    return False
def g_subsfit():
    """where the words are drawn: in the foot of the game's picture on every kind of screen, in the middle, never outside it, large enough to read"""
    LONG, SHORT = 'These are words made up for a test, and there are so many of them that one row will not do.', 'Only a few.'
    DEV = (('duo', True, {}, 'the Pocket Duo'), ('konkr', True, {}, 'the Konkr'), ('pocket-s', True, {}, 'the Pocket S'), ('tablet', False, {}, 'a 4:3 screen with the touch pad'), ('duo', True, {'swapScreens': True}, 'the game on the second screen'), ('duo', True, {'integer': True, 'bezel': 'window'}, 'INTEGER SCALING in the gold frame'),
           ([(2340, 1080, 2.75)], False, {}, 'a phone on its side with the touch pad'), ([(1080, 2340, 2.75)], False, {}, 'a phone upright'), ([(720, 1280, 3)], False, {}, 'a small phone upright'))
    for dev, pads, prefs, what in DEV[int(sys.argv[2]) if len(sys.argv) > 2 else 0::int(sys.argv[3]) if len(sys.argv) > 3 else 1]:
        h = home(slot2=(STATES + '/end_won.state', 3, 3)); srt(h, 'SC19', [(0.5, 4.5, LONG), (5, 9, SHORT), (9.5, 14, '- One says this.\n- And one that.')]); a = app(dev, pads=pads, card=CARD, home=h, prefs=prefs); a.press('states'); slot(a, 2, 'load'); a.until(a.playing, 15000)
        a.until(lambda: film(a) and a.u(MOVIE, 2) in range(1, 7), 15000, 10); none = ink(a); got = {}
        for name, w in (('long', LONG), ('short', SHORT), ('two', '- One says this.\n- And one that.')):
            a.until(lambda: words(a) == w, 12000, 10); live = inked(a, 1) if name == 'short' else None if name == 'long' else live; paused(a, True); k = ink(a); got[name] = k if words(a) == w else None; paused(a, False)      # paused, so that they stay for as long as the look takes
        a.until(lambda: words(a) is None, 9000, 10); over = inked(a, 0); t(what + ': words are drawn as they come in play, with no menu to have them drawn, and go again', live == got['short'] and over['rows'] == 0, (live, over))
        big = h and max(13 * none['pic'][3] / 240, 13 * (a.cmd('webs')[0]['density'] if isinstance(dev, str) else dev[0][2])); L, S, T = (got[x] or {} for x in ('long', 'short', 'two'))
        t(what + ': nothing before the first words', none['rows'] == 0, none); few = big < 13.5 * none['pic'][3] / 240; t('  long words: two rows or three, in the middle, off every edge', L.get('rows') in ((2, 3) if few else (3, 4)) and min(L['left'], L['right']) >= 5 and abs(L['left'] - L['right']) < 2.5 and 4 <= L['bottom'] <= 12 and L['top'] > (180 if few else 140), L)
        t('  few words: one row at the same foot', S.get('rows') == 1 and abs(S['bottom'] - L.get('bottom', -9)) < 4 and abs(S['left'] - S['right']) < 2 and S['top'] > L['top'] + 10, S); t('  two who speak: two rows', T.get('rows') == 2 and T['top'] > (200 if few else 180), T)
        t('  letters of 13 lines, or 13 dp where that is more, white with a dark edge all round', S.get('px') and .88 * big < S['px'] < 1.05 * big and L['edged'] and S['edged'] and T['edged'], (S.get('px'), round(big, 1), L.get('edged'), S.get('edged'), T.get('edged'))); t('  and nothing beside the picture is touched', len({k['mark'] for k in (none, L, S, T) if k}) == 1, (none, got)); clean(a, what); a.close()
def scene20(h):
    """the app with story scene 20 about to load: Disc 4's state before the bell tower's door, whose movie is turned into that scene"""
    a = app(card=CARD, home=h); a.press('states'); slot(a, 2, 'load'); a.until(a.playing, 15000); a.pause(300)
    a.poke(0x80016000 + 4 * 94, 0x80070A44); n = a.u(A); end = time.time() + 60           # the scripts' routine 95, a movie, leads to 97's code, a story scene
    while a.u(n + 0x3AC) != 4 and time.time() < end: a.key('BUTTON_A', 60, 110)
    a.poke(n + 0x334, 20); a.poke(SCENE, 900, 2); return a
def g_subsscene():
    """a story scene: scene 20 on Disc 4, asked for in place of the movie that the bell tower's door would show, has its own clock and its own file"""
    h = home(slot2=(STATES + '/before_dark_end.state', 3, 3)); srt(h, 'SC20_0', counting(200)); srt(h, 'SC17', [(0, 99, 'the wrong film')]); srt(h, 'SC20', [(0, 99, 'the wrong film')]); a = scene20(h); said = []; ok = a.until(lambda: scene(a) == 4 and load(a) == 2, 20000, 20); ok2 = a.until(lambda: (said.append((words(a), a.u(SCENE, 2))), words(a))[1], 15000, 15)
    t('the scene comes, and no words before its clock has started again', ok and ok2 and 900 in [c for _, c in said] and all(c < 60 for w, c in said if w), (ok, said[:2], said[-1:])); bad, at_ = samples(a, 25, clock=SCENE); t('its words go by its own clock', not bad and at_[-1] - at_[0] > 15, (bad[:3], at_[0], at_[-1]))
    a.key('BACK'); a.pause(100); w = words(a); a.pause(400); t('paused: they stay', w and words(a) == w, (w, words(a))); a.key('BACK'); a.key('TAB'); bad, at_ = samples(a, 12, clock=SCENE, late=12); a.key('TAB'); t('fast forward', not bad, bad[:3]); clean(a, 'a story scene'); a.close()
def g_subsscene2():
    """the same story scene with nothing in the folder: the app's own lines, and not the movie's of the same number"""
    a = scene20(home(slot2=(STATES + '/before_dark_end.state', 3, 3))); L = shipped(a, 'SC20_0'); ok = a.until(lambda: words(a), 20000, 15); bad, seen = follow(a, L, 15 * L[5][1] + 5, clock=SCENE, ms=45000)
    t('story scene 20 with the app\'s own lines, each in its time', ok and not bad and seen[-5:] == [2, 3, 4, 5, 6], (ok, bad[:3], seen)); clean(a, 'a story scene out of the app'); a.close()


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
    h = home(slot1=(S1, 3, 3)); a = app(home=h); m = a.menu; os.makedirs(h + '/picked')
    for n in (1071, 24643): gme(h + '/picked/card%d.gme' % n, n)
    def pick(name): a.press('imp'); q = a.cmd('question'); a.cmd('result', code=q['code'], uri='content://test/' + name); return q
    a.press('settings', 'card'); t('no card yet', 'NO CARD YET' in m.line() and m.off('expc'), m.line())
    q = pick('card24643.gme'); t('IMPORT SAVE opens Android\'s own picker, for one file', q['action'] == 'android.intent.action.OPEN_DOCUMENT' and q['code'] == 18 and 'android.intent.extra.ALLOW_MULTIPLE' not in q['extras'], q); a.pause(700); t('the European card is refused with the reason', a.menu.cur() == 's-card' and 'impno' not in m.keys() and any('urope' in x or 'USA' in x for x in a.toasts(False)), (m.keys(), a.toasts()))
    q = pick('card1071.gme'); t('the picker opens where the last card was', q['extras']['android.provider.extra.INITIAL_URI'] == 'content://test/card24643.gme', q); ok = a.until(lambda: 'impno' in (m.keys() or []), 5000); t('the USA one asks REPLACE SAVE AND STATES?, NO first', ok and m.focus() == 'impno' and 'REPLACE SAVE AND STATES?' in m.line(), (m.keys(), m.focus(), m.line()))
    a.press('impno'); a.pause(300); t('NO: nothing is touched', a.files('saves') in ([], ['Koudelka.srm']) and 'Koudelka.slot1.state' in a.files('states') and m.focus() == 'imp', (a.files('saves'), a.files('states')))
    pick('card1071.gme'); a.until(lambda: 'impyes' in (m.keys() or []), 5000); a.pause(450); a.press('impyes'); ok = a.until(lambda: not a.get('importing') and 'Koudelka.srm' in a.files('saves'), 9000); a.pause(400)
    raw = open(a.sd + '/saves/Koudelka.srm', 'rb').read() if ok else b''; t('YES: the card is in, whole', raw == open(CARD, 'rb').read(), (ok, len(raw))); m.E('document.activeElement.blur()'); a.pause(100); t('two saves on it, by their titles', '2 OF 15 BLOCKS' in m.line() and 'SAVE 1, 18:45:12, TEMPORARY' in m.line() and 'SAVE 2, 18:17:25' in m.line(), m.line())
    b = [os.path.join(p, f) for p, _, fs in os.walk(a.home + '/files/save-backups') for f in fs]; t('the save state was set aside, not lost', 'Koudelka.slot1.state' not in a.files('states') and any('slot1.state' in x and open(x, 'rb').read() == open(S1, 'rb').read() for x in b), (a.files('states'), b))
    a.press('expc'); a.pause(500); q = a.cmd('question'); a.cmd('result', code=a.cmd('question')['code'] if q and 'code' in q else 0, ok=True, uri='content://test/out.srm'); a.pause(700); e = a.home + '/picked/out.srm'; t('EXPORT SAVE writes the same card where it was asked to', os.path.exists(e) and open(e, 'rb').read() == raw, (q, os.path.exists(e), a.toasts(False)))
    a.press('fmt'); a.pause(450); a.press('fmt'); a.pause(700); now = open(a.sd + '/saves/Koudelka.srm', 'rb').read(); b2 = [os.path.join(p, f) for p, _, fs in os.walk(a.sd + '/saves/backup') for f in fs]; t('FORMAT asks, then an empty card; the old one is in backup', now[:2] == b'MC' and now != raw and '0 OF 15' in m.line() and any(open(x, 'rb').read() == raw for x in b2 if os.path.getsize(x) == 131072), (m.line(), b2))
    open(h + '/picked/notes.txt', 'w').write('no card'); pick('notes.txt'); a.pause(500); t('a file that is no memory card: said, nothing asked', a.toasts() and 'impno' not in m.keys(), m.keys())
    clean(a, 'the card'); a.close()
    a = app(home=home(), noFileBox=True); m = a.menu; gme(a.sd + '/card1071.gme', 1071); a.press('settings', 'card', 'imp'); a.pause(300); a.press('f%d' % m.E("fileItems.findIndex(e=>e.name==='Koudelka')")); a.pause(200); names = m.E('fileItems.map(e=>e.name)')
    t('a device with no picker: the app\'s own list, card files only', m.cur() == 's-files' and [n for n in names if '.' in n] == ['card1071.gme'], names); a.press('f%d' % names.index('card1071.gme')); t('and it works from there', a.until(lambda: 'impno' in (m.keys() or []), 5000), m.keys()); clean(a, 'the own list'); a.close()
def gme(to, n): open(to, 'wb').write(b'123-456-STD'.ljust(3904, b'\0') + open(WORK + '/saves/koudelka.%d.mcd' % n, 'rb').read())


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
    t('ALLOW FILE ACCESS is first', m.keys()[0] == 'allow' and not a.get('running'), m.keys()); ok, r = shows(a, isroom); t('the border needs no storage', ok, r); a.cmd('permit', yes=False); a.pause(300); t('refused: the row is still there', m.keys()[0] == 'allow', m.keys())
    a.cmd('question', clear=True); a.press('allow'); q = a.cmd('question'); t('pressed: asked again, and no settings page', q is not None and not [x for x in a.past(False) if 'opens' in x], (q, a.past(False)))
    a.cmd('permit', yes=True); ok = a.until(lambda: 'ALL FOUR DISCS READY' in m.line(), 9000); a.pause(200); t('allowed: the four discs are found', ok and m.keys()[0] == 'start' and not m.off('start'), (m.keys(), m.line())); ok, p = shows(a, isroom); t('and the border is the same', ok and p['mark'] == r['mark'], p); t('START GAME', begin(a)); clean(a, 'storage'); a.close()
    a = app(card=CARD, storage=False, neverAsk=True); m = a.menu; t('refused for good: nothing opens by itself', m.keys()[0] == 'allow' and not a.past(False), (m.keys(), a.past(False))); a.press('allow'); a.pause(300); p, w = a.past(), a.toasts()
    t('ALLOW FILE ACCESS opens the app\'s page in Android\'s settings and says why', any('APPLICATION_DETAILS_SETTINGS package:com.jack.koudelka' in x for x in p) and any('Permissions' in x for x in w), (p, w))
    a.cmd('life', to='pause'); a.cmd('storage', yes=True); a.cmd('life', to='resume'); ok = a.until(lambda: 'ALL FOUR DISCS READY' in m.line(), 9000); a.pause(200); t('allowed there: the discs are found on coming back', ok and m.keys()[0] == 'start' and not m.off('start'), (m.keys(), m.line())); t('START GAME there too', begin(a)); clean(a, 'refused for good'); a.close()


def g_crash():
    """the app dying in play: the next start's box, the report beside the disc, the launcher's line, the keys after OK; nothing more after that"""
    a = app(card=CARD, home=home(slot1=(S1, 3, 3))); h, sd = a.home, a.sd; a.press('states'); slot(a, 1, 'load'); a.until(a.playing, 15000); a.pause(500); a.p.kill(); a.p.wait(); a.close()
    a = app(home=h, prefs=None); m = a.menu; b = a.until(lambda: a.cmd('box'), 6000); t('the next start says so', b and 'closed unexpectedly' in b['title'] and 'next to your disc' in b['text'], b)
    r = [x for x in os.listdir(sd) if re.fullmatch(r'Koudelka Dual crash \d{4}-\d\d-\d\d \d\d-\d\d-\d\d\.txt', x)]; x = open(sd + '/' + r[0]).read() if r else ''; t('one report beside the disc, a copy in reports', len(r) == 1 and a.files('reports') == r, (r, a.files('reports')))
    t('what it was doing, the device, the settings and the disc are in it', all(w in x for w in ('game running: Disc 4', 'display 0', 'showAtStart' if 'showAtStart' in x else 'defaults', 'SLUS01102')), x[:600]); t('nobody\'s folders are', os.path.expanduser('~') not in x and 'sdcard' not in x and 'emulated' not in x, [l for l in x.split('\n') if os.path.expanduser('~') in l or 'sdcard' in l or 'emulated' in l][:4])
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
    mag = lambda: [[x.replace('\u00a0', ' ').strip() for x in c] for c in l.E("()=>[...document.querySelectorAll('#main .training')].map(c=>[...c.querySelectorAll('.mag .skc')].map(e=>e.querySelector('[data-t]').dataset.t))")]; short = l.E('spellNames.map(spellAbbr)'); own = a.u(g + 0x1F9, 2)
    a.poke(g + 0x1F9, 0x7E, 2); t('SKILLS early in the game: the nine spells everybody starts with', a.until(lambda: mag() == [short[:9]] * 3, 2000) and own == 0, (own, mag())); a.poke(g + 0x1F9, own, 2); t('and all 15 once they are learned', a.until(lambda: mag() == [short] * 3, 2000), mag())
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


def g_story():
    """the story guide all the way through: the flags as the rooms' own scripts set them, in the order they do (tests/guide/play_test.js), written into the running game one thing after another; NEXT, its hint, STILL OPEN and the count have to go along"""
    p = subprocess.Popen(['node', ROOT + '/tests/guide/play_test.js'], env=dict(os.environ, TRAIL='only'), stdout=subprocess.PIPE, text=True); a = app(card=CARD, home=home(slot1=(S2, 2, 2))); a.press('states'); slot(a, 1, 'load'); a.until(a.playing, 15000); free(a); a.until(lambda: linked(a), 9000); l = a.link; walks(a)
    out_ = p.communicate()[0]; do = [(int(m[1]), int(m[2]), int(m[3]), m[4], [(x[0] == '+', int(x[1:])) for x in re.findall(r'[+-]\d+', m[5])]) for m in re.finditer(r'^(\d+)  (\d+)/(\d+) (\w+): (.*)$', out_, re.M)]
    n = l.E('KDGuide.STEPS.length'); t('the scripts play the story to its last fight', p.returncode == 0 and len(do) > 70 and do[-1][0] == n - 1, (p.returncode, len(do), out_[-300:]))
    at_, rm, here, sc = a.u(G) + 0x124, a.u(a.u(A) + 0x328) + 0x14C, room(a), scene(a); was, fl = a.ram(at_, 128), bytearray(128); on = lambda f: fl[f >> 3] >> (f & 7) & 1; tab = lambda n: a.on('#bot .btn:nth-child(%d)' % n, 400)
    names, ex = l.E('KDGuide.NAMES'), l.E('Object.fromEntries(Object.entries(kitMap().rooms).map(([k,r])=>[k,(r.exits||[]).map(e=>[e.zone,e.to])]))'); seen = l.E('Object.fromEntries(Object.entries(kitMap().rooms).map(([k,r])=>[k,r.seen]))'); aside = l.E('KDGuide.ASIDE.map(x=>[x[0],x[3],x[5]||0])')
    CARDQ = "()=>{const q=(s,e)=>[...e.querySelectorAll(s)],w=e=>q('[data-t]',e).map(x=>x.dataset.t.replace(/\\u00a0/g,' ').trim()),c=document.querySelector('#main .nextcard')||document.querySelector('#main .next');return c?{say:c.getAttribute('aria-label'),w:w(c),open:q('.oprow',document).map(e=>[+/i:(\\d+)/.exec(e.getAttribute('onclick'))[1],e.className.includes('notnow'),w(e).pop()]),head:document.querySelector('.openlist')?w(document.querySelector('.openlist'))[1]:''}:{}}"
    say = lambda place: 'NEXT, %s. TAP FOR A HINT' % place; count = lambda c: next((x for x in c.get('w', ()) if re.match(r'\d+/%d$' % n, x)), ''); bad, bado, badh, badc, hints, rows_, last = [], [], [], [], 0, 0, 0
    def want(k):
        """the places NEXT may name at that thing: its room, or the room behind the door it's done at; what's done on the way there goes by the step's next thing"""
        s, r, z, why, _ = do[next((j for j in range(k, len(do)) if do[j][0] == do[k][0] and do[j][3] == 'do'), k)]; return [names[r]] + [names[x] for q, to in ex[str(r)] if q == z for x in to]
    for turn in (4, 3):                 # the STORY tab for everything, then the strip under the map at each step's start
        tab(turn); fl[:] = bytes(128)
        for k, (s, r, z, why, sets) in enumerate(do):
            f = seen[str(r)]; fl[f >> 3] |= 1 << (f & 7)          # the game does that as the party comes in
            if turn == 4 or s != last:
                a.poke(at_, bytes(fl)); a.poke(rm, r); w = want(k); c = {}
                def told():
                    c.clear(); c.update(l.E(CARDQ)); return c.get('say') in [say(x) for x in w] and count(c) == '%d/%d' % (s - 1, n) and (why != 'do' or c['say'] != say(names[r]) or 'IN THIS ROOM' in c['w'])
                if not a.until(told, 3000, 40): bad.append((turn, s, r, w, c.get('say'), c.get('w')))
                if turn == 4:
                    o = c.get('open', []); rows_ += len(o); i = [q[0] for q in o if not q[1]], [q[0] for q in o if q[1]]
                    if [q[1] for q in o] != sorted(q[1] for q in o) or list(i[0]) != sorted(i[0]) or list(i[1]) != sorted(i[1]) or any(on(aside[q][0]) or aside[q][1] and not on(aside[q][1]) or aside[q][2] and on(aside[q][2]) for q, *_ in o) or any((q[2] == 'NOT NOW') != q[1] for q in o) or c.get('head') != str(len(o)): bado.append((s, r, o, c.get('head')))
                    if s != last:
                        a.on('#main .nextcard', 60); a.until(lambda: l.E("document.getElementById('pop').className.includes('show')"), 1500, 30); h = said(l, '#pop'); hints += 1
                        if len(' '.join(h)) < 60 or re.search(r'[{}]|undefined|NaN', ' '.join(h)) or h[0] != 'NEXT' or 'THE WAY' not in ' '.join(h): badh.append((s, h[:12]))
                        l.E('closePop();0'); a.until(lambda: not l.E("document.getElementById('pop').className.includes('show')"), 1500, 30)
            last = s
            for up, f in sets: fl[f >> 3] = fl[f >> 3] | 1 << (f & 7) if up else fl[f >> 3] & ~(1 << (f & 7))
        a.poke(at_, bytes(fl)); a.until(lambda: l.E(CARDQ).get('say') == say(names[92]), 3000, 40); c = l.E(CARDQ)
        if c.get('say') != say(names[92]) or count(c) != '%d/%d' % (n - 1, n): bad.append((turn, 'the end', c))
        last = 0
    t('NEXT names the right place at each of %d things, with the count, in the STORY tab and under the map' % len(do), not bad, bad[:4]); t('all %d hints open, their items by name' % hints, hints == n - 1 and not badh, badh[:3])
    t('STILL OPEN (%d lines on the way): only what can be done and isn\'t, in the order it opens up, what has to wait last' % rows_, rows_ > 100 and not bado, bado[:3])
    a.poke(at_, was); a.poke(rm, here); tab(4); a.pause(600); c = l.E(CARDQ); t('its own flags back: this save\'s own place again, the game none the worse', room(a) == here and scene(a) == sc and walks(a) > 30 and a.playing(), (room(a), scene(a), c.get('say'))); print('  this save: %s %s' % (c.get('say'), c.get('w'))); clean(a, 'the story'); a.close()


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
def calm(a):
    """not in the moments before the last of the disc's pictures is made (once, some 20 s after a first start): the game's logo comes up with it and the launcher's rows move down by one, so a tap just then lands on the row beside"""
    a.until(lambda: not a.menu.E("typeof kit=='object'&&kit.busy&&kit.of&&kit.n>kit.of-60"), 30000, 60)
def rows(a, *path):
    """a page's rows and what they say, there and back"""
    calm(a)
    for k in path: a.press(k); a.pause(120)
    r = {k: a.menu.label(k) for k in a.menu.keys()}
    for _ in path: a.key('BACK', wait=120)
    return r
def g_old():
    """an update over each older version there is (old.sh): its own real app makes the settings, the bindings, a state, the card and the place it was left; the new one starts on them"""
    if not olds(): print('SKIP no older version here: tests/app/old.sh makes them'); return
    for v, src, rig in olds():
        n = v + ': '; now = ver(v) >= [0, 14]; H = home(); edge = ('window', 'off', 'Mine.png')[ver(v)[1] % 3]; own = ver(v) >= [0, 24]; goes = edge == 'window' and not own      # what its BORDER is left on: GAME WINDOW (until 0.23 the default, which goes; from 0.24 the player's choice, which stays), OFF, or a PNG of the player's
        if edge == 'Mine.png': png(H + '/sdcard/Koudelka/bezels/Mine.png')
        a = app(card=CARD, home=H, rig=rig, src=src, kit=False); m = a.menu; h = a.home; a.press('settings')
        a.press(*(('picture', 'swap', 'layout') if now else ('swap', 'link', 'picture')))          # 0.14 has its settings in the pages of today
        for k in ('hires', 'smooth', 'integer', *('bezel',) * (1 + (edge == 'window') if not own else 2 - (edge == 'window'))): a.press(k)
        a.key('BACK', wait=150); a.press('controls'); [a.press(k) for k in ('pad', 'sdp', 'spn', 'touch', 'stick', 'op')]; a.key('BACK', wait=150); a.press('buttons'); a.press('bind0'); a.pause(150); a.key('BUTTON_X'); a.pause(150); a.press('hot2'); a.pause(150); a.key('BUTTON_THUMBL'); a.pause(150)
        ob = rows(a) ; a.key('BACK', wait=150); a.press('system'); a.press(*(('scene',) if now else ('mute', 'scene'))); a.key('BACK', wait=150)
        if now: a.press('game', 'mute'); a.key('BACK', wait=150)
        a.key('BACK', wait=150); op, oc = rows(a, 'settings', 'picture'), rows(a, 'settings', 'controls')
        calm(a); a.press('start'); ok = a.until(a.playing, 20000); a.pause(2500); a.key('BACK', wait=300); a.press('states'); a.press('ss1'); a.pause(700); f = a.files('states'); a.key('BACK', wait=150); a.key('BACK', wait=150); a.pause(500); a.cmd('life', to='pause'); a.pause(500); old = a.cmd('prefs', name='koudelka'); fr = a.u(0x800A4540); a.cmd('life', to='destroy'); a.pause(200); a.p.kill(); a.p.wait(); a.close()
        t(n + 'its app played, saved slot 1 and kept its place', ok and 'Koudelka.slot1.state' in f and os.path.isfile(h + '/sdcard/Koudelka/states/Koudelka.resume.state'), (ok, f))
        a = app(home=h, prefs=None); m = a.menu; a.pause(1500); new = a.cmd('prefs', name='koudelka'); t(n + 'the new one starts: CONTINUE first, no crash box', m.keys()[0] == 'cont' and a.cmd('box') is None, (m.keys(), a.cmd('box')))
        d = {k: (x, new.get(k)) for k, x in old.items() if new.get(k) != x and k != 'defaults' and not (goes and (k, x) == ('bezel', 'window'))}; t(n + 'every setting as it was', not d, d)
        t(n + 'BORDER left on %s: %s' % (edge, 'the room now' if goes else 'it stays'), old.get('bezel') == edge and new.get('bezel') == (None if goes else edge) and new['defaults'] == 24 and m.E('S.bezel') == ('room' if goes else edge), (old.get('bezel'), new.get('bezel'), m.E('S.bezel'))); p, c, g, b = rows(a, 'settings', 'picture'), rows(a, 'settings', 'controls'), rows(a, 'settings', 'game'), rows(a, 'settings', 'buttons'); y = rows(a, 'settings', 'system')
        same_ = {k: (o[k], w.get(k)) for o, w, ks in ((op, p, ('hires', 'smooth', 'integer')), (oc, c, ('pad', 'sdp', 'spn', 'touch', 'stick', 'op'))) for k in ks if o[k].split(': ')[-1] != (w.get(k) or '').split(': ')[-1]}; t(n + 'WIDESCREEN is on', p.get('wide') == 'WIDESCREEN: ON' and 'wide' not in new, p.get('wide')); t(n + 'and its pages say the same', not same_ and 'SINGLE' in p['layout'] and g['mute'] == 'SOUND: OFF' and 'TITLE' in y['scene'], (same_, p, g['mute'], y['scene']))
        t(n + 'the bindings too', b['bind0'].split(': ')[-1] == ob['bind0'].split(': ')[-1] != 'NONE' and (ob['hot2'], b['hot2']) == (('FAST FORWARD: L3 / TAB',) * 2 if now else ('FAST FORWARD: THUMBL', 'FAST FORWARD: L3')), (ob['bind0'], b['bind0'], ob['hot2'], b['hot2']))
        calm(a); a.press('cont'); ok = a.until(a.playing, 15000); a.pause(300); f2 = a.u(0x800A4540); t(n + 'CONTINUE: on from where it was', ok and 0 <= f2 - fr < 600, (fr, f2)); a.down('BUTTON_X'); a.pause(60); s = sent(a); a.up('BUTTON_X'); t(n + 'the button bound there is CROSS here', s == CROSS, s)
        a.key('BUTTON_THUMBL'); a.pause(150); ff = a.get('emu.fastForward'); a.key('BUTTON_THUMBL'); t(n + 'its hotkey: FAST FORWARD', ff and not a.get('emu.fastForward'), ff); a.key('BACK'); a.press('states'); a.pause(200); w = ' '.join(said(m, '#s-states')); x = pics(m, '#s-states')
        t(n + 'slot 1 is there with its picture', 'SLOT 1 TODAY' in w and any(q > 0 for _, q in x), (w, x)); slot(a, 1, 'load'); t(n + 'and loads', a.until(a.playing, 15000) and a.until(lambda: 0 <= a.u(0x800A4540) - fr + 900 < 1500, 4000), (a.u(0x800A4540), fr)); clean(a, v); a.close()


def g_oldkit():
    """the disc's pictures as 0.9's own app made them, or another's (oldkit 0.23): the new one keeps them and adds only what's new"""
    o = [x for x in olds() if x[0] == '0.9' or sys.argv[2:]]
    if not o: print('SKIP 0.9 is not here: tests/app/old.sh makes it'); return
    v, src, rig = o[0]; a = App(card=CARD, home=home(), rig=rig, src=src, kit=False, prefs={}); h = a.home; K = h + '/files/gen/kit'; man = lambda: json.load(open(K + '/manifest.json')) if os.path.isfile(K + '/manifest.json') else {}
    cnt = lambda: sum(len(f) for _, _, f in os.walk(K))
    def made(a):
        n, since = -1, time.time()                                                                       # as long as pictures keep coming, however slowly
        while time.time() - since < 30 and not (man().get('version') or man().get('v')):
            if cnt() != n: n, since = cnt(), time.time()
            a.pause(500)
        return man().get('version') or man().get('v')
    ok = made(a)
    if not ok:                                                                                          # WSL can fail a read from the Windows drive for want of memory in one piece, and the pictures stop at that: once more
        print('NOTE %s stopped at %d pictures: started once more' % (v, cnt())); a.p.kill(); a.p.wait(); a.close(); a = App(home=h, rig=rig, src=src, kit=False, prefs=None); ok = made(a)
    x = man(); n = cnt(); t(v + ' made its pictures', ok and n > 700, (n, {k: q for k, q in x.items() if not isinstance(q, (dict, list))}))
    st = {f: os.stat(os.path.join(d, f)).st_mtime_ns for d, _, fs in os.walk(K) for f in fs if 'face' in d or 'desc' in d}; a.p.kill(); a.p.wait(); a.close(); t1 = time.time()
    a = App(home=h, prefs=None); up, p = shows(a, isroom); ok = a.until(lambda: os.path.isfile(K + '/border.png') and os.path.isfile(K + '/foes.json') and man() != x and not a.menu.E('kit.busy'), 60000, 500); y = man()
    t('the new one adds the border\'s room%s, in %.0f s' % ('' if x.get('v') == 7 else ' and what lives where', time.time() - t1), ok and y['v'] == 8 and cnt() == n + (1 if x.get('v') == 7 else 2), (ok, cnt(), n, {k: q for k, q in y.items() if not isinstance(q, (dict, list))})); t('the border is the room from the start', up and p['pic'] == [240, 0, 1440, 1080], p)
    s2 = {f: os.stat(os.path.join(d, f)).st_mtime_ns for d, _, fs in os.walk(K) for f in fs if 'face' in d or 'desc' in d}; t('and keeps the rest as they were', st and all(s2.get(k) == q for k, q in st.items()), len([k for k, q in st.items() if s2.get(k) != q])); clean(a, v + '\'s pictures'); a.close()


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
