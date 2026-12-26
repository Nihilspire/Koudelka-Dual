/* tests/disc_find/lengths.js (0.17): the lengths DiscFinder knows the four discs by (SECTORS) held against the discs themselves: what each one's volume descriptor says, and
   how long the image is by its .chd header or its size, which has to be within NEAR of that one and of no other. Only numbers are read.
   node tests/disc_find/lengths.js [disc1 disc2 disc3 disc4]; with no files, $KOUDELKA_WORK/disc/disc1.chd to disc4.chd (default ~/koudelka-work). */
'use strict';
const fs = require('fs'), path = require('path'), os = require('os'), ROOT = path.join(__dirname, '..', '..');
const RH = require(path.join(ROOT, 'app', 'assets', 'menu', 'rahash.js')), src = fs.readFileSync(path.join(ROOT, 'app', 'src', 'com', 'jack', 'koudelka', 'DiscFinder.java'), 'utf8');
const SECTORS = /SECTORS = \{([^}]*)\}/.exec(src)[1].split(',').map(Number), NEAR = +/NEAR = (\d+)/.exec(src)[1], WORK = process.env.KOUDELKA_WORK || path.join(os.homedir(), 'koudelka-work');
const files = process.argv.length > 2 ? process.argv.slice(2) : [1, 2, 3, 4].map(n => path.join(WORK, 'disc', 'disc' + n + '.chd'));
(async () => {
  let bad = 0, seen = 0;
  for (const [i, f] of files.entries()) {
    if (!fs.existsSync(f)) { console.log('skip ' + f + ' (not here)'); continue; }
    const h = fs.openSync(f, 'r'), size = fs.fstatSync(h).size;
    const d = await RH.open(async (off, len) => { const b = Buffer.alloc(len), n = fs.readSync(h, b, 0, len, off); return new Uint8Array(b.buffer, b.byteOffset, n); }, size), s = await d.sec(16); fs.closeSync(h);
    const own = (s[80] | s[81] << 8 | s[82] << 16 | s[83] << 24) >>> 0, near = SECTORS.map((n, k) => Math.abs(n - d.count) <= NEAR ? k + 1 : 0).filter(Boolean), ok = own === SECTORS[i] && near.join() === String(i + 1);
    console.log((ok ? 'PASS' : 'FAIL') + ' Disc ' + (i + 1) + ': ' + own + ' sectors by its volume descriptor (DiscFinder has ' + SECTORS[i] + '), ' + d.count + ' in the image, which is Disc ' + near.join(' or ')); seen++; if (!ok) bad++;
  }
  console.log(bad ? bad + ' FAILED' : seen ? 'ALL PASS' : 'no disc here'); process.exit(bad || !seen ? 1 : 0);
})();
