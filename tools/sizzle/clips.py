"""tools/sizzle: the clips, cut from the takes: python3 clips.py NAME...
   map fight look rewind party items next launch one night     a clip each, KD_SHOOT/clips/NAME.gif
   around lives spoils far level ending coming cards saves fast tour buttons diary     the second batch (ending is a spoiler: it stays out of the montage), and credits, the end card without it
   reel:0 ... reel:8, then join                                 the montage's pieces, then the montage
   deliver FOLDER [NAME...]                                     the finished GIFs under their names, all or those named
A clip is a list of the take's frames, a title, and what lies over them. A take is the same every time, to the frame, so these numbers hold until its state changes."""
import os, re, shutil, subprocess, sys, tempfile, time
sys.path.insert(0, __file__.rsplit('/', 1)[0])
import numpy as np                                                                                     # noqa: E402
from compose import *                                                                                  # noqa: E402,F403
SHOOT = os.environ.get('KD_SHOOT') or os.path.expanduser('~/kd-sizzle')
FAKE = bool(os.environ.get('KD_FAKE'))                                                                  # made-up pictures, for looking at a layout
REEL = SHOOT + ('/fake' if FAKE else ''); OUT = REEL + '/clips'
VERSION = re.search(r'VERSION\s*=\s*"([^"]+)"', open(KDROOT + '/app/src/com/jack/koudelka/MainActivity.java', encoding='utf-8').read()).group(1)
NAMES = {'reel': '00 Koudelka Dual - quick montage', 'map': '01 The map follows you', 'fight': '02 Link reads the fight', 'look': '03 Four screen looks', 'rewind': '04 Rewind a bad turn', 'party': '05 Party and skills',
         'items': '06 Read what you carry', 'next': '07 Where to go next', 'launch': '08 The launcher and save states', 'one': '09 One screen - Link slides in', 'night': '10 The launcher at night (no game art)',
         'around': '11 Map sizes and the camera view', 'lives': '12 What lives here', 'spoils': '13 What an enemy can drop', 'far': '14 How far you are', 'level': '15 Level-up tips', 'ending': '16 SPOILER The end card',   # as numbered in the GitHub README's draft
         'coming': '17 A fight is coming', 'cards': '18 Details on a tap', 'saves': '19 Save and load from Link', 'fast': '20 Fast forward from Link', 'tour': '21 A tour of Link', 'buttons': '22 Every button on one page (no game art)',
         'diary': '23 Read the diaries', 'credits': '24 The end card (no spoilers)'}


def span(*q): return [i for a, b in zip(q[::2], q[1::2]) for i in range(a, b)]


class Clip:
    """plan: the take's frame for each film frame. box: frame index in the clip -> label or None. fade: film frames of a dip to black at each end.
    cross: the last frames melt into the first ones (the clip is that much shorter). first: the frame the file opens on, which is its thumbnail, so not a dark one"""
    def __init__(c, S, plan, box=None, fade=0, cross=0, first=0): c.S, c.plan, c.box, c.fade, c.cross, c.first = S, plan, box, fade, cross, first; c.n = len(plan) - cross
    def one(c, j): return c.S.frame(c.plan[j], c.box(j) if c.box else None)
    def frame(c, j):
        im = c.one(j)
        if j < c.cross: im = Image.blend(c.one(c.n + j), im, (j + 1) / (c.cross + 1))
        if c.fade and (j < c.fade or j >= c.n - c.fade): im = Image.blend(Image.new('RGB', im.size), im, (j + 1) / (c.fade + 1) if j < c.fade else (c.n - j) / (c.fade + 1))
        return im


def make(name, c):
    t = time.time(); o = getattr(c, 'first', 0); at = lambda j: c.frame((j + o) % c.n)                     # a loop can begin anywhere
    r = gif(lambda: (at(j) for j in range(c.n)), '%s/%s.gif' % (OUT, name)); a, b = (np.asarray(at(j), float) for j in (0, c.n - 1))
    print('%s: %.2f s, last to first %.2f; made in %.0f s' % (name, c.n / 30, np.abs(a - b).mean(), time.time() - t), flush=True); return r


def take(name, title, **kw):
    S = Set('%s/takes/%s.take' % (REEL, name), title, fake=FAKE, **kw)
    for f in S.T['f']: f['osd'] = '' if f['osd'].startswith('LOADED') else f['osd']                        # the quick load the take began with
    return S


# ---------------------------------------------------------------- the clips
def c_map(): return Clip(take('map', 'THE MAP FOLLOWS YOU'), span(1, 174, 224, 319), first=20)             # from black to black, in by one door, out by the other; the file opens once Link's map is up
def c_fight(): return Clip(take('fight', 'LINK READS THE FIGHT'), span(44, 109, 208, 290, 414, 432, 456, 464, 480, 548), fade=4, first=4)
def c_party(): S = take('party', 'PARTY AND SKILLS'); return Clip(S, span(0, len(S)))
def c_items(): S = take('items', 'READ WHAT YOU CARRY'); return Clip(S, span(0, len(S)))
def c_next(): return Clip(take('next', 'WHERE TO GO NEXT'), span(24, 86, 110, 152, 228, 342, 351, 427), fade=4, first=4)
def c_one(): S = take('one', 'ONE SCREEN: LINK SLIDES IN', one=True); return Clip(S, span(0, len(S)), cross=6)
def c_launch(): S = take('launch', 'THE LAUNCHER AND SAVE STATES', top=True); return Clip(S, span(0, len(S)), cross=8)
def c_night(): S = take('night', 'THE LAUNCHER AT NIGHT', top=True); return Clip(S, span(0, len(S)), cross=8)


def c_rewind():
    S = take('rewind', 'REWIND A BAD TURN'); b = S.T['info']['marks']['back']; hold = label([[('HOLD L3 & X', GOLD)]]); return Clip(S, span(0, len(S)) + [len(S) - 1] * 4, box=lambda j: hold if j >= b else None)


# ---------------------------------------------------------------- the second batch
def c_coming(): return Clip(take('coming', 'A FIGHT IS COMING'), span(36, 152, 230, 348), fade=4, first=4)       # between them the game loads the fight, white
def c_lives(): return Clip(take('lives', 'WHAT LIVES HERE'), span(2, 164), fade=4, first=4)
def c_around(): return Clip(take('around', 'MAP SIZES AND THE CAMERA VIEW'), span(4, 154, 158, 186, 190, 270), fade=4, first=4)   # the view waits 4 s before it goes back: not filmed
def c_spoils(): return Clip(take('spoils', 'WHAT AN ENEMY CAN DROP'), span(4, 192), cross=6)
def c_level(): return Clip(take('level', 'LEVEL-UP TIPS'), span(8, 188), fade=4, first=4)
def c_cards(): return Clip(take('cards', 'DETAILS ON A TAP'), span(4, 224), fade=4, first=4)
def c_diary(): return Clip(take('diary', 'READ THE DIARIES'), span(4, 206), cross=6)
def c_far(): return Clip(take('far', 'HOW FAR YOU ARE'), span(4, 212), fade=4, first=4)
def c_saves(): return Clip(take('saves', 'SAVE AND LOAD FROM LINK'), span(2, 206), fade=4, first=4)
def c_fast(): return Clip(take('fast', 'FAST FORWARD FROM LINK'), span(4, 168), fade=4, first=4)
def c_tour():
    """six of its fifteen steps, whole"""
    S = take('tour', 'A TOUR OF LINK'); m = S.T['info']['marks']['steps']; at = {S.T['f'][a + 8]['note']: (a + 3, b + 2) for a, b in zip(m, m[1:])}
    return Clip(S, [i for n in ('KOUDELKA LINK', 'PARTY', 'MAP', 'WHAT LIVES HERE', 'STORY', 'SET') for i in range(*at[n])], fade=4, first=4)
def c_buttons(): return Clip(take('buttons', 'EVERY BUTTON ON ONE PAGE', top=True), span(4, 164), fade=4, first=4)
def c_ending(): return Clip(take('ending', 'THE END CARD'), span(42, 262), fade=4, first=4)                      # before 42 the movie is still black
def c_credits(): return Clip(take('credits', 'THE END CARD'), span(12, 230), fade=4, first=4)


class Looks:
    """SCREEN LOOK over one moment of a take: the whole picture above, a piece of it below at the device's own dots, twice their size; each look wipes over the last"""
    NAMES = ('OFF', 'LCD GRID', 'CRT CURVED', 'CRT FLAT')
    def __init__(s, take_, i, eye, title, hold=32, wipe=13):
        s.S = S = take(take_, title); s.hold, s.wipe = hold, wipe; s.n = 4 * (hold + wipe); w, h, b = S.T['g'][S.T['f'][i]['g']]; WH = S.rect[2:4]; own = SHOOT + '/look'; d = tempfile.mkdtemp(prefix='look-', dir=REEL)
        if FAKE: b = np.asarray(S.game(S.T['f'][i]['g'])); b = ((b[..., 0].astype('<u2') >> 3) << 11 | (b[..., 1].astype('<u2') >> 2) << 5 | b[..., 2].astype('<u2') >> 3).tobytes()
        open(d + '/from.raw', 'wb').write(b); job = ''.join('%d %d %d %d %d %s/from.raw %s/%d.rgb\n' % (k, w, h, *WH, d, d, k) for k in range(4))
        print('  ', subprocess.run(['java', '-Xmx700m', '-Dgles.lib=' + own + '/libgles.so', '-cp', own + '/cls', 'com.jack.koudelka.LookShot'], input=job, text=True, capture_output=True, check=True).stdout.strip(), WH)
        q = 2; cw, ch = LOW[0] // q + 1, LOW[1] // q; x = min(max(0, eye[0] * WH[0] // w - cw // 2), WH[0] - cw); y = min(max(0, eye[1] * WH[1] // h - ch // 2), WH[1] - ch); s.ims = []; lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
        for k in range(4):
            a = np.frombuffer(open('%s/%d.rgb' % (d, k), 'rb').read(), np.uint8).reshape(WH[1], WH[0], 3); near = Image.fromarray(a[y:y + ch, x:x + cw]).resize((cw * q, ch * q), Image.NEAREST).crop((0, 0, *LOW))
            f = lin(a / 255.); f = (f[::2, ::2] + f[1::2, ::2] + f[::2, 1::2] + f[1::2, 1::2]) / 4; far = Image.fromarray((np.where(f <= .0031308, f * 12.92, 1.055 * np.maximum(f, 1e-9) ** (1 / 2.4) - .055) * 255).round().astype(np.uint8))
            im = S.bg.copy(); im.paste(S.pane, (S.tx, S.ty)); X, Y = S.tx + S.pic[0], S.ty + S.pic[1]; im.paste(far, (X, Y)); g = ImageDraw.Draw(im); g.rectangle((X + x // 2 - 1, Y + y // 2 - 1, X + (x + cw) // 2, Y + (y + ch) // 2), outline=GOLD)
            im.paste(near, (LOWX, LOWY)); lb = label([[('SCREEN LOOK', PALE)], [(s.NAMES[k], SKY)]]); im.paste(lb, (X + 10, Y + 10), lb); s.ims.append(im)
        shutil.rmtree(d)
    def frame(s, j):
        k, r = divmod(j, s.hold + s.wipe); a = s.ims[k]
        if r < s.hold: return a
        b = s.ims[(k + 1) % 4]; t = (r - s.hold + 1) / (s.wipe + 1); im = a.copy(); g = ImageDraw.Draw(im); S = s.S
        for x, y, w, h in ((S.tx + S.pic[0], S.ty + S.pic[1], S.pic[2], S.pic[3]), (LOWX, LOWY, *LOW)):
            e = x + round(w * t); im.paste(b.crop((x, y, e, y + h)), (x, y)); g.rectangle((e - 1, y, min(e + 1, x + w - 1), y + h - 1), fill=GOLD)
        return im


def c_look(hold=32, wipe=13): return Looks('items', 0, (141, 92), 'FOUR SCREEN LOOKS', hold, wipe)


# ---------------------------------------------------------------- the montage: a couple of seconds of each, opening on the launcher's night
def opening(): S = take('launch', 'KOUDELKA DUAL ' + VERSION); return Clip(S, span(0, len(S)))
PIECES = [(opening, 0, 44), (c_map, 34, 94), (c_fight, 88, 118, 186, 226), (c_rewind, 92, 146), (lambda: c_look(9, 7), 0, 64), (c_party, 30, 74), (c_items, 82, 130), (c_next, 170, 200, 230, 262), (c_one, 14, 66)]


class Piece:
    """some frames of a clip, on the full canvas"""
    def __init__(p, k): f, *q = PIECES[k]; p.at = span(*q); p.n = len(p.at); p.c = f()
    def frame(p, j):
        im = p.c.frame(p.at[j]); h = im.size[1]
        if h == H: return im
        far = [(-99, -99, 1, 1)]; m = (np.asarray(im) != np.asarray(backdrop(h, far))).any(2); x, y, w, t = p.c.S.holes[0]; m[y:y + t, x:x + w] = True         # the screen, its rim and the title, without the short canvas's own shading
        o = backdrop(H, far); o.paste(im, (0, (H - h) // 2), Image.fromarray(m)); return o


def join():
    """each piece has a palette of its own; here they go one after another into one file"""
    f = ['%s/reel-%d.gif' % (OUT, k) for k in range(len(PIECES))]; out = OUT + '/reel.gif'; subprocess.run(['gifsicle', '--no-warnings', '--loopcount=forever'] + f + ['-o', out], check=True)
    n = sum(len(span(*q[1:])) for q in PIECES); print('reel: %d frames, %.1f s, %.2f MB' % (n, n / 30, os.path.getsize(out) / 1e6)); [os.remove(q) for q in f]


def deliver(to, only=()):
    os.makedirs(to, exist_ok=True)
    for k in only or NAMES: shutil.copyfile('%s/%s.gif' % (OUT, k), '%s/%s.gif' % (to, NAMES[k])); print(NAMES[k])


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); q = sys.argv[1:]
    while q:
        n = q.pop(0)
        if n == 'join': join()
        elif n == 'deliver': deliver(q.pop(0), q); break
        elif n.startswith('reel:'): make('reel-' + n[5:], Piece(int(n[5:])))
        else: make(n, globals()['c_' + n]())
