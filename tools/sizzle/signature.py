"""tools/sizzle: a made-up signature for the ending's card: the game's name in a flowing hand with a swash under it. Nobody's own.
strokes(x, y, w): lists of points for film.py's drag(), w wide with its foot line at y, closer together where the hand is slow (the turns)"""
import math
# units: the small letters are 1 high, the foot line is 0, up is minus
K1 = [(.62, -2.35), (.5, -1.6), (.36, -.8), (.18, -.12), (-.05, .1), (-.25, -.05)]
K2 = [(1.75, -2.3), (1.35, -1.95), (.9, -1.5), (.5, -1.12), (.62, -1.02), (.82, -.9), (1.05, -.5), (1.3, -.1), (1.55, .02), (1.8, -.18)]
REST = [(2.42, -.86), (2.2, -1.0), (1.98, -.78), (1.9, -.38), (2.08, -.02), (2.36, -.12), (2.54, -.5), (2.44, -.88), (2.62, -.84), (2.84, -.96),                                  # o
        (2.78, -.5), (2.84, -.08), (3.06, -.02), (3.3, -.4), (3.44, -.94), (3.38, -.4), (3.46, -.04), (3.68, -.12),                                                                # u
        (4.3, -.84), (4.08, -1.0), (3.86, -.74), (3.82, -.28), (4.02, 0), (4.26, -.3), (4.46, -1.1), (4.66, -2.3), (4.5, -1.2), (4.46, -.2), (4.62, 0), (4.84, -.18),               # d
        (5.12, -.52), (5.26, -.86), (5.12, -1.0), (4.96, -.7), (4.96, -.24), (5.18, .02), (5.46, -.2),                                                                             # e
        (5.76, -1.1), (5.94, -2.1), (5.84, -2.42), (5.68, -2.0), (5.62, -.9), (5.68, -.1), (5.86, 0), (6.08, -.3),                                                                 # l
        (6.36, -1.2), (6.54, -2.12), (6.44, -2.42), (6.28, -2.0), (6.2, -.9), (6.14, -.02), (6.22, -.5), (6.46, -.92), (6.66, -.88), (6.6, -.6), (6.38, -.5), (6.56, -.2), (6.78, 0), (7.02, -.2),   # k
        (7.56, -.86), (7.34, -1.0), (7.12, -.74), (7.1, -.26), (7.28, 0), (7.5, -.26), (7.64, -.9), (7.6, -.3), (7.7, -.02), (7.96, -.12),                                          # a
        (8.6, -.62), (9.0, -.6), (8.9, -.1), (7.6, .48), (5.2, .82), (2.4, .84), (.9, .72), (1.1, .56), (3.4, .6), (6.0, .66), (8.8, .5)]                                           # the swash
SLANT, WIDE = .2, 9.4


def curve(p, step=.07):
    """through every point, smoothly (Catmull and Rom's), the points `step` apart at most, closer in the turns"""
    out = [p[0]]
    for i in range(len(p) - 1):
        a, b, c, d = p[max(0, i - 1)], p[i], p[i + 1], p[min(len(p) - 1, i + 2)]; n = max(2, math.ceil(math.hypot(c[0] - b[0], c[1] - b[1]) / step))
        for k in range(1, n + 1):
            t = k / n; out.append(tuple(.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1)))
    return out


def strokes(x, y, w):
    k = w / WIDE; return [[(x + (px - py * SLANT + .3) * k, y + py * k) for px, py in curve(s)] for s in (K1, K2, REST)]
