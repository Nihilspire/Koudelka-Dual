"""tools/sizzle/release: the release sizzle's look, the house's standard frame (2000 x 2240) at half its size: the game above, Link below, the feature's name on a
small plate between them, all before the launcher's night scene (night.js). Whatever is drawn here goes by one dot of three pixels: the scene, the plate, its letters.
   python3 look.py plates OUT.png          every plate, to see that each fits
   python3 look.py blank OUT.png NAME      a frame with nothing on its screens (blank1: with one screen)
   python3 look.py mock OUT.png            the title card, a scene and the one-screen scene side by side, before anything is filmed
Nothing of the game's is in here. The letters are the app's own (menufont.js)."""
import os, re, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); KDROOT = os.environ.get('KDROOT') or os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
W, H, DOT, RIM = 1000, 1120, 3, 7
TOP, LOW, MID = (20, 20, 960, 540), (180, 620, 640, 480), 590                                          # x, y, w, h of the two screens; the middle of the band between them
ONE, ONEMID = (20, 220, 960, 640), 890                                                                 # a handheld with one screen: that one in the middle, the plate at its foot
GOLD, LINE, DEEP, PLATE, INK = (245, 214, 121), (201, 168, 96), (112, 88, 50), (20, 15, 30), (6, 5, 12)
NAMES = {'01': 'A Live Map of Every Room', '02': 'Always Know Where to Go Next', '03': 'What Lurks in Each Room', '04': 'A Countdown to the Next Fight', '05': "Every Enemy's HP and Weakness",
         '06': 'See Whose Turn Is Next', '07': 'Know When a Weapon Will Break', '08': 'Level Up Points Explained', '09': 'Your Party on Tarot Cards', '10': 'Item Details at a Tap',
         '11': 'Reread Any Letter or Diary', '12': 'Go Back for What You Missed', '13': 'One Screen? Link Slides In', '14': 'Sign Your Ending'}
TITLE = 'The Game Above and a Live Guide Below'

# ---------------------------------------------------------------- the app's letters, each as wide as it is
_s = open(KDROOT + '/app/assets/menu/menufont.js', encoding='utf-8').read(); _s = _s[_s.index('var GLYPH={'):_s.index('var COLORS=')]
GLYPH = {(a or b or c): h for a, b, c, h in re.findall(r"(?:'([^'])'|\"([^\"])\"|\b([A-Za-z])):'([0-9a-f]{16})'", _s)}
assert len(GLYPH) >= 80, len(GLYPH)


def letters(text):
    """a line as dots: 8 rows (the last for the tails of g, p and y), True where there's ink"""
    cols = []
    for ch in text:
        if ch == ' ': cols += [[0] * 8] * 3; continue
        g = [int(GLYPH[ch][r * 2:r * 2 + 2], 16) for r in range(8)]; own = [[g[r] >> (4 - x) & 1 for r in range(8)] for x in range(5)]
        while not any(own[0]): own.pop(0)
        while not any(own[-1]): own.pop()
        cols += own + [[0] * 8]
    return np.array(cols[:-1], bool).T


def big_letters(text, k, col=GOLD):
    """a line on nothing, k pixels to a dot, with its dark edge right and below"""
    t = letters(text); a = np.zeros((9, t.shape[1] + 1, 4), np.uint8); a[1:, 1:][t] = (*INK, 255); a[:8, :-1][t] = (*col, 255); return Image.fromarray(np.repeat(np.repeat(a, k, 0), k, 1))


STAR = np.array([[c == '#' for c in r] for r in ('...#...', '...#...', '..###..', '#######', '..###..', '...#...', '...#...')])
MOON = np.array([[c == '#' for c in r] for r in ('..###..', '.##....', '##.....', '##.....', '##.....', '.##....', '..###..')])


def plate(text, col=GOLD, pad=5):
    """the plate in dots, RGBA: two gold lines with their corners cut in, a crescent before the words and a star after them, as on the strip under a tarot card"""
    t = letters(text); w = t.shape[1] + 2 * (3 + pad + 7 + pad); h = 18; a = np.zeros((h + 1, w, 4), np.uint8)
    def shape(i, c):
        """the plate's outline, i dots in: a rectangle with a bite of c dots at each corner"""
        yy, xx = np.mgrid[0:h, 0:w]; dx, dy = np.minimum(xx, w - 1 - xx) - i, np.minimum(yy, h - 1 - yy) - i; return (dx >= 0) & (dy >= 0) & ~((dx < c) & (dy < c))
    outer, one, two, three = shape(0, 3), shape(1, 3), shape(3, 2), shape(4, 2)
    for m, c in ((outer, LINE), (one, PLATE)): a[:h][m] = (*c, 255)
    a[:h][two & ~three] = (*DEEP, 255); a[1:h + 1][outer & (a[1:h + 1, :, 3] == 0)] = (*INK, 255)      # the thin line inside, and the plate's own shadow under it
    def ink(m, x, y, c):
        for d, q in ((1, INK), (0, c)): v = a[y + d:y + d + m.shape[0], x + d:x + d + m.shape[1]]; v[m[:v.shape[0], :v.shape[1]]] = (*q, 255)
    ink(MOON, 3 + pad, 5, LINE); ink(STAR, w - 3 - pad - 7, 5, LINE); ink(t, (w - t.shape[1]) // 2, 5, col); return a


# ---------------------------------------------------------------- what's round the screens
LIFT = np.array([round(v * (1 + .5 * (1 - v / 255) ** 2)) for v in range(256)], np.uint8)              # the dark gets a little lighter, so that the night still shows in a small picture; the moon stays as it is


def night(shape='two', tick=40, count=1, step=1):
    """the scene's pictures, count x 374 x 334 x 3 (shape wide: 180 x 320, card: 160 x 320)"""
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(['node', HERE + '/night.js', d + '/n', shape, str(tick), str(count), str(step)], check=True, env=dict(os.environ, KDROOT=KDROOT))
        return LIFT[np.fromfile(d + '/n', np.uint8).reshape(count, *{'wide': (180, 320), 'card': (160, 320)}.get(shape, (374, 334)), 4)[..., :3]]


def big(a, q=1): return np.repeat(np.repeat(a, DOT * q, 0), DOT * q, 1)


def surround(name, q=1, scene=None, screens=(TOP, LOW), mid=MID):
    """a frame with its screens still black, q times 1000 x 1120"""
    n = night('one' if len(screens) == 1 else 'two')[0] if scene is None else scene; im = Image.fromarray(big(n, q)[:H * q, :W * q]); sh = Image.new('L', im.size, 0); d = ImageDraw.Draw(sh)
    for x, y, w, h in screens: d.rounded_rectangle([(x - 12) * q, (y - 10) * q, (x + w + 12) * q - 1, (y + h + 14) * q - 1], 16 * q, fill=170)
    im.paste((2, 2, 6), (0, 0), sh.filter(ImageFilter.GaussianBlur(8 * q))); d = ImageDraw.Draw(im)
    for x, y, w, h in screens:
        for r, c in ((RIM + 1, (92, 76, 52)), (RIM, (7, 7, 12))): d.rounded_rectangle([(x - r) * q, (y - r) * q, (x + w + r) * q - 1, (y + h + r) * q - 1], (6 + r) * q, fill=c)
        d.rectangle([x * q, y * q, (x + w) * q - 1, (y + h) * q - 1], fill=(0, 0, 0))
    if name: p = Image.fromarray(big(plate(name), q)); im.paste(p, ((W * q - p.width) // 2, (mid - 9 * DOT) * q), p)
    return im


def titletop(wide=None, q=1):
    """the title card's upper screen: the launcher's night with the name in it"""
    w, h = TOP[2] * q, TOP[3] * q; top = Image.fromarray(big(night('wide', 118)[0] if wide is None else wide, q)[:h, :w]); mid = lambda p, yy: top.paste(p, ((w - p.width) // 2, yy * q), p)
    mid(big_letters('Koudelka Dual', 9 * q), 70); mid(Image.fromarray(big(plate('For the USA version on four discs'), q)), 412); return top


def titlecard(low, scene=None, wide=None, q=1):
    """the title card: that above, Link below"""
    im = surround(TITLE, q, scene); im.paste(titletop(wide, q), (TOP[0] * q, TOP[1] * q)); im.paste(low, (LOW[0] * q, LOW[1] * q)); return im


def mock():
    """the look with stand-ins on the screens"""
    def hold(w, h, t): im = Image.new('RGB', (w, h), (22, 20, 34)); p = big_letters(t, 4, (120, 112, 140)); im.paste(p, ((w - p.width) // 2, (h - p.height) // 2), p); return im
    a = titlecard(hold(*LOW[2:], 'Link with the live map')); b = surround(NAMES['01']); b.paste(hold(*TOP[2:], 'the game'), TOP[:2]); b.paste(hold(*LOW[2:], 'Link'), LOW[:2])
    c = surround(NAMES['13'], screens=(ONE,), mid=ONEMID); c.paste(hold(*ONE[2:], 'one screen'), ONE[:2]); o = Image.new('RGB', (3 * W + 80, H), (0, 0, 0))
    for i, im in enumerate((a, b, c)): o.paste(im, (i * (W + 40), 0))
    return o


if __name__ == '__main__':
    if sys.argv[1] == 'mock': mock().save(sys.argv[2])
    if sys.argv[1] == 'blank': surround(sys.argv[3]).save(sys.argv[2])
    if sys.argv[1] == 'blank1': surround(sys.argv[3], screens=(ONE,), mid=ONEMID).save(sys.argv[2])
    if sys.argv[1] == 'plates':
        n = night()[0]; L = [TITLE] + list(NAMES.values()); S = Image.new('RGB', (W, 66 * len(L)))
        for i, t in enumerate(L): im = surround(t, scene=n); S.paste(im.crop((0, 557, W, 623)), (0, 66 * i)); print('%-40s %d of %d pixels' % (t, plate(t).shape[1] * DOT, W))
        S.save(sys.argv[2])
