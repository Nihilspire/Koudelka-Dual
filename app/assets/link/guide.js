/* The NEXT guide and the progress meter (0.14, Dual Playbook 05 "NEXT guide", "Progress or checklist").
   What's here: room, flag and item numbers, and our own words. Nothing of the game's: item names in the hints are {numbers}, filled in from
   the player's disc by the page, and the rooms with their doors come from the kit's map (kdmap.js).
   Where the numbers come from (RAM-MAP "Flags and story"): every flag is bit n of G+0x124, and each room's own script says where it is
   set and what waits for it (read 2026-12-24 from Disc 1's room files). The order was checked by walking it: tests/guide goes from the
   first room to the last by these steps, through doors that are open at that point, and holds the steps against both of the user's saves.
   No page code in here, so Node can run it. */
(function (G) {
'use strict';

/* The way through the game, in order. r: the room to be in. f: the flags that say it's done (all of them). h: what to do.
   need: [flag, room, item, words] to have or have done first; the first one missing is where to go (item 0: none; words: what to do
   there, else it's the item to fetch). want: the same, but it can be done without.
   key: a flag that a door on the way sets by itself when you try it with the right key in the bag. soft: a flag that means you've gone past
   it, for a step that can be left for later (it then stays under STILL OPEN). */
const STEPS = [
 {r: 1, f: [92], h: 'Something is loose where you climbed in. Fight it off, and you won\'t be alone any more.'},
 {r: 7, f: [93], h: 'Go down through the house to its living room, and meet the two who live there.'},
 {r: 13, f: [94], h: 'From the kitchen, through the workshop, to the herb garden. What grows there fights back. Keep what it drops.'},
 {r: 14, f: [135], h: 'Back up through the hen house to the corridor above the main gate. Three of them wait there.'},
 {r: 16, f: [96], h: 'On into the dungeon. Look into the jail off its corridor.'},
 {r: 17, f: [159], h: 'The red room behind the jail has the {123}, and someone who won\'t part with it.'},
 {r: 15, f: [157], h: 'Back in the dungeon\'s corridor, the {123} gets you down to the next floor.'},
 {r: 19, f: [137], h: 'The priest\'s room, a floor down. You will be fighting yourselves. Keep what they drop, and take the glass.'},
 {r: 20, f: [116], h: 'On through the next door. There is no way round what happens there.'},
 {r: 24, f: [138], h: 'You are in the cells below now. Their keeper stands between you and the way out.'},
 {r: 31, f: [139], h: 'Through the hallway and the tunnels, past the acid tank, to the shrine. Save there first: a fight follows. Keep what it drops.'},
 {r: 32, f: [102], h: 'The tunnel leads on to the storerooms.'},
 {r: 37, f: [119], h: 'Up through the storerooms to the holy water. On the way, take the {130}, the {131} and the {124}. Save, then fight.'},
 {r: 39, f: [141], h: 'Upstairs in the hall, someone would like you gone. He leaves the {110} and a piece of brown glass.'},
 {r: 33, f: [309, 311], key: 163, h: 'The {110} opens the locked door in the underground storeroom. Look closely at the box in there, and take the {127}.'},
 {r: 7, f: [222], key: 155, need: [[167, 38, 0, 'Draw the bolt on the door in the storerooms\' hall. It leads back to the first house.']],
  h: 'The {110} opens the living room of the first house again too. Take the {132} there, and the doll in the study next door.'},
 {r: 40, f: [169], h: 'The room with the tiled floor, above the storerooms\' hall. Step on the marks you have seen: on the box in the den, and on the pillar downstairs.'},
 {r: 46, f: [176], need: [[166, 36, 124]], h: 'The {124} fits the printing press, downstairs in the library.'},
 {r: 47, f: [180], need: [[164, 34, 130], [256, 36, 131], [222, 7, 132]], h: 'The passage next to the press has three holes, each the size of a small statue.'},
 {r: 48, f: [104], h: 'The archives, behind that lock. They are guarded. Save first, and keep what it drops.'},
 {r: 52, f: [270], h: 'The hidden way behind the press leads on to the church. The {126} lies in the passage along its left side.'},
 {r: 45, f: [175], h: 'The {126} belongs in the carving in the library\'s lower hall.'},
 {r: 43, f: [106], need: [[311, 33, 127]], h: 'The music room, up the stairs that carving was hiding. Let the {127} play, and step on the floor to its tune.'},
 {r: 53, f: [181], need: [[236, 19, 105], [266, 47, 106], [261, 42, 107], [262, 44, 108]],
  h: 'The window on the church\'s left side misses five pieces of glass. The brown one was left by the fight in the storerooms\' upper hall.'},
 {r: 54, f: [122], h: 'The nave. There is a crack in its wall: look through it.'},
 {r: 54, f: [123], h: 'Something moves behind you, and you meet it alone. You can run: the way on is the same, and it can be fought later.'},
 {r: 59, f: [192], soft: 101, need: [[188, 57, 98, 'Put the {98} on its statue.'], [189, 57, 99, 'Put the {99} on its statue.'],
   [190, 58, 97, 'Put the {97} on its statue.'], [191, 59, 100, 'Put the {100} on its statue.']],
  h: 'Four statues in the inner grounds miss their jewellery, and you have been collecting it from the things you beat. When all four have theirs, the fountain runs dry. Take what lies in it: you will want it at the very end.'},
 {r: 61, f: [277], h: 'The guillotine room hides the {111}.'},
 {r: 62, f: [101], h: 'Down from there, into the torture room.'},
 {r: 64, f: [143], h: 'Follow the corridor to the hall. Save there: something big has moved in.'},
 {r: 69, f: [107], h: 'Over the bridge to the graveyard, and pray at the saint\'s grave. The other grave is worth a prayer too, and there is a doll here you will need.'},
 {r: 49, f: [105], h: 'Back through the church to the hidden way under the library. The others are there.'},
 {r: 26, f: [162], want: [[224, 8, 133], [284, 69, 134]],
  h: 'Two bodies in the dungeon\'s lowest hallway hold the {112}. Bring them both dolls and they let it go. Without the dolls it is a fight. The door it opens is right there.'},
 {r: 22, f: [145], want: [[170, 42, 120], [197, 69, 0]],
  h: 'The girl\'s cell. One fight you can\'t avoid. If you have her mother\'s letter and have prayed at her grave, it is the only one.'},
 {r: 21, f: [161], h: 'The {111} opens the door at the far end of the passage outside her cell.'},
 {r: 72, f: [108], h: 'Past the gramophone, the room with the portraits. Save there: a fight follows.'},
 {r: 73, f: [201], need: [[206, 75, 0, 'Read the scroll in the study, then look into the laboratory\'s hearth.'], [205, 75, 122]], h: 'Read the scroll in the study, then look into the laboratory\'s hearth: there is a ladder. The laboratory also hides the {122}, with the weight to set on the scale below.'},
 {r: 77, f: [110], need: [[208, 76, 0, 'Move the statue in the bedroom.']], h: 'The statue in the bedroom can be moved. Talk to the old man behind it, and then talk to him again.'},
 {r: 79, f: [209], h: 'Four dolls stand in the passage to the vestry. Two of them have to be moved. You will hear a lock when it\'s right.'},
 {r: 83, f: [148], h: 'The chapel, past the vestry\'s entrance. Save, then fight.'},
 {r: 81, f: [112], h: 'Back at the vestry\'s entrance, there is a plan.'},
 {r: 75, f: [111], need: [[204, 75, 101], [246, 29, 102]], h: 'The plan needs acid. Take the {101} from the laboratory, fill it at the tank in the tunnels, and bring it back up.'},
 {r: 74, f: [203], h: 'Look in at the study. The work is done.'},
 {r: 81, f: [124], h: 'Take it to the vestry\'s entrance, and stand back.'},
 {r: 84, f: [217], h: 'The church\'s sanctuary. The organ has four keys that still work. Play them in the right order and something moves.'},
 {r: 85, f: [126], key: 125, need: [[168, 38, 125]], h: 'Down where the casket stood is the cauldron. What goes in is the {125}, hidden in the storerooms\' hall.'},
 {r: 86, f: [149], h: 'Out onto the church\'s wall. It is overgrown, and it fights.'},
 {r: 87, f: [150], h: 'Higher up the wall there is one more of them, and it is the last.'},
 {r: 89, f: [89], want: [[192, 59, 96]],
  h: 'The bell tower. Don\'t go in without the {96}: the story ends there, badly. It lies in the dry fountain of the inner grounds. If you don\'t have it, the fight on the last stretch of wall gives you one more chance at it.'},
 {r: 90, f: [151], h: 'She is waiting on the next floor of the tower.'},
 {r: 91, f: [152], h: 'And on the one above it.'},
 {r: 92, f: [129], h: 'The top. This is the last fight. Winning it and losing it are two different endings.'}
];

/* what the story doesn't need: [flag that says it's done, room, item (0 none), flag that has to be set first (0 none), words] */
const ASIDE = [
 [310, 0, 113, 0, 'The attic of the first house has a map.'],
 [170, 42, 120, 169, 'A letter in the library\'s office. It matters later.'],
 [144, 54, 0, 123, 'The thing in the nave is still there. With the others along it can be beaten: go in from the inner grounds.'],
 [193, 60, 92, 144, 'With the thing in the nave gone, the inner grounds\' main gate has a weapon worth the walk.'],
 [192, 59, 96, 122, 'What lies in the inner grounds\' fountain, once the four statues have their jewellery.'],
 [195, 65, 103, 143, 'A statue in the corridor below the graveyard is thirsty. The torture room has what it wants.'],
 [197, 69, 0, 143, 'Pray at both graves.'],
 [216, 82, 91, 209, 'Light the candles in the confessional. The {136} is in the corridor to the vestry.']
];

/* bosses: the flag their room sets when they fall, and the room. The last one has no flag of its own: the ending says it (LAST) */
const BOSSES = [[133, 1], [134, 13], [135, 14], [136, 17], [137, 19], [138, 24], [139, 31], [140, 37], [141, 39], [142, 48], [144, 54], [143, 64],
 [145, 22], [147, 72], [148, 83], [149, 86], [150, 87], [151, 90], [152, 91]];
const LAST = 92;
/* the story's other fights: the room, and the flag that says there's nothing more to fight there (the two in the lowest hallway let their key
   go; the one on the last stretch of wall leaves the {96}, which the fountain gives too) */
const FIGHTS = {26: 146, 88: 192};
/* the flag that says a room's own fight is over, 0 when none does */
function fight(id) { const b = BOSSES.find(b => b[1] === +id); return b ? b[0] : FIGHTS[id] || 0; }

/* parts of the monastery, in our words: [name, first room, last room] */
const AREAS = [['CARETAKERS\' HOUSE', 0, 13], ['DUNGEON', 14, 27], ['TUNNELS', 28, 31], ['STOREROOMS', 32, 40], ['LIBRARY', 41, 50], ['CHURCH NAVE', 52, 54],
 ['INNER GROUNDS', 55, 61], ['UNDERGROUND', 62, 67], ['GRAVEYARD', 68, 69], ['PATRICK\'S HOUSE', 70, 77], ['VESTRY', 78, 83], ['SANCTUARY', 84, 85],
 ['OUTER WALL', 86, 88], ['BELL TOWER', 89, 92]];
function area(id) { const a = AREAS.find(a => id >= a[1] && id <= a[2]); return a ? a[0] : ''; }

/* the rooms, in our words (the game names 30 of its 92 on screen; those captions come from the disc, kdmap.js's cap). There is no room 51 */
const NAMES = ['ATTIC', 'GRAIN STORE', 'STRAW STORE', 'LADDER ROOM', 'STAIRCASE', 'PASSAGE', 'STAIRS', 'LIVING ROOM', 'STUDY', 'KITCHEN', 'WORKSHOP', 'WELL',
 'HEN HOUSE', 'HERB GARDEN', 'GATE CORRIDOR', 'DUNGEON CORRIDOR', 'JAIL', 'RED ROOM', 'LOWER CORRIDOR', 'PRIEST\'S ROOM', 'TRAP ROOM', 'CELL PASSAGE', 'THE GIRL\'S CELL', 'STAIRS',
 'CELLS', 'TORTURE CHAMBER', 'LOWEST HALLWAY', 'STAIRS', 'NORTH TUNNEL', 'ACID TANK', 'SOUTH TUNNEL', 'SHRINE', 'STOREROOM', 'THE DEN', 'STAIRS', 'STAIRS',
 'WAREHOUSE', 'HOLY WATER', 'STOREROOMS\' HALL', 'UPPER HALL', 'TILED ROOM', 'UPPER LIBRARY', 'OFFICE', 'MUSIC ROOM', 'COFFIN ROOM', 'LOWER LIBRARY', 'PRINTING PRESS', 'STATUE PASSAGE',
 'ARCHIVES', 'HIDDEN WAY', 'THREE-WAY HALL', '', 'LEFT SIDE PASSAGE', 'GLASS WINDOW ROOM', 'NAVE', 'CHURCH DOOR', 'ARBOR', 'QUARTERS\' DOOR', 'TWIN STATUE', 'FOUNTAIN',
 'MAIN GATE', 'GUILLOTINE ROOM', 'TORTURE ROOM', 'EAST CORRIDOR', 'LOWER HALL', 'SOUTH CORRIDOR', 'BRIDGE', 'ALTAR', 'GRAVEYARD GATE', 'GRAVES', 'ENTRANCE HALL', 'GRAMOPHONE ROOM',
 'PORTRAIT ROOM', 'HIDDEN PASSAGE', 'UPPER STUDY', 'LABORATORY', 'BEDROOM', 'HIDDEN LIBRARY', 'RUINS', 'VESTRY PASSAGE', 'VESTRY', 'VESTRY ENTRANCE', 'CONFESSIONAL', 'CHAPEL',
 'SANCTUARY', 'CAULDRON ROOM', 'OUTER WALL', 'OUTER WALL, UPPER', 'OUTER WALL, TOP', 'BELL TOWER', 'BELL TOWER, UPPER', 'BELL TOWER, HIGH', 'THE TOP'];
function name(id) { return NAMES[id] || 'ROOM ' + id; }

/* flag(n): true, false, or null while it isn't read. A step is done when all its flags are set, or it's soft and passed */
function done(st, flag) { return st.f.every(n => flag(n) === true) || !!st.soft && flag(st.soft) === true; }

/* the step the story is at: {i, step, room, need: the missing [flag, room, item] or null, want: those missing that can be done without};
   i = STEPS.length when all are done (the last fight is on), null while the flags aren't read */
function at(flag) {
  if (flag(92) === null) return null;
  const i = STEPS.findIndex(s => !done(s, flag));
  if (i < 0) return {i: STEPS.length, step: null, room: LAST, need: null, want: []};
  const st = STEPS[i], miss = l => (l || []).filter(x => flag(x[0]) !== true), need = miss(st.need)[0] || null;
  return {i, step: st, room: need ? need[1] : st.r, need, want: miss(st.want)};
}

/* a door now: 1 shut, 0 open or no lock, -1 not read. keys: flags taken as set (a key in the bag opens its door by itself) */
function lock(l, flag, keys) {
  if (!l) return 0;
  let unk = false;
  const open = l.open.some(set => set.every(c => { const v = keys && keys.includes(c[0]) ? true : flag(c[0]); if (v === null) unk = true; return v === c[1]; }));
  return open ? 0 : unk ? -1 : 1;
}

/* the way from one room to another through the map's doors, as few rooms as it can, round doors that are shut now if there's any other
   way. -> {rooms: [ids after the first], shut: how many of its doors are shut, exits: the doors out of this room that start it} or null */
function route(M, flag, from, to, keys) {
  const R = M && M.rooms; if (!R || !R[from] || !R[to]) return null;
  if (from === to) return {rooms: [], shut: 0, exits: []};
  const SHUT = 100, cost = {}, prev = {}, open = new Set([+from]); cost[from] = 0;
  while (open.size) {
    let r = null; for (const x of open) if (r === null || cost[x] < cost[r]) r = x;
    open.delete(r); if (r === +to) break;
    for (const e of R[r].exits || []) { const c = cost[r] + 1 + (lock(e.lock, flag, keys) === 1 ? SHUT : 0);
      for (const t of e.to) if (R[t] && (cost[t] === undefined || c < cost[t])) { cost[t] = c; prev[t] = r; open.add(+t); } }
  }
  if (cost[to] === undefined) return null;
  const rooms = []; for (let r = +to; r !== +from; r = prev[r]) rooms.unshift(r);
  const out = (R[from].exits || []).filter(e => e.to.includes(rooms[0])), free = out.filter(e => lock(e.lock, flag, keys) !== 1);
  return {rooms, shut: Math.floor(cost[to] / SHUT), exits: free.length ? free : out};
}

/* a direction on the map, whose top is +z */
function dir(dx, dz) { return ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'][Math.round((Math.atan2(dx, dz) + 2 * Math.PI) / (Math.PI / 4)) % 8]; }

/* how far the game is: [got, of] for the story's steps, the bosses, the items and the rooms, and all: their average, 100 only when
   everything is. areas: [name, rooms seen, rooms, items taken, items]. won: the last fight was won (only the ending says). Without the
   rooms' map: the story and the bosses only (items, rooms and all are null, areas empty). null while the flags aren't read */
function progress(M, flag, won) {
  if (flag(92) === null) return null;
  const n = {story: [0, STEPS.length], boss: [won ? 1 : 0, BOSSES.length + 1], items: [0, 0], rooms: [0, 0]}, areas = AREAS.map(a => [a[0], 0, 0, 0, 0]);
  STEPS.forEach(s => { if (s.f.every(f => flag(f) === true)) n.story[0]++; });
  BOSSES.forEach(b => { if (flag(b[0]) === true) n.boss[0]++; });
  if (!M || !M.rooms) { n.items = n.rooms = n.all = null; n.areas = []; return n; }
  for (const id in M.rooms) {
    const q = M.rooms[id], a = areas[AREAS.findIndex(a => +id >= a[1] && +id <= a[2])] || [0, 0, 0, 0, 0];
    n.rooms[1]++; a[2]++; if (q.seen != null && flag(q.seen) === true) { n.rooms[0]++; a[1]++; }
    for (const it of q.items) { n.items[1]++; a[4]++; if (flag(it.f) === true) { n.items[0]++; a[3]++; } }
  }
  const k = [n.story, n.boss, n.items, n.rooms];
  n.all = Math.floor(k.reduce((s, x) => s + x[0] / Math.max(1, x[1]), 0) / 4 * 100 + 1e-9);
  n.areas = areas;
  return n;
}

const api = {STEPS, ASIDE, BOSSES, AREAS, NAMES, LAST, FIGHTS, fight, area, name, done, at, lock, route, dir, progress};
if (typeof module !== 'undefined' && module.exports) module.exports = api;
G.KDGuide = api;
})(typeof window !== 'undefined' ? window : globalThis);
