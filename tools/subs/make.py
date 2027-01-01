"""make.py [-q] [FILM ...]   the drafts (draft.py) with the corrections in WORK/fixes.txt, timed by the sound: WORK/srt/FILM.srt, and WORK/all.json for the page (page.py).
   It names what wants a second look: words of a correction that no hearing has, lines too fast or too long to read. -q: only films with such lines.
   WORK/fixes.txt has a part for each film ("== FILM") and a correction a line; a number is the draft's:
     12 New words            instead of the draft's 12
     12-13 New words         instead of both, as one
     12 One / Two            cut in two
     12 -                    left out
     12?   or   12? New words ## what else was heard there         marked: to be checked by ear
     +12.3-14.5 New words    one more, with times of its own (+? marks it)
     *                       by itself: all of the film's lines are marked
   It has the game's own words in it, so it stays in the work folder"""
import difflib, json, os, re, sys, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compare import WORK, films, norm
from draft import draft

FAST, EASE, LONG = 23, 17, 84          # letters a second nobody can read; letters a second that are easy; letters that don't fit two rows
LEAST = 1.0                            # no subtitle is shorter, in seconds


class Sub:
    """one subtitle: its words, each [text, moment or None, how sure], whether it's sure, what else was heard, times of its own"""
    def __init__(s, W, sure=True, note='', own=None): s.W, s.sure, s.note, s.own = W, sure, note, own
    def text(s): return ' '.join(w[0] for w in s.W)


def timed(new, old):
    """the new words with the moments of the old ones they stand for; what lies between is spread out"""
    N = [[x, None, 0.] for x in new]
    for op, i0, i1, j0, j1 in difflib.SequenceMatcher(None, [norm(x) for x in new], [norm(w[0]) for w in old], autojunk=False).get_opcodes():
        for i in range(i0, i1):
            if op == 'equal': N[i][1:] = old[j0 + i - i0][1:3]
            elif op == 'replace': N[i][1] = old[j0][1] + (old[j1 - 1][1] - old[j0][1]) * ((i - i0) / (i1 - i0 - 1) if i1 - i0 > 1 else 0)
    have = [i for i, w in enumerate(N) if w[1] is not None]
    for i, w in enumerate(N):
        if w[1] is not None: continue
        a = [k for k in have if k < i]; b = [k for k in have if k > i]
        if a and b: w[1] = N[a[-1]][1] + (N[b[0]][1] - N[a[-1]][1]) * (i - a[-1]) / (b[0] - a[-1])
        else: w[1] = N[b[0]][1] - .28 * (b[0] - i) if b else N[a[-1]][1] + .28 * (i - a[-1]) if a else old[0][1] + .28 * i
    return N


def fixes(film):
    on, out = False, []
    for l in open(WORK + '/fixes.txt', encoding='utf-8') if os.path.exists(WORK + '/fixes.txt') else []:
        if l.startswith('== '): on = l.split()[1] == film
        elif on and l.strip() and not l.startswith('#'): out.append(l.strip())
    return out


def build(film):
    """a film's subtitles in order, and the corrections' words that no hearing has"""
    R, T = draft(film); D = {n: [w[:3] for w in W] for n, (W, _) in enumerate(T, 1)}; out = {n: [Sub(W)] for n, W in D.items()}; more = []; every = False; new = []
    heard = {norm(w[0]) for X in R.values() for w in X}
    for l in fixes(film):
        if l == '*': every = True; continue
        m = re.match(r'\+(\??)\s*([\d.]+)-([\d.]+)\s+(.*)$', l)
        if m: x, _, note = m[4].partition('##'); more.append(Sub([[w, None, 0.] for w in x.split()], not m[1], note.strip(), (float(m[2]), float(m[3])))); continue
        m = re.match(r'(\d+)(?:-(\d+))?(\??)(?:\s+(.*))?$', l); assert m, (film, l)
        a, z = int(m[1]), int(m[2] or m[1]); x, _, note = (m[4] or '').partition('##'); x, note = x.strip(), note.strip(); assert all(n in D for n in range(a, z + 1)), (film, l, len(D))
        if x == '-': out[a] = []
        elif not x:
            for s in out[a]: s.sure, s.note = not m[3], note
        else:
            parts = [p.split() for p in x.split(' / ')]; N = timed([w for p in parts for w in p], [w for n in range(a, z + 1) for w in D[n]]); new += [w[0] for w in N if norm(w[0]) and norm(w[0]) not in heard]; out[a] = []; i = 0
            for p in parts: out[a].append(Sub(N[i:i + len(p)], not m[3], note)); i += len(p)
        for n in range(a + 1, z + 1): out[n] = []
    L = [s for n in sorted(out) for s in out[n]] + more
    if every:
        for s in L: s.sure = False
    return sorted(L, key=lambda s: s.own[0] if s.own else s.W[0][1]), new


# ---- when a line is on
def loud(film, kind):
    """loudness in dB, 50 a second, each over 60 ms"""
    w = wave.open('%s/%s/%s.wav' % (WORK, kind, film)); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32); n = len(x) // 320
    return 10 * np.log10(np.convolve((x[:n * 320].reshape(n, 320) ** 2).mean(1), np.ones(3) / 3, 'same') + 1)


def around(versions, first, last, end):
    """the voice's first and last moment round a line's first and last word; None where it doesn't stand out. Whisper's moment of a word is the voice's own (a median of
    0.04 s late over 210 lines with quiet round them), but the line's sound begins a little before its first word's and ends a quarter of a second after its last one's"""
    best = None
    for V in versions:                                              # the version where voice and the rest lie further apart
        q = V[int(max(0, first - 1.6) * 50):int(min(end, last + 2) * 50)]
        if len(q) < 20: continue
        low, high = np.percentile(q, 30), np.percentile(q, 95)
        if best is None or high - low > best[0]: best = (high - low, low + .5 * (high - low), V)
    if best is None or best[0] < 7: return None, None
    _, edge, V = best; k = a = min(len(V) - 1, int(first * 50)); quiet = 0; seen = V[k] > edge
    while k > max(0, (first - .6) * 50) and quiet < 7:
        k -= 1
        if V[k] > edge: a, quiet, seen = k, 0, True
        else: quiet += 1
    if not seen:                                                    # the voice sets in a little after the word's moment
        for k in range(a, min(len(V), a + 18)):
            if V[k] > edge: a, seen = k, True; break
    k = b = min(len(V) - 1, int(last * 50)); quiet = 0
    while k < min((last + 1.3) * 50, len(V) - 1) and quiet < 14:
        k += 1
        if V[k] > edge: b, quiet = k, 0
        else: quiet += 1
    return (a / 50 if seen else None), (b + 1) / 50


def times(film, L):
    """from and to of every subtitle, in seconds"""
    versions = [loud(film, 'wav'), loud(film, 'voice')]; end = len(versions[0]) / 50; out = []; need = [max(LEAST, len(s.text()) / EASE) for s in L]
    first = [s.own[0] + .2 if s.own else s.W[0][1] for s in L]; last = [s.own[1] - .5 if s.own else s.W[-1][1] for s in L]
    for i, s in enumerate(L):                                       # as long as it's said
        if s.own: out.append(list(s.own)); continue
        f, l = first[i], last[i]; a, b = around(versions, f, l, end); low = max(0, last[i - 1] + .15 if i else 0); high = min(end, first[i + 1] - .08 if i + 1 < len(L) else end)
        a = max(low, f - .15 if a is None else a - .08); b = l + .6 if b is None else max(b, l + .2)
        out.append([min(a, max(0, f - .05)) if a > f + .4 else a, min(max(b, l + .2), max(high, a + .3), end)])
    for i, t in enumerate(out):                                     # long enough to read, and no flicker between two
        nxt = out[i + 1][0] if i + 1 < len(out) else end; t[1] = min(nxt, max(t[1] + .3, t[0] + need[i]))
        if nxt - t[1] < .35: t[1] = nxt
    true = [t[0] for t in out]
    for i, t in enumerate(out):                                     # said too fast to read: a little earlier where there is room, ...
        if t[1] - t[0] < need[i] and not L[i].own: t[0] = max(out[i - 1][1] if i else 0, t[0] - .3, t[1] - need[i])
    for _ in range(12):                                             # ... and the change to the next one, near its true moment, where both have about as long as they need
        for i in range(len(out) - 1):
            p, q = out[i], out[i + 1]
            if p[1] != q[0] or L[i].own or L[i + 1].own: continue
            dp, dq = p[1] - p[0], q[1] - q[0]
            if min(dp / need[i], dq / need[i + 1]) >= 1: continue
            if dp / need[i] < 1 <= dq / need[i + 1]: m = min(p[0] + need[i], q[1] - need[i + 1])
            elif dq / need[i + 1] < 1 <= dp / need[i]: m = max(q[1] - need[i + 1], p[0] + need[i])
            else: m = p[0] + (q[1] - p[0]) * need[i] / (need[i] + need[i + 1])
            p[1] = q[0] = min(max(m, true[i + 1] - .35), true[i + 1] + .4)
    return [[round(a, 2), round(b, 2)] for a, b in out]


def stamp(s): ms = round(s * 1000); return '%02d:%02d:%02d,%03d' % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)


if __name__ == '__main__':
    q = '-q' in sys.argv; only = [x for x in sys.argv[1:] if x != '-q']; page = []; os.makedirs(WORK + '/srt', exist_ok=True)
    if only and os.path.exists(WORK + '/all.json'): page = [p for p in json.load(open(WORK + '/all.json', encoding='utf-8')) if p['film'] not in only]
    for film in only or films():
        L, new = build(film); X = times(film, L); bad = []; f = '%s/srt/%s.srt' % (WORK, film)
        for k, (s, (a, b)) in enumerate(zip(L, X)):
            n = len(s.text()); rate = n / max(.1, b - a)
            if rate > FAST: bad.append('%.0f letters a second: %s' % (rate, s.text()))
            if n > LONG: bad.append('%d letters: %s' % (n, s.text()))
            if k and a < X[k - 1][1] - .001: bad.append('before the last one ends, at %.2f: %s' % (a, s.text()))
        if L: open(f, 'w', encoding='utf-8', newline='\r\n').write(''.join('%d\n%s --> %s\n%s\n\n' % (i, stamp(a), stamp(b), s.text()) for i, (s, (a, b)) in enumerate(zip(L, X), 1)))
        elif os.path.exists(f): os.remove(f)
        page.append(dict(film=film, lines=[dict(a=a, b=b, text=s.text(), sure=s.sure, note=s.note) for s, (a, b) in zip(L, X)]))
        if bad or not q: print('%-7s %3d subtitles, %4d words, %d marked%s' % (film, len(L), sum(len(s.W) for s in L), sum(not s.sure for s in L), '; words no hearing has: ' + ' '.join(new) if new else ''))
        for x in bad: print('        ' + x)
    page.sort(key=lambda p: p['film']); json.dump(page, open(WORK + '/all.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print('%d films, %d subtitles, %d marked' % (len(page), sum(len(p['lines']) for p in page), sum(not l['sure'] for p in page for l in p['lines'])))
