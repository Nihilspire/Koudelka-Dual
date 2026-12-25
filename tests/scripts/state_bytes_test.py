"""stateBytes (the safety save, from Xenogears Dual 0.20): at the same frame it must give exactly what saveState writes, and
load back to the same picture. Koudelka Dual 0.2: on Disc 1 (a new game's first battle) and Disc 4 (the user's save 1 in
the field), from the states tests/scripts/kd_load_save.py and kd_new.py-style runs keep in ~/koudelka-work/states; a disc
whose state isn't there is skipped. Pictures are compared by hash and never kept.
   KDROOT=~/.cache/koudelka-dual-build python3 -I tests/scripts/state_bytes_test.py"""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kd import *

OK = []
def check(n, c, x=''): OK.append(c); print(('PASS ' if c else 'FAIL ') + n, x, flush=True)
ST = os.path.join(WORK, 'states')
T = tempfile.mkdtemp(prefix='kd-sb-')
for disc, state in [(1, 'newgame.state'), (4, 'save1.state')]:
    if not os.path.exists(os.path.join(ST, state)): print('skip Disc %d (%s not there)' % (disc, state)); continue
    p = lambda n: os.path.join(T, '%d_%s' % (disc, n))
    d = D(); d.load(DISC[disc - 1]); d.c('loadstate %s' % os.path.join(ST, state)); d.run(60)
    # two saves in a row differ in a few bytes themselves (the core bumps a counter on every save), so compare against that
    d.c('save %s' % p('file0.state')); n = d.c('statebytes %s' % p('bytes.state')); d.c('save %s' % p('file.state'))
    size = os.path.getsize(p('file.state'))
    check('Disc %d: stateBytes size' % disc, n.isdigit() and int(n) == size, '%s vs %d' % (n, size))
    f0, sb, f1 = (open(p(x), 'rb').read() for x in ('file0.state', 'bytes.state', 'file.state'))
    noise = {i for i in range(len(f0)) if f0[i] != f1[i]}
    off = {i for i in range(min(len(sb), len(f1))) if sb[i] != f1[i]}
    check('Disc %d: same bytes as saveState (apart from the save counter)' % disc, off <= noise and len(sb) == len(f1),
          'differs at %s; two saves differ at %s' % (sorted(off)[:6], sorted(noise)[:6]))
    d.run(60); on = d.frame()[3]; d.close()
    d = D(); d.load(DISC[disc - 1])
    check('Disc %d: loads back' % disc, d.c('loadstate %s' % p('bytes.state')) == '1')
    d.run(60); b = d.frame()[3]
    t0 = d.u32(0x800A4540); d.run(600); t1 = d.u32(0x800A4540)       # the game's frame counter (RAM-MAP, Time)
    check('Disc %d: the game still runs 600 frames after the load (its frame counter went %s -> %s)' % (disc, t0, t1),
          t0 is not None and t1 is not None and 500 <= t1 - t0 <= 700)
    d.close()
    d = D(); d.load(DISC[disc - 1]); d.c('loadstate %s' % p('file.state')); d.run(60); f = d.frame()[3]; d.close()
    check('Disc %d: stateBytes and saveState load to the same picture 60 frames on' % disc, b == f and b != '', '%s vs %s' % (b, f))
    # 2026-12-09: in the new game's battle a loaded state (either kind) drifts from the run it came from 40-50 frames on, the
    # same way every time; in the field it doesn't. The core's state misses something there; noted, not failed.
    print('  note: Disc %d, 60 frames on, loaded %s the run it was saved from' % (disc, 'matches' if b == on else 'drifts from'))
for f in os.listdir(T): os.remove(os.path.join(T, f))
os.rmdir(T)
print('ALL PASS' if OK and all(OK) else '%d FAILED' % OK.count(False))
