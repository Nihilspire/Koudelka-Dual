"""Reads RAM-MAP.md's rows back from a save state: the pointer paths beside the fixed addresses RA's notes give,
then a short walk to see the position, facing and step counter move.
Usage: KDROOT=~/.cache/koudelka-dual-build python3 -I tests/scripts/kd_ramcheck.py DISC(1-4) STATE [walk]
States are made by tests/scripts/kd_load_save.py (the user's card) or by hand; they live in ~/koudelka-work/states.
Prints numbers only; item names are read from RAM to check the layout and cut to their length.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kd import *

disc, state = int(sys.argv[1]), sys.argv[2]
walk = len(sys.argv) > 3
d = D()
d.load(DISC[disc - 1])
print('loadstate', d.c('loadstate %s' % state), 'disc', disc)
d.run(2)

def s16(v): return v - 0x10000 if v is not None and v >= 0x8000 else v
def s32(v): return v - 0x100000000 if v is not None and v >= 0x80000000 else v

def modes():
    A = d.ptr(0x800AF470)
    return {'A': hex(A or 0), 'scene': d.u32(A + 0x368) if A else None, 'load': d.u32(A + 0x398) if A else None,
            'movie': hex(d.u32(0x800AC734) or 0), 'menus': d.u8(0x800AE630), 'card': d.u8(0x800B4C58),
            'scripted': d.u32(A + 0x33C) if A else None}

print('modes', modes())
A = d.ptr(0x800AF470); P = d.ptr(A + 0x328); BM = d.ptr(A + 0x32C); G = d.ptr(0x800B4DD0)
print('P %s BM %s G %s (RA-derived G 0x801d92cc %s)' % (hex(P or 0), hex(BM or 0), hex(G or 0), G == 0x801D92CC))
print('party size G+0x1FB', d.u8(G + 0x1FB) if G else '-')

FIXED = {0: 0x801D13C8, 1: 0x801CF9D0, 2: 0x801CDFD8}       # RA's records: Koudelka, Edward, James
for i in range(3):
    c = d.ptr(P + 0xC0 + 4 * i) if P else None
    if not c: print('party %d: (none)' % i); continue
    cid = d.u8(c + 0x404); rec = c + 0x410
    attrs = list(d.read(rec + 0x14, 8)); pts = list(d.read(rec + 0x2C, 8))
    print('party %d: object %s id %s record %s (RA %s, match %s)' % (i, hex(c), cid, hex(rec), hex(FIXED.get(cid, 0)), rec == FIXED.get(cid)))
    print('   HP %s/%s MP %s/%s level %s exp %s attrs %s points %s weapon %s status %s' % (
        d.u16(rec), d.u16(rec + 2), d.u16(rec + 0x10), d.u16(rec + 0x12), d.u8(rec + 0x67), d.u32(c + 0x54C), attrs, pts,
        hex(d.u32(rec + 0x140) or 0), d.u8(c + 0x46D)))
    eq = [d.ptr(c + 0x550 + 4 * k) for k in range(4)]
    print('   equipment', [hex(e) if e else None for e in eq], 'from G+0x224+k*0x94:',
          [((e - (G + 0x224)) / 0x94) if e and G else None for e in eq])
lead = d.ptr(P + 0xC0) if P else None
if lead:
    print('steps: leader+0x218 %s, RA 0x801D11D0 %s; held %s; battles on %s base %s' % (
        s32(d.u32(lead + 0x218)), s16(d.u16(0x801D11D0)), d.u8(lead + 0x10C), s16(d.u16(lead + 0x5CC)), s16(d.u16(lead + 0x5CE))))
    tr = d.ptr(lead + 0x1B8)
    if tr: print('transform %s x %s z %s facing %s' % (hex(tr), s32(d.u32(tr + 0x34)), s32(d.u32(tr + 0x3C)), (d.u16(tr + 0x2E) or 0) & 0xFFF))
if P:
    print('room: P+0x14C %s, RA 0x801FECCC %s (copies %s %s %s); screen 0x801FECE8 %s %s %s, previous %s; P+0x168 %s P+0x54 %s' % (
        d.u32(P + 0x14C), d.u16(0x801FECCC), d.u16(0x801FECFC), d.u16(0x801FEE10), d.u16(0x801FEE34),
        d.u16(0x801FECE8), d.u16(0x801FED18), d.u16(0x801FEE2C), d.u16(0x801FED48), hex(d.u32(P + 0x168) or 0), hex(d.u32(P + 0x54) or 0)))
if G:
    print('time: RA 0x801D9490 %s, G+0x1C4 %s, G+0 %s, frames 0x800A4540 %s -> shown %s s' % (
        d.u32(0x801D9490), d.u32(G + 0x1C4), d.u32(G), d.u32(0x800A4540),
        d.u32(G + 0x1C4) + (d.u32(0x800A4540) // 60 - d.u32(G))))
    print('map held 0x801D94C9', d.u8(0x801D94C9), ' flags 0x801D93F0..', d.read(0x801D93F0, 0x2A).hex())
    for k in range(1, 9):
        s = 0x801D9508 + (k - 1) * 0x94
        name = d.read(s + 6, 24).split(b'\0')[0]
        print('slot %2d type %s qty %s id %s page-rec G+0x224+%d*0x94 = %s (RA slot - 0x18 %s) name %d chars, ascii %s' % (
            k, d.u8(s), d.u8(s + 0x74), hex(d.u8(s + 0x76) or 0), k - 1, hex(G + 0x224 + (k - 1) * 0x94), hex(s - 0x18),
            len(name), all(32 <= ch < 127 for ch in name)))
for i in range(3):
    e = d.ptr(0x800AFA58 + 4 * i)
    if e: print('enemy %d %s type %s HP %s/%s dead %s xp %s boss %s' % (i, hex(e), hex(d.u16(e + 0x404) or 0), d.u16(e + 0x410),
                                                                      d.u16(e + 0x412), d.u8(e + 0x4F0), d.u16(e + 0x546), d.u8(e + 0x948)))
if BM: print('battle: turn BM+0xA0 %s order %s' % (d.u32(BM + 0xA0), d.read(BM + 0x1B4, 28).hex()))

if walk and lead:
    for _ in range(4):                                   # close whatever message is open (after a load: one)
        if modes()['menus'] == 0: break
        d.tap(CROSS, 6, 90)
    print('menus closed:', modes())
    tr = d.ptr(lead + 0x1B8)
    for name, m in (('UP', UP), ('RIGHT', RIGHT), ('DOWN', DOWN), ('LEFT', LEFT)):
        b = (s32(d.u32(tr + 0x34)), s32(d.u32(tr + 0x3C)), (d.u16(tr + 0x2E) or 0) & 0xFFF, s16(d.u16(0x801D11D0)))
        d.c('btn %x' % m); d.run(60); d.c('btn 0'); d.run(10)
        a = (s32(d.u32(tr + 0x34)), s32(d.u32(tr + 0x3C)), (d.u16(tr + 0x2E) or 0) & 0xFFF, s16(d.u16(0x801D11D0)))
        print('hold %-5s x,z,facing,steps %s -> %s  modes %s' % (name, b, a, modes()))
d.close()
