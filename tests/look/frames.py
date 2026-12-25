#!/usr/bin/env python3
"""For run.sh: frames of the running game into a folder, as the core hands them to the app, plain and with HIGH-RES 3D. frames.py OUT
From the test material's states (title, a movie's frame, both saves, the first battle, the game's menu), each played on for a second. They're the
game's art: run.sh deletes the folder. Nothing without the driver or the states."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
from kd import *
out = sys.argv[1]; st = lambda n: os.path.join(WORK, 'states', n + '.state')
if not os.path.exists(os.path.join(KDROOT, 'work', 'host', 'drive')): print('no driver here (tests/build_drivers.sh): made-up pictures only'); sys.exit(0)
for hi in (0, 1):
    for name, disc in (('title', 0), ('sacnoth', 0), ('newgame', 0), ('menu_open', 0), ('menu_triangle', 0), ('save2', 2), ('save1', 3)):
        if not os.path.exists(st(name)): continue
        d = D(); d.c('var pcsx_rearmed_neon_enhancement_enable %s' % ('enabled' if hi else 'disabled')); d.load(DISC[disc]); d.c('loadstate ' + st(name)); d.run(20 if name == 'sacnoth' else 60)
        d.c('shot %s' % os.path.join(out, '%s%s.ppm' % (name, '-high' if hi else ''))); d.close()
