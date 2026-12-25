"""tools/sizzle: two kits of made-up pictures (tests/scripts/link_kit.py draws them), in KD_SHOOT:
   fakekit   KD_FAKE=1 films the pages with it, to look at a layout without the game's art
   nokit     the same without the title's pictures, so the launcher writes the title in its own letters: the clips that can be shared"""
import json, os, random, shutil, sys
from PIL import Image, ImageDraw
KDROOT = os.environ.setdefault('KDROOT', os.path.expanduser('~/.cache/koudelka-dual-sizzle')); SHOOT = os.environ.get('KD_SHOOT') or os.path.expanduser('~/kd-sizzle')
sys.path.insert(0, KDROOT + '/tests/scripts')
import link_kit                                                                                        # noqa: E402
F, N = SHOOT + '/fakekit', SHOOT + '/nokit'; REAL = (os.environ.get('KD_APPDIR') or os.path.expanduser('~/.cache/kd-sizzle-app')) + '/kit'; Q = json.load(open(REAL + '/manifest.json'))['pics']


def diaries(ids=(115, 118, 120)):
    """link_kit.py has one page for whatever there is to read: the long diaries get as many as they have, of the real pages' sizes, with bars for words"""
    M = json.load(open(F + '/manifest.json')); one = M['pics']['desc/5-1']; random.seed(4)
    for i in ids:
        n = 1
        while 'desc/%d-%d' % (i, n) in Q:
            k = 'desc/%d-%d' % (i, n); e = Q[k]; n += 1
            if e.get('none'): M['pics'][k] = {'none': 1}; continue
            w, h = Image.open('%s/%s.png' % (REAL, k)).size; im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); y = 2
            while y + 10 < h:
                x = 4
                while x < w - 30: b = random.randint(8, 34); d.rectangle((x, y + 2, min(x + b, w - 6), y + 9), fill=(20, 14, 8, 255)); x += b + 6
                y += 14
            im.save('%s/%s.png' % (F, k)); M['pics'][k] = dict(one, **{a: e[a] for a in e if a in one})
    json.dump(M, open(F + '/manifest.json', 'w'))


if not os.path.isdir(F): shutil.copytree(link_kit.make_kit(cams=[int(k[4:]) for k in Q if k.startswith('cam/')]).dir + '/kit', F); diaries()
if not os.path.isdir(N):
    os.makedirs(N); M = json.load(open(F + '/manifest.json'))
    for f in os.listdir(F):
        if f != 'manifest.json': os.symlink(F + '/' + f, N + '/' + f)
    for k in ('title', 'word', 'sacnoth'): M['pics'][k] = {'none': 1}
    json.dump(M, open(N + '/manifest.json', 'w'))
print('the made-up kits:', len(os.listdir(F)), len(os.listdir(N)))
