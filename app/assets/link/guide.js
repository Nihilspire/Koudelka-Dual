/* The NEXT guide and the progress meter (0.14, Dual Playbook 05 "NEXT guide", "Progress or checklist").
   What's here: room, flag and item numbers, and our own words. Nothing of the game's: item names in the hints are {numbers}, filled in from
   the player's disc by the page, and the rooms with their doors come from the kit's map (kdmap.js).
   Where the numbers come from (RAM-MAP "Flags and story"): every flag is bit n of G+0x124, and each room's own script says where it is
   set and what waits for it. Up to 0.19 the order was checked by walking it from room to room; since 0.20 the whole story is played in this
   order by the rooms' own scripts, on the rooms' own floors (tests/guide/play_test.js): nothing in the hints is asked for before it can be
   had, every step's flags come of doing what it says, and STILL OPEN lists a thing when it can be had. guide_test.js has the rules.
   No page code in here, so Node can run it. */
(function (G) {
'use strict';

/* The way through the game, in order. r: the room to be in. f: the flags that say it's done (all of them). h: what to do.
   need: [flag, room, item, words] to have or have done first, in the order the way there passes them; the first one missing is where to go
   (item 0: none; words: what to do there, else it's the item to fetch). want: the same, but it can be done without (words: what it is).
   key: a flag that a door on the way sets by itself when you try it with the right key in the bag. soft: a flag that means you've gone past
   it, for a step that can be left behind (what's in ASIDE as well then stays under STILL OPEN).
   A save point works only once what guards it is beaten, and stepping on it starts that fight: no hint may say to save there first.
   What a player may have tried already must not make a hint wrong: where it can, the words go by how things stand now ({dolls}: hint) */
const STEPS = [
 {r: 1, f: [92], h: 'Something is loose where you climbed in. Fight it off, then see to the man at the west end. You won\'t be alone any more.'},
 {r: 7, f: [93], h: 'Go down through the house to its living room, and meet the two who live there.'},
 {r: 13, f: [94], h: 'From the kitchen, through the workshop, to the herb garden. What grows there fights back. Keep what it drops, then see to the man on the ground.'},
 {r: 14, f: [135], h: 'Back up through the hen house to the corridor above the main gate. Three of them come when you try the door at its west end.'},
 {r: 16, f: [96], h: 'On into the dungeon. Look into the jail off its corridor, and try the other door in there.'},
 {r: 17, f: [159], h: 'The red room behind the jail has the {123}, and someone who won\'t part with it.'},
 {r: 15, f: [157], h: 'Back in the dungeon\'s corridor, the {123} gets you down to the next floor.'},
 {r: 19, f: [137], want: [[236, 19, 105]], h: 'The priest\'s room, a floor down. Its save point is guarded, like most of them: save from the menu before you step on it. You will be fighting yourselves. Keep what they drop, and take the glass.'},
 {r: 20, f: [116], want: [[236, 19, 105]], h: 'On through the next door. There is no way round what happens there.'},
 {r: 24, f: [138], h: 'You are in the cells below now. Look at what lies in the southwest corner and at the bodies next to it, then try the bars at the north end. Their keeper stands between you and the way out.'},
 {r: 31, f: [139], h: 'Through the hallway and the tunnels, past the acid tank, to the shrine. The save point is guarded: save from the menu first. Keep what the guard drops.'},
 {r: 32, f: [102], h: 'The tunnel leads on to the storerooms.'},
 {r: 37, f: [119], want: [[256, 36, 131], [166, 36, 124], [255, 36, 121]],
  h: 'Up through the storerooms to the holy water. Search the warehouse on the way: what lies there is needed later. The save point is guarded. Win, then leave by the north door.'},
 {r: 39, f: [141, 103], h: 'Upstairs in the hall, someone would like you gone. He leaves the {110} and a piece of brown glass. Then see to him: the next door stays shut until you do.'},
 {r: 33, f: [309, 311], key: 163, want: [[165, 35, 0, 'A look at the pillar'], [164, 34, 130]],
  h: 'The {110} opens the locked door in the underground storeroom. Look closely at the box in there, and take the {127}. On your way down the stairs, look at the pillar, and at the wet wall a flight lower: the {130} is behind the plaster.'},
 {r: 7, f: [222], key: 155, need: [[167, 38, 0, 'Draw the bolt on the door in the storerooms\' hall. It leads back to the first house.']], want: [[224, 8, 133]],
  h: 'The {110} opens the living room of the first house again too. Take the {132} there, and the doll in the study next door.'},
 {r: 40, f: [169], need: [[165, 35, 0, 'Look at the pillar on the stairs below the warehouse. It has four marks.']],
  h: 'The room with the tiled floor, above the storerooms\' hall. Step on the eight marks you have seen: four on the box in the den, four on the pillar on the stairs. They lie side by side, and a step on any other puts them all out.'},
 {r: 46, f: [176], need: [[166, 36, 124]], h: 'The {124} fits the printing press, downstairs in the library.'},
 {r: 47, f: [180], need: [[164, 34, 130, 'The {130} is behind the wet plaster of the wall there.'], [256, 36, 131], [222, 7, 132]], h: 'The passage next to the press has three holes, each the size of a small statue.'},
 {r: 48, f: [104], h: 'The archives, behind that lock. The save point is guarded. Keep what the guard drops, then walk on to the east end.'},
 {r: 52, f: [270], want: [[267, 49, 128]], h: 'The hidden way behind the press leads on to the church. Pick up the {128} in it. The {126} lies in the passage along the church\'s left side.'},
 {r: 45, f: [175], h: 'The {126} belongs in the carving in the library\'s lower hall.'},
 {r: 43, f: [106], need: [[311, 33, 127]], h: 'The music room, up the stairs that carving was hiding. Let the {127} play, step on the floor to its tune, and go through the door that opens.'},
 {r: 53, f: [181], need: [[262, 44, 108], [261, 42, 107], [266, 47, 106], [236, 19, 105]],
  h: 'The window on the church\'s left side misses five pieces of glass. The brown one was left by the fight in the storerooms\' upper hall.'},
 {r: 54, f: [122], h: 'The nave. There is a crack in its wall: look through it.'},
 {r: 54, f: [123], soft: 38, h: 'Something moves behind you, and you meet it alone. You can run: the way on is the same, and it can be fought later.'},
 {r: 59, f: [192], soft: 101, need: [[188, 57, 98, 'Put {98} on its statue.'], [189, 57, 99, 'Put {99} on its statue.'],
   [190, 58, 97, 'Put {97} on its statue.'], [191, 59, 100, 'Put {100} on its statue.']],
  h: 'Four statues in the inner grounds miss their jewellery, and you have been collecting it from the things you beat. When all four have theirs, the way on opens and the fountain runs dry. Take what lies in it: you will want it at the very end.'},
 {r: 62, f: [118], h: 'Through the arbor to the guillotine room, and down its stairs. You won\'t stay below for long.'},
 {r: 61, f: [277], h: 'The door down is shut now. Something about the body in the guillotine room isn\'t right: search it for the {111}, and the door opens again.'},
 {r: 62, f: [101], want: [[194, 62, 103]], h: 'Down again. Try the door on the east side: someone is behind it. After that the west door lets you on.'},
 {r: 64, f: [143], h: 'Follow the corridor to the underground hall. Something big guards its save point.'},
 {r: 69, f: [107], want: [[284, 69, 134], [197, 69, 0, 'A prayer at the girl\'s grave']],
  h: 'Over the bridge to the graveyard. Pray at the saint\'s grave in the south: it opens the way back to the church. Before you leave, take the doll next to it, and pray at the girl\'s grave in the north.'},
 {r: 49, f: [105], want: [[267, 49, 128]], h: 'The way from the graveyard to the church is open now. Go through to the hidden way under the library: the others are there.'},
 {r: 26, f: [162], need: [[284, 69, 134], [224, 8, 133]],
  h: 'Two bodies in the dungeon\'s lowest hallway hold the {112}. Give them both dolls and they let it go. Without the dolls they fight, and nothing you do hurts them. The door it opens is right there.'},
 {r: 22, f: [145], want: [[170, 42, 120], [197, 69, 0, 'A prayer at her grave']],
  h: 'The girl\'s cell. One fight you can\'t avoid. If you have her mother\'s letter and have prayed at her grave, it is the only one.'},
 {r: 21, f: [161], h: 'The {111} opens the door at the far end of the passage outside her cell.'},
 {r: 72, f: [108], want: [[267, 49, 128], [200, 71, 118]],
  h: 'Past the gramophone, the room with the portraits. Play the {128} on your way: a drawer opens. The save point is guarded. When that is over, walk back to the middle of the room.'},
 {r: 73, f: [201], need: [[202, 74, 0, 'Read the scroll in the upper study. It names the place to look.'], [206, 75, 0, 'Look into the laboratory\'s hearth. There is a ladder.']], want: [[205, 75, 122]],
  h: 'The ladder in the laboratory\'s hearth leads down to a scale. {122} says 70, but her own 45 count too: set it to 25.'},
 {r: 77, f: [110], need: [[208, 76, 0, 'Move the statue in the bedroom.'], [267, 49, 128], [200, 71, 118, 'Play the {128} on the gramophone. The drawer that opens holds the {118}.']],
  h: 'The statue in the bedroom was hiding a library. Hear the old man out, leave, and come back in with the {118}: there is more.'},
 {r: 79, f: [209], h: 'Six dolls stand in the passage to the vestry. The lower four have to face each other: as they stand now, move {dolls}. You will hear a lock when it\'s right.'},
 {r: 83, f: [148], h: 'The chapel, past the vestry\'s entrance. The save point is guarded.'},
 {r: 81, f: [112], h: 'Back at the vestry\'s entrance, there is a plan.'},
 {r: 75, f: [111], need: [[204, 75, 101], [246, 29, 102, 'Fill the {101} at the tank.']], h: 'The plan needs acid. Take the {101} from the laboratory, fill it at the tank in the tunnels, and bring it back up.'},
 {r: 81, f: [124], h: 'Take it to the vestry\'s entrance and set it down at the west end, behind the fence. Then go through where the wall was.'},
 {r: 84, f: [217], want: [[255, 36, 121]], h: 'The church\'s sanctuary. The organ has four keys that still work, and the {121} has their order. In the list you choose from it is the third, the second, the first, the fourth.'},
 {r: 85, f: [126], key: 125, need: [[168, 38, 125]], want: [[192, 59, 96]],
  h: 'Walk up to where the casket stood: below it is the cauldron. What goes in is {125}, hidden in the storerooms\' hall. There is no way back after this. Finish what is STILL OPEN first, and have the {96} from the fountain.'},
 {r: 86, f: [149], soft: 85, h: 'Out onto the church\'s wall. It is overgrown, and it fights.'},
 {r: 87, f: [150], soft: 87, h: 'Higher up the wall there is one more of them, and it is the last.'},
 {r: 89, f: [89], h: 'The bell tower. Don\'t go in without the {96}: the story ends there, badly. If you don\'t have it, a fight on the last stretch of wall leaves you one. If you do, that same spot is a place to save.'},
 {r: 90, f: [151], h: 'She is waiting on the next floor of the tower.'},
 {r: 91, f: [152], h: 'And on the one above it.'},
 {r: 92, f: [129], h: 'The top. This is the last fight. Winning it and losing it are two different endings.'}
];

/* what the story doesn't need and can be left behind, in the order in which it opens up: [flag that says it's done, room, item (0 none), flag that has to be
   set first (0 none), words, flag after which it no longer matters (left out: none)] */
const ASIDE = [
 [310, 0, 113, 92, 'The attic of the first house has a map.'],
 [158, 16, 115, 137, 'The chest in the jail has a lock with four numbers. The window in the priest\'s room shows them once the {105} is in it.'],
 [170, 42, 120, 181, 'The safe in the library\'s office opens, now that you have seen the church\'s window whole. In it is a letter that belongs to the girl in the cell.'],
 [192, 59, 96, 187, 'The fountain in the inner grounds has run dry. Take what lies in it: you will want it at the very end.'],
 [195, 65, 103, 143, 'The statue in the corridor below the graveyard is thirsty, and the bloodstained room has the {103}. What it opens will give you hints.'],
 [197, 69, 0, 143, 'Pray at the girl\'s grave, in the north of the graveyard. Together with her mother\'s letter it spares you a fight.', 145],
 [144, 54, 0, 105, 'The thing in the nave is still there. With the others along it can be beaten: go in from the inner grounds.'],
 [193, 60, 92, 144, 'With the thing in the nave gone, the inner grounds\' main gate has a weapon worth the walk.'],
 [216, 82, 91, 209, 'Light the candles in the confessional, and see what the dark was hiding. The {136} for them is hidden in the ruins before the vestry.']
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

/* the rooms, in our words, each its own (the game names 30 of its 92 on screen; those captions come from the disc, kdmap.js's cap). NEXT shows
   the name without a tap, so it gives nothing away. There is no room 51 */
const NAMES = ['ATTIC', 'GRAIN STORE', 'STRAW STORE', 'LADDER ROOM', 'STAIRCASE', 'PASSAGE', 'HOUSE STAIRS', 'LIVING ROOM', 'STUDY', 'KITCHEN', 'WORKSHOP', 'WELL',
 'HEN HOUSE', 'HERB GARDEN', 'GATE CORRIDOR', 'DUNGEON CORRIDOR', 'JAIL', 'RED ROOM', 'LOWER CORRIDOR', 'PRIEST\'S ROOM', 'JUNK ROOM', 'CELL PASSAGE', 'THE GIRL\'S CELL', 'UPPER STAIRS',
 'CELLS', 'TORTURE CHAMBER', 'LOWEST HALLWAY', 'LOWER STAIRS', 'NORTH TUNNEL', 'ACID TANK', 'SOUTH TUNNEL', 'SHRINE', 'STOREROOM', 'THE DEN', 'STOREROOM STAIRS', 'PILLAR STAIRS',
 'WAREHOUSE', 'HOLY WATER', 'STOREROOMS\' HALL', 'UPPER HALL', 'TILED ROOM', 'UPPER LIBRARY', 'OFFICE', 'MUSIC ROOM', 'COFFIN ROOM', 'LOWER LIBRARY', 'PRINTING PRESS', 'STATUE PASSAGE',
 'ARCHIVES', 'HIDDEN WAY', 'THREE-WAY HALL', '', 'LEFT SIDE PASSAGE', 'GLASS WINDOW ROOM', 'NAVE', 'CHURCH DOOR', 'ARBOR', 'QUARTERS\' DOOR', 'TWIN STATUE', 'FOUNTAIN',
 'MAIN GATE', 'GUILLOTINE ROOM', 'BLOODSTAINED ROOM', 'EAST CORRIDOR', 'UNDERGROUND HALL', 'SOUTH CORRIDOR', 'BRIDGE', 'ALTAR', 'GRAVEYARD GATE', 'GRAVES', 'ENTRANCE HALL', 'GRAMOPHONE ROOM',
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

/* Three doors have no lock in their rooms' scripts, but the floor in front of them can't be walked on until a flag is set (routine 140):
   [room, the room behind, flag]. mend puts them on the kit's map as locks like the others, once: the way and the map's red doors know them then.
   DEAD: a door that lets you through, but into the half of the next room that such a floor cuts off: the way counts it as shut, the map doesn't.
   HALVES: until then the leader's own place in that room says which of its doors they can get to: [room, flag, the z the floor lies at] */
const FLOORS = [[50, 68, 107], [56, 61, 187], [65, 67, 195]], DEAD = [[68, 50, 107]], HALVES = [[50, 107, -2300]];
function mend(M) {
  const exits = r => (M && M.rooms && M.rooms[r] || {}).exits || [], put = (l, k) => l.forEach(([r, to, f]) => exits(r).forEach(e => { if (!e[k] && e.to.includes(to)) e[k] = {open: [[[f, true]]]}; }));
  put(FLOORS, 'lock'); put(DEAD, 'dead'); HALVES.forEach(([r, f, z]) => exits(r).forEach(e => { if (e.at) e.half = [f, z]; })); return M;
}
/* which half the leader is in (pos: {x, z}): 1 or 2, 0 where a room isn't cut in two now */
function half(room, flag, pos) { const h = HALVES.find(h => h[0] === +room); return h && pos && flag(h[1]) === false ? pos.z < h[2] ? 1 : 2 : 0; }

/* a door now: 1 shut, 0 open or no lock, -1 not read. keys: flags taken as set (a key in the bag opens its door by itself) */
function lock(l, flag, keys) {
  if (!l) return 0;
  let unk = false;
  const open = l.open.some(set => set.every(c => { const v = keys && keys.includes(c[0]) ? true : flag(c[0]); if (v === null) unk = true; return v === c[1]; }));
  return open ? 0 : unk ? -1 : 1;
}

/* a door of the room the leader is in, as they can take it from where they stand (pos: {x, z}; left out for a room further on): 1 shut, or in the
   other half, 0 open, -1 not read */
function door(e, flag, pos, keys) {
  if (pos && e.half && flag(e.half[0]) === false) return (e.at[1] < e.half[1]) === (pos.z < e.half[1]) ? 0 : 1;
  return lock(e.lock, flag, keys);
}

/* a step's hint as things stand now; the items' numbers stay in it for the page to fill in. {dolls}: which of the four in room 79 to move. Each has a
   flag (210 to 213); every move turns one round for good, also through a door. Nobody has touched them while 330 isn't set: the second and the
   fourth stand as if theirs were. They are right with the first two set and the others not */
function hint(st, flag) {
  return st.h.replace('{dolls}', () => { const l = ['first', 'second', 'third', 'fourth'].filter((_, i) => (flag(330) === true ? flag(210 + i) === true : i % 2 === 1) !== i < 2).map(x => 'the ' + x), last = l.pop() || 'the first twice';
    return l.length ? l.join(', ') + ' and ' + last : last; });
}

/* the way from one room to another through the map's doors, as few rooms as it can, round doors that are shut now if there's any other
   way. An exit without a place on the floor (at: null) is a leftover of the scripts that nobody can take: out on the church's wall and in the
   bell tower those are the only ways back. pos: where the leader is in the first room (door). -> {rooms: [ids after the first], shut: how many
   of its doors are shut, exits: the doors out of this room that start it} or null */
function route(M, flag, from, to, keys, pos) {
  const R = M && M.rooms; if (!R || !R[from] || !R[to]) return null;
  if (from === to) return {rooms: [], shut: 0, exits: []};
  const SHUT = 100, cost = {}, prev = {}, open = new Set([+from]), shut = (e, r) => door(e, flag, +r === +from ? pos : null, keys) === 1 || lock(e.dead, flag, keys) === 1; cost[from] = 0;
  while (open.size) {
    let r = null; for (const x of open) if (r === null || cost[x] < cost[r]) r = x;
    open.delete(r); if (r === +to) break;
    for (const e of R[r].exits || []) { if (e.at === null) continue; const c = cost[r] + 1 + (shut(e, r) ? SHUT : 0);
      for (const t of e.to) if (R[t] && (cost[t] === undefined || c < cost[t])) { cost[t] = c; prev[t] = r; open.add(+t); } }
  }
  if (cost[to] === undefined) return null;
  const rooms = []; for (let r = +to; r !== +from; r = prev[r]) rooms.unshift(r);
  const out = (R[from].exits || []).filter(e => e.at !== null && e.to.includes(rooms[0])), free = out.filter(e => !shut(e, from));
  return {rooms, shut: Math.floor(cost[to] / SHUT), exits: free.length ? free : out};
}

/* STILL OPEN from this room (pos: the leader's place in it): what's in ASIDE, not done, its time come and not over, and not what NEXT is about
   just now. In ASIDE's order, those a way leads to now first; shut: only through a door that's shut for now. What no way leads to any more is
   left out; without the map that's everything once the cauldron is behind you (126). -> [{i, flag, room, item, h, way, shut}] */
function waits(M, flag, here, pos) {
  const a = at(flag); if (!a) return [];
  const now = a.step ? a.step.f.concat((a.step.need || []).map(x => x[0])) : [], map = !!(M && M.rooms && M.rooms[here]);
  const l = ASIDE.map(([f, room, item, gate, h, end], i) => ({i, flag: f, room, item, h, way: map ? route(M, flag, here, room, [f], pos) : null, gate, end}))
    .filter(x => flag(x.flag) !== true && (!x.gate || flag(x.gate) === true) && !(x.end && flag(x.end) === true) && !now.includes(x.flag) && (map ? !!x.way : flag(126) !== true));
  l.forEach(x => { x.shut = !!x.way && x.way.shut > 0; delete x.gate; delete x.end; });
  return l.filter(x => !x.shut).concat(l.filter(x => x.shut));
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

const api = {STEPS, ASIDE, BOSSES, AREAS, NAMES, LAST, FIGHTS, FLOORS, DEAD, HALVES, fight, area, name, done, at, hint, mend, half, lock, door, route, waits, dir, progress};
if (typeof module !== 'undefined' && module.exports) module.exports = api;
G.KDGuide = api;
})(typeof window !== 'undefined' ? window : globalThis);
