#!/usr/bin/env python3
"""0.9, the audit's quick fixes on Link's page (Dual Playbook 05), in headless Chromium with link_mock.py's bridge, on the user's
slot 1 RAM (~/koudelka-work/ram/field.hex) with the title, a movie and a room's load poked into it:
- the quiet screen: no game, the title, a movie, a room loading: the logo dimmed in the middle of the page, the FF tab, and nothing
  else to tap (THIS SCREEN's arrow besides), no top bar, no words; in play the tabs, SET and the clock come back;
- 0.14: a message window, a door and an event hold the leader: quiet from the second poll, back at the third without; the game's own menu,
  its save screens and the step to the next part of a room are not (RAM-MAP "The leader held"); an item's sheet stays up through them;
- outside the Dual, a lost link keeps the last view at 40%;
- the FF tab shows the game's speed (Native.ff), whoever changed it;
- PAUSE GAME in SET (Native.pauseGame), and the raw debug lines there only with the playtest codes shown (Native.devUnlocked);
- THIS SCREEN: BACK TO GAME in the top bar, which fits the panel at the Konkr's size with NEXT BATTLE's bar; it shuts the panel;
  the app's pause menu shuts it at once (railOpen(false, true)), the arrow with the 260 ms slide.
Takes no pictures. Usage: KDROOT=~/.cache/koudelka-dual-build python3 tests/scripts/link_quiet_test.py
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from link_mock import MOCK, playing
from playwright.sync_api import sync_playwright
KDROOT = os.environ.get('KDROOT') or os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
WORK = os.environ.get('KOUDELKA_WORK') or os.path.expanduser('~/koudelka-work')
PAGE = 'file://' + KDROOT + '/app/assets/link/index.html'

SLOT1 = open(os.path.join(WORK, 'ram', 'field.hex')).read().strip()   # as the state left it, its message window up
FIELD = playing(SLOT1)
B = bytes.fromhex(FIELD)
def u32(a): a &= 0x1FFFFF; return int.from_bytes(B[a:a + 4], 'little')
A = u32(0x800AF470)
SCENE, LOAD, MOVIE = A + 0x368, A + 0x398, 0x800AC734
MENUS, MSG, LEAD = 0x800AE630, A + 0x4C0, u32(A + 0x328) + 0x1A4
def le32(v): return (v & 0xFFFFFFFF).to_bytes(4, 'little').hex()
ZERO = '00' * 0x200000

ok_all, errs = [], []
def check(name, cond, extra=''):
    ok_all.append(bool(cond)); print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else '', flush=True)

# everything that takes a tap and can be seen: its id, else its class
TAPS = """()=>[...document.querySelectorAll('[onclick]')].filter(e=>{const r=e.getBoundingClientRect(),c=getComputedStyle(e);
  return r.width>0&&r.height>0&&c.visibility!=='hidden'&&r.right>0&&r.left<innerWidth&&r.bottom>0&&r.top<innerHeight}).map(e=>e.id||e.className).sort()"""
# the logo's box against the page's middle, in Link pixels; the words on the page outside the logo
LOGO = """()=>{const l=document.querySelector('#wait .logo');if(!l)return null;const r=l.getBoundingClientRect(),a=document.getElementById('app').getBoundingClientRect(),
  rem=parseFloat(document.documentElement.style.fontSize),words=[...document.querySelectorAll('#app [data-t]')].filter(e=>!l.contains(e)&&e.getBoundingClientRect().width>0&&
  !e.closest('.btn.ff')&&!e.closest('#init')).map(e=>e.dataset.t);
  return {dx:(r.left+r.width/2-(a.left+a.width/2))/rem,dy:(r.top+r.height/2-(a.top+a.height/2))/rem,op:+getComputedStyle(l).opacity,words:words,
          top:getComputedStyle(document.getElementById('top')).display,quiet:document.getElementById('app').classList.contains('quiet')}}"""
OVER = """(sel)=>{const o=[];document.querySelectorAll(sel).forEach(e=>{if(e.scrollWidth>e.clientWidth+1||e.scrollHeight>e.clientHeight+1)o.push(e.id+' '+e.scrollWidth+'x'+e.scrollHeight+' in '+e.clientWidth+'x'+e.clientHeight)});return o}"""
FF = 'pan btn ff nar'


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-gpu'])
        def page(ram, panel=False, size=(640, 480), dpr=2, extra=''):
            pg = b.new_page(viewport={'width': size[0], 'height': size[1]}, device_scale_factor=dpr)
            pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
            pg.add_init_script(MOCK % (json.dumps(ram), 'true' if panel else 'false') + extra)
            pg.goto(PAGE); pg.wait_for_timeout(1500)
            return pg
        poke = lambda pg, a, v: pg.evaluate("__poke(%d,'%s')" % (a, le32(v)))

        # ---- the Dual with no game: the quiet screen from the start
        pg = page(ZERO)
        q = pg.evaluate(LOGO); t = pg.evaluate(TAPS)
        check('no game: quiet, no top bar, no words, the logo dimmed', q and q['quiet'] and q['top'] == 'none' and not q['words'] and q['op'] == 0.5, q)
        check('no game: the logo in the middle of the page (within a Link pixel)', q and abs(q['dx']) < 1 and abs(q['dy']) < 1, q)
        check('no game: FF is the only thing to tap', t == [FF], t)
        pg.close()

        # ---- in play (slot 1), then the title, a movie and a load poked in, and back
        pg = page(FIELD)
        def state(): return pg.evaluate(LOGO), pg.evaluate(TAPS)
        q, t = state()
        check('play: not quiet, the top bar back', q is None and pg.evaluate("!document.getElementById('app').classList.contains('quiet')&&getComputedStyle(document.getElementById('top')).display!=='none'"))
        check('play: the four tabs (five until 0.15), SKILLS under the cards, SET and FF to tap', t.count('pan btn') + t.count('pan btn on') == 4 and t.count('pan skbtn') == 1 and FF in t and pg.evaluate("!!document.querySelector('#gearbtn span[onclick]')"), t)
        for name, addr, val, back in (('the title', SCENE, 0, 1), ('a movie', MOVIE, 0x00F001E0, u32(MOVIE)), ('a room loading', LOAD, 1, 2)):
            poke(pg, addr, val); pg.wait_for_timeout(500)
            q, t = state()
            check('%s: quiet, the logo centred, FF the only thing to tap, no words' % name,
                  q and q['quiet'] and q['top'] == 'none' and abs(q['dx']) < 1 and abs(q['dy']) < 1 and t == [FF] and not q['words'], (q, t))
            poke(pg, addr, back); pg.wait_for_timeout(500)
            check('%s over: the tabs back' % name, pg.evaluate(LOGO) is None and FF in pg.evaluate(TAPS) and len(pg.evaluate(TAPS)) >= 6)

        # ---- the game holding the leader (0.14)
        POLLS = "async n=>{const p=__polls;while(__polls<p+n)await new Promise(r=>setTimeout(r,3));await new Promise(r=>setTimeout(r,40))}"
        quiet = lambda: pg.evaluate("document.getElementById('app').classList.contains('quiet')")
        MSGOBJ = 0x80150F2C
        def held(name, on, off, want=True):
            for a, v in on: poke(pg, a, v)
            pg.evaluate(POLLS, 1); one = quiet(); pg.evaluate(POLLS, 2); many = quiet(); q, t = state()
            for a, v in off: poke(pg, a, v)
            pg.evaluate(POLLS, 2); two = quiet(); pg.evaluate(POLLS, 2); back = quiet()
            if want: check('%s: quiet from the second poll, FF alone to tap, back at the third without' % name, not one and many and t == [FF] and not q['words'] and two and not back, (one, many, t, two, back))
            else: check('%s: Link stays up' % name, not one and not many and not two and not back, (one, many, two, back))
        held('a message window', [(MENUS, 1), (MSG, MSGOBJ)], [(MENUS, 0), (MSG, 0)])
        for n in (2, 3): held('a door or an event (state %d)' % n, [(LEAD, n)], [(LEAD, 0)])
        held('the step to the next part of the room (state 1)', [(LEAD, 1)], [(LEAD, 0)], False)
        held('the game\'s own menu', [(MENUS, 1)], [(MENUS, 0)], False)
        held('a page of its menu', [(MENUS, 2)], [(MENUS, 0)], False)
        held('its menu opened over a message', [(MENUS, 2), (MSG, MSGOBJ)], [(MENUS, 0), (MSG, 0)], False)
        poke(pg, LEAD, 3); pg.evaluate(POLLS, 1); poke(pg, LEAD, 0); pg.evaluate(POLLS, 1); a = quiet(); pg.evaluate(POLLS, 1)
        check('held for one poll only: nothing shows', not a and not quiet())
        pg.evaluate("openPop({id:96,name:'A Thing'})"); poke(pg, MENUS, 1); poke(pg, MSG, MSGOBJ); pg.evaluate(POLLS, 4); a = quiet(), pg.evaluate("pop!=null")
        poke(pg, MENUS, 0); poke(pg, MSG, 0); pg.evaluate(POLLS, 5); check('an item\'s sheet stays up through a message', a == (True, True) and not quiet() and pg.evaluate("pop!=null"), a); pg.evaluate("closePop()")
        poke(pg, LOAD, 1); pg.evaluate(POLLS, 1); check('a scene loading: quiet at the first poll', quiet()); poke(pg, LOAD, 2); pg.evaluate(POLLS, 5)
        pg2 = page(SLOT1); check('slot 1 as it was saved, its message up: quiet', pg2.evaluate("document.getElementById('app').classList.contains('quiet')")); pg2.close()

        # ---- FF follows the game's speed
        pg.evaluate("Native.__ff=1"); pg.wait_for_timeout(400)
        check('FF: the hotkey or the pause menu turning it on lights the tab', pg.evaluate("document.querySelector('.btn.ff').classList.contains('on')"))
        pg.evaluate("document.querySelector('.btn.ff').click()"); pg.wait_for_timeout(200)
        check('FF: a tap turns the game\'s own back off', pg.evaluate("Native.__ff") == 0 and 'ff2' in pg.evaluate("__sends") and not pg.evaluate("document.querySelector('.btn.ff').classList.contains('on')"))
        pg.evaluate("Native.__ff=1"); pg.wait_for_timeout(400); pg.evaluate("Native.__ff=0"); pg.wait_for_timeout(400)
        check('FF: and off again from outside', not pg.evaluate("document.querySelector('.btn.ff').classList.contains('on')"))

        # ---- SET: PAUSE GAME, and the debug lines only with the playtest codes
        pg.evaluate("openSet()"); pg.wait_for_timeout(300)
        texts = pg.evaluate("[...document.querySelectorAll('#set [data-t]')].map(e=>e.dataset.t)")
        check('SET: PAUSE GAME', 'PAUSE GAME' in texts, texts[-6:])
        check('SET: no debug lines with the playtest codes hidden', pg.evaluate("!document.querySelector('#set pre')"))
        pg.evaluate("Native.__dev=true"); pg.wait_for_timeout(400)
        check('SET: the debug lines with them shown', pg.evaluate("!!document.querySelector('#set pre')"))
        pg.evaluate("[...document.querySelectorAll('#set .chip')].find(e=>e.querySelector('[data-t=\"PAUSE GAME\"]')).click()"); pg.wait_for_timeout(200)
        check('PAUSE GAME: asks for the pause menu and shuts SET', 'pause' in pg.evaluate("__sends") and not pg.evaluate("document.getElementById('set').className"))
        pg.close()

        # ---- outside the Dual (Koudelka Link through RetroArch): a lost link keeps the last view at 40%
        pg = page(FIELD, extra="delete window.Native.stateInfo;")
        pg.evaluate("initGo()"); pg.wait_for_timeout(1500)
        live = pg.evaluate("!DUAL&&initDone&&!document.getElementById('app').classList.contains('stale')")
        before = pg.evaluate("document.getElementById('main').innerHTML.length")
        # RetroArch stops answering: each poll comes back empty, as Koudelka Link's own app answers a timeout
        pg.evaluate("Native.poll=function(h,p,m,c,seq){setTimeout(function(){onMem({seq:seq,sent:0,got:0,err:'timeout',ok:{}})},15)}"); pg.wait_for_timeout(2600)
        st = pg.evaluate("(()=>({stale:document.getElementById('app').classList.contains('stale'),op:+getComputedStyle(document.getElementById('main')).opacity,n:document.getElementById('main').innerHTML.length}))()")
        check('RetroArch: in play, then a lost link keeps the last view at 40%', live and st['stale'] and abs(st['op'] - 0.4) < 1e-6 and st['n'] == before, st)
        pg.close()

        # ---- THIS SCREEN at the Konkr's size: BACK TO GAME
        pg = page(FIELD, panel=True, size=(640, 427), dpr=1.5)
        pg.evaluate("railToggle()"); pg.wait_for_timeout(500)
        tt = pg.evaluate("[...document.querySelectorAll('#top [data-t]')].map(e=>e.dataset.t)")
        fit = pg.evaluate("""(()=>{const t=document.getElementById('top').getBoundingClientRect(),k=[...document.getElementById('top').children].filter(e=>e.getBoundingClientRect().width>0).map(e=>e.getBoundingClientRect());
          return k.every(r=>r.left>=t.left-0.5&&r.right<=t.right+0.5)&&k.every((r,i)=>!i||r.left>=k[i-1].right-0.5)})()""")
        # the words themselves: inside the bar, none on another (0.14: SET's and BACK TO GAME's taps reach past the bar, so its scroll size says nothing)
        clear = pg.evaluate("""(()=>{const t=document.getElementById('top').getBoundingClientRect(),k=[...document.querySelectorAll('#top [data-t]')].map(e=>e.getBoundingClientRect()).filter(r=>r.width>0).sort((a,b)=>a.left-b.left);
          return k.every((r,i)=>r.left>=t.left-0.5&&r.right<=t.right+0.5&&r.top>=t.top-0.5&&r.bottom<=t.bottom+0.5&&(!i||r.left>=k[i-1].right-0.5))})()""")
        check('panel: BACK TO GAME in the top bar, beside NEXT BATTLE, the clock and SET, all inside it', 'BACK TO GAME' in tt and 'NEXT BATTLE' in tt and 'SET' in tt and fit and clear, tt)
        pg.evaluate("document.querySelector('#backbtn span').click()"); pg.wait_for_timeout(500)
        check('panel: BACK TO GAME shuts it', pg.evaluate("__drawer") == [True, False] and pg.evaluate("document.getElementById('app').getBoundingClientRect().left") >= 639)
        pg.evaluate("railToggle()"); pg.wait_for_timeout(500)
        pg.evaluate("railOpen(false,true)"); pg.wait_for_timeout(30)
        now = pg.evaluate("document.getElementById('app').getBoundingClientRect().left")
        pg.evaluate("railToggle()"); pg.wait_for_timeout(500)
        pg.evaluate("railOpen(false)"); pg.wait_for_timeout(30)
        slide = pg.evaluate("document.getElementById('app').getBoundingClientRect().left")
        check('panel: the pause menu shuts it at once, the arrow with the slide', now >= 639 and slide < 600, (now, slide))
        pg.wait_for_timeout(500); pg.evaluate("railToggle()"); pg.wait_for_timeout(500)
        poke(pg, SCENE, 0); pg.wait_for_timeout(500)
        t = pg.evaluate(TAPS)
        check('panel on the title: FF and the arrow, nothing else to tap', t == sorted([FF, 'railBtn']), t)
        pg.close()
        b.close()
    print('ERRORS:', errs or 'none')
    print('ALL PASS' if all(ok_all) and not errs else 'FAILED')


if __name__ == '__main__':
    main()
