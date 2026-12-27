#!/usr/bin/env python3
"""NEXT, the STORY tab, the hint sheets, what lives here, and how Link's MAP moves (0.14: story.js, maplive.js), on the player's second slot with a
made-up kit and real touches.
  python3 link_story_test.py rules             NEXT against the flags, step by step; the hint only after a tap; what to fetch first; the switches; no kit;
                                               0.20: one count for the story everywhere, STILL OPEN by what can be reached, the words round an item's name
  python3 link_story_test.py lives             what lives here: met and not, the story's own fight unnamed, a battle remembered, a room left
  python3 link_story_test.py map               the map closer in: following, looking round, the glide, a new room, the panel shut
  python3 link_story_test.py words [device..]  every hint, everything still open and part by part, at that shape: all on the page, nothing cut; the strip and
                                               the STORY tab at every step as well (0.20)
  python3 link_story_test.py [device..]        the strip, the tab, the sheets and the map's corners at link_kit.py's shapes"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from link_kit import *
from playwright.sync_api import sync_playwright
check, errs = Checks(), []
# the story at step i: every step before it done, nothing else set (more: flags to set as well; off: some to leave out; need: what this step wants first is there too)
STEP = """([i,need,more,off])=>{const s=S(),b=new Uint8Array(128),set=n=>{b[n>>3]|=1<<(n&7)},q=KDGuide.STEPS[i];KDGuide.STEPS.forEach((x,j)=>{if(j<i)x.f.forEach(set)});
 if(need&&q)(q.need||[]).concat(q.want||[]).forEach(x=>set(x[0]));(more||[]).forEach(set);(off||[]).forEach(n=>{b[n>>3]&=~(1<<(n&7))});const hex=v=>[...v].map(v=>('0'+v.toString(16)).slice(-2)).join('');window.__want=hex(b);window.__in=()=>{const r=rd(S().G+0x124,128);return !!r&&hex(r)===__want};__poke(s.G+0x124,__want);
 const a=KDGuide.at(n=>!!(b[n>>3]>>(n&7)&1));return {i:a.i,room:a.room,place:KDGuide.name(a.room),need:a.need&&a.need[1],want:a.want.length,n:KDGuide.STEPS.length,first:q&&(q.need||[]).length}}"""
ROWS = "()=>[...document.querySelectorAll('.oprow')].map(e=>[[...e.querySelectorAll('[data-t]')].map(x=>x.dataset.t),e.classList.contains('notnow')])"
WAITS = "()=>KDGuide.waits(kitMap(),n=>flag(S(),n),roomId(S())).map(x=>[KDGuide.name(x.room),x.way&&x.way.rooms.length,x.shut])"
FAR = lambda n, shut: 'NOT NOW' if shut else 'IN THIS ROOM' if n == 0 else 'NEXT ROOM' if n == 1 else '%d ROOMS' % n
LOOK = "()=>{const v=KDStory.look(S());return v&&{i:v.i,n:v.n,room:v.room,place:v.place,here:v.here,far:v.far,door:v.door,spots:v.spots.length,words:v.words.split(/\\s+/).join(' '),need:v.need,asides:v.asides.map(a=>a.i),prog:v.prog,way:v.way&&v.way.rooms}}"


def until(p, js, arg=None, ms=4000):
    """the page's own answer to js once it's true, or what it last was"""
    t = time.time() + ms / 1000
    while True:
        v = p.E(js, arg) if arg is not None else p.E(js)
        if v or time.time() > t: return v
        p.wait(40)


def at_step(p, i, need=False, more=(), off=()):
    a = p.E(STEP, [i, need, list(more), list(off)]); until(p, "a=>{const v=__in()&&KDStory.look(S());return !!v&&v.i===a[0]&&v.room===a[1]}", [a['i'], a['room']]); p.wait(60); return a      # once the page has read these very flags


def page(b, kit, dev='duo-bottom', tab='map', R=None, **kw):
    p = Link(b, R or Ram('late').play(), dev, kit, errs, **kw)
    if p.panel: p.E("railToggle();0"); p.wait(420)
    p.E("t=>{setTab(t);0}", tab); p.wait(350); return p


def rules(b, kit):
    p = page(b, kit); v = p.E(LOOK); w = p.said('.next'); first = ' '.join(v['words'].split()[:5])
    check('the strip under the map: the place, how far, the story\'s count, and that a tap has the hint', v['place'] in w and v['far'] in w and '%d/%d' % tuple(v['prog']['story']) in w and 'TAP FOR A HINT' in w, w)
    check('the hint itself isn\'t on the page', first not in p.said('#main') and not p.seen('#pop'), first)
    p.tap('.next'); s = p.said('#pop'); check('a tap on it: the hint, and the way there', p.seen('#pop') and v['words'] in s and 'THE WAY' in s, s)
    p.tap('#pop .sheet'); check('a tap shuts it', not p.seen('#pop'))
    # each step in turn, from an empty game to the last fight
    wrong = []; told = []; needs = 0
    n = v['n']
    for i in range(n + 1):
        for need in (False, True):
            a = p.E(STEP, [i, need, []])
            if need and not a['first']: continue
            if a['i'] != i: continue            # what this step wants first finishes a step itself
            ok = until(p, "a=>{const v=__in()&&KDStory.look(S());return !!v&&v.i===a.i&&v.room===a.room&&(document.querySelector('.next')||{getAttribute(){}}).getAttribute('aria-label')==='NEXT, '+a.place+'. TAP FOR A HINT'}", a); w = p.said('.next'); g = p.E(LOOK)
            if not ok or a['place'] not in w: wrong.append((i, need, a['place'], w))
            if ' '.join(g['words'].split()[:5]) in p.said('#main'): told.append(i)
            if not need and a['need'] is not None:
                needs += 1; p.tap('.next', wait=120); s = p.said('#pop')
                if 'FIRST' not in s or g['need']['place'] not in s: wrong.append((i, 'FIRST', s[:80]))
                p.E('closePop()')
    check('all %d steps and the end: the strip moves on with the flags (%d of them name something to fetch first)' % (n, needs), not wrong and needs > 0, wrong[:3])
    check('none of them tells its hint before a tap', not told, told)
    # the way: from this room, in it, and two rooms off
    at_step(p, 0); v = p.E(LOOK); near = p.E("r=>{const M=kitMap();return M.rooms[r].exits.map(e=>e.to[0]).filter(t=>M.rooms[t])[0]}", v['room'])
    p.poke(p.ram.P + 0x14C, v['room']); p.wait(420); check('in the room: IN THIS ROOM', 'IN THIS ROOM' in p.said('.next'), p.said('.next'))
    p.poke(p.ram.P + 0x14C, near); p.wait(420); w = p.said('.next'); check('a room away: the door and NEXT ROOM, with a ring on the map', 'NEXT ROOM' in w and ' DOOR' in w and p.E("document.querySelectorAll('#main .way circle').length") >= 1, w)
    # the switches
    p.E("sv('next','0');0"); p.wait(350); check('NEXT GUIDE off: no strip, no ring', not p.seen('.next') and not p.E("document.querySelectorAll('#main .way').length"))
    p.E("setTab('story')"); p.wait(300); check('nor on the STORY tab, which keeps the progress', not p.seen('.nextcard') and not p.seen('.openlist') and p.seen('.prog'))
    p.E("sv('next','1');0"); p.wait(350); check('and back', p.seen('.nextcard') and p.seen('.openlist'))
    # the STORY tab's numbers are the flags'
    p.E("h=>__poke(S().G+0x124,h)", bytes(p.ram.b[(p.ram.G + 0x124) & 0x1FFFFF:][:128]).hex()); p.wait(400); v = p.E(LOOK); q = v['prog']; f = p.ram.flag; M = kit.map['rooms']
    items = [sum(f(i['f']) for r in M.values() for i in r['items']), sum(len(r['items']) for r in M.values())]; rooms = [sum(r.get('seen') is not None and f(r['seen']) for r in M.values()), len(M)]
    check('items and rooms counted as the flags say', q['items'] == items and q['rooms'] == rooms and rooms[1] == 92, (q, items, rooms))
    s = p.said('.prog'); check('PROGRESS: the four counts and their average', all('%d/%d' % tuple(q[k]) in s for k in ('story', 'boss', 'items', 'rooms')) and '%d%%' % q['all'] in s and abs(q['all'] - sum(100 * q[k][0] / q[k][1] for k in ('story', 'boss', 'items', 'rooms')) / 4) < 1, s)
    p.tap('.prog'); s = p.said('#pop'); names = p.E("KDGuide.AREAS.map(a=>a[0])"); seen = [a[0] for a in q['areas'] if a[1]]
    check('a tap: part by part, the parts not entered yet unnamed', 'PART BY PART' in s and all((a in s) == (a in seen) for a in names) and s.count('NOT SEEN YET') == len(names) - len(seen), s); p.tap('#pop .sheet')
    check('STILL OPEN lists what the story lets you walk past', p.E("document.querySelectorAll('.oprow').length") == len(v['asides']) and len(v['asides']) > 0, v['asides'])
    p.tap('.oprow'); s = p.said('#pop'); check('a tap on one: its words and the way', 'STILL OPEN' in s and 'THE WAY' in s, s); p.tap('#pop .sheet')
    # one number for the story wherever it stands: the steps done, also when one was left behind (the fountain, once the inner grounds are)
    def counts():
        c = '%d/%d' % tuple(p.E(LOOK)['prog']['story']); a = [p.said('.nextcard'), p.said('.prog')]; p.E("openPop({view:'hint'})"); p.wait(120); a.append(p.said('#pop')); p.E("closePop();setTab('map');0"); p.wait(200); a.append(p.said('.next')); p.E("setTab('story');0"); p.wait(200); return c, [x for x in a if c not in x]
    c, bad = counts(); check('the story\'s count is the same on the card, in PROGRESS, on the hint and under the map (%s)' % c, not bad, bad)
    k, j = p.E("[192,143].map(f=>KDGuide.STEPS.findIndex(s=>s.f.includes(f)))"); at_step(p, j, off=[192]); p.wait(300); c, bad = counts(); v = p.E(LOOK); check('and with a step left behind: that one isn\'t counted, the guide goes on (%s)' % c, not bad and v['i'] == j > k and v['prog']['story'][0] == j - 1 and v['place'] == 'UNDERGROUND HALL', (c, bad, v['i'], v['place']))
    # STILL OPEN from the inner grounds with the nave's thing gone: the main gate can be walked to, the house, the jail and the office can't
    p.poke(p.ram.P + 0x14C, 61); at_step(p, k + 2, more=[144, 187, 188, 189, 190, 191, 192]); p.wait(420); w = p.E(WAITS); r = p.E(ROWS); want = [[[q[0], FAR(q[1], q[2])], q[2]] for q in w]
    check('STILL OPEN: how far each is; what a shut door is in the way of comes last, dim, NOT NOW', r == want and [q[2] for q in w] == sorted(q[2] for q in w) and w[0][0] == 'MAIN GATE' and [q[0] for q in w if q[2]] == ['ATTIC', 'JAIL', 'OFFICE'], (r, want))
    p.tap('.oprow.notnow'); s = p.said('#pop'); check('a tap on a dim one: its words, and that a door is shut for now', 'STILL OPEN' in s and 'shut for now' in s, s); p.tap('#pop .sheet')
    p.poke(p.ram.P + 0x14C, 60); p.wait(420); r = p.E(ROWS); check('in its room: IN THIS ROOM', r[0] == [['MAIN GATE', 'IN THIS ROOM'], False], r[:1])
    p.poke(p.ram.P + 0x14C, 87); at_step(p, k + 2, more=[126, 144, 187]); p.wait(420); check('out on the wall nothing behind is still open', p.E(ROWS) == [] and 'Nothing else is waiting' in p.said('.openlist'), p.E(ROWS))
    # the hall that's cut in two until the saint's grave is prayed at: which half the leader is in decides which of its doors they can take
    T = p.ram.u32(p.ram.u32(p.ram.P + 0xC0) + 0x1B8); g = p.E("KDGuide.STEPS.findIndex(s=>s.f.includes(107))"); p.poke(p.ram.P + 0x14C, 50); at_step(p, g); red = "()=>[...document.querySelectorAll('#main .mapside .mi [data-t]')].map(e=>e.dataset.t).filter(t=>t.startsWith('TO ')).sort().join()"
    def hall(z): p.E("setTab('map');0"); p.poke(T + 0x34, 0); p.poke(T + 0x3C, z & 0xFFFFFFFF); p.wait(450); d = p.E(red); p.E("openPop({view:'hint'})"); p.wait(120); s = p.said('#pop'); p.E("closePop();setTab('story');0"); p.wait(250); return p.E(LOOK)['way'], 'shut for now' in s, d, [q[0][-1] for q in p.E(ROWS)]
    a, c = hall(-5000), hall(0); check('behind the graveyard gate: the way back is open, the hall\'s other doors are red, nothing past them can be had now', a[:3] == ([68, 69], False, 'TO 49,TO 52') and a[3][:2] == ['3 ROOMS', '2 ROOMS'] and len(a[3]) > 2 and set(a[3][2:]) == {'NOT NOW'}, a)
    check('from the hall\'s other half: the gate is red, and STILL OPEN has things to walk to', c[2] == 'TO 68' and c[1] and c[3][0] != 'NOT NOW' and len(c[3]) == len(a[3]), (a, c)); at_step(p, g + 1); p.wait(300); c = hall(-5000); check('the grave prayed at: no door red any more', c[2] == '' and not c[1], c)
    # the words: what isn't an item says what it is; the article only where it belongs
    i = p.E("KDGuide.STEPS.findIndex(s=>s.f.includes(309))"); at_step(p, i); p.E("openPop({view:'hint'})"); p.wait(200); s = p.said('#pop')
    check('GOOD TO HAVE: the things by name, what isn\'t one in our words', all(x in s for x in ('A look at the pillar: PILLAR STAIRS', 'Made-up Thing 130: STOREROOM STAIRS')) and not any(x in s for x in ('null', 'undefined', 'Item 0')), s); p.E('closePop()')
    for f, name, says in ((162, 'Someone\'s Doll', 'You need Someone\'s Doll first.'), (176, 'Flat Stone', 'You need the Flat Stone first.')):
        i, it = p.E("f=>{const i=KDGuide.STEPS.findIndex(s=>s.f.includes(f));return [i,KDGuide.STEPS[i].need[0][2]]}", f); at_step(p, i); p.E("([i,n])=>{kitMan().items[i]=n;openPop({view:'hint'})}", [it, name]); p.poke(p.ram.P + 0x14C, 44 + (f == 162)); p.wait(420); s = p.said('#pop'); check('to fetch first: %s' % says, says in s, s); p.E('closePop()')
    i = p.E("KDGuide.STEPS.findIndex(s=>s.f.includes(209))"); at_step(p, i); p.E("openPop({view:'hint'})"); p.wait(200); a = p.said('#pop'); at_step(p, i, more=[330, 210, 211, 213]); p.wait(250); c = p.said('#pop')
    check('the dolls: which to move goes by how they stand now, on the open sheet too', 'now, move the first and the fourth. You' in a and 'now, move the fourth. You' in c, (a, c)); p.E('closePop()')
    p.poke(p.ram.P + 0x14C, 83)
    # done, and not begun
    at_step(p, n, more=range(0, 1024)); v = p.E(LOOK); s = p.said('#main'); q = v['prog']
    check('every flag set: the last fight, and still short of 100%, which only the ending gives', v['place'] == p.E("KDGuide.name(92)") and q['boss'][0] == q['boss'][1] - 1 and q['all'] == 98, (v['place'], q['boss'], q['all']))
    check('nothing is waiting any more', 'Nothing else is waiting' in s, s)
    at_step(p, 0); s = p.said('.prog'); check('a new game: 0%', '0%' in s and '0/%d' % n in s, s); p.close()
    # without the disc pictures, and with an older kit
    p = page(b, None); w = p.said('.next'); check('no disc pictures yet: NEXT still says where', p.E(LOOK)['place'] in w and 'TAP FOR A HINT' in w, w)
    p.tap('.next'); check('and the hint', 'THE WAY' in p.said('#pop')); p.tap('#pop .sheet'); p.E("setTab('story')"); p.wait(300); s = p.said('.prog')
    r = p.E(ROWS); check('STILL OPEN without the map: the names alone, none dim, no gap where a picture would be', len(r) > 1 and all(len(q[0]) == 1 and not q[1] for q in r) and not p.E("document.querySelectorAll('.oprow .noic').length"), r)
    check('PROGRESS: the story and the bosses, and where the rest comes from', '%' not in s and 'STORY' in s and 'BOSSES' in s and 'ITEMS' not in s and 'DISC PICTURES' in s.upper(), s)
    p.tap('.prog'); check('part by part has nothing to open yet', not p.seen('#pop')); p.close()


def lives(b, kit):
    kinds = {int(t): n for n, t in enumerate(kit.foes['kinds'])}; names = {str(t): 'Madeup Foe %d' % n for t, n in kinds.items()}; extra = 'window.__names=%s;' % json.dumps(json.dumps(names))
    p = page(b, kit, extra=extra)
    q = p.E("()=>{const s=S(),o=[];for(const id in kitMap().rooms)o.push([+id,KDStory.lives(s,+id).map(k=>[k.t,k.story,k.met])]);return o}")
    free = max((x for x in q if not any(k[1] for k in x[1])), key=lambda x: len(x[1])); fights = [x for x in q if any(k[1] for k in x[1])]
    check('the table has rooms with monsters and rooms where the story still waits', len(free[1]) >= 3 and len(fights) >= 3, (free, len(fights)))
    empty = [x[0] for x in q if not x[1]][0]
    p.poke(p.ram.P + 0x14C, empty); p.wait(420); check('a room with none: no corner', not p.seen('.foetab'))
    p.poke(p.ram.P + 0x14C, free[0]); p.wait(420); check('the corner: how many kinds, the picture dimmed while none is met', p.said('.foetab') == str(len(free[1])) and p.E("document.querySelector('.foetab img').className") == 'un', p.said('.foetab'))
    big = p.E('mapBig'); p.tap('.foetab'); s = p.said('#pop'); c = p.E("[...document.querySelectorAll('.life')].map(e=>[e.className,!!e.querySelector('img')])")
    check('a tap: a card for each, not the camera\'s picture', len(c) == len(free[1]) and p.E('mapBig') == big and 'WHAT LIVES HERE' in s, (c, s))
    check('not met: its picture dimmed, NOT MET YET, no name', all('un' in x[0] and x[1] for x in c) and s.count('NOT MET YET') == len(c) and 'Madeup Foe' not in s, s)
    p.poke(p.ram.P + 0x14C, empty); p.wait(500); check('the leader leaves the room: the sheet goes', not p.seen('#pop'))
    # the story's own fight
    st = next((x for x in fights if x[0] != 92), fights[0]); p.poke(p.ram.P + 0x14C, st[0]); p.wait(420); p.tap('.foetab'); s = p.said('#pop'); n = sum(k[1] for k in st[1])
    c = p.E("[...document.querySelectorAll('.life')].filter(e=>/Waits/.test([...e.querySelectorAll('[data-t]')].map(x=>x.dataset.t).join(' '))).map(e=>[!!e.querySelector('img'),[...e.querySelectorAll('[data-t]')].map(x=>x.dataset.t).join(' ')])")
    check('a fight the story keeps: a question mark, no picture, no name, no drops', len(c) == n and all(not x[0] and x[1].startswith('?') and 'Drops' not in x[1] and 'BOSS' not in x[1] for x in c) and 'Madeup Foe' not in s, c)
    w = p.E("r=>KDGuide.fight(r)", st[0]); a = p.ram.G + 0x124 + (w >> 3); p.poke(a, p.ram.u8(a) | 1 << (w & 7), 1); p.wait(500)
    left = [k for k in st[1] if not k[1]]; check('once it is won: gone from the list', (len(p.E("KDStory.lives(S(),%d)" % st[0])) == len(left)) and p.seen('#pop') == bool(left), (left, p.said('#pop')))
    p.E("closePop();sv('lives','0');0"); p.poke(p.ram.P + 0x14C, free[0]); p.wait(420); check('WHAT LIVES HERE off: no corner', not p.seen('.foetab')); p.close()
    # met in a battle, and remembered
    B = Ram('battle'); B.play(); B.put(B.A + 0x368, 2); t = [B.u16(q + 0x404) for q in (B.u32(0x800AFA58 + 4 * i) for i in range(3)) if q]
    p = Link(b, B, 'duo-bottom', kit, errs, extra=extra); until(p, "()=>Object.keys(JSON.parse(localStorage.kd_met||'{}')).length"); m = p.E("JSON.parse(localStorage.kd_met||'{}')")
    check('a battle: its enemies are remembered', sorted(int(k) for k in m) == sorted(set(t)), (m, t)); ctx = p.ctx; p.pg.close()
    L = Ram('late').play(); rooms = [int(r) for r, x in kit.foes['rooms'].items() if t[0] in (x.get('s') or []) or any(t[0] in g for g in x.get('r') or [])]
    p = page(b, kit, R=L, ctx=ctx, extra=extra); r = rooms[0]; w = p.E("r=>KDGuide.fight(r)", r)
    if w: a = L.G + 0x124 + (w >> 3); p.poke(a, L.u8(a) & ~(1 << (w & 7)), 1)
    p.poke(L.P + 0x14C, r); p.wait(500); p.tap('.foetab'); s = p.said('#pop'); check('in its room afterwards: its name and its picture as it is', names[str(t[0])] in s and p.E("t=>{const e=document.querySelector('.life[data-type=\"'+t+'\"]');return !!e&&!e.classList.contains('un')&&!!e.querySelector('img')}", '%x' % t[0]), s); p.close()
    # kits without the list
    p = page(b, kit.js(foes='')); p.poke(p.ram.P + 0x14C, free[0]); p.wait(420); check('a kit without the list: no corner, the map as it is', not p.seen('.foetab') and p.seen('#main .plansvg')); p.close()


def moving(b, kit):
    R = Ram('late').play(); L = R.u32(R.P + 0xC0); T = R.u32(L + 0x1B8); pl = kit.map['rooms'][str(R.room)]['plan']; k = pl['k']; W, H = pl['w'], pl['h']
    p = page(b, kit, R=R); st = lambda: p.E('KDMapLive.state()'); box = lambda: [float(x) for x in st()['box'].split()]
    def lead(x, y, wait=420):       # the leader to a spot of the plan
        p.poke(T + 0x34, round(pl['x0'] + x / k)); p.poke(T + 0x3C, round(pl['z0'] - y / k))
        if wait: p.wait(wait)
    near = lambda a, c, d=.6: abs(a - c) < d
    lead(W / 2, H / 2); s = st(); u = max(W, H) / 200; g = box(); size = lambda g: max(g[2] / (W + 24 * u), g[3] / (H + 24 * u)) if W / H > g[2] / g[3] else g[3] / (H + 24 * u)
    check('WHOLE ROOM first: the whole plan and its margin, the arrow where the leader is', s['level'] == 'WHOLE ROOM' and near(g[0], -12 * u) and near(g[2], W + 24 * u) and near(s['me']['x'], W / 2, 1) and near(s['me']['y'], H / 2, 1), (s, g))
    x, y = p.mid('.mapbox'); p.touch('touchStart', [(x, y)]); p.touch('touchMove', [(x - 60, y)]); p.touch('touchEnd', []); p.wait(200); check('a drag there moves nothing', near(box()[0], g[0]) and not st()['free'])
    if p.E('mapBig'): p.E('mapBig=false;render()'); p.wait(200)
    p.tap('.ztag'); s = st(); g = box(); check('a tap on the size: NEAR, half of it, on the leader', s['level'] == 'NEAR' and p.said('.ztag') == 'NEAR' and near(size(g), 1 / 2, .01) and near(s['view']['x'], W / 2, 1.5) and near(s['view']['y'], H / 2, 1.5) and not p.E('mapBig'), (s, g))
    p.tap('.ztag'); s = st(); g = box(); check('CLOSE UP, and kept', s['level'] == 'CLOSE UP' and p.E("localStorage.kd_zoom") == '2' and near(size(g), 1 / 3.5, .01), (s, g))
    # following: still in the middle of the view, moving with the leader past it
    v0 = st()['view']; w, h = g[2], g[3]; lead(W / 2 + .15 * w, H / 2 + .1 * h); s = st(); check('the leader moves in the middle of the view: the view stays', near(s['view']['x'], v0['x'], .01) and near(s['view']['y'], v0['y'], .01) and near(s['me']['x'], W / 2 + .15 * w, 1), s)
    far = min(W + 12 * u - w / 2 - W / 2, .3 * w); lead(W / 2 + .2 * w + .5 * far, H / 2); s = st(); check('further: the view comes along, just enough', near(s['view']['x'], W / 2 + .5 * far, 1.2), (s['view'], W / 2 + .5 * far))
    out = []
    for i in range(24):              # all over the plan, a new place every tenth of a second
        lead(W * (.5 + .45 * ((i * 7 % 24) / 12 - 1)), H * (.5 + .45 * ((i * 5 % 24) / 12 - 1)), 90); q = p.E("()=>{const s=KDMapLive.state(),b=s.box.split(' ').map(Number);return [s.me.x-b[0],s.me.y-b[1],b[2],b[3],b[0],b[1]]}")
        if not (-.5 <= q[0] <= q[2] + .5 and -.5 <= q[1] <= q[3] + .5) or q[4] < -12 * u - .1 or q[5] < -12 * u - .1 or q[4] + q[2] > W + 12 * u + .1 or q[5] + q[3] > H + 12 * u + .1: out.append([round(z, 1) for z in q])
    check('wherever the leader goes the arrow is in the view, and the view on the plan', not out, out[:3])
    # looking round
    lead(W / 2, H / 2, 600); s0 = st(); x, y = p.mid('.mapbox'); p.touch('touchStart', [(x, y)])
    for d in (3, 6): p.touch('touchMove', [(x - d, y)])
    check('a finger that hardly moves isn\'t a drag', not st()['free'])
    for d in (20, 40, 60, 80): p.touch('touchMove', [(x - d, y)]); p.wait(20)
    s1 = st(); f = p.E("()=>{const e=document.querySelector('#main .plansvg'),b=e.getAttribute('viewBox').split(' ').map(Number);return Math.min(e.clientWidth/b[2],e.clientHeight/b[3])}"); want = min(s0['view']['x'] + 80 / f, W + 12 * u - g[2] / 2)
    check('a drag looks round, the map under the finger', s1['free'] and near(s1['view']['x'], want, 80 / f * .12 + 1) and s1['view']['x'] > s0['view']['x'] + 5, (s0['view'], s1['view'], want)); t0 = time.time(); p.touch('touchEnd', []); p.wait(150)
    check('letting go isn\'t a tap: no camera\'s picture', not p.E('mapBig')); lead(W / 2 - .02 * W, H / 2, 200); p.wait(1500); s2 = st(); check('it stays there while the leader walks', s2['free'] and near(s2['view']['x'], s1['view']['x'], .5), s2['view'])
    p.wait(max(0, int(3700 - (time.time() - t0) * 1000))); a = st()['free']; p.wait(1500); s3 = st(); check('4 seconds after, back to the leader by itself', a and not s3['free'] and not s3['drift'] and near(s3['view']['x'], s3['me']['x'], .21 * g[2]), (a, s3))
    p.touch('touchStart', [(x - 30, y, 0), (x + 30, y, 1)]); p.touch('touchMove', [(x - 90, y, 0), (x + 90, y, 1)]); p.touch('touchEnd', []); p.wait(200); check('two fingers apart: no other size', st()['level'] == 'CLOSE UP' and near(box()[2], g[2])); p.wait(300)
    if p.E('mapBig'): p.E('mapBig=false;render()'); p.wait(200)
    # the camera's picture and back
    p.tapat(x, y); p.wait(300); a = p.E('mapBig'); p.tap('.thumb'); check('a tap: the camera\'s picture in its place, and the map again, the size kept', a and not p.E('mapBig') and st()['level'] == 'CLOSE UP', a)
    # the glide, and what's no glide
    lead(W * .4, H / 2, 700); p.E("()=>{window.__xs=[];const f=()=>{const m=KDMapLive.state().me;__xs.push(m?m.x:null);if(__xs.length<60)requestAnimationFrame(f)};requestAnimationFrame(f);const o=new MutationObserver(l=>{window.__redraw=(window.__redraw||0)+l.length});o.observe(document.getElementById('main'),{childList:true});0}")
    lead(W * .4 + .12 * max(W, H), H / 2, 1300); xs = p.E('__xs'); mid = sorted({round(v, 2) for v in xs if W * .4 + 1 < v < W * .4 + .12 * max(W, H) - 1}); check('between two answers the arrow glides', len(mid) >= 2 and xs == sorted(xs), [round(v, 1) for v in xs][:40])
    check('walking about draws none of the page again', not p.E('window.__redraw||0'), p.E('window.__redraw||0'))
    lead(W * .1, H * .2, 0); xs = []
    for _ in range(12): xs.append(p.E('KDMapLive.state().me.x')); p.wait(30)
    check('a jump across the room is no glide', not any(W * .1 + 3 < v < W * .4 + .12 * max(W, H) - 3 for v in xs), [round(v) for v in xs])
    # another room: placed at once, on the leader
    M = kit.map['rooms']; other = next(r for r, q in M.items() if q.get('plan') and q['tris'] and int(r) != R.room and q['plan']['w'] > 60 and q['plan']['h'] > 60); q = M[other]['plan']; tr = M[other]['tris'][0]; cx, cz = (tr[0] + tr[2] + tr[4]) / 3, (tr[1] + tr[3] + tr[5]) / 3
    p.E("([a,b])=>{a.forEach(x=>__poke(x[0],x[1]));0}", [[[(R.P + 0x14C) & 0x1FFFFF, int(other).to_bytes(4, 'little').hex()], [(T + 0x34) & 0x1FFFFF, (round(cx) & 0xFFFFFFFF).to_bytes(4, 'little').hex()], [(T + 0x3C) & 0x1FFFFF, (round(cz) & 0xFFFFFFFF).to_bytes(4, 'little').hex()]], 0]); p.wait(500); s = st()
    check('a new room: the arrow and the view there at once, the size kept', s['level'] == 'CLOSE UP' and near(s['me']['x'], (cx - q['x0']) * q['k'], 1) and near(s['me']['y'], (q['z0'] - cz) * q['k'], 1) and not s['gliding'], s)
    p.pg.reload(); p.wait(1200); check('the size is there after a restart', p.E("setTab('map');KDMapLive.state().level") == 'CLOSE UP'); p.tap('.ztag'); check('and round to WHOLE ROOM', st()['level'] == 'WHOLE ROOM')
    # the line to the way out
    at_step(p, 0); v = p.E(LOOK); hop = p.E("r=>{const M=kitMap();return M.rooms[r].exits.map(e=>e.to[0]).filter(t=>M.rooms[t]&&M.rooms[t].exits.some(e=>e.at&&e.to.includes(r)))[0]}", v['room']); e = next(z for z in M[str(hop)]['exits'] if v['room'] in z['to'] and z['at']); q = M[str(hop)]['plan']; uu = max(q['w'], q['h']) / 200; rx, ry = (e['at'][0] - q['x0']) * q['k'], (q['z0'] - e['at'][1]) * q['k']
    ox, oy = (q['w'] * .1 if rx > q['w'] / 2 else q['w'] * .9), (q['h'] * .1 if ry > q['h'] / 2 else q['h'] * .9); p.poke(R.P + 0x14C, hop); p.poke(T + 0x34, round(q['x0'] + ox / q['k'])); p.poke(T + 0x3C, round(q['z0'] - oy / q['k'])); p.wait(600)
    l = p.E("()=>{const e=document.querySelector('.way line');return e&&e.style.display!=='none'?['x1','y1','x2','y2'].map(a=>+e.getAttribute(a)):null}"); d = ((rx - ox) ** 2 + (ry - oy) ** 2) ** .5
    check('NEXT\'s way out: a line from the arrow to the ringed door', bool(l) and near(((l[0] - ox) ** 2 + (l[1] - oy) ** 2) ** .5, 13 * uu, 1.5) and near(((l[2] - rx) ** 2 + (l[3] - ry) ** 2) ** .5, 10 * uu, 1.5), (l, rx, ry, ox, oy, d))
    p.poke(T + 0x34, round(e['at'][0])); p.poke(T + 0x3C, round(e['at'][1])); p.wait(600); check('at the door the line goes', p.E("(document.querySelector('.way line')||{style:{display:'none'}}).style.display") == 'none'); p.close()
    # over the game, shut: nothing moves
    p = Link(b, R, 'duo-panel', kit, errs); p.E("setTab('map')"); p.wait(400); moved = []
    for i in range(8): p.poke(T + 0x34, round(pl['x0'] + (W / 2 + i * 3) / k)); p.wait(60); moved.append(p.E('KDMapLive.state().gliding'))
    check('the panel shut: no glide to spend the battery on', not any(moved), moved); p.close()


def words(b, kit, dev):
    p = page(b, kit, dev, 'story'); o = []; n = p.E('KDGuide.STEPS.length'); tall = 0
    def sheet(what):
        nonlocal tall
        p.E('q=>openPop(q)', what); p.wait(30); c = p.clipped('#pop'); v = p.over('#pop')
        r = p.E("()=>{const e=document.getElementById('popin'),b=e.getBoundingClientRect(),a=document.getElementById('app').getBoundingClientRect(),s=getComputedStyle(e);let y=e.scrollHeight>e.clientHeight+1;return [b.left>=a.left-1&&b.right<=a.right+1&&b.top>=a.top-1&&b.bottom<=a.bottom+1,y,s.overflowY,e.scrollHeight/e.clientHeight,[...e.querySelectorAll('[data-t]')].map(x=>x.dataset.t).join(' ').slice(0,60)]}")
        tall = max(tall, r[3])
        if c or v or not r[0] or r[1] and r[2] not in ('auto', 'scroll'): o.append((what, r[4], c[:2], v[:2], r[:4]))
        p.E('closePop()')
    for i in range(n + 1):
        for need in (False, True):
            a = p.E(STEP, [i, need, []])
            if need and not a['first']: continue
            until(p, "a=>{const v=__in()&&KDStory.look(S());return !!v&&v.i===a[0]&&v.room===a[1]&&(document.querySelector('.nextcard')||{getAttribute(){return ''}}).getAttribute('aria-label')==='NEXT, '+a[2]+'. TAP FOR A HINT'}", [a['i'], a['room'], a['place']]); sheet({'view': 'hint'})
            m = p.clipped('#main') + p.over('#main')
            if m: o.append(('the STORY tab at step %d' % (i + 1), m[:2]))
    p.E("setTab('map');0"); p.wait(250)
    for i in range(n + 1):              # the strip under the map: the place, the door and how far, on one line
        a = p.E(STEP, [i, False, []]); until(p, "a=>__in()&&(document.querySelector('.next')||{getAttribute(){return ''}}).getAttribute('aria-label')==='NEXT, '+a+'. TAP FOR A HINT'", a['place']); m = p.clipped('.next') + p.over('.next')
        if m: o.append(('the strip at step %d' % (i + 1), m[:2]))
    p.E("setTab('story');0"); p.wait(250); c = 0
    for own in ([123], [144]):          # what can wait: with the thing in the nave there, and gone
        at_step(p, 0, more=[x for x in p.E('KDGuide.ASIDE.map(a=>a[3])') if x and x != 144] + own)
        for i in p.E('KDStory.look(S()).asides.map(a=>a.i)'): c += 1; sheet({'view': 'aside', 'i': i})
        for r in (65, 60, 61):          # its rows from the room one of them is in (the longest row there is), and with some of them shut
            p.poke(p.ram.P + 0x14C, r); p.wait(420); m = p.clipped('#main') + p.over('#main'); z = p.E("()=>[...document.querySelectorAll('.oprow')].map(e=>[e.clientHeight,e.scrollWidth-e.clientWidth]).filter(q=>q[0]<43||q[1]>1)")
            if m or z: o.append(('STILL OPEN from room %d' % r, m[:2], z[:2]))
        p.poke(p.ram.P + 0x14C, 83)
    at_step(p, 20, more=range(0, 92)); sheet({'view': 'parts'}); at_step(p, 0); sheet({'view': 'parts'})
    check('%s: every hint, the %d still open and part by part: nothing cut, nothing over another (the longest is %.1f of the page)' % (dev, c, tall), not o, o[:3]); p.close()


def shapes(b, kit, dev):
    p = page(b, kit, dev); o = []
    def say(what, bad):
        if bad: o.append((what, bad))
    q = p.E("()=>{const s=S();let r=0,n=0;for(const id in kitMap().rooms){const l=KDStory.lives(s,+id).length;if(l>n){n=l;r=+id}}return [r,n]}"); p.poke(p.ram.P + 0x14C, q[0]); p.wait(450)
    for sel, w, h in (('.next', 200, 43.5), ('.ztag', 47.5, 43.5), ('.foetab', 47.5, 47.5)):
        z = p.box(sel); say(sel, 'missing' if not z else [round(v) for v in z] if z[2] < w or z[3] < h else 0)
    m, a, f, nx = (p.box(s) for s in ('.mapbox', '.ztag', '.foetab', '.next')); ins = lambda c, d: c[0] >= d[0] - 1 and c[1] >= d[1] - 1 and c[0] + c[2] <= d[0] + d[2] + 1 and c[1] + c[3] <= d[1] + d[3] + 1
    say('the corners in the map', not (ins(a, m) and ins(f, m))); say('the corners apart', not (f[1] + f[3] <= a[1] or f[0] + f[2] <= a[0])); say('the map over the strip', m[1] + m[3] > nx[1] + 1)
    say('map words', p.clipped('#main') + p.over('.next')); p.tap('.foetab'); say('what lives here', p.clipped('#pop') + p.over('#pop')); say('its cards', p.E("document.querySelectorAll('.life').length") != q[1]); p.tap('#pop .sheet', wait=200)
    p.tap('.next'); say('the hint', not p.seen('#pop') or p.clipped('#pop')); p.tap('#pop .sheet', wait=200); p.E("setTab('story')"); p.wait(350); say('the STORY tab', p.clipped('#main') + p.over('#main'))
    z = p.box('#main'); say('its parts on the page', [s for s in ('.nextcard', '.openlist', '.prog') if not p.box(s) or not ins(p.box(s), z)])
    for sel in ('.nextcard', '.prog', '.oprow'): z = p.box(sel); say(sel, [round(v) for v in z] if not z or z[2] < 47.5 or z[3] < 43.5 else 0)
    low = p.E("()=>{const e=document.querySelector('.prog');return e.scrollHeight-e.clientHeight}"); say('PROGRESS runs out of its box', low if low > 1 else 0); z = p.box('.oplist'); say('no room for one of STILL OPEN', z[3] if z[3] < 43 else 0)
    check('%s: the strip, the corners, the sheets and the STORY tab' % dev, not o, o); p.close()


def main():
    a = sys.argv[1:] or list(DEVICES)
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=['--disable-gpu', '--allow-file-access-from-files']); kit = make_kit((Ram('late').cam,))
        if a[0] == 'rules': rules(b, kit)
        elif a[0] == 'lives': lives(b, kit)
        elif a[0] == 'map': moving(b, kit)
        elif a[0] == 'words':
            for d in a[1:] or DEVICES: words(b, kit, d)
        else:
            for d in a: shapes(b, kit, d)
        b.close()
    return check.end(errs)


if __name__ == '__main__': sys.exit(main())
