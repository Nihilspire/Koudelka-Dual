"""tools/sizzle: lays a take (film.py) out as the other Duals' sizzle GIFs are: the game above, the clip's name between in the app's drawn letters,
Link below, a small box in the corner of the game for the setting or buttons shown. Everything at whole dots: the top screen is the Pocket Duo's at
half size (the game's dots 2 x 2, with INTEGER SCALING), Link's page at two dots to one of its own.
Then the GIF: ffmpeg's palette, gifsicle, and the first of STEPS that comes in under the limit."""
import io, os, pickle, re, subprocess, sys, tempfile
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont
KDROOT = os.environ.get('KDROOT') or os.path.expanduser('~/.cache/koudelka-dual-sizzle')
W, EDGE, RIM, BAND = 1000, 20, 8, 58
TOP, LOW = (960, 540), (853, 640)
H = EDGE + TOP[1] + RIM + BAND + RIM + LOW[1] + EDGE
LOWX = (W - LOW[0]) // 2; LOWY = H - EDGE - LOW[1]
GOLD, PALE, SKY, INK = (255, 216, 102), (240, 232, 216), (127, 216, 255), (12, 10, 20)

# ---------------------------------------------------------------- the app's letters (menufont.js)
_src = open(KDROOT + '/app/assets/menu/menufont.js', encoding='utf-8').read(); _src = _src[_src.index('var GLYPH={'):_src.index('var COLORS=')]
GLYPH = {(a or b or c): h for a, b, c, h in re.findall(r"(?:'([^'])'|\"([^\"])\"|\b([A-Za-z])):'([0-9a-f]{16})'", _src)}
assert len(GLYPH) >= 80, len(GLYPH)


def width(s, k): return (len(s) * 6 - 1) * k


def words(s, k=4, col=GOLD, drop=None):
    """a line in the app's letters, k dots to one of theirs: shaded down the letter, a dark drop right and down"""
    drop = k if drop is None else drop; a = np.zeros((8 * k + drop, len(s) * 6 * k + drop, 4), np.uint8)
    for deep in (1, 0):
        for i, ch in enumerate(s):
            g = GLYPH.get(ch)
            if not g: continue
            for r in range(8):
                row = int(g[r * 2:r * 2 + 2], 16); v = 1 - r * 14 / 255
                for x in range(5):
                    if row >> (4 - x) & 1: a[r * k + deep * drop:(r + 1) * k + deep * drop, (i * 6 + x) * k + deep * drop:(i * 6 + x + 1) * k + deep * drop] = (*INK, 255) if deep else (*(int(c * v) for c in col), 255)
    return Image.fromarray(a, 'RGBA')


def label(rows, k=2, pad=(7, 6)):
    """the small box in the game's corner: rows of (text, colour) runs"""
    lines = [[(words(t, k, c), width(t, k) + k * 6) for t, c in r] for r in rows]; w = max(sum(x[1] for x in r) for r in lines) - k * 5 + 2 * pad[0]; h = len(rows) * 11 * k - 2 * k + 2 * pad[1]
    im = Image.new('RGBA', (w, h), (18, 15, 9, 225)); d = ImageDraw.Draw(im); d.rectangle((0, 0, w - 1, h - 1), outline=(150, 122, 73, 255)); d.rectangle((1, 1, w - 2, h - 2), outline=(20, 16, 10, 255))
    for i, r in enumerate(lines):
        x = pad[0]
        for t, adv in r: im.alpha_composite(t, (x, pad[1] + i * 11 * k)); x += adv
    return im


# ---------------------------------------------------------------- the screens' surroundings
def backdrop(h=H, holes=None):
    """the app's own night blue, dark towards the foot, with a near-black rim round each screen"""
    top, foot = np.array((30, 30, 62.)), np.array((6, 6, 12.)); y = np.linspace(0, 1, h)[:, None]; a = np.repeat((top * (1 - y) ** 1.2 + foot * (1 - (1 - y) ** 1.2))[:, None], W, 1)
    im = Image.fromarray(a.round().astype(np.uint8), 'RGB'); d = ImageDraw.Draw(im)
    for x, y, w, hh in holes or [(EDGE, EDGE, *TOP), (LOWX, LOWY, *LOW)]:
        d.rounded_rectangle((x - RIM, y - RIM, x + w + RIM - 1, y + hh + RIM - 1), 12, fill=(5, 5, 8), outline=(46, 44, 66))
        d.rectangle((x, y, x + w - 1, y + hh - 1), fill=(0, 0, 0))
    return im


def border(rect, over=4):
    """BezelView.onDraw's window frame and its backdrop, for a pane and picture of the device's own size: [x, y, w, h, pane w, pane h, b]"""
    x, y, w, h, pw, ph, b = rect; n = 192; u = 6.4
    def ring(size, out, inn, r):
        s = 4; m = Image.new('L', (size * s, size * s), 0); d = ImageDraw.Draw(m); d.rounded_rectangle((out * s, out * s, (size - out) * s - 1, (size - out) * s - 1), r * s, fill=255); ri = max(0, r - (inn - out)); d.rounded_rectangle((inn * s, inn * s, (size - inn) * s - 1, (size - inn) * s - 1), ri * s, fill=0)
        return np.asarray(m.resize((size, size), Image.BOX), float) / 255
    dark = ring(n, 0, 6 * u, 3 * u); gold = ring(n, u, 5 * u, 2.5 * u); yy, xx = np.mgrid[0:n, 0:n] + .5; t = (xx + yy) / (2 * n)
    c = [np.array(v, float) for v in ((0xEC, 0xD3, 0x94), (0xC9, 0xA8, 0x60), (0x7A, 0x62, 0x38))]; g = np.where(t[..., None] < .5, c[0] + (c[1] - c[0]) * t[..., None] * 2, c[1] + (c[2] - c[1]) * (t[..., None] * 2 - 1))
    a = gold + dark * (1 - gold); rgb = (g * gold[..., None] + np.array((0x2A, 0x1D, 8.)) * (dark * (1 - gold))[..., None]) / np.maximum(a, 1e-6)[..., None]
    fr = Image.fromarray(np.dstack([rgb, a * 255]).round().astype(np.uint8), 'RGBA')
    yy, xx = np.mgrid[0:ph, 0:pw] + .5; d = np.clip(np.hypot(xx - pw * .5, yy - ph * .3) / (max(pw, ph) * .8), 0, 1)[..., None]; k = [np.array(v, float) for v in ((0x1A, 0x1A, 0x3A), (0x0B, 0x0B, 0x1C), (5, 5, 9))]
    im = Image.fromarray(np.where(d < .55, k[0] + (k[1] - k[0]) * d / .55, k[1] + (k[2] - k[1]) * (d - .55) / .45).round().astype(np.uint8), 'RGB').convert('RGBA')
    o = max(1, b // 5); L, T, R, B = x - b + o, y - b + o, x + w + b - o, y + h + b - o; s = 64
    def part(sl, st, sr, sb, dl, dt, dr, db): im.alpha_composite(fr.crop((sl, st, sr, sb)).resize((dr - dl, db - dt), Image.BILINEAR), (dl, dt))
    im.paste((0, 0, 0, 255), (x, y, x + w, y + h))
    for q in ((0, 0, s, s, L, T, L + b, T + b), (n - s, 0, n, s, R - b, T, R, T + b), (0, n - s, s, n, L, B - b, L + b, B), (n - s, n - s, n, n, R - b, B - b, R, B),
              (s, 0, n - s, s, L + b, T, R - b, T + b), (s, n - s, n - s, n, L + b, B - b, R - b, B), (0, s, s, n - s, L, T + b, L + b, B - b), (n - s, s, n, n - s, R - b, T + b, R, B - b)): part(*q)
    return im.convert('RGB')


@lru_cache(None)
def room(w, h, whole=False):
    """BORDER: BLOODSTAINED ROOM, the default from 0.24 on, by the app's own class (tests/border, of the source these scripts stand in, not KDROOT's): the pane, black where the game goes, and
    the picture's place in it as a take's rect has it. whole: INTEGER SCALING. KD_ROOM: the room off the disc (the kit's border.png); else the studio's kit has it, or the tests' one"""
    home = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); kits = [os.path.expanduser(k) + '/kit/border.png' for k in (os.environ.get('KD_APPDIR') or '~/.cache/kd-app', '~/.cache/kd-app')]
    art = os.environ.get('KD_ROOM') or next((k for k in kits if os.path.exists(k)), None); assert art, ('no picture of the room: app_test.py kit makes one', kits)
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(['bash', home + '/tests/border/run.sh', 'sheet', art, d + '/pane.png', '%dx%d%s' % (w, h, ':whole' if whole else '')], check=True, stdout=subprocess.DEVNULL); a = np.array(Image.open(d + '/pane.png').convert('RGBA'))
    hole = a[..., 3] == 0; ys, xs = np.nonzero(hole.any(1))[0], np.nonzero(hole.any(0))[0]; x, y, pw, ph = int(xs[0]), int(ys[0]), len(xs), len(ys); assert hole[y:y + ph, x:x + pw].all() and hole.sum() == pw * ph, 'the place of the game is one rectangle'
    a[hole] = (0, 0, 0, 255); return Image.fromarray(a[..., :3]), [x, y, pw, ph, w, h, 0]


def even(a, w, h):
    """a picture's dots at w x h, all as large and as sharp as each other where that's no whole number of pixels to a dot (the app's picture as tall as the screen: 4.5, half size 2.25): a pixel on
    the line between two dots has a share of each"""
    def along(n, m): at = np.arange(n + 1) * m / n; i = np.minimum(at[:-1] + 1e-9, m - 1).astype(int); j = np.clip(np.ceil(at[1:] - 1e-9) - 1, 0, m - 1).astype(int); return i, j, np.where(j > i, (at[1:] - j) * n / m, 0).astype(np.float32)
    a = np.asarray(a).astype(np.float32); i, j, by = along(h, a.shape[0]); by = by[:, None, None]; a = a[i] * (1 - by) + a[j] * by; i, j, by = along(w, a.shape[1]); by = by[:, None]; return (a[:, i] * (1 - by) + a[:, j] * by + .5).astype(np.uint8)


def rgb565(w, h, b):
    p = np.frombuffer(b, '<u2').reshape(h, w).astype(np.uint32); r, g, c = p >> 11 & 31, p >> 5 & 63, p & 31
    return np.dstack([r << 3 | r >> 2, g << 2 | g >> 4, c << 3 | c >> 2]).astype(np.uint8)


# ---------------------------------------------------------------- a take, frame by frame
class Set:
    """a take laid out. fake: the game's picture replaced by a made-up one, for looking at the layout"""
    def __init__(s, take, title='', fake=False, h=H, one=False, top=False):
        # one: a one-screen handheld, whole; top: the upper of two screens alone (the launcher)
        s.T = pickle.load(open(take, 'rb')) if isinstance(take, str) else take; s.fake, s.one, s.alone = fake, one, one or top; s.cache = {}; r = s.T['info']['rect']; s.rect = r
        s.k = 1 if one else 2                                                             # device dots to one here, on the top screen
        s.top = (r[4] // s.k, r[5] // s.k); s.tx = (W - s.top[0]) // 2; s.ty = EDGE
        s.holes = [(s.tx, s.ty, *s.top)] + ([] if s.alone else [(LOWX, LOWY, *LOW)]); s.h = EDGE + s.top[1] + RIM + BAND if s.alone else h
        s.bg = backdrop(s.h, s.holes); s.pane = border(r).resize(s.top, Image.BOX) if s.k > 1 else border(r)
        s.pic = (r[0] // s.k, r[1] // s.k, r[2] // s.k, r[3] // s.k)
        if title: s.title(title)
    def title(s, t, k=4):
        while width(t, k) > W - 60: k -= 1
        w = words(t, k); s.bg.paste(w, ((W - width(t, k)) // 2, s.ty + s.top[1] + RIM + (BAND - 7 * k) // 2), w)
    def __len__(s): return len(s.T['f'])
    def game(s, i):
        if i not in s.cache:
            if len(s.cache) > 40: s.cache.clear()
            w, h, b = s.T['g'][i]
            if s.fake: a = np.zeros((h, w, 3), np.uint8); yy, xx = np.mgrid[0:h, 0:w]; a[..., 0] = xx * 90 // w + 20; a[..., 1] = yy * 70 // h + 20; a[..., 2] = 60; a[(xx // 16 + yy // 16 + i // 4) % 2 == 0] += 14
            else: a = rgb565(w, h, b)
            s.cache[i] = Image.fromarray(a)
        return s.cache[i]
    def sheet(s, i): return Image.open(io.BytesIO(s.T['p'][i])).convert('RGBA')
    def frame(s, i, box=None, taps=True, look=None):
        f = s.T['f'][i]; im = s.bg.copy(); x, y = s.tx, s.ty; g = None
        if f['g'] >= 0:
            im.paste(s.pane, (x, y)); g = s.game(f['g']); im.paste(look(g, i) if look else g.resize(s.pic[2:], Image.NEAREST), (x + s.pic[0], y + s.pic[1]))
        if 'menu' in f: m = s.sheet(f['menu']); m = m if m.size == s.top else m.resize(s.top, Image.BOX); im.paste(m, (x, y), m)      # filmed at the device's size and halved: the night scene's dots stay even
        if box: im.paste(box, (x + s.pic[0] + 10, y + s.pic[1] + 10), box)
        if f.get('osd') and f['g'] >= 0: s.osd(im, f['osd'])
        if 'link' in f:
            m = s.sheet(f['link'])
            if s.one: im.paste(m, (x, y), m)
            elif not s.alone: im.paste(m.crop((0, 0, *LOW)), (LOWX, LOWY))
        if taps: s.disc(im, f['taps'])
        return im
    def disc(s, im, taps):
        """where a finger is: a white disc while it's down (three film frames, or as long as it's drawn along), then fading"""
        for page, px, py, age, *size in taps:
            a = .62 if age <= 3 else .62 * (1 - (age - 3) / 10)
            if a <= 0: continue
            r = size[0] if size else 21
            k = 1 if s.one else 4 / 3 if page == 'link' else 1920 / 832 / 2
            if s.one: k = 1.5
            cx, cy = (LOWX, LOWY) if page == 'link' and not s.one else (s.tx, s.ty); cx += px * k; cy += py * k; q = 3; R = int(r * (1 + max(0, age - 3) * .035)); m = Image.new('L', (2 * R * q + 2, 2 * R * q + 2), 0)
            ImageDraw.Draw(m).ellipse((0, 0, 2 * R * q, 2 * R * q), fill=int(255 * a)); m = m.resize((2 * R, 2 * R), Image.BOX); im.paste((255, 255, 255), (round(cx - R), round(cy - R)), m)
    def osd(s, im, text):
        """the app's own line over the game (MainActivity: 14 sp monospace bold, spaced .12, cream on near-black, 24 dp from the top); the font is a stand-in"""
        d = (1920 / 832 if not s.one else 1.5) / s.k; px = 14 * d; op = 8 * d; f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf', round(px)); adv = px * .602 + px * .12
        w = round(len(text) * adv + 4 * op); h = round(px * 1.17 + 2 * op); b = Image.new('RGBA', (w, h), (0x12, 0x0E, 0x14, 0xB0)); q = ImageDraw.Draw(b)
        for i, ch in enumerate(text): q.text((2 * op + i * adv + 1, h / 2 + 1), ch, font=f, fill=(0, 0, 0, 200), anchor='lm'); q.text((2 * op + i * adv, h / 2), ch, font=f, fill=(0xF0, 0xE8, 0xD8, 255), anchor='lm')
        im.paste(b, (s.tx + (s.top[0] - w) // 2, s.ty + round(3 * op)), b)


# ---------------------------------------------------------------- the GIF
# pictures a second (30 keeps every one the game drew), colours, gifsicle's lossy
STEPS = [(30, 255, 0), (30, 255, 20), (30, 200, 30), (30, 160, 40), (15, 255, 20), (15, 200, 30), (15, 160, 40), (15, 128, 60), (15, 96, 80), (15, 64, 120)]
def delays(n, fps):
    """hundredths of a second that keep the real time: 3 3 4 at 30, 7 7 6 at 15"""
    at = [round(i * 100 / fps) for i in range(n + 1)]; return [b - a for a, b in zip(at, at[1:])]


def gif(frames, out, limit=9.9e6, steps=STEPS, say=print):
    """frames: a function giving a fresh iterator of RGB pictures at 30 a second"""
    tmp = out + '.work.gif'; first = next(iter(frames())); w, h = first.size
    for fps, col, lossy in steps:
        every = 30 // fps; pal = out + '.pal.png'
        def feed(args):
            p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-threads', '4', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (w, h), '-r', str(fps), '-i', '-'] + args, stdin=subprocess.PIPE); n = 0
            for i, im in enumerate(frames()):
                if i % every == 0: p.stdin.write(im.tobytes()); n += 1
            p.stdin.close(); assert p.wait() == 0; return n
        feed(['-vf', 'palettegen=stats_mode=full:max_colors=%d:reserve_transparent=1' % (col + 1), pal])
        n = feed(['-i', pal, '-lavfi', 'paletteuse=dither=none:diff_mode=rectangle', '-loop', '0', tmp])
        dl = delays(n, fps); args = ['gifsicle', '-O3', '--no-warnings', '--loopcount=forever'] + (['--lossy=%d' % lossy] if lossy else []) + [tmp]
        for i, d in enumerate(dl): args += ['-d%d' % d, '#%d' % i]
        subprocess.run(args + ['-o', out], check=True); size = os.path.getsize(out); say('   %s: %d frames at %d a second, %d colours, lossy %d: %.2f MB' % (os.path.basename(out), n, fps, col, lossy, size / 1e6), flush=True)
        if size <= limit: break
    for f in (tmp, pal): os.remove(f)
    return {'frames': n, 'fps': fps, 'colours': col, 'lossy': lossy, 'bytes': size}
