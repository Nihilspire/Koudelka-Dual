"""compare.py [-q] FILM ...   the hearings (whisper.ps1) side by side: each line of the first one with its times, and under it what the others heard differently there.
   -q   only how many of a film's lines all hearings agree on
   KD_SUBS is the work folder (sound.sh); without a FILM: all of them"""
import difflib, glob, json, os, re, sys
WORK = os.environ.get('KD_SUBS') or sys.exit('set KD_SUBS to the work folder')
# a hearing's name in WORK/out, and the seconds of silence that stood in front of its sound (wav10 and so on). The first one's lines count
HEARD = [('a', 0), ('c', 0), ('p', 0), ('m1', 10), ('m2', 10), ('m3', 20), ('m4', 20)]


def norm(s): return re.sub(r"[^a-z0-9']", '', s.lower().replace('\u2019', "'")).strip("'")


def words(film, name, shift):
    """a hearing's words of a film: [text, its moment by the sound, how sure, the number of its line, the line's two times]"""
    try: d = json.load(open('%s/out/%s/%s.json' % (WORK, name, film), encoding='utf-8', errors='replace'))
    except (OSError, ValueError): return None
    out = []
    for n, s in enumerate(d['transcription']):
        new = True
        for t in s['tokens']:
            if t['text'].startswith('[_'): continue
            if new or t['text'].startswith(' '): out.append([t['text'].strip(), t.get('t_dtw', -1) / 100 - shift, t['p'], n, s['offsets']['from'] / 1000 - shift, s['offsets']['to'] / 1000 - shift]); new = False
            else: out[-1][0] += t['text']; out[-1][2] = min(out[-1][2], t['p'])
    return [w for w in out if norm(w[0])]


def hearings(film):
    r = {name: words(film, name, shift) for name, shift in HEARD}
    return {k: w for k, w in r.items() if w is not None}


def align(A, X):
    """for each of A's words the place in X that goes with it, and one more for the end; below 0: words only X has stand before it (-place - 1)"""
    at = [0] * (len(A) + 1)
    for op, i0, i1, j0, j1 in difflib.SequenceMatcher(None, [norm(w[0]) for w in A], [norm(w[0]) for w in X], autojunk=False).get_opcodes():
        for i in range(i0, i1): at[i] = j0 + (i - i0) if op == 'equal' else j0 + (j1 - j0) * (i - i0) // max(1, i1 - i0)
        if op == 'insert' and 0 < i0 < len(A) and A[i0][3] != A[i0 - 1][3] and X[j0][1] - A[i0 - 1][1] > A[i0][1] - X[j1 - 1][1]: at[i0] = -j0 - 1     # to the line they are nearer to
    at[len(A)] = len(X)
    return at


def part(X, at, i, k):
    """X's words for A's words i to k"""
    return X[at[i] if at[i] >= 0 else -at[i] - 1:at[k] if at[k] >= 0 else -at[k] - 1]


def films(pattern='SC*'): return sorted(os.path.basename(f)[:-5] for f in glob.glob('%s/out/%s/%s.json' % (WORK, HEARD[0][0], pattern)))


if __name__ == '__main__':
    q = '-q' in sys.argv
    for film in [x for x in sys.argv[1:] if x != '-q'] or films():
        R = hearings(film); first = HEARD[0][0]; A = R[first]; M = {p: align(A, X) for p, X in R.items() if p != first}; out = []; same = n = i = 0
        while i < len(A):
            k = i
            while k < len(A) and A[k][3] == A[i][3]: k += 1
            L = A[i:k]; me = ' '.join(norm(w[0]) for w in L); odd = {}; n += 1
            for p, at in M.items():
                X = part(R[p], at, i, k); s = ' '.join(norm(w[0]) for w in X)
                if s != me: odd.setdefault(s, []).append((p, X))
            same += not odd; low = ' '.join('%s %.2f' % (w[0], w[2]) for w in L if w[2] <= .4)
            out.append('%3d %6.2f-%6.2f %s%s' % (n, L[0][4], L[0][5], ' '.join(w[0] for w in L), '   {%s}' % low if low else ''))
            out += ['        %-9s %s' % ('+'.join(p for p, _ in l), ' '.join(w[0] for w in l[0][1]) or '(nothing)') for l in odd.values()]; i = k
        print('== %s: hearings %s, %d lines, %d the same in all' % (film, ' '.join(R), n, same))
        if not q: print('\n'.join(out))
