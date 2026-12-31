"""Koudelka Dual's driver wrapper (tests/drive.c, built by tests/build_host.sh + tests/build_drivers.sh into work/host).

KDROOT: the build root (default: this checkout; the build copy is ~/.cache/koudelka-dual-build, see tools/build_wsl.sh).
KOUDELKA_WORK: discs, cards and the BIOS (default ~/koudelka-work): disc/disc1.chd..disc4.chd, saves/*.mcd, host/sys.
Pictures are only measured here (mean brightness), never kept or shown: they're the game's art.
"""
import atexit, hashlib, os, shutil, subprocess, tempfile

KDROOT = os.environ.get('KDROOT') or os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
WORK = os.environ.get('KOUDELKA_WORK') or os.path.expanduser('~/koudelka-work')
DISC = [os.path.join(WORK, 'disc', 'disc%d.chd' % i) for i in range(1, 5)]
GAME_IDS = ['SLUS01051', 'SLUS01100', 'SLUS01101', 'SLUS01102']

# libretro joypad bits; PlayStation names: CROSS = B, SQUARE = Y, CIRCLE = A, TRIANGLE = X
B, Y, SEL, START, UP, DOWN, LEFT, RIGHT, A, X, L, R = [1 << i for i in range(12)]
CROSS, SQUARE, CIRCLE, TRIANGLE = B, Y, A, X


class D:
    def __init__(s, sysdir=None, savedir=None):
        s.p = subprocess.Popen(['./' + os.environ.get('KD_DRIVE', 'drive')], cwd=os.path.join(KDROOT, 'work', 'host'), stdin=subprocess.PIPE,
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
        s.tmp = tempfile.mkdtemp(prefix='kd-'); atexit.register(shutil.rmtree, s.tmp, True)                                   # gone when the test ends
        s.sys = sysdir or os.path.join(WORK, 'host', 'sys')
        s.save = savedir or os.path.join(s.tmp, 'save')
        os.makedirs(s.save, exist_ok=True)
        s.c('init %s %s' % (s.sys, s.save))
        # the core options MainActivity.applyCoreOptions sets (without memcard1 = libretro the card file isn't used)
        for k, v in (('bios', 'auto'), ('drc', 'enabled'), ('frameskip_type', 'disabled'), ('neon_enhancement_enable', 'disabled'),
                     ('memcard1', 'libretro'), ('memcard2', 'disabled'), ('show_bios_bootlogo', 'disabled'),
                     ('spu_interpolation', 'simple'), ('analog_combo', 'l3+r3')):
            s.c('var pcsx_rearmed_%s %s' % (k, v))

    def c(s, cmd):
        s.p.stdin.write(cmd + '\n'); s.p.stdin.flush()
        return s.p.stdout.readline().strip()

    def load(s, disc, srm=None, pad=0):
        """Boots a disc; returns the ID the core reports ('' if it didn't load)."""
        r = s.c('load %s %s %d' % (disc, srm or os.path.join(s.save, 'card.srm'), pad)).split()
        return r[1] if len(r) > 1 and r[0] == '1' else ''

    def run(s, n): s.c('run %d' % n)

    def tap(s, mask, hold=4, after=20):
        s.c('btn %x' % mask); s.c('run %d' % hold); s.c('btn 0'); s.c('run %d' % after)

    def read(s, addr, n):
        h = s.c('read %x %d' % (addr, n))
        return bytes.fromhex(h) if h and h != '-1' else b''

    def u32(s, addr):
        b = s.read(addr, 4); return int.from_bytes(b, 'little') if len(b) == 4 else None

    def u16(s, addr):
        b = s.read(addr, 2); return int.from_bytes(b, 'little') if len(b) == 2 else None

    def u8(s, addr):
        b = s.read(addr, 1); return b[0] if b else None

    def ptr(s, addr):
        """[addr] if it lands in 0x80010000-0x801FFFFF (the old page's rule), else None."""
        v = s.u32(addr)
        return v if v is not None and 0x80010000 <= v < 0x80200000 else None

    def frame(s):
        """(width, height, mean brightness 0-255, a short hash) of the frame on screen; the picture is deleted at once."""
        f = os.path.join(s.tmp, 'f.ppm')
        r = s.c('shot %s' % f).split()
        try:
            w, h = int(r[0]), int(r[1])
            with open(f, 'rb') as fh:
                data = fh.read()
            px = data[len(data) - w * h * 3:]
            return w, h, sum(px[::7]) / max(1, len(px[::7])), hashlib.md5(px).hexdigest()[:8]
        except Exception:
            return 0, 0, -1, ''
        finally:
            if os.path.exists(f): os.remove(f)

    def lum(s): return s.frame()[2]

    def close(s):
        try: s.c('quit')
        except Exception: pass
        s.p.kill()
