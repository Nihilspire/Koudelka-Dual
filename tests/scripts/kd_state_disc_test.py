"""A state from Disc 3 or 4 loaded into a game that booted another disc (0.14), in the driver with the player's two states.
   KDROOT=~/.cache/koudelka-dual-build python3 -I tests/scripts/kd_state_disc_test.py
The core changes the disc inside the load when the state's isn't in the drive. The game sees a lid opened in the middle of what
it was reading and waits for its own retry: 430 to 760 frames (7 to 13 seconds) before the leader can take a step. MainActivity's
loadStateFile puts the state's disc in first; this plays both ways, then walks on to the next room.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kd_walk import *

OK = []
def check(n, c, x=''): OK.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n, x, flush=True)

def back(state, disc, how):
    """(the driver, loaded, frames until the leader takes a step, the disc in the drive) after the state goes into a fresh start of Disc 1;
    how: 'first' its disc put in before it, 'twice' loaded again (a state with no note of its disc), 'once' as 0.13 did"""
    d = Walk(); d.load(DISC[0]); f = os.path.join(WORK, 'states', state)
    for k in (1, 2, 3): d.c('appenddisc %s' % DISC[k])
    if how == 'first': d.c('setdisc %d' % disc)
    ok = d.c('loadstate %s' % f) == '1'; t = 0
    if how == 'twice': ok = d.c('loadstate %s' % f) == '1'
    while not d.free() and t < 1500: d.tap(CROSS, 4, 6); t += 10
    p = d.pos()
    while d.pos() == p and t < 1500: d.hold(LEFT if t // 30 % 2 else RIGHT, 24); d.run(6); t += 30
    return d, ok, t, int(d.c('discs').split()[0])

for state, disc in (('save2.state', 2), ('save1.state', 3)):
    d, ok, t, at = back(state, disc, 'first'); d.close()
    check('Disc %d\'s state with its disc put in first: play goes on at once' % (disc + 1), ok and t <= 100 and at == disc, '%d frames' % t)
    d, ok, t, at = back(state, disc, 'twice'); d.close()
    check('  loaded twice, for a state that has no note of its disc: the same', ok and t <= 100 and at == disc, '%d frames' % t)
    d, ok, t, at = back(state, disc, 'once'); d.close()
    check('  (left to the load it waits, so the app may not)', ok and t > 300 and at == disc, '%d frames' % t)
d = Walk().begin('save2', first=2); d.clear(); r = d.door(81)
check('and the next room loads', r == 81, 'room %s' % r); d.close()
print('ALL PASS' if all(OK) else '%d FAILED' % OK.count(False))
sys.exit(0 if all(OK) else 1)
