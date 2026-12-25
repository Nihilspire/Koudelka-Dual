#!/usr/bin/env python3
"""RetroAchievements in Dual's menu (0.49, Dual Playbook 13): SETTINGS' RETROACHIEVEMENTS: ON / OFF button (until 0.2 a row in
SETTINGS > SYSTEM), the RETROACHIEVEMENTS page (on / off, LOG IN / LOG OUT, its lines for every state the app reports), the
ACHIEVEMENTS button in the pause menu (only while a set is loaded, with the count; the launcher has none from 0.14), the ACHIEVEMENTS page (groups in rc_client's order, rows that fit, status words, the d-pad: up / down a
row, BACK after the last, left / right a group, BACK to the row it was opened from), Ra.say's lines, the font handed to the
app once, and the disc hash: with RetroAchievements on, a disc the app has no hash for is read through App.raDiscRead and its
hash handed back (App.raHashDone), once a file; a read that fails is reported (App.raHashFailed) and not tried again.
Every word drawn must be in the game's font. On the game screens of the AYN Thor (640x360 CSS px) and Retroid Pocket Duo
(832x468). A stand-in for the app records what the page asks of it; the discs are made up here (nothing of any game).
   python3 menu_ra_test.py [OUTDIR for pictures]"""
import base64, hashlib, json, os, socket, struct, subprocess, sys, time
D = os.environ.get('KDROOT') or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
A = os.path.join(D, 'app', 'assets')
OUT = sys.argv[1] if len(sys.argv) > 1 else None


def disc(name, sectors=64):
    """a made-up PlayStation disc (2048-byte sectors, ISO 9660) with SYSTEM.CNF and NAME, a PS-X EXE of made-up bytes;
    and rcheevos' hash of it: MD5 of the name, then the exe's header and as many bytes as the header says"""
    S = 2048
    b16 = lambda v: struct.pack('<H', v) + struct.pack('>H', v)
    b32 = lambda v: struct.pack('<I', v) + struct.pack('>I', v)
    def rec(lba, size, ident, flags):
        r = bytes([0, 0]) + b32(lba) + b32(size) + bytes(7) + bytes([flags, 0, 0]) + b16(1) + bytes([len(ident)]) + ident
        if len(r) % 2: r += b'\0'
        return bytes([len(r)]) + r[1:]
    text = bytes((i * 37 + len(name) * 11) & 255 for i in range(5000))
    exe = (b'PS-X EXE' + bytes(20) + struct.pack('<I', len(text))).ljust(S, b'\0') + text
    cnf = ('BOOT = cdrom:\\%s;1\r\nTCB = 4\r\nEVENT = 10\r\n' % name).encode()
    ROOT, CNF, EXE = 18, 19, 20
    n_exe = (len(exe) + S - 1) // S
    root = (rec(ROOT, S, b'\0', 2) + rec(ROOT, S, b'\1', 2) + rec(CNF, len(cnf), b'SYSTEM.CNF;1', 0)
            + rec(EXE, len(exe), name.encode() + b';1', 0)).ljust(S, b'\0')
    pvd = bytearray(S); pvd[0:7] = b'\x01CD001\x01'; pvd[80:88] = b32(sectors); pvd[128:132] = b16(S); pvd[156:190] = rec(ROOT, S, b'\0', 2)
    img = bytes(16 * S) + bytes(pvd) + b'\xffCD001\x01'.ljust(S, b'\0') + root + cnf.ljust(S, b'\0') + exe.ljust(n_exe * S, b'\0')
    return img.ljust(sectors * S, b'\0'), hashlib.md5(name.encode() + exe).hexdigest()


D1, H1 = disc('SLUS_901.01')
D2, H2 = disc('SLUS_901.02')
# a made-up set: one of each kind of row, in rc_client's order (challenges, recent, almost there, not sent, locked,
# unofficial, unsupported, unlocked)
T0 = int(time.time())
def a(b, i, pts, title, desc, prog='', pct=0, t=0, typ=0, rar=0):
    return {'b': b, 'id': i, 'pts': pts, 'title': title, 'desc': desc, 'prog': prog, 'pct': pct, 'time': t, 'type': typ, 'rarity': rar, 'badge': ''}
LIST = [a(6, 11, 10, 'Hold the Line', 'Win the made-up fight without healing'),
        a(5, 12, 5, 'First Steps', 'Walk out of the first made-up room', t=T0 - 60, typ=2, rar=82.4),
        a(7, 13, 25, 'Collector', 'Pick up 600 made-up stones in all', '540/600', 90),
        a(8, 14, 1, 'Not Sent', 'An unlock the server has not taken yet', t=T0 - 30),
        a(1, 15, 50, 'A Very Long Achievement Title That Wraps Onto Two', 'A long description that goes on and on, with more words than three lines can hold on any of these screens, '
          'so it has to be cut short somewhere near the end, and then it carries on for a good while longer still, just to be sure', typ=1),
        a(1, 16, 100, 'Finale', 'Reach the made-up end', typ=3),
        a(1, 17, 10, 'Counted', 'Count to ten', '3/10', 30),
        a(4, 18, 0, 'Draft', 'Not official yet'),
        a(3, 19, 5, 'Unchecked', 'Something this app cannot check'),
        a(2, 20, 3, 'Old Win', 'An older unlock', t=T0 - 86400 * 40, rar=4.25)]
SET = {'title': 'Made Up Game', 'icon': '', 'unlocked': 3, 'total': 10, 'points': 9, 'pointsTotal': 209, 'unsupported': 1, 'list': LIST}
GROUPS = ['ACTIVE CHALLENGES', 'RECENTLY UNLOCKED', 'ALMOST THERE', 'UNLOCKED, NOT SENT YET', 'LOCKED', 'UNOFFICIAL', 'NOT CHECKED BY THIS APP', 'UNLOCKED']
RA0 = {'on': False, 'user': '', 'points': '', 'saved': '', 'state': 'none', 'err': '', 'loading': False, 'noSet': False, 'noSetWhy': '',
       'gameErr': '', 'reading': False, 'hashErr': ''}
# two made-up discs stand for Koudelka's four: the page reads every disc in the list the same way (raHashCheck loops over them)
STATE = {'version': '0.2', 'storage': True, 'folder': '/storage/emulated/0/Koudelka', 'running': True, 'gameId': 'SLUS01051',
         'discs': [{'path': '/sdcard/d1.iso', 'name': 'Made Up (Disc 1).iso', 'ok': True, 'raKey': '/sdcard/d1.iso|1|1', 'raHash': True},
                   {'path': '/sdcard/d2.iso', 'name': 'Made Up (Disc 2).iso', 'ok': True, 'raKey': '/sdcard/d2.iso|1|1', 'raHash': True}],
         'bootDisc': 0, 'inserted': 0, 'discCount': 2, 'bios': [], 'spanned': False, 'secondScreen': True, 'fastForward': False,
         'opts': {'link': True, 'layout': 0}, 'bindWait': -1, 'binds': [], 'hotkeys': [],
         'mods': [], 'card': {'exists': True, 'formatted': True, 'blocksUsed': 2, 'saves': []}, 'bezel': 'off', 'bezels': [], 'slots': [],
         'ra': RA0}
MOCK = """window.__S=%s;window.__SET=%s;window.__D=[%s,%s].map(s=>{const b=atob(s),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);return u});
window.__calls=[];window.__fail=[false,false];
const b64=u=>{let s='';for(let i=0;i<u.length;i+=8192)s+=String.fromCharCode.apply(null,u.subarray(i,i+8192));return btoa(s)};
window.App=new Proxy({},{get:(t,k)=>(...a)=>{
 if(k==='state')return JSON.stringify(window.__S);
 if(k==='raList')return JSON.stringify(window.__S.ra.on&&window.__S.ra.game?window.__SET:null);
 if(k==='raDiscSize')return window.__D[a[0]].length;
 if(k==='raDiscRead'){window.__calls.push('read'+a[0]);if(window.__fail[a[0]])return 'ERR:made-up read error';return b64(window.__D[a[0]].subarray(a[1],a[1]+a[2]))}
 if(k==='raHashDone'){window.__calls.push('done('+a.join(',')+')');window.__S.discs[a[0]].raHash=true;return}
 if(k==='raFont'){window.__calls.push('font '+String(a[0]).slice(0,22));return}
 if(k==='listDir')return '{}';
 if(k==='menuUp')return true;
 if(k==='titleMusic')return;   /* told at every redraw whether the menu music should be heard (0.14) */
window.__calls.push(k+'('+a.join(',')+')');return true}});""" % (
    json.dumps(STATE), json.dumps(SET), json.dumps(base64.b64encode(D1).decode()), json.dumps(base64.b64encode(D2).decode()))
# every string T() draws, and any with a letter the game's font hasn't got
WRAP_T = """(()=>{const o=T;window.__txt=[];window.__bad=[];window.T=function(s,c){s=String(s);__txt.push(s);
  for(const ch of s)if(ch!==' '&&!GL[ch]){__bad.push(s);break}return o(s,c)}})()"""
SIZES = [('thor-top', 640, 360, 3), ('pocketduo-top', 832, 468, 1920 / 832)]
ok_all = []
def check(name, cond, extra=''):
    ok_all.append(bool(cond)); print(('PASS ' if cond else 'FAIL ') + name, extra if not cond or extra else '', flush=True)


def main():
    from playwright.sync_api import sync_playwright
    s = socket.socket(); s.bind(('', 0)); port = s.getsockname()[1]; s.close()
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(port), '-d', A], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
    errs = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=['--disable-gpu'])
            for tag, w, h, dpr in SIZES:
                pg = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=dpr, has_touch=True).new_page()
                pg.on('pageerror', lambda e: errs.append(str(e)[:200])); pg.add_init_script(MOCK); pg.add_init_script("try{localStorage['kd.menuTour']='1'}catch(e){}")   # 0.14: the app tour seen
                pg.goto('http://127.0.0.1:%d/menu/index.html' % port); pg.wait_for_timeout(900)
                E = pg.evaluate
                E(WRAP_T)
                def calls(): return E("__calls.splice(0)")
                def ra(**kw): E("(o)=>{Object.assign(__S.ra,o);__txt.length=0;refresh()}", kw); pg.wait_for_timeout(40)
                def has(sub): return E("(s)=>__txt.some(t=>t.indexOf(s)>=0)", sub)
                def key(): return E("document.activeElement&&document.activeElement.getAttribute('data-key')")
                def click(k): E("(k)=>document.querySelector('.screen.on [data-key=\"'+k+'\"]').click()", k); pg.wait_for_timeout(40)
                def there(k): return E("(k)=>!!document.querySelector('.screen.on [data-key=\"'+k+'\"]')", k)
                # nothing drawn past the screen's sides (the list scrolls up and down, so only left and right)
                def fits(sel): return E("""(sel)=>{const W=innerWidth,bad=[];document.querySelectorAll(sel+' .t').forEach(e=>{const r=e.getBoundingClientRect();
                    if(r.width&&(r.left<-0.5||r.right>W+0.5))bad.push(Math.round(r.left)+'..'+Math.round(r.right))});return bad}""", sel)
                print('==', tag, w, 'x', h)
                font = [c for c in calls() if c.startswith('font')]
                check(tag + ' the font goes to the app once, as a PNG', font == ['font data:image/png;base64,'], font)
                # ---- SETTINGS: the button, then the page
                E("openPause();go('s-settings')"); pg.wait_for_timeout(60)
                lab = E("(()=>{var e=document.querySelector('.screen.on [data-key=ra]');return e&&e.getAttribute('aria-label')})()")
                check(tag + ' SETTINGS has RETROACHIEVEMENTS: OFF', lab == 'RETROACHIEVEMENTS: OFF', lab)
                E("document.querySelector('.screen.on [data-key=ra]').focus()"); click('ra')
                check(tag + ' a press shows the RETROACHIEVEMENTS page', E('cur()') == 's-ra')
                if OUT: os.makedirs(OUT, exist_ok=True); pg.screenshot(path='%s/ra_%s_off.png' % (OUT, tag))
                check(tag + ' its title and lines stay on the screen', not fits('#s-ra'), fits('#s-ra'))
                ra()
                check(tag + ' off: Not logged in, nothing is sent, the licence and not affiliated', has('Not logged in') and has('nothing is sent to') and has('rcheevos') and has('MIT licence') and has('affiliated'))
                check(tag + ' off: no ACHIEVEMENTS button', not there('raach'))
                calls(); click('raon'); c = calls()
                check(tag + ' ON asks the app to turn it on', 'raOn(true)' in c, c)
                click('ralogin'); c = calls()
                check(tag + ' LOG IN opens the app\'s own login box (App.raLogin)', c == ['raLogin()'], c)
                ra(on=True, state='busy', saved='SomePlayer')
                check(tag + ' logging in: the button says LOGGING IN... and is dim', has('Logging in as SomePlayer...') and has('LOGGING IN...')
                      and E("document.querySelector('#s-ra [data-key=ralogin]').classList.contains('off')"))
                ra(state='failed', err='Invalid user/password combination. Please try again.')
                check(tag + ' a failed login says why', has('Could not log in: Invalid') and there('ralogin') and not there('raagain') and not there('ralogout'))
                ra(state='failed', err='No response', saved='SomePlayer', kept=True); check(tag + ' a kept log-in with no network: TRY AGAIN and LOG OUT, not the password again', there('raagain') and there('ralogout') and not there('ralogin') and has('Your log-in is kept'))
                calls(); click('raagain'); c = calls(); check(tag + ' TRY AGAIN', c == ['raOn(true)'], c); ra(state='busy'); check(tag + ' while it tries: LOGGING IN..., nothing to press', there('ralogin') and not there('raagain') and not there('ralogout'))
                ra(on=False, state='none'); check(tag + ' off: the kept log-in can be put away', there('ralogout') and not there('raagain') and has('Your log-in is kept: SomePlayer')); ra(on=True, kept=False)
                ra(state='in', user='SomePlayer', points='1234', reading=True)
                check(tag + ' logged in: name and points, LOG OUT; reading the disc', has('Logged in as SomePlayer, 1234') and there('ralogout') and has('Reading the disc...'))
                ra(reading=False, hashErr='Could not find the game\'s boot file on this disc.')
                check(tag + ' a disc that could not be read says why', has('Could not read the disc: Could'))
                ra(hashErr='', loading=True)
                check(tag + ' fetching the set', has('Fetching the achievements...'))
                ra(loading=False, noSet=True, noSetWhy='No achievements for this disc on RetroAchievements.org.')
                check(tag + ' no set: says so', has('No achievements for this disc'))
                ra(noSet=False, gameErr='timeout')
                check(tag + ' a failed fetch: says why', has('No achievements this game: timeout'))
                ra(gameErr='', game='Made Up Game', unlocked='3', total='10')
                check(tag + ' a set: its title and count, softcore only and what is sent, an Achievements row',
                      has('Made Up Game: 3 of 10 unlocked') and has('Softcore only.') and there('raach'))
                check(tag + ' every word on the page is in the game\'s font', not E('__bad'), E('__bad')[:3])
                E("raSay('Logged in as SomePlayer')"); pg.wait_for_timeout(30)
                check(tag + ' Ra.say on this page: its first line', E('raMsg') == 'Logged in as SomePlayer')
                if OUT: pg.screenshot(path='%s/ra_%s_on.png' % (OUT, tag))
                calls(); click('ralogout'); c = calls()
                check(tag + ' LOG OUT', c == ['raLogout()'], c)
                E("back()"); pg.wait_for_timeout(60)
                check(tag + ' BACK: SETTINGS, on the RETROACHIEVEMENTS button', E('cur()') == 's-settings' and key() == 'ra', key())
                # ---- the buttons that open ACHIEVEMENTS: only while a set is loaded
                E("openPause()"); pg.wait_for_timeout(60)
                lab = E("(()=>{var e=document.querySelector('.screen.on [data-key=pach]');return e&&e.getAttribute('aria-label')})()")
                check(tag + ' pause menu: ACHIEVEMENTS: 3/10 with a set', lab == 'ACHIEVEMENTS: 3/10' and has('3/10'), lab)
                E("__S.running=true;openLauncher()"); pg.wait_for_timeout(60)
                check(tag + ' launcher: no ACHIEVEMENTS (0.14: the pause menu and SETTINGS > RETROACHIEVEMENTS have it)', not there('lach') and there('settings'))
                ra(game='')
                E("openPause()"); pg.wait_for_timeout(60)
                check(tag + ' no set: no ACHIEVEMENTS button', not there('pach'))
                ra(on=False, game='Made Up Game')
                check(tag + ' RetroAchievements off: no ACHIEVEMENTS button', not there('pach'))
                ra(on=True)
                E("openPause()"); pg.wait_for_timeout(60)
                E("document.querySelector('.screen.on [data-key=pach]').focus()"); click('pach'); pg.wait_for_timeout(60)
                # ---- the ACHIEVEMENTS page
                check(tag + ' OPEN shows ACHIEVEMENTS, the first row picked', E('cur()') == 's-ach' and key() == 'ach11', key())
                if OUT: pg.screenshot(path='%s/ach_%s.png' % (OUT, tag))
                heads = E("[].map.call(document.querySelectorAll('#s-ach .ahd'),e=>e.querySelectorAll('.t')[0].children.length)")
                check(tag + ' one heading a group, in rc_client\'s order', len(heads) == len(GROUPS) and has('NOT CHECKED BY THIS APP') and has('UNLOCKED, NOT SENT YET'), heads)
                check(tag + ' the set\'s line: title, unlocked, points, softcore', has('Made Up Game: 3 of 10 unlocked, 9 of') and has('softcore'))
                check(tag + ' rows and words stay on the screen', not fits('#s-ach'), fits('#s-ach'))
                over = E("[].filter.call(document.querySelectorAll('#s-ach .arow'),r=>r.scrollWidth>r.clientWidth+1).length")
                check(tag + ' no row is wider than the list', over == 0, over)
                check(tag + ' status words: progress, missable, win condition, unlock date, rarity, can\'t check',
                      has('PROGRESS 540/600') and has('MISSABLE') and has('WIN CONDITION') and has('UNLOCKED ') and has('82% OF PLAYERS HAVE IT')
                      and has('4.3% OF PLAYERS HAVE IT') and has('THIS APP CAN\'T CHECK IT') and has('1 POINT') and not has('1 POINTS'))
                check(tag + ' a long title takes two lines, a long description three ending in ..', has('A Very Long') and has('..'))
                bars = E("[].map.call(document.querySelectorAll('#s-ach .bar i'),e=>e.style.width)")
                check(tag + ' a bar for each counted one not won yet', bars == ['90%', '30%'], bars)
                check(tag + ' every word on the page is in the game\'s font', not E('__bad'), E('__bad')[:3])
                E("navKey('down')"); d1 = key()
                E("navKey('right')"); r1 = key()
                E("navKey('right')"); r2 = key()
                E("navKey('down')"); E("navKey('down')"); E("navKey('left')"); l1 = key()
                E("navKey('left')"); l2 = key()
                check(tag + ' d-pad: down a row, right to the next group, left to the group\'s first, then the group before',
                      (d1, r1, r2, l1, l2) == ('ach12', 'ach13', 'ach14', 'ach15', 'ach14'), (d1, r1, r2, l1, l2))
                E("document.querySelector('#s-ach [data-key=ach20]').focus();navKey('down')")
                check(tag + ' down after the last row: BACK', key() == 'achback', key())
                E("navKey('down')")
                check(tag + ' and on to the first row again', key() == 'ach11', key())
                E("document.querySelector('#s-ach [data-key=ach20]').focus();navKey('right')")
                check(tag + ' right from the last group: BACK', key() == 'achback', key())
                vis = E("(()=>{const e=document.querySelector('#s-ach [data-key=ach20]');e.focus();achShow(e);const r=e.getBoundingClientRect(),l=document.querySelector('#s-ach .scroll>.in').getBoundingClientRect();return r.top>=l.top-1&&r.bottom<=l.bottom+1})()")
                check(tag + ' the picked row is scrolled into view', vis)
                E("back()"); pg.wait_for_timeout(60)
                check(tag + ' BACK: the pause menu, on the ACHIEVEMENTS row', E('cur()') == 's-pause' and key() == 'pach', key())
                E("__SET_save=__SET;__SET=null;openAch()"); pg.wait_for_timeout(60)
                check(tag + ' no list from the app: says so', has('No achievements loaded'))
                E("__SET=__SET_save;back()"); pg.wait_for_timeout(40)
                calls(); E("raSay('Logged out')")
                check(tag + ' Ra.say elsewhere: a toast', calls() == ['toast(Logged out)'])
                # ---- the disc hash
                calls()
                E("__S.discs[0].raHash=false;__S.discs[1].raHash=false;__S.ra.on=false;refresh()"); pg.wait_for_timeout(150)
                check(tag + ' RetroAchievements off: no disc is read', not calls())
                E("__S.ra.on=true;raHashNow()"); pg.wait_for_timeout(600)
                c = calls(); done = [x for x in c if x.startswith('done')]
                check(tag + ' on: both discs read through the app, their hashes handed back with their keys',
                      done == ['done(0,/sdcard/d1.iso|1|1,%s)' % H1, 'done(1,/sdcard/d2.iso|1|1,%s)' % H2], done)
                E("refresh()"); pg.wait_for_timeout(200)
                check(tag + ' a disc with a hash is not read again', not [x for x in calls() if x.startswith('read')])
                E("__S.discs[1].raHash=false;__S.discs[1].raKey='/sdcard/d2b.iso|1|2';__fail[1]=true;refresh()"); pg.wait_for_timeout(300)
                c = [x for x in calls() if not x.startswith('read')]
                check(tag + ' a read that fails is reported with why', c == ['raHashFailed(1,/sdcard/d2b.iso|1|2,made-up read error)'], c)
                E("refresh()"); pg.wait_for_timeout(200)
                check(tag + ' and not tried again', not calls())
                E("__S.discs[1].raKey='/sdcard/d2c.iso|1|3';__fail[1]=false;refresh()"); pg.wait_for_timeout(300)
                c = [x for x in calls() if x.startswith('done')]
                check(tag + ' a new file in that slot is read', c == ['done(1,/sdcard/d2c.iso|1|3,%s)' % H2], c)
                pg.context.close()
            b.close()
    finally:
        srv.kill()
    check('no page errors', not errs, errs[:2])
    print('ALL PASS' if all(ok_all) else '%d FAILED' % ok_all.count(False))
    sys.exit(0 if all(ok_all) else 1)


main()
