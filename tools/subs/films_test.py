"""films_test.py [s1 m17 ...]   asks the game itself: does a film's number play the file of that number, and does the picture clock say where in the file it is? (s a story scene, m a movie;
   without any, all that can be reached: 30 of the 41, in about a minute)
   A state from the film's disc is brought to where a room's script asks for a film, and what it asks for is changed: on Disc 1 the first room after the first fight, where the script asks for
   scene 1 by itself; on Disc 3 the way out of room 83, pointed at the same routine; on Disc 4 the bell tower's door, which asks for movie 17. No state stands on Disc 2, so its eleven can't be
   asked for. The driver's own sound is then looked for in all the files off the discs (WORK/wav, sound.sh), and its place there is held against the clock. Prints numbers only.
   KD_SUBS the work folder, KDROOT the build copy with the driver and its states (tests/build_drivers.sh)"""
import glob, multiprocessing, os, sys, time, wave
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../tests/scripts'))
from kd_walk import Walk
from kd import CROSS, DOWN, TRIANGLE
WORK = os.environ.get('KD_SUBS') or sys.exit('set KD_SUBS to the work folder'); E = 100                                   # loudness, so many a second
SCENE, MOVIE = 0x800B1A48, 0x800B6AE4                                                                                      # the two clocks: pictures from 1 on, 15 a second
TABLE, PLAY_MOVIE, PLAY_SCENE = 0x80016000, 0x80070A2C, 0x80070A44                                                         # the scripts' routines, and two of them (95 and 97)
DISC = {1: 's1 s2 s3 s4 s5 s6 s7 m1 m2 m3', 3: 's8 s10 s14 s16 s17 s18 s19 s21 m10 m11', 4: 's20 m12 m13 m14 m15 m16 m17 m18 m19 m20'}


def loud(x, rate):
    k = (np.arange(len(x)) * (E / rate)).astype(np.int64); n = int(k[-1]) + 1
    return np.log1p(np.sqrt(np.bincount(k, x * x, n) / np.maximum(1, np.bincount(k, None, n))))


def films():
    out = {}
    for f in sorted(glob.glob(WORK + '/wav/SC*.wav')):
        with wave.open(f) as w: out[os.path.basename(f)[:-4]] = loud(np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float64), w.getframerate())
    return out


def like(t, x):
    """where in x the piece t fits best: how alike (up to 1), and the second"""
    n = len(t)
    if len(x) < n: return -1, 0
    t = t - t.mean(); s, q = np.cumsum(np.r_[0, x]), np.cumsum(np.r_[0, x * x]); wide = q[n:] - q[:-n] - (s[n:] - s[:-n]) ** 2 / n
    r = np.correlate(x, t, 'valid') / np.sqrt(np.maximum(wide, 1e-3) * (t @ t) + 1e-9); i = int(r.argmax()); return float(r[i]), i / E


def ask(film, disc):
    """brings the game to where a script asks for a film, changes what it asks for, and waits until that is loaded"""
    scene = film[0] == 's'; to = PLAY_SCENE if scene else PLAY_MOVIE; num = int(film[1:]) + (not scene); back = 4 if scene else 3; n = 0
    if disc == 1:
        w = Walk().begin('new'); w.run(12)
        for k in (TRIANGLE, DOWN, CROSS, CROSS, CROSS, CROSS): w.tap(k, 4, 14)                                             # she has to act once, or the fight can't be won
        w.run(200); assert w.win(frames=3000), 'the first fight goes on'
        w.watch(900, until=lambda g: g['scene'] == 1 and g['load'] == 2, out=None); w.run(120); f = w.floor()
        while n < 1500 and not (w.free() and f.at(w.pos()[0], w.pos()[1], w.tall()) is not None): w.tap(CROSS, 4, 40) if w.sig()['menus'] else w.run(20); n += 20       # two windows come up by themselves
        w.run(60); w.poke(TABLE + 4 * 96, to); w.go(144, frames=2500)
    elif disc == 3:
        w = Walk().begin('save2'); w.clear()
        for r in (14, 15): w.poke(TABLE + 4 * (r - 1), to)                                                                 # the two routines for a door
        w.go(w.rooms[w.room()]['exits'][0]['zone'], frames=3000)
    else: w = Walk().begin('before_dark_end.state', first=3); w.poke(TABLE + 4 * 94, to)
    A = w.A; n = 0
    while w.u32(A + 0x3AC) != back and n < 2000:
        if disc == 4 or disc == 3 and w.free(): w.tap(CROSS, 4, 10)
        else: w.run(4)
        n += 14
    assert w.u32(A + 0x3AC) == back, 'nobody asked for it'; w.poke(A + 0x334, num); n = 0
    while (w.u32(A + 0x368) != back or w.u32(A + 0x398) != 2) and n < 3000: w.run(2); n += 2
    return w, A, num


def one(film):
    T0 = time.time(); scene = film[0] == 's'; name = 'SC%02d%s' % (int(film[1:]), '_0' if scene else ''); disc = next(d for d, l in DISC.items() if film in l.split()); clock = SCENE if scene else MOVIE
    try: w, A, num = ask(film, disc)
    except AssertionError as e: return False, '%-4s not seen: %s' % (film, e)
    f = os.path.join(w.tmp, 'pcm'); w.c('pcm ' + f); sec = min(34, len(F[name]) / E - 2.5); c = []; t = run = 0             # run: for how many frames the clock has been running without a break
    while t < 6000 and run < sec * 60:                              # at first it still has the last film's number, or counts the loading
        v = w.u16(clock); last = c[-1][1] if c else None; c.append((t, v))
        if last is not None and not last <= v <= last + 3: run = 0
        elif v >= 2 and (run or last is not None and v > last): run += 4
        w.run(4); t += 4
    w.c('pcm -'); kept = w.u32(A + 0x334); x = loud(np.frombuffer(open(f, 'rb').read(), '<i2').reshape(-1, 2).astype(np.float64).mean(1), 44100); w.close(); c = [q for q in c if q[0] >= t - run]
    if run < 240: return False, '%-4s number %d: its clock doesn\'t run' % (film, kept)
    a = int(((t - run) / 59.94 + 1) * E); r = sorted(((*like(x[a:a + int((sec - 2) * E)], y), n) for n, y in F.items()), reverse=True); q, at, best = r[0]
    fr, pic = next(p for p in c if p[0] / 59.94 * E >= a); by = (pic - 1) / 15 - (fr / 59.94 - a / E); rate = (c[-1][1] - c[20][1]) / (c[-1][0] - c[20][0]) * 59.94
    return best == name and q > .8 and q - r[1][0] > .03 and abs(at - by) < .12 and abs(rate - 15) < .1 and kept == num, '%-4s on Disc %d, number %2d: sounds like %s, %.3f (next %s, %.3f); second %.2f by the clock, %.2f by the sound; %.2f pictures a second; %.0f s' % (film, disc, kept, best, q, r[1][2], r[1][0], by, at, rate, time.time() - T0)


if __name__ == '__main__':
    F = films(); bad = 0; L = sys.argv[1:] or sorted((f for l in DISC.values() for f in l.split()), key=lambda f: f not in DISC[1].split())
    with multiprocessing.get_context('fork').Pool(min(6, len(L)), maxtasksperchild=4) as p:
        for ok, text in p.imap_unordered(one, L): print(('PASS ' if ok else 'FAIL ') + text, flush=True); bad += not ok
    print('ALL PASS' if not bad else '%d FAILED' % bad); sys.exit(bool(bad))
