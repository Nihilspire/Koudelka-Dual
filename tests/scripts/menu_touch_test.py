#!/usr/bin/env python3
"""Touch targets in Dual's menu (app/assets/menu) match the usual standard: every tappable thing (.nav, and the text fields) can be hit anywhere in a
48 x 48 CSS px area around its middle (Material's 48 dp; CSS px = dp in Android's WebView; Apple asks 44 pt, WCAG 2.5.8 at least 24),
or its own box if that is bigger, and nowhere in that area does a tap land on another control.
Checked by tapping (elementFromPoint) a 7 x 7 grid over each control's area, on every screen: the launcher (game on, and off), DISCS,
SETTINGS and each page it opens (PICTURE, GAMEPLAY, LINK PANEL, CONTROLS, CONTROLLER BUTTONS with a hotkey waiting, MEMORY CARD and its question, SYSTEM,
RETROACHIEVEMENTS, LICENCES, PLAYTEST CODES, SIGNED CARDS), MODS with codes, the pause menu (with LINK PANEL), save states, the file picker; on the game screens of the AYN Thor (640x360 CSS px)
and Retroid Pocket Duo (832x468). From 0.3 the pages are Portrait of Ruin 0.35's standard layout (Dual Playbook 05), scrolling in
`.std .body` where they don't fit; until 0.2, SETTINGS' five tabs.
Prints each screen's smallest target and any control a neighbour steals taps from.
   python3 menu_touch_test.py"""
import json, os, socket, subprocess, sys, time
D = os.environ.get('KDROOT') or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
A = os.path.join(D, 'app', 'assets')
T0 = time.time() * 1000
# Koudelka Dual 0.3: four discs (the launcher's longest list), GameShark mods, no Widescreen, analog mods or 3D maps; the standard layout
STATE = {'version': '0.3', 'storage': True, 'folder': '/storage/emulated/0/Koudelka', 'running': True, 'gameId': 'SLUS01051',
         'discs': [{'path': '/sdcard/d%d.chd' % n, 'name': 'Koudelka (USA) (Disc %d).chd' % n, 'ok': True} for n in (1, 2, 3, 4)],
         'bootDisc': 0, 'inserted': 0, 'discCount': 4, 'bios': [], 'spanned': False, 'secondScreen': True, 'linkOnPhone': False, 'fastForward': False, 'panel': True,
         'resume': {'disc': 0, 't': T0 - 7200e3},
         'controller': True,
         'canSwap': True, 'cards': 3, 'codes': {'hp': True, 'foes': False, 'steps': False}, 'importing': False, 'bindMsg': '',
         'combos': [{'i': i - 1, 'name': n, 'key': k} for i, (n, k) in enumerate((('Combo key', 'L3'), ('Save slot 1', 'L3 & L1'), ('Load slot 1', 'L3 & L2'), ('Fast forward', 'L3 & R1'), ('Rewind', 'L3 & X')))],
         'opts': {'devUnlock': True, 'screen': 0, 'rewind': True, 'overclock': True, 'showFps': False, 'scene': True, 'showAtStart': True, 'touchMode': 0, 'stickMode': 0, 'stickDpad': True, 'smooth': True, 'integer': False, 'hires': True, 'hleBios': False,
                  'link': True, 'swapScreens': False, 'muted': False, 'resume': True, 'opacity': 55, 'padType': 2, 'stickThreshold': 40, 'layout': 0},
         'bindWait': 101,
         # all 16 PlayStation buttons (MainActivity's BIND_NAMES), as CONTROLLER BUTTONS shows them
         'binds': [{'bit': b, 'name': n, 'key': k} for b, (n, k) in enumerate((('Cross', 'A'), ('Circle', 'B'), ('Square', 'X'), ('Triangle', 'Y'), ('L1', 'L1'), ('R1', 'R1'),
                   ('L2', 'L2'), ('R2', 'R2'), ('L3', 'THUMBL'), ('R3', 'THUMBR'), ('Start', 'START'), ('Select', 'SELECT'), ('Up', 'DPAD UP'), ('Down', 'DPAD DOWN'),
                   ('Left', 'DPAD LEFT'), ('Right', 'DPAD RIGHT')))],
         'hotkeys': [{'i': i, 'name': n, 'key': k} for i, (n, k) in enumerate((('Quick save', 'F5'), ('Quick load', 'F7'), ('Fast forward', 'TAB'), ('Link panel', 'F4'), ('Pause menu', 'ESCAPE'), ('Swap screens', ''), ('Rewind', '')))],
         'mods': [{'id': 'g%d' % i, 'name': n, 'group': '', 'on': i % 2 == 0, 'removable': True}
                  for i, n in enumerate(('Infinite MP', 'Infinite items and ammunition', 'Made-up code 3', 'Made-up code 4', 'Made-up code 5', 'Made-up code 6', 'Made-up code 7'))],
         'card': {'exists': True, 'formatted': True, 'blocksUsed': 2, 'saves': []}, 'bezel': 'window', 'bezels': ['Gold frame.png', 'Retro TV.png'],
         'slots': [{'t': T0 - 3600e3 * k, 'img': ''} for k in range(1, 5)], 'quick': {'t': T0 - 60e3, 'img': ''}}
LIST = {'path': '/storage/emulated/0/Koudelka', 'parent': '/storage/emulated/0',
        'entries': [{'name': 'bezels', 'dir': True}, {'name': 'states', 'dir': True}] + [{'name': 'Koudelka (USA) (Disc %d).chd' % i, 'disc': True, 'size': 680000000} for i in (1, 2, 3, 4)]
                   + [{'name': 'Other game %d.chd' % i, 'disc': True, 'size': 400000000 + i} for i in range(6)]}
CARDS = [{'ts': i, 'date': 'DEC %d 2026' % i, 'at': '12:30', 'v': 19, 't': 68400, 'p': [[0, 'Made One', 60], [1, 'Made Two', 60], [2, 'Made Three', 59]], 'n': {'story': [50, 52], 'boss': [18, 20], 'items': [79, 99], 'rooms': [87, 92]},
          'all': 87, 'areas': [], 'dev': False, 's': [[[10, 10], [60, 60]]], 'u': 1} for i in (3, 2, 1)]
MOCK = ("try{localStorage['kd.menuTour']='1'}catch(e){};window.__C=%s;window.__S=%s;window.__L=%s;window.App=new Proxy({},{get:(t,k)=>(...a)=>{if(k==='state')return JSON.stringify(window.__S);"
        "if(k==='cards')return JSON.stringify(window.__C);if(k==='licence')return 'Made up. '.repeat(900);if(k==='listDir')return JSON.stringify(window.__L);if(k==='diagnostics')return 'Koudelka Dual';return true;}});") % (json.dumps(CARDS), json.dumps(STATE), json.dumps(LIST))
# a 7 x 7 grid over each control's target (its box widened to 48 x 48 around its middle); which control a tap there lands on
PROBE = """(W)=>{var out=[],nav=[].slice.call(document.querySelectorAll('.screen.on .nav, .screen.on input')).filter(function(e){var r=e.getBoundingClientRect();var s=getComputedStyle(e);return r.width>1&&r.height>1&&s.visibility!=='hidden'&&s.pointerEvents!=='none'});   /* not a greyed-out one (.off): it takes no taps */
  var vw=innerWidth,vh=innerHeight;
  /* the control a tap at t goes to: a .nav, or a text field (itself, or the label round it, which focuses it) */
  function hit(t){if(!t||!t.closest)return null;var c=t.closest('.nav');if(c)return c;if(t.tagName==='INPUT')return t;var l=t.closest('label');return l&&l.querySelector('input')}
  nav.forEach(function(e){var r=e.getBoundingClientRect(),w=Math.max(r.width,W),h=Math.max(r.height,W),cx=r.left+r.width/2,cy=r.top+r.height/2,own=0,other=0,none=0,thief='',n=0;
   /* what can be seen of it: the screen, and the panel it scrolls in; a control scrolled out of sight is measured when it is in view */
   var sc=e.closest('.scroll>.in, .std .body'),v=sc?sc.getBoundingClientRect():{left:0,top:0,right:vw,bottom:vh};
   var L=Math.max(0,v.left),Tp=Math.max(0,v.top),Rt=Math.min(vw,v.right),B=Math.min(vh,v.bottom);
   if(cy<Tp||cy>B)return;
   /* 1.5 px in from the area's edges: two controls side by side share their edge, which the browser gives to one of them */
   for(var i=0;i<7;i++)for(var j=0;j<7;j++){var x=cx-w/2+1.5+(w-3)*i/6,y=cy-h/2+1.5+(h-3)*j/6;if(x<L||y<Tp||x>=Rt||y>=B)continue;n++;
    var t=document.elementFromPoint(x,y),c=hit(t);if(c===e)own++;else if(c){other++;thief=thief||c.getAttribute('data-key')||c.id}else none++}
   out.push({key:e.getAttribute('data-key')||e.id,w:Math.round(r.width),h:Math.round(r.height),own:own,other:other,none:none,n:n,thief:thief})});return out}"""
SCREENS = [('launcher', "show('s-launch');render()"), ('settings', "go('s-settings')"), ('picture', "go('s-picture')"), ('gameplay', "go('s-game')"), ('link-panel', "go('s-link')"), ('playtest-codes', "go('s-dev')"), ('signed-cards', "openCards()"),
           ('licences', "go('s-lic')"), ('controls', "go('s-controls')"),
           ('controller-buttons', "go('s-buttons')"), ('memory-card', "go('s-card')"), ('replace-save', "importAsk()"), ('not-replaced', "importNo()"), ('system', "go('s-system')"), ('retroachievements', "openRa()"),
           ('mods', "go('s-mods')"), ('pause', "openPause()"), ('save-states', "openStates()"), ('files', "pickDisc(0)"),
           ('launcher-no-game', "__S.running=false;openLauncher()"), ('discs', "go('s-discs')"), ('save-states-launcher', "openLauncher();openStates()")]
SC = ".screen.on .scroll>.in, .screen.on.std .body"   # what scrolls: the old windows, and a standard page's column
# The game screens of two dual-screen handhelds, no phone's: the AYN Thor's top screen (1920x1080 at
# dpr 3, as its lower one in link_end_test.py) and the Retroid Pocket Duo's (832x468 CSS, as the reel's pause menu showed it)
SIZES = [('thor-top', 640, 360, 3), ('pocketduo-top', 832, 468, 1920 / 832)]
def main():
    from playwright.sync_api import sync_playwright
    s = socket.socket(); s.bind(('', 0)); port = s.getsockname()[1]; s.close()
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(port), '-d', A], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
    bad = 0; errs = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=['--disable-gpu'])
            for tag, w, h, dpr in SIZES:
                pg = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=dpr, has_touch=True).new_page()
                pg.on('pageerror', lambda e: errs.append(str(e)[:200])); pg.add_init_script(MOCK)
                pg.goto('http://127.0.0.1:%d/menu/index.html' % port); pg.wait_for_timeout(800)
                for name, js in SCREENS:
                    pg.evaluate(js); pg.wait_for_timeout(250)
                    # scroll each scrolling panel through, so every control is probed while it is on screen
                    seen = {}
                    for step in range(40):   # CONTROLLER BUTTONS on the Thor: 22 controls in a short column
                        for r in pg.evaluate(PROBE, 48):
                            k = r['key']; old = seen.get(k)
                            if not old or r['n'] > old['n'] or (r['n'] == old['n'] and r['other'] < old['other']): seen[k] = r
                        more = pg.evaluate("()=>{var s=document.querySelector('%s');if(!s||s.scrollTop+s.clientHeight>=s.scrollHeight-1)return false;s.scrollTop+=s.clientHeight*0.6;return true}" % SC)
                        if not more: break
                        pg.wait_for_timeout(80)
                    pg.evaluate("()=>{var s=document.querySelector('%s');if(s)s.scrollTop=0}" % SC)
                    rows = list(seen.values()); small = [r for r in rows if r['own'] < r['n']]; steal = [r for r in rows if r['other']]
                    worst = min(rows, key=lambda r: r['own'] / max(1, r['n'])) if rows else None
                    ok = not steal and not small; bad += 0 if ok else 1
                    print('%s %-24s %s controls %2d, smallest box %sx%s; all of the 48 px area theirs: %d of %d%s' % ('PASS' if ok else 'FAIL', name, tag, len(rows),
                          min((r['w'] for r in rows), default=0), min((r['h'] for r in rows), default=0), len(rows) - len(small), len(rows),
                          '' if ok else '; e.g. ' + ', '.join('%s %dx%d own %d/%d other %d (%s)' % (r['key'], r['w'], r['h'], r['own'], r['n'], r['other'], r['thief']) for r in (steal or small)[:4])), flush=True)
                if tag == SIZES[0][0]:
                    # 0.9 (Dual Playbook 05): TOUCH OPACITY starts at 70% with nothing saved, and runs 20% to 100%
                    row = "(()=>{go('s-controls');var e=document.querySelector('.screen.on [data-key=\"op\"]');return e?[(e.getAttribute('aria-label')||'')+' '+(e.dataset.note||''),e.getAttribute('onclick')||'']:null})()"
                    pg.evaluate("delete __S.opts.opacity;refresh()"); pg.wait_for_timeout(200); r70 = pg.evaluate(row)
                    pg.evaluate("__S.opts.opacity=100;refresh()"); pg.wait_for_timeout(200); r100 = pg.evaluate(row)
                    ok = bool(r70 and r100) and '70%' in r70[0] and "'opacity',75" in r70[1] and '100%' in r100[0] and "'opacity',20" in r100[1] and '20% to 100%' in ' '.join(r70)
                    bad += 0 if ok else 1
                    print('%s TOUCH OPACITY: 70%% with nothing saved, 100%% goes round to 20%%' % ('PASS' if ok else 'FAIL'), '' if ok else (r70, r100), flush=True)
                    pg.evaluate("__S.opts.opacity=55;refresh()")
                pg.context.close()
            b.close()
    finally:
        srv.kill()
    print('PASS no page errors' if not errs else 'FAIL page errors %s' % errs[:2])
    print('ALL PASS' if not bad and not errs else '%d FAILED' % (bad + (1 if errs else 0)))
main()
