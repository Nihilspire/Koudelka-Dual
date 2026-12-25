#!/usr/bin/env python3
"""0.6: the map's pictures made from Disc 1 against Koudelka Dual 0.1's, by numbers only. 0.1's pictures were made by a tool that's
lost; 0.6 makes them on the player's device instead (app/assets/link/kdmap.js's plan and cam, kdart.js's it/<n>). Here they're made
from Disc 1 into a folder deleted at the end and compared pixel by pixel with 0.1's recovered ones; only numbers are printed, and no
picture is shown, kept or copied.
   KD_OLD_ASSETS=<0.1's assets/link folder> python3 tests/kit/old_pics_check.py
   (Recovered\\Koudelka Dual source 2026-10-22\\koudelka\\assets\\link: img/room, img/bg, img/it and index.html's room table for the
   plans' frames. That folder is game art: never shared, never shipped.)
- The rooms' plans, drawn in 0.1's own frames (index.html's ROOMS: x0, z0, k, w, h): each pixel put in a family (clear, white edge,
  floor grey, dark blocked, orange exit, green save, lilac stairs, blue-green event, other) the way 0.1's colours fall; most must
  agree, and the colours be close. 2026-12-11: 92.3% the same family, 84.9% within 12 of 255, a mean difference of 10.9. What's left:
  0.1 drew some lines inside the floor that the floor data doesn't explain.
- The cameras' pictures against 0.1's JPEGs (img/bg/<sector>.jpg): 287 of 288 (0.1 had none for the all-black 50702); 2026-12-11:
  a median difference of 3.4 of 255, the worst 6.8 (JPEG's loss, and 0.1 took a different frame of some animated tiles).
- The items' pictures (img/it/<n>.png): all 136 within 2 of 255."""
import json, os, re, shutil, statistics, subprocess, sys, tempfile
from PIL import Image, ImageChops, ImageStat
D = os.environ.get('KDROOT') or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
WORK = os.environ.get('KOUDELKA_WORK') or os.path.expanduser('~/koudelka-work')
OLD = os.environ.get('KD_OLD_ASSETS', '')
DISC = os.path.join(WORK, 'disc', 'disc1.chd')
if not OLD or not os.path.exists(os.path.join(OLD, 'index.html')): print('SKIP: KD_OLD_ASSETS is not 0.1\'s assets/link folder'); sys.exit(0)
if not os.path.exists(DISC): print('SKIP: no ' + DISC); sys.exit(0)
TMP = tempfile.mkdtemp(prefix='kdold-')
ok_all = []
def check(name, cond, extra=''):
    ok_all.append(bool(cond)); print(('PASS ' if cond else 'FAIL ') + name, extra if not cond else '', flush=True)

# made from the disc: plans in 0.1's frames, cameras, items, as raw RGBA
JS = r"""
const [R, disc, out, frames] = process.argv.slice(1), fs = require('fs');
const RH = require(R + '/app/assets/menu/rahash.js'), KD = require(R + '/app/assets/link/kdart.js'), KM = require(R + '/app/assets/link/kdmap.js');
const T = JSON.parse(fs.readFileSync(frames, 'utf8'));
const raw = (dir, name, p) => { fs.mkdirSync(out + '/' + dir, { recursive: true }); fs.writeFileSync(out + '/' + dir + '/' + name + '.rgba', Buffer.from(p.rgba.buffer, p.rgba.byteOffset, p.rgba.byteLength)); };
(async () => {
  const fd = fs.openSync(disc, 'r'), size = fs.fstatSync(fd).size;
  const rd = async (o, l) => { const b = Buffer.alloc(l); const n = fs.readSync(fd, b, 0, l, o); return new Uint8Array(b.buffer, b.byteOffset, n); };
  const d = await KD.iso((await RH.open(rd, size)).sec), map = await KM.build(d);
  for (const id in map.rooms) {
    const Rm = map.rooms[id], O = T[id]; if (!O) continue;
    const n = Object.keys(d.files).filter(f => /^MDT\/.*\.MDT$/.test(f) && f.split('/').pop().startsWith(Rm.file)).sort()[0];
    const S = KM.sections(await d.range(n, 0, 76)), part = await d.range(n, S[1][0], S[1][1]), b = new Uint8Array(S[1][0] + S[1][1]); b.set(part, S[1][0]);
    raw('room', id, KM.plan(KM.floor3(b, S[1][0]), Rm.exits.map(e => e.zone), { x0: O.x0, z0: O.z0, k: O.k, w: O.w, h: O.h }));
  }
  for (const c of KM.cams(d)) raw('cam', c.name.slice(4), await KM.camOf(d, c.file));
  for (const name of await KD.steps(d)) if (name.startsWith('it/')) raw('it', name.slice(3), await KD.make(d, name));
})();
"""

def fam(c):
    r, g, b, a = c
    if a < 40: return 'clear'
    if r > 235 and g > 235 and b > 230: return 'white'
    if r > 200 and 100 < g < 160 and b < 60: return 'orange'
    if g > 180 and r < 90: return 'green'
    if a < 245 and r < 60: return 'dark'
    if max(r, g, b) < 70: return 'dark'
    if b - r > 40 and r - g > 8: return 'lilac'
    if g - r > 18: return 'teal'
    if abs(g - r - 6) <= 4 and abs(b - r - 18) <= 6: return 'grey'
    return 'other'

def main():
    src = open(os.path.join(OLD, 'index.html'), encoding='utf-8').read()
    T = json.loads(re.search(r'var ROOMS=(\{.*?\});\n', src, re.S).group(1))
    frames = os.path.join(TMP, 'frames.json'); json.dump({k: {x: v[x] for x in ('x0', 'z0', 'k', 'w', 'h')} for k, v in T.items()}, open(frames, 'w'))
    subprocess.run(['node', '-e', JS, D, DISC, TMP, frames], check=True)

    # plans
    n = agree = close = 0; diff = 0.0; rooms = 0
    for f in os.listdir(os.path.join(TMP, 'room')):
        r = f.split('.')[0]; op = os.path.join(OLD, 'img', 'room', r + '.png')
        if not os.path.exists(op): continue
        a = Image.open(op).convert('RGBA'); b = open(os.path.join(TMP, 'room', f), 'rb').read()
        if len(b) != a.width * a.height * 4: continue
        rooms += 1; a = a.tobytes()
        for i in range(0, len(a), 4):
            if a[i + 3] < 8 and b[i + 3] < 8: continue
            n += 1
            e = max(abs(a[i + k] * a[i + 3] - b[i + k] * b[i + 3]) / 255 for k in range(3)); diff += e; close += e <= 12
            agree += fam(a[i:i + 4]) == fam(b[i:i + 4])
    print('plans: %d rooms, %d pixels: %.1f%% the same family, %.1f%% within 12, mean difference %.1f' % (rooms, n, 100 * agree / n, 100 * close / n, diff / n))
    check('the rooms\' plans look as 0.1\'s: 92 rooms, at least 91% of pixels the same family, 83% within 12, a mean difference under 12',
          rooms == 92 and agree / n >= 0.91 and close / n >= 0.83 and diff / n < 12)

    # cameras
    mads = []; missing = []
    cams = sorted(os.listdir(os.path.join(TMP, 'cam')))
    for f in cams:
        lba = f.split('.')[0]; op = os.path.join(OLD, 'img', 'bg', lba + '.jpg')
        if not os.path.exists(op): missing.append(lba); continue
        a = Image.open(op).convert('RGB'); b = Image.frombytes('RGBA', (320, 240), open(os.path.join(TMP, 'cam', f), 'rb').read()).convert('RGB')
        mads.append(sum(ImageStat.Stat(ImageChops.difference(a, b)).mean) / 3)
    print('cameras: %d made, %d with 0.1\'s picture: median difference %.2f, worst %.2f; 0.1 had none for %s' % (len(cams), len(mads), statistics.median(mads), max(mads), ' '.join(missing)))
    check('the cameras\' pictures are 0.1\'s: 288, every one but the all-black 50702 in 0.1, a median difference under 4.5, the worst under 9',
          len(cams) == 288 and missing == ['50702'] and statistics.median(mads) < 4.5 and max(mads) < 9)

    # items
    same = 0; its = os.listdir(os.path.join(TMP, 'it'))
    for f in its:
        k = f.split('.')[0]; op = os.path.join(OLD, 'img', 'it', k + '.png')
        if not os.path.exists(op): continue
        a = Image.open(op).convert('RGBA').tobytes(); b = open(os.path.join(TMP, 'it', f), 'rb').read(); s = c = 0
        for i in range(0, len(a), 4):
            if a[i + 3] < 128 and b[i + 3] < 128: continue
            s += sum(abs(a[i + j] - b[i + j]) for j in range(4)); c += 4
        same += (s / c if c else 0) < 2
    print('items: %d made, %d within 2 of 0.1\'s' % (len(its), same))
    check('the items\' pictures are 0.1\'s: all 136 within 2', len(its) == 136 and same == 136)

try: main()
finally: shutil.rmtree(TMP, ignore_errors=True)
print('ALL PASS' if ok_all and all(ok_all) else 'FAILED %d' % ok_all.count(False))
sys.exit(0 if ok_all and all(ok_all) else 1)
