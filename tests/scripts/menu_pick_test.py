#!/usr/bin/env python3
"""Choosing discs through Android's file picker, and FIND MY DISCS (0.17), as the menu page does them: what the picker hands back (one file, several, with a path the app
can read or without), the rest of a set beside it, the question before a copy and its progress, what the search comes across, what the lines say of it all and for how
long (0.18), where the pointer is afterwards (0.18), and discs on an SD card that's out (0.19). The app
is menu_mock.py's stand-in and the discs are made up (menu_discs_test.py's), nothing of any game; tests/app does the same with the real app and the real discs.
  python3 menu_pick_test.py [picker|copy|search|said|pointer|card|looks]"""
import base64, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from menu_mock import *
from menu_discs_test import iso, raw, IDS
from playwright.sync_api import sync_playwright
check, errs = Checks(), []
NONE = [{} for _ in range(4)]
chd_of = lambda v: b'MComprHD' + (108).to_bytes(4, 'big') + v.to_bytes(4, 'big') + bytes(4000)      # the head of a .chd of that version; 1 to 4 are old ones, others don't exist
FILES = {'one.iso': iso(IDS[0]), 'two.bin': raw(iso(IDS[1])), 'three.img': raw(iso(IDS[2])), 'four.iso': iso(IDS[3]), 'one again.iso': iso(IDS[0]), 'one.cue': raw(iso(IDS[0])),
         'europe.iso': iso('SLES_028.97'), 'other.iso': iso('SLUS_901.01'), 'blank.iso': bytes(128 * 2048), 'old (Disc 2).chd': chd_of(4), 'first (Disc 2).chd': chd_of(1), 'none (Disc 2).chd': chd_of(0), 'new (Disc 2).chd': chd_of(6), 'odd (Disc 2).chd': chd_of(0x5000000), 'one.pbp': b'\0PBP' + bytes(4000), 'nameless.pbp': b'\0PBP' + bytes(4000)}


def f(name, slot=-1, path='/d/', **kw):
    """a file as the app hands it over; path='' for one it can't read in place"""
    return dict({'name': name, 'path': path + name if path else '', 'uri': 'content://made.up/' + name, 'size': len(FILES.get(name, b'')) or 4096, 'slot': slot, 'where': 'ROMs/psx'}, **kw)


def page(b, size='duo-bottom', **kw):
    m = Menu(b, state(**dict({'discs': NONE}, **kw)), size, errs)
    m.E("f=>{for(const n in f){const s=atob(f[n]),u=new Uint8Array(s.length);for(let i=0;i<s.length;i++)u[i]=s.charCodeAt(i);__files['/d/'+n]=__files['/copied/'+n]=u}}", {n: base64.b64encode(v).decode() for n, v in FILES.items()})
    return m
def picks(m, slot, files, wait=450, beside=None):
    """PICK DISC, and what Android's picker hands back: the discs set, and the page's line"""
    m.E("(v)=>{__picks=[v]}", files)
    if beside: m.E("(v)=>{Object.assign(__beside,v)}", beside)
    m.press('pick%d' % slot, wait); return sets(m), m.line()
def sets(m): return [(x[1] + 1, x[2].split('/')[-1]) for x in m.calls() if x[0] == 'setDisc']
def paths(m): return m.E("__S.discs.map(d=>(d.path||'').split('/').pop())")
def letters(m): return m.E("""()=>[...document.querySelectorAll('.screen.on [data-t]')].flatMap(e=>[...e.dataset.t].filter(c=>c!==' '&&!GL[c]))""")


def g_picker(b):
    m = page(b); m.go('s-discs')
    check('with no disc: the page says how picking works', m.keys() == ['pick0', 'pick1', 'pick2', 'pick3', 'find', 'dback'] and "PICK ONE IN ANDROID'S FILE PICKER: THE DISCS BESIDE IT COME ALONG." in m.line(), (m.keys(), m.line()))
    m.E('__picks=[null]'); m.press('pick1', 200); check('PICK DISC 2 asks the app for the picker, for that disc; closed again, nothing is changed', m.calls() == [['pickFile', 'disc', 1]] and m.cur() == 's-discs' and paths(m) == [''] * 4 and not m.off('pick1'), (m.calls(), m.cur()))
    s, w = picks(m, 0, [f('one.iso')]); check('one disc, nothing beside it: it goes in, with no more said', s == [(1, 'one.iso')] and w.startswith('DISC 1: one.iso') and m.focus() == 'pick0', (s, w, m.focus()))
    check('the pick is taken once', [x[0] for x in m.calls()].count('pickedTaken') == 1 and m.E('__S.picked===undefined'), m.calls()); m.close()
    # the rest of the set beside it
    m = page(b); m.go('s-discs'); s, w = picks(m, 0, [f('one.iso')], beside={'/d/one.iso': [f('one again.iso'), f('two.bin'), f('other.iso'), f('three.img'), f('blank.iso'), f('four.iso')]})
    check('the three others beside it fill the empty places, another game and a broken file there are passed over', s == [(1, 'one.iso'), (2, 'two.bin'), (3, 'three.img'), (4, 'four.iso')] and 'DISC 1 CHOSEN, AND DISCS 2, 3 AND 4 BESIDE IT.' in w, (s, w))
    check('all four there: FIND MY DISCS is dim', m.off('find') is True); m.key('back'); check('the launcher is ready', 'ALL FOUR DISCS READY' in m.line() and not m.off('start'), m.line()); m.close()
    m = page(b, discs=[{}, disc(2), {}, {}]); m.go('s-discs'); s, w = picks(m, 0, [f('one.iso')], beside={'/d/one.iso': [f('two.bin'), f('three.img')]})
    check('a disc that was chosen stays, whatever is beside the new one', s == [(1, 'one.iso'), (3, 'three.img')] and paths(m)[1] == 'd2.chd' and 'DISC 1 CHOSEN, AND DISC 3 BESIDE IT.' in w, (s, w)); m.close()
    m = page(b); m.go('s-discs'); s, w = picks(m, 0, [f('three.img')], beside={'/d/three.img': [f('one.iso')]})
    check('Disc 3 picked for Disc 1, with Disc 1 beside it: each in its own place', s == [(3, 'three.img'), (1, 'one.iso')] and 'DISC 3 CHOSEN, AND DISC 1 BESIDE IT.' in w, (s, w)); m.close()
    # several at once
    m = page(b, discs=[disc(1), disc(2), {}, {}]); m.go('s-discs'); s, w = picks(m, 2, [f('four.iso'), f('two.bin'), f('one.iso'), f('three.img')], 700)
    check('all four picked at once: each to its own place, over what was there', sorted(s) == [(1, 'one.iso'), (2, 'two.bin'), (3, 'three.img'), (4, 'four.iso')] and 'ALL FOUR DISCS CHOSEN.' in w, (s, w))
    s, w = picks(m, 0, [f('one.iso'), f('two.bin'), f('notes.txt')], 600); check('two discs and a file that is none: the two are chosen, the line names the third', len(s) == 2 and 'DISCS 1 AND 2 CHOSEN. notes.txt IS NOT A DISC IMAGE.' in w, (s, w))
    s, w = picks(m, 0, [f('one.iso'), f('one again.iso')], 500); check('the same disc twice: the first one counts', s == [(1, 'one.iso')] and 'DISC 1 CHOSEN.' in w, (s, w))
    s, w = picks(m, 0, [f('other.iso'), f('blank.iso')], 500); check('two that are no use: nothing changes, the line says why of the first', s == [] and '2 FILES NOT CHOSEN. other.iso IS NOT KOUDELKA (USA): IT IS SLUS90101.' in w, (s, w))
    s, w = picks(m, 0, [f('one.cue'), f('one.bin')], 500); check("a .cue and its .bin: the .cue goes in, the .bin isn't looked at", s == [(1, 'one.cue')] and 'one.bin' not in w, (s, w))
    s, w = picks(m, 0, [f('nameless.pbp'), f('one.pbp', slot=0)], 500); check('kinds the page can\'t read go by the number in their name; one with none is named', s == [(1, 'one.pbp')] and 'nameless.pbp DOES NOT SAY WHICH DISC IT IS. PICK IT BY ITSELF.' in w, (s, w))
    # one at a time, the odd kinds
    s, w = picks(m, 1, [f('Koudelka (USA) (Disc 1).7z')]); check('a packed disc: unpack it first', s == [] and 'Koudelka (USA) (Disc 1).7z IS PACKED. UNPACK IT FIRST.' in w, w)
    s, w = picks(m, 1, [f('holiday.jpg')]); check('a file that is no disc: the kinds that are', s == [] and 'holiday.jpg IS NOT A DISC IMAGE (.CHD, .BIN, .CUE, .ISO, .IMG OR .PBP).' in w, w)
    s, w = picks(m, 1, [f('old (Disc 2).chd', slot=1)]); check('an older .chd, which only the emulator can read, goes through', s == [(2, 'old (Disc 2).chd')], (s, w))
    s, w = picks(m, 1, [f('first (Disc 2).chd', slot=1)]); check('the oldest kind too', s == [(2, 'first (Disc 2).chd')], (s, w))
    for n, v in (('none', 0), ('new', 6), ('odd', 0x5000000)):      # 0.20: up to 0.19 a damaged one took the good disc's place
        s, w = picks(m, 1, [f(n + ' (Disc 2).chd', slot=1)]); check('a .chd of version %d, which there is not: not chosen, the disc there stays' % v, s == [] and paths(m)[1] == 'first (Disc 2).chd' and 'NOT CHOSEN: This .chd is damaged. DISC 2 IS AS IT WAS.' in w, (s, w))
    # 0.20: a path the emulator can't open: 255 bytes is the most
    deep = lambda name, n: dict(f(name), path='/' + '\u30b3' * ((n - len(name) - 2) // 3) + 'x' * ((n - len(name) - 2) % 3) + '/' + name); a, z = deep('two.bin', 255), deep('two.bin', 256); m.E("p=>{p.forEach(x=>{__files[x]=__files['/d/two.bin']});0}", [a['path'], z['path']])
    s, w = picks(m, 1, [a]); check('a path of 255 bytes, most of them in Japanese letters: chosen', s == [(2, 'two.bin')] and len(a['path'].encode()) == 255 and paths(m)[1] == 'two.bin', (s, w))
    s, w = picks(m, 1, [z]); check('one of 256: not chosen, and the line says why', s == [] and len(z['path'].encode()) == 256 and 'NOT CHOSEN: Its folders and name are too long together. Use a shorter folder. DISC 2 IS AS IT WAS.' in w, (s, w))
    s, w = picks(m, 0, [f('one.iso'), z], 600); check('one of several: the others are chosen, the line names it', s == [(1, 'one.iso')] and "two.bin CAN'T BE READ: Its folders and name are too long together." in w, (s, w))
    s, w = picks(m, 1, [f('europe.iso')]); check('the European disc: refused by its number', s == [] and 'NOT KOUDELKA (USA): THAT DISC IS SLES02897. DISC 2 IS AS IT WAS.' in w, w)
    s, w = picks(m, 0, []); check("a pick Android won't open at all: the line says so", s == [] and "WHAT YOU PICKED CAN'T BE OPENED." in w, w)
    m.E("__S.picking=true;refresh()"); m.wait(60); check('while the app looks at a pick: the line says so, the rows wait', 'LOOKING AT WHAT YOU PICKED...' in m.line() and m.off('pick0') and m.off('find'), m.line()); m.E("delete __S.picking;refresh()")
    check('every letter is in the font', not letters(m), letters(m)); m.close()
    # Android made the app anew while its picker was up: the page starts on the launcher, with a pick waiting
    m = page(b); m.E("(v)=>{__hand(1,v)}", [f('two.bin')]); m.wait(500); check('a pick that waited for the page: DISCS comes up with it', m.cur() == 's-discs' and paths(m)[1] == 'two.bin', (m.cur(), paths(m))); m.key('back'); check('Back goes to the launcher', m.cur() == 's-launch'); m.close()
    m = page(b, running=True, discs=[disc(1), {}, {}, {}]); m.E("(v)=>{openPause();__hand(1,v)}", [f('two.bin')]); m.wait(400); check('not over a game: it waits', m.cur() == 's-pause' and paths(m)[1] == '', (m.cur(), paths(m)))
    m.E("__S.running=false;openLauncher()"); m.wait(500); check('and is taken on the launcher', m.cur() == 's-discs' and paths(m)[1] == 'two.bin', (m.cur(), paths(m))); m.close()
    # the BIOS and the memory card go to the picker too; a card that was checked while the page was away
    m = page(b); m.E("__picks=[null,null]"); m.go('s-settings', 's-system'); m.press('bios'); c = m.calls(); m.go('s-settings', 's-card'); m.press('imp'); check('BIOS and IMPORT SAVE open the picker', c == [['pickFile', 'bios', 0]] and m.calls() == [['pickFile', 'card', 0]], (c, m.calls()))
    m.go(); m.E("__S.importWaits=true;const q=App;window.App=new Proxy({},{get:(t,k)=>k==='importSeen'?()=>{delete __S.importWaits}:q[k]});refresh()"); m.wait(150)
    check('a memory card the app has checked: the page asks at the first chance, NO first', m.cur() == 's-card' and m.focus() == 'impno', (m.cur(), m.focus())); m.press('impno'); m.wait(100); check('once', m.cur() == 's-card' and 'impno' not in m.keys(), m.keys()); m.close()


def g_copy(b):
    m = page(b); m.go('s-discs'); far = f('one.iso', path='', size=431000000)
    s, w = picks(m, 0, [far]); check("a file with no path: the page asks before it's copied", s == [] and m.keys() == ['faryes', 'farno'] and m.label('faryes') == 'COPY IT (431 MB)' and m.focus() == 'faryes'
        and "one.iso IS WHERE THE APP CAN'T PLAY FROM. COPY IT INTO ITS FOLDER?" in w and '5.0 GB FREE.' in w and 'ALLOW' not in w, (m.keys(), m.label('faryes'), m.focus(), w))
    m.key('back'); check('Back is NO: nothing copied, still on DISCS', m.cur() == 's-discs' and 'NOT COPIED, SO NOT CHOSEN.' in m.line() and m.focus() == 'pick0' and not [x for x in m.calls() if x[0] == 'copyPicked'], (m.cur(), m.line(), m.focus()))
    picks(m, 0, [far]); m.press('faryes', 60); c = [x for x in m.calls() if x[0] == 'copyPicked']; check('YES: the app gets the row and the file', len(c) == 1 and c[0][1] == 0 and json.loads(c[0][2])[0]['uri'] == far['uri'], c)
    m.E("__copy=JSON.stringify({name:'one.iso',at:1,of:1,done:107750000,total:431000000});__S.copy=JSON.parse(__copy);refresh()"); m.wait(80); w = m.line()
    check('while it copies: the count, STOP COPYING, the rest waits', 'COPYING one.iso 25%, 108 MB OF 431 MB' in w and m.label('find') == 'STOP COPYING' and m.off('pick0') and not m.off('find'), (w, m.label('find')))
    m.E("__copy=JSON.stringify({name:'one.iso',at:1,of:1,done:400000000,total:431000000})"); m.wait(400); check('the count goes on by itself', '92%, 400 MB OF 431 MB' in m.line(), m.line()); check('STOP COPYING tells the app', m.press('find')[0] == ['copyStop'])
    m.key('back'); check('the launcher shows it too', 'COPYING one.iso' in m.line(), m.line())
    m.E("(v)=>{__copy='';delete __S.copy;__hand(0,v,{copied:true})}", [f('one.iso', path='/copied/')]); m.wait(700); check('done: the copy is looked at and chosen', m.cur() == 's-discs' and m.E("__S.discs[0].path") == '/copied/one.iso' and m.label('find') == 'FIND MY DISCS' and not m.off('pick0'), (m.E("__S.discs[0]"), m.line()))
    m.E("(v)=>{__calls.length=0;__hand(1,v,{copied:true})}", [f('other.iso', path='/copied/')]); m.wait(400); check('a copy that turns out to be another game is thrown away again', ['copyDrop', '/copied/other.iso'] in m.calls() and 'NOT KOUDELKA (USA)' in m.line(), (m.calls(), m.line()))
    m.E("()=>{__calls.length=0;__hand(1,[],{copied:true,err:'NOT ENOUGH ROOM: 431 MB NEEDED, 100 MB FREE.'})}"); m.wait(300); check('no room: the line says so', 'NOT COPIED: NOT ENOUGH ROOM: 431 MB NEEDED, 100 MB FREE.' in m.line(), m.line()); m.close()
    # two of them, one that can be read where it is, and one that only points to another file
    m = page(b); m.go('s-discs'); s, w = picks(m, 0, [f('one.iso'), f('two.bin', path='', size=5e8), f('three.img', path='', size=7e8), f('two.cue', path='')], 600)
    check('one in place and two without: the one is chosen, the page asks about the two', s == [(1, 'one.iso')] and m.label('faryes') == 'COPY THEM (1.2 GB)' and "DISC 1 CHOSEN." in w and "2 FILES ARE WHERE THE APP CAN'T PLAY FROM. COPY THEM INTO ITS FOLDER?" in w, (s, m.label('faryes'), w))
    m.press('faryes', 60); c = json.loads([x for x in m.calls() if x[0] == 'copyPicked'][0][2]); check('the .cue is left out: its .bin is copied', [x['name'] for x in c] == ['two.bin', 'three.img'], c)
    m.E("(v)=>{__hand(0,v,{copied:true,err:'STOPPED.'})}", [f('two.bin', path='/copied/')]); m.wait(400); check('stopped after the first: that one is chosen by its own number, not by the row', paths(m)[1] == 'two.bin' and paths(m)[0] == 'one.iso' and 'DISC 2 CHOSEN. THE COPY WAS STOPPED.' in m.line(), (paths(m), m.line()))
    s, w = picks(m, 3, [f('four.cue', path='')]); check('a .cue alone with no path: pick the disc itself', 'four.cue ONLY POINTS TO THE DISC. PICK THE .BIN OR THE .CHD.' in w and 'faryes' not in m.keys(), w); m.close()
    m = page(b, storage=False); m.go('s-discs'); s, w = picks(m, 0, [far]); check('file access refused: the question says what allowing it would save', 'OR ALLOW FILE ACCESS AND PICK AGAIN: NO COPY IS NEEDED THEN.' in w, w); check('every letter is in the font', not letters(m), letters(m)); m.close()


def g_search(b):
    def start(finds, asked=False, **kw):
        """the launcher with a search the app began by itself, or FIND MY DISCS pressed"""
        m = page(b, **kw); m.E("(v)=>{__finds=v}", finds)
        if asked: m.go('s-discs'); m.press('find', 0)
        else: m.E("__calls.length=0;__S.find={n:++__fn,asked:false};refresh()")
        return m
    def lot(over, dirs, *groups, **kw): return dict({'over': over, 'cut': False, 'dirs': dirs, 'packed': '', 'groups': [list(g) for g in groups]}, **kw)
    four = [f('one.iso'), f('two.bin'), f('three.img'), f('four.iso')]
    m = start([lot(False, 1), lot(False, 1234), lot(False, 1300, four)]); m.wait(330); w = m.line(); check('at the start: the launcher says it is looking, and how far it is', 'LOOKING FOR YOUR DISCS: 1,234 FOLDERS' in w and 'PICK YOUR OWN' not in w, w)
    m.wait(900); c = m.calls(); check('all four found: chosen, the search called off, said once in a toast with the place', sets(m) == [(1, 'one.iso'), (2, 'two.bin'), (3, 'three.img'), (4, 'four.iso')] and ['findStop'] in c and [x[1] for x in c if x[0] == 'toast'] == ['Found all four discs in ROMs/psx'] and 'ALL FOUR DISCS READY' in m.line() and not m.off('start'), (c[-6:], m.line())); m.close()
    m = start([lot(True, 40, [dict(x, where='SD card, ROMs/psx') for x in four])]); m.wait(700); check('on a card: the toast says so', [x[1] for x in m.calls() if x[0] == 'toast'] == ['Found all four discs on the SD card, in ROMs/psx'], m.calls()[-3:]); m.go('s-discs'); check('and so does the line on DISCS, as long as nothing else is said', not m.off('pick0') and m.off('find'), m.line()); m.close()
    m = start([lot(False, 9), lot(False, 9), lot(True, 40, four)]); m.go('s-discs'); m.wait(1100); check("with DISCS showing: said there, not in a toast", 'FOUND ALL FOUR DISCS IN ROMS/PSX.' in m.line() and not [x for x in m.calls() if x[0] == 'toast'], m.line()); m.close()
    m = start([lot(False, 9), lot(True, 1234)]); m.wait(700); check('nothing found: the launcher says in how many folders, and what to do', "NO KOUDELKA DISCS IN 1,234 FOLDERS. PICK THEM IN ANDROID'S FILE PICKER." in m.line() and not [x for x in m.calls() if x[0] == 'toast'], m.line())
    m.go('s-discs'); check('DISCS says it too', 'NO KOUDELKA DISCS IN 1,234 FOLDERS.' in m.line(), m.line()); m.E('__picks=[null]'); m.press('pick0'); check('a press on PICK DISC takes it away', 'NO KOUDELKA' not in m.line(), m.line()); m.close()
    for name, r, want in (('cut short', lot(True, 20000, cut=True), 'NO KOUDELKA DISCS IN 20,000 FOLDERS (NOT ALL OF THEM).'), ('packed', lot(True, 12, packed='Koudelka (USA) (Disc 1).7z'), 'Koudelka (USA) (Disc 1).7z IS PACKED. UNPACK IT, THEN PRESS FIND MY DISCS.'),
                          ('the European discs', lot(True, 12, [dict(f('europe.iso'), path='/d/europe.iso', name='Koudelka (Europe).iso')]), None), ('one folder', lot(True, 1), 'NO KOUDELKA DISCS IN 1 FOLDER.')):
        if want: m = start([r], asked=True); m.wait(500); check('FIND MY DISCS, ' + name + ': the line says it', want in m.line() and m.label('find') == 'FIND MY DISCS' and not m.off('find'), (m.line(), m.label('find'))); m.close()
    m = page(b); m.E("__files['/d/Koudelka (Europe).iso']=__files['/d/europe.iso'];__files['/d/Koudelka broken.bin']=new Uint8Array(3000)"); m.go('s-discs')
    m.E("(v)=>{__finds=v}", [lot(True, 5, [f('Koudelka (Europe).iso')])]); m.press('find', 500); check('another version of the game: named, with its number', 'FOUND KOUDELKA, BUT NOT THE USA DISCS: Koudelka (Europe).iso IS SLES02897.' in m.line(), m.line())
    m.E("(v)=>{__finds=v}", [lot(True, 5, [f('Koudelka broken.bin')])]); m.press('find', 500); check("one that can't be read: named, with the reason", "Koudelka broken.bin CAN'T BE READ: This file is too small to be a disc." in m.line(), m.line())
    m.E("(v)=>{__finds=v}", [lot(True, 5, [dict(f('one.iso'), path='/' + 'x' * 260 + '/Koudelka.iso', name='Koudelka.iso')])]); m.press('find', 500); check("one too far down for the emulator: named, with the reason", sets(m) == [] and "Koudelka.iso CAN'T BE READ: Its folders and name are too long together." in m.line(), m.line())
    m.E("(v)=>{__finds=v}", [lot(True, 5, [f('other.iso'), f('blank.iso')])]); m.press('find', 500); check('another game of the same length says nothing', 'NO KOUDELKA DISCS IN 5 FOLDERS.' in m.line() and sets(m) == [], m.line()); m.close()
    # what's there stays, what's missing is filled; Disc 1's folder goes before a stray copy
    m = start([lot(True, 7, four)], asked=True, discs=[disc(1), {}, disc(3, False), {}]); m.wait(700); check('some were there: only the empty and the missing ones are filled', sets(m) == [(2, 'two.bin'), (3, 'three.img'), (4, 'four.iso')] and paths(m)[0] == 'd1.chd' and 'FOUND DISCS 2, 3 AND 4 IN ROMS/PSX.' in m.line(), (sets(m), m.line())); m.close()
    m = start([lot(False, 3, [f('two.bin')]), lot(True, 9, [f('one.iso'), dict(f('two.bin'), path='/copied/two.bin'), f('three.img')])]); m.wait(900); check("a stray Disc 2 gives way to the one beside Disc 1; what isn't there is said", m.E("__S.discs[1].path") == '/copied/two.bin' and paths(m)[0] == 'one.iso' and paths(m)[3] == '', paths(m)); m.go('s-discs'); check('the line: found and still to pick', 'DISCS 1, 2 AND 3' in m.line() or 'DISC 4: NOT CHOSEN' in m.line(), m.line()); m.close()
    m = start([lot(False, 3, [f('one.iso'), f('two.bin')]), lot(True, 9, [f('one again.iso'), dict(f('two.bin'), path='/copied/two.bin'), f('four.iso')])]); m.wait(900); check('a second Disc 1 changes nothing', m.E("__S.discs[1].path") == '/d/two.bin' and paths(m) == ['one.iso', 'two.bin', '', 'four.iso'], paths(m)); m.close()
    m = start([lot(True, 3, [f('one.pbp', slot=0), f('one.iso'), f('old (Disc 2).chd', slot=1), f('nameless.pbp')])]); m.wait(700); check('one whose number can be read goes before one that goes by its name; an older .chd goes by its name', paths(m)[:2] == ['one.iso', 'old (Disc 2).chd'], paths(m)); m.close()
    # stopping
    m = start([lot(False, 5), lot(False, 6), lot(False, 7), lot(False, 8)] + [lot(False, 9)] * 30, asked=True); m.wait(120); check('FIND MY DISCS turns into STOP LOOKING', m.label('find') == 'STOP LOOKING' and not m.off('pick0'), m.label('find')); m.press('find', 30); check("a double tap doesn't stop it again", m.label('find') == 'STOP LOOKING', m.label('find'))
    m.wait(400); m.press('find'); check('STOP LOOKING does', ['findStop'] in m.calls() and m.label('find') == 'FIND MY DISCS' and 'STOPPED AFTER' in m.line(), (m.calls(), m.line())); m.close()
    m = start([lot(False, 5)] * 40, asked=True); m.wait(200); s, w = picks(m, 2, [f('three.img')]); check('a pick ends the search', ['findStop'] in m.calls() and s == [(3, 'three.img')] and m.label('find') == 'FIND MY DISCS', (m.calls(), m.label('find'))); n = m.E('__finds.length'); m.wait(500); check('and it asks for no more', m.E('__finds.length') == n); m.close()
    m = start([lot(False, 5), lot(False, 5), {'over': True, 'off': True}]); m.wait(900); check('called off by the app (a game started): nothing is said', 'PICK YOUR OWN KOUDELKA DISC IMAGES' in m.line() and not m.E('fd.on'), m.line()); check('every letter is in the font', not letters(m), letters(m)); m.close()


def lot(over, dirs, *groups, **kw): return dict({'over': over, 'cut': False, 'dirs': dirs, 'packed': '', 'groups': [list(g) for g in groups]}, **kw)
FOUR, ALL = [f('one.iso'), f('two.bin'), f('three.img'), f('four.iso')], [disc(n) for n in (1, 2, 3, 4)]
def g_said(b):
    """0.18: the line about a pick or a search is said while it's still so, not after the page was left, nor when a disc has come or gone since"""
    no3 = 'THAT IS DISC 3, WHICH IS CHOSEN ALREADY. DISC 1 IS AS IT WAS.'; names = lambda m: m.line().startswith('DISC 1:')
    m = page(b, discs=ALL); m.go(); m.press('discs'); s, w = picks(m, 0, [f('three.img')]); check('Disc 3 for Disc 1: refused, and said', s == [] and no3 in w, w); m.E('refresh()'); m.wait(60); check('it stays while the page is up', no3 in m.line(), m.line())
    m.key('back'); w = m.line(); m.press('discs'); check('left and opened again: the names, and nothing of it', m.cur() == 's-discs' and names(m) and 'ALL FOUR DISCS READY' in w, (w, m.line()))
    picks(m, 0, [f('three.img')]); m.E("__S.discs[2].ok=false;refresh()"); m.wait(60); check('Disc 3 goes while the line says it is chosen: the line goes', names(m) and 'ALREADY' not in m.line(), m.line()); m.E("__S.discs[2].ok=true;refresh()"); m.wait(60); check("and doesn't come back with the disc", names(m), m.line())
    picks(m, 0, [f('three.img')]); m.E("back()"); m.wait(60); m.E("go('s-settings')"); m.wait(60); m.key('back'); m.press('discs'); check('by way of another page: gone as well', names(m), m.line())
    picks(m, 0, [f('one.iso')], beside={}); m.E("pkSay('DISC 1 CHOSEN.');render()"); m.E("openLauncher()"); m.wait(60); m.press('discs'); check('the app went to the launcher by itself: gone', names(m), m.line())
    m.E("pk.busy=true;pkSay('LOOKING AT one.iso...','y');render();back()"); m.wait(60); m.press('discs'); check('a pick that is still being looked at is said again', 'LOOKING AT one.iso...' in m.line(), m.line()); m.E("pk.busy=false;pkSay('');render()"); m.close()
    # the app comes back to the front, and a card was pulled out meanwhile
    m = page(b, discs=ALL, resume={'t': 1, 'disc': 0}); m.go(); m.wait(60); a = (m.off('cont'), m.off('start')); m.E("__S.discs.forEach(d=>d.ok=false);sceneWake();musicWake()"); m.wait(80)
    check('back in front with the discs gone: the launcher shows it without a press', a == (False, False) and m.off('cont') and m.off('start') and 'CHOOSE DISC 1 AGAIN TO CONTINUE' in m.line(), (a, m.off('cont'), m.off('start'), m.line())); m.E("__S.discs.forEach(d=>d.ok=true);musicWake()"); m.wait(80); check('and back again', not m.off('cont') and 'LEFT OFF ON DISC 1' in m.line(), m.line()); m.close()
    # a search
    m = page(b, discs=[disc(1), disc(2), {}, disc(4)]); m.E("(v)=>{__finds=v}", [lot(False, 5)] * 4 + [lot(True, 60)]); m.go('s-discs'); m.press('find', 60); m.key('back'); m.wait(1600); a = (m.E('fd.on'), m.cur()); m.press('discs')
    check('a search asked for that ended on another page: said at the next visit', a == (False, 's-launch') and "NO MORE DISCS IN 60 FOLDERS. PICK THEM IN ANDROID'S FILE PICKER." in m.line(), (a, m.line())); m.key('back'); m.press('discs'); check('once', names(m), m.line()); m.close()
    m = page(b); m.E("(v)=>{__finds=v;__S.find={n:++__fn,asked:false};refresh()}", [lot(True, 40, FOUR)]); m.wait(700); a = m.E("[fd.msg,S.discs.every(d=>d.ok)]"); m.E("__S.discs.forEach(d=>d.ok=false);refresh()"); m.wait(60); m.press('discs')
    check('all four found at the start, then the card is pulled out: DISCS doesn\'t say FOUND', a == ['FOUND ALL FOUR DISCS IN ROMS/PSX.', True] and 'FOUND' not in m.line() and "PICK ONE IN ANDROID'S FILE PICKER" in m.line(), (a, m.line())); m.close()
    m = page(b); m.E("(v)=>{__finds=v;__S.find={n:++__fn,asked:false};refresh()}", [lot(True, 1234)]); m.wait(600); m.press('discs'); m.key('back'); w = m.line(); m.press('discs'); check('none found: still said on both pages, which it still is', 'NO KOUDELKA DISCS IN 1,234 FOLDERS.' in w and 'NO KOUDELKA DISCS IN 1,234 FOLDERS.' in m.line(), (w, m.line()))
    m.E("(v)=>{__S.discs[0]=v;refresh()}", disc(1)); m.wait(60); m.E("__S.discs[0].ok=false;refresh()"); m.wait(60); check('until a disc has come', 'NO KOUDELKA' not in m.line(), m.line()); m.close()


def g_pointer(b):
    """0.18: after a search, a pick or a copy the pointer is on a button that can be pressed"""
    def live(m, k): return m.focus() == k and m.off(k) is False
    m = page(b); m.E("(v)=>{__finds=v}", [lot(False, 5), lot(True, 40, FOUR)]); m.go('s-discs'); m.on('find'); m.key('ok'); m.wait(900); check('FIND MY DISCS found all four and is dim now: the pointer is on BACK', m.off('find') and live(m, 'dback'), (m.focus(), m.line())); m.key('ok', 120); check('and A goes to the launcher', m.cur() == 's-launch' and 'ALL FOUR DISCS READY' in m.line(), (m.cur(), m.line())); m.close()
    for name, r, d in (('none', lot(True, 40), NONE), ('two of them', lot(True, 40, FOUR[:2]), NONE), ('no more', lot(True, 40), ALL[:3] + [{}])):
        m = page(b, discs=d); m.E("(v)=>{__finds=v}", [r]); m.go('s-discs'); m.on('find'); m.key('ok'); m.wait(700); check('FIND MY DISCS found ' + name + ': it stays there', live(m, 'find') and not m.E('fd.on'), (m.focus(), m.line())); m.close()
    m = page(b); m.go('s-discs'); picks(m, 0, [f('one.iso')], beside={'/d/one.iso': FOUR[1:]}); check('PICK DISC 1 brought all four: the pointer stays on its row', live(m, 'pick0'), m.focus())
    m.E("window.__f=[];document.addEventListener('focusin',e=>__f.push(e.target.dataset.key))"); picks(m, 1, [f('two.bin')]); check('and never left it while the pick was looked at', live(m, 'pick1') and set(m.E('__f')) == {'pick1'}, (m.focus(), m.E('__f')))
    m.on('boot'); m.E("__S.discs[1].ok=__S.discs[2].ok=__S.discs[3].ok=false;refresh()"); m.wait(60); check('START GAME BOOTS goes with the discs: BACK', 'boot' not in m.keys() and live(m, 'dback'), (m.keys(), m.focus())); m.close()
    # a copy: with STOP COPYING under the pointer, then one that was there already and is done at once
    far = lambda n: f(n, path='', size=431000000); C = "__copy=JSON.stringify({name:'x.iso',at:1,of:1,done:1e8,total:431000000});__S.copy=JSON.parse(__copy);refresh()"; DONE = "([i,v])=>{__copy='';delete __S.copy;__hand(i,v,{copied:true})}"
    m = page(b, discs=[{}, disc(2), disc(3), {}]); m.go('s-discs'); picks(m, 0, [far('one.iso')]); m.key('ok', 60); m.E(C); m.wait(80); check('COPY IT: the pointer is on STOP COPYING', m.label('find') == 'STOP COPYING' and live(m, 'find'), (m.label('find'), m.focus()))
    m.E(DONE, [0, [f('one.iso', path='/copied/')]]); m.wait(700); check('copied, Disc 4 still missing: on FIND MY DISCS', m.label('find') == 'FIND MY DISCS' and live(m, 'find'), (m.label('find'), m.focus()))
    picks(m, 3, [far('four.iso')]); m.key('ok', 60); m.E(C); m.wait(80); m.E(DONE, [3, [f('four.iso', path='/copied/')]]); m.wait(700); check('the last one copied: on BACK', paths(m)[3] == 'four.iso' and m.off('find') and live(m, 'dback'), (paths(m), m.focus())); m.close()
    m = page(b); m.E("(v)=>{const q=App;window.App=new Proxy({},{get:(t,k)=>k==='copyPicked'?(s,l)=>__hand(s,[v],{copied:true}):q[k]})}", f('one.iso', path='/copied/')); m.go('s-discs'); picks(m, 0, [far('one.iso')]); m.key('ok', 600); check('a copy that was there already: the pointer is on a button, not on nothing', paths(m)[0] == 'one.iso' and 'faryes' not in m.keys() and m.focus() in m.keys() and not m.off(m.focus()), (paths(m), m.focus(), m.line()))
    picks(m, 1, [far('two.bin')]); m.press('farno', 80); check('NO: back on the row that was picked', live(m, 'pick1'), m.focus()); picks(m, 1, [far('two.bin')]); m.key('back', 80); check('and with Back', live(m, 'pick1'), m.focus()); m.close()
    # nothing had the pointer: a redraw doesn't put it anywhere
    m = page(b, discs=ALL); m.go('s-discs'); m.E("document.activeElement.blur();refresh()"); m.wait(60); check("no pointer before a redraw: none after it", m.focus() is None, m.focus()); m.close()


def on(n, out=True):
    """a disc on a card, which is out or in, as the app's state has it"""
    return dict(disc(n, not out), card=True, **({'out': True} if out else {}))
WENT, KEPT = 'THE SD CARD CAME OUT, SO THE GAME WAS CLOSED.', ' YOUR PLACE IS KEPT.'
def g_card(b):
    """0.19: discs on an SD card that's out, and the game that was closed for it"""
    r, ALL_OUT = {'t': 1, 'disc': 1, 'boot': 0}, [on(n) for n in (1, 2, 3, 4)]
    IN = '__S.discs.forEach(d=>{d.ok=true;delete d.out})'
    m = page(b, discs=ALL_OUT); m.go(); check('all four on a card that is out: the launcher says what to do', 'PUT THE SD CARD BACK, OR CHOOSE THE DISCS AGAIN' in m.line() and m.off('start') and m.label('discs') == 'CHANGE DISCS', m.line())
    m.press('discs'); check('DISCS says where they are, and FIND MY DISCS can be pressed', 'ALL FOUR DISCS ARE ON THE SD CARD, WHICH IS OUT.' in m.line() and m.off('find') is False, m.line()); check('every letter is in the font', not letters(m), letters(m)); m.close()
    for d, want in (([disc(1), on(2), disc(3), disc(4)], 'DISC 2 IS ON THE SD CARD, WHICH IS OUT.'), ([on(1), on(2), disc(3), disc(4)], 'DISCS 1 AND 2 ARE ON THE SD CARD, WHICH IS OUT.'), ([on(1, False), on(2, False), disc(3), disc(4)], None), ([disc(1, False), {}, {}, {}], None)):
        m = page(b, discs=d); m.go('s-discs'); check('DISCS: ' + (want or ('a disc gone from the device' if len(d[1]) == 0 else 'a card that is in') + ': not a word of a card'), want in m.line() if want else 'CARD' not in m.line(), m.line()); m.close()
    m = page(b, discs=[disc(1), on(2), {}, {}], resume=r); m.go(); check('CONTINUE needs the disc on it: dim, and the line says so', m.off('cont') and not m.off('start') and 'PUT THE SD CARD BACK TO CONTINUE' in m.line(), m.line())
    m.set('__S.cut={kept:true}'); check('the game was closed for it: said first, with the place', m.line().startswith(WENT + KEPT + ' PUT THE SD CARD BACK TO CONTINUE'), m.line()); check('every letter is in the font too', not letters(m), letters(m)); m.set('__S.cut={kept:false}'); check('no place kept: nothing is said of one', WENT in m.line() and KEPT not in m.line(), m.line())
    m.set('delete __S.cut;__S.discs[1].ok=true;delete __S.discs[1].out'); check('the card back: as it was', 'LEFT OFF ON DISC 2' in m.line() and 'CARD' not in m.line() and m.off('cont') is False, m.line()); m.close()
    # the pointer waits on CONTINUE for the card: START GAME was where it stood
    m = page(b, discs=ALL_OUT, resume=r); m.set('__S.cut={kept:true}'); m.go(); m.on('start'); m.E("openLauncher('cont')"); m.wait(60); f = m.focus(); m.E('refresh()'); check('closed for its card: the pointer is on CONTINUE, dim as it is, and stays there', m.off('cont') and (f, m.focus()) == ('cont', 'cont'), (f, m.focus()))
    m.set('delete __S.cut;' + IN); f = m.focus(); m.E('__calls.length=0'); m.key('ok'); check('the card back, and A: it continues', f == 'cont' and ['continueGame'] in m.calls(), (f, m.calls())); m.close()
    m = page(b, discs=ALL_OUT, resume=r); m.go(); m.on('start'); m.E("openLauncher('cont')"); m.wait(60); m.E('__calls.length=0'); m.key('ok'); check('A while the card is out: on to a row that can be pressed, and nothing else', m.focus() == 'discs' and ['continueGame'] not in m.calls(), (m.focus(), m.calls()))
    m.on('start'); m.E('openLauncher()'); m.wait(60); check('without a row named the pointer stays where it was', m.focus() == 'start', m.focus()); m.close()
    m = page(b, discs=[disc(1), disc(2, False), {}, {}], resume=r); m.go(); check('a disc gone from the device: chosen again, no word of a card', 'CHOOSE DISC 2 AGAIN TO CONTINUE' in m.line() and 'CARD' not in m.line(), m.line()); m.close()
    # FIND MY DISCS with nothing missing: put back since the page was drawn, or while it looks
    m = page(b, discs=ALL_OUT); m.go('s-discs'); m.on('find'); m.E(IN); c = m.press('find', 200); check('all four are back: said, nothing is looked for, and the pointer is on BACK', 'ALL FOUR DISCS ARE THERE.' in m.line() and not [x for x in c if x[0] == 'findDiscs'] and m.focus() == 'dback', (m.line(), c, m.focus())); m.close()
    m = page(b, discs=ALL_OUT); m.E('(v)=>{__finds=v}', [lot(False, 5)] * 40); m.go('s-discs'); m.press('find', 400); a = m.E('fd.on'); m.E(IN + ';__calls.length=0;refresh()'); m.wait(700)
    check('they come back while it looks: it ends, and says so', a and not m.E('fd.on') and ['findStop'] in m.calls() and 'ALL FOUR DISCS ARE THERE.' in m.line(), (a, m.calls(), m.line())); m.close()
    # a second search begins while the page still hears out the first (a card came in): the first is let go, the second's finds are used
    m = page(b); m.E('(v)=>{__finds=v;__S.find={n:++__fn,asked:false};refresh()}', [lot(False, 5)] * 40); m.wait(500); m.E('(v)=>{__finds=v;__S.find={n:++__fn,asked:false};refresh()}', [lot(False, 6), lot(True, 7, FOUR)]); m.wait(1200)
    check('a new search takes over from one that is still on', paths(m) == ['one.iso', 'two.bin', 'three.img', 'four.iso'] and not m.E('fd.on') and m.E('fd.n') == m.E('__fn'), (paths(m), m.E('[fd.on,fd.n,__fn]'))); m.close()


def g_looks(b):
    """every new line at every screen shape, held to menu_layout_test.py's rules"""
    from menu_layout_test import AUDIT
    kd = kit_dir(); long_ = 'Koudelka - The Long Name of a Rip (USA) (En,Fr,De) (Disc 3) (Rev 1).chd'
    for size in SIZES:
        bad = []
        def look(m, name):
            m.wait(40); z = m.E(AUDIT)
            if z: bad.append(name); print('     %s, %s: %s' % (size, name, z[:5]))
        for discs, tag in ((NONE, 'none chosen'), ([disc(n) for n in (1, 2, 3, 4)], 'all chosen')):
            m = Menu(b, state(kit=kit(kd), discs=discs), size, errs); m.go('s-discs'); look(m, 'DISCS, ' + tag)
            for name, js in (('a set beside it', "pkSay(nums([0])+' CHOSEN, AND '+nums([1,2,3])+' BESIDE IT.')"), ('named', "pkSay(nums([0,1,2])+' CHOSEN. 2 FILES NOT CHOSEN.','c',nm(%s)+' IS NOT KOUDELKA (USA): IT IS SLUS90101.')" % json.dumps(long_)), ("can't be read", "pkSay(nums([0,1,2])+' CHOSEN. 12 FILES NOT CHOSEN.','c',nm(%s)+' CAN\\'T BE READ: '+why1('This file is not a disc image (.bin, .iso or .chd).'))" % json.dumps(long_)),
                             ('no number', "pkSay('2 FILES NOT CHOSEN.','r',nm(%s)+' DOES NOT SAY WHICH DISC IT IS. PICK IT BY ITSELF.')" % json.dumps(long_)), ('no room', "pkSay('DISCS 1, 2 AND 3 CHOSEN.','c','NOT COPIED: NOT ENOUGH ROOM: 1000 MB NEEDED, 1000 MB FREE.')"),
                             ('no disc', "pkSay(nm(%s)+' IS NOT A DISC IMAGE (.CHD, .BIN, .CUE, .ISO, .IMG OR .PBP).','r')" % json.dumps(long_)), ('nothing found', "pkSay('NO KOUDELKA DISCS IN 20,000 FOLDERS (NOT ALL OF THEM). PICK THEM IN ANDROID\\'S FILE PICKER.','y')"),
                             ('found on a card', "pkSay('FOUND DISC 1'+cut(' on the SD card, in A folder with a long name/Another one with a long name/psx',48).toUpperCase()+'. STILL TO PICK: DISCS 2, 3 AND 4.')"),
                             ('looking', "pkSay('');fd.on=true;fd.dirs=12345"), ('copying', "fd.on=false;__S.copy={name:%s,at:2,of:4,done:4e8,total:7e8};__copy=JSON.stringify(__S.copy);load()" % json.dumps(long_)),
                             ('the question', "delete __S.copy;__copy='';load();__S.storage=false;load();pkSay('ALL FOUR DISCS CHOSEN.');pk.far={slot:0,files:[{name:%s,size:7e8}]}" % json.dumps(long_))):
                m.E(js + ';render()'); look(m, 'DISCS, %s: %s' % (tag, name))
            m.E("pk.far=null;__S.storage=true;load();pkSay('');render()"); m.go()
            for name, js in (('looking', "fd.on=true;fd.dirs=12345"), ('copying', "fd.on=false;__S.copy={name:%s,at:2,of:4,done:4e8,total:7e8};__copy=JSON.stringify(__S.copy);load()" % json.dumps(long_)), ('nothing found', "delete __S.copy;__copy='';load();fd.col='y';fd.msg='NO KOUDELKA DISCS IN 20,000 FOLDERS (NOT ALL OF THEM). PICK THEM IN ANDROID\\'S FILE PICKER.'")):
                m.E(js + ';render()'); look(m, 'launcher, %s: %s' % (tag, name))
            m.close()
        # 0.19: a card that's out
        m = Menu(b, state(kit=kit(kd), discs=[on(n) for n in (1, 2, 3, 4)]), size, errs); look(m, 'launcher, the discs on a card that is out'); m.go('s-discs'); look(m, 'DISCS, the same'); m.E("fd.on=true;fd.dirs=12345;render()"); look(m, 'DISCS, the same, looking')
        m.E("fd.on=false;__S.discs.forEach(d=>{d.ok=true;delete d.out});load();pkSay(ALL_THERE);render()"); look(m, 'DISCS, all there'); m.close()
        m = Menu(b, state(kit=kit(kd), discs=[disc(1), on(2), on(3), on(4)], resume={'t': 1766500000000, 'disc': 1, 'boot': 0}, cut={'kept': True}), size, errs); look(m, 'launcher, the game closed for its card')
        m.E("kitDue=()=>true;kit.busy=true;kit.err='';kit.of=0;render()"); look(m, 'the same, the pictures being made'); m.close()
        check('%s: every new line fits, every row in reach' % size, not bad, bad)


if __name__ == '__main__':
    GROUPS = {'picker': g_picker, 'copy': g_copy, 'search': g_search, 'said': g_said, 'pointer': g_pointer, 'card': g_card, 'looks': g_looks}
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-gpu'])
        for g in sys.argv[1:] or list(GROUPS): GROUPS[g](b)
        b.close()
    sys.exit(check.end(errs))
