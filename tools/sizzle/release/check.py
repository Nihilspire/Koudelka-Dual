"""tools/sizzle/release: the finished files opened again and measured, nothing shown: python3 check.py FOLDER [gifs|reel|match|stills|border]
   gifs     size, under 10,000,000 bytes, length and pictures a second, that it loops; how long nothing moves on the game's screen and on Link's; a screen gone dark other than at its two ends;
            a picture that jumps out for a moment; the plate and the night the same from first to last
   reel     the MP4's streams, length, size and what's written into it; a dark or a silent stretch, how loud it is, its peaks once encoded (under -0.3 dB); that each scene's plate is there when it should be
   match    the MP4 again: five moments of every scene held against the take they come from, and no picture in all of it that jumps out for a moment
   stills   2000 x 2240, and both screens have something on them
   border   what stands beside the game, in every still, GIF and scene of the MP4, held against the app's own pane (compose.py, room): the same dots, never moving, and the picture begins where it should"""
import glob, json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
import numpy as np                                                                                     # noqa: E402
from PIL import Image                                                                                  # noqa: E402
import look as K                                                                                       # noqa: E402
W, H = K.W, K.H; bad = []


def say(ok, *t):
    print('  ' if ok else '!!', *t, flush=True)
    if not ok: bad.append(' '.join(map(str, t)))


def frames(f, q=2):
    """the file's pictures at 30 a second, grey, one dot for q"""
    w, h = W // q, H // q; p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-i', f, '-vf', 'fps=30,scale=%d:%d:flags=area,format=gray' % (w, h), '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(w * h)
        if len(b) < w * h: break
        yield np.frombuffer(b, np.uint8).reshape(h, w).astype(np.int16)
    p.wait()


def longest(q):
    """the longest run of True, and where it begins"""
    best = (0, 0); n = 0
    for i, v in enumerate(list(q) + [False]):
        if v: n += 1
        else: best = max(best, (n, i - n), key=lambda t: t[0]); n = 0
    return best


def gifs(to):
    for f in sorted(glob.glob(to + '/[0-9][0-9] *.gif')):
        one = os.path.basename(f).startswith('13'); size = os.path.getsize(f); g = Image.open(f); n = g.n_frames; d = []
        for i in range(n): g.seek(i); d.append(g.info['duration'])
        secs = sum(d) / 1000; F = list(frames(f)); cut = lambda a, r: a[r[1] // 2:(r[1] + r[3]) // 2, r[0] // 2:(r[0] + r[2]) // 2]; S = [K.ONE] if one else [K.TOP, K.LOW]; out = []
        for r in S:
            L = [cut(a, r) for a in F]; move = [np.abs(b - a).mean() for a, b in zip(L, L[1:])]; still = longest(m < .05 for m in move); dark = longest(a.mean() < 4 for a in L[5:-5]); hop = [i for i in range(1, len(L) - 1) if np.abs(L[i] - L[i - 1]).mean() > 12 and np.abs(L[i + 1] - L[i]).mean() > 12 and np.abs(L[i + 1] - L[i - 1]).mean() < 4]; out.append((still, dark, hop, round(float(np.mean([a.mean() for a in L])))))
        a, b = F[len(F) // 3], F[-len(F) // 3]; mask = np.ones(a.shape, bool)
        for x, y, w, h in S: mask[(y - 2) // 2:(y + h + 2) // 2 + 1, (x - 2) // 2:(x + w + 2) // 2 + 1] = False
        same = np.abs(a - b)[mask].max(); ok = size < 1e7 and g.size == (W, H) and g.info.get('loop') == 0 and out[0][0][0] < 75 and not any(o[2] for o in out) and same <= 24
        say(ok, '%-38s %5.2f MB %5.2f s %3d pictures (%.0f a second) loop %s, round the screens differs by %d' % (os.path.basename(f), size / 1e6, secs, n, n / secs, g.info.get('loop'), same))
        for name, (still, dark, hop, light) in zip(('one screen',) if one else ('the game', 'Link'), out): print('        %-10s light %3d, stands still at most %.1f s (from %.1f), dark at most %.1f s%s' % (name, light, still[0] / 30, still[1] / 30, dark[0] / 30, ', JUMPS at %s' % hop if hop else ''))


def stills(to):
    for f in sorted(glob.glob(to + '/[0-9][0-9] *.png')):
        im = Image.open(f).convert('L'); one = os.path.basename(f).startswith('13'); a = np.asarray(im, np.float32); S = [K.ONE] if one else [K.TOP, K.LOW]; L = [a[2 * y:2 * (y + h), 2 * x:2 * (x + w)] for x, y, w, h in S]
        say(im.size == (2 * W, 2 * H) and all(q.std() > 6 and q.mean() > 3 for q in L), '%-38s %s %.2f MB, light %s, spread %s' % (os.path.basename(f), im.size, os.path.getsize(f) / 1e6, [round(float(q.mean())) for q in L], [round(float(q.std())) for q in L]))


def reel(to):
    import cut as C
    f = glob.glob(to + '/00 *.mp4')[0]; q = json.loads(subprocess.check_output(['ffprobe', '-loglevel', 'error', '-show_streams', '-show_format', '-of', 'json', f])); v = next(s for s in q['streams'] if s['codec_type'] == 'video'); a = next(s for s in q['streams'] if s['codec_type'] == 'audio'); secs = float(q['format']['duration']); lines, total = C.line()
    say(v['codec_name'] == 'h264' and (v['width'], v['height']) == (W, H) and v['pix_fmt'] == 'yuv420p' and abs(secs - total / 30) < .1, '%s: %.1f MB, %.2f s, %s %dx%d %s %s; %s %s Hz %d channels' % (os.path.basename(f), os.path.getsize(f) / 1e6, secs, v['codec_name'], v['width'], v['height'], v['pix_fmt'], v['avg_frame_rate'], a['codec_name'], a['sample_rate'], a['channels']))
    print('   written into it:', q['format'].get('tags'), v.get('tags'), a.get('tags')); t = subprocess.run(['ffmpeg', '-hide_banner', '-i', f, '-af', 'silencedetect=n=-45dB:d=0.6,ebur128=peak=true', '-vf', 'blackdetect=d=0.2:pix_th=0.06', '-f', 'null', '-'], capture_output=True, text=True).stderr
    loud = re.findall(r'I:\s+(-?[\d.]+) LUFS', t)[-1]; peak = float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', t)[-1]); quiet = [x for x in re.findall(r'silence_start: ([\d.]+)', t) if float(x) < secs - 1]; black = re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', t); say(peak < -.3 and not quiet and all(float(b) < .6 or float(b) > secs - 1.2 for a, b in black), 'loudness %s LUFS, peaks at %.1f dB, silent from %s, black %s' % (loud, peak, quiet, black))
    F = {}; want = {}
    for at, n, key in lines: want[at + n // 2] = key
    for i, im in enumerate(frames(f)):
        if i in want: F[want[i]] = im
    for key, im in F.items():
        s, L, still = C.plan(key) if key != 'card' else (None, None, None); ref = np.asarray(C.empty(key).convert('L').resize((W // 2, H // 2), Image.BOX), np.int16) if key != 'card' else np.asarray(K.surround(K.TITLE).convert('L').resize((W // 2, H // 2), Image.BOX), np.int16)
        mid = (K.MID if key == 'card' else s.mid) // 2; w = K.plate(K.TITLE if key == 'card' else K.NAMES[key]).shape[1] * K.DOT // 4 - 2; box = np.s_[mid - 13:mid + 13, W // 4 - w:W // 4 + w]; d = np.abs(im[box] - ref[box]).mean(); say(d < 6, 'plate of %s at %.1f s: off by %.1f on average' % (key, next(k for k, v in want.items() if v == key) / 30, d))


def match(to):
    import cut as C
    lines, total = C.line(); want = {at + int(n * k): (key, int(n * k)) for at, n, key in lines if key != 'card' for k in (.13, .32, .5, .68, .87)}; F = {}; hop = []; three = []; boxes = [np.s_[y // 2:(y + h) // 2, x // 2:(x + w) // 2] for x, y, w, h in (K.TOP, K.LOW)]; n = 0
    for i, im in enumerate(frames(glob.glob(to + '/00 *.mp4')[0])):
        n += 1; three = three[-2:] + [im]
        if i in want: F[i] = im
        if len(three) == 3: hop += [round((i - 1) / 30, 2) for b in boxes if min(np.abs(three[1][b] - three[0][b]).mean(), np.abs(three[2][b] - three[1][b]).mean()) > 9 and np.abs(three[2][b] - three[0][b]).mean() < 4]
    say(n == total and not hop, '%d pictures of %d; for a moment only: %s' % (n, total, hop or 'none')); off = {}
    for t, (key, j) in sorted(want.items()):
        ref = np.asarray(Image.fromarray(np.asarray(C.paint(key, t, j))).convert('L').resize((W // 2, H // 2), Image.BOX), np.int16); off.setdefault(key, []).append(round(float(max(np.abs(F[t][b] - ref[b]).mean() for b in boxes)), 1))
    for key, d in off.items(): say(max(d) < 4, 'scene %s against its take: off by %s' % (key, ' '.join('%.1f' % v for v in d)))


def border(to):
    import cut as C
    if C.BORDER == 'window': return print('   the gold frame: not looked at here')
    def strips(r, q, one):
        """where the border is on the whole picture: {which side: the slice there, the slice in the pane}; with one screen only the left, since Link comes in from the right. q: 2 for a still"""
        x, y, w, h, pw, ph, _ = [v * (q if one else 1) // (1 if one else 3 - q) for v in r]; X, Y = (v * q for v in (K.ONE if one else K.TOP)[:2]); return {k: (np.s_[Y:Y + ph, X + a:X + b], np.s_[:, a:b]) for k, a, b in (('left', 0, x), ('right', x + w, pw)) if b > a and not (one and k == 'right')}
    def panes(one): return C.shot('one' if one else 'cards')
    for f in sorted(glob.glob(to + '/[0-9][0-9] *.png')):
        one = os.path.basename(f).startswith('13'); S = panes(one); a = np.asarray(Image.open(f).convert('RGB')).astype(int); b = np.asarray(S.pane[2]).astype(int); off = {k: int(np.abs(a[i] - b[j]).max()) for k, (i, j) in strips(S.r, 2, one).items()}; say(len(off) == 2 - one and not any(off.values()), '%-38s off by %s' % (os.path.basename(f), off))
    for f in sorted(glob.glob(to + '/[0-9][0-9] *.gif')):
        one = os.path.basename(f).startswith('13'); S = panes(one); b = np.asarray(S.pane[1]).astype(int); g = Image.open(f); first = {}; off = {}; move = 0; edge = []
        for i in range(0 if one else 4, g.n_frames - (0 if one else 4)):
            g.seek(i); a = np.asarray(g.convert('RGB')).astype(int)
            for k, (p, j) in strips(S.r, 1, one).items():
                d = np.abs(a[p] - b[j]); off[k] = max(off.get(k, 0), round(float(d.mean()), 2)); move = max(move, int(np.abs(a[p] - first.setdefault(k, a[p])).max()))
        say(len(off) == 2 - one and max(off.values()) < 2.5 and move == 0, '%-38s off by %s on average, moves by %d' % (os.path.basename(f), off, move))
    lines, total = C.line(); want = {at + int(n * k): key for at, n, key in lines if key != 'card' for k in (.2, .5, .8)}; off = {}; q = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-i', glob.glob(to + '/00 *.mp4')[0], '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    for i in range(total):
        r = q.stdout.read(W * H * 3)
        if i in want:
            one = want[i] == '13'; S = panes(one); a = np.frombuffer(r, np.uint8).reshape(H, W, 3).astype(int); b = np.asarray(S.pane[1]).astype(int); off.setdefault(want[i], []).extend(float(np.abs(a[p] - b[j]).mean()) for p, j in strips(S.r, 1, one).values())
    q.wait(); say(len(off) == 14 and max(max(v) for v in off.values()) < 4, 'the MP4, off by at most: ' + ', '.join('%s %.1f' % (k, max(v)) for k, v in sorted(off.items())))


if __name__ == '__main__':
    to = sys.argv[1]
    for what in sys.argv[2:] or ('gifs', 'stills', 'reel', 'match', 'border'): globals()[what](to)
    print('all well' if not bad else '%d to look at' % len(bad))
