/* Plays Koudelka by the rooms' own scripts on their own floors, without the game (0.20; for tests only, nothing of this is in the app).
   Each room's script is a small program for a stack machine, and it alone decides what happens in the room (RAM-MAP "The rooms' scripts").
   This runs the scripts as the game does and answers the routines they call: flags, the bag, messages (closed at once), questions (any
   answer asked for), films (watched), fights (won, or as told), doors. Where the player can walk comes from the floor's triangles.
   What it can say: from here, what can be reached, what can be done there, and what each thing does to the flags and the bag.
   What it can't: anything drawn, how hard a fight is (opt.fight says how it ends), or whether a hint is well put.
   Everything is read from the player's Disc 1 when it runs; nothing of the game's is kept or printed but room, flag and item numbers. */
'use strict';
const fs = require('fs'), path = require('path');
const u16 = (b, p) => b[p] | b[p + 1] << 8, s16 = (b, p) => u16(b, p) << 16 >> 16, s32 = (b, p) => b[p] | b[p + 1] << 8 | b[p + 2] << 16 | b[p + 3] << 24;
const STACK = 16384, VARS = 2048, Halt = Symbol('halt');

/* ---- one room's script with its memory: code, data (the texts), its variables (0 at first, kept while the room is) and stack ----
   Read from the game's code (0x80077C68 the instruction, 0x80077EA8 what it does). u32 stack growing down. 01 stops; 04 jumps, 05 if zero,
   06 if not; 07 drops n and jumps; 08 a game routine (u16 library 999, u8 how many values, the routine's number on top); 09 the script's own
   routine, 0c starts one (s16 locals), 0d returns; 10-13 read 1, 2 or 4 bytes, 18-1b write them; 14-17 push a number; 1c-1f copy one from down
   the stack; 20 an address among the variables, 22 and 23 one in the frame, 24 one in the texts (top bit set) or the variables; 25 drops, 26
   swaps; 30 minus, 31 not, 32 the bits turned; 40 x, 42 rest, 43 +, 44 -, 45 and 46 shifts, 47 and, 48 xor, 49 or; 50 <, 51 <=, 52 ==, 53 != */
class Vm {
  constructor(bytes) {
    this.data = 24 + s32(bytes, 20) + 4; this.vb = bytes.length + 7 & ~3; this.m = new Uint8Array(this.vb + VARS + STACK); this.m.set(bytes);
    this.v = new DataView(this.m.buffer); this.top = (this.m.length & ~3) - 256;
  }
  /* the text at an address: a file's name in a door's or a film's call */
  str(p) { let t = ''; for (; this.m[p] >= 32 && this.m[p] < 127; p++) t += String.fromCharCode(this.m[p]); return t; }
  /* one event: from the first instruction with an empty stack. The memory is the script's, for every game that runs it: vars go in before and come
     out after. host.native(id, values) answers the routines */
  run(vars, host) { this.m.set(vars, this.vb); this.m.fill(0, this.vb + VARS); this.go(host); vars.set(this.m.subarray(this.vb, this.vb + VARS)); }
  go(host) {
    const m = this.m, v = this.v; let ip = 24, sp = this.top, fp = this.top, guard = 0, a, b;
    const push = x => { sp -= 4; v.setInt32(sp, x | 0, true); }, pop = () => { const x = v.getInt32(sp, true); sp += 4; return x; }, goto = () => { ip = 24 + s32(m, ip + 1); };
    for (;;) {
      if (++guard > 200000) throw new Error('a script that does not end');
      const op = m[ip];
      switch (op) {
        case 0x00: case 0x0a: ip++; break;
        case 0x01: return;
        case 0x04: goto(); break;
        case 0x05: if (pop() === 0) goto(); else ip += 5; break;
        case 0x06: if (pop() !== 0) goto(); else ip += 5; break;
        case 0x07: sp += m[ip + 5] * 4; goto(); break;
        case 0x08: {
          if (u16(m, ip + 1) !== 999) throw new Error('library ' + u16(m, ip + 1)); const g = []; for (let i = 0; i < m[ip + 3]; i++) g.push(pop()); ip += 4;
          const r = host.native(g[0], g.slice(1)); if (r === Halt) return; push(r); break; }
        case 0x09: push(m[ip + 5]); push(ip + 6); goto(); break;
        case 0x0c: push(fp); fp = sp; sp += s16(m, ip + 1) * 4; ip += 3; break;
        case 0x0d: a = pop(); sp = fp; fp = pop(); ip = pop(); b = pop(); sp += b * 4; push(a); break;
        case 0x0e: sp += u16(m, ip + 1) * 4; ip += 3; break;
        case 0x10: push(v.getInt8(pop())); ip++; break;
        case 0x11: push(v.getInt16(pop(), true)); ip++; break;
        case 0x12: case 0x13: push(v.getInt32(pop(), true)); ip++; break;
        case 0x14: push(m[ip + 1] << 24 >> 24); ip += 2; break;
        case 0x15: push(s16(m, ip + 1)); ip += 3; break;
        case 0x16: case 0x17: push(s32(m, ip + 1)); ip += 5; break;
        case 0x18: case 0x19: case 0x1a: case 0x1b: b = pop(); a = pop(); if (a < this.vb) throw new Error('writes over its own texts'); for (let i = 0; i <= op - 0x18; i++) m[a + i] = b >> i * 8; push(b); ip++; break;
        case 0x1c: case 0x1d: case 0x1e: case 0x1f: push(v.getInt32(sp + (op - 0x1c) * 4, true)); ip++; break;
        case 0x20: push(this.vb + s16(m, ip + 1)); ip += 3; break;
        case 0x21: ip += 3; break;
        case 0x22: case 0x23: push(fp + s16(m, ip + 1)); ip += 3; break;
        case 0x24: a = s32(m, ip + 1); push(a < 0 ? this.data + (a & 0x7fffffff) : this.vb + a); ip += 5; break;
        case 0x25: sp += 4; ip++; break;
        case 0x26: b = pop(); a = pop(); push(b); push(a); ip++; break;
        case 0x30: push(-pop()); ip++; break;
        case 0x31: push(pop() === 0); ip++; break;
        case 0x32: push(~pop()); ip++; break;
        case 0x40: b = pop(); push(Math.imul(pop(), b)); ip++; break;
        case 0x42: b = pop(); push(pop() % b); ip++; break;
        case 0x43: push(pop() + pop()); ip++; break;
        case 0x44: b = pop(); push(pop() - b); ip++; break;
        case 0x45: b = pop(); push(pop() << b); ip++; break;
        case 0x46: b = pop(); push(pop() >>> b); ip++; break;
        case 0x47: push(pop() & pop()); ip++; break;
        case 0x48: push(pop() ^ pop()); ip++; break;
        case 0x49: push(pop() | pop()); ip++; break;
        case 0x50: b = pop(); push(pop() < b); ip++; break;
        case 0x51: b = pop(); push(pop() <= b); ip++; break;
        case 0x52: push(pop() === pop()); ip++; break;
        case 0x53: push(pop() !== pop()); ip++; break;
        default: throw new Error('instruction 0x' + op.toString(16));
      }
    }
  }
}

/* ---- a room's floor: where one can walk ----
   Its triangles (kdmap.js floor3: x, y, z of the corners, zone, flags, group) laid on a grid; its parts by what is shut now. A triangle is shut
   by bit 15 of its flags, or as routine 140 last left its group. Where triangles lie on one another the topmost decides (y grows downward).
   Ledges, ropes and stairs (zones 64-95, 146, 154-159) and raised steps (flag 0x80) join what they touch whatever the height. */
const STEP = 80, RISE = 700, REACH = 4, LEDGE = z => z >= 64 && z <= 95 || z === 146 || z >= 154 && z <= 159;
class Floor {
  constructor(tris) {
    this.t = tris; this.cells = new Map(); this.known = new Map(); let x0 = 1e9, z0 = 1e9, x1 = -1e9;
    for (const t of tris) for (let k = 0; k < 9; k += 3) { x0 = Math.min(x0, t[k]); x1 = Math.max(x1, t[k]); z0 = Math.min(z0, t[k + 2]); }
    this.x0 = x0; this.z0 = z0; this.w = Math.ceil((x1 - x0) / STEP) + 1;
    tris.forEach(([ax, ay, az, bx, by, bz, cx, cy, cz], i) => {
      const d = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz), g = (v, o, f) => f((v - o) / STEP); if (!d) return;
      for (let gz = g(Math.min(az, bz, cz), z0, Math.floor); gz <= g(Math.max(az, bz, cz), z0, Math.ceil); gz++) for (let gx = g(Math.min(ax, bx, cx), x0, Math.floor); gx <= g(Math.max(ax, bx, cx), x0, Math.ceil); gx++) {
        const px = x0 + gx * STEP, pz = z0 + gz * STEP, u = ((bz - cz) * (px - cx) + (cx - bx) * (pz - cz)) / d, v = ((cz - az) * (px - cx) + (ax - cx) * (pz - cz)) / d, w = 1 - u - v;
        if (u < -.02 || v < -.02 || w < -.02) continue; const k = gz * this.w + gx; if (!this.cells.has(k)) this.cells.set(k, []); this.cells.get(k).push([u * ay + v * by + w * cy, i]); }
    });
  }
  place(k, y) { return [this.x0 + k % this.w * STEP, y, this.z0 + Math.floor(k / this.w) * STEP]; }
  /* shut: {group: true or false}, hot: zones nobody can walk through without setting them off -> the floor's parts: zones[part] the zones one can
     step on there */
  parts(shut, hot) {
    const key = JSON.stringify([shut, hot]); if (!this.known.has(key)) this.known.set(key, new Parts(this, shut, hot)); return this.known.get(key);
  }
}
/* the whole story works out some 320 floors with two million cells: cells with the same zones share one set (0.23; with one each a thread took a quarter more memory) */
const SETS = new Map(), zoneSet = z => { const k = z.join(); if (!SETS.has(k)) SETS.set(k, new Set(z)); return SETS.get(k); };
class Parts {
  constructor(F, shut, hot) {
    const T = F.t, off = this.off = T.map(t => t[11] && shut[t[11]] !== undefined ? shut[t[11]] : !!(t[10] & 0x8000)); this.F = F; this.nodes = new Map(); this.zones = []; this.memo = new Map();
    for (const [k, l0] of F.cells) {
      const l = l0.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]), out = [];
      for (let i = 0, j; i < l.length; i = j) { j = i; while (j < l.length && l[j][0] - l[i][0] < 120) j++; if (off[l[i][1]] || hot.length && l.slice(i, j).some(([, t]) => !off[t] && hot.includes(T[t][9]))) continue;
        const z = []; for (let n = i; n < j; n++) { const c = T[l[n][1]][9]; if (!off[l[n][1]] && c && !z.includes(c)) z.push(c); } out.push({y: l[i][0], z: zoneSet(z), step: !!(T[l[i][1]][10] & 0x80) || z.some(LEDGE)}); }
      if (out.length) this.nodes.set(k, out);
    }
    for (const [k, l] of this.nodes) for (const q of l) { if (q.p !== undefined) continue;
      const p = q.p = this.zones.length, zones = new Set(), work = [[k, q]]; this.zones.push(zones);
      const join = (k2, a, b) => { if (b.p === undefined) { b.p = p; work.push([k2, b]); } };
      while (work.length) { const [c, a] = work.pop(), gx = c % F.w; a.z.forEach(z => zones.add(z));
        for (const d of [-1, 1, -F.w, F.w]) if (!(d === -1 && gx === 0 || d === 1 && gx === F.w - 1)) for (const b of this.nodes.get(c + d) || []) if (Math.abs(b.y - a.y) < RISE || a.step || b.step) join(c + d, a, b);
        for (const b of this.nodes.get(c)) if (a.step || b.step) join(c, a, b); } }
  }
  kept(key, make) { if (!this.memo.has(key)) this.memo.set(key, make()); return this.memo.get(key); }
  /* the part at a place */
  at(x, y, z) {
    return this.kept('at' + [x, y, z], () => { let best = null, bd = 1e18; for (const [k, l] of this.nodes) for (const q of l) { const p = this.F.place(k, q.y), d = (p[0] - x) ** 2 + (p[2] - z) ** 2 + ((q.y - y) / 2) ** 2; if (d < bd) { bd = d; best = q; } } return best ? best.p : 0; });
  }
  /* a zone one can step onto but not walk through (outs): the spot on it that touches this part, or null */
  edge(part, zone) {
    return this.kept('edge' + part + '/' + zone, () => { const F = this.F, w = F.w, mine = (k, y) => (this.nodes.get(k) || []).some(q => q.p === part && (Math.abs(q.y - y) < RISE || q.step));
      for (const [k, l] of F.cells) for (const [y, i] of l) if (F.t[i][9] === zone && !this.off[i] && [-1, 1, -w, w, -w - 1, -w + 1, w - 1, w + 1].some(d => Math.abs((k + d) % w - k % w) < 2 && mine(k + d, y))) return F.place(k, y);
      return null; });
  }
  /* the zones one can press at from a part (within four cells of where one can stand; not those of a group that's shut), each with where to stand */
  near(part) {
    return this.kept('near' + part, () => {
      const own = new Map(), out = new Map(), F = this.F; for (const [k, l] of this.nodes) for (const q of l) if (q.p === part) own.set(k, q);
      for (const [k, l] of F.cells) { const zs = l.filter(e => !(F.t[e[1]][11] && this.off[e[1]])).map(e => F.t[e[1]][9]).filter(z => z && !out.has(z)); if (!zs.length) continue;
        const gx = k % F.w; let hit = null;
        for (let r = 0; r <= REACH && !hit; r++) for (let dz = -r; dz <= r && !hit; dz++) for (let dx = -r; dx <= r && !hit; dx++) { if (Math.max(Math.abs(dx), Math.abs(dz)) !== r || gx + dx < 0 || gx + dx >= F.w) continue; const n = k + dz * F.w + dx, q = own.get(n); if (q) hit = F.place(n, q.y); }
        if (hit) zs.forEach(z => out.set(z, hit)); }
      return out; });
  }
  /* the middle of a zone in a part */
  stand(part, zone) {
    return this.kept('st' + part + '/' + zone, () => { const own = []; for (const [k, l] of this.nodes) for (const q of l) if (q.p === part && q.z.has(zone)) own.push(this.F.place(k, q.y));
      const mx = own.reduce((s, p) => s + p[0], 0) / own.length, mz = own.reduce((s, p) => s + p[2], 0) / own.length, far = p => (p[0] - mx) ** 2 + (p[2] - mz) ** 2; return own.sort((a, b) => far(a) - far(b))[0]; });
  }
}

/* ---- the game: what a save keeps, and the room the player is in ----
   Events a script gets: 3 near a zone, 5 on it, 7 the button at it; 10 the room is being loaded, 11 another part of it, 13 a picture close by is
   shown, 14 moved inside it, 15 it's ready; 30 a message closed, 31 an answer, 32 a clock ran down, 35 an item picked up, 36 a movie over, 37 a scene
   over, 38 a fight over (1 won, 2 got away, 0 lost), 39 the picture has faded. The zones that never reach a script: NOZONE. */
const NOZONE = [0, 64, 80, 146, 154, 255];
class Game {
  /* W: world(); opt.fight(game, room): how a fight there ends */
  constructor(W, opt, o) {
    this.W = W; this.fight = o ? o.fight : opt && opt.fight || (() => 1); this.flags = o ? o.flags.slice() : new Uint8Array(1024); this.bag = o ? o.bag.slice() : []; this.party = o ? o.party : 1; this.over = o ? o.over : null;
    this.room = o ? o.room : 0; this.sec = o ? o.sec : 0; this.was = o ? o.was : undefined; this.pos = o ? o.pos : null; this.face = o ? o.face : 0; this.shut = o ? {...o.shut} : {}; this.zones = o ? o.zones.slice() : []; this.vars = o ? o.vars.slice() : new Uint8Array(VARS);
    this.ev = 0; this.val = 0; this.moved = false; this.plan = null; this.how = null; this.err = null; this.fresh();
  }
  fresh() { this.log = []; this.asked = []; this.took = []; this.lines = []; this.used = {}; this.q = []; this.ch = []; }
  copy() { return new Game(this.W, null, this); }
  /* the room's variables as text, to tell one state from another */
  mem() { let n = VARS; while (n && !this.vars[n - 1]) n--; return Buffer.from(this.vars.buffer, 0, n).toString('latin1'); }
  save() { return {flags: [...this.flags.keys()].filter(f => this.flags[f]), bag: this.bag.slice(), party: this.party, room: this.room, sec: this.sec, pos: this.pos}; }
  load(s) { for (const f of s.flags) this.flags[f] = 1; this.bag = s.bag.slice(); this.party = s.party; this.enter(s.room, s.sec, s.pos); this.log = []; return this; }
  flag(n) { return !!this.flags[n]; }
  has(i) { return this.bag.includes(i); }
  get parts() { return this.W.floor(this.room).parts(this.shut, []); }
  native(id, a) {
    const go = warp => ({k: 'go', room: a[3], sec: a[4], pos: [a[7], a[8], a[9]], warp});
    switch (id) {
      case 1: return this.val; case 2: return this.ev; case 3: return this.room; case 4: return this.sec; case 5: return this.face; case 6: return 1 << this.face;
      case 10: this.zones.push({key: a[0], id: a[1], ev: a[2], sec: a[3], type: a[5]}); return 0;
      case 11: this.zones = this.zones.filter(z => z.key !== a[0]); return 0;
      case 13: this.q.push({k: 'sec', room: a[3], sec: a[4]}); return 0;
      case 14: this.q.push(go(true)); return 0;
      case 15: this.q.push(go(false)); return Halt;
      case 16: case 25: case 76: if (this.was !== undefined) { this.sec = this.was; this.was = undefined; } return 0;
      case 21: this.q.push({k: 'close', room: a[3], sec: a[4]}); return 0;
      case 30: this.q.push({ev: 32, val: a[1]}); return 0;
      case 52: return this.flags[a[0]];
      case 53: if (!this.flags[a[0]]) { this.flags[a[0]] = 1; this.log.push('+' + a[0]); } return 0;
      case 54: if (this.flags[a[0]]) { this.flags[a[0]] = 0; this.log.push('-' + a[0]); } return 0;
      case 60: this.q = this.q.filter(x => x.k !== 'ask'); this.q.push({ev: 30, val: a[2]}); return 0;
      case 63: this.ch.push(a[1]); return 0;
      case 64: this.q.push({k: 'ask', of: this.ch}); this.ch = []; return 0;
      case 85: this.q.push(go(false)); return 0;
      case 91: this.q.push({k: 'fight'}); return 0;
      case 93: this.party = a[0]; return 0;
      case 95: this.q.push({ev: 36, val: a[0], say: 'movie'}); return 0;
      case 97: this.q.push({ev: 37, val: a[0], say: 'scene'}); return 0;
      case 98: if (this.over === null) this.over = a[0]; return 0;
      case 100: this.q.push({ev: 35, val: a[4]}); return 0;
      case 115: this.bag.push(a[0]); this.log.push('get' + a[0]); return 0;
      case 116: { const i = this.bag.indexOf(a[0]); if (i >= 0) { this.bag.splice(i, 1); this.log.push('lose' + a[0]); } return i; }
      case 118: return this.bag.indexOf(a[0]);
      case 130: this.q.push({ev: 39, val: a[0]}); return 0;
      case 140: this.shut[a[0]] = !!a[1]; return 0;
      default: return 0;                            /* sounds, pictures, people: nothing the story hangs on; 50 and 106 are chance */
    }
  }
  one(ev, val) { this.ev = ev; this.val = val | 0; this.W.vm(this.room).run(this.vars, this); }
  /* one event to the room's script, and everything that follows from it by itself */
  send(ev, val) {
    this.one(ev, val);
    for (let n = 0; this.q.length && this.over === null; n++) {
      if (n > 400) throw new Error('room ' + this.room + ' never comes to rest'); const x = this.q.shift();
      if (x.k === 'go' && !(x.warp && x.room === this.room) || x.k === 'sec' && x.room !== this.room) { this.enter(x.room, x.sec, x.pos); return; }
      if (x.k === 'go') { this.was = undefined; this.sec = x.sec; this.pos = x.pos; this.one(14); this.one(15); }
      else if (x.k === 'sec') { this.sec = x.sec; this.one(11); this.one(15); }
      else if (x.k === 'close') { if (this.was === undefined) this.was = this.sec; if (x.room === this.room) this.sec = x.sec; this.one(13); }
      else if (x.k === 'ask') this.answer(x.of);
      else if (x.k === 'fight') { const r = this.fight(this, this.room); this.log.push('fight@' + this.room + (r === 1 ? '' : ':' + r));
        if (r === 1) for (const i of this.W.drops[this.room] || []) if (!this.has(i)) { this.bag.push(i); this.log.push('get' + i); } this.one(38, r); }
      else { if (x.say) this.log.push(x.say + x.val); this.one(x.ev, x.val); }
    }
  }
  /* a question: the answer planned for it, else the first not given yet to the same one (a yes comes first in the scripts). Lines that do the same count
     as one answer; lines: which line of the list was taken, from 0, or -1 when more than one does it */
  answer(list) {
    const of = [...new Set(list)], used = this.used[of.join()] = this.used[of.join()] || [], planned = (this.plan || [])[this.asked.length]; let c = planned; if (c === undefined) c = Math.max(0, of.findIndex((_, i) => !used.includes(i)));
    used.push(c); this.took.push(c); this.asked.push(of.length); this.lines.push(list.filter(v => v === of[c]).length > 1 ? -1 : list.indexOf(of[c])); const n = this.q.length; this.one(31, of[c]); if (this.q.length === n) this.one(30, of[c]);
  }
  /* into a room, through a door */
  enter(id, sec, pos) {
    if (!this.W.rooms[id]) throw new Error('no room ' + id);
    this.moved = true; this.room = id; this.sec = sec; this.was = undefined; this.pos = pos || null; this.shut = {}; this.zones = []; this.q = []; this.ch = []; this.log.push('@' + id);
    this.vars = new Uint8Array(VARS); this.send(10); if (this.room === id && this.over === null) this.send(15);
  }
  /* the game asks the script's list of zones first (0x8007D024: zone, event, section, facing): one that isn't on it goes to the script all the same,
     one listed with type -1 doesn't, nor those in NOZONE */
  mute(z, ev) { const l = this.zones.filter(q => q.id === z && (q.ev === ev || q.ev === -1) && (q.sec === -1 || q.sec === this.sec)); return NOZONE.includes(z) || l.length > 0 && l.every(q => q.type < 0); }
  /* the zones nobody can walk through now without something coming of it, whichever way they face and whatever they answer: stepping on one takes the
     player out of the room, or into another section of it. (Two strips lie across the trap's room. The first turns the camera, and from then on
     the second springs the trap: walked over without that, the way down would seem open) */
  outs() {
    const R = this.W.rooms[this.room], known = this.W.outs, key = [this.room, this.sec, this.mem(), R.any ? Buffer.from(this.flags).toString('latin1') + this.bag : R.flags.map(f => this.flags[f]).join('') + R.items.map(i => +this.has(i)).join(''), listed(this)].join('|');
    if (!known.has(key)) known.set(key, R.zones.filter(z => { const l = this.mute(z, 5) ? [] : faces(this).flatMap(f => this.uses({zone: z, ev: 5}, f)).filter(c => !c.err); return l.length > 0 && l.every(c => c.moved || c.over !== null || c.sec !== this.sec); }));
    return known.get(key);
  }
  /* what the player can set off from where they stand: [{zone, ev}]. hot: outs() */
  spots(hot = []) {
    const out = [], P = this.W.floor(this.room).parts(this.shut, hot), part = this.pos ? P.at(...this.pos) : 0, on = new Set(P.zones[part]), near = P.near(part); hot.forEach(z => { if (P.edge(part, z)) on.add(z); });
    const put = (z, ev) => { if (!this.mute(z, ev) && !out.some(o => o.zone === z && o.ev === ev)) out.push({zone: z, ev}); };
    for (const q of this.zones) if ((q.sec === -1 || q.sec === this.sec) && (q.ev === 5 ? on : near).has(q.id)) put(q.id, q.ev);
    for (const z of this.W.rooms[this.room].zones) { if (on.has(z)) put(z, 5); if (near.has(z)) put(z, 7); }
    for (const z of near.keys()) if (!on.has(z)) put(z, 3);
    return out;
  }
  /* step on it or press the button at it */
  use(z, plan, hot = []) {
    this.plan = plan; this.fresh(); this.moved = false;
    if (this.pos) { const P = this.W.floor(this.room).parts(this.shut, hot), part = P.at(...this.pos), to = z.ev !== 5 ? P.near(part).get(z.zone) : hot.includes(z.zone) ? P.edge(part, z.zone) : P.stand(part, z.zone); if (to) this.pos = to; }
    this.send(3, z.zone); if (z.ev !== 3 && this.over === null && !this.moved) this.send(z.ev, z.zone);
  }
  /* every way it can go: each question answered each way */
  uses(z, face, hot) {
    const out = [], work = [[]];
    while (work.length && out.length < 40) {
      const plan = work.shift(), c = this.copy(); c.face = face; try { c.use(z, plan, hot); } catch (e) { c.err = e.message; } c.how = plan; out.push(c);
      for (let i = plan.length; i < c.asked.length && i < 6; i++) for (let k = 0; k < c.asked[i]; k++) if (k !== c.took[i]) work.push(c.took.slice(0, i).concat(k));
    }
    return out;
  }
}

/* ---- what can be done from here ---- */
const SEEN = 92;
/* what lasts of a log: flags from 92 up (below it they only say a room was seen), things got and lost, films, fights */
const lasting = l => l.filter(x => !(x[0] === '@' || x[0] === '+' && +x.slice(1) < SEEN));
const faces = g => g.W.rooms[g.room].faces ? [0, 1, 2, 3, 4, 5, 6, 7] : [g.face], listed = g => g.zones.map(z => z.key + '.' + z.sec + '.' + z.ev).join();
/* every room the player can walk to now (rooms), every state in them (nodes), and everything there that changes something for good (acts: room, zone, ev,
   last: what it does, after: the game then), nearest first. walls: 'room/zone' of what can't be walked through (outs) */
function explore(g0) {
  const seen = new Set(), rooms = new Set(), acts = [], nodes = [], per = {}, errs = [], walls = new Set();
  const add = g => { const k = [g.room, g.sec, g.pos ? g.W.floor(g.room).parts(g.shut, g.outs()).at(...g.pos) : '-', g.mem(), listed(g)].join('|'); if (seen.has(k)) return; per[g.room] = (per[g.room] || 0) + 1; if (per[g.room] > 40) return; seen.add(k); rooms.add(g.room); nodes.push(g); };
  add(g0.copy());
  for (let i = 0; i < nodes.length; i++) { const g = nodes[i], hot = g.outs(); hot.forEach(z => walls.add(g.room + '/' + z));
    for (const z of g.spots(hot)) for (const face of faces(g)) for (const c of g.uses(z, face, hot)) {
      if (c.err) { errs.push(g.room + '/' + z.zone + ': ' + c.err); continue; }
      const last = lasting(c.log); if (!last.length && c.over === null) { add(c); continue; }
      if (c.over !== null) last.push('OVER' + c.over); if (!acts.some(a => a.room === g.room && a.zone === z.zone && a.last.join() === last.join())) acts.push({room: g.room, zone: z.zone, ev: z.ev, last, over: c.over !== null, after: c}); } }
  return {rooms, acts, nodes, errs, walls};
}
/* a room's puzzle: the shortest run of things done inside this one room after which want() holds, or null. -> {after, how: [text]} */
function solve(g0, want, max) {
  const all = g => [g.sec, g.mem(), Buffer.from(g.flags).toString('latin1'), g.bag, listed(g)].join('|'), seen = new Set([all(g0)]), work = [{g: g0.copy(), how: []}]; let n = 0;
  while (work.length && n < max) { const {g, how} = work.shift(), hot = g.outs();
    for (const z of g.spots(hot)) for (const face of faces(g)) for (const c of g.uses(z, face, hot)) { n++; if (c.err || c.over !== null) continue;
      const h = how.concat(z.zone + (c.log.length ? '(' + c.log.join(' ') + ')' : '')); if (want(c)) return {after: c, how: h}; if (c.room !== g0.room) continue;
      const k = all(c); if (!seen.has(k)) { seen.add(k); work.push({g: c, how: h}); } } }
  return null;
}

/* ---- to get a flag or an item ({flag} or {item}) by whatever it takes ----
   At once when it can be had now; by a puzzle in its room; or first what that room's script asks for, the lock on the way there, or what lies
   across the way and goes off by itself (a film, a trap, a door that does something as one goes through).
   room: where to look for it (left out: wherever the scripts set or give it). until: the time to give up at.
   -> {after, trail: [{why: 'do', 'first', 'door' or 'walk', what, room, zone, last, before, after}]} or null */
function get(g0, w, room, until, depth) {
  const W = g0.W, trail = [], had = (c, q) => q.item ? c.has(q.item) : c.flag(q.flag); let g = g0; depth = depth || 0;
  const took = (a, why, what) => { trail.push({why, what, room: a.room, zone: a.zone, last: a.last, before: g, after: a.after}); g = a.after; };
  for (let n = 0; n < 12; n++) {
    if (had(g, w)) return {after: g, trail}; if (depth > 5 || Date.now() > until) return null;
    const X = explore(g), free = X.acts.filter(a => !a.over), best = free.filter(a => had(a.after, w)).sort((a, b) => (b.room === room) - (a.room === room))[0]; if (best) { took(best, 'do', w); continue; }
    const at = room !== undefined ? [room] : (w.item ? W.gives[w.item] : W.sets[w.flag]) || []; let on = false;
    for (const r of at) for (const q of X.nodes.filter(q => q.room === r).slice(0, 2)) if (!on) { const s = solve(q, c => had(c, w), 20000); if (s) { took({room: r, zone: 0, last: s.how, after: s.after}, 'do', w); on = true; } }
    for (const r of at) {
      if (on) break; const R = W.rooms[r], miss = R.items.filter(i => !g.has(i)).map(item => ({item})).concat(R.flags.filter(f => f >= SEEN && !g.flag(f) && f !== w.flag).map(flag => ({flag})));
      for (const m of miss) { const a = on ? null : free.find(a => had(a.after, m) && !a.last.some(l => l[0] === '-')); if (a) { took(a, 'first', m); on = true; } }
      for (const m of miss) if (!on && m.item && depth < 4 && W.gives[m.item]) { const h = get(g, m, undefined, until, depth + 1); if (h && h.trail.length) { h.trail.forEach(t => trail.push({...t, why: t.why === 'do' ? 'first' : t.why})); g = h.after; on = true; } }
      if (on || X.rooms.has(r)) continue; const locks = new Set();
      for (const id of X.rooms) for (const e of W.M.rooms[id].exits || []) if (e.lock && !e.to.some(t => X.rooms.has(t))) e.lock.open.forEach(l => l.forEach(([f, v]) => { if (v && !g.flag(f)) locks.add(f); }));
      for (const f of locks) { const a = on ? null : free.find(a => a.after.flag(f)); if (a) { took(a, 'door', {flag: f}); on = true; } }
      if (!on) { const l = free.filter(a => a.ev === 5 && X.walls.has(a.room + '/' + a.zone) || a.after.room !== a.room || (W.M.rooms[a.room].exits || []).some(e => e.zone === a.zone)).map(a => ({a, to: explore(a.after).rooms})), q = l.find(x => x.to.has(r)) || l.find(x => [...x.to].some(t => !X.rooms.has(t))); if (q) { took(q.a, 'walk', {}); on = true; } }
    }
    if (!on) return null;
  }
  return null;
}

/* ---- the disc: the kit's map, each room's floor and script, what the scripts read, set and give, and what a story fight leaves ----
   plain values only, so a worker can have them; world() makes the floors of them */
async function read(disc, assets) {
  const RH = require(path.join(assets, 'menu/rahash.js')), KD = require(path.join(assets, 'link/kdart.js')), KM = require(path.join(assets, 'link/kdmap.js'));
  const fd = fs.openSync(disc, 'r'), size = fs.fstatSync(fd).size, rd = async (o, l) => { const b = Buffer.alloc(l), k = fs.readSync(fd, b, 0, l, o); return new Uint8Array(b.buffer, b.byteOffset, k); };
  const d = await KD.iso((await RH.open(rd, size)).sec), M = await KM.build(d), foes = await KM.foes(d, M.rooms), names = Object.keys(d.files).sort(), rooms = {}, drops = {}, sets = {}, gives = {};
  const put = (o, k, id) => { (o[k] = o[k] || []).includes(id) || o[k].push(id); };
  for (const key in M.rooms) {
    const id = +key, R = M.rooms[id], n = names.find(x => x.includes('/' + R.file) && x.endsWith('.MDT')), S = KM.sections(await d.range(n, 0, 76)), [fo, fl] = S[1];
    const b = new Uint8Array(fo + fl); b.set(await d.range(n, fo, fl), fo); const tris = KM.floor3(b, fo), script = (await d.range(n, S[2][0], S[2][1])).slice(), calls = KM.script(script).fns.flatMap(f => f.items).filter(i => i.k === 'b');
    const of = k => [...new Set(calls.filter(i => i.id === k && typeof i.a[0] === 'number').map(i => i.a[0]))];
    rooms[id] = {tris, script, zones: [...new Set(tris.map(t => t[9]))].filter(z => z), flags: of(52), items: of(118), faces: calls.some(i => i.id === 5 || i.id === 6), any: calls.some(i => (i.id === 52 || i.id === 118) && typeof i.a[0] !== 'number')};
    of(53).forEach(f => put(sets, f, id)); of(115).forEach(i => put(gives, i, id)); R.items.forEach(i => { put(sets, i.f, id); put(gives, i.item, id); });
    const left = (foes.rooms[id] || {}).s; if (left) drops[id] = left.map(t => foes.kinds[t]).filter(k => k && k[1] === k[2] && k[1] >= 95).map(k => k[1]);
  }
  fs.closeSync(fd); for (const r in drops) drops[r].forEach(i => put(gives, i, +r));
  return {M, rooms, drops, sets, gives};
}
function world(D) { const floors = {}, vms = {}; return {...D, outs: new Map(), vm: id => vms[id] = vms[id] || new Vm(D.rooms[id].script), floor: id => floors[id] = floors[id] || new Floor(D.rooms[id].tris)}; }

module.exports = {Vm, Floor, Game, explore, solve, get, read, world};
