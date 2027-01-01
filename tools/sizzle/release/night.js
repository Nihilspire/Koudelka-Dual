// tools/sizzle/release: the launcher's own night scene (app/assets/menu/scene.js, drawn in code, nothing of the game's) laid out for the sizzle:
//   node night.js OUT.rgba SHAPE [TICK [COUNT [STEP]]]
// Three film pixels to one of the scene's. SHAPE:
//   two    334 x 374, behind the two screens of a handheld. What shows is the strip round the game's screen, the band under it and what lies left and right of
//          Link's screen: the moon over the sea on the left with the graves under it, the bell tower on its cliff on the right.
//   one    the same frame behind a single screen in its middle: the moon above it, graves, sea and monastery below.
//   wide   320 x 180, as the launcher itself lays it out round its title: the title card's upper screen.
//   card   320 x 160, four pixels to one of the scene's: the repo's social card (social.py). The words have the middle: the moon looks out from behind the name's
//          plate, the graves and its path on the water are at the left edge, the monastery at the right one.
// TICK: which tenth of a second of the scene; COUNT pictures, STEP ticks apart, one after another in OUT. The app's own file is read, never changed.
'use strict';
const fs = require('fs'), path = require('path');
const [, , out, shape = 'two', tick = '40', count = '1', step = '1'] = process.argv;
const root = process.env.KDROOT || path.join(__dirname, '../../..');
let src = fs.readFileSync(path.join(root, 'app/assets/menu/scene.js'), 'utf8');
function put(a, b) { if (src.split(a).length !== 2) throw new Error('not there once: ' + a); src = src.replace(a, () => b); }

// where things go, in scene pixels. box: what the launcher would keep clear of (its column, title and foot line). plan: the scene's own numbers (scene.js, plan)
const S = {
  two: {W: 334, H: 374, box: {c0: 57, c1: 276, cy0: 204, cy1: 370, hx0: 4, hx1: 329, hy: 190, fy: 372, fx0: 57, fx1: 276},
        plan: {kv: 1.5, R: 13, ys: 298, yc: 285, yW: 325, yM: 349, yG: 362, x0: 283, k: 1.3, mx: 29, my: 234, xm: 84, sh: 54}},
  one: {W: 334, H: 374, box: {c0: 84, c1: 250, cy0: 80, cy1: 290, hx0: 4, hx1: 329, hy: 290, fy: 372, fx0: 84, fx1: 250},
        plan: {kv: 1.15, R: 15, ys: 350, yc: 345, yW: 358, yM: 362, yG: 371, x0: 254, k: 0.78, mx: 58, my: 38, xm: 110, sh: 72}},
  wide: {W: 320, H: 180, box: {c0: 50, c1: 236, cy0: 70, cy1: 170, hx0: 50, hx1: 236, hy: 52, fy: 176, fx0: 50, fx1: 236}},
  card: {W: 320, H: 160, box: {c0: 50, c1: 270, cy0: 20, cy1: 120, hx0: 30, hx1: 290, hy: 20, fy: 150, fx0: 50, fx1: 270},
         plan: {kv: 0.9, R: 17, ys: 134, yc: 129, yW: 148, yM: 148, yG: 157, x0: 274, k: 0.55, mx: 29, my: 19, xm: 40, sh: 23}}
}[shape], {W, H} = S;
if (S.plan) put('function plan(b) {', 'function plan(b) { return ' + JSON.stringify(S.plan) + ';');
put('var s = Math.max(1, Math.round(ph / 224)), w', 'var s = 1, w');
put('var b = measure(s) ||', 'var b = ' + JSON.stringify(S.box) + ' ||');
put('if (y === wt && wwid === 2 && x === wx + 1) continue;', 'if (x >= W || y === wt && wwid === 2 && x === wx + 1) continue;');     // the nave runs on past the edge here: its windows there must not come back in on the left
put('seed = 4011;', 'seed = 7;');                                                                                                    // which of the nave's windows are lit
if (shape === 'two') {                                                                                                               // one large ringed cross against the light on the water, of thicker stone than the launcher's small ones
  put("[[0, 'stone', 8, 5, 0], [0.35, 'cross', 25, 0, 0], [0.7, 'stone', 6, 4, -1], [1, 'cross', 18, 0, 0]]", "[[0.12, 'stone', 8, 5, 0], [0.6, 'cross', 27, 0, 0], [1.02, 'stone', 6, 4, -1]]");
  put('var sw = hg >= 14 ? 2 : 1, aY = base - hg + 1 + Math.round(hg * 0.28), aw = Math.max(2, Math.round(hg * 0.22)), rr = Math.max(2, Math.round(hg * 0.17));', 'var sw = 4, aY = base - hg + 12, aw = 9, rr = 7;');
  put('- rr) < 0.55) put(', '- rr) < 0.9) put(');
  put('if (hash(cell, y) > 0.75 - off * 0.45) continue;', 'if (hash(cell, y) > 0.5 - off * 0.4) continue;');
}
if (shape === 'card') {                                                                                                              // the tree out at the edge, a headstone and the ringed cross clear of it; more stars, but none behind the words
  put('var tx0 = Math.max(3, Math.round(W * 0.04))', 'var tx0 = 7');
  put("[[0.5, 'cross', 25, 0, 0]]", "[[0, 'stone', 8, 5, 0], [1, 'cross', 27, 0, 0]]");
  put('Math.round(W * ys / 1400)', '150');
  put('Math.hypot(sx - mx, sy - my) < R + 10) continue;', 'Math.hypot(sx - mx, sy - my) < R + 10 || sx > 26 && sx < 292 && sy > 12) continue;');
}

// just enough of a page for it
let pic = null;
const cx = {createImageData: (w, h) => (pic = {data: new Uint8ClampedArray(w * h * 4), w, h}), putImageData() {}};
const canvas = {style: {}, setAttribute() {}, getContext: () => cx};
globalThis.window = globalThis; globalThis.innerWidth = W; globalThis.innerHeight = H; globalThis.devicePixelRatio = 1; globalThis.addEventListener = () => {};
globalThis.document = {hidden: true, body: {insertBefore() {}, firstChild: null}, createElement: () => canvas, getElementById: () => null, addEventListener() {}};
(0, eval)(src);
const fd = fs.openSync(out, 'w');
for (let i = 0; i < +count; i++) { globalThis.KScene.tick(+tick + i * +step); if (pic.w !== W || pic.h !== H) throw new Error('size ' + pic.w + ' x ' + pic.h); fs.writeSync(fd, Buffer.from(pic.data.buffer)); }
fs.closeSync(fd);
