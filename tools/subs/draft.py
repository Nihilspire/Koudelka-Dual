"""draft.py [-n] FILM ...   the first hearing's words of a film cut into subtitles, each with its number, and under it what the other hearings have there.
   -n   only those where the hearings differ or the first one was unsure
   The numbers are what fixes.txt goes by (make.py); they stay the same whatever other hearings come along"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compare import HEARD, align, films, hearings, norm, part
END = re.compile(r'[.?!\u2026]["\')\u201d]*$'); SOFT = re.compile(r'[,;:\u2014-]["\')]*$')
WIDE, LONG = 78, 6.5                                                # the letters and the seconds one subtitle can have
BEFORE = set('and but that because when if who which to so or for with in of from than as'.split())        # a good word to begin the second half with
NEVER = set('the a an of to my your his her this that and in is i mr st father'.split())                   # a bad one to end the first half with


def size(W): return sum(len(w[0]) + 1 for w in W) - 1
def span(W): return W[-1][1] - W[0][1] + .8


def halves(W):
    """a sentence that is too long, cut where it hurts least"""
    if size(W) <= WIDE and span(W) <= LONG or len(W) < 4: return [W]
    best, at, n = 1e9, 0, size(W)
    for i in range(2, len(W) - 1):
        last, first = W[i - 1], W[i]
        cost = abs(size(W[:i]) - n / 2) / n * 10 - min(3, max(0, first[1] - last[1] - .5) * 3) + 2 * (norm(last[0]) in NEVER) - 1.2 * (norm(first[0]) in BEFORE)
        cost -= 4 if END.search(last[0]) else 3 if SOFT.search(last[0]) else 0
        if cost < best: best, at = cost, i
    return halves(W[:at]) + halves(W[at:])


def cut(A):
    """a film's words as subtitles: whole sentences, and two short ones together only where they were one line and follow at once"""
    S, cur, out = [], [], []
    for i, w in enumerate(A):
        cur.append(w); nxt = A[i + 1] if i + 1 < len(A) else None
        if nxt is None or END.search(w[0]) or nxt[1] - w[1] > 1.6 or nxt[3] != w[3] and nxt[1] - w[1] > 1.1: S.append(cur); cur = []
    for s in S:
        for h in halves(s):
            p = out[-1] if out else None
            if p and h is s and END.search(p[-1][0]) and p[-1][3] == h[0][3] and h[0][1] - p[-1][1] < .9 and size(p) + size(h) < 62 and span(p + h) < 5: out[-1] = p + h
            else: out.append(h)
    return out


def draft(film):
    """the hearings of a film, and for every subtitle its words and {hearing: its words there}"""
    R = hearings(film); first = HEARD[0][0]; A = R[first]; M = {p: align(A, X) for p, X in R.items() if p != first}; out = []; i = 0
    for W in cut(A):
        k = i + len(W); v = {p: part(R[p], at, i, k) for p, at in M.items()}
        if i == 0: v = {p: R[p][:len(R[p]) if k == len(A) else max(at[k], -at[k] - 1)] for p, at in M.items()}         # what stands before the first word is the first one's
        out.append((W, v)); i = k
    return R, out


if __name__ == '__main__':
    few = '-n' in sys.argv
    for film in [x for x in sys.argv[1:] if not x.startswith('-')] or films():
        R, T = draft(film); print('== %s: hearings %s, %d subtitles' % (film, ' '.join(R), len(T))); calm = 0
        for n, (W, v) in enumerate(T, 1):
            me = ' '.join(norm(w[0]) for w in W); odd = {}; low = ' '.join('%s %.2f' % (w[0], w[2]) for w in W if w[2] <= .4)
            for p, X in v.items():
                s = ' '.join(norm(w[0]) for w in X)
                if s != me: odd.setdefault(s, []).append((p, X))
            if few and not odd and not low: calm += 1; continue
            print('%3d %6.1f %s%s' % (n, W[0][1], ' '.join(w[0] for w in W), '   {%s}' % low if low else ''))
            for l in odd.values(): print('      %-10s %s' % ('+'.join(p for p, _ in l), ' '.join(w[0] for w in l[0][1]) or '-'))
        if calm: print('    alike in all:', calm)
