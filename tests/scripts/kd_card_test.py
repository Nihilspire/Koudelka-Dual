"""The memory card and the disc guard at a game's start (psxlink.c's loadGame, 0.14), in the driver with the real discs.
   KDROOT=~/.cache/koudelka-dual-build python3 -I tests/scripts/kd_card_test.py
cardstatus: 0 loaded, 1 no card yet, 2 not a card (set aside, a new one used), 3 there but can't be read (the start is
refused), 4 not Koudelka's disc (refused before the card is touched; baddisc says whose). Works on copies in a folder
deleted after; the player's cards are only read. The wrong disc is another project's (KD_OTHER_DISC, or the first found
below; only read, skipped when there's none). tests/card has the writes that fail half way.
"""
import glob, os, shutil, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kd import *

OK = []
def check(n, c, x=''): OK.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n, x, flush=True)
T = tempfile.mkdtemp(prefix='kd-card-')
REAL = os.path.join(WORK, 'saves', 'koudelka.1071.mcd')
rd = lambda p: open(p, 'rb').read()
def put(p, b):
    with open(p, 'wb') as f: f.write(b)
def bad(p): return sorted(glob.glob(p + '.bad-*'))
def free(b): return len(b) == 131072 and b[:2] == b'MC' and all(b[128 * i] == 0xA0 for i in range(1, 16))
def start(p, disc=DISC[0], d=None):
    """(the driver, whether the disc loaded, the card's status)"""
    d = d or D(); gid = d.load(disc, p)
    return d, gid, int(d.c('cardstatus'))
def shut(d): d.c('quit'); d.p.wait(20)
def runs(d):
    """The game's own program is in memory and its clock goes on (its root pointer comes a few seconds after power-on)."""
    for _ in range(40):
        d.run(60)
        if d.ptr(0x800AF470) is not None: t = d.u32(0x800A4540); d.run(60); return d.u32(0x800A4540) != t
    return False

p = os.path.join(T, 'none.srm'); d, gid, st = start(p)
check('no card yet: a new one', gid == GAME_IDS[0] and st == 1 and not os.path.exists(p), 'status %d' % st)
d.run(60); shut(d); check('it is written when the game is left, formatted and empty', os.path.exists(p) and free(rd(p)))

p = os.path.join(T, 'real.srm'); shutil.copyfile(REAL, p); d, gid, st = start(p)
d.run(60); shut(d); check('the player\'s card: loaded, and the same bytes after', st == 0 and rd(p) == rd(REAL) and not bad(p), 'status %d' % st)

for name, b in (('half a card', rd(REAL)[:60000]), ('an empty file', b''), ('a card without its header', bytes(2) + rd(REAL)[2:])):
    p = os.path.join(T, 'bad%d.srm' % len(b)); put(p, b); d, gid, st = start(p); k = bad(p)
    check('%s: set aside as it was, a new card used' % name, gid and st == 2 and len(k) == 1 and rd(k[0]) == b and free(rd(p)), 'status %d, %d set aside' % (st, len(k)))
    shut(d)

if os.geteuid():
    p = os.path.join(T, 'locked.srm'); shutil.copyfile(REAL, p); os.chmod(p, 0); d, gid, st = start(p)
    check('a card that can\'t be read: the start is refused', not gid and st == 3, 'status %d' % st)
    os.chmod(p, 0o600); check('and the card is as it was', rd(p) == rd(REAL) and not bad(p))
    d, gid, st = start(p, d=d)
    check('once it can be read the same app starts it', gid == GAME_IDS[0] and st == 0 and runs(d), 'status %d' % st)
    F = os.path.join(T, 'full'); os.mkdir(F); q = os.path.join(F, 'card.srm'); shutil.copyfile(REAL, q); shut(d)
    d, gid, st = start(q); d.run(30); os.chmod(F, 0o555); r = d.c('savecard'); os.chmod(F, 0o755)
    check('a card that can\'t be written: it says so and the old one stays', r == '0' and rd(q) == rd(REAL) and os.listdir(F) == ['card.srm'], r)
    r = d.c('savecard'); check('and it can be written after', r == '1' and rd(q) == rd(REAL) and os.listdir(F) == ['card.srm'], r); shut(d)
p = os.path.join(T, 'folder.srm'); os.mkdir(p); d, gid, st = start(p)
check('a folder where the card should be: refused, and still there', not gid and st == 3 and os.path.isdir(p) and not bad(p), 'status %d' % st); shut(d)

other = os.environ.get('KD_OTHER_DISC') or next((f for w in ('mml-work/disc/*.cue', 'mml-work/disc/*.chd', 'sotn-work/disc/*.cue', 'xeno-work/disc/*.chd')
                                                 for f in sorted(glob.glob(os.path.expanduser('~/' + w)))), None)
if not other: print('skip: no other game\'s disc to try')
else:
    p = os.path.join(T, 'other.srm'); d, gid, st = start(p, other); who = d.c('baddisc')
    check('another game\'s disc: refused, and it says whose', not gid and st == 4 and len(who) == 9 and who not in GAME_IDS, '%s, status %d' % (who, st))
    check('no card is made for it', not os.path.exists(p))
    shutil.copyfile(REAL, p); t = os.stat(p).st_mtime_ns; d, gid, st = start(p, other, d)
    check('nor is one that\'s there touched', not gid and st == 4 and os.stat(p).st_mtime_ns == t and rd(p) == rd(REAL) and not bad(p))
    d, gid, st = start(p, DISC[3], d)
    check('Koudelka starts after it in the same app', gid == GAME_IDS[3] and st == 0 and d.c('baddisc') == '-' and runs(d), gid); shut(d)
p = os.path.join(T, 'junk.bin'); put(p, bytes(range(256)) * 4096); d, gid, st = start(os.path.join(T, 'junk.srm'), p)
check('a file that is no disc: refused, no card made', not gid and not os.path.exists(os.path.join(T, 'junk.srm')), 'status %d, disc %s' % (st, d.c('baddisc'))); shut(d)

shutil.rmtree(T)
print('ALL PASS' if all(OK) else '%d FAILED' % OK.count(False))
sys.exit(0 if all(OK) else 1)
