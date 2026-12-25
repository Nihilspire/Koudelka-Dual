/* scene.js - the launcher's backdrop for Koudelka Dual (Dual Playbook 05, "Launcher: the pixel-scene backdrop"; from 0.7,
 * 15 Dec 2026).
 *
 * Nemeton Monastery on its headland over the Welsh sea at night, seen from a graveyard across the bay: drawn here in code as
 * PlayStation-era pixel art, nothing taken or traced from the game, no characters.
 * Right of the menu's column, the monastery on its cliff: a square bell tower with battlements, corner pinnacles and a
 * candle in one window, the long nave with its buttresses and lancet windows, the east gable with a cross and a round window,
 * the monks' range running off the edge; near-black with a one-pixel moonlit edge and a few warm windows. Waves break at the
 * cliff's foot. Left of the column, the moon with a two-step halo, a far coast on the horizon and the moon's path on the water;
 * in front, the graveyard on a knoll against the horizon: ringed crosses, headstones, an iron railing with spear tips and a bare,
 * crooked tree.
 * The night is the menu's own (its #1a1a3a to #050509), so the two read as one.
 * What moves, at 10 frames a second: the moon's path glittering, the swell breaking at the cliff's foot, mist drifting along
 * the water and over the graves, two thin clouds crossing the moon, a star twinkling now and then, the candle in the tower,
 * a window going dim and lighting again, now and then a raven crossing. Nothing flashes.
 *
 * PlayStation limits (Dual Playbook 05: keep within the console's limits):
 *   - 224 lines high: a scene pixel is s = round(screen height / 224) device pixels, the width whatever fits the screen,
 *     scaled up with image-rendering: pixelated;
 *   - 15-bit colour: every colour is [r, g, b] in 5 bits, shown as v << 3;
 *   - CLUTs of at most 16 colours, as 4-bit textures have: each layer keeps to its own (CLUT below);
 *   - the GPU's 4x4 dither matrix where two bands of the sky or the sea meet, no smooth gradients;
 *   - see-through only as the GPU blends (per 5-bit channel, clamped): B+F/4 for the moon's halo, B/2+F/2 for the clouds and
 *     the mist; no CSS filters, no canvas alpha: each frame is put together in 15-bit and shown as it is.
 * tests/scripts/menu_scene_test.py holds every pixel to this (after Parasite Eve Dual 0.30's and Vagrant Story Dual 0.31's
 * scene.js and their tests).
 *
 * Laid out round the launcher (as Xenogears Dual's is): while it shows, the menu's column, title and foot line are measured,
 * the monastery goes right of the column (and of the title, where the tower would reach up beside it), the moon and the
 * graveyard left of it. Other pages leave the scene where it was.
 * Made for menu/index.html. It makes its own canvas as the body's first child (position fixed, z-index 0; the menu goes over it
 * at z-index 1) and redraws the still layers only when the size or the launcher's boxes change.
 *   window.sceneSleep()  stop the animation (the app calls it when it hides the menu)
 *   window.sceneWake()   start it again (when the menu shows); it also stops while the page is hidden
 *   window.KScene        enable(on): show or hide it (SYSTEM > MENU BACKDROP); relayout(); tick(t): read the tick, or set it
 *                        and draw that moment; running(); limits(); box(); _plan(), _dump() for the tests. */
(function () {
  'use strict';
  var G = window;

  // ------------------------------------------------------------------------------------------------ palettes (CLUTs)
  var CLUT = {
    sky: [[0, 0, 1], [0, 0, 2], [1, 1, 3], [1, 1, 4], [2, 2, 5], [2, 2, 6], [3, 3, 7], [4, 4, 8]],   // 8 bands, top down
    moon: [[30, 29, 25], [26, 25, 22], [23, 22, 20], [20, 19, 18]],                // disc, limb, seas, deep seas
    far: [[1, 1, 3], [3, 3, 6]],                                                   // the far coast, its moonlit top
    sea: [[3, 3, 7], [2, 2, 6], [1, 1, 5], [1, 1, 4], [0, 0, 3], [0, 0, 2],         // 6 bands, the horizon toward us
          [5, 5, 10], [2, 2, 5],                                                   // the horizon's line, a ripple
          [28, 27, 23], [19, 19, 20], [11, 11, 14],                                // the moon's path: bright, pale, dim
          [24, 25, 28], [15, 16, 20]],                                             // foam, its thin edge
    abbey: [[0, 0, 1], [4, 4, 9], [1, 1, 3],                                       // walls and roofs, moonlit edge; a dark opening
            [31, 25, 12], [27, 18, 8], [16, 10, 6], [25, 15, 9],                   // windows: bright, warm, dim; the round window
            [0, 0, 2], [3, 3, 7], [1, 1, 4]],                                      // the cliff, its moonlit edge, a ledge
    front: [[0, 0, 0], [2, 2, 5],                                                  // ground, iron and the tree; the ground's and the tree's rim
            [1, 1, 2], [2, 2, 4], [10, 10, 14]],                                   // stone: its shaded side, face, moonlit rim
    glow: [[11, 11, 14]],                                                          // B+F/4: the moon's halo
    stars: [[11, 11, 14], [19, 19, 22], [30, 30, 31]],                             // dim, pale, a twinkle
    cloud: [[5, 5, 9], [12, 12, 15]],                                              // B/2+F/2: a cloud; by and over the moon
    mist: [[7, 7, 12]],                                                            // B/2+F/2: the mist
    flicker: [[10, 7, 6], [30, 22, 10], [24, 16, 7]],                              // a window gone dim; the candle, and low
    bird: [[0, 0, 0]]
  };
  // Which colours each layer may show: its CLUT's, other layers' (@layer), and those blended over them [mode, CLUT, entry] up to
  // depth times. The test reads these with limits() and checks every pixel.
  var RULES = {
    sky: { base: ['sky'] },
    halo: { base: ['sky'], blends: [[3, 'glow', 0]], depth: 2 },
    moon: { base: ['moon'] },
    far: { base: ['far'] },
    sea: { base: ['sea'] },
    abbey: { base: ['abbey'] },
    front: { base: ['front'] },
    star: { base: ['stars'] },
    cloud: { base: ['@sky', '@halo', '@moon', '@star'], blends: [[0, 'cloud', 0], [0, 'cloud', 1]], depth: 1 },
    mist: { base: ['@sky', '@far', '@sea', '@abbey', '@front', '@halo', '@star'], blends: [[0, 'mist', 0]], depth: 1 },
    flicker: { base: ['flicker'] },
    bird: { base: ['bird'] }
  };
  var SKY = 1, HALO = 2, MOON = 3, FAR = 4, SEA = 5, ABBEY = 6, FRONT = 7, STAR = 8, CLOUD = 9, MIST = 10, FLICK = 11, BIRD = 12;
  var LAYERS = ['', 'sky', 'halo', 'moon', 'far', 'sea', 'abbey', 'front', 'star', 'cloud', 'mist', 'flicker', 'bird'];
  // what each pixel of the still layers is, for the moonlit edges: a building, the cliff, the ground, iron or wood, stone, the far coast
  var K_BUILD = 1, K_ROCK = 2, K_GROUND = 3, K_IRON = 4, K_STONE = 5, K_FAR = 6, K_TREE = 7;

  // 15-bit colours: r | g << 5 | b << 10; shown through LUT as 8-bit channels v << 3
  function c15(c) { return c[0] | c[1] << 5 | c[2] << 10; }
  var K = {};
  Object.keys(CLUT).forEach(function (n) { K[n] = CLUT[n].map(c15); });
  var LUT = new Uint32Array(32768);
  for (var q = 0; q < 32768; q++) LUT[q] = (0xFF000000 | (q >> 10 & 31) << 19 | (q >> 5 & 31) << 11 | (q & 31) << 3) >>> 0;
  // the GPU's semi-transparency, per 5-bit channel: 0 B/2+F/2, 1 B+F, 2 B-F, 3 B+F/4
  function blend(m, b, f) {
    var r0 = b & 31, g0 = b >> 5 & 31, b0 = b >> 10 & 31, r1 = f & 31, g1 = f >> 5 & 31, b1 = f >> 10 & 31;
    if (m === 0) return (r0 + r1 >> 1) | (g0 + g1 >> 1) << 5 | (b0 + b1 >> 1) << 10;
    if (m === 1) return Math.min(31, r0 + r1) | Math.min(31, g0 + g1) << 5 | Math.min(31, b0 + b1) << 10;
    if (m === 2) return Math.max(0, r0 - r1) | Math.max(0, g0 - g1) << 5 | Math.max(0, b0 - b1) << 10;
    return Math.min(31, r0 + (r1 >> 2)) | Math.min(31, g0 + (g1 >> 2)) << 5 | Math.min(31, b0 + (b1 >> 2)) << 10;
  }
  // the GPU's dither matrix, where two bands meet: over four rows, more of each row takes the next band
  var DM = [-4, 0, -3, 1, 2, -2, 3, -1, -3, 1, -4, 0, 3, -1, 2, -2];
  function dth(x, y) { return (DM[(y & 3) * 4 + (x & 3)] + 4.5) / 8; }
  function band(x, y, edges) {
    for (var k = 0; k < edges.length; k++) {
      if (y < edges[k] - 2) return k;
      if (y < edges[k] + 2) return (y - edges[k] + 2.5) / 4 > dth(x, y) ? k + 1 : k;
    }
    return edges.length;
  }
  var seed = 1;
  function rnd() { seed = (Math.imul(seed, 1103515245) + 12345) & 0x7fffffff; return seed / 0x7fffffff; }
  function hash(x, y) {
    var h = Math.imul(x | 0, 374761393) + Math.imul(y | 0, 668265263) | 0;
    h = Math.imul(h ^ h >>> 13, 1274126177);
    return ((h ^ h >>> 16) >>> 0) / 4294967296;
  }
  function clamp(v, a, b) { return v < a ? a : v > b ? b : v; }

  // a raven, two frames (wings up, wings down)
  var RAVEN = [['##.....##', '..##.##..', '....#....'], ['...###...', '.##...##.', '#.......#']];

  var cv = null, cx = null, W = 0, H = 0, S = 1, P = null, tick = 0, timer = 0, asleep = false, on = true, BX = null, lkey = '';

  // ------------------------------------------------------------------------------------------------ where the menu is
  // In scene pixels: the column c0..c1 (rows cy0..cy1), the title hx0..hx1 down to hy, the line and foot from fy down (fx0..fx1).
  function measure(s) {
    var dpr = G.devicePixelRatio || 1, sc = document.getElementById('s-launch');
    if (!sc || !sc.classList.contains('on')) return null;
    function r(sel) { var e = sc.querySelector(sel); if (!e) return null; var b = e.getBoundingClientRect(); return b.width ? b : null; }
    // the title, line and foot are full-width boxes, so take the bounds of what is drawn in them (the logo, the letters)
    function ink(sel) {
      var e = sc.querySelector(sel); if (!e) return null;
      var l = 1e9, t = 1e9, rr = -1e9, bb = -1e9, all = e.querySelectorAll('*');
      for (var i = 0; i < all.length; i++) {
        if (all[i].children.length) continue;
        var q = (all[i].closest('.crest') || all[i]).getBoundingClientRect(); if (!q.width || !q.height) continue;
        l = Math.min(l, q.left); t = Math.min(t, q.top); rr = Math.max(rr, q.right); bb = Math.max(bb, q.bottom);
      }
      return rr > l ? { left: l, top: t, right: rr, bottom: bb } : null;
    }
    var col = r('.mcol'), hdr = ink('.hdr'), line = r('.line'), foot = ink('.foot');
    if (!col) return null;
    function X(v) { return Math.round(v * dpr / s); }
    var b = { c0: X(col.left), c1: X(col.right), cy0: X(col.top), cy1: X(col.bottom) };
    if (hdr) { b.hx0 = X(hdr.left); b.hx1 = X(hdr.right); b.hy = X(hdr.bottom); } else { b.hx0 = b.c0; b.hx1 = b.c1; b.hy = b.cy0; }
    var ft = line && line.height ? line : foot;
    b.fy = ft ? X(ft.top) : b.cy1;
    if (foot) { b.fx0 = X(foot.left); b.fx1 = X(foot.right); } else { b.fx0 = b.c0; b.fx1 = b.c1; }
    return b;
  }
  // before the launcher has been measured: where its column and title would be (the menu's fit(): 1rem a game pixel of 320 x 240)
  function defBox(s, w, h) {
    var dpr = G.devicePixelRatio || 1, rem = Math.min(G.innerWidth / 320, G.innerHeight / 240), n = Math.floor(rem * dpr + 0.001);
    if (n >= 2) rem = n / dpr;
    var f = rem * dpr / s, mid = w / 2;
    return { c0: Math.round(mid - 66 * f), c1: Math.round(mid + 66 * f), cy0: Math.round(60 * f), cy1: Math.round(h - 34 * f),
             hx0: Math.round(mid - 80 * f), hx1: Math.round(mid + 80 * f), hy: Math.round(52 * f), fy: Math.round(h - 24 * f),
             fx0: Math.round(mid - 90 * f), fx1: Math.round(mid + 90 * f) };
  }

  // ------------------------------------------------------------------------------------------------ where things go
  function plan(b) {
    var kv = H / 224, R = clamp(Math.round(H * 0.045), 6, 12);
    var ys = Math.round(H * 0.56), yc = ys - Math.round(12 * kv), yW = ys + Math.round((H - ys) * 0.3);
    // the monastery: right of the column (and of the title, where the tower would reach up beside it), as large as the room
    // there allows; on a wide screen a little way out from the column
    function fitK(x0) { return clamp((W - 2 - x0) / 104, 0.4, 1.2 * kv); }
    var x0 = b.c1 + 4, k = fitK(x0);
    if (yc - Math.round(56 * k) < b.hy + 2 && x0 < b.hx1 + 3) { x0 = b.hx1 + 3; k = fitK(x0); }
    var free = W - 2 - x0 - Math.round(104 * k);
    if (free > 0) x0 += Math.round(free * 0.25);
    // the moon: left of the column and the title, high up, its path on the open water between the graveyard and the column
    var left = Math.min(b.c0, b.hx0);
    var mx = clamp(Math.round(left * 0.66), R + 3, Math.max(R + 3, left - R - 9)), my = Math.max(R + 3, Math.round(H * 0.2));
    // the graveyard: a knoll at the left edge, its flat top just under the horizon (so what stands on it is against the sky and
    // the pale far water) to its shoulder (sh), falling away to the near bank by xm (the foot line's letters may run over the bank)
    var xm = Math.max(20, Math.round(left * 0.78));
    return { kv: kv, R: R, ys: ys, yc: yc, yW: yW, yM: ys + Math.round(5 * kv), yG: Math.round(H * 0.94), x0: x0, k: k, mx: mx, my: my, xm: xm,
             sh: Math.round(xm * 0.6) };
  }

  // ------------------------------------------------------------------------------------------------ the still layers
  function build(b) {
    var L = plan(b), N = W * H, kv = L.kv, k = L.k, ys = L.ys, yc = L.yc, yW = L.yW, mx = L.mx, my = L.my, R = L.R, x, y, i, j, o;
    var px = new Uint16Array(N), what = new Uint8Array(N), kind = new Uint8Array(N), feet = [], wins = [], candle = [];
    var A = K.abbey, Fr = K.front, Sa = K.sea;
    function U(v) { return Math.max(1, Math.round(v * k)); }
    function put(xx, yy, c, l, kd) { if (xx >= 0 && yy >= 0 && xx < W && yy < H) { var oo = yy * W + xx; px[oo] = c; what[oo] = l; kind[oo] = kd || 0; } }
    function fill(x0, y0, x1, y1, c, l, kd) { for (var yy = Math.max(0, y0); yy < Math.min(H, y1); yy++) for (var xx = Math.max(0, x0); xx < Math.min(W, x1); xx++) put(xx, yy, c, l, kd); }
    function bld(x0, y0, x1, y1) { fill(x0, y0, x1, y1, A[0], ABBEY, K_BUILD); }
    function paint(xx, yy, c) { if (xx >= 0 && yy >= 0 && xx < W && yy < H) px[yy * W + xx] = c; }

    // the sky: eight flat bands down to the horizon, the lightest low down; where two meet, dithered
    var edges = [0.13, 0.26, 0.38, 0.5, 0.62, 0.74, 0.87].map(function (f) { return Math.round(f * ys); });
    for (y = 0; y < ys; y++) for (x = 0; x < W; x++) { o = y * W + x; px[o] = K.sky[band(x, y, edges)]; what[o] = SKY; }
    // the sea: six bands, palest at the horizon, darkest toward us; the horizon a line of its own, ripples a shade lighter
    var sEdges = [0.05, 0.14, 0.27, 0.46, 0.7].map(function (f) { return ys + Math.round(f * (H - ys)); });
    for (y = ys; y < H; y++) for (x = 0; x < W; x++) {
      o = y * W + x; var bi = band(x, y, sEdges); what[o] = SEA;
      px[o] = y === ys ? Sa[6] : bi >= 2 && (y - ys) % 3 === 1 && hash(x >> 2, y) < 0.09 ? Sa[7] : Sa[bi];
    }

    // the moon: full, its limb and seas; the halo two discs drawn B+F/4, the smaller over the larger
    var SEAS = [[-0.32, -0.2, 0.34], [0.22, -0.16, 0.28], [-0.1, 0.34, 0.3], [0.4, 0.28, 0.18], [0.05, -0.5, 0.14]];
    for (y = my - R - 7; y <= my + R + 7; y++) for (x = mx - R - 7; x <= mx + R + 7; x++) {
      if (x < 0 || y < 0 || x >= W || y >= ys) continue;
      var d = Math.hypot(x + 0.5 - mx, y + 0.5 - my); o = y * W + x;
      if (d <= R) {
        var u = (x + 0.5 - mx) / R, v = (y + 0.5 - my) / R, sea = 0;
        for (j = 0; j < SEAS.length; j++) { var dd = Math.hypot(u - SEAS[j][0], v - SEAS[j][1]) / SEAS[j][2]; if (dd < 1) sea = Math.max(sea, 1 - dd); }
        px[o] = d > R - 1 ? K.moon[1] : sea > 0.45 ? K.moon[3] : sea > 0.12 ? K.moon[2] : K.moon[0]; what[o] = MOON;
      } else if (d <= R + 6.5) {
        px[o] = blend(3, px[o], K.glow[0]); if (d <= R + 3.5) px[o] = blend(3, px[o], K.glow[0]); what[o] = HALO;
      }
    }

    // stars, high up and few, none by the moon
    var stars = []; seed = 1898;
    var nS = Math.max(10, Math.round(W * ys / 1400));
    for (i = 0; i < nS * 5 && stars.length < nS; i++) {
      var sx = Math.floor(rnd() * W), sy = Math.floor(rnd() * ys * 0.62), lv = rnd() < 0.3 ? 1 : 0;
      if (rnd() < sy / (ys * 0.62) * 0.5 || Math.hypot(sx - mx, sy - my) < R + 10) continue;
      stars.push([sx, sy, lv]);
    }

    // the far coast across the bay: low hills on the horizon from the left edge, tapering out before the column
    var xf = Math.round(Math.min(L.xm, mx + R * 5));
    for (x = 0; x < xf; x++) {
      var tf = x / xf, hf = Math.round((4 + 2 * Math.sin(x * 0.08 + 1.2) + 1.2 * Math.sin(x * 0.31)) * kv * (1 - tf * tf));
      for (y = ys - hf; y < ys; y++) put(x, y, K.far[0], FAR, K_FAR);
    }

    // the headland: its top at yc, its face sloping out toward us down to a ragged waterline (wl: the first row of sea under it),
    // on to the right edge
    var xc0 = L.x0 - U(6);
    function faceX(yy) { return xc0 - Math.round((yy - yc) * 0.5 + Math.sin(yy * 0.9) * 0.8 + Math.sin(yy * 0.23) * 1.6 * kv); }
    var face = {}, wl = new Int16Array(W);
    for (x = 0; x < W; x++) wl[x] = yW + 1 + Math.round(Math.sin(x * 0.31) * 0.7 + hash(x >> 2, 5) * 1.6 - 0.8);
    for (y = yc + 1; y <= yW + 3; y++) { face[y] = faceX(Math.min(y, yW)) - Math.max(0, y - yW); for (x = Math.max(0, face[y]); x < W; x++) if (y < wl[x]) put(x, y, A[7], ABBEY, K_ROCK); }

    // ---- the monastery, standing on the headland's top (its lowest row yc, the rock from yc + 1)
    // the bell tower: square, battlements along its top, a pinnacle at each corner, the belfry's two openings, a candle low down
    var tw = U(11), tx = L.x0, tTop = yc - U(48), mw = k >= 0.9 ? 2 : 1;
    bld(tx, tTop, tx + tw, yc + 1);
    for (x = tx; x < tx + tw; x++) if (Math.floor((x - tx) / mw) % 2 === 0) bld(x, tTop - U(2), x + 1, tTop);
    bld(tx, tTop - U(6), tx + 1, tTop); bld(tx + tw - 1, tTop - U(6), tx + tw, tTop);
    var towerTop = tTop - U(6);
    // the nave: walls, the roof side on (up to its ridge, hipped at the far end), buttresses with pinnacles over the eaves
    var nx0 = tx + tw, nx1 = nx0 + U(46), nTop = yc - U(21), ridge = nTop - U(11);
    bld(nx0, nTop, nx1, yc + 1);
    for (y = ridge; y < nTop; y++) bld(nx0, y, nx1 - Math.round((nTop - y) * 0.6), y + 1);
    var nb = Math.max(2, Math.round((nx1 - nx0) / U(9))), stepN = (nx1 - nx0) / nb, piers = [];
    for (j = 1; j < nb; j++) { var bxj = Math.round(nx0 + j * stepN); piers.push(bxj); bld(bxj, nTop - U(4), bxj + 1, nTop); }
    // the east gable: higher than the nave's walls, a cross on its apex
    var gx0 = nx1, gw = U(15), gx1 = gx0 + gw, gTop = nTop - U(3), gApex = gTop - U(12), gcx = gx0 + (gw >> 1);
    bld(gx0, gTop, gx1, yc + 1);
    for (y = gApex; y < gTop; y++) { var half = (y - gApex + 1) / (gTop - gApex) * gw / 2; bld(Math.round(gcx + 0.5 - half), y, Math.round(gcx + 0.5 + half), y + 1); }
    var crH = U(5); bld(gcx, gApex - crH, gcx + 1, gApex); bld(gcx - 1, gApex - crH + Math.max(1, Math.round(crH / 3)), gcx + 2, gApex - crH + Math.max(1, Math.round(crH / 3)) + 1);
    // the monks' range: lower, on to the right edge, its roof hipped at the near end, chimneys along the ridge
    var rx0 = gx1 + U(1), rTop = yc - U(13), rRidge = rTop - U(5), chim = [];
    if (rx0 < W) {
      bld(rx0, rTop, W, yc + 1);
      for (y = rRidge; y < rTop; y++) bld(rx0 + Math.round((rTop - y) * 0.8), y, W, y + 1);
      for (x = rx0 + U(8); x < W - 1; x += U(17)) { bld(x, rRidge - U(4), x + U(2), rRidge); chim.push(x); }
    }

    // ---- the near ground: the graveyard's knoll on the left, then a low bank along the foot of the screen
    var gY = new Int16Array(W), sh = L.sh;
    for (x = 0; x < W; x++) {
      var tg = x < sh ? 0 : x < L.xm ? (x - sh) / (L.xm - sh) : 1; tg = tg * tg * (3 - 2 * tg);
      gY[x] = Math.round(L.yM + tg * (L.yG - L.yM) + Math.sin(x * 0.5) * 0.6 + Math.sin(x * 0.07 + 2) * (tg > 0 ? 1.5 : 0.8) * kv);
      fill(x, gY[x], x + 1, H, Fr[0], FRONT, K_GROUND);
    }
    function gAt(xx) { return gY[clamp(xx, 0, W - 1)]; }
    // a thing standing on the ground: each of its columns drawn down to the ground under it
    function stand(xx, yTop, c, kd) { fill(xx, yTop, xx + 1, gAt(xx), c, FRONT, kd); }

    // the tree on the knoll: a crooked trunk leaning toward the sea, bare branches (its crown about half the trunk again), kept
    // below the moon's halo
    var tx0 = Math.max(3, Math.round(W * 0.04)), tFoot = gAt(tx0), th = Math.round(clamp(Math.min(H * 0.3, (tFoot - (my + R + 12)) / 1.5), 12, H));
    function tput(xx, yy) { if (Math.hypot(xx + 0.5 - mx, yy + 0.5 - my) < R + 9) return; if (yy < gAt(xx)) put(xx, yy, Fr[0], FRONT, K_TREE); }
    var tw0 = th > 60 ? 3 : 2, trunk = [];
    for (i = 0; i <= th; i++) {
      var tt = i / th, tcx = tx0 + Math.round(0.2 * th * tt * tt + Math.sin(tt * 5.5) * 1.2), wdt = Math.max(1, Math.round(tw0 * (1 - tt * 0.7)));
      for (x = tcx - (wdt >> 1); x < tcx - (wdt >> 1) + wdt; x++) tput(x, tFoot - 1 - i);
      trunk.push([tcx, tFoot - 1 - i]);
    }
    for (x = tx0 - 2; x <= tx0 + 2; x++) stand(x, tFoot - 1 - (Math.abs(x - tx0) === 2 ? 0 : 1), Fr[0], K_TREE);   // roots
    seed = 1311;
    function branch(bx, by, ang, len, depth) {
      var n = 2 + (depth > 1 ? 1 : 0), ex = bx, ey = by;
      for (var sgi = 0; sgi < n; sgi++) {                      // a crooked limb: a few short straight pieces
        ang += (rnd() - 0.5) * 0.7;
        var nx = ex + Math.cos(ang) * len / n, ny = ey - Math.sin(ang) * len / n, st = Math.ceil(len / n * 1.5);
        for (var s2 = 0; s2 <= st; s2++) tput(Math.round(ex + (nx - ex) * s2 / st), Math.round(ey + (ny - ey) * s2 / st));
        ex = nx; ey = ny;
      }
      if (depth > 0) { branch(ex, ey, ang + 0.4 + rnd() * 0.4, len * 0.66, depth - 1); branch(ex, ey, ang - 0.35 - rnd() * 0.4, len * 0.62, depth - 1); }
    }
    [[0.45, 2.4, 0.3, 2], [0.62, 0.8, 0.27, 2], [0.8, 2.1, 0.22, 1], [1, 1.4, 0.24, 2]].forEach(function (br) {
      var p = trunk[Math.min(trunk.length - 1, Math.round(br[0] * th))];
      branch(p[0], p[1], br[1], th * br[2], br[3]);
    });
    feet.push([tx0, tFoot - 1, 'tree']);

    // the graves (behind the railing) along the knoll's top, between the tree and the shoulder: ringed crosses and headstones,
    // dark with a moonlit rim, each on the ground under it; as many as the top has room for, the big cross first
    var gx = [], g0 = tx0 + 6, gspan = sh - 1 - g0, lastG = -99;
    (gspan < 10 ? [[0.5, 'cross', 25, 0, 0]]
      : gspan < 26 ? [[0.15, 'cross', 25, 0, 0], [0.7, 'stone', 8, 5, 0], [1, 'stone', 5, 4, -1]]
      : gspan < 40 ? [[0, 'stone', 8, 5, 0], [0.35, 'cross', 25, 0, 0], [0.7, 'stone', 6, 4, -1], [1, 'cross', 18, 0, 0]]
      : [[0, 'stone', 8, 5, 0], [0.25, 'cross', 25, 0, 0], [0.5, 'stone', 6, 4, -1], [0.72, 'cross', 18, 0, 0], [0.95, 'stone', 9, 6, 1]])
      .forEach(function (g) {
        var xg = g0 + Math.round(Math.max(0, gspan) * g[0]); if (xg - lastG < 4) return; lastG = xg;
        var hg = Math.max(3, Math.round(g[2] * kv)), base = gAt(xg) - 1;
        if (g[1] === 'cross') {
          var sw = hg >= 14 ? 2 : 1, aY = base - hg + 1 + Math.round(hg * 0.28), aw = Math.max(2, Math.round(hg * 0.22)), rr = Math.max(2, Math.round(hg * 0.17));
          for (x = xg; x < xg + sw; x++) stand(x, base - hg + 1, Fr[3], K_STONE);
          fill(xg - aw, aY, xg + sw + aw, aY + sw, Fr[3], FRONT, K_STONE);
          var rcx = xg + (sw - 1) / 2, rcy = aY + (sw - 1) / 2;
          for (y = Math.floor(rcy - rr - 1); y <= rcy + rr + 1; y++) for (x = Math.floor(rcx - rr - 1); x <= rcx + rr + 1; x++)
            if (Math.abs(Math.hypot(x - rcx, y - rcy) - rr) < 0.55) put(x, y, Fr[3], FRONT, K_STONE);
          stand(xg - 1, base, Fr[3], K_STONE); stand(xg + sw, base, Fr[3], K_STONE);   // its plinth
        } else {
          var wg = Math.max(2, Math.round(g[3] * kv)), lean = g[4];
          for (x = 0; x < wg; x++) {
            var col = xg - (wg >> 1) + x, top = base - hg + 1 + (x === 0 || x === wg - 1 ? 1 : 0) + Math.round(lean * (x - wg / 2) * 0.5);
            stand(col, top, Fr[3], K_STONE);
          }
        }
        feet.push([xg, base, g[1]]); gx.push(xg);
      });

    // the iron railing in front: posts with spear tips and two rails, following the ground from the left edge to short of the column
    var fh = Math.max(5, Math.round(8 * kv)), xr = Math.min(sh + Math.round(8 * kv), b.c0 - 2), sm = new Int16Array(W);
    for (x = 0; x < W; x++) { var acc = 0, cnt = 0; for (j = -4; j <= 4; j++) { acc += gAt(x + j); cnt++; } sm[x] = Math.round(acc / cnt); }
    for (x = 0; x < xr; x++) { put(x, sm[x] - fh + 1, Fr[0], FRONT, K_IRON); put(x, sm[x] - 3, Fr[0], FRONT, K_IRON); }
    for (x = 2; x < xr; x += 4) {
      stand(x, sm[x] - fh - 1, Fr[0], K_IRON);
      put(x - 1, sm[x] - fh, Fr[0], FRONT, K_IRON); put(x + 1, sm[x] - fh, Fr[0], FRONT, K_IRON);
      if (x % 16 === 2) feet.push([x, gAt(x) - 1, 'post']);
    }

    // ---- moonlit edges (the moon is up on the left): a pixel whose left or upper neighbour is open sky, sea or coast
    var lit = new Uint8Array(N);
    for (y = 1; y < H; y++) for (x = 1; x < W; x++) {
      o = y * W + x; var kd = kind[o]; if (!kd) continue;
      var lw = what[o - 1], up = what[o - W], kl = kind[o - 1], ku = kind[o - W];
      var openL = !kl && (lw === SKY || lw === HALO || lw === SEA || lw === MOON), openU = !ku && (up === SKY || up === HALO || up === SEA || up === MOON);
      if (kd === K_FAR) { if (openU) { lit[o] = 1; px[o] = K.far[1]; } continue; }
      if (kd === K_GROUND) { if (ku !== K_GROUND && ku !== K_IRON && ku !== K_STONE && ku !== K_TREE) { lit[o] = 1; px[o] = Fr[1]; } continue; }
      if (kd === K_IRON) continue;                             // the railing stays black: bars against the sky and the stones
      if (!(openL || openU || (kl === K_FAR && kd !== K_FAR))) {
        // a stone's side away from the moon, in shade
        if (kd === K_STONE && x < W - 1 && !kind[o + 1]) px[o] = Fr[2];
        continue;
      }
      lit[o] = 1;
      px[o] = kd === K_BUILD ? A[1] : kd === K_ROCK ? A[8] : kd === K_STONE ? Fr[4] : Fr[1];
    }
    // the buttresses' faces toward the moon
    piers.forEach(function (bxp) { for (y = nTop - U(4) + 1; y <= yc; y++) if (kind[y * W + bxp] === K_BUILD) paint(bxp, y, A[1]); });
    // the cliff's face: gullies running down from its top, ledges across it
    var lg = Math.max(3, U(5));
    for (x = Math.max(0, face[yW + 3]); x < W; x++) {
      if (hash(x >> 1, 77) >= 0.24) continue;
      var gl = Math.round(hash(x, 78) * (yW - yc));
      for (y = yc + 2; y < yc + 2 + gl; y++) { o = y * W + x; if (kind[o] === K_ROCK && !lit[o]) px[o] = A[9]; }
    }
    for (y = yc + 2; y <= yW; y++) if ((y - yc) % lg === 2) for (x = face[y] + 1; x < W; x++) { o = y * W + x; if (kind[o] === K_ROCK && !lit[o] && hash(x >> 1, y) < 0.45) px[o] = A[9]; }

    // ---- windows: the belfry's openings, the candle, the nave's lancets (some lit), the round window, the range's small ones
    var bwid = k >= 1.1 ? 2 : 1, bo = tw >= 7 ? [tx + Math.round(tw * 0.28), tx + tw - bwid - Math.round(tw * 0.28)] : [tx + ((tw - bwid) >> 1)];
    bo.forEach(function (bxo) { for (y = tTop + U(4); y < tTop + U(13); y++) for (x = bxo; x < bxo + bwid; x++) if (y > tTop + U(4) || x === bxo) paint(x, y, A[2]); });
    var cxw = tx + (tw >> 1), cyw = yc - U(16);
    for (y = cyw; y < cyw + Math.max(2, U(2)); y++) { paint(cxw, y, A[4]); candle.push(y * W + cxw); }
    seed = 4011;
    var wwid = k >= 1.15 ? 2 : 1;
    for (j = 0; j < nb; j++) {
      var wx = Math.round(nx0 + (j + 0.5) * stepN) - (wwid >> 1), wt = nTop + U(4), wb = yc - U(5), r1 = rnd();
      var wc = r1 < 0.22 ? A[3] : r1 < 0.5 ? A[4] : r1 < 0.68 ? A[5] : A[2], pix = [];
      for (y = wt; y < wb; y++) for (x = wx; x < wx + wwid; x++) { if (y === wt && wwid === 2 && x === wx + 1) continue; paint(x, y, wc); pix.push(y * W + x); }
      if (wc !== A[2] && pix.length) wins.push(pix);
    }
    var rcx2 = gcx, rcy2 = gTop + U(5), rr2 = Math.max(1, U(3));
    for (y = rcy2 - rr2; y <= rcy2 + rr2; y++) for (x = rcx2 - rr2; x <= rcx2 + rr2; x++) {
      var dr = Math.hypot(x - rcx2, y - rcy2); if (dr <= rr2 + 0.25) paint(x, y, dr < 0.5 ? A[4] : dr < rr2 * 0.6 ? A[5] : A[6]);
    }
    if (rx0 < W) {
      [rTop + U(3), rTop + U(8)].forEach(function (yw, row) {
        for (x = rx0 + U(3) + row; x < W - 1; x += U(5)) {
          var hh = hash(x, yw * 3 + 7), wc2 = hh < 0.16 ? A[4] : hh < 0.3 ? A[5] : hh < 0.36 ? A[3] : A[2], pix2 = [];
          for (y = yw; y < yw + Math.max(1, U(1.6)); y++) { paint(x, y, wc2); pix2.push(y * W + x); }
          if (wc2 !== A[2]) wins.push(pix2);
        }
      });
    }

    var f = new Uint16Array(N), fw = new Uint8Array(N), img = cx.createImageData(W, H);
    P = { L: L, b: b, px: px, what: what, f: f, fw: fw, img: img, o32: new Uint32Array(img.data.buffer), stars: stars, wins: wins, candle: candle,
          feet: feet, gY: gY, face: face, wl: wl, footX: face[yW + 3],
          tower: [tx, towerTop, tx + tw, yc], abbey: [tx, Math.min(towerTop, gApex - crH), W, yc], cliff: [face[yW], yc + 1, W, yW],
          tree: [tx0, tFoot - th, tx0 + Math.round(th * 0.5), tFoot] };
  }

  // ------------------------------------------------------------------------------------------------ what moves
  var CLOUDS = [[[-2, 0.3, 0.2], [-1, 0.14, 0.42], [-1, 0.64, 0.18], [0, 0.02, 0.62], [0, 0.7, 0.22], [1, 0.08, 0.86], [2, 0.3, 0.4]],
                [[-1, 0.2, 0.5], [0, 0.04, 0.8], [1, 0.12, 0.4], [1, 0.6, 0.3]]];
  var MISTS = [[[0, 0.0, 1.0], [1, 0.1, 0.7], [-1, 0.25, 0.5], [2, 0.3, 0.45]], [[0, 0.05, 0.9], [1, 0.2, 0.6], [-1, 0.4, 0.4]]];
  function draw() {
    if (!P || !cx) return;
    var T = tick, f = P.f, fw = P.fw, L = P.L, Sa = K.sea, i, j, o, x, y;
    function dot(xx, yy, cc, l) { if (xx >= 0 && yy >= 0 && xx < W && yy < H) { var oo = yy * W + xx; f[oo] = cc; fw[oo] = l; } }
    f.set(P.px); fw.set(P.what);
    // stars: steady, and now and then one twinkles
    var st = P.stars, n = st.length;
    for (i = 0; i < n; i++) { o = st[i][1] * W + st[i][0]; if (fw[o] === SKY) { f[o] = K.stars[st[i][2]]; fw[o] = STAR; } }
    if (n) {
      var cyc = Math.floor(T / 9), ph = T % 9, s = st[Math.floor(hash(cyc, 41) * n)];
      if (hash(cyc, 42) < 0.7 && ph < 5) {
        dot(s[0], s[1], K.stars[[1, 2, 2, 2, 1][ph]], STAR);
        if (ph >= 1 && ph <= 3) [[1, 0], [-1, 0], [0, 1], [0, -1]].forEach(function (d) {
          var xx = s[0] + d[0], yy = s[1] + d[1];
          if (xx >= 0 && yy >= 0 && xx < W && fw[yy * W + xx] === SKY) dot(xx, yy, K.stars[ph === 2 ? 1 : 0], STAR);
        });
      }
    }
    // the moon's path on the water: short dashes under the moon, widening toward us, each lit a moment and dark again, staggered;
    // the brightest down the middle
    for (y = L.ys + 1; y < H; y++) {
      var hw = L.R * 0.5 + (y - L.ys) * 0.55, sh = (y * 5) & 3;
      for (x = Math.max(0, Math.round(L.mx - hw)); x <= Math.min(W - 1, Math.round(L.mx + hw)); x++) {
        o = y * W + x; if (fw[o] !== SEA) continue;
        var cell = Math.floor((x + sh) / 3), off = Math.abs(x - L.mx) / hw;
        if (hash(cell, y) > 0.75 - off * 0.45) continue;
        var pp = (T + Math.floor(hash(cell, y + 911) * 24)) % 24;
        if (pp >= 9) continue;
        f[o] = Sa[off < 0.3 && pp > 2 && pp < 7 ? 8 : off < 0.65 ? 9 : 10];
      }
    }
    // two thin clouds drifting right across the moon (B/2+F/2), lit where they pass by it
    for (j = 0; j < 2; j++) {
      var len = Math.round(L.R * (3.6 - j * 1.2)), span = W + len * 2, sp = 7 + j * 5;
      var ccx = ((Math.floor(T / sp) + j * 173 + Math.round(L.mx)) % span) - len, ccy = L.my - Math.round(L.R * 0.3) + j * Math.round(L.R * 1.1);
      CLOUDS[j].forEach(function (sg) {
        var yy = ccy + sg[0], x0 = Math.round(ccx + len * (sg[1] - 0.5)), x1 = Math.round(x0 + len * sg[2]), thin = sg[0] === -2 || sg[0] === 2;
        if (yy < 0 || yy >= L.ys) return;
        for (var xx = Math.max(0, x0); xx < Math.min(W, x1); xx++) {
          if ((thin || xx - x0 < 3 || x1 - xx <= 3) && ((xx + yy) & 1)) continue;
          var oo = yy * W + xx, l = fw[oo];
          if (l !== SKY && l !== HALO && l !== MOON && l !== STAR) continue;
          f[oo] = blend(0, f[oo], K.cloud[Math.hypot(xx - L.mx, yy - L.my) < L.R + 8 ? 1 : 0]); fw[oo] = CLOUD;
        }
      });
    }
    // the swell breaking at the cliff's foot: foam along the waterline where the swell is up, white at its height and thinner
    // either side, broken where it's down; and up the face's foot
    var yW = L.yW;
    for (x = Math.max(0, P.footX - 2); x < W; x++) {
      var sw = Math.sin(T * 0.08 - x * 0.11) + Math.sin(T * 0.05 + x * 0.05 + 1.7 * Math.sin(x * 0.013)), nf = sw > 1.2 ? 3 : sw > 0.4 ? 2 : sw > -0.7 ? 1 : 0;
      for (j = 0; j < nf; j++) {
        y = P.wl[x] + j; if (y >= H) break; o = y * W + x;
        if (fw[o] !== SEA || ((j === nf - 1 || sw < 0) && ((x + y + (T >> 2)) & 1))) continue;
        f[o] = Sa[j === 0 && sw > 0.6 ? 11 : 12];
      }
    }
    for (y = yW - 3; y <= yW + 3; y++) {
      if (P.face[y] === undefined) continue;
      x = P.face[y] - 1; o = y * W + x;
      if (x >= 0 && y >= P.wl[Math.max(0, x)]) continue;   // below the waterline: the foam along it has this
      if (x >= 0 && fw[o] === SEA && Math.sin(T * 0.08 - x * 0.11) + Math.sin(T * 0.05 + x * 0.05) > 0.9 - (y - yW + 3) * 0.3) f[o] = Sa[12];
    }
    // the candle in the tower, now and then a little lower; and a window going dim for a few seconds, then lit again
    var cl = K.flicker[hash(Math.floor(T / 4), 3) < 0.3 ? 2 : 1];
    for (i = 0; i < P.candle.length; i++) { o = P.candle[i]; f[o] = cl; fw[o] = FLICK; }
    var wl = P.wins;
    if (wl.length) for (j = 0; j < 2; j++) {
      var per = 80 + j * 47, tt = T + j * 37, cy2 = Math.floor(tt / per), ph2 = tt % per;
      if (ph2 >= 6 && ph2 < 45) { var wp = wl[Math.floor(hash(cy2, 17 + j) * wl.length)]; for (i = 0; i < wp.length; i++) { f[wp[i]] = K.flicker[0]; fw[wp[i]] = FLICK; } }
    }
    // mist: long wisps drifting slowly left along the water at the cliff's foot, on the open sea and over the graves (B/2+F/2,
    // never twice on a pixel)
    var mk = L.kv, rows = [yW + Math.round(2 * mk), yW - Math.round(2 * mk), L.ys + Math.round(4 * mk), L.yG - Math.round(8 * mk)];
    for (j = 0; j < 4; j++) {
      var mlen = Math.round(W * (0.45 - j * 0.05)), mspan = W + mlen, msp = 4 + j * 3;
      var mcx = W - ((Math.floor(T / msp) + Math.round(hash(j, 9) * mspan)) % mspan) + mlen / 2, mcy = rows[j];
      MISTS[j & 1].forEach(function (sg) {
        var yy = mcy + sg[0], x0 = Math.round(mcx + mlen * (sg[1] - 0.5)), x1 = Math.round(x0 + mlen * sg[2]);
        if (yy < 0 || yy >= H) return;
        for (var xx = Math.max(0, x0); xx < Math.min(W, x1); xx++) {
          if ((xx - x0 < 6 || x1 - xx <= 6 || sg[0] < 0 || sg[0] > 1) && ((xx + yy) & 1)) continue;
          var oo = yy * W + xx, l = fw[oo];
          if (l === MIST || l === MOON || l === CLOUD || l === FLICK || l === BIRD) continue;
          f[oo] = blend(0, f[oo], K.mist[0]); fw[oo] = MIST;
        }
      });
    }
    // now and then a raven crosses from the monastery toward the moon and over its face, slowly, wings beating
    var bspeed = 1.2, cross = Math.ceil((W + 20) / bspeed), bt = T % (cross + 260);
    if (bt < cross) {
      var bx = Math.round(W + 10 - bt * bspeed), climb = (L.ys * 0.5 - L.my) / Math.max(1, W - L.mx);
      var by = Math.round(L.ys * 0.5 - (W + 10 - bx) * climb + Math.sin(bt * 0.2) * 2 * L.kv) - 1;
      var spr = RAVEN[(T >> 1) & 1];
      for (var ry = 0; ry < spr.length; ry++) for (var rx = 0; rx < spr[ry].length; rx++) if (spr[ry][rx] === '#') {
        var xx = bx + rx - 4, yy = by + ry; if (xx < 0 || yy < 0 || xx >= W || yy >= H) continue;
        var l = fw[yy * W + xx]; if (l === SKY || l === STAR || l === HALO || l === CLOUD || l === FAR || l === MOON) dot(xx, yy, K.bird[0], BIRD);
      }
    }
    var out = P.o32;
    for (i = 0; i < f.length; i++) out[i] = LUT[f[i]];
    cx.putImageData(P.img, 0, 0);
  }

  // ------------------------------------------------------------------------------------------------ the canvas
  // sizes the canvas and lays the scene out round the launcher; nothing is built again unless the size or the boxes changed
  function layout() {
    if (!cv || !on) return;
    var dpr = G.devicePixelRatio || 1;
    var pw = Math.max(1, Math.round(G.innerWidth * dpr)), ph = Math.max(1, Math.round(G.innerHeight * dpr));
    var s = Math.max(1, Math.round(ph / 224)), w = Math.ceil(pw / s), h = Math.ceil(ph / s);
    var b = measure(s) || (BX && w === W && h === H && s === S ? BX : defBox(s, w, h));
    var key = [w, h, s, dpr].join() + JSON.stringify(b);
    if (key === lkey) return;
    lkey = key; S = s; W = w; H = h; BX = b;
    cv.width = W; cv.height = H;
    cv.style.width = W * S / dpr + 'px'; cv.style.height = H * S / dpr + 'px';
    build(b);
    draw();
  }
  function step() { tick++; draw(); }
  function run() {
    var go = !!cv && on && !asleep && !document.hidden;
    if (go && !timer) timer = setInterval(step, 100);
    else if (!go && timer) { clearInterval(timer); timer = 0; }
  }
  function mount() {
    if (cv) return;
    cv = document.createElement('canvas');
    cv.id = 'scene';
    cv.setAttribute('aria-hidden', 'true');
    cv.style.cssText = 'position:fixed;left:0;top:0;z-index:0;display:' + (on ? 'block' : 'none') + ';pointer-events:none;image-rendering:pixelated';
    document.body.insertBefore(cv, document.body.firstChild);
    cx = cv.getContext('2d', { alpha: false });
    G.addEventListener('resize', layout);
    document.addEventListener('visibilitychange', run);
    layout();
    run();
  }

  G.sceneSleep = function () { asleep = true; run(); };
  G.sceneWake = function () { asleep = false; run(); };
  function b64(u8) {
    var s = '';
    for (var i = 0; i < u8.length; i += 0x8000) s += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000));
    return btoa(s);
  }
  G.KScene = {
    enable: function (v) { v = !!v; if (v === on) return on; on = v; if (cv) cv.style.display = on ? 'block' : 'none'; if (on) { lkey = ''; layout(); } run(); return on; },
    enabled: function () { return on; },
    relayout: layout,
    tick: function (t) { if (t !== undefined) { tick = Math.max(0, t | 0); draw(); } return tick; },
    running: function () { return !!timer; },
    box: function () { return BX; },
    limits: function () { return { clut: CLUT, rules: RULES, layers: LAYERS }; },
    _plan: function () {
      if (!P) return null;
      var L = P.L;
      return { W: W, H: H, s: S, ys: L.ys, yc: L.yc, yW: L.yW, mx: L.mx, my: L.my, R: L.R, k: L.k, tower: P.tower, abbey: P.abbey, cliff: P.cliff,
               tree: P.tree, feet: P.feet, gY: Array.prototype.slice.call(P.gY), windows: P.wins.length, stars: P.stars.length, box: P.b };
    },
    _dump: function () {
      var d = cx.getImageData(0, 0, W, H).data;
      return { W: W, H: H, frame: b64(new Uint8Array(P.f.buffer)), what: b64(P.fw), still: b64(new Uint8Array(P.px.buffer)),
               stillWhat: b64(P.what), rgba: b64(new Uint8Array(d.buffer)) };
    }
  };
  if (document.body) mount(); else document.addEventListener('DOMContentLoaded', mount);
})();
