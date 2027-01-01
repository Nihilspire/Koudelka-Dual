#!/usr/bin/env python3
"""Every page and every row of the menu (0.14's tree, Dual Playbook 05), with menu_mock.py's stand-in app: which rows a page has and in what
order, what each reads, what a press sends to the app and what the row reads then; the rows that come and go; the buttons that ask first
(SURE?, 350 ms, 5 s, BACK, another button); BACK onto the row a page was opened from; START on a controller; the signed cards and the
playtest codes. Two parts, for running side by side: python3 menu_pages_test.py [a | b]   (a: launcher, pause, PICTURE, GAMEPLAY, LINK
PANEL; b: CONTROLS, CONTROLLER BUTTONS, MEMORY CARD, SYSTEM, LICENCES, SIGNED CARDS, PLAYTEST CODES, MODS)."""
import json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from menu_mock import *
from playwright.sync_api import sync_playwright
check, errs = Checks(), []
NOW = time.time() * 1000


def asks(m, name, key, call, line):
    """a button that asks: one press asks, a second inside 350 ms isn't an answer, another button or BACK or 5 s takes it away, a second press does it"""
    was = m.label(key); c = m.press(key, 60)
    ok = check(name + ': the first press asks (SURE?, red, the line says what the next does)', m.label(key) == 'SURE?' and m.warn(key) and line in m.line() and not c, (m.label(key), m.line(), c))
    c = m.press(key, 20); check(name + ': a double tap isn\'t an answer', not c and m.label(key) == 'SURE?', (c, m.label(key)))
    at = m.cur(); m.E('back()'); m.wait(60); check(name + ': BACK takes the question away and stays', m.label(key) == was and m.cur() == at, (m.label(key), m.cur()))
    m.press(key, 400); c = m.press(key, 150); check(name + ': the second press does it', call in c, c)
    return ok


def part_a(b):
    m = Menu(b, state(), errs=errs)
    # ---- the launcher in each state
    check('launcher, four discs: START GAME, SAVE STATES (dim, no slot saved), CHANGE DISCS, SETTINGS, EXIT', m.labels() == ['START GAME', 'SAVE STATES', 'CHANGE DISCS', 'SETTINGS', 'EXIT'] and m.off('states'), m.labels())
    check('launcher: ALL FOUR DISCS READY', 'ALL FOUR DISCS READY' in m.line(), m.line())
    check('START GAME starts at once with nothing to continue', m.press('start') == [['start']])
    check('EXIT', m.press('exit') == [['exitApp']])
    m.set("__S.resume={disc:2,t:%d}" % (NOW - 60e3))
    check('launcher with a place to pick up: CONTINUE first, and where it was', m.labels()[:2] == ['CONTINUE', 'START GAME'] and 'LEFT OFF ON DISC 3, TODAY' in m.line() or 'YESTERDAY' in m.line(), (m.labels(), m.line()))
    check('CONTINUE', m.press('cont') == [['continueGame']])
    asks(m, 'START GAME over a place to continue', 'start', ['start'], 'WHERE YOU LEFT OFF IS KEPT')
    m.press('start', 60); m.press('settings', 120)
    check('another button takes the question away', m.cur() == 's-settings' and m.E('armed') == '', (m.cur(), m.E('armed')))
    m.E('back()'); m.wait(60); m.press('start', 5300); check('and so do 5 s', m.label('start') == 'START GAME', m.label('start'))
    m.set("__S.discs[2].ok=false"); check('its disc gone: CONTINUE dim, the line asks for it', m.off('cont') and 'CHOOSE DISC 3 AGAIN TO CONTINUE' in m.line(), m.line())
    m.set("__S.discs[2].ok=true;__S.importing=true"); check('an import going on: CONTINUE, START GAME and SAVE STATES dim, the line says so', m.off('cont') and m.off('start') and m.off('states') and 'PUTTING THE IMPORTED SAVE IN PLACE' in m.line(), m.line())
    m.set("__S.importing=false;delete __S.resume;__S.storage=false"); check('no file access: ALLOW FILE ACCESS first', m.labels()[0] == 'ALLOW FILE ACCESS' and m.press('allow') == [['requestStorage']])
    m.set("__S.storage=true;__S.crash='LAST RUN STOPPED. REPORT: Koudelka Dual crash.txt'"); check('after a crash: where its report went', 'LAST RUN STOPPED. REPORT' in m.line(), m.line())
    m.set("delete __S.crash;__S.slots[1]={t:%d,img:'',disc:0}" % (NOW - 9e6)); check('a slot saved: SAVE STATES to press', not m.off('states'))
    m.set("__S.running=true;__S.inserted=0"); check('a game running: RESUME, no CHANGE DISCS', m.labels() == ['RESUME', 'SAVE STATES', 'SETTINGS', 'EXIT'] and m.press('resume') == [['resume']], m.labels())
    m.set("__S.running=false;__S.inserted=-1;__S.discs=[{},{},{},{}]"); check('no discs: PICK DISCS, START GAME dim', m.labels() == ['START GAME', 'SAVE STATES', 'PICK DISCS', 'SETTINGS', 'EXIT'] and m.off('start') and 'PICK YOUR OWN KOUDELKA DISC IMAGES' in m.line(), m.labels())
    m.set("__S.discs=[1,2,3,4].map(n=>({path:'/d'+n+'.chd',name:'d'+n+'.chd',ok:n<4}))"); check('three found: DISCS 1, 2 AND 3 READY', 'DISCS 1, 2 AND 3 READY' in m.line(), m.line())
    # START on a controller: the launcher's top button, and nothing on the pages under it (0.14)
    m.E('__calls.length=0'); m.key('start'); check('START on the launcher: the top button', m.calls() == [['start']], m.calls())
    m.go('s-settings'); m.E('__calls.length=0'); m.key('start'); check('START on SETTINGS: nothing', m.calls() == [] and m.cur() == 's-settings', m.calls())
    m.set("__S.running=true;__S.inserted=0"); m.E('openPause()'); m.E("go('s-settings');__calls.length=0"); m.key('start'); check('START on SETTINGS over a game: back to it', m.calls() == [['resume']], m.calls())

    # ---- the pause menu in each state
    m.set("__S.discs=[1,2,3,4].map(n=>({path:'/d'+n+'.chd',name:'d'+n+'.chd',ok:true}))"); m.E('openPause()'); m.wait(60)
    check('pause: its rows', m.labels() == ['RESUME', 'SAVE STATES', 'FAST FORWARD: OFF', 'INSERT DISC 2', 'OTHER DISC: DISC 3', 'SETTINGS', 'RESET', 'QUIT TO TITLE'] and 'PAUSED ON DISC 1' in m.line(), m.labels())
    check('pause: RESUME under the cursor', m.focus() == 'resume', m.focus())
    m.set("__S.panel=true;__S.cards=1;Object.assign(__S.ra,{on:true,user:'x',game:'Made Up',unlocked:3,total:10})")
    check('pause with Link over the game, a set and a signed card: LINK PANEL, ACHIEVEMENTS: 3/10, SIGNED CARDS', m.keys() == ['resume', 'panel', 'states', 'pach', 'pcards', 'ff', 'disc', 'discnext', 'psettings', 'reset', 'tolaunch'] and m.label('pach') == 'ACHIEVEMENTS: 3/10', m.labels())
    check('RESUME, LINK PANEL, QUIT TO TITLE', m.press('resume') == [['resume']] and m.press('panel') == [['linkPanel']] and m.press('tolaunch') == [['toLauncher']])
    check('FAST FORWARD on and off', m.press('ff') == [['setFastForward', True]] and m.label('ff') == 'FAST FORWARD: ON' and m.press('ff') == [['setFastForward', False]])
    m.press('discnext'); check('OTHER DISC steps INSERT DISC on, which reaches the app', m.label('disc') == 'INSERT DISC 3' and m.press('disc') == [['insertDisc', 2]], m.label('disc'))
    c = m.press('disc', 60); check('a double tap on INSERT DISC doesn\'t put the next one in too', c == [], c)
    asks(m, 'RESET', 'reset', ['reset'], 'ANYTHING NOT SAVED IS LOST')
    m.press('psettings'); check('pause > SETTINGS', m.cur() == 's-settings'); m.E('back()'); m.wait(80); check('BACK: the pause menu, on SETTINGS', m.cur() == 's-pause' and m.focus() == 'psettings', (m.cur(), m.focus()))
    m.E('__calls.length=0;back()'); check('BACK on the pause menu: the game', m.calls() == [['resume']], m.calls())
    m.close()

    # ---- SETTINGS: eight pages, and BACK onto the row each was opened from
    m = Menu(b, state(), errs=errs); m.press('settings')
    check('SETTINGS: eight rows and BACK', m.labels() == ['PICTURE', 'GAMEPLAY', 'LINK PANEL', 'CONTROLS', 'CONTROLLER BUTTONS', 'MEMORY CARD', 'RETROACHIEVEMENTS: OFF', 'SYSTEM', 'BACK'], m.labels())
    want = {'picture': 's-picture', 'game': 's-game', 'link': 's-link', 'controls': 's-controls', 'buttons': 's-buttons', 'card': 's-card', 'ra': 's-ra', 'system': 's-system'}; bad = []
    for k, page in want.items():
        m.press(k, 90); at = m.cur(); where = ' '.join(m.words('.screen.on .hdr')); m.E('back()'); m.wait(90)
        if at != page or m.cur() != 's-settings' or m.focus() != k: bad.append((k, at, m.cur(), m.focus()))
    check('each opens its page, and BACK comes back onto its row', not bad, bad)
    check('every row has a line saying what is in it', all(m.note(k) for k in want), [k for k in want if not m.note(k)])
    m.press('sback'); check('SETTINGS > BACK: the launcher, on SETTINGS', m.cur() == 's-launch' and m.focus() == 'settings', (m.cur(), m.focus()))

    # ---- PICTURE
    m.go('s-settings', 's-picture')
    check('PICTURE: its rows', m.labels() == ['SCREEN LAYOUT: AUTO', 'SWAP SCREENS: OFF', 'WIDESCREEN: ON', 'SCREEN LOOK: OFF', 'HIGH-RES 3D: OFF', 'SMOOTH PICTURE: ON', 'INTEGER SCALING: OFF', 'BORDER: BLOODSTAINED ROOM', 'SHOW FPS: OFF', 'BACK'], m.labels())
    check('PICTURE: where it is, under the logo', m.words('.screen.on .place') == ['SETTINGS > PICTURE'], m.words('.screen.on .place'))
    seen = []
    for _ in range(3): c = m.press('layout', 160); seen.append((c, m.label('layout')))
    check('SCREEN LAYOUT: AUTO, SINGLE SCREEN, SECOND SCREEN and round', seen == [([['setInt', 'layout', 1]], 'SCREEN LAYOUT: SINGLE SCREEN'), ([['setInt', 'layout', 0]], 'SCREEN LAYOUT: SECOND SCREEN'), ([['setInt', 'layout', -1]], 'SCREEN LAYOUT: AUTO')], seen)
    looks = []
    for _ in range(4): c = m.press('look'); looks.append((c, m.label('look'), m.note('look')))
    check('SCREEN LOOK: OFF, LCD GRID, CRT CURVED, CRT FLAT and round, each with its own line', [x[1] for x in looks] == ['SCREEN LOOK: ' + v for v in ('LCD GRID', 'CRT CURVED', 'CRT FLAT', 'OFF')]
          and [x[0] for x in looks] == [[['setInt', 'screen', v]] for v in (1, 2, 3, 0)] and len({x[2] for x in looks}) == 4, looks)
    for k, pref, name in (('swap', 'swapScreens', 'SWAP SCREENS'), ('hires', 'hires', 'HIGH-RES 3D'), ('integer', 'integer', 'INTEGER SCALING'), ('fps', 'showFps', 'SHOW FPS')):
        c = m.press(k); on = m.label(k); d = m.press(k)
        check(name + ' on and off', c == [['setBool', pref, True]] and on == name + ': ON' and d == [['setBool', pref, False]] and m.label(k) == name + ': OFF', (c, on, d))
    hint = {w: (m.set(js), m.note('wide'), m.note('hires'))[1:] for w, js in (('on', '0'), ('no room', '__S.wideHere=false'), ('off', "__S.opts.wide=false"), ('off, room', '__S.wideHere=true'))}; m.set("delete __S.opts.wide"); old = (m.label('wide'), m.note('wide')); m.set('__S.opts.wide=true')
    check('WIDESCREEN: a line for on, for a screen that isn\'t wide, and for off', 'Fights show more at both sides' in hint['on'][0] and 'needs a wide screen' in hint['no room'][0] and hint['off'] == hint['off, room'] and '4:3, as it was made' in hint['off'][0] and len({h[0] for h in hint.values()}) == 3, hint)
    check('HIGH-RES 3D: its line says that fights go without it, only while they are wide', 'Fights go without it while WIDESCREEN is on' in hint['on'][1] and len({h[1] for h in hint.values()}) == 2, hint); check('an app that never heard of it: ON', old == ('WIDESCREEN: ON', hint['on'][0]), old)
    c = m.press('wide'); off = m.label('wide'); d = m.press('wide'); check('WIDESCREEN off and on', c == [['setBool', 'wide', False]] and off == 'WIDESCREEN: OFF' and d == [['setBool', 'wide', True]] and m.label('wide') == 'WIDESCREEN: ON', (c, off, d))
    check('SMOOTH PICTURE off', m.press('smooth') == [['setBool', 'smooth', False]] and m.label('smooth') == 'SMOOTH PICTURE: OFF')
    m.set("__S.bezels=['Gold frame.png','Retro TV.png']"); seen = []
    lines = [m.note('bezel')]
    for _ in range(5): c = m.press('bezel'); m.E('refresh()'); m.wait(40); seen.append((c[0][1], m.label('bezel'))); lines.append(m.note('bezel'))
    check('BORDER: the room, the window, your own PNGs, OFF and round', seen == [('window', 'BORDER: GAME WINDOW'), ('Gold frame.png', 'BORDER: Gold frame'), ('Retro TV.png', 'BORDER: Retro TV'), ('off', 'BORDER: OFF'), ('room', 'BORDER: BLOODSTAINED ROOM')], seen)
    check('BORDER: a line for each, and how to add your own under OFF', len(set(lines)) == 4 and lines[0] == lines[5] and lines[2] == lines[3] and 'wherever the screen leaves space' in lines[0] and 'gold frame' in lines[1] and 'bezels folder' in lines[2] and 'put a PNG with a see-through middle in the bezels folder' in lines[4], lines)
    m.set('__S.wideHere=false'); bare = []
    for _ in range(5): bare.append(m.note('bezel')); m.press('bezel'); m.E('refresh()'); m.wait(40)
    m.set('__S.wideHere=true'); check('BORDER: the gold frame\'s line and a PNG\'s say that wide pictures go without them, where there are any', [x.endswith(' Wide pictures go without it.') for x in lines] == [False, True, True, True, False, False] and [x + ' Wide pictures go without it.' if i in (1, 2, 3) else x for i, x in enumerate(bare)] == lines[:5], (lines, bare))
    m.set('__S.borderArt=false'); check('BORDER: no disc read yet: the line says when the room comes', 'once the app has read your disc' in m.note('bezel'), m.note('bezel')); m.set('__S.borderArt=true')
    notes = {}
    for tag, js in (('a second display', "__S.secondScreen=true;__S.spanned=false"), ('the Duo spanned', "__S.spanned=true"), ('one screen', "__S.secondScreen=false;__S.spanned=false;__S.canSwap=false;__S.panel=true")):
        m.set(js); notes[tag] = m.note('layout')
    check('SCREEN LAYOUT: AUTO\'s line says what was found', 'second display' in notes['a second display'] and 'other half' in notes['the Duo spanned'] and notes['one screen'].startswith('One screen here.') and 'arrow' in notes['one screen'], notes)
    check('one screen: no SWAP SCREENS', m.label('swap') is None)
    m.set("__S.opts.link=false"); check('Link off: no SCREEN LAYOUT', m.label('layout') is None)

    # ---- GAMEPLAY
    m.set("__S.opts.link=true;__S.panel=false;__S.secondScreen=true;__S.canSwap=true"); m.go('s-settings', 's-game')
    check('GAMEPLAY: its rows, with the launcher\'s tour from the launcher', m.labels() == ['SOUND: ON', 'SUBTITLES: ON', 'MENU MUSIC: TITLE THEME', 'REMEMBER MY PLACE: ON', 'REWIND: ON', 'NO SLOWDOWN: ON', 'SHOW LAUNCHER AT START: ON', 'MODS', 'APP TOUR', 'BACK'], m.labels())
    for k, pref, name, first in (('mute', 'muted', 'SOUND', True), ('res', 'resume', 'REMEMBER MY PLACE', False), ('rewind', 'rewind', 'REWIND', False), ('fast', 'overclock', 'NO SLOWDOWN', False), ('sas', 'showAtStart', 'SHOW LAUNCHER AT START', False)):
        c = m.press(k); on = m.label(k); d = m.press(k)
        check(name + ' off and on', c == [['setBool', pref, first]] and on == name + ': OFF' and d == [['setBool', pref, not first]] and m.label(k) == name + ': ON', (c, on, d))
    # SUBTITLES (0.26): a line for each way it can be
    sub = {}
    for w, js in (('many', '0'), ('one', '__S.subs=1'), ('none', '__S.subs=0'), ('an app without', 'delete __S.subs'), ('off', '__S.subs=41;__S.opts.subs=false')): m.set(js); sub[w] = m.note('subs')
    m.set('delete __S.opts.subs'); old = m.label('subs'); m.set('__S.opts.subs=true'); c = m.press('subs'); off = m.label('subs'); d = m.press('subs')
    check('SUBTITLES off and on, and ON for an app that never heard of it', old == 'SUBTITLES: ON' and c == [['setBool', 'subs', False]] and off == 'SUBTITLES: OFF' and d == [['setBool', 'subs', True]] and m.label('subs') == 'SUBTITLES: ON', (old, c, off, d))
    check('SUBTITLES: that they are fan-made, how many files of the player\'s own come first, or that it is off', all('Fan-made, not official: they can have mistakes.' in sub[w] for w in ('many', 'one', 'none')) and sub['many'].endswith(' 41 files of your own in the subtitles folder come first.')
          and sub['one'].endswith(' One file of your own in the subtitles folder comes first.') and sub['none'] == sub['an app without'] and 'your own' not in sub['none'] and sub['off'].startswith('Off') and 'Fan-made' not in sub['off'] and len(set(sub.values())) == 4, sub)
    # MENU MUSIC: what the page asks the app for (__music), and when it makes it (musicBegin)
    hear = lambda: m.E('window.__music'); on = hear(); c = m.press('music'); off = (m.label('music'), hear()); d = m.press('music')
    check('MENU MUSIC off and on', on is True and c == [['setBool', 'music', False]] and off == ('MENU MUSIC: OFF', False) and d == [['setBool', 'music', True]] and m.label('music') == 'MENU MUSIC: TITLE THEME' and hear() is True, (on, c, off, d, hear()))
    m.set("__S.opts.muted=true"); check('silent while SOUND is off, and its note says so', hear() is False and 'SOUND is off' in m.note('music'), (hear(), m.note('music'))); m.set("__S.opts.muted=false"); check('and back', hear() is True)
    m.set("__S.running=true;__S.inserted=0"); m.go(); a = hear(); m.go('s-settings', 's-game'); check('silent in the pause menu and its pages, with the switch there', a is False and hear() is False and m.label('music') == 'MENU MUSIC: TITLE THEME', (a, hear())); m.set("__S.running=false;__S.inserted=-1"); m.go('s-settings', 's-game'); check('and back on the launcher', hear() is True)
    m.set("__S.titleMusic='working'"); check('being recorded: the note says it, and it is silent', m.note('music') == 'Being recorded from your disc.' and hear() is False, (m.note('music'), hear()))
    m.set("__S.titleMusic='failed'"); check('not recorded: the note says what to do', m.note('music') == 'Not recorded. SYSTEM > RECORD TITLE MUSIC tries again.' and hear() is False, m.note('music'))
    begun = lambda js: (m.E('__calls.length=0'), m.set(js), [x for x in m.calls() if x[0] == 'musicBegin'])[2]
    check('none yet: the launcher begins it by itself', begun("__S.titleMusic='none'") == [['musicBegin', False]]); check('not in the pause menu', begun("__S.running=true;stack=['s-pause']") == [], m.calls()); check('not switched off', begun("__S.running=false;stack=['s-launch','s-settings','s-game'];__S.opts.music=false") == [])
    check('not without a disc, and the note says why', begun("__S.opts.music=true;__S.old=__S.discs;__S.discs=[{},{},{},{}]") == [] and m.note('music') == 'Recorded from your own disc once one is chosen.', m.note('music')); check('not while the pictures are being made', begun("__S.discs=__S.old;kit.busy=true") == [])
    check('not after it failed or gave up', begun("kit.busy=false;__S.titleMusic='failed'") == []); m.set("__S.titleMusic='ready'"); check('and with it there it plays', hear() is True)
    check('REWIND\'s line names what to hold: the combo, or the hotkey once it has a key', 'L3 & X' in m.note('rewind'), m.note('rewind'))
    m.set("__S.hotkeys[6].key='R3'"); check('(the hotkey)', 'Hold R3' in m.note('rewind'), m.note('rewind'))
    check('no PLAYTEST CODES until the code is entered', m.label('dev') is None); m.set("__S.opts.devUnlock=true"); check('then there', m.label('dev') == 'PLAYTEST CODES')
    m.press('mods'); check('MODS', m.cur() == 's-mods'); m.E('back()'); m.wait(80); check('BACK: GAMEPLAY, on MODS', m.focus() == 'mods', m.focus())
    m.set("__S.running=true;__S.inserted=0"); m.go('s-settings', 's-game'); check('from the pause menu: no APP TOUR (the launcher\'s)', m.label('apptour') is None)

    # ---- LINK PANEL
    m.set("__S.running=false;__S.inserted=-1"); m.go('s-settings', 's-link')
    check('LINK PANEL: its rows', m.labels() == ['KOUDELKA LINK: ON', 'BACK'], m.labels()); m.on('lback'); check('its line: Link has settings of its own', 'LINK HAS SETTINGS OF ITS OWN' in m.line(), m.line())
    check('KOUDELKA LINK off and on', m.press('linkon') == [['setBool', 'link', False]] and m.label('linkon') == 'KOUDELKA LINK: OFF' and m.press('linkon') == [['setBool', 'link', True]])
    m.set("__S.secondScreen=false;__S.canSwap=false"); check('no second screen and no panel: LINK ON THIS SCREEN', m.label('lop') == 'LINK ON THIS SCREEN: OFF' and m.press('lop') == [['toggleLinkOnPhone']] and m.label('lop') == 'LINK ON THIS SCREEN: ON', m.label('lop'))
    m.set("__S.cards=2"); check('with signed cards: SIGNED CARDS: 2', m.label('cards') == 'SIGNED CARDS: 2', m.label('cards'))
    m.close()


def part_b(b):
    m = Menu(b, state(), errs=errs); m.go('s-settings', 's-controls')
    # ---- CONTROLS
    check('CONTROLS: its rows', m.labels() == ['CONTROLLER: DUALSHOCK', 'STICK MOVES D-PAD: ON', 'STICK PUSH NEEDED: 40%', 'TOUCH CONTROLS: AUTO', 'ON-SCREEN STICK: AUTO', 'TOUCH OPACITY: 70%', 'BACK'], m.labels())
    for k, pref, vals in (('pad', 'padType', ['DIGITAL', 'ANALOG', 'DUALSHOCK']), ('touch', 'touchMode', ['ON', 'OFF', 'AUTO']), ('stick', 'stickMode', ['ON', 'OFF', 'AUTO'])):
        got = []
        for _ in vals: m.press(k); got.append(m.label(k).split(': ')[1])
        check(m.label(k).split(':')[0] + ': ' + ', '.join(vals) + ' and round', got == vals, got)
    def steps(k, n):
        got = []
        for _ in range(n): m.press(k, 70); got.append(m.label(k).split(': ')[1])
        return got
    g = steps('op', 7); check('TOUCH OPACITY: 5 at a press to 100%, then 20%', g == ['75%', '80%', '85%', '90%', '95%', '100%', '20%'], g)
    g = steps('spn', 9); check('STICK PUSH NEEDED: 5 at a press to 80%, then 15%', g == ['45%', '50%', '55%', '60%', '65%', '70%', '75%', '80%', '15%'], g)
    check('AUTO\'s line: hidden with a controller, shown without', 'so they are hidden' in m.note('touch')); m.set("__S.controller=false"); check('(without)', 'so they show' in m.note('touch'), m.note('touch'))

    # ---- CONTROLLER BUTTONS
    m.go('s-settings', 's-buttons'); lab = m.labels()
    order = ['UP', 'DOWN', 'LEFT', 'RIGHT', 'CROSS', 'CIRCLE', 'SQUARE', 'TRIANGLE', 'START', 'SELECT', 'L1', 'R1', 'L2', 'R2', 'L3', 'R3']
    check('CONTROLLER BUTTONS: the PlayStation\'s 16 in their order, 7 hotkeys, the combo key and 4 combos, BACK TO DEFAULTS, BACK', [x.split(':')[0] for x in lab] == order + ['QUICK SAVE', 'QUICK LOAD', 'FAST FORWARD', 'LINK PANEL', 'PAUSE MENU', 'SWAP SCREENS',
          'REWIND', 'COMBO KEY', 'SAVE SLOT 1', 'LOAD SLOT 1', 'FAST FORWARD', 'REWIND', 'BACK TO DEFAULTS', 'BACK'], lab)
    check('each with its keys, NONE without one', 'START: START / ENTER' in lab and 'SWAP SCREENS: NONE' in lab and 'SAVE SLOT 1: L3 & L1' in lab, lab)
    for k, call, ask in (('bind0', ['bindStart', 0], 'PRESS THE BUTTON FOR CROSS'), ('bind8', ['bindStart', 8], 'PRESS THE BUTTON FOR CIRCLE'), ('hot3', ['hotStart', 3], 'PRESS THE BUTTON FOR LINK PANEL'), ('combo0', ['comboStart', -1], 'PRESS THE BUTTON TO HOLD FOR THE COMBOS'),
                         ('combo2', ['comboStart', 1], 'PRESS THE BUTTON TO USE WITH L3 FOR LOAD SLOT 1')):
        c = m.press(k); ok = c == [call] and m.label(k).endswith('PRESS A BUTTON') and ask in m.line(); say = (c, m.label(k), m.line()); m.E('__calls.length=0;back()'); m.wait(100)
        check('%s waits for its button; BACK cancels and stays' % k, ok and m.calls() == [['bindCancel']] and m.cur() == 's-buttons' and 'PRESS A BUTTON' not in str(m.labels()), (say, m.calls(), m.cur()))
    m.press('bind0'); c = m.press('bind0'); check('a second press on the waiting one cancels too', c == [['bindCancel']], c)
    note = lambda k: (m.on(k), m.line())[1]; m.set("__S.bindWait=103"); m.set("__S.bindWait=-1;__S.bindMsg='THAT KEY CAN\\'T BE USED.'")
    check('what the app says about a key it can\'t use: in place of that cell\'s note, not another\'s', 'CAN\'T BE USED' in note('hot3') and 'CAN\'T BE USED' not in note('hot2') + note('combo1') + note('bback'), (note('hot3'), note('hot2')))
    check('BACK TO DEFAULTS', m.press('bindreset') == [['bindReset']])

    # ---- MEMORY CARD
    m.set("__S.bindMsg=''"); m.go('s-settings', 's-card')
    check('MEMORY CARD: IMPORT SAVE, EXPORT SAVE, FORMAT, BACK; what is on the card', m.labels() == ['IMPORT SAVE', 'EXPORT SAVE', 'FORMAT', 'BACK'], m.labels()); m.on('cdback')
    check('its line', '2 OF 15 BLOCKS USED' in m.line() and 'Made-up save two' in m.line(), m.line())
    check('its card\'s state stays above a row\'s note', '2 OF 15 BLOCKS USED' in note('fmt') and 'saves/backup'.upper() in note('fmt').upper(), note('fmt'))
    check('EXPORT SAVE', m.press('expc') == [['exportSave']]); asks(m, 'FORMAT', 'fmt', ['formatCard'], 'THE OLD ONE GOES TO SAVES/BACKUP')
    m.E("__dirs['']={path:'/sdcard',parent:'',entries:[{name:'a.mcr',path:'/sdcard/a.mcr',size:131072,card:true},{name:'b.txt',path:'/sdcard/b.txt',size:9},{name:'sub',path:'/sdcard/sub',dir:true}]}")
    m.press('imp'); check('IMPORT SAVE lists memory cards and folders only', m.cur() == 's-files' and m.E("fileItems.map(e=>e.name)") == ['a.mcr', 'sub'], m.E("fileItems.map(e=>e.name)"))
    c = m.press('f0'); check('a card picked goes to the app, and the page is back on MEMORY CARD', c[0] == ['importSave', '/sdcard/a.mcr'] and m.cur() == 's-card', (c, m.cur()))
    m.E('importAsk()'); m.wait(120); check('the app asks: REPLACE SAVE AND STATES?, NO under the cursor', m.labels() == ['NO, KEEP MY SAVE', 'YES, REPLACE IT'] and m.focus() == 'impno' and 'REPLACE SAVE AND STATES?' in m.line(), (m.labels(), m.focus()))
    check('NO', m.press('impno') == [['importCancel']] and m.labels()[0] == 'IMPORT SAVE'); m.E('importAsk()'); m.wait(60); m.E('__calls.length=0;back()'); m.wait(60)
    check('BACK is NO', m.calls() == [['importCancel']] and m.cur() == 's-card', m.calls())
    m.E('importAsk()'); m.wait(60); c = m.press('impyes', 60); m.wait(400); d = m.press('impyes'); check('YES, not within 350 ms of the question', c == [] and d == [['importConfirm']], (c, d))
    m.set("__S.card={exists:false}"); m.on('cdback'); check('no card yet: EXPORT SAVE dim, the line says when it is made', m.off('expc') and 'NO CARD YET' in m.line(), m.line())
    m.set("__S.card={exists:true,formatted:false};__S.running=true;__S.inserted=0"); m.go('s-settings', 's-card'); check('in play: IMPORT SAVE dim, QUIT TO TITLE FIRST', m.off('imp') and not m.off('expc')); m.on('cdback'); check('(its line)', 'QUIT TO TITLE FIRST' in m.line() and 'NOT FORMATTED' in m.line(), m.line())

    # ---- SYSTEM and LICENCES
    m.set("__S.running=false;__S.inserted=-1"); m.go('s-settings', 's-system')
    check('SYSTEM: its rows', m.labels() == ['BIOS: BUILT-IN', 'BUILT-IN BIOS ONLY: OFF', 'DISC PICTURES: MADE', 'RECORD TITLE MUSIC', 'MENU BACKDROP: NIGHT SCENE', 'LICENCES', 'BACK'], m.labels()); m.on('syback'); check('its line: the folder', '/storage/emulated/0/Koudelka' in m.line(), m.line())
    check('BIOS, with no file: its note says one is built in and none is needed', m.note('bios') == 'One is built in, so no file is needed. Press to add your own 512 KB PlayStation BIOS.', m.note('bios'))
    check('BUILT-IN BIOS ONLY on', m.press('hle') == [['setBool', 'hleBios', True]] and m.label('hle') == 'BUILT-IN BIOS ONLY: ON')
    check('MENU BACKDROP: TITLE PICTURE and back', m.press('scene') == [['setBool', 'scene', False]] and m.label('scene') == 'MENU BACKDROP: TITLE PICTURE' and m.press('scene') == [['setBool', 'scene', True]])
    asks(m, 'RECORD TITLE MUSIC', 'recmus', ['musicBegin', True], 'PRESS AGAIN TO RECORD THE MUSIC FROM YOUR DISC AGAIN.'); m.set("__S.titleMusic='working'"); check('while it records: RECORDING, dim', m.label('recmus') == 'RECORD TITLE MUSIC: RECORDING' and m.off('recmus'), m.label('recmus'))
    m.set("__S.titleMusic='failed';mus.err='A made-up reason.'"); check('failed: its note has the reason', m.note('recmus') == 'Not recorded. A made-up reason.', m.note('recmus')); m.set("__S.titleMusic='ready';mus.err=''"); m.set("__S.running=true;stack=['s-pause','s-settings','s-system']"); check('no RECORD TITLE MUSIC in the pause menu', m.label('recmus') is None, m.labels()); m.set("__S.running=false;stack=['s-launch','s-settings','s-system']")
    m.set("__S.bios=['made-up.bin']"); check('a BIOS added: its name, and the note is about adding one', m.label('bios') == 'BIOS: made-up.bin' and m.note('bios') == 'Press to add a 512 KB PlayStation BIOS file.', (m.label('bios'), m.note('bios')))
    m.press('lic', 200); t = m.E("(document.querySelector('#s-lic .lic')||{}).textContent||''"); check('LICENCES: the app\'s own words, then the licences\' (the core\'s GPL first)', m.cur() == 's-lic' and 'GNU General Public License, version 2' in t and 'A made-up licence text.' in t and 'rcheevos (MIT)' in t, t[:120])
    app_ = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'app', 'assets'); about = ' '.join(open(os.path.join(app_, 'subtitles', 'ABOUT.txt'), encoding='utf-8').read().split('\n\n')[1].split()); flat = ' '.join(t.split())
    check('LICENCES: the subtitles\' disclaimer, word for word as beside their files, before what follows on the free software', 'fan-made and not official' in about and 0 < flat.find(about) < flat.find('PCSX-ReARMed'), (flat.find(about), about[:60]))
    src = open(os.path.join(app_, 'menu', 'index.html'), encoding='utf-8').read(); check('no page says that nothing from the game comes with the app: the enemies\' names do (0.16), and what is spoken in it (0.27)', not re.search(r'[Nn]othing from the game\s+(comes|ships)', src))
    core = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'core'); own = ['core/' + os.path.relpath(os.path.join(w, f), core) for w, _, fs in os.walk(core) for f in fs if f.endswith(('.c', '.py')) and 'obj' not in w]
    check('LICENCES: names every file of ours that changes the core, and what it changes', len(own) >= 5 and all(f in t for f in own + ['libpcsxcore/psxbios.c', 'plugins/gpulib/gpu.c', 'plugins/gpulib/vout_pl.c', 'plugins/gpu_neon/psx_gpu_if.c']), [f for f in own if f not in t])
    y = "document.querySelector('#s-lic .scroll>.in').scrollTop"; m.key('down'); a = m.E(y); m.key('down'); a2 = m.E(y); m.key('up'); check('up and down scroll them', 0 < a < a2 and m.E(y) == a, (a, a2, m.E(y)))
    m.E('refresh()'); m.wait(60); check('a refresh keeps the place', m.E(y) == a, m.E(y)); m.key('back', 100); check('BACK: SYSTEM, on LICENCES', m.cur() == 's-system' and m.focus() == 'lic', (m.cur(), m.focus()))

    # ---- SIGNED CARDS
    def card(i): return {'ts': 1000 + i, 'date': 'DEC %d 2026' % i, 'at': '12:3%d' % i, 'v': 19, 't': 68400 + i, 'p': [[0, 'Made One', 60 + i], [1, 'Made Two', 60], [2, 'Made Three', 59]], 'n': {'story': [50, 52], 'boss': [18, 20], 'items': [79, 99], 'rooms': [87, 92]},
                             'all': 87, 'areas': [], 'dev': i == 2, 's': [[[10, 10], [60, 60], [90, 20]]], 'u': 1}
    m.E("(c)=>{__cards=c;__S.cards=c.length;refresh()}", [card(3), card(2), card(1)]); m.go('s-settings', 's-link'); m.press('cards', 200)
    check('SIGNED CARDS: 1 OF 3, newest first', m.cur() == 's-cards' and '1 OF 3, NEWEST FIRST' in m.line() and m.focus() == 'cdsback', (m.cur(), m.line(), m.focus())); w = m.words('#s-cards .kdcard')
    m.key('right', 100); check('right: the next, made with codes on', '2 OF 3' in m.line() and 'CODES OR MODS USED' in m.words('#s-cards .kdcard') and 'CODES OR MODS USED' not in w, (m.line(), m.words('#s-cards .kdcard')))
    m.key('left', 80); m.key('left', 80); check('left past the first: the last', '3 OF 3' in m.line(), m.line())
    asks(m, 'DELETE', 'cddel', ['cardDelete', 1001], 'IT CAN\'T BE BROUGHT BACK'); check('two left', m.E('__cards.length') == 2 and 'OF 2' in m.line(), m.line())
    for _ in range(2): m.press('cddel', 400); m.press('cddel', 200)
    check('the last one deleted: back on LINK PANEL, no SIGNED CARDS row', m.cur() == 's-link' and m.label('cards') is None, (m.cur(), m.labels()))

    # ---- PLAYTEST CODES
    m.set("__S.opts.devUnlock=true"); m.go('s-settings', 's-game', 's-dev'); check('PLAYTEST CODES with no game: all dim, START A GAME FIRST', all(m.off(k) for k in ('dev-hp', 'dev-foes', 'dev-steps', 'dev-end')), m.labels())
    m.set("__S.running=true;__S.inserted=0"); m.go('s-settings', 's-game', 's-dev'); check('its rows', m.labels() == ['PARTY HP AND MP KEPT FULL: OFF', 'ENEMIES AT 1 HP: OFF', 'NO RANDOM FIGHTS: OFF', 'SHOW THE END CARD', 'BACK'], m.labels())
    for k in ('hp', 'foes', 'steps'):
        c = m.press('dev-' + k, 200); check('%s on, and what the app says' % k, c == [['dev', k]] and m.label('dev-' + k).endswith(': ON'), (c, m.label('dev-' + k)))
    c = m.press('dev-end', 200); check('SHOW THE END CARD, and what the app says of it in its own note', c == [['dev', 'end']] and 'THE END CARD IS ON LINK' in note('dev-end') and 'THE END CARD IS ON LINK' not in note('dev-hp'), (c, note('dev-end'), note('dev-hp')))

    # ---- MODS: a code typed, added, off, taken out; what's typed outlives a refresh; the app hears where the keyboard's keys go
    m.go('s-settings', 's-game', 's-mods'); m.E('__calls.length=0'); m.pg.click('#mod-name'); m.pg.keyboard.type('Made up'); m.wait(60); a = m.calls(); m.E('refresh()'); m.wait(60)
    check('MODS: typing tells the app, and a refresh keeps the words', ['typing', True] in a and m.E("document.getElementById('mod-name').value") == 'Made up', (a, m.E("document.getElementById('mod-name').value")))
    m.pg.click('#mod-code'); m.pg.keyboard.type('80012345 0001'); m.E('__calls.length=0'); m.pg.click('[data-key=addmod]'); m.wait(120)
    check('ADD', ['addMod', 'Made up', '80012345 0001'] in m.calls() and m.E("[document.getElementById('mod-name').value,document.getElementById('mod-code').value]") == ['', ''] and 'CODES OR MODS USED' in ' '.join(m.words()), (m.calls(), m.words()))
    check('off, then DEL', m.press('off-mod:Made up') == [['setMod', 'mod:Made up', False]] and m.press('del-mod:Made up') == [['removeMod', 'Made up']] and m.E('__S.mods.length') == 0, m.calls())
    m.E('__calls.length=0'); m.pg.click('#mod-name'); m.wait(40); m.key('back', 120); check('leaving the page gives the keys back', m.calls()[-1:] == [['typing', False]] and m.cur() == 's-game', (m.calls(), m.cur()))
    m.close()


def main():
    which = sys.argv[1:] or ['a', 'b']
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-gpu'])
        if 'a' in which: part_a(b)
        if 'b' in which: part_b(b)
        b.close()
    sys.exit(check.end(errs))


if __name__ == '__main__': main()
