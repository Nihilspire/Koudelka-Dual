// RetroAchievements hashes of the four Koudelka discs, straight from the .chd files (cdzs): Xenogears Dual's rahash.js
// with Azure Dreams Link's chd.js + zstd.js put in front. Must match RAM-MAP.md's table (RA game 11369).
//   node tools/check_ra_hashes.js      (2026-12-08: all four PASS, about 30 ms a disc)
'use strict';
const fs = require('fs'), path = require('path');
const C = path.join(__dirname, '..', '..', '..');   // DUAL LINK Projects\PSX
globalThis.CHD = require(path.join(C, 'Azure Dreams/azure-dreams-link/app/chd.js'));
const RH = require(path.join(C, 'Xenogears/xenogears-dual/app/assets/menu/rahash.js'));
const want = { 1: '5b5b52b6b96e0a0332d5847ef01dcb93', 2: '0519941953534ff6b4fabe0839046dbd',
               3: 'f2c124961ad4a86863f49d519d3752c1', 4: '2fb9963960b3671050ab3dedd992a805' };
(async () => {
  let bad = 0;
  for (const n of [1, 2, 3, 4]) {
    const f = path.join(C, 'Kouldelka', `Koudelka (USA) (Disc ${n}).chd`);
    const fd = fs.openSync(f, 'r'), size = fs.fstatSync(fd).size;
    const read = async (off, len) => { const b = Buffer.alloc(len); const k = fs.readSync(fd, b, 0, len, off); return new Uint8Array(b.buffer, b.byteOffset, k); };
    const t = Date.now();
    let h; try { h = await RH.psx(read, size); } catch (e) { h = 'ERR ' + e.message; }
    fs.closeSync(fd);
    const ok = h === want[n]; if (!ok) bad++;
    console.log(`${ok ? 'PASS' : 'FAIL'} disc ${n}: ${h} (${Date.now() - t} ms)`);
  }
  console.log(bad ? `${bad} FAILED` : 'ALL PASS: same hashes as chdman extractcd + rahash.js');
  process.exit(bad ? 1 : 0);
})();
