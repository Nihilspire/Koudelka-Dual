#!/usr/bin/env python3
"""SAVE STATES in Dual's menu (Xenogears Dual 0.48's test, for Koudelka Dual 0.2), against the Dual Playbook's save state standard
(12-save-states.md): four cards, tap then tap again, one armed button at a time, BACK or 3 s disarms, the
line under the cards, the messages after a save or a load, pictures in the game's 4:3 (a used slot without one shows a striped
frame, no logo: nothing of the game ships), the pause menu's one SAVE STATES row, and
the launcher's LOAD STATE (SAVE dim, a load starts the game from the slot). On the game screens of the AYN Thor (640x360 CSS px)
and Retroid Pocket Duo (832x468): the cards fit without scrolling and the d-pad reaches every button.
A stand-in for the app records what the page asks of it.
   python3 menu_states_test.py [OUTDIR for pictures]"""
import base64, io, json, os, socket, subprocess, sys, time
D = os.environ.get('KDROOT') or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
A = os.path.join(D, 'app', 'assets')
OUT = sys.argv[1] if len(sys.argv) > 1 else None
from PIL import Image
def pic(w, h, col):
    b = io.BytesIO(); Image.new('RGB', (w, h), col).save(b, 'PNG'); return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()
T0 = time.time() * 1000
# slot 1 and 2: 4:3 pictures (Koudelka Dual 0.2 has no Widescreen, so every picture is 4:3), 3: used but no picture, 4: empty
SLOTS = [{'t': T0 - 60e3, 'img': pic(192, 144, (40, 90, 160)), 'w': 192, 'h': 144}, {'t': T0 - 86400e3, 'img': pic(192, 144, (150, 60, 40)), 'w': 192, 'h': 144},
         {'t': T0 - 5 * 86400e3, 'img': '', 'w': 0, 'h': 0}, {'t': 0, 'img': '', 'w': 0, 'h': 0}]
STATE = {'version': '0.2', 'storage': True, 'folder': '/storage/emulated/0/Koudelka', 'running': True, 'gameId': 'SLUS01051',
         'discs': [{'path': '/sdcard/d%d.chd' % n, 'name': 'Koudelka (USA) (Disc %d).chd' % n, 'ok': True} for n in (1, 2, 3, 4)],
         'bootDisc': 0, 'inserted': 0, 'discCount': 4, 'bios': [], 'spanned': False, 'secondScreen': True, 'fastForward': False,
         'opts': {'link': True, 'hires': True, 'layout': 0}, 'bindWait': -1, 'binds': [], 'hotkeys': [],
         'mods': [], 'card': {'exists': True, 'formatted': True, 'blocksUsed': 2, 'saves': []}, 'bezel': 'window', 'bezels': [], 'slots': SLOTS}
MOCK = ("window.__S=%s;window.__calls=[];window.App=new Proxy({},{get:(t,k)=>(...a)=>{if(k==='state')return JSON.stringify(window.__S);"
        "if(['saveState','loadState','startFromSlot','resume'].indexOf(k)>=0)window.__calls.push(k+'('+a.join(',')+')');if(k==='listDir')return '{}';return true;}});") % json.dumps(STATE)
SIZES = [('thor-top', 640, 360, 3), ('pocketduo-top', 832, 468, 1920 / 832)]
ok_all = []
def check(name, cond, extra=''):
    ok_all.append(bool(cond)); print(('PASS ' if cond else 'FAIL ') + name, extra, flush=True)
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
                pg.goto('http://127.0.0.1:%d/menu/index.html' % port); pg.wait_for_timeout(800)
                E = pg.evaluate
                def tap(key): E("(k)=>document.querySelector('#s-states [data-key='+k+']').click()", key); pg.wait_for_timeout(30)
                def again(key): pg.wait_for_timeout(380); tap(key)   # 0.14: the second tap counts from 350 ms on
                def label(key): return E("(k)=>{var e=document.querySelector('#s-states [data-key='+k+']');return e?[e.classList.contains('warn'),e.classList.contains('off')]:null}", key)
                def calls(): c = E("__calls.splice(0)"); return c
                print('==', tag, w, 'x', h)
                # ---- the pause menu: one row, nothing of the old list
                E("openPause()"); pg.wait_for_timeout(200)
                keys = E("[].slice.call(document.querySelectorAll('#s-pause [data-key]')).map(e=>e.getAttribute('data-key'))")
                check(tag + ' pause: one SAVE STATES row (OPEN), no QUICK, slot or DEL buttons', 'states' in keys and not [k for k in keys if k[:2] in ('sv', 'ld', 'de', 'dg')], keys[:6])
                E("openStates()"); pg.wait_for_timeout(250)
                if OUT: os.makedirs(OUT, exist_ok=True); pg.screenshot(path='%s/states_%s.png' % (OUT, tag))
                # ---- fit: no scrolling, nothing clipped, inside the screen
                fit = E("""()=>{var W=innerWidth,H=innerHeight,bad=[];document.querySelectorAll('#s-states .card, #s-states .nav, #s-states .stmsg').forEach(function(e){var r=e.getBoundingClientRect();
                  if(r.left<-0.5||r.top<-0.5||r.right>W+0.5||r.bottom>H+0.5)bad.push((e.getAttribute('data-key')||e.className)+' '+Math.round(r.right)+','+Math.round(r.bottom))});
                  var cards=document.querySelectorAll('#s-states .card');[].forEach.call(cards,function(c){if(c.scrollHeight>c.clientHeight+1||c.scrollWidth>c.clientWidth+1)bad.push('card overflow '+c.scrollWidth+'x'+c.scrollHeight+' in '+c.clientWidth+'x'+c.clientHeight)});
                  var g=document.querySelector('#s-states .cards');if(g.scrollHeight>g.clientHeight+1)bad.push('grid overflow');
                  return {bad:bad,cols:getComputedStyle(g).gridTemplateColumns.split(' ').length}}""")
                check(tag + ' the four cards fit without scrolling or clipping', not fit['bad'] and fit['cols'] == 2, fit)
                # ---- pictures: own shape, the dimmed logo for a used slot without one, EMPTY for an empty one
                ar = E("[1,2,3,4].map(n=>{var c=document.querySelectorAll('#s-states .card')[n-1].querySelector('.pic'),r=c.getBoundingClientRect();return [Math.round(r.width/r.height*100)/100,c.className]})")
                check(tag + ' every slot is 4:3, the game\'s shape, with a picture or not', all(abs(a[0] - 4 / 3) < 0.08 for a in ar), ar)
                check(tag + ' slot 3 (no picture) shows the striped frame, slot 4 is an EMPTY frame', 'nopic' in ar[2][1] and 'empty' in ar[3][1])
                img_ok = E("[].slice.call(document.querySelectorAll('#s-states .pic img')).map(i=>i.naturalWidth)")
                check(tag + ' the two pictures load', img_ok == [192, 192], img_ok)
                # ---- d-pad: every button from the first focus, by the four directions
                reach = E("""()=>{var seen={},q=[document.activeElement],dirs=['up','down','left','right'];
                  while(q.length){var e=q.shift(),k=e&&e.getAttribute&&e.getAttribute('data-key');if(!k||seen[k])continue;seen[k]=1;
                    dirs.forEach(function(d){e.focus();navKey(d);if(document.activeElement!==e)q.push(document.activeElement)})}
                  return Object.keys(seen).sort()}""")
                want = sorted(['ss1', 'ss2', 'ss3', 'ss4', 'sl1', 'sl2', 'sl3', 'stback'])
                check(tag + ' the d-pad reaches all eight buttons and BACK (slot 4 LOAD is dim: not a stop)', reach == want, reach)
                E("document.querySelector('#s-states [data-key=ss1]').focus();navKey('down')")
                check(tag + ' down from SLOT 1 SAVE goes to SLOT 3 SAVE', E("document.activeElement.getAttribute('data-key')") == 'ss3')
                # ---- the rules
                calls()
                tap('ss4'); check(tag + ' SAVE on an empty slot saves at once', calls() == ['saveState(4)'] and E('stArm') is None)
                tap('ss1'); c = calls()
                check(tag + ' SAVE on a used slot arms: SURE? in the warning colour, the line says so, nothing saved',
                      not c and label('ss1') == [True, False] and E('stMsg') == 'Tap again to save over slot 1.', (c, E('stMsg')))
                tap('ss1'); check(tag + ' a double tap isn\'t an answer', not calls() and label('ss1') == [True, False])
                again('ss1'); check(tag + ' a second tap saves over it', calls() == ['saveState(1)'] and E('stArm') is None and label('ss1') == [False, False])
                tap('sl2'); check(tag + ' LOAD arms first', not calls() and label('sl2') == [True, False] and E('stMsg') == 'Tap again to load slot 2. Play since then is lost.')
                tap('ss3'); check(tag + ' another button disarms it and counts as its own first tap', not calls() and label('sl2') == [False, False] and label('ss3') == [True, False]
                                  and E('stMsg') == 'Tap again to save over slot 3.')
                tap('sl2'); again('sl2'); check(tag + ' LOAD, second tap: loads (game running)', calls() == ['loadState(2)'])
                tap('sl1'); E("back()"); pg.wait_for_timeout(50)
                check(tag + ' BACK clears the arm and stays on the page', E('stArm') is None and E('cur()') == 's-states' and E('stMsg') == '')
                tap('sl1'); pg.wait_for_timeout(3150)
                check(tag + ' 3 s with no tap clears the arm', E('stArm') is None and label('sl1') == [False, False] and E('stMsg') == '')
                check(tag + ' LOAD on an empty slot is dim and does nothing', label('sl4') == [False, True] and (tap('sl4') or True) and not calls() and E('stArm') is None)
                E("stateDone(1,true,'save')"); pg.wait_for_timeout(50)
                check(tag + ' after a save: SAVED TO SLOT 1, the page stays', E('stMsg') == 'SAVED TO SLOT 1' and E('cur()') == 's-states')
                E("stateDone(2,false,'load')"); pg.wait_for_timeout(50); a = E('stMsg')
                E("stateDone(2,false,'save')"); pg.wait_for_timeout(50)
                b_ = E('stMsg'); E("stateDone(2,false,'load','PICK DISC 3 FIRST')"); pg.wait_for_timeout(50)
                check(tag + ' failures: LOAD FAILED, SAVE FAILED, or why (PICK DISC 3 FIRST)', a == 'LOAD FAILED' and b_ == 'SAVE FAILED' and E('stMsg') == 'PICK DISC 3 FIRST', (a, b_, E('stMsg')))
                if OUT:
                    tap('ss2'); pg.wait_for_timeout(50); pg.screenshot(path='%s/states_%s_armed.png' % (OUT, tag)); E("back()")
                E("back()"); pg.wait_for_timeout(100)
                check(tag + ' BACK with nothing armed goes back to the pause menu', E('cur()') == 's-pause')
                # ---- the launcher (0.3: SAVE STATES, as Portrait of Ruin 0.35's; until 0.2 LOAD STATE): SAVE dim, a load starts the game from the slot
                E("__S.running=false;openLauncher()"); pg.wait_for_timeout(200)
                ls = E("(()=>{var e=document.querySelector('#s-launch [data-key=states]');if(!e)return null;var r=e.getBoundingClientRect();return [e.classList.contains('off'),r.bottom<=innerHeight+0.5]})()")
                check(tag + ' launcher: SAVE STATES there, on screen, not dim with slots saved', ls == [False, True], ls)
                E("document.querySelector('#s-launch [data-key=states]').click()"); pg.wait_for_timeout(200)
                dims = [label('ss%d' % n) for n in (1, 2, 3, 4)]
                check(tag + ' from the launcher SAVE is dim on every card', all(d == [False, True] for d in dims), dims)
                tap('sl1'); again('sl1'); check(tag + ' from the launcher a load starts the game from that slot', calls() == ['startFromSlot(1)'])
                if OUT: pg.screenshot(path='%s/states_%s_launcher.png' % (OUT, tag))
                E("back()"); E("__S.slots=[{t:0},{t:0},{t:0},{t:0}];refresh()"); pg.wait_for_timeout(100)
                check(tag + ' launcher: SAVE STATES dim with no slot saved', E("document.querySelector('#s-launch [data-key=states]').classList.contains('off')"))
                pg.context.close()
            b.close()
    finally:
        srv.kill()
    check('no page errors', not errs, errs[:2])
    print('ALL PASS' if all(ok_all) else '%d FAILED' % ok_all.count(False))
main()
