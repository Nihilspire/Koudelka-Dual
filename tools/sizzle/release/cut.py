"""tools/sizzle/release: cuts the takes (scenes.py) and lays them out (look.py): python3 cut.py ...
   plan                      every scene's length, and the reel's
   gif FOLDER [NO...]        each scene's GIF, 1000 x 1120, under 10,000,000 bytes (../compose.py's STEPS), and its still at 2000 x 2240
   overview FOLDER           a row for the title card and each scene: the still, then five moments
   reel FOLDER MUSIC.wav     the MP4: the title card, then every scene, half a second from one into the next, the night going on behind them
   sheet OUT.jpg NO...       eight moments of a scene, small
KD_SHOOT is where the takes are; with KD_FAKE=1 the made-up ones. A scene is a list of its take's frames, by the marks the take kept.
KD_BORDER: what stands round the game, whatever the take was filmed with, since a take has only the picture itself: room (as the app comes from 0.24 on, the picture as tall as the screen), whole
(the same with INTEGER SCALING) or window (the gold frame up to 0.23, with INTEGER SCALING)."""
import gc, io, multiprocessing as mp, os, pickle, subprocess, sys, threading, time
from functools import lru_cache
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
import numpy as np                                                                                     # noqa: E402
from PIL import Image, ImageDraw                                                                       # noqa: E402
import look as K                                                                                       # noqa: E402
from compose import border, even, gif, rgb565, room                                                    # noqa: E402
SHOOT = os.environ.get('KD_SHOOT') or os.path.expanduser('~/kd-sizzle'); TAKES = SHOOT + ('/fake' if os.environ.get('KD_FAKE') else '') + '/takes/'
BORDER = os.environ.get('KD_BORDER') or 'room'; assert BORDER in ('room', 'whole', 'window'), BORDER
APP, LIMIT, CROSS, CARD, TICK = 'Koudelka Dual', 9.95e6, 15, 90, 3                                       # frames of a cross-fade, of the title card, of one of the night's moves
W, H = K.W, K.H


def span(*q): return [i for a, b in zip(q[::2], q[1::2]) for i in range(a, b)]


# no: (take, the frames shown by its marks m, the one of the take's frames that is the still). What's left out between two spans is a wait, a message or a room loading
SCENES = {
    '01': ('map', lambda m: span(m['door'] - 88, m['door'] - 32, m['asked'], m['asked'] + 36, m['through'] - 38, m['through'] + 12, m['there'] + 10, m['there'] + 66), lambda m: m['there'] + 50),     # up to the locked door; the key; the way open; the next room's map
    '02': ('next', lambda m: span(m['there'] - 48, m['there'] + 4, m['shown'] - 10, m['shown'] + 24, m['got'] - 5, m['got'] + 5, m['free'] + 7, m['hint'] + 69), lambda m: m['hint'] + 40),             # to the ring; what lies there; NEXT moves on; its hint
    '03': ('lives', lambda m: span(8, 184), lambda m: 110),
    '04': ('coming', lambda m: span(m['fight'] - 98, m['fight'] + 26, m['there'] + 74, m['there'] + 134), lambda m: m['there'] + 120),                                                                  # the steps run out; the enemy is on Link
    '05': ('fight', lambda m: span(m['picks'] - 16, m['picked'] + 2, m['goes off'] - 8, m['goes off'] + 16, m['goes off'] + 90, m['goes off'] + 112, m['goes off'] + 152, m['goes off'] + 212), lambda m: m['goes off'] + 170),     # the spell picked; it goes off
    '06': ('turns', lambda m: span(m['turns'][0][0], m['turns'][0][0] + 36, m['moved 0'] - 7, m['passed 0'] + 15, m['moved 1'] - 8, m['passed 1'] + 16, m['turns'][2][0] - 9, m['turns'][2][0] + 41), lambda m: m['moved 1'] - 2),
    '07': ('weapon', lambda m: span(4, 170), lambda m: m['uses'] + 30),
    '08': ('level', lambda m: span(m['keys'][0] - 22, m['keys'][-1] + 58), lambda m: m['keys'][-1] - 4),
    '09': ('cards', lambda m: span(2, 184), lambda m: 60),
    '10': ('items', lambda m: span(4, 194), lambda m: 108),
    '11': ('letters', lambda m: span(4, 188), lambda m: 80),
    '12': ('far', lambda m: span(4, 190), lambda m: 60),
    '13': ('one', lambda m: span(0, 176), lambda m: 60),
    '14': ('credits', lambda m: span(m['card'] + 4, m['save'] + 42), lambda m: m['save'] + 30)}

def name(no): return '%s %s' % (no, K.NAMES[no].replace('?', ''))


def whole(f):
    """a take off a Windows drive, a megabyte at a time: WSL can fail such a read for want of memory in one piece ("Cannot allocate memory"), and then it's asked again"""
    out = bytearray(); fd = os.open(f, os.O_RDONLY)
    try:
        while True:
            for k in range(20):
                try: b = os.pread(fd, 1 << 20, len(out)); break
                except OSError:
                    if k == 19: raise
                    time.sleep(.2 * (k + 1))
            if not b: return bytes(out)
            out += b
    finally: os.close(fd)


class Shot:
    """a take, and its screens at half the device's size (q 1) or whole (q 2)"""
    def __init__(s, take):
        s.T = pickle.loads(whole(TAKES + take + '.take')); s.r = r = s.T['info']['rect']; s.one = r[4] == K.ONE[2]; s.screens = (K.ONE,) if s.one else (K.TOP, K.LOW); s.mid = K.ONEMID if s.one else K.MID; s.n = len(s.T['f'])
        p, s.r = (border(r), r) if BORDER == 'window' else room(r[4], r[5], BORDER == 'whole')
        s.pane = {q: p if (q == 2) != s.one else p.resize((r[4] * 2, r[5] * 2), Image.NEAREST) if s.one else p.resize((r[4] // 2, r[5] // 2), Image.BOX) for q in (1, 2)}
        bad = {f['osd'] for f in s.T['f'] if f.get('osd') and not f['osd'].startswith('LOADED')}; assert not bad, ('the app says something over the game', bad)
        s.game = lru_cache(16)(lambda i: Image.fromarray(rgb565(*s.T['g'][i]))); s.page = lru_cache(16)(lambda i: Image.open(io.BytesIO(s.T['p'][i])).convert('RGBA'))
    def pictures(s, i, q=1):
        """what's on each screen at the take's frame i, the finger over it"""
        f = s.T['f'][i]; x, y, w, h = (v * q // (1 if s.one else 2) for v in s.r[:4]); top = s.pane[q].copy()
        if f['g'] >= 0: top.paste(Image.fromarray(even(s.game(f['g']), w, h)), (x, y))
        p = s.page(f['link']); size = tuple(v * q for v in s.screens[-1][2:]); p = p if p.size == size else p.resize(size, Image.BOX if size[0] < p.size[0] else Image.NEAREST)
        if s.one: top.paste(p, (0, 0), p); out = [top]
        else: out = [top, p.convert('RGB')]
        for page, px, py, age, *r in f['taps']: s.disc(out[-1], px * q * (1.5 if s.one else 1), py * q * (1.5 if s.one else 1), age, (r[0] if r else 21) * q)
        return out
    @staticmethod
    def disc(im, x, y, age, r):
        """where a finger is: a white disc while it's down, then fading over a third of a second"""
        a = .62 if age <= 3 else .62 * (1 - (age - 3) / 10)
        if a <= 0: return
        R = int(r * (1 + max(0, age - 3) * .035)); m = Image.new('L', (6 * R + 2, 6 * R + 2), 0); ImageDraw.Draw(m).ellipse((0, 0, 6 * R, 6 * R), fill=int(255 * a)); im.paste((255, 255, 255), (round(x - R), round(y - R)), m.resize((2 * R, 2 * R), Image.BOX))


@lru_cache(2)
def shot(take): return Shot(take)                                                                       # up to 0.3 GB each: two are enough for a cross-fade


def plan(no):
    """the shot, its frames, and which of them (0 to 1) is the still"""
    t, f, still = SCENES[no]; s = shot(t); m = s.T['info']['marks']; L = f(m); assert L and min(L) >= 0 and max(L) < s.n, (no, min(L), max(L), s.n); k = min(range(len(L)), key=lambda j: abs(L[j] - still(m))); return s, L, (k + .5) / len(L)


@lru_cache(None)
def empty(no, q=1): s = shot(SCENES[no][0]); return K.surround(K.NAMES[no], q, screens=s.screens, mid=s.mid)


def frame(no, j, q=1, fade=0):
    """the scene's frame j before the still night; fade: at each end that many frames in which the screens, not what's round them, come up out of the dark and go again: so a GIF begins again"""
    s, L, still = plan(no); im = empty(no, q).copy(); k = min(1, (j + 1) / (fade + 1), (len(L) - j) / (fade + 1)) if fade else 1
    for p, (x, y, w, h) in zip(s.pictures(L[j], q), s.screens): im.paste(p if k >= 1 else p.point(lambda v: int(v * k)), (x * q, y * q))
    return im


# ---------------------------------------------------------------- the reel
@lru_cache(None)
def veil(key):
    """what stands before the night: its own colours, and how much of the night comes through. key: a scene's number, 'card', or 'bare' for two screens with no plate between them"""
    s = shot(SCENES[key][0]) if key in SCENES else None; name = K.NAMES[key] if s else K.TITLE if key == 'card' else None
    ends = [np.asarray(K.surround(name, 1, np.full((374, 334, 3), v, np.uint8), *((s.screens, s.mid) if s else ())), np.float32) for v in (0, 255)]; return ends[0], (ends[1] - ends[0]) / 255


@lru_cache(4)
def nights(shape, block): return K.night(shape, 40 + 60 * block, 60)


def sky(shape, t): k = t // TICK; return nights(shape, k // 60)[k % 60]


def shape(key): return 'one' if key in SCENES and shot(SCENES[key][0]).one else 'two'


def paint(key, t, j=0):
    """the reel's frame t, the item's own frame j, before the night of that moment"""
    base, through = veil(key); im = Image.fromarray((base + K.big(sky(shape(key), t))[:H, :W] * through + .5).astype(np.uint8))
    if key == 'bare': return im
    if key == 'card':
        S = shot('title'); im.paste(S.pictures(min(j, S.n - 1))[1], K.LOW[:2]); x, y, w, h = K.TOP; im.paste(K.titletop(sky('wide', t)), (x, y)); return im
    s, L, still = plan(key)
    for p, (x, y, w, h) in zip(s.pictures(L[j]), s.screens): im.paste(p, (x, y))
    return im


@lru_cache(None)
def line():
    """[(first frame, frames, key)] of the reel, and its length"""
    out = [(0, CARD, 'card')]; at = CARD
    for no in SCENES: n = len(plan(no)[1]); out.append((at - CROSS, n, no)); at += n - CROSS
    return out, at


def reel(t):
    L, total = LINE or line(); on = [(key, t - at) for at, n, key in L if at <= t < at + n]; P = [paint(key, t, j) for key, j in on]; im = P[0]
    if len(P) == 2:
        a = (on[1][1] + 1) / (CROSS + 1); im = Image.blend(*P, a); box = (0, K.MID - 28, W, K.MID + 30)
        if shape(on[0][0]) == shape(on[1][0]): none = paint('bare', t).crop(box); old, new = (p.crop(box) for p in P); im.paste(Image.blend(old, none, 2 * a) if a < .5 else Image.blend(none, new, 2 * a - 1), box[:2])       # one plate goes, then the other comes: their words never mix
    k = min(1, (t + 1) / 8, (total - t) / 24); return (im if k >= 1 else Image.blend(Image.new('RGB', im.size), im, k)).tobytes()


LINE = None                                                                                              # line(), once make_reel has it


def make_reel(to, music, jobs=3, ahead=36):
    """a stretch at a time, each with jobs of its own and only its two takes in memory: with all fifteen there every job copies most of them bit by bit, 1.5 GB each. ahead: the frames that may
    wait for ffmpeg, 3.4 MB each; the jobs are faster than it is"""
    global LINE
    fork = mp.get_context('fork')
    with fork.Pool(1) as Q: LINE = Q.apply(line)
    L, total = LINE; secs = total / 30; out = '%s/00 %s - release sizzle.mp4' % (to, APP); tmp = SHOOT + '/reel.mp4'; t0 = time.time(); print('%d frames, %.2f s' % (total, secs), flush=True)
    sound = 'afade=t=in:d=0.4,afade=t=out:st=%.3f:d=2.4,loudnorm=I=-14.5:TP=-1.5:LRA=11' % (secs - 2.4)
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', '30', '-i', '-', '-i', music, '-t', '%.4f' % secs, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '23', '-pix_fmt', 'yuv420p',
                          '-threads', '8', '-af', sound, '-c:a', 'aac', '-ar', '48000', '-ac', '2', '-b:a', '160k', '-map_metadata', '-1', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
    def turns(a, b, room):
        for i in range(a, b): room.acquire(); yield i
    for k, (at, n, key) in enumerate(L):
        for q in L[max(0, k - 1):k + 1]: shot('title' if q[2] == 'card' else SCENES[q[2]][0])
        gc.collect(); room = threading.Semaphore(ahead)
        with fork.Pool(jobs) as Q:
            for b in Q.imap(reel, turns(at, L[k + 1][0] if k + 1 < len(L) else total, room), 6): p.stdin.write(b); room.release()
    p.stdin.close(); assert p.wait() == 0; subprocess.run(['cp', tmp, out], check=True); os.remove(tmp); print('%s: %.1f MB, made in %.0f s' % (os.path.basename(out), os.path.getsize(out) / 1e6, time.time() - t0))


# ---------------------------------------------------------------- the single files
def make_gif(to, no):
    s, L, still = plan(no); n = len(L); r = gif(lambda: (frame(no, j, fade=4 if no != '13' else 0) for j in range(n)), '%s/%s.gif' % (to, name(no)), LIMIT); frame(no, int(n * still), 2).save('%s/%s.png' % (to, name(no)), optimize=True)
    print('%s: %.2f s, %.2f MB' % (name(no), n / 30, r['bytes'] / 1e6), flush=True)


def small(im): return im.resize((250, 280), Image.LANCZOS)


def overview(to):
    out = Image.new('RGB', (6 * 250, (1 + len(SCENES)) * 280)); S = shot('title')
    for i in range(6): out.paste(small(K.titlecard(S.pictures(min(S.n - 1, i * 18))[1])), (i * 250, 0))
    for r, no in enumerate(SCENES, 1):
        s, L, still = plan(no); n = len(L)
        for i, j in enumerate([int(n * still)] + [int((k + .5) * n / 5) for k in range(5)]): out.paste(small(frame(no, j)), (i * 250, r * 280))
    out.save(to + '/00 Overview.jpg', quality=90); print('overview', out.size)


if __name__ == '__main__':
    what, *q = sys.argv[1:]
    if what == 'plan':
        for no in SCENES: s, L, still = plan(no); print('%-34s %3d frames %.2f s  %s' % (name(no), len(L), len(L) / 30, s.T['info']['marks']))
        print('the reel: %.2f s' % (line()[1] / 30))
    if what == 'gif':
        for no in q[1:] or SCENES: make_gif(q[0], no)
    if what == 'overview': overview(q[0])
    if what == 'reel': make_reel(q[0], q[1])
    if what == 'sheet':
        out = Image.new('RGB', (8 * 250, len(q[1:]) * 280))
        for r, no in enumerate(q[1:]): n = len(plan(no)[1]); [out.paste(small(frame(no, int((k + .5) * n / 8))), (k * 250, r * 280)) for k in range(8)]
        out.save(q[0], quality=88)
