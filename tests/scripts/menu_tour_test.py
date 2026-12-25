#!/usr/bin/env python3
"""APP TOUR on the launcher (0.14, Dual Playbook 14), with real touches and the pad's keys.
  python3 menu_tour_test.py [size ...]   every step at menu_mock.py's screen shapes, for a first start (no file access), no discs yet and four discs
      with a save: the card on the screen and clear of its frame, the frame round what the step is about, buttons of 48 px, no word cut or over
      another, letters big enough to read
  python3 menu_tour_test.py play     starting by itself once, never over a game, taps and the pad, SKIP, DONE, a reload, APP TOUR in SETTINGS > GAMEPLAY
  python3 menu_tour_test.py words    the steps' words, to read"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from menu_mock import *
from playwright.sync_api import sync_playwright
check, errs = Checks(), []
T0 = 1766500000000
STATES = {'first start': dict(storage=False, discs=[{} for _ in range(4)]), 'no discs': dict(discs=[{} for _ in range(4)]),
          'discs moved': dict(discs=[dict(disc(n), ok=False) for n in (1, 2, 3, 4)]),
          'four discs': dict(resume={'t': T0, 'img': '', 'disc': 3}, slots=[{'t': T0, 'img': '', 'disc': 0}] + [{'t': 0, 'img': '', 'disc': 0}] * 3)}
# what is wrong with the step as it is drawn
AUDIT = r"""()=>{const s=_menuTour(),c=s.card,W=innerWidth,H=innerHeight,o=[];if(!s.on||!c)return ['not shown'];
 const [x,y,w,h]=c.card,t=c.title+': ',f=c.frame;
 if(x<-.6||y<-.6||x+w>W+.6||y+h>H+.6)o.push(t+'the card runs off the screen '+[x,y,x+w,y+h,W,H].map(Math.round));
 if(c.part&&!f)o.push(t+'no frame round '+c.part);
 if(f&&Math.min(x+w,f[0]+f[2]+3)-Math.max(x,f[0]-3)>0&&Math.min(y+h,f[1]+f[3]+3)-Math.max(y,f[1]-3)>0)o.push(t+'the card lies over its frame');
 if(f){const r=(c.part==='line'?document.querySelector('#s-launch .line'):document.querySelector('#s-launch [data-key="'+c.part+'"]')).getBoundingClientRect();
  if(Math.abs(Math.max(3,r.left)-f[0])>1.5||Math.abs(Math.max(3,r.top)-f[1])>1.5||Math.abs(Math.min(W-3,r.right)-f[0]-f[2])>1.5)o.push(t+'the frame is not round '+c.part)}
 if(c.buttons.length!==2)o.push(t+c.buttons.length+' buttons');
 for(const [l,bx,by,bw,bh] of c.buttons){if(bw<47.5||bh<47.5)o.push(t+l+' is '+Math.round(bw)+' x '+Math.round(bh));if(bx<x||by<y||bx+bw>x+w||by+bh>y+h)o.push(t+l+' runs out of the card')}
 const q=c.wordsBox;if(q[0]<x||q[1]<y||q[0]+q[2]>x+w+.6||q[1]+q[3]>y+h)o.push(t+'the words run out of the card');
 const l=[...document.querySelectorAll('#tour [data-t]')].map(e=>[e.dataset.t,e.getBoundingClientRect()]).filter(e=>e[1].width>0);
 for(const [k,r] of l)if(r.left<x||r.right>x+w||r.top<y||r.bottom>y+h)o.push(t+'cut: '+k);
 for(let i=0;i<l.length;i++)for(let j=i+1;j<l.length;j++){const a=l[i][1],b=l[j][1];if(Math.min(a.right,b.right)-Math.max(a.left,b.left)>1.5&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>1.5)o.push(t+l[i][0]+' over '+l[j][0])}
 const m=Math.min(...[...document.querySelectorAll('#tour .twd .t')].map(e=>e.getBoundingClientRect().height));if(m<6)o.push(t+'letters '+m.toFixed(1)+' px high');
 window.__small=Math.min(window.__small||99,m);return o}"""
BTN = '#tour .tbn[aria-label="%s"]'


def tap(m, sel, wait=120):
    b = m.E("q=>{const e=document.querySelector(q);if(!e)return null;const r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]}", sel)
    if b: m.pg.touchscreen.tap(*b); m.wait(wait)
    return bool(b)


def shapes(b, size, kd):
    bad, n, small = [], 0, 99
    for name, kw in STATES.items():
        m = Menu(b, state(kit=kit(kd), **kw), size, errs); m.E('_menuTourGo(0)'); m.wait(60)
        for i in range(m.E('_menuTour().steps.length')):
            m.E('n=>_menuTourGo(n)', i); m.wait(50); bad += [name + ', ' + z for z in m.E(AUDIT)]; n += 1
        small = min(small, m.E('window.__small')); m.close()
    check('%s: %d cards, each whole, clear of its frame, its words readable (smallest letter %.1f px high)' % (size, n, small), not bad, bad[:6])


def play(b, kd):
    st = lambda m: m.E('_menuTour()')
    m = Menu(b, state(kit=kit(kd), **STATES['four discs']), 'duo-top', errs, seen=False); s = st(m)
    check('it starts by itself the first time the launcher shows', s['on'] and s['i'] == 0 and s['card']['title'] == 'WELCOME', s['i'])
    # taps beside the card do nothing: on a row, on the title, in the corner
    m.E('__calls.length=0;__0=cur()'); c = s['card']['card']; hit = 0
    for x, y in ((8, 8), (824, 460), (8, 460), (c[0] + c[2] + 12, c[1] + 20), (c[0] + 20, c[1] - 12)):
        if 0 < x < 832 and 0 < y < 468: m.pg.touchscreen.tap(x, y); m.wait(40); hit += 1
    check('taps beside the card do nothing (%d places)' % hit, st(m)['i'] == 0 and st(m)['on'] and m.cur() == 's-launch' and not m.calls(), m.calls())
    tap(m, BTN % 'NEXT'); a = st(m); m.key('ok'); c = st(m); m.key('right'); d = st(m); m.key('left'); e = st(m); m.key('back'); f = st(m)
    check('NEXT by touch, by OK and by right; left and BACK go a step back', [x['i'] for x in (a, c, d, e, f)] == [1, 2, 3, 2, 1], [x['i'] for x in (a, c, d, e, f)])
    m.E("_menuTourGo(_menuTour().steps.findIndex(x=>x[1]==='start'))"); s = st(m); check('the cursor goes to the row the step is about', s['card']['focus'] == 'start', s['card']['focus'])
    m.E("window.back()"); check('the phone\'s own Back is a step back too', st(m)['on'])
    m.E('_menuTourGo(0)'); n = len(st(m)['steps']); titles = []
    for i in range(n): titles.append(st(m)['card']['title']); tap(m, BTN % ('DONE' if i == n - 1 else 'NEXT'))
    s = st(m); check('tapped through to DONE: %d steps, all different, marked seen' % n, len(set(titles)) == n and not s['on'] and s['seen'], titles); check('nothing on the launcher was pressed by it', not [c for c in m.calls() if c[0] not in ('kitRead',)], m.calls()[:4])
    check('the cursor is on the launcher again', m.focus() is not None, m.focus())
    m.E('sessionStorage.x=1'); m.pg.reload(); m.pg.wait_for_function('window.fontReady'); m.wait(500); check('not again by itself after a reload', not st(m)['on'])
    m.E(WORDS); m.go('s-settings', 's-game'); m.press('apptour', 200); s = st(m); check('SETTINGS > GAMEPLAY > APP TOUR: on the launcher, from the first step', s['on'] and s['i'] == 0 and m.cur() == 's-launch', (s['on'], m.cur()))
    tap(m, BTN % 'SKIP'); check('SKIP ends it', not st(m)['on']); m.close()
    m = Menu(b, state(kit=kit(kd), running=True, inserted=0), 'duo-top', errs, seen=False); m.E('openPause()'); m.wait(300); check('never over the pause menu', not st(m)['on'] and not m.off('resume')); m.go('s-settings', 's-game'); check('and no APP TOUR row while a game runs', 'apptour' not in m.keys(), m.keys()); m.close()
    m = Menu(b, state(kit=kit(kd), **STATES['no discs']), 'duo-top', errs, seen=False); m.key('ok'); a = st(m)['i']; m.set("__S.discs=[%s]" % ','.join(json.dumps(disc(n)) for n in (1, 2, 3, 4))); s = st(m); check('discs picked meanwhile: the same step, its words the new ones', s['on'] and s['i'] == a and s['steps'][1][0] == 'THIS LINE', s['steps'][:3]); m.close()


def main():
    kd = kit_dir(); what = sys.argv[1:] or list(SIZES) + ['play']
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-gpu'])
        for w in what:
            if w == 'play': play(b, kd)
            elif w == 'words':
                for name, kw in STATES.items():
                    m = Menu(b, state(kit=kit(kd), **kw), 'duo-top', errs); m.E('_menuTourGo(0)'); print('--- ' + name)
                    for t in m.E('tourSteps()'): print('%-18s %s' % (t[0], t[1]))
                    m.close()
            else: shapes(b, w, kd)
        b.close()
    return check.end(errs)


if __name__ == '__main__': sys.exit(main())
