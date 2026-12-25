#!/usr/bin/env python3
"""The Link page with the kit (0.3, 0.4: the pictures the menu makes from the player's disc into files/gen/kit, listed in kit/manifest.json):
- the quiet screen (the title screen, loads, nothing linked; Dual Playbook 05): the title painting with LINK beneath, dimmed, else
  KOUDELKA LINK in the menu's letters;
- the party: each member's tarot card (card/0-2, by the id at character +0x404) as their card, their face (face/0-2) in the small
  badges; a 0.3 kit (no cards) puts its heads on the cards; else their initial (RAM: ~/koudelka-work/ram/field.hex, the user's slot 1);
- battle: each enemy's picture (foe/<type>, the u16 at enemy +0x404), else its letter (RAM: battle.hex, the new game's first battle,
  the Werewolf, 0x114).
The stand-ins for the kit's pictures are made up (one colour each, at the real pictures' sizes), so nothing of the game is used here.
   python3 link_kit_test.py"""
import json, os, shutil, sys, tempfile
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from link_mock import MOCK, playing
D = os.environ.get('KDROOT') or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
PAGE = 'file://' + D + '/app/assets/link/index.html'
WORK = os.environ.get('KOUDELKA_WORK') or os.path.expanduser('~/koudelka-work')
GEN = tempfile.mkdtemp(prefix='kdlinkkit-')
PICS = {'title': (291, 220), 'word': (156, 23), 'sacnoth': (275, 48), 'card/0': (52, 96), 'card/1': (52, 96), 'card/2': (52, 96),
        'face/0': (32, 40), 'face/1': (32, 40), 'face/2': (32, 40), 'foe/114': (139, 189)}
for k, (w, h) in PICS.items():
    os.makedirs(os.path.dirname(os.path.join(GEN, 'kit', k)), exist_ok=True)
    Image.new('RGBA', (w, h), (90, 80, 60, 255)).save(os.path.join(GEN, 'kit', k + '.png'))
MAN = json.dumps({'v': 2, 't': 1765300000000, 'disc': 1, 'pics': {k: {'w': w, 'h': h} for k, (w, h) in PICS.items()}})
# 0.3's kit (v 1): heads as face/0-2, no SACNOTH, no cards (its sizes; the same stand-in files serve)
MAN1 = json.dumps({'v': 1, 't': 1765200000000, 'disc': 1, 'pics': {'title': {'w': 291, 'h': 220}, 'word': {'w': 156, 'h': 23}, 'face/0': {'w': 47, 'h': 55},
                   'face/1': {'w': 45, 'h': 63}, 'face/2': {'w': 35, 'h': 63}, 'foe/114': {'w': 139, 'h': 189}}})
def ramhex(name):
    f = os.path.join(WORK, 'ram', name + '.hex')
    if not os.path.exists(f): return None
    h = open(f).read().strip(); return json.dumps(playing(h) if name == 'field' else h)
RAM = json.dumps('00' * 0x200000)   # nothing running: every root is 0, so the page waits for the game
ok_all = []
def check(name, cond, extra=''):
    ok_all.append(bool(cond)); print(('PASS ' if cond else 'FAIL ') + name, extra, flush=True)

def main():
    from playwright.sync_api import sync_playwright
    errs = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-gpu'])
        def page(gen, panel=False, size=(1240, 1080), ram=None):
            pg = b.new_page(viewport={'width': size[0], 'height': size[1]}, device_scale_factor=1)
            pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
            if gen is not None: pg.add_init_script('window.__GEN=%s;' % json.dumps(gen))
            pg.add_init_script(MOCK % (ram or RAM, 'true' if panel else 'false'))
            pg.goto(PAGE); pg.wait_for_timeout(1200)
            pg.evaluate("typeof initGo==='function'&&document.getElementById('init')&&!document.getElementById('init').classList.contains('hide')&&initGo()")
            pg.wait_for_timeout(1500)
            return pg
        look = """(()=>{var w=document.getElementById('wait');if(!w)return null;var l=w.querySelector('.logo'),i=l&&l.querySelector('img.title'),s=l&&l.querySelector('img.sac');
          var t=[...w.querySelectorAll('[data-t]')].map(e=>e.dataset.t).join(' | ');
          if(!i)return {pic:false,text:t,op:l?+getComputedStyle(l).opacity:null};
          var r=i.getBoundingClientRect(),m=document.getElementById('main').getBoundingClientRect(),q=s&&s.getBoundingClientRect(),rem=parseFloat(getComputedStyle(document.documentElement).fontSize);
          var inn=x=>x.top>=m.top-1&&x.bottom<=m.bottom+1&&x.left>=m.left-1&&x.right<=m.right+1;
          return {pic:true,nw:i.naturalWidth,nh:i.naturalHeight,w:r.width,h:r.height,top:r.top,op:+getComputedStyle(l).opacity,src:i.getAttribute('src'),
                  inside:inn(r)&&(!q||inn(q)),text:t,rem:rem,both:q?(r.bottom-q.top)/rem:r.height/rem,
                  sac:q?{nw:s.naturalWidth,w:q.width,h:q.height,bottom:q.bottom,cx:q.left+q.width/2,tcx:r.left+r.width/2,src:s.getAttribute('src')}:null}})()"""

        # no kit yet: the menu's letters, dimmed
        pg = page(None)
        q = pg.evaluate(look)
        check('no kit: KOUDELKA LINK in the menu\'s letters, dimmed', q and not q['pic'] and 'KOUDELKA' in q['text'] and 'LINK' in q['text'] and q['op'] == 0.5, q)
        check('no kit: no words but the logo\'s (0.9, the quiet screen)', q and q['text'] == 'KOUDELKA | LINK', q and q['text'])
        pg.close()

        # the kit made: the title picture, dimmed, inside the page
        pg = page({'dir': GEN, 'files': {'kit/manifest.json': MAN}})
        q = pg.evaluate(look)
        check('kit: the title picture from files/gen/kit, loaded', q and q['pic'] and q['nw'] == 291 and q['nh'] == 220 and q['src'].startswith('file://' + GEN + '/kit/title.png'), q)
        check('kit: dimmed (50%) and in proportion', q and q.get('op') == 0.5 and abs(q['w'] / q['h'] - 291 / 220) < 0.02, q)
        sc = q and q['sac']
        check('kit: no publisher card', not sc and not pg.locator('#wait img.sac').count())
        check('kit: title at 190 Link pixels with LINK subtitle', q and abs(q['both'] - 190)<1 and q['inside'] and q['text']=='LINK', q)
        # the menu remaking it (a new time in the manifest) reaches the page within 30 s; checked by moving the clock on
        pg.evaluate("__GEN.files['kit/manifest.json']=JSON.stringify(Object.assign(JSON.parse(__GEN.files['kit/manifest.json']),{t:1765300099999}));kitM.at-=31000;last={};render()")
        pg.wait_for_timeout(300)
        check('a remade kit is picked up', '1765300099999' in (pg.evaluate(look) or {}).get('src', ''))
        pg.close()

        # a manifest that isn't one, or no title in it: the letters
        pg = page({'dir': GEN, 'files': {'kit/manifest.json': '{"v":1,"pics":{}}'}})
        q = pg.evaluate(look)
        check('a kit without the title picture: the letters', q and not q['pic'] and 'KOUDELKA' in q['text'], q)
        pg.close()

        # one screen (THIS SCREEN's panel): the picture fits the panel too
        pg = page({'dir': GEN, 'files': {'kit/manifest.json': MAN}}, panel=True, size=(1920, 1080))
        pg.evaluate("railToggle()"); pg.wait_for_timeout(500)
        q = pg.evaluate(look)
        check('the panel: title and LINK fit it', q and q['pic'] and not q['sac'] and q['inside'] and q['text']=='LINK', q)
        pg.close()

        # a 0.3 kit (no SACNOTH): the title picture alone, as tall as before
        pg = page({'dir': GEN, 'files': {'kit/manifest.json': MAN1}})
        q = pg.evaluate(look)
        check('a 0.3 kit: the title picture alone, 190 Link pixels tall', q and q['pic'] and not q['sac'] and abs(q['both'] - 190) < 1, q)
        pg.close()

        # ---- the party: tarot cards from the kit (field.hex: the user's slot 1, all three in the party)
        imgs = """(sel)=>[...document.querySelectorAll(sel)].map(e=>{var i=e.querySelector('img'),r=e.getBoundingClientRect(),ir=i&&i.getBoundingClientRect();
          return {pic:e.classList.contains('pic'),tc:e.classList.contains('tc'),src:i?i.getAttribute('src'):'',nw:i?i.naturalWidth:0,
            inside:!!i&&ir.left>=r.left-.5&&ir.right<=r.right+.5&&ir.top>=r.top-.5&&ir.bottom<=r.bottom+.5,bw:r.width,bh:r.height,
            t:[...e.querySelectorAll('[data-t]')].map(x=>x.dataset.t).join(''),type:e.dataset.type||''}})"""
        F = ramhex('field')
        if F:
            pg = page({'dir': GEN, 'files': {'kit/manifest.json': MAN}}, ram=F, size=(1240, 1080))
            pg.evaluate("setTab('party')"); pg.wait_for_timeout(600)
            fs = pg.evaluate(imgs, '#main .tarot')
            ids = sorted({x['src'].split('/kit/')[1].split('.png')[0] for x in fs if x['pic']})
            check('party cards: each is its tarot card from the kit, loaded, no frame of the page\'s own', len(fs) == 3 and all(x['pic'] and x['tc'] and x['nw'] == 52 and x['inside'] and not x['t'] for x in fs), fs)
            check('party cards: the three tarot cards, by id', ids == ['card/0', 'card/1', 'card/2'], ids)
            check('party cards: card-shaped (52 x 96)', fs and all(abs(x['bw'] / x['bh'] - 52 / 96) < 0.03 for x in fs), [(round(x['bw']), round(x['bh'])) for x in fs])
            check('party cards: nothing spills out of its panel', not pg.evaluate("""[...document.querySelectorAll('#main .card')].filter(e=>e.scrollWidth>e.clientWidth+1||e.scrollHeight>e.clientHeight+1).length"""))
            pg.close()
            # a 0.3 kit (no tarot cards): its heads on the cards, as 0.3 had them
            pg = page({'dir': GEN, 'files': {'kit/manifest.json': MAN1}}, ram=F)
            pg.evaluate("setTab('party')"); pg.wait_for_timeout(600)
            fs = pg.evaluate(imgs, '#main .tarot')
            check('party, a 0.3 kit: the heads (face/0-2) on the framed cards', len(fs) == 3 and all(x['pic'] and not x['tc'] and '/kit/face/' in x['src'] for x in fs), [x['src'][-24:] for x in fs])
            pg.close()
            # a kit without heads: the initials, as before
            pg = page({'dir': GEN, 'files': {'kit/manifest.json': json.dumps({'v': 1, 't': 1, 'pics': {'title': {'w': 291, 'h': 220}}})}}, ram=F)
            pg.evaluate("setTab('party')"); pg.wait_for_timeout(600)
            fs = pg.evaluate(imgs, '#main .tarot')
            check('party, no heads in the kit: each card has its initial', len(fs) == 3 and all(not x['pic'] and len(x['t']) == 1 for x in fs), [x['t'] for x in fs])
            pg.close()
            # ---- 0.8: the item popup with the game's description (desc/<id>-<page>, KIT_V 5), made-up pages at the tallest real size
            # (256 x 119); item 115 has three pages here (on the disc: 37), item 76's is blank ({none: 1}, as on the disc)
            DP = dict(PICS); os.makedirs(os.path.join(GEN, 'kit', 'desc'), exist_ok=True)
            for i in range(1, 137):
                for k in range(1, (3 if i == 115 else 1) + 1):
                    if i == 76: continue
                    Image.new('RGBA', (256, 119), (0, 0, 0, 255 if k == 1 else 128)).save(os.path.join(GEN, 'kit', 'desc', '%d-%d.png' % (i, k)))
            DM = {k: {'w': w, 'h': h} for k, (w, h) in PICS.items()}
            for i in range(1, 137):
                for k in range(1, (3 if i == 115 else 1) + 1): DM['desc/%d-%d' % (i, k)] = {'w': 256, 'h': 119, 'none': 1} if i == 76 else {'w': 256, 'h': 119}
            MAN5 = json.dumps({'v': 5, 't': 1765500000000, 'disc': 1, 'map': 1, 'pics': DM})
            pop = """(()=>{var p=document.getElementById('pop'),i=document.getElementById('popin'),d=i.querySelector('.desc'),im=d&&d.querySelector('img'),r=im&&im.getBoundingClientRect(),pr=i.getBoundingClientRect();
              var rem=parseFloat(getComputedStyle(document.documentElement).fontSize);
              return {show:p.classList.contains('show'),desc:d?d.dataset.desc:null,src:im?im.getAttribute('src'):'',nw:im?im.naturalWidth:0,loaded:!!im&&im.complete&&im.naturalWidth>0,
                wr:r?r.width/rem:0,hr:r?r.height/rem:0,inside:!r||(r.left>=pr.left-.5&&r.right<=pr.right+.5&&r.top>=pr.top-.5&&r.bottom<=pr.bottom+.5),
                over:i.scrollHeight>i.clientHeight+1||i.scrollWidth>i.clientWidth+1,t:[...i.querySelectorAll('[data-t]')].map(e=>e.dataset.t)}})()"""
            pg = page({'dir': GEN, 'files': {'kit/manifest.json': MAN5}}, ram=F, size=(1240, 1080))
            pg.evaluate("setTab('items')"); pg.wait_for_timeout(900)
            inv = pg.evaluate("invCache.map(it=>({slot:it.slot,id:it.id,name:it.name,type:it.type,bon:it.bon.filter(v=>v).length}))")
            check('items: the inventory is read (slot 1)', len(inv) > 10, len(inv))
            # the item with the most bonuses (the tallest top half), else the first
            it0 = max(inv, key=lambda x: (x['bon'], -x['slot'])) if inv else None
            if it0:
                pg.click('#main .it >> nth=%d' % inv.index(it0)); pg.wait_for_timeout(400); q = pg.evaluate(pop)
                want = 'desc/%d-1' % it0['id']
                check('items: a tap shows the item with its description from the kit (%s), loaded' % want, q['show'] and q['desc'] == (None if it0['id'] == 76 else want)
                      and (it0['id'] == 76 or (q['loaded'] and q['src'].split('?')[0].endswith('/kit/' + want + '.png'))), q)
                check('items: the description at the page\'s own scale (a Link pixel a pixel: 256 x 119)', it0['id'] == 76 or (abs(q['wr'] - 256) < 0.5 and abs(q['hr'] - 119) < 0.5), q and (q['wr'], q['hr']))
                check('items: with the stats still there (its name) and nothing spilling out of the popup', it0['name'] in ' '.join(q['t']) and not q['over'] and q['inside'] and 'Tap to close' in q['t'], q)
                pg.click('#pop'); pg.wait_for_timeout(300)
                check('items: a tap closes it', not pg.evaluate("document.getElementById('pop').classList.contains('show')"))
            # many pages (the letters and diaries): PREV and NEXT turn them, the count between; the ends hold. From the list, as a player gets there: until
            # 25 Dec 2026 this opened one by hand, and nobody saw that the list had none
            dn = next((i for i, x in enumerate(inv) if x['id'] == 115), None); check('items: the diary (115) is in the list', dn is not None, [x['id'] for x in inv][-6:])
            if dn is not None: pg.click('#main .it >> nth=%d' % dn)
            else: pg.evaluate("openPop({id:115,name:'Made-up Letter'})")
            pg.wait_for_timeout(300); q = pg.evaluate(pop)
            check('a letter: page 1 of 3, with PREV and NEXT', q['show'] and q['desc'] == 'desc/115-1' and '1 / 3' in q['t'] and 'PREV' in q['t'] and 'NEXT' in q['t'] and q['loaded'], q)
            pg.click('#pop .pg .chip >> nth=1'); pg.wait_for_timeout(300); q = pg.evaluate(pop)
            check('a letter: NEXT shows page 2, and the popup stays open', q['show'] and q['desc'] == 'desc/115-2' and '2 / 3' in q['t'] and q['loaded'], q)
            pg.click('#pop .pg .chip >> nth=1'); pg.click('#pop .pg .chip >> nth=1'); pg.wait_for_timeout(300); q = pg.evaluate(pop)
            check('a letter: the last page holds (3 / 3)', q['desc'] == 'desc/115-3' and '3 / 3' in q['t'], q and q['desc'])
            pg.click('#pop .pg .chip >> nth=0'); pg.wait_for_timeout(300); q = pg.evaluate(pop)
            check('a letter: PREV goes back (2 / 3)', q['desc'] == 'desc/115-2', q and q['desc'])
            pg.evaluate("closePop();openPop({id:76,name:'Made-up Nothing'})"); pg.wait_for_timeout(300); q = pg.evaluate(pop)
            check('a blank description (none in the kit): no panel and no note', q['show'] and q['desc'] is None and not any('description' in t for t in q['t']), q)
            pg.evaluate("closePop()"); pg.close()
            # a version 4 kit (0.6, 0.7: no descriptions yet): says they come with the disc pictures
            pg = page({'dir': GEN, 'files': {'kit/manifest.json': MAN}}, ram=F, size=(1240, 1080))
            pg.evaluate("setTab('items')"); pg.wait_for_timeout(900); pg.click('#main .it >> nth=0'); pg.wait_for_timeout(300); q = pg.evaluate(pop)
            check('an older kit: no panel; a line says the description comes with the disc pictures', q['show'] and q['desc'] is None and 'The description comes with the disc pictures' in q['t'], q and q['t'])
            pg.close()
        else: print('SKIP the party: no field.hex')

        # ---- battle: the enemy's picture by its type (battle.hex: the Werewolf, 0x114)
        Bt = ramhex('battle')
        if Bt:
            pg = page({'dir': GEN, 'files': {'kit/manifest.json': MAN}}, ram=Bt, size=(1240, 1080))
            pg.wait_for_timeout(500)
            fo = pg.evaluate(imgs, '#main .foe')
            check('battle: the Werewolf (type 114) is drawn from foe/114, loaded, inside its box', fo and fo[0]['type'] == '114' and fo[0]['pic'] and fo[0]['nw'] == 139
                  and fo[0]['inside'] and '/kit/foe/114.png' in fo[0]['src'], fo)
            check('battle: an enemy with no picture keeps its letter', all(x['pic'] or x['t'] in 'ABC' for x in fo), fo)
            fb = pg.evaluate(imgs, '#main .prow .face')
            check('battle: the party rows show their faces from the kit (32 x 40, in boxes of that shape)', fb and all(x['pic'] and x['nw'] == 32 and '/kit/face/' in x['src'] and x['inside']
                  and abs(x['bw'] / x['bh'] - 0.8) < 0.05 for x in fb), fb)
            pg.close()
            pg = page(None, ram=Bt)
            pg.wait_for_timeout(500)
            fo = pg.evaluate(imgs, '#main .foe')
            check('battle, no kit: the letters, no pictures', fo and all(not x['pic'] and x['t'] in 'ABC' for x in fo) and pg.evaluate("document.querySelectorAll('img').length") == 0, fo)
            pg.close()
        else: print('SKIP the battle: no battle.hex')
        b.close()
    check('no page errors', not errs, errs)

try: main()
finally: shutil.rmtree(GEN, ignore_errors=True)
print('ALL PASS' if all(ok_all) else 'FAILED %d' % ok_all.count(False))
sys.exit(0 if all(ok_all) else 1)
