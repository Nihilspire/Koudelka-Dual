/* tests/ra/rahash_test.js (Xenogears Dual 0.49's, for Koudelka Dual 0.2): the menu page's RetroAchievements hash
   (app/assets/menu/rahash.js, reading a .chd through app/assets/link/chd.js + zstd.js, as the page does) against rcheevos' own.
   node tests/ra/rahash_test.js [disc files...]
   With no files: the four discs as .chd (cdzs), $KOUDELKA_WORK/disc/disc1.chd to disc4.chd (default ~/koudelka-work), when
   they're there. Each must give the hash rcheevos 12.3's rc_hash_generate_from_file gives (RC_CONSOLE_PLAYSTATION) for the
   same disc, the four RetroAchievements links to game 11369 (RAM-MAP.md, "Discs"; checked against a chdman extractcd .bin
   2026-12-08); with RAHASH=<rcheevos' PC tool> a .bin/.cue given here is hashed by it too and must agree. Also: MD5's own
   test vectors, and the errors a page shows for a .cue and a non-disc. 0.14: RH.id, which the menu's disc picker holds a picked file against
   (index.html's DISC_IDS), on each disc and on those that aren't one. 0.17: a made-up disc in every kind of .chd that chdman makes (skipped without chdman). */
'use strict';
const fs = require('fs'), path = require('path'), os = require('os'), cp = require('child_process');
const RH = require(path.join(__dirname, '..', '..', 'app', 'assets', 'menu', 'rahash.js'));
const ROOT = path.join(__dirname, '..', '..');
const KNOWN = { 1: '5b5b52b6b96e0a0332d5847ef01dcb93', 2: '0519941953534ff6b4fabe0839046dbd',
                3: 'f2c124961ad4a86863f49d519d3752c1', 4: '2fb9963960b3671050ab3dedd992a805' };
const WORK = process.env.KOUDELKA_WORK || path.join(os.homedir(), 'koudelka-work');
let bad = 0;
const say = (ok, what) => { console.log((ok ? 'PASS ' : 'FAIL ') + what); if (!ok) bad++; };

function reader(file) {
  const fd = fs.openSync(file, 'r');
  return { size: fs.fstatSync(fd).size, read: async (off, len) => {
    const b = Buffer.alloc(len); const n = fs.readSync(fd, b, 0, len, off); return new Uint8Array(b.buffer, b.byteOffset, n); },
    close: () => fs.closeSync(fd) };
}

async function hashFile(file, f) {
  const r = reader(file);
  try { return await RH[f || 'psx'](r.read, r.size); } finally { r.close(); }
}
const IDS = JSON.parse(/DISC_IDS = (\[[^\]]+\])/.exec(fs.readFileSync(path.join(ROOT, 'app', 'assets', 'menu', 'index.html'), 'utf8'))[1].replace(/'/g, '"'));

(async () => {
  // MD5 (RFC 1321's vectors), and in pieces as the hash feeds it
  const enc = s => new Uint8Array(Buffer.from(s, 'latin1'));
  const v = [['', 'd41d8cd98f00b204e9800998ecf8427e'], ['abc', '900150983cd24fb0d6963f7d28e17f72'],
    ['message digest', 'f96b697d7cb7938d525a2f31aaf161d0'],
    ['12345678901234567890123456789012345678901234567890123456789012345678901234567890', '57edf4a22be3c955ac49da2e2107b67a']];
  say(v.every(([s, h]) => RH.md5(enc(s)) === h), 'MD5 test vectors');
  const big = new Uint8Array(1 << 20); for (let i = 0; i < big.length; i++) big[i] = (i * 7 + (i >> 9)) & 255;
  const want = require('crypto').createHash('md5').update(Buffer.from(big)).digest('hex');
  say(RH.md5(big) === want, 'MD5 of 1 MB agrees with Node\'s');
  // the same bytes fed in pieces of every awkward size (the hash feeds a name, then 2048-byte sectors, then a part one)
  let pieced = true;
  for (const p of [1, 7, 63, 64, 65, 2047, 2048, 100000]) {
    const m = new RH.MD5();
    for (let o = 0; o < big.length; o += p) m.update(big.subarray(o, Math.min(big.length, o + p)));
    if (m.hex() !== want) { pieced = false; console.log('  pieces of ' + p + ' differ'); }
  }
  say(pieced, 'MD5 fed in pieces of 1 to 100000 bytes agrees');

  // errors the page shows
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'rahash-'));
  const cue = path.join(tmp, 'x.cue'); fs.writeFileSync(cue, 'FILE "x.bin" BINARY\n  TRACK 01 MODE2/2352\n');
  const junk = path.join(tmp, 'x.bin'); fs.writeFileSync(junk, Buffer.alloc(150001, 7));
  const iso = path.join(tmp, 'blank.iso'); fs.writeFileSync(iso, Buffer.alloc(2048 * 64));
  for (const [f, re, what] of [[cue, /\.cue file/, 'a .cue file'], [junk, /not a disc image/, 'a file that isn\'t a disc'],
                               [iso, /boot file/, 'a blank .iso (no SYSTEM.CNF, no PSX.EXE)']]) {
    let e = ''; try { await hashFile(f); } catch (x) { e = String(x.message); }
    say(re.test(e), 'error for ' + what + ': ' + e);
    let i = ''; try { await hashFile(f, 'id'); } catch (x) { i = String(x.message); }
    say(i === e, '  the disc picker says the same: ' + i);
  }
  // every kind of .chd has to be read, or let through by the disc picker (index.html's UNREAD): the emulator plays them all
  const bin = path.join(tmp, 'made-up.bin'), UNREAD = new RegExp(/UNREAD = \/(.*)\/;/.exec(fs.readFileSync(path.join(ROOT, 'app', 'assets', 'menu', 'index.html'), 'utf8'))[1]);
  cp.spawnSync('python3', ['-c', "import sys;sys.path.insert(0,sys.argv[1]);from menu_discs_test import iso,raw;open(sys.argv[2],'wb').write(raw(iso('SLUS_010.51',600)))", path.join(ROOT, 'tests', 'scripts'), bin]);
  if (cp.spawnSync('chdman', ['help']).error || !fs.existsSync(bin)) console.log('skip the kinds of .chd (no chdman, or no Playwright for the made-up disc)');
  else {
    fs.writeFileSync(cue, 'FILE "made-up.bin" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n');
    for (const c of ['none', 'cdlz', 'cdzl', 'cdzs', 'cdfl', 'cdlz,cdzl,cdfl']) {
      const o = path.join(tmp, 'x.chd'), r = cp.spawnSync('chdman', ['createcd', '-f', '-i', cue, '-o', o, '-c', c], { encoding: 'utf8' });
      if (r.status) { console.log('skip .chd with ' + c + ' (this chdman does not make it)'); continue; }
      let id = ''; try { id = await hashFile(o, 'id'); } catch (x) { id = 'ERR ' + x.message; }
      say(id === 'SLUS01051' || UNREAD.test(id.slice(4)), 'a .chd with ' + (c === 'none' ? 'no compression' : c) + ': ' + (id === 'SLUS01051' ? 'read' : 'let through (' + id + ')'));
    }
  }
  fs.rmSync(tmp, { recursive: true, force: true });

  // the discs
  let files = process.argv.slice(2).map(f => [f, 0]);
  if (!files.length) files = [1, 2, 3, 4].map(n => [path.join(WORK, 'disc', 'disc' + n + '.chd'), n]);
  let seen = 0;
  for (const [f, disc] of files) {
    if (!fs.existsSync(f)) { console.log('skip ' + f + ' (not here)'); continue; }
    seen++;
    const t = Date.now();
    let h = '';
    try { h = await hashFile(f); } catch (e) { h = 'ERR ' + e.message; }
    const ms = Date.now() - t;
    if (disc) { say(h === KNOWN[disc], 'Disc ' + disc + ' ' + path.basename(f) + ': ' + h + ' (' + ms + ' ms)');
      let id = ''; try { id = await hashFile(f, 'id'); } catch (e) { id = 'ERR ' + e.message; } say(IDS.length === 4 && id === IDS[disc - 1], '  the disc picker knows it as Disc ' + disc + ': ' + id); }
    else console.log(path.basename(f) + ': ' + h + ' (' + ms + ' ms)');
    const tool = process.env.RAHASH;
    if (tool && fs.existsSync(tool)) {
      const c = f.replace(/\.(bin|img)$/i, '.cue');
      const arg = fs.existsSync(c) ? c : f;
      if (/\.chd$/i.test(arg)) { console.log('  (rcheevos\' PC tool reads no .chd: compared with the known hash only)'); continue; }
      const run = cp.spawnSync(tool, [arg], { encoding: 'utf8' });
      const out = ((run.stdout || '').match(/\b[0-9a-f]{32}\b/) || [''])[0];   // its verbose lines go to stderr
      say(out === h, '  rcheevos\' C on ' + path.basename(arg) + ' agrees: ' + out);
    }
  }
  say(seen > 0, seen + ' disc files hashed');
  console.log(bad ? bad + ' FAILED' : 'ALL PASS');
  process.exit(bad ? 1 : 0);
})();
