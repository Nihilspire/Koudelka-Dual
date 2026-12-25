#!/usr/bin/env python3
"""ITEMS on Link's page, with a made-up kit and real touches. The bag has 56 places (RAM-MAP, "Items"): 48 for things, then 8 for the letters and diaries, which
Link didn't list before 25 Dec 2026. Everything is reached as a player reaches it, by tabs and taps on the list: a test that opened a letter by hand is why
nobody noticed.
  python3 link_items_test.py [device ...]   at link_kit.py's shapes, on the bag of ram/field.hex: every row there, whole and in the bag's order, the letters last under
      their heading; a letter's pages turned by touch, the tallest page whole on the screen; the list where it was afterwards
  python3 link_items_test.py rules          each row opens its own thing; what has no count shows none; other bags (a new game's, a full one, letters alone, one that
      changes); the list while it is being read; what a poll asks for"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from link_kit import *
from playwright.sync_api import sync_playwright
check, errs = Checks(), []
AT, SIZE, THINGS, PLACES, DIARY, PAGES = 0x224, 0x94, 48, 56, 115, 3        # DIARY has 37 pages on the disc, 3 in this kit
HEAD, BARE = 'LETTERS AND DIARIES', (115, 118, 120)                         # those with a blank picture on the disc
# the list from top to bottom: [name, count or who has it on] of a row, or the heading's words alone
ROWS = "()=>[...document.querySelectorAll('#main .list>*')].map(e=>{const w=[...e.querySelectorAll('[data-t]')].map(x=>x.dataset.t.replace(/\\u00a0/g,' ').trim());return e.classList.contains('it')?[e.querySelector('.nm [data-t]').dataset.t,w.slice(1).join(' ')]:w.join(' ')})"
# rows whose parts run out of them, over the next one, or a heading that isn't as wide as the two columns
LOOSE = """()=>{const l=document.querySelector('#main .list'),bad=[],b=l.getBoundingClientRect(),c=[...l.children],R=e=>e.getBoundingClientRect(),n=e=>[...e.querySelectorAll('[data-t]')].map(x=>x.dataset.t).join(' ');
 c.forEach((e,i)=>{const r=R(e);if(e.scrollWidth>e.clientWidth+1||e.scrollHeight>e.clientHeight+1)bad.push(n(e)+' is cut');if(r.left<b.left-.6||r.right>b.right+.6)bad.push(n(e)+' runs out of the list');
  e.querySelectorAll('[data-t],.ic').forEach(x=>{const q=R(x);if(q.width&&(q.top<r.top-.6||q.bottom>r.bottom+.6||q.left<r.left-.6||q.right>r.right+.6))bad.push(n(e)+': '+(x.dataset.t||'its picture')+' out of its row')});
  c.slice(i+1,i+3).forEach(f=>{const q=R(f);if(Math.min(r.right,q.right)-Math.max(r.left,q.left)>1&&Math.min(r.bottom,q.bottom)-Math.max(r.top,q.top)>.6)bad.push(n(e)+' and '+n(f)+' overlap')});
  if(!e.classList.contains('it')&&r.width<.94*l.clientWidth)bad.push('the heading is '+Math.round(r.width)+' of '+l.clientWidth)});return bad}"""
SEEN = "i=>{const e=document.querySelectorAll('#main .it')[i];if(!e)return null;e.scrollIntoView({block:'nearest'});const r=e.getBoundingClientRect(),b=document.querySelector('#main .list').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2,r.top>=b.top-.6&&r.bottom<=b.bottom+.6]}"
POP = """()=>{const p=document.getElementById('pop'),i=document.getElementById('popin'),d=i.querySelector('.desc'),m=d&&d.querySelector('img'),q=i.getBoundingClientRect(),o=[...i.querySelectorAll('[data-t],img,.chip')].filter(e=>{const r=e.getBoundingClientRect();
  return r.width&&(r.left<q.left-.6||r.right>q.right+.6||r.top<q.top-.6||r.bottom>q.bottom+.6)}).length;
 return {on:p.classList.contains('show'),w:[...i.querySelectorAll('[data-t]')].map(e=>e.dataset.t.replace(/\\u00a0/g,' ').trim()),desc:d?d.dataset.desc:null,ok:!!m&&m.complete&&m.naturalWidth>0,over:i.scrollHeight>i.clientHeight+1||i.scrollWidth>i.clientWidth+1||o>0,
  chips:[...i.querySelectorAll('.pg .chip')].map(e=>e.getBoundingClientRect()).map(r=>[Math.round(r.width),Math.round(r.height)])}}"""


# ---- the bag in a Ram
def at(R, k): return (R.G + AT + k * SIZE) & 0x1FFFFF
def rec(R, k): return bytearray(R.b[at(R, k):at(R, k) + SIZE])
def put(R, k, r): R.b[at(R, k):at(R, k) + SIZE] = r
def name(r): return bytes(r[0x1E:0x3A]).split(b'\0')[0].decode('latin1').replace('_', ' ')
def bag(R): return [(k, rec(R, k)) for k in range(PLACES) if R.b[at(R, k) + 0x18]]
def like(r, id_, words):
    """another thing, made after one: its number and its name"""
    r = bytearray(r); r[0x1B] = r[0x8E] = id_; r[0x1E:0x3A] = words.replace(' ', '_').encode().ljust(0x1C, b'\0'); return r
def listed(R):
    """what ROWS should give: things in the bag's order, then the heading and the letters"""
    out = []
    for k, r in bag(R):
        if k >= THINGS and HEAD not in out: out.append(HEAD)
        out.append(name(r)[:15])
    return out
def names(rows): return [x if isinstance(x, str) else x[0].replace('\u00a0', ' ').strip() for x in rows]


def kit_with_pages():
    """make_kit's, the diary's pages as tall as the tallest on the disc (256 x 119), and no picture of three of the letters, as on the disc"""
    from PIL import Image
    kit = make_kit(); f = os.path.join(kit.dir, 'kit', 'manifest.json'); m = json.load(open(f)); [m['pics']['it/%d' % n].update(none=1) for n in BARE]
    for n in range(1, PAGES + 1): Image.new('RGBA', (256, 119), (60, 40, 20, 255 - 40 * n)).save(os.path.join(kit.dir, 'kit', 'desc', '%d-%d.png' % (DIARY, n))); m['pics']['desc/%d-%d' % (DIARY, n)] = {'w': 256, 'h': 119}
    json.dump(m, open(f, 'w')); return kit


def tap(p, i):
    """a finger on row i of the list, scrolled to as a player would; was it whole in sight?"""
    q = p.E(SEEN, i)
    if not q: return False
    p.wait(60); p.tapat(q[0], q[1]); p.wait(320); return q[2]


def shapes(b, R, kit, dev):
    p = Link(b, R, dev, kit, errs, wait=700)
    if p.panel: p.E('railToggle()'); p.wait(500)
    p.tap('#bot .btn:nth-child(2)', wait=900); want, rows = listed(R), p.E(ROWS); check(dev + ': every row of the bag in its order, the letters last under their heading (%d)' % len(bag(R)), names(rows) == want, (len(rows), len(want), names(rows)[-7:]))
    bad = p.E(LOOSE) + p.clipped('#main') + p.over('#main'); check(dev + ': every row and the heading whole, none over the next', not bad, bad[:5])
    i = next((n for n, (k, r) in enumerate(bag(R)) if r[0x1B] == DIARY), None); said, spill = [], []; whole = i is not None and tap(p, i); y, more = p.E("(l=>[l.scrollTop,l.scrollHeight>l.clientHeight+1])(document.querySelector('#main .list'))")   # upright on a phone the whole bag is in sight
    for what in (None, 1, 1, 1, 0):                                           # the first page, NEXT three times (the last page holds), PREV
        if what is not None and p.seen('#pop .pg'): p.tap('#pop .pg .chip:%s-child' % ('last' if what else 'first'))
        q = p.E(POP); said.append((q['desc'], [w for w in q['w'] if '/' in w], q['on'] and q['ok']))
        if q['over'] or any(w < 47.4 or h < 43.4 for w, h in q['chips']): spill.append(q)
    check(dev + ': a tap on the diary at the end of the list, and its pages turn', whole and said == [('desc/%d-%d' % (DIARY, n), ['%d / %d' % (n, PAGES)], True) for n in (1, 2, 3, 3, 2)], (whole, said))
    check(dev + ': the tallest page, PREV and NEXT whole on the screen', not spill, spill[:1])
    p.tap('#pop'); check(dev + ': a tap shuts it, the list where it was', not p.seen('#pop.show') and p.E("document.querySelector('#main .list').scrollTop") == y and (y > 0) == more, (y, more))
    n = len(bag(R)) - 1; ok = tap(p, n); q = p.E(POP); check(dev + ': the last letter: its own name and page, nothing to turn', ok and q['on'] and name(bag(R)[n][1]) in q['w'] and q['desc'] == 'desc/%d-1' % bag(R)[n][1][0x1B] and not q['chips'] and not q['over'], (ok, q)); p.close()


def rules(b, R, kit):
    items = lambda R, dev='duo-bottom': (lambda p: (p.tap('#bot .btn:nth-child(2)', wait=900), p)[1])(Link(b, R, dev, kit, errs, wait=700))
    # ---- each row its own thing, and the counts. A story thing that is never counted (0 at +0x8C and +0x8D, as Daniel's Arm in the user's second save) made after a letter
    Q = Ram('field').play(); free = next(k for k in range(THINGS) if not Q.b[at(Q, k) + 0x18]); one = like(rec(Q, 48), 125, 'Made-up Relic'); put(Q, free, one); p = items(Q); B = bag(Q)
    got = p.E("()=>[...document.querySelectorAll('#main .it')].map(e=>{e.click();const i=document.getElementById('popin'),d=i.querySelector('.desc'),w=[...i.querySelectorAll('[data-t]')].map(x=>x.dataset.t.replace(/\\u00a0/g,' ').trim());closePop();return [w,d&&d.dataset.desc]})")
    bad = [(k, name(r), g) for (k, r), g in zip(B, got) if g[0][0] != name(r) or g[1] != 'desc/%d-1' % r[0x1B]]; check('each of the %d rows opens its own thing' % len(B), len(got) == len(B) and not bad, bad[:4] or (len(got), len(B)))
    kinds = ['', 'Weapon', 'Armour', 'Accessory', 'Tool']; bad = []
    for (k, r), (w, _) in zip(B, got):
        t, n = r[0x18], r[0x8C]
        if k >= THINGS: ok = not set(w) & set(kinds[1:] + ['Quantity']) and '0' not in w
        else: ok = any(x.startswith(kinds[t]) for x in w) and ('Quantity' in w) == (t == 4 and n > 0) and (t != 4 or not n or str(n) in w)
        if not ok: bad.append((k, name(r), t, n, w))
    check('its kind and how many, but no "Quantity 0" and no "Tool" on a letter', len(got) == len(B) and not bad, bad[:4])
    rows = [x for x in p.E(ROWS) if not isinstance(x, str)]; want = [('x%2d' % r[0x8C] if r[0x8C] else '') if r[0x18] == 4 else None for _, r in B]
    bad = [(x, w) for x, w in zip(rows, want) if w is not None and x[1] != w]; check('the list counts what has a count: no "x 0"', len(rows) == len(want) and None in want and '' in want and not bad, bad[:4] or (len(rows), len(want)))
    # a letter's badge: its picture, or a drawn page where the disc has none (in the list, in its popup, and in the MAP's popup of one still lying there), never the T of a tool
    BADGE = "q=>{const e=document.querySelector(q);return e?(e.tagName==='IMG'?'picture':e.querySelector('svg')?'page':e.textContent.length||e.querySelector('[data-t]')?'letter '+e.querySelector('[data-t]').dataset.t:'none')+' '+Math.round(e.getBoundingClientRect().width/parseFloat(document.documentElement.style.fontSize)):null}"
    got, want = [], []
    for k, r in B:
        if k < THINGS: continue
        x = 'page' if r[0x1B] in BARE else 'picture'; want.append((x + ' 16', x + ' 40', x + ' 40')); a = p.E(BADGE, '#main .it[onclick="openPop(%d)"] .ic' % k); p.E('k=>openPop(k)', k); c = p.E(BADGE, '#popin .ic'); p.E('i=>openMapItem(i)', r[0x1B]); got.append((a, c, p.E(BADGE, '#popin .ic'))); p.E('closePop()')
    check('a letter with no picture on the disc has a drawn page for its badge, never a tool\'s T', got == want and len(got) == 5, got); p.close()

    # ---- other bags
    def other(what, R, heads):
        p = items(R); rows = p.E(ROWS); n = len(bag(R)); ok = names(rows) == listed(R) and names(rows).count(HEAD) == heads; i = tap(p, n - 1); q = p.E(POP)
        check(what, ok and i and q['on'] and q['w'][0] == name(bag(R)[n - 1][1]) and not p.over('#main'), (len(rows), n, names(rows)[-4:], i, q['w'][:3])); p.close()
    Q = Ram('field').play(); [Q.put(0x80000000 + at(Q, k) + 0x18, 0, 1) for k in range(2, PLACES)]; other('a new game\'s two things: no heading', Q, 0)
    Q = Ram('field').play(); th, le = rec(Q, 0), rec(Q, 48)
    for k in range(PLACES):
        if not Q.b[at(Q, k) + 0x18]: put(Q, k, like(th if k < THINGS else le, 12 if k < THINGS else 122, 'Made-up %d' % k))
    other('a full bag, all 56 places: the last one in reach', Q, 1)
    Q = Ram('field').play(); [Q.put(0x80000000 + at(Q, k) + 0x18, 0, 1) for k in range(THINGS)]; other('letters alone', Q, 1)

    # ---- a bag that changes while it is on the screen: the game packs each part from the front and clears the last one's type
    p = items(R); B = bag(R); end = B[-1][0]; tap(p, len(B) - 1); a = (p.E(POP)['w'] or [''])[0]; p.poke(0x80000000 + at(R, end) + 0x18, 0, 1); p.wait(700); c = p.seen('#pop.show'), len([x for x in p.E(ROWS) if not isinstance(x, str)])
    check('a letter that goes takes its open page with it, and its row', a == name(B[-1][1]) and c == (False, len(B) - 1), (a, c)); p.poke(0x80000000 + at(R, end) + 0x18, 4, 1); p.wait(700)
    tap(p, len(B) - 1); q = p.E(POP); free = next(k for k in range(THINGS) if not R.b[at(R, k) + 0x18]); new = like(rec(R, 0), 5, 'Made-up New Thing'); p.E("([a,h])=>__poke(a,h)", [at(R, free), bytes(new).hex()]); p.wait(700); z = p.E(POP); rows = names(p.E(ROWS))
    check('a thing picked up while a letter is open: the letter stays, the thing has its row before the heading', q['on'] and z['on'] and z['w'] == q['w'] and HEAD in rows and rows[rows.index(HEAD) - 1] == 'Made-up New Thi', (q['w'], z['w'], rows[-8:])); p.close()

    # ---- the list while it is read, a third of the bag a poll: it grows from the front, and the letters never come before all the things
    p = items(R); full = len(B); n = sum(k < THINGS for k, _ in B); bad = []; steps = set()
    p.E("()=>{window.__log=[];const r=render;render=function(){r();const l=[...document.querySelectorAll('#main .list>*')],h=l.findIndex(e=>!e.classList.contains('it'));__log.push([l.filter(e=>e.classList.contains('it')).length,h<0?-1:l.length-1-h])}}")
    for phase in range(3):
        p.E("([a,n,t])=>{for(let k=a>>8;k<=(a+n-1)>>8;k++)delete pages[k];invCache=[];last={};tick=t;__log=[]}", [at(R, 0), SIZE * PLACES, phase]); p.wait(900); log = p.E('__log'); seq = [x[0] for x in log]; steps |= {tuple(x) for x in log}
        if seq != sorted(seq) or seq[-1:] != [full] or any(h > 0 and x - h != n for x, h in log): bad.append((phase, log[:12]))
    check('while it is read the list grows from the front, letters last (%s)' % ', '.join(str(x) for x, _ in sorted(steps)), not bad and len(steps) > 2, bad[:2])
    # how soon, in polls sent: opened for the first time, whichever third's turn it is, with another poll under way or not. A turn that couldn't go out was lost up to
    # 25 Dec 2026, so the front of the bag could wait half a second, and APP TOUR's ITEMS step stood there without its frame (link_tour_test.py, on some runs)
    OPEN = """([a,n,t,under,full])=>new Promise(done=>{const tab=i=>document.querySelector('#bot .btn:nth-child('+i+')').click(),om=onMem,o=[0,0];tab(1);setTimeout(()=>{
      for(let k=a>>8;k<=(a+n-1)>>8;k++)delete pages[k];invCache=[];busy=false;if(under)poll();tick=t;const p0=__polls;
      window.onMem=r=>{om(r);const l=document.querySelectorAll('#main .it').length,q=__polls-p0;if(l&&!o[0])o[0]=q;if(l===full)o[1]=q;if(o[1]||q>7){window.onMem=om;done(o)}};tab(2)},200)})"""
    got = [p.E(OPEN, [at(R, 0), SIZE * PLACES, t, u, full]) for t in range(3) for u in (False, True)]
    check('opened for the first time: the first poll that goes out brings the front of the bag, three bring all of it, whatever was under way', got == [[1, 3]] * 6, got)
    q = p.E("""()=>{const o=[],s=S();for(let i=0;i<3;i++){const w={};plan(w);o.push(Object.keys(w).map(Number))}const a=(s.G+0x224)%0x200000,all=new Set(o.flat()),miss=[];
      for(let k=a>>8;k<=(a+56*0x94-1)>>8;k++)if(!all.has(k))miss.push(k);return {miss,most:Math.max(...o.map(l=>l.filter(k=>k>a>>8&&k<=(a+56*0x94-1)>>8).length))}}""")
    check('three polls ask for the whole bag, none for much more than a third (%d pages of 256 bytes)' % q['most'], not q['miss'] and q['most'] <= 13, q)
    p.tap('#bot .btn:nth-child(3)'); q = p.E("()=>{const w={},s=S();plan(w);const a=(s.G+0x224)%0x200000;return Object.keys(w).map(Number).filter(k=>k>a>>8&&k<=(a+56*0x94-1)>>8).length}"); check('off the tab it asks for none of it', q == 0, q); p.close()


def main():
    R = Ram('field').play(); kit = kit_with_pages(); what = sys.argv[1:] or list(DEVICES) + ['rules']; B = bag(R)
    print('the bag: %d things and %d letters' % (sum(k < THINGS for k, _ in B), sum(k >= THINGS for k, _ in B)), flush=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=['--disable-gpu', '--allow-file-access-from-files'])
        for w in what: rules(b, R, kit) if w == 'rules' else shapes(b, R, kit, w)
        b.close()
    return check.end(errs)


if __name__ == '__main__': sys.exit(main())
