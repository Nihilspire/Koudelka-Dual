/* The kit's map (kdmap.js's kit/map.json) made from a disc into a file, with each room's floor in three dimensions beside it
   (t3, floor3's triangles), for the tests that play the real game (tests/scripts/kd_walk.py).
     node tests/kit/make_map.js [OUT.json] [DISC.chd]      defaults ~/koudelka-work/map.json and Disc 1
   It holds the game's own words (room captions, lock messages): it stays with the test material, never in the project. */
'use strict';
const fs = require('fs'), os = require('os'), path = require('path');
const A = path.join(__dirname, '../../app/assets');
const RH = require(path.join(A, 'menu/rahash.js')), KD = require(path.join(A, 'link/kdart.js')), KM = require(path.join(A, 'link/kdmap.js'));
const work = process.env.KOUDELKA_WORK || path.join(os.homedir(), 'koudelka-work');
const out = process.argv[2] || path.join(work, 'map.json'), disc = process.argv[3] || path.join(work, 'disc/disc1.chd');
(async () => {
  const fd = fs.openSync(disc, 'r'), size = fs.fstatSync(fd).size;
  const read = async (o, l) => { const b = Buffer.alloc(l), n = fs.readSync(fd, b, 0, l, o); return new Uint8Array(b.buffer, b.byteOffset, n); };
  const d = await KD.iso((await RH.open(read, size)).sec), m = await KM.build(d);
  for (const id in m.rooms) {
    const n = Object.keys(d.files).filter(x => /\.MDT/i.test(x) && x.includes('/' + m.rooms[id].file)).sort()[0], S = KM.sections(await d.range(n, 0, 76));
    m.rooms[id].t3 = KM.floor3(await d.range(n, S[1][0], S[1][1]), 0);
  }
  fs.writeFileSync(out, JSON.stringify(m));
  console.log(Object.keys(m.rooms).length + ' rooms, ' + fs.statSync(out).size + ' bytes: ' + out);
})();
