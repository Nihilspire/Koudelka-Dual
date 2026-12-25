#!/usr/bin/env python3
"""The enemies' names on Link's page (0.16: the app has them, app/assets/link/foenames.js; up to 0.15 only the player's own Koudelka-enemies.json did), with
a made-up kit and real touches. A fight's kinds are put in the enemies' records (+0x404), as the game does it, and the page has to find the names by itself.
  python3 link_names_test.py rules          the list against the kinds on the disc; the name of every number in a fight; the player's own file over the list, whole, in
      part and broken; no name before a kind is met, in any room
  python3 link_names_test.py [device ...]   at link_kit.py's shapes, every name: alone in a fight, beside two more, over the drops and in WHAT LIVES HERE"""
import hashlib, json, os, sys, time, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from link_kit import *
from playwright.sync_api import sync_playwright
check, errs = Checks(), []
KINDS, SLOTS = 121, 0x800AFA58
LIST = '0a4f367f7a73a3ec'                               # of the user's Koudelka-enemies.json (25 Dec 2026), which the list was made from: a name changed on purpose changes this too
plain = lambda s: ''.join(c for c in unicodedata.normalize('NFD', s) if not unicodedata.combining(c))        # as the page's letters draw it: they have no accents
LABELS = "()=>[...document.querySelectorAll('#bat .en .foelabel [data-t]')].map(e=>e.dataset.t)"
# for each name: the parts of it that aren't as they should be. The label inside its card, clear of LV beside it and of every other word, each letter one the font has; and the narrowest letter in the screen's own pixels
FIT = """([names,n])=>{const R=e=>e.getBoundingClientRect(),keep=foeName,bad=[],u=parseFloat(document.documentElement.style.fontSize);let thin=99;for(const nm of names){foeName=()=>nm;last={};render();const cards=[...document.querySelectorAll('#bat .pan.en')];if(cards.length!==n){bad.push(nm+': '+cards.length+' cards');continue}
  cards.forEach((e,i)=>{const box=e.querySelector('.foelabel'),t=box.querySelector('[data-t]'),a=R(t),b=R(box),c=R(e),lv=[...box.parentElement.querySelectorAll('[data-t]')][1];
   if(!t.dataset.t.endsWith(nm.normalize('NFD').replace(/[\\u0300-\\u036f]/g,''))||n>1!==/^[ABC]  /.test(t.dataset.t))bad.push(nm+': says '+t.dataset.t);
   if(a.left<b.left-.6||a.top<c.top||a.bottom>c.bottom||lv.dataset.t!=='LV'||a.right>R(lv).left-6*u)bad.push(nm+' out of its place: '+[a.left,a.right,b.left,R(lv).left].map(Math.round));
   [...e.querySelectorAll('[data-t]')].filter(x=>x!==t&&R(x).width).forEach(x=>{const q=R(x);if(Math.min(a.right,q.right)-Math.max(a.left,q.left)>1&&Math.min(a.bottom,q.bottom)-Math.max(a.top,q.top)>1)bad.push(nm+' over '+x.dataset.t)});
   [...t.children].forEach((g,k)=>{if(t.dataset.t[k]!==' '){if(!g.style.backgroundPosition)bad.push(nm+': no letter for '+t.dataset.t[k]);thin=Math.min(thin,R(g).width*devicePixelRatio)}})})}
  foeName=keep;last={};render();return {bad,thin}}"""
SHEET = """([names,lo,hi])=>{const R=e=>e.getBoundingClientRect(),keep=foeName,bad=[];for(const nm of names)for(const multi of [false,true]){foeName=()=>nm;openPop({drop:lo,end:hi,enemy:67,type:256,multi});const p=R(document.getElementById('popin')),
   [h,l]=[...document.querySelectorAll('#popin .ruled:first-child [data-t]')],a=R(h),b=R(l);if(l.dataset.t!==(multi?'C  ':'')+nm.normalize('NFD').replace(/[\\u0300-\\u036f]/g,''))bad.push(nm+': says '+l.dataset.t);
   if(b.right>p.right+.6||a.left<p.left-.6||(a.right>b.left-1&&a.bottom>b.top+1&&b.bottom>a.top+1))bad.push([nm,multi,a.left,a.right,b.left,b.right,p.left,p.right].map(x=>typeof x==='number'?Math.round(x):x).join(' '))}
  closePop();foeName=keep;return bad}"""
# the sheet of a room as it stands: what each card says, and what is cut, over something else, or off the page
LIVES = """r=>{const R=e=>e.getBoundingClientRect(),q=document.getElementById('popin');openPop({view:'lives',room:r});const b=R(q),A=R(document.getElementById('app')),bad=[],o=[...document.querySelectorAll('.life')].map(e=>{const c=R(e),w=[...e.querySelectorAll('[data-t]')].filter(x=>R(x).width);
   w.forEach((x,i)=>{const z=R(x);if(z.left<c.left-.6||z.right>c.right+.6||z.right>b.right+.6)bad.push(x.dataset.t+' cut');w.slice(i+1).forEach(y=>{const v=R(y);if(Math.min(z.right,v.right)-Math.max(z.left,v.left)>1.5&&Math.min(z.bottom,v.bottom)-Math.max(z.top,v.top)>1.5)bad.push(x.dataset.t+' over '+y.dataset.t)})});
   return [parseInt(e.dataset.type,16),w.map(x=>x.dataset.t).join(' ')]});
  if(b.left<A.left-1||b.right>A.right+1||b.top<A.top-1||b.bottom>A.bottom+1||q.scrollHeight>q.clientHeight+1&&!['auto','scroll'].includes(getComputedStyle(q).overflowY))bad.push('the sheet itself');closePop();return {o,bad}}"""


def fight(n=1, drops=(1, 8)):
    """the first battle's enemy, and beside it n - 1 more made after it, in RAM the game leaves empty there"""
    B = Ram('battle'); B.play(); B.put(B.A + 0x368, 2); E = B.u32(SLOTS); size = 0xA00; B.put(E + 0x94C, drops[0], 1); B.put(E + 0x94D, drops[1], 1); B.E = [E]; at = 0x20000
    for i in range(1, 3):
        B.put(SLOTS + 4 * i, 0)
        if i >= n: continue
        while any(B.b[at:at + size]): at += 0x100
        a = E & 0x1FFFFF; B.b[at:at + size] = B.b[a:a + size]; B.E.append(0x80000000 + at); B.put(SLOTS + 4 * i, B.E[-1]); at += size
    return B


def until(p, js, arg=None, ms=4000):
    t = time.time() + ms / 1000
    while True:
        v = p.E(js, arg) if arg is not None else p.E(js)
        if v or time.time() > t: return v
        p.wait(25)


def kinds_in(p, types):
    """these kinds in the fight, and what the page calls them once it has read the records"""
    p.E("l=>l.forEach(x=>__poke(x[0],x[1]))", [[(e + 0x404) & 0x1FFFFF, t.to_bytes(2, 'little').hex()] for e, t in zip(p.ram.E, types)])
    until(p, "l=>[...document.querySelectorAll('#bat .en .foe')].map(e=>parseInt(e.dataset.type,16)).join()===l.join()", list(types)[:len(p.ram.E)]); return p.E(LABELS)


def rooms(p):
    """what every room shows with the story at its beginning (its own fights still to come), and the fewest rooms that have all of those kinds between them"""
    until(p, "()=>rd(S().G+0x124,128)&&KDStory.table()?1:0"); q = {r: set(l) for r, l in p.E("()=>Object.keys(KDStory.table().rooms).map(r=>[+r,KDStory.lives(S(),+r).map(k=>k.t)])") if l}; left, out = set().union(*q.values()), []
    while left: r = max(q, key=lambda r: len(q[r] & left)); out.append(r); left -= q[r]
    return out, q


def in_room(p, r): p.poke(p.ram.P + 0x14C, r); until(p, "r=>roomId(S())===r", r)


def rules(b, kit):
    p = Link(b, fight(3), 'duo-bottom', kit, errs); L = {int(k): v for k, v in p.E('FOE_NAMES').items()}; disc = {int(t) for t in kit.foes['kinds']}
    check('the list has a name for each of the %d kinds on the disc, and for nothing else' % KINDS, len(disc) == KINDS and set(L) == disc, sorted(set(L) ^ disc)[:9])
    d = hashlib.sha256(json.dumps({str(k): L[k] for k in sorted(L)}, ensure_ascii=False).encode()).hexdigest()[:16]; check('and they are the names it was made from, number by number', d == LIST, d)
    check('each is one the page takes from a player\'s file as well, with letters the font has', all(p.E("n=>foeOk(n)&&[...n.normalize('NFD').replace(/[\\u0300-\\u036f]/g,'')].every(c=>c===' '||GL[c]&&GLYPH[c])", n) for n in L.values()))
    ids, bad = sorted(L), []
    for i in range(0, len(ids), 3):
        l = (ids[i:i + 3] + ids[:2])[:3]; got = kinds_in(p, l)
        if got != ['%s  %s' % ('ABC'[k], plain(L[t])) for k, t in enumerate(l)]: bad.append((l, got))
    check('in a fight every number has its name, with the letter the place has on the grid', not bad, bad[:3])
    got = kinds_in(p, [999, ids[0], 0]); check('a number not in the list: its letter alone, the others keep their names', got == ['ENEMY A', 'B  ' + plain(L[ids[0]]), 'ENEMY C'], got); p.close()
    p = Link(b, fight(1), 'duo-bottom', kit, errs); t = p.ram.u16(p.ram.E[0] + 0x404); got = p.E(LABELS); check('one enemy alone: its name and no letter, the fight as the game made it', got == [plain(L[t])], (t, got))
    # the player's own file
    was = "v=>{foeNames=null;Native.enemyNames=()=>v;return [foeName(276),foeName(256),foeName(999)]}"; own = [L[276], L[256], '']; keep = {}
    for what, v in (('none', ''), ('cut short', '{"276":"Mine"'), ('a list', '["Mine"]'), ('null', 'null'), ('a word', '"Mine"'), ('no words', '{"276":7,"256":null}'), ('empty names', '{"276":"","256":""}'), ('too long', json.dumps({'276': 'x' * 25})), ('markup', json.dumps({'276': '<b>Mine</b>'}))): keep[what] = p.E(was, v)
    check('a player\'s file that is broken, or has something else than a name for a number: the app\'s own name', all(v == own for v in keep.values()), {k: v for k, v in keep.items() if v != own})
    got = p.E(was, json.dumps({'276': 'Made-up Wolf', '999': 'Made-up New', '256': '<i>'})); check('its good names go over the app\'s, one by one, and it can add a number', got == ['Made-up Wolf', L[256], 'Made-up New'], got)
    got = p.E("()=>{foeNames=null;delete Native.enemyNames;return [foeName(276),foeName(256),foeName(999)]}"); check('nobody to ask for a file: the app\'s own names', got == own, got); p.close()
    p = Link(b, fight(1), 'duo-bottom', kit, errs, extra='window.__names=%s;' % json.dumps(json.dumps({str(t): 'Made-up Wolf'}))); got = p.E(LABELS); check('in a fight, with such a file', got == ['Made-up Wolf'], got)
    p.tap('.drops'); s = p.said('#pop'); check('and on the sheet of what it can drop', 'POSSIBLE DROPS' in s and 'Made-up Wolf' in s, s); p.close()
    # nothing is told before it's met: every room there is, the story at its beginning. With made-up names in the list's place, as an item may be called after somebody
    R = Ram('late').play(); a = (R.G + 0x124) & 0x1FFFFF; R.b[a:a + 128] = bytes(128); p = Link(b, R, 'duo-bottom', kit, errs, store={'kd_tab': 'map'}); p.E("()=>{for(const k in FOE_NAMES)FOE_NAMES[k]='Zz'+k;foeNames=null}"); q = rooms(p)[1]; told, n = [], 0; there = {t for l in q.values() for t in l}
    for r in q:
        in_room(p, r); v = p.E(LIVES, r); s = p.said('#app') + ' ' + ' '.join(x[1] for x in v['o']); n += len(v['o'])
        if len(v['o']) != len(q[r]) or 'Zz' in s: told.append((r, len(v['o']), s))
    check('not met yet: no name in any of the %d rooms, on the map or in WHAT LIVES HERE (%d cards of %d kinds)' % (len(q), n, len(there)), len(there) >= KINDS - 1 and not told, (sorted(disc - there), told[:3]))
    p.E("t=>{KDStory.met(t)}", min(q[r])); in_room(p, r); v = p.E(LIVES, r); s = ' '.join(x[1] for x in v['o']); check('once one of them is met, that one\'s name and no other', s.count('Zz') == 1 and 'Zz%d' % min(q[r]) in s, s); p.close()


def shapes(b, kit, dev):
    L = {}; o = []; thin = {}
    for n in (1, 3):
        p = Link(b, fight(n), dev, kit, errs)
        if p.panel: p.E('railToggle()'); p.wait(450)
        L = {int(k): v for k, v in p.E('FOE_NAMES').items()}; names = sorted(set(L.values())); q = p.E(FIT, [names, n]); thin[n] = q['thin']
        check('%s: %s, all %d names whole and in their place' % (dev, 'an enemy alone' if n == 1 else 'three at once', len(names)), not q['bad'], q['bad'][:4])
        if n == 3: bad = p.E(SHEET, [names, 1, 8]); check(dev + ': the sheet of drops, its title and every name side by side', not bad, bad[:4])
        far = max(L, key=lambda t: len(L[t])); got = kinds_in(p, [far] * n); it = '#bat .pan.en:nth-last-child(1 of .pan.en) .drops'; d, m = p.box(it), p.box('#main')
        if dev == 'surface-half' and n == 1 and d[1] + d[3] > m[1] + m[3] + 1:           # known, and not the names' doing: .ecol has no min-height: 0 where the page is a column
            print('NOTE %s: a lone enemy\'s picture pushes what is under it off this page, the drops too. The same in 0.15' % dev, flush=True); p.close(); continue
        p.tap(it); s = p.words('#popin .ruled'); c = p.clipped('#popin', '#popin') + p.over('#popin')
        check('%s: a tap on the drops%s: whose they are' % (dev, '' if n == 1 else ' of the third'), s[:2] == ['POSSIBLE DROPS', got[-1]] and plain(L[far]) in got[-1] and not c, (s, got, c)); p.close()
    R = Ram('late').play(); a = (R.G + 0x124) & 0x1FFFFF; R.b[a:a + 128] = bytes(128); p = Link(b, R, dev, kit, errs, store={'kd_tab': 'map', 'kd_met': json.dumps({str(t): 1 for t in L})})
    if p.panel: p.E('railToggle()'); p.wait(450)
    some, q = rooms(p); bad, seen = [], set()
    for r in some:
        in_room(p, r); v = p.E(LIVES, r); wrong = [(t, s) for t, s in v['o'] if plain(L[t]) not in s]; seen |= {t for t, _ in v['o']}
        if wrong or v['bad']: bad.append((r, wrong[:2], v['bad'][:3]))
    check('%s: WHAT LIVES HERE with every kind met: %d of them named, whole, in %d rooms' % (dev, len(seen), len(some)), not bad and len(seen) == len(set().union(*q.values())) >= KINDS - 1, bad[:3])
    in_room(p, some[0]); p.wait(200); p.tap('.foetab'); s = p.said('#pop'); check(dev + ': and by a tap on the map\'s corner', 'WHAT LIVES HERE' in s and all(plain(L[t]) in s for t in q[some[0]]), s); p.close()
    print('   the narrowest letter: %.1f of the screen\'s pixels alone, %.1f beside two more' % (thin[1], thin[3]), flush=True)


def main():
    kit = make_kit(desc=False); what = sys.argv[1:] or ['rules'] + list(DEVICES)
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=['--disable-gpu', '--allow-file-access-from-files'])
        for w in what: rules(b, kit) if w == 'rules' else shapes(b, kit, w)
        b.close()
    return check.end(errs)


if __name__ == '__main__': sys.exit(main())
