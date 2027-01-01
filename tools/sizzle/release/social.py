"""tools/sizzle/release: the repo's social card (GitHub, Settings > Social preview), 1280 x 640, in the look of the reel's title card: the launcher's night (night.js, shape
card), the name on the gold-lined plate, the app's own letters; under them the author's picture and name on one of the reel's small plates. Nothing of the game's is in here.
   python3 social.py OUT.png [GUIDE.png]     GUIDE.png: the same card with the border drawn on it that GitHub wants kept free of words, 80 pixels from every edge
It says where each line lies, and ends with an error when one is over that border or the file over GitHub's 1 MB."""
import os, sys
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw
import look as L
W, H, DOT, EDGE = 1280, 640, 4, 80
TICK = 330                                                                                             # the moment of the night: a wisp of cloud over the moon, no raven behind the words
PALE, DIM = (240, 232, 200), (176, 170, 200)                                                           # the moon's own colour, and a grey of the night's
NAME, TOP = 'Koudelka Dual', 48                                                                        # on the plate, and where that begins
LINES = (('Koudelka (PlayStation)', 8, 246, PALE), ('The game on one screen, a live guide on the other', 4, 342, L.GOLD),       # words, pixels to a dot, top, colour. The game has no longer title,
         ('Unofficial fan project for the USA version  SLUS-01051', 3, 405, DIM))                      # so its console stands beside it. The number is disc 1's; the last line has smaller dots, or it wouldn't fit
SIGN, LOW = 'A mod by Nihilspire', 464
ME = os.environ.get('PFP') or os.path.join(os.path.dirname(L.KDROOT), 'GitHub draft', 'pfp.png')       # the author's picture: no part of the source, it lies beside it


def grow(a, k): return np.repeat(np.repeat(a, k, 0), k, 1)


def plate(text):
    """the reel's plate (look.py) in dots, for letters three dots thick: its lines, corners, crescent and star are twice theirs. With the letters' place on it"""
    t = grow(L.letters(text), 3); w = t.shape[1] + 2 * (7 + 6 + 14 + 6); h = 42; a = np.zeros((h + 2, w, 4), np.uint8)
    def shape(i, c): yy, xx = np.mgrid[0:h, 0:w]; dx, dy = np.minimum(xx, w - 1 - xx) - i, np.minimum(yy, h - 1 - yy) - i; return (dx >= 0) & (dy >= 0) & ~((dx < c) & (dy < c))
    outer, fill, one, two = shape(0, 6), shape(2, 6), shape(5, 4), shape(6, 4)
    a[:h][outer] = (*L.LINE, 255); a[:h][fill] = (*L.PLATE, 255); a[:h][one & ~two] = (*L.DEEP, 255); a[2:][outer & (a[2:, :, 3] == 0)] = (*L.INK, 255)
    def ink(m, x, y, c, k):
        for d, q in ((k, L.INK), (0, c)): v = a[y + d:y + d + m.shape[0], x + d:x + d + m.shape[1]]; v[m[:v.shape[0], :v.shape[1]]] = (*q, 255)
    ink(grow(L.MOON, 2), 12, 14, L.LINE, 1); ink(grow(L.STAR, 2), w - 26, 14, L.LINE, 1); ink(t, (w - t.shape[1]) // 2, 10, L.GOLD, 2)
    return a, ((w - t.shape[1]) // 2, 10, (w + t.shape[1]) // 2 + 2, 10 + t.shape[0] + 2)


def signature():
    """a small plate as in the reel, with the author's picture in a thin gold frame over its left end, where the crescent would be"""
    a = L.plate(SIGN); n, lap = 22, 7; o = np.zeros((n + 1, lap + a.shape[1], 4), np.uint8); o[2:2 + len(a), lap:] = a; yy, xx = np.mgrid[0:n, 0:n]
    m = np.minimum(xx, n - 1 - xx) + np.minimum(yy, n - 1 - yy) > 0                                    # a square without its four corner dots
    for d, c in ((1, L.INK), (0, L.LINE)): o[d:n + d, d:n + d][m] = (*c, 255)
    p = Image.fromarray(grow(o, DOT)); p.paste(Image.open(ME).convert('RGB').resize(((n - 2) * DOT,) * 2, Image.LANCZOS), (DOT, DOT)); return p


def card():
    """the picture, and each line with its place (left, top, right, bottom; its dark edge counts, and the signature's whole plate)"""
    im = Image.fromarray(grow(L.night('card', TICK)[0], DOT)); a, b = plate(NAME); p = Image.fromarray(grow(a, DOT)); x = (W - p.width) // 2; im.paste(p, (x, TOP), p)
    at = [(NAME, tuple(v * DOT + (x, TOP)[i % 2] for i, v in enumerate(b)))]
    for text, k, y, col in LINES: p = L.big_letters(text, k, col); x = (W - p.width) // 2; im.paste(p, (x, y), p); at.append((text, (x, y, x + p.width, y + p.height)))
    p = signature(); x = (W - p.width) // 2; im.paste(p, (x, LOW), p); at.append((SIGN, (x, LOW, x + p.width, LOW + p.height)))
    return im, at


if __name__ == '__main__':
    im, at = card(); bad = 0
    for text, (l, t, r, b) in at: ok = l >= EDGE and t >= EDGE and r <= W - EDGE and b <= H - EDGE; bad += not ok; print('%-7s  %4d %4d %4d %4d  %s' % ('inside' if ok else 'OUTSIDE', l, t, r, b, text))
    im.save(sys.argv[1], optimize=True); size = os.path.getsize(sys.argv[1]); print('%d x %d, %d bytes' % (*im.size, size))
    if len(sys.argv) > 2: ImageDraw.Draw(im).rectangle((EDGE, EDGE, W - EDGE - 1, H - EDGE - 1), outline=(255, 0, 80), width=2); im.save(sys.argv[2])
    sys.exit(bad > 0 or size >= 1000000)
