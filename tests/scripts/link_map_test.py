#!/usr/bin/env python3
"""The Link page's MAP (0.5, 0.6): the kit's room map (kit/map.json, which the menu makes from the disc with kdmap.js), on the user's slot 1
(RAM: ~/koudelka-work/ram/field.hex).
1. A made-up map (its shapes, names and flags made up here, around the leader's real position and with flags the RAM really has set
   and clear): the floor and its edge, exits red while shut with their message, green when open, one only reached by an event, items
   (taken, there, hidden, a gift), the save point and its name, the arrow, the caption (and the last one when a room has none),
   rooms seen and items taken, MAP ITEMS off, and the walked squares when there's no map.
2. 0.6, 0.1's layout (kit version 4): the same made-up room with a plan (a made-up one-colour picture in a made-up frame), its camera's
   picture (made up, named by the sector the RAM has at P+0x168) and item pictures (made up): the plan under the shut door, the save
   point's ring, the items and the arrow where the frame puts them; the VIEW beside it, a tap swapping the two; the items with their
   pictures, taken ones dimmed, hidden ones marked; LOCKED with the message; items left and rooms seen; CAMERA VIEW off; a camera
   with nothing to see (none in the manifest); the inventory's icons from the item pictures; a 0.5 kit drawn as in 0.5.
3. The real map, made from Disc 1 into a folder deleted after (node, kdmap.js): the leader stands on the room's floor and inside its
   plan's frame; the shut exits, items taken and rooms seen are what the RAM's flags say. Numbers only; nothing of the game is kept
   or shown.
   python3 link_map_test.py"""
import json, os, shutil, subprocess, sys, tempfile
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from link_mock import MOCK, playing
D = os.environ.get('KDROOT') or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
PAGE = 'file://' + D + '/app/assets/link/index.html'
WORK = os.environ.get('KOUDELKA_WORK') or os.path.expanduser('~/koudelka-work')
GEN = tempfile.mkdtemp(prefix='kdlinkmap-')
ok_all = []
def check(name, cond, extra=''):
    ok_all.append(bool(cond)); print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else '', flush=True)

def main():
    f = os.path.join(WORK, 'ram', 'field.hex')
    if not os.path.exists(f): print('SKIP: no field.hex'); return
    hx = playing(open(f).read().strip()); raw = bytes.fromhex(hx); F = json.dumps(hx)
    u32 = lambda a: int.from_bytes(raw[a % 0x200000:a % 0x200000 + 4], 'little')
    s32 = lambda a: u32(a) - (1 << 32) if u32(a) >= 1 << 31 else u32(a)
    A = u32(0x800AF470); G = u32(0x800B4DD0); P = u32(A + 0x328); L = u32(P + 0xC0); T = u32(L + 0x1B8)
    room, x, z = u32(P + 0x14C), s32(T + 0x34), s32(T + 0x3C)
    fb = raw[(G + 0x124) % 0x200000:(G + 0x124) % 0x200000 + 128]
    fl = lambda n: bool(fb[n >> 3] >> (n & 7) & 1)
    on = [n for n in range(1024) if fl(n)]; off = [n for n in range(1024) if not fl(n)]
    s1, c1, c2, c3 = on[0], off[0], off[1], off[2]
    print('RAM: room %d, leader at %d, %d; %d flags set' % (room, x, z, len(on)))

    def sq(cx, cz, r, zone): return [[cx - r, cz - r, cx + r, cz - r, cx + r, cz + r, zone], [cx - r, cz - r, cx + r, cz + r, cx - r, cz + r, zone]]
    R = {'file': 'XYZ00', 'cap': 'Made-up Hall', 'seen': s1,
         'tris': sq(x, z, 3000, 0) + sq(x, z + 2800, 200, 1) + sq(x + 2800, z, 200, 2) + sq(x, z - 2800, 200, 3),
         'exits': [{'zone': 1, 'to': [201], 'at': [x, z + 2800], 'lock': {'open': [[[s1, True]]], 'msg': 'Made-up words never shown'}},
                   {'zone': 2, 'to': [202], 'at': [x + 2800, z], 'lock': {'open': [[[c1, True]], [[c2, True], [s1, False]]], 'msg': 'A made-up shut door'}},
                   {'zone': 3, 'to': [203], 'at': [x, z - 2800]},
                   {'zone': 40, 'to': [204], 'at': None}],
         'items': [{'zone': 96, 'f': s1, 'item': 1, 'name': 'Madeup Taken', 'at': [x + 1000, z + 1000]},
                   {'zone': 97, 'f': c1, 'item': 2, 'name': 'Madeup There', 'at': [x - 1000, z + 1000]},
                   {'zone': 98, 'f': c2, 'item': 3, 'name': 'Madeup Hidden', 'at': [x - 1000, z - 1000], 'hid': 1},
                   {'zone': None, 'f': c3, 'item': 7, 'name': '', 'at': None}],
         'save': {'at': [x + 1500, z - 1500], 'name': 'Madeup Rest'}}
    MAP = {'v': 1, 'rooms': {str(room): R, '999': {'file': 'XYZ99', 'cap': '', 'seen': c1, 'tris': [], 'exits': [], 'save': None,
                                                     'items': [{'zone': 96, 'f': s1, 'item': 4, 'name': 'x', 'at': None}]}}}

    from playwright.sync_api import sync_playwright
    errs = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-gpu'])
        def page(files, size=(1240, 1080)):
            pg = b.new_page(viewport={'width': size[0], 'height': size[1]}, device_scale_factor=1)
            pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
            pg.add_init_script('window.__GEN=%s;' % json.dumps({'dir': GEN, 'files': files}))
            pg.add_init_script(MOCK % (F, 'false'))
            pg.goto(PAGE); pg.wait_for_timeout(1200)
            pg.evaluate("typeof initGo==='function'&&document.getElementById('init')&&!document.getElementById('init').classList.contains('hide')&&initGo()")
            pg.wait_for_timeout(800); pg.evaluate("setTab('map')"); pg.wait_for_timeout(900)
            return pg
        look = """(()=>{var m=document.querySelector('#main .map');if(!m)return null;var s=m.querySelector('svg'),sb=s&&s.getBoundingClientRect();
          var side=[...m.querySelectorAll('.mapside [data-t]')].map(e=>({t:e.dataset.t,c:e.className.split(' ')[1]}));
          var ar=s&&[...s.querySelectorAll('path')].find(e=>e.getAttribute('fill')==='#6cf'),ab=ar&&ar.getBoundingClientRect();
          return {svg:!!s,floor:s?s.querySelectorAll('path.floor').length:0,edge:s?s.querySelectorAll('path.edge').length:0,
            doors:s?s.querySelectorAll('.door').length:0,shut:s?s.querySelectorAll('.door.shut').length:0,
            shutFill:s?[...s.querySelectorAll('.door.shut')].map(e=>e.getAttribute('fill')):[],
            items:s?s.querySelectorAll('.item').length:0,got:s?s.querySelectorAll('.item.got').length:0,
            dashed:s?s.querySelectorAll('.item[stroke-dasharray]').length:0,save:s?s.querySelectorAll('.save').length:0,
            arrow:!!ar,arrowIn:!!ab&&ab.left>=sb.left-1&&ab.right<=sb.right+1&&ab.top>=sb.top-1&&ab.bottom<=sb.bottom+1,
            side:side,text:side.map(e=>e.t).join(' ')}})()"""
        has = lambda q, *w: q and all(any(e['t'] == x for e in q['side']) for x in w)
        row = """(w)=>{var r=[...document.querySelectorAll('#main .mapside .mi')].find(e=>[...e.querySelectorAll('[data-t]')].some(x=>x.dataset.t===w));
          return r?[...r.querySelectorAll('[data-t]')].map(x=>x.dataset.t):null}"""

        # 1. the made-up map
        pg = page({'kit/map.json': json.dumps(MAP)})
        q = pg.evaluate(look)
        check('made-up map: the floor and its edge drawn', q and q['svg'] and q['floor'] == 1 and q['edge'] == 1, q and {k: q[k] for k in ('svg', 'floor', 'edge')})
        check('made-up map: the flags at G+0x124 are read', pg.evaluate('flag(S(),%d)===true&&flag(S(),%d)===false' % (s1, c1)))
        check('made-up map: three doors with spots, one shut (red: neither way to open it holds)', q and q['doors'] == 3 and q['shut'] == 1 and q['shutFill'] == ['#b33'], q and (q['doors'], q['shut'], q['shutFill']))
        check('made-up map: the side lists every exit; the shut one says SHUT and its message, the open lock\'s message isn\'t shown',
              has(q, 'TO 201', 'TO 202', 'TO 203', 'TO 204', 'SHUT', 'made-up', 'shut', 'door') and 'never' not in q['text'], q and q['text'])
        check('made-up map: the exit reached by an event is listed BY EVENT, not drawn', pg.evaluate(row, 'TO 204') == ['TO 204', 'BY EVENT'], pg.evaluate(row, 'TO 204'))
        check('made-up map: items: one taken (a grey dot), one there (a diamond), one hidden (dashed); the gift has no spot',
              q and q['items'] == 3 and q['got'] == 1 and q['dashed'] == 1, q and (q['items'], q['got'], q['dashed']))
        check('made-up map: the room\'s items, 1 of 4 taken, by name (the gift by its number)', pg.evaluate(row, 'ITEMS') == ['ITEMS', '1/4'] and has(q, 'Madeup', 'Taken', 'There', 'Hidden', 'Item', '7'),
              (pg.evaluate(row, 'ITEMS'), q and q['text']))
        check('made-up map: the save point and its name', q and q['save'] == 1 and has(q, 'SAVE', 'Rest'))
        check('made-up map: the leader\'s arrow, inside the map', q and q['arrow'] and q['arrowIn'])
        check('made-up map: the room and its caption', has(q, 'ROOM', str(room), 'Made-up', 'Hall'))
        check('made-up map: rooms seen 1/2 and items taken 2/5, over the whole map', pg.evaluate(row, 'ROOMS SEEN') == ['ROOMS SEEN', '1/2'] and pg.evaluate(row, 'ITEMS TAKEN') == ['ITEMS TAKEN', '2/5'],
              (pg.evaluate(row, 'ROOMS SEEN'), pg.evaluate(row, 'ITEMS TAKEN')))
        check('made-up map: nothing spills out of the side', not pg.evaluate("[...document.querySelectorAll('#main .mapside')].filter(e=>e.scrollWidth>e.clientWidth+1).length"))
        # a room with no caption: the last one shown, in grey
        M2 = json.loads(json.dumps(MAP)); M2['rooms'][str(room)]['cap'] = ''
        pg.evaluate("__GEN.files['kit/map.json']=%s;KMAP.m=null;KMAP.at=0;last={};render()" % json.dumps(json.dumps(M2))); pg.wait_for_timeout(300)
        q = pg.evaluate(look)
        check('made-up map: a room with no caption shows the last one, in grey', q and any(e['t'] == 'Hall' and e['c'] == 'fg' for e in q['side']), q and q['side'][:6])
        # MAP ITEMS off: no items drawn or named, the count stays
        pg.evaluate("CFG.mapitems=false;last={};render()"); pg.wait_for_timeout(300)
        q = pg.evaluate(look)
        check('MAP ITEMS off: no items on the map or by name; the count stays', q and q['items'] == 0 and not has(q, 'Taken') and pg.evaluate(row, 'ITEMS') == ['ITEMS', '1/4'])
        pg.close()

        # 2. 0.6, 0.1's layout: a plan, the camera's picture and item pictures, all made up (one colour each)
        lba, cur = u32(P + 0x168), u32(P + 0x54)
        print('RAM: the camera at sector %d (P+0x168), the screen %d (P+0x54)' % (lba, cur))
        k = 0.04; x0 = x - 3200; z0 = z + 3200   # the room's 6000 x 6000 floor at 240, 8 to spare: 256 x 256, the leader in the middle
        for sub in ('room', 'cam', 'it'): os.makedirs(os.path.join(GEN, 'kit', sub), exist_ok=True)
        Image.new('RGBA', (256, 256), (120, 126, 138, 255)).save(os.path.join(GEN, 'kit', 'room', '%d.png' % room))
        Image.new('RGB', (320, 240), (40, 60, 80)).save(os.path.join(GEN, 'kit', 'cam', '%d.jpg' % lba), quality=85)
        for i in (1, 2, 3): Image.new('RGBA', (128, 128), (200, 160, 40 * i, 255)).save(os.path.join(GEN, 'kit', 'it', '%d.png' % i))
        M6 = json.loads(json.dumps(MAP)); M6['v'] = 2; M6['rooms'][str(room)]['plan'] = {'w': 256, 'h': 256, 'x0': x0, 'z0': z0, 'k': k}
        PICS6 = {'room/%d' % room: {'w': 256, 'h': 256}, 'cam/%d' % lba: {'w': 320, 'h': 240, 'f': 'jpg'},
                 'it/1': {'w': 128, 'h': 128}, 'it/2': {'w': 128, 'h': 128}, 'it/3': {'w': 128, 'h': 128}}
        MAN6 = {'v': 4, 't': 1765400000000, 'disc': 1, 'map': 1, 'pics': PICS6}
        pg = page({'kit/map.json': json.dumps(M6), 'kit/manifest.json': json.dumps(MAN6)})
        look6 = """(()=>{var m=document.querySelector('#main .map');if(!m)return null;var bx=m.querySelector('.mapbox'),s=bx.querySelector('svg'),th=m.querySelector('.thumb');
          var im=s&&s.querySelector('image.plan'),ar=s&&[...s.querySelectorAll('path')].find(e=>e.getAttribute('fill')==='#6cf'),ab=ar&&(()=>{var r=ar.getBBox(),   /* 0.14: maplive.js moves it by a transform */
            c=new DOMPoint(r.x+r.width/2,r.y+r.height/2).matrixTransform(s.getScreenCTM().inverse().multiply(ar.getScreenCTM()));return {x:c.x,y:c.y,width:0,height:0}})();
          var side=[...m.querySelectorAll('.mapside [data-t]')].filter(e=>!e.closest('.thumb')).map(e=>e.dataset.t);
          return {plan:im?im.getAttribute('href'):null,pw:im?+im.getAttribute('width'):0,vb:s?s.getAttribute('viewBox'):null,
            shut:s?[...s.querySelectorAll('.door.shut')].map(e=>e.getAttribute('fill')):[],doors:s?s.querySelectorAll('.door').length:0,
            save:s?s.querySelectorAll('circle.save').length:0,items:s?s.querySelectorAll('.item').length:0,got:s?s.querySelectorAll('.item.got').length:0,
            dashed:s?s.querySelectorAll('.item[stroke-dasharray]').length:0,floor:s?s.querySelectorAll('path.floor').length:0,
            arrow:ab?[ab.x+ab.width/2,ab.y+ab.height/2]:null,big:!!bx.querySelector('img.cam'),bigSrc:(bx.querySelector('img.cam')||{}).src||'',
            thumb:!!th,thumbImg:th&&th.querySelector('img')?th.querySelector('img').src:'',thumbSvg:!!(th&&th.querySelector('svg')),
            tag:th?[...th.querySelectorAll('.tag[data-t], .tag [data-t]')].map(e=>e.dataset.t).join(' '):'',side:side,text:side.join(' '),
            rows:[...m.querySelectorAll('.mapside .mitem')].map(r=>({img:(r.querySelector('img')||{}).src||'',op:+getComputedStyle(r).opacity,
              t:[...r.querySelectorAll('[data-t]')].map(e=>e.dataset.t)})),
            loaded:[...m.querySelectorAll('img')].every(i=>i.complete&&i.naturalWidth>0)}})()"""
        pg.wait_for_timeout(400); q = pg.evaluate(look6)
        check('0.1 layout: the room\'s plan from the kit, in a frame 12u round it', q and q['plan'] and q['plan'].split('?')[0].endswith('/kit/room/%d.png' % room) and q['pw'] == 256
              and q['vb'] and [round(float(v), 2) for v in q['vb'].split()] == [-15.36, -15.36, 286.72, 286.72] and q['floor'] == 0, q and (q['plan'], q['vb'], q['floor']))
        check('0.1 layout: only the shut door drawn, red (#c33); the save point\'s ring', q and q['doors'] == 1 and q['shut'] == ['#c33'] and q['save'] == 1, q and (q['doors'], q['shut'], q['save']))
        check('0.1 layout: items: one taken (a grey dot), one there (a diamond), one hidden (dashed)', q and q['items'] == 3 and q['got'] == 1 and q['dashed'] == 1, q and (q['items'], q['got'], q['dashed']))
        check('0.1 layout: the arrow where the frame puts the leader (the plan\'s middle)', q and q['arrow'] and abs(q['arrow'][0] - 128) < 6 and abs(q['arrow'][1] - 128) < 6, q and q['arrow'])
        if lba == cur:
            check('0.1 layout: the camera\'s picture beside it, VIEW, from the sector at P+0x168', q and q['thumb'] and q['thumbImg'].split('?')[0].endswith('/kit/cam/%d.jpg' % lba) and q['tag'] == 'VIEW' and q['loaded'], q and (q['thumbImg'], q['tag'], q['loaded']))
            pg.click('#main .thumb'); pg.wait_for_timeout(300); q2 = pg.evaluate(look6)
            check('0.1 layout: a tap on it swaps them: the camera\'s picture big, the map small (MAP)', q2 and q2['big'] and q2['bigSrc'].split('?')[0].endswith('/kit/cam/%d.jpg' % lba) and q2['thumbSvg'] and q2['tag'] == 'MAP', q2 and (q2['big'], q2['thumbSvg'], q2['tag']))
            pg.click('#main .mapbox'); pg.wait_for_timeout(300); q2 = pg.evaluate(look6)
            check('0.1 layout: a tap on the big one swaps them back', q2 and not q2['big'] and q2['plan'] and q2['tag'] == 'VIEW', q2 and (q2['big'], q2['tag']))
        else: print('SKIP the camera: the RAM\'s screen isn\'t settled (P+0x168 %d, P+0x54 %d)' % (lba, cur))
        rows = q['rows'] if q else []
        check('0.1 layout: the items with their pictures from the kit; the taken one dimmed; the hidden one marked ?; the gift without a picture',
              len(rows) == 4 and [r['img'].split('?')[0].rsplit('/kit/', 1)[-1] if r['img'] else '' for r in rows] == ['it/1.png', 'it/2.png', 'it/3.png', '']
              and abs(rows[0]['op'] - 0.45) < 0.01 and rows[1]['op'] == 1 and rows[2]['t'][-1] == '?' and rows[1]['t'] == ['Madeup', 'There'], rows)
        # a long name wraps rather than spilling out of the side
        ML = json.loads(json.dumps(M6)); ML['rooms'][str(room)]['items'][1]['name'] = 'Madeup Wordy Longname Thing'
        pg.evaluate("__GEN.files['kit/map.json']=%s;KMAP.m=null;KMAP.at=0;last={};render()" % json.dumps(json.dumps(ML))); pg.wait_for_timeout(300)
        check('0.1 layout: a long item name wraps; nothing spills out of the side', not pg.evaluate("[...document.querySelectorAll('#main .mapside')].filter(e=>e.scrollWidth>e.clientWidth+1).length")
              and 'Longname' in pg.evaluate("[...document.querySelectorAll('#main .mapside [data-t]')].map(e=>e.dataset.t).join(' ')"))
        pg.evaluate("__GEN.files['kit/map.json']=%s;KMAP.m=null;KMAP.at=0;last={};render()" % json.dumps(json.dumps(M6))); pg.wait_for_timeout(300)
        check('0.1 layout: LOCKED, where it goes and the game\'s message, for the shut door only', q and 'LOCKED' in q['side'] and 'TO 202' in q['side'] and 'shut' in q['text'] and 'never' not in q['text'] and 'TO 201' not in q['side'], q and q['text'])
        check('0.1 layout: the room, its caption, the save point and its name', q and has({'side': [{'t': t} for t in q['side']]}, 'ROOM', str(room), 'Made-up', 'Hall', 'SAVE', 'Rest'), q and q['text'])
        bot = pg.evaluate("[...document.querySelectorAll('#main .mapside > .row')].slice(-2).map(r=>[...r.querySelectorAll('[data-t]')].map(e=>e.dataset.t))")
        check('0.1 layout: at the foot, items left 3/5 and rooms seen 1/2 over the whole map', bot == [['ITEMS LEFT', '3/5'], ['ROOMS SEEN', '1/2']], bot)
        check('0.1 layout: nothing spills out of the side', not pg.evaluate("[...document.querySelectorAll('#main .mapside')].filter(e=>e.scrollWidth>e.clientWidth+1).length"))
        check('the inventory\'s icons: the item\'s picture from the kit, else its kind\'s letter', pg.evaluate("icon({id:1,type:1}).indexOf('<img')===0&&icon({id:1,type:1}).indexOf('/kit/it/1.png')>0&&icon({id:9,type:1}).indexOf('<span')===0"))
        pg.evaluate("CFG.camview=false;last={};render()"); pg.wait_for_timeout(300); q2 = pg.evaluate(look6)
        check('CAMERA VIEW off: no camera picture, the plan as before', q2 and not q2['thumb'] and q2['plan'], q2 and q2['thumb'])
        pg.evaluate("CFG.camview=true;mapBig=false;last={};render()")
        MANn = json.loads(json.dumps(MAN6)); MANn['t'] += 1; MANn['pics']['cam/%d' % lba] = {'w': 320, 'h': 240, 'none': 1}
        pg.evaluate("__GEN.files['kit/manifest.json']=%s;kitM.at=0;last={};render()" % json.dumps(json.dumps(MANn))); pg.wait_for_timeout(300); q2 = pg.evaluate(look6)
        check('a camera with nothing to see (none in the manifest): no VIEW, the plan as before', q2 and not q2['thumb'] and q2['plan'], q2 and q2['thumb'])
        # 0.8: a tap on an item in the list shows it with its description (desc/<id>-1, a made-up page), not held, so no stats
        os.makedirs(os.path.join(GEN, 'kit', 'desc'), exist_ok=True)
        Image.new('RGBA', (256, 60), (0, 0, 0, 255)).save(os.path.join(GEN, 'kit', 'desc', '2-1.png'))
        MANd = json.loads(json.dumps(MANn)); MANd['v'] = 5; MANd['t'] += 1; MANd['pics']['desc/2-1'] = {'w': 256, 'h': 60}
        pg.evaluate("__GEN.files['kit/manifest.json']=%s;kitM.at=0;last={};render()" % json.dumps(json.dumps(MANd))); pg.wait_for_timeout(300)
        pg.click('#main .mapside .mitem >> nth=1'); pg.wait_for_timeout(400)
        q2 = pg.evaluate("""(()=>{var p=document.getElementById('pop'),i=document.getElementById('popin'),d=i.querySelector('.desc'),im=d&&d.querySelector('img');
          return {show:p.classList.contains('show'),desc:d?d.dataset.desc:null,loaded:!!im&&im.complete&&im.naturalWidth>0,big:mapBig,
            t:[...i.querySelectorAll('[data-t]')].map(e=>e.dataset.t)}})()""")
        check('a tap on an item in the MAP\'s list: its picture, name and description (desc/2-1); the map isn\'t swapped', q2['show'] and q2['desc'] == 'desc/2-1' and q2['loaded']
              and 'Madeup There' in ' '.join(q2['t']) and not q2['big'] and not any(t in q2['t'] for t in ('Uses left', 'Equipped by')), q2)
        pg.click('#pop'); pg.wait_for_timeout(300)
        check('...and a tap closes it', not pg.evaluate("document.getElementById('pop').classList.contains('show')"))
        pg.close()
        # an older kit (0.5's, no plan pictures): the map drawn from the floor as in 0.5
        pg = page({'kit/map.json': json.dumps(M6), 'kit/manifest.json': json.dumps({'v': 3, 't': 1, 'disc': 1, 'map': 1, 'pics': {}})})
        q = pg.evaluate(look)
        check('a 0.5 kit (no plan pictures): the floor drawn as in 0.5', q and q['floor'] == 1 and q['edge'] == 1 and not pg.evaluate("!!document.querySelector('#main image.plan')"), q and q['floor'])
        pg.close()

        # no map yet: the walked squares, and where the maps come from
        pg = page({})
        q = pg.evaluate(look)
        check('no map: the walked squares, and a line on where the rooms\' maps come from', q and q['doors'] == 0 and has(q, 'WALKED', 'disc', 'pictures'), q and q['text'])
        pg.close()

        # 2. the real map from Disc 1
        disc = os.path.join(WORK, 'disc', 'disc1.chd')
        if not os.path.exists(disc): print('SKIP the real map: no disc1.chd')
        else:
            out = os.path.join(GEN, 'map.json')
            js = ("const [R,disc,out]=process.argv.slice(1),fs=require('fs'),RH=require(R+'/app/assets/menu/rahash.js'),KD=require(R+'/app/assets/link/kdart.js'),"
                  "KM=require(R+'/app/assets/link/kdmap.js');(async()=>{const fd=fs.openSync(disc,'r'),size=fs.fstatSync(fd).size;"
                  "const rd=async(o,l)=>{const b=Buffer.alloc(l);const n=fs.readSync(fd,b,0,l,o);return new Uint8Array(b.buffer,b.byteOffset,n)};"
                  "const d=await KD.iso((await RH.open(rd,size)).sec);fs.writeFileSync(out,JSON.stringify(await KM.build(d)));"
                  "fs.writeFileSync(out+'.cams',JSON.stringify(KM.cams(d).map(c=>c.name)))})()")
            subprocess.run(['node', '-e', js, D, disc, out], check=True)
            M = json.load(open(out)); RR = M['rooms'].get(str(room)); CAMS = json.load(open(out + '.cams'))
            check('real map: room %d is in it' % room, RR is not None)
            check('real map: the camera the RAM has up (P+0x168, %d) is one of the disc\'s %d room files' % (u32(P + 0x168), len(CAMS)), len(CAMS) == 288 and 'cam/%d' % u32(P + 0x168) in CAMS)
            if RR:
                def inside(t):
                    (ax, az, bx, bz, cx, cz) = t[:6]
                    d1 = (x - bx) * (az - bz) - (ax - bx) * (z - bz); d2 = (x - cx) * (bz - cz) - (bx - cx) * (z - cz); d3 = (x - ax) * (cz - az) - (cx - ax) * (z - az)
                    return not ((d1 < 0 or d2 < 0 or d3 < 0) and (d1 > 0 or d2 > 0 or d3 > 0))
                check('real map: the leader stands on the room\'s floor (the floor and the game\'s position share a frame)', any(inside(t) for t in RR['tris']))
                PL = RR.get('plan') or {}
                px, py = ((x - PL['x0']) * PL['k'], (PL['z0'] - z) * PL['k']) if PL else (-1, -1)
                check('real map: every room has a plan, long side 256; the leader inside this room\'s (%d, %d of %dx%d)' % (px, py, PL.get('w', 0), PL.get('h', 0)),
                      all(r.get('plan') and max(r['plan']['w'], r['plan']['h']) == 256 for r in M['rooms'].values()) and PL and 8 <= px <= PL['w'] - 8 and 8 <= py <= PL['h'] - 8)
                for r, to, f in json.loads(subprocess.run(['node', '-e', 'process.stdout.write(JSON.stringify(require(process.argv[1]).FLOORS))', D + '/app/assets/link/guide.js'], check=True, capture_output=True).stdout):      # three doors whose floor is the lock (0.20: the page puts them on the map)
                    for e in M['rooms'][str(r)]['exits']:
                        if to in e['to']: e['lock'] = {'open': [[[f, True]]]}
                shut = sum(1 for e in RR['exits'] if e.get('at') and e.get('lock') and not any(all(fl(f) == v for f, v in s) for s in e['lock']['open']))
                got = sum(1 for i in RR['items'] if fl(i['f']))
                seen = sum(1 for r in M['rooms'].values() if r['seen'] is not None and fl(r['seen']))
                taken = sum(1 for r in M['rooms'].values() for i in r['items'] if fl(i['f']))
                pg = page({'kit/map.json': open(out).read()})
                q = pg.evaluate(look)
                check('real map: drawn, with every exit that has a spot (%d)' % sum(1 for e in RR['exits'] if e.get('at')), q and q['floor'] == 1 and q['doors'] == sum(1 for e in RR['exits'] if e.get('at')))
                check('real map: the shut exits are the ones the RAM\'s flags keep shut (%d)' % shut, q and q['shut'] == shut, q and q['shut'])
                it = pg.evaluate(row, 'ITEMS')
                check('real map: the room\'s items taken, as the flags say (%d of %d)' % (got, len(RR['items'])), (it == ['ITEMS', '%d/%d' % (got, len(RR['items']))]) if RR['items'] else it is None, it)
                check('real map: rooms seen %d/92 and items taken %d/99, as the flags say' % (seen, taken),
                      pg.evaluate(row, 'ROOMS SEEN') == ['ROOMS SEEN', '%d/92' % seen] and pg.evaluate(row, 'ITEMS TAKEN') == ['ITEMS TAKEN', '%d/99' % taken],
                      (pg.evaluate(row, 'ROOMS SEEN'), pg.evaluate(row, 'ITEMS TAKEN')))
                check('real map: the arrow inside the map; nothing spills out of the side', q and q['arrowIn'] and not pg.evaluate("[...document.querySelectorAll('#main .mapside')].filter(e=>e.scrollWidth>e.clientWidth+1).length"))
                # every lock in the game, as the page reads it on this save's flags, against the flags read here
                pg_st = pg.evaluate("(()=>{var o=[],M=kitMap();for(var k in M.rooms)M.rooms[k].exits.forEach(function(e){if(e.lock)o.push(lockState(S(),e))});return o})()")
                py_st = [0 if any(all(fl(f) == v for f, v in s) for s in e['lock']['open']) else 1 for r in M['rooms'].values() for e in r['exits'] if e.get('lock')]
                check('real map: all %d locks, shut or open as the flags say (%d shut on this save)' % (len(py_st), sum(py_st)), pg_st == py_st, (pg_st, py_st))
                pg.close()
        b.close()
    check('no page errors', not errs, errs)

try: main()
finally: shutil.rmtree(GEN, ignore_errors=True)
print('ALL PASS' if ok_all and all(ok_all) else 'FAILED %d' % ok_all.count(False))
sys.exit(0 if ok_all and all(ok_all) else 1)
