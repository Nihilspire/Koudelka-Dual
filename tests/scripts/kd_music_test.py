"""The launcher's menu music against the game itself (0.14): Disc 1 is started in the desktop driver with a blank card and nothing pressed, the opening movie plays,
and its sound is compared with the file app/assets/menu/kdmusic.js makes from the disc. Numbers only: both sounds go to a folder deleted at the end.
Usage: KDROOT=~/.cache/koudelka-dual-build python3 tests/scripts/kd_music_test.py [disc 1-4]"""
import json, os, shutil, struct, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kd import *
import numpy as np
ROOT = os.environ.get('KDROOT') or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
k = int(sys.argv[1]) if len(sys.argv) > 1 else 1
bad = 0


def t(what, ok, more=''):
    global bad; bad += not ok; print(('PASS ' if ok else 'FAIL ') + what, '' if ok else more, flush=True)


def resample(a, r0, r1):
    """a whole sound brought to another rate (both ends are silent)"""
    m = int(round(len(a) * r1 / r0)); F = np.fft.rfft(a); o = np.zeros(m // 2 + 1, complex); n = min(len(F), len(o)); o[:n] = F[:n]; return np.fft.irfft(o, m) * m / len(a)


tmp = tempfile.mkdtemp(prefix='kdmusic-')
try:
    made = json.loads(subprocess.run(['node', ROOT + '/tests/kit/kdmusic_test.js', tmp + '/m.wav', DISC[k - 1]], check=True, capture_output=True, text=True).stdout)
    b = open(tmp + '/m.wav', 'rb').read(); w = np.frombuffer(b[44:], '<i2').astype(float); print('made: %.1f s, from %.1f s into the movie' % (made['ms'] / 1000, made['from'] / 1000))
    d = D(); print('boot', d.load(DISC[k - 1], os.path.join(d.save, 'card.srm'))); d.c('pcm %s/g.pcm' % tmp); movie = lambda: d.u32(0x800AC734) == 0x00F001E0
    n = 0
    while not movie() and n < 900: d.run(1); n += 1
    start = n
    while n < start + 5760 and (movie() or n < start + 60): d.run(20); n += 20
    end = n; d.run(400); d.c('pcm -'); still = movie(); d.close()
    g = np.fromfile(tmp + '/g.pcm', '<i2').reshape(-1, 2).astype(float).mean(1); print('played: the movie from frame %d to about %d, %.1f s of sound' % (start, end, len(g) / 44100))
    t('the opening plays by itself and the title follows it', 5600 < end - start < 5760 and not still, (start, end, still))
    x = resample(w, 22050, 44100); lo = g[:len(g)]
    # the game's sound without what the file can't hold (over 10 kHz), and where the file lies in it
    F = np.fft.rfft(lo); fr = np.fft.rfftfreq(len(lo), 1 / 44100); F[fr > 9000] = 0; lo = np.fft.irfft(F, len(lo)); X = np.fft.rfft(x); fx = np.fft.rfftfreq(len(x), 1 / 44100); X[fx > 9000] = 0; x = np.fft.irfft(X, len(x))
    m = 1 << 24; C = np.fft.irfft(np.fft.rfft(lo, m) * np.conj(np.fft.rfft(x, m)), m); at = int(C.argmax()); q = lo[at:at + len(x)]; ins = slice(4410, len(x) - 44100)      # without the fades
    r = (x[ins] * q[ins]).sum() / np.sqrt((x[ins] ** 2).sum() * (q[ins] ** 2).sum()); lv = np.sqrt((x[ins] ** 2).sum() / (q[ins] ** 2).sum())
    t('it is what the game plays (%.4f alike)' % r, r > 0.99, r); t('as loud as the game plays it (%.3f)' % lv, 0.97 < lv < 1.03, lv)
    away = [abs(int(np.fft.irfft(np.fft.rfft(q[i:i + 88200], 1 << 18) * np.conj(np.fft.rfft(x[i:i + 88200], 1 << 18)), 1 << 18).argmax() + (1 << 17)) % (1 << 18) - (1 << 17)) for i in range(4410, len(x) - 132300, 44100 * 8)]
    t('and at the same pace from its first note to its last', max(away) < 90, away)
    before = np.abs(g[max(0, at + 4410 - 44100):at + 4000]).max(); after = np.abs(g[at + len(x) + 4410:]); t('the second before it is silent: nothing of the companies\' cards is in it', before < 40, before); t('and nothing follows it: the title is silent', len(after) > 44100 and after.max() < 40, (len(after), after.max() if len(after) else 0))
finally: shutil.rmtree(tmp, True)
print('%d FAILED' % bad if bad else 'ALL PASS'); sys.exit(1 if bad else 0)
