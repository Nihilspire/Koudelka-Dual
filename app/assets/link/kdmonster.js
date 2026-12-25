// KDMonster: Koudelka's enemy pictures (and party portraits), built on the player's device from Disc 1. No game data in here.
// (Koudelka Dual 0.3: worked out 2026-12-09 from Disc 1 by numbers only; the Werewolf's texture, 0x114, and Koudelka's match the
// first battle's video memory byte for byte. RAM-MAP.md, "Pictures on the disc", has the formats; the menu's kit makes the pictures
// through kdart.js, which calls this.)
//
// read(path) -> Uint8Array (or a Promise of one) of a disc file, path as on the disc ('MONSTER/BIM.AR').
// Optional read.range(path, offset, length) and read.size(path): then BIM.AR (43 MB) is read 4 MB at a time and never held whole.
// Without them BIM.AR is read once and kept per reader; KDMonster.forget(read) lets it go.
//
//   await KDMonster.list(read)            -> [{i, type, kind, variant, boss, motion, off, len, parts, texW, texH, bpp, hash}]  (121 on Disc 1)
//   await KDMonster.picture(read, i, opt) -> {w, h, rgba: Uint32Array, posed}  (rgba as 0xAABBGGRR words, alpha 0 = see-through)
//   await KDMonster.texture(read, i)      -> {w, h, bpp, clut: Uint16Array(256), pix: Uint8Array}  (8bpp: exactly what the game puts in VRAM)
//   await KDMonster.portraits(read, opt)  -> [{name, w, h, rgba}]  heads of Koudelka, Edward, James, rendered from MODEL/CAP_*.SDR
//                                            (0.3's kit only; from 0.4 the kit takes the game's own 2D faces and tarot cards, kdart.js)
//   opt: {maxW (256 / portraits 48), maxH (190 / 64), yaw (25 deg / 20), pitch (12 / 5), ss (2 / 4), frame (0), rest (false), parts,
//        semi ('add' = the game's B+F blending, or 'avg')}
//
// Formats (see NOTES.md): BIM.AR is 332 battle sets; each enemy slot is a 2048-aligned 1164-byte stats record (byte 0 = type - 0x100,
// byte 2 = boss) followed by an SDR model: '0112', u16 parts, u16 1, u32 size, u16 1, u16 texW, u16 texH, u8 1, u8 bpp, u16, u16,
// 256-colour CLUT, texW*texH 8-bit texels, then the parts. Motions: MOTION/GROUPg/nnn/IDLE_nnn.MTN.
(function (root) {
  'use strict';
  const BIM = 'MONSTER/BIM.AR';
  const u16 = (b, p) => b[p] | b[p + 1] << 8, i16 = (b, p) => (b[p] | b[p + 1] << 8) << 16 >> 16;
  const u32 = (b, p) => (b[p] | b[p + 1] << 8 | b[p + 2] << 16 | b[p + 3] << 24) >>> 0, i32 = (b, p) => b[p] | b[p + 1] << 8 | b[p + 2] << 16 | b[p + 3] << 24;
  const cache = new WeakMap();
  function store(read) { let s = cache.get(read); if (!s) { s = {}; cache.set(read, s); } return s; }
  async function whole(read, path) { const s = store(read); if (!s[path]) s[path] = await read(path); return s[path]; }
  async function piece(read, path, off, len) {
    if (typeof read.range === 'function') return await read.range(path, off, len);
    const b = await whole(read, path); return b.subarray(off, off + len);
  }
  async function tryRead(read, path) { try { const b = await read(path); return b && b.length ? b : null; } catch (e) { return null; } }

  // ---- the list: every distinct enemy type, first slot that holds it ----
  function sane(b, q) {   // an SDR header at q
    if (b[q] !== 0x30 || b[q + 1] !== 0x31 || b[q + 2] !== 0x31 || b[q + 3] !== 0x32) return false;
    const n = u16(b, q + 4), w = u16(b, q + 14), h = u16(b, q + 16), bpp = b[q + 19];
    return u16(b, q + 6) === 1 && n > 0 && n < 200 && (w === 64 || w === 128 || w === 256) && (h === 64 || h === 128 || h === 256) && (bpp === 8 || bpp === 4);
  }
  function motionFolder(kind) {   // A kinds 0x00-0x2F, B = A + 0x30, C = A + 0x60 share the A kind's motions; bosses 0x90+ have their own
    if (kind >= 0x90) return kind; return kind % 0x30;
  }
  function groupOf(n) { return n < 20 ? 1 : n < 40 ? 2 : n < 144 ? 3 : 4; }
  function fnv(b, o, n) { let h = 0x811c9dc5; for (let i = o; i < o + n; i++) h = Math.imul(h ^ b[i], 0x01000193); return (h >>> 0).toString(16).padStart(8, '0'); }
  async function list(read) {
    const s = store(read); if (s.list) return s.list;
    const seen = new Map();
    const scan = (b, base) => { for (let q = 0; q + 2048 <= b.length; q += 2048) {
      const m = q + 1164; if (!sane(b, m)) continue;
      const kind = b[q], type = 0x100 + kind; if (seen.has(type)) continue;
      const n = u16(b, m + 4), size = u32(b, m + 8);
      seen.set(type, { type, kind, boss: b[q + 2], rec: base + q, off: base + m, len: 12 + size, parts: n, texW: u16(b, m + 14), texH: u16(b, m + 16), bpp: b[m + 19],
        hash: m + 12 + size <= b.length ? fnv(b, m, 12 + size) : null });
    } };
    if (typeof read.range === 'function' && typeof read.size === 'function') {   // 4 MB at a time; the 43 MB file is never held whole
      const total = await read.size(BIM), CH = 4 << 20;
      for (let base = 0; base < total; base += CH) scan(await read.range(BIM, base, Math.min(CH, total - base)), base);
      for (const e of seen.values()) if (!e.hash) e.hash = fnv(await read.range(BIM, e.off, e.len), 0, e.len);
    } else scan(await whole(read, BIM), 0);   // read once per reader and kept (forget(read) drops it)
    const out = [...seen.values()].sort((a, c) => a.type - c.type);
    for (let i = 0; i < out.length; i++) { const e = out[i]; e.i = i;
      e.variant = e.kind >= 0x90 ? 'boss' : 'ABC'[e.kind / 0x30 | 0];
      const f = motionFolder(e.kind), nn = String(f).padStart(3, '0');
      e.motion = 'MOTION/GROUP' + groupOf(f) + '/' + nn + '/IDLE_' + nn + '.MTN'; }
    // a type with no IDLE of its own (Elaine B, 0x1A1, has no folder on Disc 1) borrows one of a type with the same model
    s.list = out; return out;
  }

  // ---- SDR model ----
  function model(b, o) {
    const n = u16(b, o + 4), size = u32(b, o + 8), w = u16(b, o + 14), h = u16(b, o + 16), bpp = b[o + 19];
    const clut = new Uint16Array(256); for (let i = 0; i < 256; i++) clut[i] = u16(b, o + 24 + 2 * i);
    const ncol = bpp === 8 ? 256 : 16, t0 = o + 24 + 2 * ncol, tlen = bpp === 8 ? w * h : w * h / 2;
    const pix = new Uint8Array(w * h);
    if (bpp === 8) pix.set(b.subarray(t0, t0 + tlen)); else for (let i = 0; i < w * h; i++) pix[i] = i & 1 ? b[t0 + (i >> 1)] >> 4 : b[t0 + (i >> 1)] & 15;
    let p = t0 + tlen; const parts = [];
    for (let k = 0; k < n; k++) {
      const nv = u16(b, p + 2), flags = u16(b, p + 4), nt = u16(b, p + 6), nq = u16(b, p + 8), parent = i16(b, p + 10);
      const t = [i32(b, p + 12), i32(b, p + 16), i32(b, p + 20)];
      let name = ''; for (let c = p + 32; c < p + 64 && b[c]; c++) name += String.fromCharCode(b[c]);
      const v = new Float32Array(nv * 3), vn = new Float32Array(nv * 3); let q = p + 64;
      for (let i = 0; i < nv; i++, q += 16) { v[3 * i] = i16(b, q); v[3 * i + 1] = i16(b, q + 2); v[3 * i + 2] = i16(b, q + 4);
        vn[3 * i] = i16(b, q + 8); vn[3 * i + 1] = i16(b, q + 10); vn[3 * i + 2] = i16(b, q + 12); }
      const faces = [];   // {idx:[..], uv:[..], fl, cmd, rgb:[r,g,b], n:[..]}
      for (let i = 0; i < nt; i++, q += 28) {
        const fl = b[q], lit = fl & 2;
        const uvo = lit ? q + 16 : q + 20, co = lit ? q + 24 : q + 16;
        faces.push({ idx: [u16(b, q + 2), u16(b, q + 4), u16(b, q + 6)], n: [i16(b, q + 8), i16(b, q + 10), i16(b, q + 12)], fl,
          uv: [b[uvo], b[uvo + 1], b[uvo + 2], b[uvo + 3], b[uvo + 4], b[uvo + 5]], rgb: [b[co], b[co + 1], b[co + 2]], cmd: b[co + 3] });
      }
      for (let i = 0; i < nq; i++, q += 32) {
        const fl = b[q], lit = fl & 2;
        const uvo = lit ? q + 20 : q + 24, co = lit ? q + 28 : q + 20;
        faces.push({ idx: [u16(b, q + 4), u16(b, q + 6), u16(b, q + 8), u16(b, q + 10)], n: [i16(b, q + 12), i16(b, q + 14), i16(b, q + 16)], fl,
          uv: [b[uvo], b[uvo + 1], b[uvo + 2], b[uvo + 3], b[uvo + 4], b[uvo + 5], b[uvo + 6], b[uvo + 7]], rgb: [b[co], b[co + 1], b[co + 2]], cmd: b[co + 3] });
      }
      parts.push({ id: u16(b, p), name, flags, parent, t, nullType: u16(b, p + 30), v, vn, faces });
      p = q;
    }
    const end = o + 12 + size;
    const rest = p + 4 <= end && b[p] === 0x30 && b[p + 1] === 0x31 ? motion(b.subarray(p, end)) : null;   // the model's own 2-frame pose
    return { n, w, h, bpp, clut, pix, parts, rest, size };
  }

  // ---- MTN motion: "01", u16 30, u16 bones, u16 frames, u16 ?, frames x {u32, i32 x, y, z} (root, given to part 1),
  //      u32, then frames x bones x {u16 bone, i16 rx, ry, rz (4096 = a turn), u16, u16 time}
  function motion(b) {
    if (!b || b.length < 16 || b[0] !== 0x30 || b[1] !== 0x31) return null;
    const nb = u16(b, 6), fr = u16(b, 8);
    let ks = -1;
    for (const st of [12 + 16 * fr + 4, 12 + 16 * fr]) {
      let ok = st + 12 * nb * fr <= b.length;
      for (let k = 0; ok && k < nb * fr; k++) if (u16(b, st + 12 * k) !== k % nb) ok = false;
      if (ok) { ks = st; break; }
    }
    if (ks < 0) return null;
    const frames = [];
    for (let f = 0; f < fr; f++) {
      const r = 12 + 16 * f, root = [i32(b, r + 4), i32(b, r + 8), i32(b, r + 12)], rot = [];
      for (let k = 0; k < nb; k++) { const q = ks + 12 * (f * nb + k); rot.push([i16(b, q + 2), i16(b, q + 4), i16(b, q + 6)]); }
      frames.push({ root, rot, time: u16(b, ks + 12 * f * nb + 10) });
    }
    return { nb, frames };
  }

  // ---- posing: local = Rz * Ry * Rx (checked against the game's own part matrices in a battle, NOTES.md), child = parent * local ----
  function rotm(a) {
    const k = Math.PI * 2 / 4096, x = a[0] * k, y = a[1] * k, z = a[2] * k;
    const cx = Math.cos(x), sx = Math.sin(x), cy = Math.cos(y), sy = Math.sin(y), cz = Math.cos(z), sz = Math.sin(z);
    // Rz * Ry * Rx
    return [cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx,
            sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx,
            -sy, cy * sx, cy * cx];
  }
  const mul = (A, B) => [A[0] * B[0] + A[1] * B[3] + A[2] * B[6], A[0] * B[1] + A[1] * B[4] + A[2] * B[7], A[0] * B[2] + A[1] * B[5] + A[2] * B[8],
    A[3] * B[0] + A[4] * B[3] + A[5] * B[6], A[3] * B[1] + A[4] * B[4] + A[5] * B[7], A[3] * B[2] + A[4] * B[5] + A[5] * B[8],
    A[6] * B[0] + A[7] * B[3] + A[8] * B[6], A[6] * B[1] + A[7] * B[4] + A[8] * B[7], A[6] * B[2] + A[7] * B[5] + A[8] * B[8]];
  const mv = (A, v) => [A[0] * v[0] + A[1] * v[1] + A[2] * v[2], A[3] * v[0] + A[4] * v[1] + A[5] * v[2], A[6] * v[0] + A[7] * v[1] + A[8] * v[2]];
  function pose(mdl, mot, frame) {
    const fr = mot && mot.frames.length ? mot.frames[Math.min(frame || 0, mot.frames.length - 1)] : null;
    const W = [], T = [];
    for (let i = 0; i < mdl.parts.length; i++) {
      const P = mdl.parts[i], r = fr && i < fr.rot.length ? fr.rot[i] : [0, 0, 0];
      const t = fr && i === 1 ? fr.root : P.t, L = rotm(r);
      if (P.parent < 0 || P.parent >= i) { W[i] = L; T[i] = t.slice(); }
      else { W[i] = mul(W[P.parent], L); const d = mv(W[P.parent], t); T[i] = [d[0] + T[P.parent][0], d[1] + T[P.parent][1], d[2] + T[P.parent][2]]; }
    }
    return { W, T };
  }

  // ---- rendering: orthographic, the model faces -z (towards the party); the camera looks along +z, turned by yaw / pitch ----
  function col15(c) { const r = c & 31, g = c >> 5 & 31, b = c >> 10 & 31; return [r << 3 | r >> 2, g << 3 | g >> 2, b << 3 | b >> 2]; }
  function render(mdl, ps, opt) {
    opt = opt || {};
    const maxW = opt.maxW || 256, maxH = opt.maxH || 190, ss = opt.ss || 2;
    const yaw = (opt.yaw == null ? 25 : opt.yaw) * Math.PI / 180, pitch = (opt.pitch == null ? 12 : opt.pitch) * Math.PI / 180;
    const cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
    // view = Rx(pitch) * Ry(yaw); y down, z away from the camera
    const V = [cy, 0, sy, sp * sy, cp, -sp * cy, -cp * sy, sp, cp * cy];
    const only = opt.parts ? new Set(opt.parts) : null;
    const tris = []; let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    const L = (() => { const l = [-0.45, -0.75, -0.5], m = Math.hypot(...l); return l.map(x => x / m); })();   // from upper left, in front
    for (let i = 0; i < mdl.parts.length; i++) {
      if (only && !only.has(i)) continue;
      const P = mdl.parts[i]; if (!P.faces.length) continue;
      const M = mul(V, ps.W[i]), Tt = mv(V, ps.T[i]), nv = P.v.length / 3, sv = new Float32Array(nv * 3);
      for (let k = 0; k < nv; k++) { const p = mv(M, [P.v[3 * k], P.v[3 * k + 1], P.v[3 * k + 2]]);
        sv[3 * k] = p[0] + Tt[0]; sv[3 * k + 1] = p[1] + Tt[1]; sv[3 * k + 2] = p[2] + Tt[2]; }
      for (const f of P.faces) {
        const ids = f.idx; let bad = false; for (const k of ids) if (k >= nv) bad = true; if (bad) continue;
        const semi = !!(f.cmd & 2), lit = !!(f.fl & 2);
        // flat light from the face's own geometry (two-sided)
        const a = ids[0], bb = ids[1], c = ids[2];
        const ux = sv[3 * bb] - sv[3 * a], uy = sv[3 * bb + 1] - sv[3 * a + 1], uz = sv[3 * bb + 2] - sv[3 * a + 2];
        const wx = sv[3 * c] - sv[3 * a], wy = sv[3 * c + 1] - sv[3 * a + 1], wz = sv[3 * c + 2] - sv[3 * a + 2];
        let nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx; const nm = Math.hypot(nx, ny, nz) || 1;
        const d = Math.abs((nx * L[0] + ny * L[1] + nz * L[2]) / nm);
        const shade = lit ? 0.62 + 0.55 * d : 1;
        const tint = lit ? [shade, shade, shade] : [f.rgb[0] / 128, f.rgb[1] / 128, f.rgb[2] / 128];
        const tri = (A, B, C, ua, ub, uc) => tris.push({ p: [sv[3 * A], sv[3 * A + 1], sv[3 * A + 2], sv[3 * B], sv[3 * B + 1], sv[3 * B + 2], sv[3 * C], sv[3 * C + 1], sv[3 * C + 2]],
          uv: [f.uv[2 * ua], f.uv[2 * ua + 1], f.uv[2 * ub], f.uv[2 * ub + 1], f.uv[2 * uc], f.uv[2 * uc + 1]], tint, semi });
        tri(ids[0], ids[1], ids[2], 0, 1, 2);
        if (ids.length === 4) tri(ids[1], ids[2], ids[3], 1, 2, 3);
      }
    }
    for (const t of tris) for (let k = 0; k < 9; k += 3) { const x = t.p[k], y = t.p[k + 1]; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
    if (!tris.length) return { w: 1, h: 1, rgba: new Uint32Array(1) };
    const sc = Math.min((maxW - 3) / Math.max(1, x1 - x0), (maxH - 3) / Math.max(1, y1 - y0));
    const W = Math.min(maxW, Math.max(1, Math.ceil((x1 - x0) * sc) + 2)), H = Math.min(maxH, Math.max(1, Math.ceil((y1 - y0) * sc) + 2));
    const BW = W * ss, BH = H * ss, s2 = sc * ss;
    const zb = new Float32Array(BW * BH).fill(Infinity), cr = new Float32Array(BW * BH), cg = new Float32Array(BW * BH), cb = new Float32Array(BW * BH), ca = new Float32Array(BW * BH);
    const avg = opt.semi === 'avg';   // default 'add': the Werewolf's packets in RAM use tpage blend mode 1 (B+F)
    const tw = mdl.w, th = mdl.h, pix = mdl.pix, pal = Array.from(mdl.clut, c => c ? col15(c) : null), stp = Array.from(mdl.clut, c => !!(c & 0x8000));
    const pass = semiPass => { for (const t of tris) { if (t.semi !== semiPass) continue;
      const X = [(t.p[0] - x0) * s2 + ss, (t.p[3] - x0) * s2 + ss, (t.p[6] - x0) * s2 + ss], Y = [(t.p[1] - y0) * s2 + ss, (t.p[4] - y0) * s2 + ss, (t.p[7] - y0) * s2 + ss], Z = [t.p[2], t.p[5], t.p[8]];
      const area = (X[1] - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (Y[1] - Y[0]); if (Math.abs(area) < 1e-6) continue;
      const bx0 = Math.max(0, Math.floor(Math.min(...X))), bx1 = Math.min(BW - 1, Math.ceil(Math.max(...X))), by0 = Math.max(0, Math.floor(Math.min(...Y))), by1 = Math.min(BH - 1, Math.ceil(Math.max(...Y)));
      for (let y = by0; y <= by1; y++) for (let x = bx0; x <= bx1; x++) {
        const px = x + 0.5, py = y + 0.5;
        const w0 = ((X[1] - px) * (Y[2] - py) - (X[2] - px) * (Y[1] - py)) / area, w1 = ((X[2] - px) * (Y[0] - py) - (X[0] - px) * (Y[2] - py)) / area, w2 = 1 - w0 - w1;
        if (w0 < -1e-4 || w1 < -1e-4 || w2 < -1e-4) continue;
        const z = w0 * Z[0] + w1 * Z[1] + w2 * Z[2], k = y * BW + x; if (z >= zb[k]) continue;
        let u = Math.floor(w0 * t.uv[0] + w1 * t.uv[2] + w2 * t.uv[4]), v = Math.floor(w0 * t.uv[1] + w1 * t.uv[3] + w2 * t.uv[5]);
        u = Math.min(tw - 1, Math.max(0, u)); v = Math.min(th - 1, Math.max(0, v));
        const ci = pix[v * tw + u], c = pal[ci]; if (!c) continue;   // colour 0: see-through
        const r = Math.min(255, c[0] * t.tint[0]), g = Math.min(255, c[1] * t.tint[1]), bl = Math.min(255, c[2] * t.tint[2]);
        if (semiPass && stp[ci]) {
          if (avg) { cr[k] = cr[k] * 0.5 + r * 0.5; cg[k] = cg[k] * 0.5 + g * 0.5; cb[k] = cb[k] * 0.5 + bl * 0.5; ca[k] = Math.min(1, ca[k] + 0.5 * (1 - ca[k])); }
          else if (ca[k] >= 1) { cr[k] = Math.min(255, cr[k] + r); cg[k] = Math.min(255, cg[k] + g); cb[k] = Math.min(255, cb[k] + bl); }   // B+F, as the game's tpage says
          else {   // B+F over (partly) see-through: keep F's light as alpha, so over black it is exactly F
            const P0 = cr[k] * ca[k] + r, P1 = cg[k] * ca[k] + g, P2 = cb[k] * ca[k] + bl, A = Math.min(1, Math.max(ca[k], P0 / 255, P1 / 255, P2 / 255));
            if (A > 0) { cr[k] = Math.min(255, P0 / A); cg[k] = Math.min(255, P1 / A); cb[k] = Math.min(255, P2 / A); ca[k] = A; }
          }
        }
        else { cr[k] = r; cg[k] = g; cb[k] = bl; ca[k] = 1; zb[k] = z; }
      } } };
    pass(false); pass(true);
    const rgba = new Uint32Array(W * H);
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      let r = 0, g = 0, bl = 0, a = 0;
      for (let dy = 0; dy < ss; dy++) for (let dx = 0; dx < ss; dx++) { const k = (y * ss + dy) * BW + x * ss + dx; const al = ca[k]; r += cr[k] * al; g += cg[k] * al; bl += cb[k] * al; a += al; }
      if (a <= 0) continue; const A = a / (ss * ss);
      rgba[y * W + x] = (Math.round(r / a) | Math.round(g / a) << 8 | Math.round(bl / a) << 16 | Math.round(A * 255) << 24) >>> 0;
    }
    return { w: W, h: H, rgba, scale: sc };
  }

  async function load(read, i) {
    const l = await list(read), e = l[i]; if (!e) throw new Error('no monster ' + i);
    const b = await piece(read, BIM, e.off, e.len), mdl = model(b, 0);
    let mot = null;
    if (e.motion) { let mb = await tryRead(read, e.motion);
      if (!mb) for (const x of l) if (x !== e && x.parts === e.parts && x.texW === e.texW && x.len === e.len && (mb = await tryRead(read, x.motion))) break;   // same model, borrow
      mot = motion(mb); if (mot && mot.nb > mdl.n) mot = null; }
    return { e, mdl, mot };
  }
  async function picture(read, i, opt) {
    opt = opt || {};
    const { e, mdl, mot } = await load(read, i);
    const ps = pose(mdl, opt.rest ? mdl.rest : (mot || mdl.rest), opt.frame || 0);
    const r = render(mdl, ps, opt); r.type = e.type; r.posed = opt.rest ? 'rest' : mot ? 'idle' : 'rest'; return r;
  }
  async function texture(read, i) { const { mdl } = await load(read, i); return { w: mdl.w, h: mdl.h, bpp: mdl.bpp, clut: mdl.clut, pix: mdl.pix }; }

  // ---- the party: no 2D faces were found on Disc 1 (NOTES.md), so their heads are rendered from the battle models ----
  const PARTY = [['Koudelka', 'MODEL/CAP_KO.SDR'], ['Edward', 'MODEL/CAP_ED.SDR'], ['James', 'MODEL/CAP_JA.SDR']];
  async function portraits(read, opt) {
    opt = Object.assign({ maxW: 48, maxH: 64, yaw: 20, pitch: 5, ss: 4 }, opt || {});
    const out = [];
    for (const [name, path] of PARTY) {
      const b = await read(path), mdl = model(b, 0), ps = pose(mdl, mdl.rest, 0);
      const head = headParts(mdl);
      const r = render(mdl, ps, Object.assign({}, opt, { parts: head }));
      r.name = name; r.parts = head.length; out.push(r);
    }
    return out;
  }
  function headParts(mdl) {   // the part named Head, its descendants (Hair) and its parent if that is the Neck
    const isHead = p => /^(head|kao|atama)/i.test(p.name);
    const roots = mdl.parts.map((p, i) => i).filter(i => isHead(mdl.parts[i]));
    const keep = new Set(roots);
    for (let i = 0; i < mdl.parts.length; i++) if (keep.has(mdl.parts[i].parent)) keep.add(i);
    for (const r of roots) { const p = mdl.parts[r].parent; if (p >= 0 && /^neck/i.test(mdl.parts[p].name)) keep.add(p); }
    return [...keep].sort((a, c) => a - c);
  }
  function forget(read) { cache.delete(read); }

  const api = { list, picture, texture, portraits, model, motion, pose, render, load, headParts, forget };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.KDMonster = api;
})(typeof window !== 'undefined' ? window : globalThis);
