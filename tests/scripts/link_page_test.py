"""The Link page (app/assets/link/index.html) in headless Chromium, as Koudelka Dual shows it, on RAM from the driver.
RAM: ~/koudelka-work/ram/field.hex (the user's slot 1, Disc 4, room 89) and battle.hex (the new game's first battle), made by
kd_ramdump.py. The page's numbers and names are checked against the same RAM read here in Python.
Checks: party, skills (0.15: from the strip under the party's cards; link_party_test.py has the rest), items, the item popup, the walked
map, battle, FF, save states, nothing from the game shipped (no pictures, no tables but the enemies' names (0.16, link_names_test.py), no files fetched but the app's own scripts), text fitting its panels, and the one-screen slide-in panel.
Pictures go to shots/ (drawn letters and shapes only; they show the player's names and items, so keep them out of anything shared).
Usage: KDROOT=~/.cache/koudelka-dual-build python3 tests/scripts/link_page_test.py
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from link_mock import MOCK, playing
from playwright.sync_api import sync_playwright
KDROOT = os.environ.get('KDROOT') or os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
WORK = os.environ.get('KOUDELKA_WORK') or os.path.expanduser('~/koudelka-work')
PAGE = 'file://' + KDROOT + '/app/assets/link/index.html'


class Ram:
    def __init__(s, path):
        with open(path) as f: s.hex = f.read().strip()
        if path.endswith('field.hex'): s.hex = playing(s.hex)
        s.b = bytes.fromhex(s.hex)
    def u8(s, a): return s.b[a & 0x1FFFFF]
    def u16(s, a): a &= 0x1FFFFF; return s.b[a] | s.b[a + 1] << 8
    def s16(s, a): v = s.u16(a); return v - 0x10000 if v >= 0x8000 else v
    def u32(s, a): a &= 0x1FFFFF; return int.from_bytes(s.b[a:a + 4], 'little')
    def s32(s, a): v = s.u32(a); return v - 0x100000000 if v >= 0x80000000 else v
    def ptr(s, a): v = s.u32(a); return v if 0x80010000 <= v < 0x80200000 else 0
    def text(s, a, n):
        o = ''
        for i in range(n):
            c = s.u8(a + i)
            if not c: break
            o += ' ' if c == 95 else chr(c)
        return o


def le32(v): return (v & 0xFFFFFFFF).to_bytes(4, 'little').hex()


res, errs = {}, []
TEXTS = "(sel)=>[...document.querySelectorAll(sel+' [data-t]')].map(e=>e.dataset.t.replace(/\\u00a0/g,'').trim())"
OVER = """(sel)=>{const o=[];document.querySelectorAll(sel).forEach(e=>{if(e.scrollWidth>e.clientWidth+1||e.scrollHeight>e.clientHeight+1)o.push(e.className+' '+e.scrollWidth+'x'+e.scrollHeight+' in '+e.clientWidth+'x'+e.clientHeight)});return o}"""
os.makedirs('shots', exist_ok=True)


REQS = []


def open_page(b, ram, panel=False, size=(640, 480), dpr=2):
    pg = b.new_page(viewport={'width': size[0], 'height': size[1]}, device_scale_factor=dpr)
    pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    pg.on('request', lambda r: REQS.append(r.url))
    pg.add_init_script(MOCK % (json.dumps(ram.hex), 'true' if panel else 'false'))
    pg.goto(PAGE); pg.wait_for_timeout(1500)
    return pg


def shipped_nothing(pg, tag):
    res[tag + ': no pictures, no game tables'] = pg.evaluate(
        "document.querySelectorAll('img').length===0&&['ITEMS','MON','DESC','SPELLS','FONT_PNG','FONT_W','ROOMS','BGS'].every(k=>window[k]===undefined)")
    # what the page asks for: its own references (file:// loads leave no performance entries) and Chromium's requests
    src = open(os.path.join(KDROOT, 'app', 'assets', 'link', 'index.html'), encoding='utf-8').read()
    refs = re.findall(r'''(?:src|href)\s*=\s*["']([^"'#][^"']*)["']|url\(\s*["']?([^)"']+)''', src)
    refs = sorted({a or b_ for a, b_ in refs if not (a or b_).startswith(('data:', 'javascript:'))})
    css = pg.evaluate("[...document.styleSheets].flatMap(s=>[...s.cssRules].map(r=>r.cssText)).filter(t=>/url\\((?!\"?data:)/.test(t))")
    mine = ['../menu/menufont.js', '../menu/screen.js'] + [n + '.js' for n in ('endcard', 'ending', 'foenames', 'guide', 'maplive', 'story', 'tour')]   # 0.14: the page's own files
    other = [u for u in REQS if not u.endswith(tuple(['/link/index.html'] + [m.replace('..', '') if m.startswith('..') else '/link/' + m for m in mine]))]
    print(tag, 'references', refs, 'requests', len(REQS), 'other', other, 'css urls', css)
    res[tag + ': fetches only the app\'s own scripts'] = refs == sorted(mine) and not other and not css


with sync_playwright() as p:
    b = p.chromium.launch(args=['--disable-gpu'])

    # ---------------- the field: the user's slot 1 ----------------
    R = Ram(os.path.join(WORK, 'ram', 'field.hex'))
    A = R.ptr(0x800AF470); P = R.ptr(A + 0x328); G = R.ptr(0x800B4DD0)
    size = R.u8(G + 0x1FB)
    chars = [R.ptr(P + 0xC0 + 4 * i) for i in range(size)]
    want = [{'name': R.text(c + 0x146, 12), 'hp': R.s16(c + 0x410), 'mhp': R.s16(c + 0x412), 'lv': R.u8(c + 0x477)} for c in chars]
    print('RAM: party', want)
    pg = open_page(b, R)
    res['DUAL: the start screen gives way to the game'] = pg.evaluate("DUAL&&document.getElementById('init').className==='hide'")
    pg.evaluate("setTab('party')"); pg.wait_for_timeout(500)
    cards = [pg.evaluate("(i)=>[...document.querySelectorAll('#main .card')[i].querySelectorAll('[data-t]')].map(e=>e.dataset.t.replace(/\\u00a0/g,'').trim())", i) for i in range(len(want))]
    for i, w in enumerate(want):
        t = cards[i]
        res['party %d: %s, HP %d/%d as in RAM' % (i, w['name'], w['hp'], w['mhp'])] = \
            w['name'] in t and 'LV' not in t and 'EXP' not in t and 'STR' not in t and 'NEXT' in t and 'WPN' in t and str(w['hp']) in t and str(w['mhp']) in t
        pg.locator('#main .summary').nth(i).click()
        detail = pg.evaluate(TEXTS, '#popin')
        res['details for '+w['name']] = all(x in detail for x in [w['name'],'LV',str(w['lv']),'EXP','STR','LUC','ARMOUR','ACCESSORY 2']) and not pg.evaluate(OVER,'#popin, .sheet .row')
        pg.locator('#popin').click()
        assert not pg.locator('#pop').is_visible()
    o = pg.evaluate(OVER, '#main .row, #main .card, #main'); print('party overflow', o)
    res['party: every row fits'] = not o
    pg.screenshot(path='shots/link_party.png')

    spells = [R.text(0x800AEBFE + k * 0x8C, 16) for k in range(15)]
    pg.locator('#main .skbtn').click(); pg.wait_for_timeout(600)
    res['skills: the strip under the cards opens them'] = pg.evaluate("tab==='skills'&&document.querySelectorAll('#main .training').length") == len(want)
    res['skills: the 15 spell names read from RAM'] = pg.evaluate("spellNames") == spells
    t = pg.evaluate(TEXTS, '#main'); print('skills labels', [x for x in t if '.' in x or x.isupper()][:30])
    res['skills: no unnamed spells'] = not any(x.startswith('SP') and x[2:].isdigit() for x in t)
    o = pg.evaluate(OVER, '#main .skc, #main .row, #main .card'); print('skills overflow', o)
    res['skills: every cell fits'] = not o
    pg.screenshot(path='shots/link_skills.png')

    inv, ids = [], {}
    for k in range(56):   # 48 places for things, 8 for letters and diaries (RAM-MAP, "Items"); link_items_test.py has the rest
        a = G + 0x224 + k * 0x94
        if not R.u8(a + 0x18): continue
        inv.append(R.text(a + 0x1E, 28)); ids.setdefault(str(R.u8(a + 0x1B)), []).append(inv[-1])

    def shared(names):
        """the words every name ends with, or '' (the page then keeps the first it saw)"""
        w = [n.split(' ') for n in names]; k = 0
        while all(k < len(x) for x in w) and len({x[len(x) - 1 - k] for x in w}) == 1: k += 1
        return ' '.join(w[0][len(w[0]) - k:]) if k else ''
    pg.evaluate("setTab('items')"); pg.wait_for_timeout(1500)
    shown = pg.evaluate("invCache.map(i=>i.name)")
    print('items: RAM %d, page %d' % (len(inv), len(shown)))
    res['items: every place of the bag, letters too, named as in RAM'] = shown == inv and len(inv) > 0
    pg.evaluate("walkSave()")
    learned = json.loads(pg.evaluate("localStorage.getItem('kd_iname')") or '{}')
    bad = {}
    for k, v in learned.items():
        s = shared(ids.get(k, ['']))
        # names that share words: exactly those words, in any order seen; none shared: the order seen decides, so any name's ending
        if k not in ids or (v != s if s else not any(n.endswith(v) for n in ids[k])): bad[k] = (v, ids.get(k))
    print('items: %d IDs remembered, %d with more than one name, e.g. %s; wrong: %s' % (len(learned), sum(len(set(v)) > 1 for v in ids.values()),
          [(k, learned.get(k)) for k, v in ids.items() if len(set(v)) > 1][:3], bad))
    res['items: names remembered by ID, the shared words where an ID has several (for drops)'] = len(learned) == len(ids) and not bad
    o = pg.evaluate(OVER, '#main .it'); res['items: every row fits'] = not o; print('items overflow', o)
    pg.screenshot(path='shots/link_items.png')
    for n, which in ((0, 'first'), (len(shown) - 1, 'last')):
        pg.locator('#main .it').nth(n).click(); pg.wait_for_timeout(200)
        res['a tap on the %s item shows that item' % which] = pg.evaluate("document.getElementById('pop').className==='show'") and inv[0 if n == 0 else -1] in pg.evaluate(TEXTS, '#pop')
        pg.evaluate("closePop()")

    # the walked map: play-state switches set as walking about, then the leader moved by poking its position
    room = R.u32(P + 0x14C); L = chars[0]; Tp = R.ptr(L + 0x1B8); x0, z0 = R.s32(Tp + 0x34), R.s32(Tp + 0x3C)
    pg.evaluate("__poke(0x800AE630,'00000000');__poke(0x800AC734,'%s');__poke(%d,'%s')" % (le32(0x00F00140), A + 0x398, le32(2)))
    pg.evaluate("setTab('map')"); pg.wait_for_timeout(400)
    def move(x, z, wait=350):
        pg.evaluate("__poke(%d,'%s');__poke(%d,'%s')" % (Tp + 0x34, le32(x), Tp + 0x3C, le32(z))); pg.wait_for_timeout(wait)
    for k in range(6): move(x0 + 150 * k, z0)
    n = pg.evaluate("(r)=>Object.keys(WALK[r]||{}).length", room)
    cells = {(x0 + 150 * k) // 128 for k in range(1, 6)}
    print('map: room', room, 'from', x0, z0, 'cells', n, 'expected about', len(cells))
    res['map: walking marks squares in this room'] = n >= len(cells) - 1 and n >= 3
    res['map: squares and the arrow are drawn'] = pg.evaluate("document.querySelectorAll('#main svg rect').length===Object.keys(WALK[%d]).length&&document.querySelectorAll('#main svg path').length===1" % room)
    pg.screenshot(path='shots/link_map.png')
    pg.evaluate("__poke(%d,'%s')" % (P + 0x14C, le32(room + 1))); pg.wait_for_timeout(400)
    move(x0 + 750, z0, 400)   # the same spot under the new room number: the old room's position, not kept
    res["map: a room change doesn't keep the old room's spot"] = pg.evaluate("(r)=>!WALK[r]", room + 1)
    move(x0 + 3000, z0 + 3000); move(x0 + 3150, z0 + 3000); move(x0 + 3300, z0 + 3000)
    res['map: then the new room fills in'] = pg.evaluate("(r)=>Object.keys(WALK[r]||{}).length", room + 1) >= 2
    pg.evaluate("__poke(0x800AE630,'%s')" % le32(1)); n1 = pg.evaluate("(r)=>Object.keys(WALK[r]||{}).length", room + 1)
    move(x0 + 3600, z0 + 3600); move(x0 + 3750, z0 + 3600)
    res['map: nothing kept with a menu open'] = pg.evaluate("(r)=>Object.keys(WALK[r]||{}).length", room + 1) == n1
    pg.evaluate("__poke(0x800AE630,'00000000');__poke(%d,'%s')" % (P + 0x14C, le32(room)))

    pg.evaluate("document.querySelector('.btn.ff').click()"); pg.wait_for_timeout(100)
    res['FF toggles the game\'s speed through Native.ff (0.9)'] = 'ff2' in pg.evaluate("__sends") and pg.evaluate("Native.__ff") == 1 and 'FAST_FORWARD' not in pg.evaluate("__sends")
    pg.evaluate("document.querySelector('.btn.ff').click()"); pg.wait_for_timeout(100)
    pg.evaluate("openSet()"); pg.wait_for_timeout(200)
    t = pg.evaluate(TEXTS, '#set'); res['SET has the four save state slots'] = 'SAVE STATES' in t and all('SLOT %d' % i in t for i in range(1, 5))
    pg.evaluate("stDo('S',2)"); pg.wait_for_timeout(300)
    res['SAVE on an empty slot saves at once'] = 'save2' in pg.evaluate("__sends") and 'SAVED TO SLOT 2' in pg.evaluate(TEXTS, '#set')
    pg.evaluate("stDo('L',1)"); pg.wait_for_timeout(100)
    armed = 'Tap again to load slot 1. Play since then is lost.' in pg.evaluate(TEXTS, '#set') and 'SURE?' in pg.evaluate(TEXTS, '#set')
    pg.evaluate("stDo('L',1)"); pg.wait_for_timeout(100); armed = armed and 'load1' not in pg.evaluate("__sends")   # a double tap isn't an answer
    pg.wait_for_timeout(300); pg.evaluate("stDo('L',1)"); pg.wait_for_timeout(800)
    res['LOAD asks first, then loads; SET shuts and the top bar says so'] = armed and 'load1' in pg.evaluate("__sends") and not pg.evaluate("document.getElementById('set').className") and 'LOADED SLOT 1' in pg.evaluate(TEXTS, '#loc')
    pg.evaluate("openSet()"); pg.wait_for_timeout(200)
    res['SET lists the walked map'] = 'WALKED MAP' in pg.evaluate(TEXTS, '#set')
    pg.evaluate("closeSet()")
    shipped_nothing(pg, 'field')
    pg.close()

    # ---------------- a battle: the new game's first ----------------
    R = Ram(os.path.join(WORK, 'ram', 'battle.hex'))
    e = R.ptr(0x800AFA58); ehp, emhp = R.s16(e + 0x410), R.s16(e + 0x412)
    A = R.ptr(0x800AF470); P = R.ptr(A + 0x328); c0 = R.ptr(P + 0xC0)
    print('RAM: enemy A HP %d/%d, leader %s HP %d' % (ehp, emhp, R.text(c0 + 0x146, 12), R.s16(c0 + 0x410)))
    pg = open_page(b, R)
    t = pg.evaluate(TEXTS, '#main')
    res['battle: the battle view, the enemy by its name (0.16; ENEMY A until then) with its HP from RAM'] = pg.evaluate("!!document.getElementById('bat')") and 'Werewolf' in t and 'ENEMY A' not in t and str(ehp) in t and str(emhp) in t
    res['battle: BATTLE at the top'] = 'BATTLE' in pg.evaluate(TEXTS, '#loc')
    res['battle: the grid has the party and the enemy'] = pg.evaluate("document.querySelectorAll('#grid .pc').length>=1&&document.querySelectorAll('#grid .em').length>=1")
    o = pg.evaluate(OVER, '#bat .row, #bat .pan'); print('battle overflow', o); res['battle: every row fits'] = not o
    pg.screenshot(path='shots/link_battle.png')
    shipped_nothing(pg, 'battle')
    pg.close()

    # ---------------- one screen: the slide-in panel ----------------
    R = Ram(os.path.join(WORK, 'ram', 'field.hex'))
    pg = open_page(b, R, panel=True, size=(1024, 768))
    g = pg.evaluate("__geom[__geom.length-1]"); print('railGeom', g)
    res['panel: reports its width (3/4 of a 4:3 screen) and an arrow of 48 x 64 px or more'] = bool(g) and abs(g[0] - 0.75) < 0.01 and g[1] * 1024 >= 48 and g[2] * 768 >= 64
    res['panel: see-through over the game'] = pg.evaluate("getComputedStyle(document.body).backgroundColor==='rgba(0, 0, 0, 0)'&&getComputedStyle(document.documentElement).backgroundColor==='rgba(0, 0, 0, 0)'")
    box = lambda sel: pg.evaluate("(s)=>{const r=document.querySelector(s).getBoundingClientRect();return [r.left,r.top,r.right,r.bottom]}", sel)
    a, btn = box('#app'), box('#railBtn')
    res['panel: shut at first, the arrow on the right edge half way up'] = a[0] >= 1023 and abs(btn[2] - 1024) < 1 and abs((btn[1] + btn[3]) / 2 - 384) < 2
    pg.evaluate("railToggle()"); pg.wait_for_timeout(500)
    a, btn = box('#app'), box('#railBtn')
    print('open: app', a, 'arrow', btn)
    res['panel: the arrow slides it in, 768 px wide, the arrow against its edge'] = abs(a[0] - 256) < 1 and abs(btn[2] - 256) < 1 and pg.evaluate("__drawer") == [True]
    pg.screenshot(path='shots/link_panel.png')
    pg.evaluate("railToggle()"); pg.wait_for_timeout(500)
    res['panel: and out again'] = box('#app')[0] >= 1023 and pg.evaluate("__drawer") == [True, False]
    pg.close()

    # ---------------- 0.7: the Konkr Pocket Advance's one screen, 960 x 640 at density 240 (640 x 427 page pixels at 1.5) ----------------
    for name, size, dpr, want_k, want_w in (('Konkr', (640, 427), 1.5, 2, 0.8), ('Pocket Duo top', (1920, 1080), 1, 3, 0.6), ('1024x768 at 2', (1024, 768), 2, 4, 0.75)):
        pg = open_page(b, R, panel=True, size=size, dpr=dpr)
        u = pg.evaluate("parseFloat(document.documentElement.style.fontSize)"); g = pg.evaluate("__geom[__geom.length-1]")
        pg.evaluate("railToggle()"); pg.wait_for_timeout(500)
        a = pg.evaluate("(()=>{const r=document.getElementById('app').getBoundingClientRect();return [r.left,r.top,r.right,r.bottom]})()")
        print(name, 'unit', u, 'device px', u * dpr, 'panel', a, 'geom', g)
        res['%s: the panel at %d device pixels to its pixel, %d%% of the width, inside the screen' % (name, want_k, want_w * 100)] = \
            abs(u * dpr - want_k) < 1e-4 and abs(g[0] - want_w) < 0.01 and a[0] >= -0.5 and a[2] <= size[0] + 0.5 and a[3] <= size[1] + 0.5
        bad = {}
        for tab, sel in (('party', '#main .row, #main .card, #main'), ('skills', '#main .skc, #main .row, #main .card'), ('items', '#main .it'), ('map', '#main .map, #main .mapside, #main .row'), ('story', '#main .row, #main .pan, #main .gauge')):
            pg.evaluate("setTab('%s')" % tab); pg.wait_for_timeout(900 if tab == 'items' else 500)
            o = pg.evaluate(OVER, sel)
            if o: bad[tab] = o[:3]
        print(name, 'overflow', bad or 'none')
        res['%s: every page\'s text fits the panel (party, skills, items, map, story)' % name] = not bad
        pg.close()
    b.close()

for k_, v in res.items(): print(('PASS ' if v else 'FAIL ') + k_)
print('ERRORS:', errs or 'none'); print('ALL PASS' if all(res.values()) and not errs else 'FAILED')
