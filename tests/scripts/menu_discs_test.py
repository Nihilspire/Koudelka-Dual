#!/usr/bin/env python3
"""The launcher's wrong-disc guard (0.14, Dual Playbook 05): a file picked under PICK DISCS is looked at before it's chosen (rahash.js, RH.id),
with made-up discs (nothing of any game): the right one goes in, another of Koudelka's four goes to its own empty place, one that's chosen
already, another game, a blank, a .cue and a file that can't be read never replace the disc there, and the page's line says what happened.
  python3 menu_discs_test.py"""
import base64, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from menu_mock import *
from playwright.sync_api import sync_playwright


def iso(name, sectors=64):
    """a made-up PlayStation disc, 2048-byte sectors: an ISO 9660 folder with SYSTEM.CNF and the program NAME"""
    S = 2048; b16 = lambda v: struct.pack('<H', v) + struct.pack('>H', v); b32 = lambda v: struct.pack('<I', v) + struct.pack('>I', v)
    def rec(lba, size, ident, flags):
        r = bytes([0, 0]) + b32(lba) + b32(size) + bytes(7) + bytes([flags, 0, 0]) + b16(1) + bytes([len(ident)]) + ident
        if len(r) % 2: r += b'\0'
        return bytes([len(r)]) + r[1:]
    exe = (b'PS-X EXE' + bytes(20) + struct.pack('<I', 2048)).ljust(S, b'\0') + bytes(i * 37 & 255 for i in range(S)); cnf = ('BOOT = cdrom:\\%s;1\r\nTCB = 4\r\n' % name).encode()
    root = (rec(18, S, b'\0', 2) + rec(18, S, b'\1', 2) + rec(19, len(cnf), b'SYSTEM.CNF;1', 0) + rec(20, len(exe), name.encode() + b';1', 0)).ljust(S, b'\0')
    pvd = bytearray(S); pvd[0:7] = b'\x01CD001\x01'; pvd[80:88] = b32(sectors); pvd[128:132] = b16(S); pvd[156:190] = rec(18, S, b'\0', 2)
    return (bytes(16 * S) + bytes(pvd) + b'\xffCD001\x01'.ljust(S, b'\0') + root + cnf.ljust(S, b'\0') + exe).ljust(sectors * S, b'\0')


def raw(img):
    """the same as a .bin: 2352-byte sectors, mode 2 form 1"""
    o = bytearray()
    for n in range(len(img) // 2048): o += b'\0' + b'\xff' * 10 + b'\0' + bytes([n // 4500, n // 75 % 60, n % 75, 2]) + bytes([0, 0, 8, 0] * 2) + img[n * 2048:n * 2048 + 2048] + bytes(280)
    return bytes(o)


IDS = ('SLUS_010.51', 'SLUS_011.00', 'SLUS_011.01', 'SLUS_011.02')
FILES = {'one.iso': iso(IDS[0]), 'two.bin': raw(iso(IDS[1])), 'three.img': raw(iso(IDS[2])), 'four.iso': iso(IDS[3]), 'other game.iso': iso('SLUS_901.01'), 'blank.iso': bytes(128 * 2048),
         'cut short.bin': iso(IDS[0])[:120001], 'tiny.bin': bytes(3000), 'one.cue': b'FILE "one.bin" BINARY\r\n  TRACK 01 MODE2/2352\r\n', 'one.pbp': b'\0PBP' + bytes(4000), 'gone.iso': b''}
check, errs = Checks(), []


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-gpu'])
        def page(**kw):
            m = Menu(b, state(**kw), 'duo-bottom', errs)
            m.E("""f=>{for(const n in f){const s=atob(f[n]),u=new Uint8Array(s.length);for(let i=0;i<s.length;i++)u[i]=s.charCodeAt(i);if(u.length)__files['/d/'+n]=u}
              __dirs['']=__dirs['/d']={path:'/d',parent:'/',entries:Object.keys(f).map(n=>({name:n,path:'/d/'+n,dir:false,disc:true,size:1e6}))}}""", {n: base64.b64encode(v).decode() for n, v in FILES.items()})
            m.go('s-discs'); return m
        def pick(m, slot, name, wait=350):
            """PICK DISC slot+1, then the file: the calls that count, and the page's first line"""
            m.press('pick%d' % slot); at = m.cur(); m.press('f%d' % list(FILES).index(name), wait); c = [x for x in m.calls() if x[0] == 'setDisc']; return at, c, m.line()
        none = [{} for _ in range(4)]
        m = page(discs=none)
        at, c, w = pick(m, 0, 'one.iso'); check('PICK DISC 1 opens the file list; Disc 1 goes in with no more said', at == 's-files' and c == [['setDisc', 0, '/d/one.iso']] and w.startswith('DISC 1: one.iso') and m.cur() == 's-discs', (at, c, w))
        check('the file is let go again', any(x[0] == 'pickDone' for x in m.calls()), m.calls())
        at, c, w = pick(m, 1, 'three.img'); check('Disc 3 picked for Disc 2: it goes in its own place, and the line says so', c == [['setDisc', 2, '/d/three.img']] and "THAT IS DISC 3, SO IT WENT IN DISC 3'S PLACE. DISC 2 IS STILL TO PICK." in w, (c, w))
        at, c, w = pick(m, 1, 'one.iso'); check('Disc 1 picked for Disc 2: it is chosen already, nothing changes', c == [] and 'THAT IS DISC 1, WHICH IS CHOSEN ALREADY. DISC 2 IS STILL TO PICK.' in w, (c, w))
        at, c, w = pick(m, 0, 'three.img'); check('Disc 3 for Disc 1, both chosen: Disc 1 is as it was', c == [] and 'DISC 1 IS AS IT WAS.' in w and m.E("__S.discs[0].path") == '/d/one.iso', (c, w))
        at, c, w = pick(m, 1, 'two.bin'); check('Disc 2 in its place: a .bin with raw sectors reads too, and the old line goes', c == [['setDisc', 1, '/d/two.bin']] and w.startswith('DISC 1:'), (c, w))
        at, c, w = pick(m, 3, 'four.iso'); check('and Disc 4: all four chosen', c == [['setDisc', 3, '/d/four.iso']] and m.keys() == ['pick0', 'pick1', 'pick2', 'pick3', 'find', 'boot', 'dback'], (c, m.keys()))
        for name, want in (('other game.iso', 'NOT KOUDELKA (USA): THAT DISC IS SLUS90101.'), ('blank.iso', 'NOT CHOSEN: '), ('cut short.bin', 'This file is not a disc image'), ('tiny.bin', 'This file is too small to be a disc.'), ('one.cue', 'Pick the .bin file next to it.'), ('gone.iso', "The file can't be opened.")):
            at, c, w = pick(m, 0, name); check(name + ': never chosen, the line says why, the disc there stays', c == [] and want in w and 'DISC 1 IS AS IT WAS.' in w and m.E("__S.discs[0].path") == '/d/one.iso', (c, w))
        at, c, w = pick(m, 0, 'one.iso'); check('the same disc again: fine, and the line is gone', c == [['setDisc', 0, '/d/one.iso']] and w.startswith('DISC 1:'), (c, w))
        at, c, w = pick(m, 0, 'one.pbp'); check("a kind of file the page can't read goes through (the app looks at it when it starts)", c == [['setDisc', 0, '/d/one.pbp']], (c, w))
        # a read that fails half way
        m.E("const r=App;window.App=new Proxy({},{get:(t,k)=>k==='pickRead'?(p,o,l)=>o>35000?'ERR:made-up read error':r.pickRead(p,o,l):r[k]});0")
        at, c, w = pick(m, 0, 'one.iso'); check('a read that fails: the reason, nothing changed', c == [] and 'made-up read error' in w, (c, w))
        # while it's looking: the rows are off, and only the last pick counts
        m.E("const q=App;window.__hold=1;const old=RH.id;RH.id=async(r,s)=>{while(window.__hold)await new Promise(f=>setTimeout(f,20));return old(r,s)};window.App=new Proxy({},{get:(t,k)=>k==='pickRead'?(p,o,l)=>{var g=__files[p].subarray(o,o+l),s='';for(var i=0;i<g.length;i++)s+=String.fromCharCode(g[i]);return btoa(s)}:q[k]});0")
        m.press('pick2'); m.press('f0', 60); w = m.line(); check('while a disc is being looked at: the line says so, and no other can be picked', 'LOOKING AT one.iso...' in w and all(m.off('pick%d' % i) for i in range(4)) and not m.off('dback'), (w, m.keys()))
        m.E("window.__hold=0"); m.wait(300); check('then its answer', 'THAT IS DISC 1' in m.line() and not m.off('pick0'), m.line())
        bad = m.E("""()=>[...document.querySelectorAll('.screen.on [data-t]')].flatMap(e=>[...e.dataset.t].filter(c=>c!==' '&&!GL[c]))"""); check('every letter of it is in the font', not bad, bad); m.close()
        # with nothing chosen at all: a later disc finds its place, and START GAME waits for the one it boots
        m = page(discs=none); at, c, w = pick(m, 0, 'four.iso'); check('Disc 4 picked first of all: in place 4, Disc 1 still to pick', c == [['setDisc', 3, '/d/four.iso']] and 'DISC 1 IS STILL TO PICK.' in w, (c, w))
        m.key('back'); check('the launcher: START GAME waits for Disc 1', m.cur() == 's-launch' and m.off('start') is True, (m.cur(), m.labels())); m.close(); b.close()
    return check.end(errs)


if __name__ == '__main__': sys.exit(main())
