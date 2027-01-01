# Koudelka (USA): RAM / disc map used by Koudelka Dual

Started 2026-12-08, before the rebuild. **Read back in the driver on 2026-12-09** (Koudelka Dual 0.2's
`tests/drive.c`) from three states: a new game on Disc 1 (its first, scripted battle), and the user's two saves
loaded through the game's own CONTINUE (save 2 on Disc 3, save 1 on Disc 4). Rows marked T came back right in all
three where they apply. `tests/scripts/kd_load_save.py` makes the save states and `tests/scripts/kd_ramcheck.py`
prints every row below from one; see "Driver read-back". Every row says where it came from; the confidence column says
how far it's been checked. The old Link page and RetroAchievements' notes, made apart, agree wherever they overlap
(see "Pointer paths").

**2026-12-24 (0.14):** the scenes, the three endings, the doors, the leader's state, the script engine, the story flags,
the monsters of each room, the pace and the title's timing. "Code" there means the game's own program, disassembled from
Disc 1's RAM; "live" means played in the driver (`tests/scripts/kd_walk.py` walks the leader through doors and fights,
from the user's two saves to all three endings).

## Discs

Four discs, USA, in the project folder as `.chd` (CHD v5, **compressed with cdzs (Zstandard)**, cdzl and cdfl; one
data track each).

| Disc | Game ID | File | CHD SHA1 (whole) | rcheevos hash | RA game |
|---|---|---|---|---|---|
| 1 | SLUS-01051 | `Koudelka (USA) (Disc 1).chd` | `367ccd3b57abb8f42ca37451ddc6d06f4037a2b0` | `5b5b52b6b96e0a0332d5847ef01dcb93` | 11369 |
| 2 | SLUS-01100 | `Koudelka (USA) (Disc 2).chd` | `c0c6725fb0986a5ca23668904c645d140554863b` | `0519941953534ff6b4fabe0839046dbd` | 11369 |
| 3 | SLUS-01101 | `Koudelka (USA) (Disc 3).chd` | `ba1513d832be5a6dfd73af95400a37a6f7e43513` | `f2c124961ad4a86863f49d519d3752c1` | 11369 |
| 4 | SLUS-01102 | `Koudelka (USA) (Disc 4).chd` | `b0b554954a4e5283cd596d0d7cc700b310d33d82` | `2fb9963960b3671050ab3dedd992a805` | 11369 |

- Game IDs: from the old porting guide (Xenogears Dual's `docs/porting-a-dual-app.md`, "Koudelka specifics"). It
  says the discs boot on the built-in (HLE) BIOS.
- rcheevos hashes: Xenogears Dual's `app/assets/menu/rahash.js` (checked there against rcheevos' C) on a `.bin` made
  by `chdman extractcd`, 2026-12-08. RA's `r=gameid` and `r=hashlibrary&c=12` both put all four under game 11369
  (Disc 4's first `r=gameid` answered 0; asked again, 11369). RA links four more hashes to 11369, other releases.
- **cdzs:** Xenogears Dual's and Xenogears Link's `chd.js` refuse these files ("cdzs codec, which cannot be read
  here"). **Azure Dreams Link's `app/chd.js` + `app/zstd.js` read them:** with that reader in front, Xenogears Dual's
  `rahash.js` gave all four hashes above straight from the `.chd` files (2026-12-08, about 30 ms a disc). Use that pair
  in the rebuild (Playbook 03, "Zstandard CHD", says the same of Alundra's).

**Where things are on Disc 1** (sectors of 2048 bytes, from its ISO 9660 tree; 244,392 in all): `SYSTEM.CNF` 23, `SLUS_010.51` 100-431,
`BIN/` 801-2202, `MONSTER/` 2203-23318, `EFFECT/` from 30005, `DATA/` 50001, `MDT/` 50133-77382, `BDT/` 77383, `MODEL/` 81295, `MENU/`
82535-87507, `BGM/` 87509, `MOTION/` 93462-106862, `MOVIE/` its folder at 106862 and `SC00.STR` from 106863. Room files, menus, monsters and
`SC00.STR` sit at the same sectors on all four discs. The movies, in seconds: Disc 1 SC00 95, SC01 172, SC02 44, SC03 22; Disc 2 SC00, SC04 24, SC05
60, SC06 77, SC07 47, SC08 30, SC09 77; Disc 3 SC00, SC10 217, SC11 97; Disc 4 SC00, SC12 14, SC13 26, SC14 54, SC15 48, SC16 65, SC17 20,
SC18 39, SC19 106, SC20 185. The story's movie *n* is `SCnn` (its number and its room's disc fit for all 20, and the game's own sound says so for the 14 that could be asked for: "Which movie or scene", below).

Address space: PlayStation main RAM, 2 MB at `0x80000000`-`0x801FFFFF`. RetroAchievements' notes number it from 0
(`0x0afa58` is `0x800AFA58`); this file always writes the full `0x80......` address. Numbers are hex unless said.

**Where these come from.**
1. **Koudelka Link 1.2's page, as Koudelka Dual 0.1 shipped it** (recovered from the source zip on 2026-12-08:
   `..\Recovered\Koudelka Dual source 2026-10-22\koudelka\assets\link\index.html`; see
   `docs/recovery-2026-12-08.md`). It follows pointers from four roots; its comment says the paths came from a
   `koudelka_ram_map.md` that didn't survive. Rows from it are labelled C. Before the zip, only the old porting
   guide's two roots were known.
2. **RetroAchievements' code notes** for the game, pasted into `..\Ram Addresses.txt` on 2026-11-21 (240 notes, most
   signed "valts"). The full value tables (enemy types, item IDs, room list, every flag bit's meaning) are there; this
   map gives their layout and points at it rather than copying 600 lines.
3. libretro's cheat database (`Koudelka (World) (Game Buster).cht`): two instruction patches, under "Code".

**Confidence:**

| Label | Meaning |
|---|---|
| L | Seen live: on the user's device or real game |
| T | Tested: read back in the driver and matched the game |
| t | Tested in part |
| C | Code: the app read it (Koudelka Dual 0.1 / Link) or disassembly shows it, with no test comparing the value |
| N | From RetroAchievements' code notes. Not tested here |
| D | Derived here from notes that agree with each other (a stride, a record layout). Not tested here |
| ? | Guess, with the reason |

## Game modes

| Address | Size | Value | Meaning | Conf | How established |
|---|---|---|---|---|---|
| `0x800AF470` | 32 | pointer, `0x801F1590` | Root "A": points at the game's mode object (below, "Pointer paths") | T | Old page; old porting guide. Driver: the same value from about frame 240 after power-on, in every state |
| A+0x368 | 32 | `0xFFFFFFFF` at power-on, 0 title (and the opening movie), 1 field, 2 battle, 3 a movie, 4 a story scene, 5 the end | Scene | T | Old page (`scene`); old porting guide. Code: the switcher `0x8007A1F4(A, scene)` sets it, and A+0x398 = 1. Live: all six ("Scenes" below). Until 0.14 this row called 3 "the opening movie": that one plays in scene 0; 3 is any movie the story starts |
| A+0x374 | 32 | the scene before | Old scene | T | Code (the same switcher). Live: 1 in a fight that came from the field, 2 after it |
| A+0x398 | 32 | 0 at power-on, 1 while a **scene** loads, 2 otherwise | Loading | T | Old page (`load`); 0.9: Link's quiet screen while it is 1. Live: 120-132 frames into a battle, about 110 back to the field, about 680 into the end. **A door never sets it** ("A room changes") |
| A+0x334 | 32 | in scene 3 the movie's number **+ 1**, in scene 4 the story scene's number | Which movie or scene | T | Code (routines 95 and 97). Live: 17 to 21 and 22 on the way through the endings. It keeps its value afterwards, through rooms and fights. **Number *n* plays `MOVIE/SCnn.STR`, scene *n* `MOVIE/SCnn_0.MCF`:** 30 of the 41 asked for in the running game, 2027-01-01 (movies 1 to 3 and 10 to 20, scenes 1 to 8, 10, 14 and 16 to 21), the sound it then makes held against all 42 files: alike 0.81 to 0.999 to the one of that number, the next best always clearly lower (`tools/subs/films_test.py`). Disc 2's eleven (movies 4 to 9, scenes 9, 11, 12, 13, 15) couldn't be asked: there is no state from Disc 2, and with that disc in the drive of a state from Disc 1 the film doesn't start. Their rooms lie in the story where the numbers say |
| A+0x3AC | 32 | 3 after a movie, 4 after a story scene | What ended last | T | Code; live. Set 18 frames before the movie's scene begins. Keeps its value too |
| A+0x338 | 32 | in scene 5: 0 the game is over, 1 the story is finished | Which end | T | Code (routine 98); live, both |
| A+0x33C | 32 | 1 in a battle a room's script started, 0 otherwise | Scripted battle | T | Old page; code (A+0x344 = 1 with it); live: 1 in the fights of rooms 1, 90, 91 and 92, 0 in random ones |
| `0x800B4DD0` | 32 | pointer, `0x801D92CC` | Root "G": points at the saved game's block (party size, play time, flags, inventory) | T | Old page; the value from three RA matches ("Pointer paths"); driver, every state |
| `0x800AC734` | 32 | `0x00F001E0` in movies, `0x00F00140` otherwise | Movie playing | T | RA note. Driver: `0x00F001E0` during the opening movie and the title's attract loop, `0x00F00140` from the title menu on; live in movies 1 to 3 and 10 to 20. It comes 11 to 52 frames after A+0x398 is 2 |
| `0x800B6AE4` | 16 | 1 on, 15 a second | A movie's picture number: where the movie is | T | Live, 2027-01-01: nine memory dumps 40 frames apart in the opening, movie 19 and movie 20 (up by 10 each time, the same address in all three). Against movie 19's sound off the disc: picture *n* is at second (*n* - 1) / 15 of it, within 0.08 s over 30 seconds; the same in all 14 movies asked for, 14.98 to 15.02 a second. **The last film's number stays in it until the next one's first picture is up:** movie 19: loaded (A+0x398 2) at frame 22, the word above at 34, the old number until 74, then 1, 2 and so on, one every 4 frames; movie 20: 42, 53, 95; the opening from power-on: 376, 428, 456. So it says nothing until it has been seen to run (`Subs.look`) |
| `0x800B1A48` | 16 | 1 on, 15 a second | A story scene's picture number (not the credits') | T | Live, 2027-01-01, in 16 of the 21 (1 to 8, 10, 14, 16 to 21): up by 50 in 200 frames; the sound in the scene's file starts with picture 1, within 0.08 s in all of them. The old number stays here too, and then 0 and 1 stand for a while before it runs, one every 4 frames: scene 20 loaded at frame 72, the old number until 331, 1 from 332 to 358, 2 at 359; scene 1: loaded at 248 with 0, 1 at 252, 2 at 292; scene 16: 0 at 296, 1 at 300, 2 at 336. `0x800B1A40` and `0x800B1A44` go up by 4 a frame |
| `0x800CCAA4` | | `0xFF` in movies | Movie playing | N | RA note |
| `0x800CCAB0`-`0x800CCABF` | | | Graphics buffers that hold a movie's last frames | N | RA note |
| `0x800AE630` | 8 | 0 none; 1 the options screen, the save list, a message window, the game's own menu just opened with TRIANGLE (2 frames after the press; the picture is dark at 8, the menu there at 94); 2 CONTINUE's card prompt, the load confirmation, a page of the menu; 3 the menu opened over a message | How many menus deep (a level, not bits) | T | RA note; driver. A+0x4C0 tells a message from the rest |
| A+0x4C0 | 32 | a pointer while a message window is up, 0 otherwise | Message window | T | Code (routine 60). Live: set with menus 1 for every message (after a load, on arriving, at a save point, at an altar), 0 in the game's own menu and on the save screens |
| `0x800B4C58` | 8 | 0; 1 once CONTINUE has read the card; 2 while a loaded save waits for its disc and the wrong one is in | The memory card has been accessed | T | RA note; driver. Back to 0 in the field |
| `0x801F1AF8` (A+0x568) | 32 | 0 battle, 1 boss, 2 Elaine, 3 Elaine's last form | Battle music playing | T | RA note. Live: 0 in a random fight, 1 in the first one, 2 in rooms 90 and 91, 3 in room 92. A+0x564 is the number the room's script asked for (routine 146): 0 where the game picks 1 by itself |
| `0x801FF91E` | | bit 3 clear while START is held | Pad input | N | RA note |

**In play =** scene == 1, no menu open (`0x800AE630` == 0), no movie (`0x800AC734` != `0x00F001E0`) and A+0x398 not 1. The
driver walked the party only in that state; with a message open (menus 1) the pad does nothing but answer it. In play the
leader can still be held: "The leader held". START, SELECT, L1 and R1 do nothing in play.

### Scenes
How the game goes from one to the next (live, 2026-12-24; frames at 60 a second):
- **A random battle:** scene 1 to 2 with A+0x374 = 1 and A+0x398 1 for 120-132 frames; after it scene 1, A+0x374 = 2, A+0x398 1
  for about 110. The steps to the next one start again then.
- **A movie in the story:** the script's call sets A+0x334 (number + 1) and A+0x3AC (3) at once, 18 frames before scene 3 and
  A+0x398 1. Afterwards the field's scene comes back for about 330 frames (the same room, A+0x398 1 then 2, the leader's state
  2) before a new room.
- **After the new game's first fight** room 1 puts up two windows by itself (menus 1, then 2); CROSS closes each, the picture fades and the leader stands at (1200, -400). Zone 144 is
  where the room's script asks for story scene 1 (live, 2027-01-01, from `newgame.state`).
- **A battle's result** (code, `0x8007CCDC`-`0x8007CE60`): 0 lost, 1 won, 2 got away. Rooms 26, 54 and 88 have a branch for 2;
  every other scripted fight ends the game on anything but 1; the last one (room 92) plays movie 19 on 1 and 20 on anything else.
- **Won by poke:** every enemy's HP at 0 wins, within about 1,000 frames, but only once a turn has passed (alone in the first
  battle, Koudelka has to act). In the first second of the new game's first battle (under about 90 frames) it freezes the
  game instead: the frame counter stands still for good. From 120 frames on, or with 1 HP from the start, it plays on. No hit can
  do that, and ENEMIES AT 1 HP leaves 1.

**The three endings, played live** (the end card's signals, `app/assets/link/ending.js`):

| Ending | Order |
|---|---|
| The last battle won | scene 3 with A+0x334 19 (movie 18, before the fight), scene 2, scene 3 with 20 (movie 19; the scene and the number change together), scene 4 with 22 and A+0x3AC 4 (the game's credits, coloured letters on black: the cast for about 1,560 frames, then the staff; 19,760 frames in all, 5.5 minutes, measured again on 2026-12-31 from `end_won`, 13,000 here until then; no button cuts them short), scene 5 with A+0x338 1 (A+0x398 1 for about 680 frames, menus 1 at 750) |
| The last battle lost | the same, with 21 (movie 20) in place of 20 |
| Room 89 left without the Pendant (item 96) | room 89's message, A+0x334 18 and A+0x3AC 3, scene 3 (movie 17), scene 5 with A+0x338 0, menus 1 |

Scene 5 is a still picture that stays for good whatever is pressed: only a reset gets out. The field's scene never comes back
between them.

### A room changes
A+0x398 stays 2 through a door. **u32 `0x800AF410` is the door's own state** (T: read every frame through the doors 83 to 81, 81 to 83 and
89 to 88, and the steps inside rooms):
0 in play; 1 a trigger zone is being counted (also short spells of 2-25 frames while the leader walks free); 3 a door
opening; 4 the picture fades out; 5 the new room's number goes into P+0x14C; 6 the new picture fades in; then 0. About 116 frames
from 83 to 81. The step to the next part of the same room (zones 16-19) is some 82 frames: 50 of walking with the picture up, 4
and 6 with about half a second dark. Ledges and stairs (zones 64-95, 144-146) set nothing; arriving in room 88 the leader climbs
by itself for 100 frames.

### The leader held
**P+0x1A4 (32 bits) is the leader's state** (T: code, the zone handler `0x8007D02C`, whose answer from the room's script picks 1
to 4, the freeing at `0x8007D744` (routine 16) and the field's pad handler `0x80078FF0`; live through doors, messages and events):

| Value | Meaning |
|---|---|
| 0 | Free |
| 1 | The step to the next part of the same room |
| 2, 3 | A door or an event; 2 also after a movie and while an arrival's message is up |
| 4 | An event; freeing the leader sets P+0x1AC = 1 |
| 5 | Going to a room with P+0x1AC set |
| 6 | An event |

Link's quiet screen comes up while it is 2 or more, or while a message is up (menus 1 with A+0x4C0 set), for two polls running;
not for 1, nor for the game's own menu or the save screens (`tests/scripts/link_quiet_test.py`). A message that opens on
arriving needs CROSS, and only takes it once its words are out.

### Power-on and the title
Disc 1, blank card, nothing pressed (live, 2026-12-24): the pointer A is set at frame 214; scene 0 loads from 311 to 376; the opening
movie plays from 428 (7.1 s) to 6110; **the title is silent**, stays 961 frames (16 s), and the movie plays again. START at 1400
skips it (title at 1408), and with nothing pressed it is back after 957 frames; a second START on the title stops the loop. NEW GAME:
scene 1, room 1 about 1,890 frames later, movie 1 at 2,180, the first battle from 2,370.

### Pace
The game draws 30 pictures a second and its frame counter (`0x800A4540`) goes up by exactly one a frame at every emulated clock, so a
faster clock can't make it run fast: it only leaves fewer pictures late. In the field no clock made a difference. In
fights (driver, 2,400 frames, about 1,160 pictures; states loaded with their disc in place), late pictures by the core's clock option:

| | auto | 65 | 75 | 100 |
|---|---|---|---|---|
| The last battle | 48 | 33 | 16 | 10 |
| A random battle, party of three | 24 | 21 | 8 | 14 |

NO SLOWDOWN (`Emu.FAST_CLOCK`) is 75, on in battles only (scene 2, A+0x398 not 1). Changed in the middle of a battle: no frame longer than
usual, the game's counter 1,948 for 1,948 frames; a state saved at 75 loads at auto with the same RAM and plays on.
`tests/emu/run.sh` has the rules.

## Pointer paths (the old Link page)

The old page never used a fixed address for game data: it followed pointers, and only trusted one that lands in
`0x80010000`-`0x801FFFFF`. Write `[x]` for "the 32-bit pointer stored at x".

| Name | Path | What it is | Driver, 2026-12-09 |
|---|---|---|---|
| A | `[0x800AF470]` | Mode object: scene, loading, and the next two | `0x801F1590` in all three states |
| P | `[A+0x328]` | Field object: the party, room, screen | `0x801FECC4` in all three (so RA's room at `0x801FECCC` is P+8) |
| BM | `[A+0x32C]` | Battle manager | `0x80172390` in the new game's battle, 0 in the field |
| G | `[0x800B4DD0]` | Saved-game block | `0x801D92CC` in all three |
| character *i* | `[P+0xC0+4i]`, *i* = 0 to 2 | The party in order; *i* = 0 is the leader. Its id at +0x404: 0 Koudelka, 1 Edward, 2 James | Koudelka `0x801D0FB8`, Edward `0x801CF5C0`, James `0x801CDBC8` in all three, ids right. In the new game all three are set though only Koudelka is in the party (G+0x1FB = 1): use the party size, not the pointers |
| enemy *i* | `[0x800AFA58+4i]`, *i* = 0 to 2 | Same root as RA's enemy notes | Enemy 0 `0x80171890` in the new game's battle |
| level-up screen | `[A+0x358]` | While the field shows it | `0x801923F0` after a won random fight (2026-12-25) |
| player transform | `[leader+0x1B8]` | Position (x +0x34, y +0x38, z +0x3C; y grows downwards) and facing (Map) | `0x801D2468` in the new game, `0x801B7F80` after both loads: it moves, so follow the pointer. Writing x, y and z there moves the leader (2026-12-24) |

`0x800AFA64` ("PLAYER") is named among the page's roots but never read.

**Where the page and RetroAchievements' notes meet** (D: arithmetic on two independent sources; a driver read is
still needed):

| RA note | Old page | So |
|---|---|---|
| Koudelka's record `0x801D13C8`: HP +0x00, max HP +0x02, MP +0x10, max MP +0x12, attributes +0x14, ability points +0x2C, level +0x67, weapon +0x140, proficiencies +0x150 and +0x168 | character +0x410, +0x412, +0x420, +0x422, +0x424, +0x43C, +0x477, +0x550, +0x560, +0x578 | **RA's record = character + 0x410.** Every one of the ten fields agrees |
| Steps to the next battle `0x801D11D0` | leader +0x218 | Koudelka's character object is `0x801D0FB8` (+0x218 and +0x410 both land on RA's addresses) |
| Room-mapped bits from `0x801D93F0` | flags at G+0x124 (128 bytes) | G = `0x801D92CC` |
| Inventory slot 1 at `0x801D9508`, `0x94` apart | slot *k* at G+0x224+*k*·0x94, its type at +0x18 | G = `0x801D92CC` (RA's slot starts 0x18 into the page's) |
| Play time `0x801D9490` | G+0x1C4 | G = `0x801D92CC` |

Three separate matches give the same G. **The driver confirms it (T):** A, P, G and the three character objects
held the same addresses in a new game on Disc 1 and after loads on Discs 3 and 4, and every RA fixed address in the
table above read the same value as the page's path to it. The transform is the one pointer that moved. The rebuild
can follow the page's pointers (they cost nothing and survive a surprise) with the fixed addresses as the check.

## Party

Three characters, one record each, **`0x19F8` bytes apart** (James, then Edward, then Koudelka). Every per-character
RA note fits this layout at the same offsets for all three (D). **Driver (T):** each record is its character object +
0x410 at these addresses in all three states. HP, MP, level, attributes and ability points read sensibly: level 1 with
HP 169/256/225 in the new game, levels 58 to 62 in the saves. **Max HP passes 9,999** (10,404, 10,201, 10,000 and 8,649 seen: all
perfect squares), so show five digits. Max MP 250, 202 and 640.

| Character | Record at |
|---|---|
| James | `0x801CDFD8` |
| Edward | `0x801CF9D0` |
| Koudelka | `0x801D13C8` |

| Offset | Size | Meaning | Conf | How established |
|---|---|---|---|---|
| +0x00 | 16 | HP | T | RA notes, all three; driver |
| +0x02 | 16 | Max HP | T | RA notes, all three; driver |
| +0x10 | 16 | MP | T | RA notes, all three; driver (178 of 250 in save 1) |
| +0x12 | 16 | Max MP | T | RA notes, all three; driver |
| +0x14 to +0x1B | 8 each | Attributes: STR VIT AGL DEX PIE MND INT LUC (max 99) | t | RA notes, all three; driver: in range, Edward's STR 99 |
| +0x2C to +0x33 | 8 each | Ability points, same order: attribute plus equipment bonuses | t | RA notes, all three; driver: equal to the attributes for Edward and James before they join, above them with equipment |
| +0x67 | 8 | Level | T | RA note (Koudelka only); driver, all three |
| +0x140 | 32 | Equipped weapon (a pointer) | T | RA notes, all three; driver: the first of the four equipment pointers below |
| +0x150 to +0x163 | 16 each | Weapon proficiency: bare hands/knuckles, clubs, knives, one-handed swords, two-handed swords, axes, spears, gloves, rifles/shotguns/crossbows, pistols | N | RA notes, all three |
| +0x168 to +0x185 | 16 each | Spell proficiency: Heal, Fortify STR VIT AGL DEX PIE MND INT LUC, Revive, Flare, Geyser, Tornado, Megalith, Reflect. Another order than the learned bits' (below) | T | RA notes, all three; driver, 2026-12-30: 14 of the 15 rose as Koudelka cast them |

These offsets are from RA's record start. The old page reads the same fields from the character object, 0x410
earlier, and a few more (C, offsets from the character object; the matching record offset in brackets):

| Character + | Size | Meaning (the page's name) |
|---|---|---|
| +0x10C | 8 | Random battles held (`hold`); leader only |
| +0x146 | text | **Name**, ASCII ended by a 0. Driver, 2026-12-09 (T): Koudelka, Edward and James at their objects' +0x146 in the new game and both saves; the Link page reads it. The program also keeps the three names at `0x8001705C`, `0x80017068`, `0x80017070` |
| +0x1B8 | 32 | Pointer to the transform (Map). Driver: it changes between a new game and a load |
| +0x218 | 32 signed | Steps to the next random battle (leader); RA's `0x801D11D0` for Koudelka. Driver (T): equal, 796 right after each load, and one less for every frame the party walks |
| +0x404 | 8 | Character id: 0 Koudelka, 1 Edward, 2 James. Enemies: type, as RA's +0x404 |
| +0x462 [+0x52] | 16 × 5 | Affinities (`aff`); the page's element list is Fire, Water, Earth, Wind, Light, Dark, HP Drain, MP Drain |
| +0x46D [+0x5D] | 8 | Status (`st`) |
| +0x4BC, +0x4C4, +0x4C6, +0x4CA | | Battle: slot, on the grid, grid x, grid y |
| +0x546 [+0x136] | 16 | Experience an enemy gives (`xp`) |
| +0x54C [+0x13C] | 32 | Experience (driver: 0 at level 1, 334,654 to 379,002 in the saves) |
| +0x550 [+0x140] | 32 × 4 | Equipment: four pointers to item records (`0x94` bytes, the inventory's layout). Driver: each lands exactly on a page record, G+0x224+*k*·0x94; before a character joins they point into a default table at `0x800AE984` |
| +0x5CC, +0x5CE | 16 signed | Random battles here (not 0); the counter's base (the page's bar is base + 1067 long). Seen: the steps at 796 after each load, 2,215 after a fight |

The character objects, from the matches above (D): James `0x801CDBC8`, Edward `0x801CF5C0`, Koudelka `0x801D0FB8`.

**Which spells are learned:** G+0x1F9 (`0x801D94C5`), 16 bits, one word for all three. Driver, 2026-12-30 (T): a bit is set while its spell is
still to be learned, and the bits go by the order of the fight's own list, not by the proficiencies': 0 Heal, 1 Flare, 2 Geyser, 3 Tornado,
4 Megalith, 5 Revive, 6 Reflect, then Fortify 7 STR, 8 VIT, 9 DEX, 10 INT, 11 PIE, 12 MND, 13 AGL, 14 LUC. `0x7E` in the new game (Heal and the
eight Fortifies are there from the start), 0 in the saves. How: in a fight in room 32 Koudelka cast the list's rows one by one, and the
proficiency that rose said which spell each was; then with one bit set at a time, row *n* gave the spell after it. Revive casts nothing while
nobody is down: its place is the one left over. The same in a new game's first battle (`kd_spells_test.py`, 31 fights): with the word as the game
sets it her list has nine rows and goes round after the last, and with another word there before her menu opens it follows that word. **Link's SKILLS page up to
0.22 read the bits in the proficiencies' order**, so until every spell was learned it listed the wrong ones; from 0.23 it has the bit of each (`SPBIT` in
`index.html`). When the story clears which bit hasn't been looked at.

A spell goes off on its caster's next turn. Its MP, the enemy's HP and the practice all change as that turn begins, about ten seconds before the
game has shown it (Geyser: 620 frames; driver, 2026-12-30).
**Whether to show:** P+0xC0 holds up to three pointers, so the party is whoever has one (C). G+0x1FB is the party
size (C). James and Edward join by story (event bits below).

Others from the notes, unsettled:
- `0x801C9F54`: "Koudelka Luck?" (N, the note's own question mark). Outside her record.
- Level-up bonus points: seen at `0x80165E80`, `0x80166488`, `0x80171698`, `0x8017B3D0`, `0x8017C598`. They move
  between level-ups (the notes say "1st/2nd/3rd addr seen"). **The old page had the pointer** (C): the level-up
  screen is `[A+0x358]` (scene 1 only), open while its +0x3E0 isn't 0. Its +0x300 is points left, +0x310+2k the points
  added on display row k (16-bit signed), and `0x800B4D5C` which character. Rows map to the attribute order through
  a table in the game's program at `0x80015904` (display row k is attribute 0, 6, 1, 4, 3, 5, 2, 7). The attributes
  at +0x424 take the points only when the screen is confirmed. Probably the same thing as RA's moving addresses.
  **Driver (T), 2026-12-25,** on the page a won fight brought (Edward, level 59, 4 points; `tools/sizzle/states.py fight`
  plays to it): all of this reads as written, the table as eight 16-bit numbers. The attributes stood still while points
  went in and out; confirming the page wasn't tried. Two rows stand side by side (STR INT, VIT PIE, DEX MND, AGL LUC):
  DOWN goes on by two rows, RIGHT by one, CROSS puts a point in, CIRCLE takes it out again, and what is at its maximum
  takes none. Link's suggestion followed it in the app.

## Items

**Inventory slots are `0x94` bytes apart, from `0x801D9508`, numbered from 1** (D: every slot note fits, from slot
1's name and item ID to slot 45's type at `0x801DAE78`).

| Offset | Size | Meaning | Conf | How established |
|---|---|---|---|---|
| +0x00 | 8? | Type: 0 empty, 1 weapon, 2 armour, 3 accessory, 4 tool | t | RA notes for slots 10-12, 21-23, 32-34, 43-45. Driver: 1 for the two weapons a new game starts with, 0 for the empty slots after them; 3 and 4 in the saves |
| +0x06 | text | Item name, ASCII, ended by a 0 | t | RA notes, slots 1, 2, 5 (as "weapon name"). Driver: printable ASCII in every filled slot, tools too |
| +0x74 | 8 | Quantity (tools, ammunition) | t | RA notes at slots 2, 3, 4, 6 and 7. Driver: 5 to 99 for tools |
| +0x76 | 8? | Item ID: `0x01` Bread to `0x88` Tinderbox (full list in `Ram Addresses.txt`) | t | RA note, slot 1. Driver: small IDs (`0x03`-`0x0D`) on the tools, as the note's list puts them |
| +0x78 | | Picture | N | RA note, slot 1 |

The old page's item record starts 0x18 before RA's slot, at G+0x224+*k*·0x94 for *k* = 0 to 47 (it read 16 slots a
poll, a third at a time). Its offsets from that start (C), with RA's in brackets:

| Offset | Meaning (the page's name) |
|---|---|
| +0x00 to +0x07 | Eight signed bonuses, one per attribute |
| +0x18 [+0x00] | Type; 0 = empty slot |
| +0x1A [+0x02] | `by`: who has it on, character id + 1; 0 nobody. Driver: 1 to 3 on the equipped records in save 1 |
| +0x1B [+0x03] | **Item ID**, the same byte as RA's +0x76 (the page's +0x8E): equal in all 45 filled slots of save 1 (driver, 2026-12-09, T). It is the *kind* of item: versions named for an element share it (ID 17 on four weapons with four different names; 55 on two armours; 58 on two rings) |
| +0x1E to +0x39 [+0x06] | Name, ASCII, `_` for a space; read from RAM, so it needs no table |
| +0x8A [+0x72] | Low 4 bits: weapon class. 9 and 10 are firearms |
| +0x8C [+0x74] | Uses left (melee, breaks at 0), loaded rounds (firearms) or quantity |
| +0x8D | The number that goes with it: 1 to 10 for a firearm (its magazine, by the look of it), 30 or 255 for a melee weapon, 255 for armour and accessories, 1 to 20 for tools. **0 of 0 is a thing the game never counts:** the letters, Daniel's Arm (125), the Bottle of Acid (102). Driver, 2026-12-25: every filled place of six states, t |

**The bag has 56 places** (*k* = 0 to 55), and the last eight, from *k* = 48 on (G+0x1DE4), are for letters and diaries: both of the user's saves
have 115, 121, 120, 118 and 122 in the first five of them, save 1 with ordinary places free (driver, 2026-12-24, T). In a new game every place up to
*k* = 55 but the first two holds the same empty record; what follows is no item record. Link's ITEMS stopped at *k* = 47 up to 0.15; it lists all 56 in the
source since 2026-12-25.

**How the game keeps it** (its program, disassembled from the RAM of save 1 and of the open menu, 2026-12-25, C; the bags of six states are as this says).
The first argument is always G:
- `0x80061758` puts a record in. The five IDs in the table at `0x800B4E24` (115, 118, 120, 121, 122, then three zeros; the same bytes in nine states) go to
  the first empty of the letters' eight places. 113 and 114, the two maps, get no place: they set the byte G+0x1FD to 1 and 2 (0 in a new game, 2 in both saves).
  A tool that is there already adds to its count, up to 99. Anything else goes to the first empty of the 48, or the answer is -1 when they're full.
- `0x800619F4` counts the things: the filled places from the front to the first empty one, 48 at most. `0x800620D8` gives the *k*-th letter's record, or 0
  if that place is empty; the menu makes its list of letters with it (at `0x800CD428` while the menu is loaded), one after another until the 0.
  `0x80061E9C` says whether an ID is in either part.
- `0x800614BC` (by place), `0x800611D0` (by record) and `0x800615B4` (by ID, either part) take one out: those after it in its part move down and the last
  one's type goes to 0. `0x80061AAC` swaps two places. **So neither part has gaps, an empty place is the end of its part,** and only the type says empty.

To take a thing out of the bag, zero its type (+0x18), count (+0x8C) and id (+0x8E): with the id left the game still finds it (driver,
2026-12-24, the Pendant). That leaves a gap, which the game itself never does.

Item 76 is Bare-Handed and 77, 78 None: no durability, never breaks (the page's comment). Driver: the default records at `0x800AE984` (what an unequipped slot points at) have IDs 76, 77, 78, 78 and types 1, 2, 3, 3.

Names and descriptions on the Link screen must come from the disc or the game's RAM, never from this list (Playbook
rule: names come from the game's data). The old page carried an item-name table, a monster table with stats, spell
names and description pictures; the rebuild can't.

### Names in RAM (driver, 2026-12-09)

What 0.2's Link page reads instead of 0.1's tables. Searched in the new game's battle and both saves:

| Where | What | Conf | How established |
|---|---|---|---|
| character object +0x146 | Character names (above) | T | All three states |
| G+0x224+*k*·0x94 +0x1E | Item names, per slot (above) | T | Every filled slot; the page remembers each by its ID, keeping the words shared when an ID has several names, so a drop can be named once the player has held that kind of item |
| `0x800AEBFE` + 0x8C·*k*, *k* = 0 to 14 | **Spell names**, ASCII ended by a 0, in the proficiency order (Heal, the eight Fortifies, Revive, Flare, Geyser, Tornado, Megalith, Reflect) | t | The same 15 names at the same addresses in all three states; never seen written. 0x8C apart, not the inventory's 0x94 |
| `0x800AE9A2` | The no-weapon record's name (its record at `0x800AE984` + 0x1E) | t | All three states |
| none | **Enemy names**: not in the enemy object's first 0xA00 bytes, and no monster name found anywhere in RAM during the first battle | t | The page has a list of its own since 0.16 ("Enemy names", at the end) |
| none | Item names by ID (a table): the only copies of an item's name are its inventory records | t | Searched for names of items not held: none found |
| `0x80013820` and on, `0x800B4E58` and on, the loaded menu's own | **The program's words** (menu labels, messages) aren't ASCII: each character is two bytes, 0x40 + its low half, then 0x40 + its high half, ended by a 0. Code a word before searching for it | T | Driver, 2026-12-25: 154 of them read back from the RAM of the open menu. None names the letters' part of the bag, so LETTERS AND DIARIES on Link is our own heading |

Also: `0x801D4BB0`, a pointer to the "Get!" screen's dropped items, valid only while it shows (N; offsets in the
notes).

## Battle

- **Enemy type: the u16 at enemy object +0x404** (`[0x800AFA58+4i]` + 0x404) = 0x100 + the kind in `MONSTER/BIM.AR`'s records.
  The first battle (`newgame.state`): enemy A at `0x80171890`, type 0x114, whose texture from `BIM.AR` is the one in video memory
  (`tests/kit/vram_check.js`, 2026-12-09). T. The Link page shows the kit's `foe/<type>` picture for it. (A character's byte at
  +0x404 is its id, 0 Koudelka, 1 Edward, 2 James: `face/<id>`.)

| Address | Size | Meaning | Conf | How established |
|---|---|---|---|---|
| `0x800AFA58`, `0x800AFA5C`, `0x800AFA60` | 32 | Enemy 1, 2, 3 (pointers) | t | RA notes. Driver: enemy 1 set in the new game's first battle |
| enemy +0x404 | 16 | Enemy type: `0x100`-`0x12D` the "A" kinds with some bosses among them, `0x130`-`0x159` "B", `0x160`-`0x18A` "C", `0x190`-`0x1A1` bosses (full list in `Ram Addresses.txt`) | t | RA note. Driver: `0x114` in that battle |
| enemy +0x410 | 16 | HP | T | RA note. Driver: 159 of 256 after a few turns; live in the fights of rooms 81 (a random one: 1,764 and 2,025), 90, 91 and 92 |
| enemy +0x412 | 16 | Max HP | T | RA note; driver |
| enemy +0x4F0 | 8 | 0 alive, 1 dead | T | RA note; live |
| `0x801D11D0` | 16 | Steps to the next random battle; 0 starts one. Starts near `0x0821` | N | RA note. The page reads it as leader +0x218, 32-bit signed |
| enemy +0x546 | 16 | Experience it gives | C | Old page |
| enemy +0x948 | 8 | Boss | T | Old page. Driver: 1 for the new game's scripted first enemy; its record's byte 2 |
| enemy +0x94C, +0x94D | 8 each | Drop: the low and high item of its range | T | Old page; its record's bytes +40 and +41, for all 121 kinds |
| A+0x33C | 32 | Scripted battle (not 0) | T | Old page; "Scenes" |
| P+0x198, P+0x19C | 32 each | First sector and size of the floor of the room's fights (`BDT/BTnn.BDT`; 102,400 bytes) | T | Code (routine 145). Live (2026-12-31): with another file's sector written here, the next random fight stands on that file's floor; all 78 tried in room 81, with leader +0x218 set to 2 to have the fight at once |
| A+0x348 | 32 | Drops won | C | Old page, debug panel |
| BM+0xA0 | 32 | Whose turn: a pointer to that character object | t | Old page. Driver: `0x801D0FB8`, Koudelka's object, in the new game's battle (she's the whole party; an enemy's turn not seen) |
| BM+0x1B4 | 28 bytes | Turn order | C | Old page |
| BM+0x7DC | 8 bytes | Read in battle; use not traced | C | Old page |

## Map and rooms

| Address | Size | Meaning | Conf | How established |
|---|---|---|---|---|
| `0x801FECCC` | 16 | Room: `0x00`-`0x14` Disc 1, `0x15`-`0x37` Disc 2, `0x38`-`0x53` Disc 3, `0x54`-`0x5C` Disc 4, as the note groups them; some come back on later discs (93 rooms, names in `Ram Addresses.txt`) | T | RA note. Driver: 1 in the new game, 83 (`0x53`) for the Disc 3 save, 89 (`0x59`) for the Disc 4 save; always equal to P+0x14C |
| `0x801FECFC`, `0x801FEE10`, `0x801FEE34` | | Room (other copies) | t | RA notes. Driver: equal to the room in all three states |
| `0x801FECE8`, `0x801FED18`, `0x801FEE2C` | | Current screen index | t | RA notes. Driver: the three agree in all three states |
| `0x801FED48` | | Previous screen index | N | RA note |
| `0x800B2E18` | | "Number change instance Room location" (the note's words) | ? | RA note, unsigned |
| `0x801D94C9` | 8 | Map held: 0 none, 1 the Monastery Map (part), 2 the Original Map (all) | t | RA note. Driver: 0 in the new game, 2 in both late saves |
| `0x801D93F0`-`0x801D93FA`, and `0x801D93FB` bits 0-3 | bits | Room mapped, one bit per room (92 bits; which room each is in `Ram Addresses.txt`) | N | RA notes |

From the old page (C):

| Path | Size | Meaning |
|---|---|---|
| P+0x14C | 32 | Room id (the page's room table is keyed by it). Driver (T): RA's room, `0x801FECCC` |
| P+0x168 | 32 | The background's disc sector (LBA) for the screen being drawn; the old page's 287 backgrounds were named by it. Driver: equal to P+0x54 on a settled screen (`0x12FA6` new game, `0x12160`, `0x129D9`). **It is the first sector of that camera's room file** (T, 2026-12-11: slot 1's 76249 is one of the 288 files' sectors, `link_map_test.py`; 0.1's 287 picture names are all file sectors). 0.6's MAP shows the kit's `cam/<sector>` for it |
| P+0x54 | 32 | The current screen's sector; the page changed picture only when it equalled P+0x168 |
| P+0x150 | 32 | The room's section: 0, 10, 20, 30. Zones 16-21 change it (T: code, routine 4; live, 2026-12-24) |
| `[leader+0x1B8]`+0x34, +0x3C | 32 signed each | **Player position**, x and z (world units). The page's room table gave each room's origin and scale to turn these into map pixels. Driver (T): holding a direction for 60 frames moves one or both by about 200 to 900 |
| `[leader+0x1B8]`+0x2E | 16, low 12 bits | **Facing**: 4096 is a full turn. Driver (T): each of the four directions sets a multiple of 1024 (which one depends on the camera) |
| G+0x124 bit *n* | bits | Flag *n* (byte *n*/8, bit *n* mod 8): rooms seen, items taken, doors (this is RA's `0x801D93F0` on). T: the scripts' routines 52, 53 and 54 read, set and clear exactly these bits; live, flags 113, 129, 133, 151 and 152 set as the fights and movies went by |

So the marker has a position and facing to start from; a driver read confirms them. The page's room table (origins,
scales, items, doors and the flags that open them) is in the recovered page as `ROOMS`; its numbers came from the
game's files by a tool that didn't survive. **0.5 makes its own from the disc** (`kdmap.js`, "Room files" below), in the
game's own frame, so it needs no origin or scale: the leader's x and z are on the room's floor as they are (T: in the user's
slot 1, room 89, the leader stands on one of the floor's triangles; `tests/scripts/link_map_test.py`).

## Flags and story

**Flag *n* is bit *n* of G+0x124** (`0x801D93F0`): byte *n*/8, bit *n* mod 8. The numbers below are the scripts' own (routines 52-54), read
from every room's script on the discs (2026-12-24); what each means is RA's notes and the room's script agreeing. In brackets the
room whose script sets it. `app/assets/link/guide.js` is built on them. Since 2026-12-26 the scripts are run as the game runs them, on the rooms'
own floors (`tests/guide/play.js`, "The rooms' scripts" below), and the story is played through in the guide's order (`play_test.js`; with
`TRAIL=1` it prints every room, zone and flag of it). What that showed is in here; `guide_test.js` holds the guide's numbers to the scripts.

| Flags | What they record |
|---|---|
| 0-91 | Rooms seen. 0-50 are rooms 0-50; there is no room 51, and rooms 89, 90, 91 and 92 have 88, 89, 90 and 91 |
| 92-112 | Story scenes: 92 Edward joins (1), 93 the caretakers (7), 94 James joins (13, after 134), 95 the party shot at (14), 96 the possession (16), 97 Edward poisoned (9), 98 the argument (19), 99 Charlotte not calmed (22), 100 Charlotte (24), 101 the party agrees to meet in the library (62), 102 the treasures (32), 103 Edward and the thief (39), 104 the archives (48), 105 the reunion (49, needs 107), 106 James's mission (43), 107 prayed at St. Daniel's grave (69), 108 Elaine's spirit (72, after 147), 109 and 110 Roger's two talks (77: the second only on coming in again, after 108 and with item 118), 111 the nitroglycerin (75, needs 112 and item 102; it plays at the door from 74 and leaves the party in 74), 112 the plan (81, after 148) |
| 113-126, 132 | Movies: 113 = 1 (1), 114 = 5 (8), 115 = 2 (15), 116 = 3 (20), 117 = 11 (22), 118 = 10 (62: the first trip down; it brings the party back up to 61, whose door down then stays shut until 277), 119 = 4 (37), 120 = 6 (46), 121 = 7 (43), 122 = 8 (54), 123 = 9 (54), 132 = 12 (81), 124 = 13 (81), 125 = 14 (84), 126 = 15 (85). 16 and 17 belong to room 89, 18, 19 and 20 to room 92 |
| 129 | The last battle's only mark: set in room 92 as movie 18 starts |
| 133-152 | Fights won: 133 Werewolf (1), 134 Giant Plant (13), 135 Seeker Trio (14), 136 Mummy Bride (17), 137 Doppelgangers (19), 138 Jailer (24), 139 Mad Fly (31), 140 Dark Young (37), 141 Alias (39), 142 Chimera (48), 143 Gug (64), 144 Gargoyle (54), 145 the Possessed Furniture or Charlotte's Wrath (22), 146 the mummies given their dolls (26, items 133 and 134: no fight then, and item 112; without both the fight can't be won: three walkthroughs), 147 Scapegoat (72), 148 Apostle (83), 149 Vines (86), 150 Patrick's Vine (87), 151 Elaine (90), 152 Elaine again (91) |
| 155-210 | Steps and key items: 155 Red Key used (6), 157 Rope Ladder used (15), 159 Rope Ladder (17), 160 Red Glass used (19), 161 Blue Key used (21), 162 Green Key used (26), 163 the Red Key at Alias's den (32), 164 Goat Statue (34, once 140 is set), 165 the four marks (35), 166 Stone Tablet (36), 167 38 to 2 unbolted, 168 Daniel's Arm (38), 169 the tile puzzle (40: 301-308 all on), 170 Sophia's Letter (42, once 181 is set), 171-174 music, 175 Relief Piece used (45), 176 Stone Tablet used (46), 177-179 the statues, 180 all of them (47), 181 all the glass (53), 182-186 its pieces, 187 the fountain drained (set with the last of its treasures, 188 ring, 189 necklace at 57, 190 earring at 58, 191 crown at 59), 192 the Pendant (59), 193 Sacnoth (60, needs 144), 194 Bottle of Blood (62), 195 used (65: opens 67), 197 prayed at Charlotte's grave (69), 198 70 to 57 unbolted, 200 Disk used (71: gives item 118), 201 the counterweight (73), 202 the scroll about the hearth (74; 206 needs it), 203 nitroglycerin ready (74), 204 Empty Bottle, 205 Patrick's Memo, 206 the ladder under the hearth (75), 207 76 to 70 unbolted, 208 the statue moved (76: opens 77; moved back it's clear again), 209 the dolls (79: 210 and 211 on, 212 and 213 off. The first look sets 330 and stands them 211 and 213 on; every move turns one flag round for good, and 209 goes with them, on or off) |
| 215-329 | 215 the candles, 216 Lifedrinker (82), 217 the organ (84), 222 Dragon Statue (7), 224 Valna's Doll (8), 236 Red Glass (19), 246 Bottle of Acid (29), 256 Lion Statue (36), 261 Ochre Glass (42), 262 Green Glass (44), 266 Blue Glass (47), 267 Disk (49), 270 Relief Piece (52), 277 Blue Key (61), 284 Vigna's Doll (69), 294 Tinderbox (78), 301-308 the floor tiles (zones 129-136; a right one stays lit, any other tile, zone 128, clears all eight), 309 the puzzle's picture seen (33), 310 Monastery Map (0), 311 Music Box (33), 312-327 the creature's 16 hints, 328 the music puzzle (43), 329 Flare Brooch, 330 the dolls looked at (79) |
| 959 | Room 54's fight: **temporary**, cleared on arriving in room 55. The guide goes by 123 there (144 wasn't set in the user's Disc 4 save) |

**The Pendant** (item 96) decides the ending in room 89. Two ways to it: the drained fountain (room 59, flag 192, after 187), or the scripted
fight in room 88, whose enemy (0x165) drops it. Going from 88 to 89 without it first shows a warning.

**Correction (2026-12-24):** `0x801D9403` bit 0 is flag 152, Elaine in room 91, not the final fight: that one is at the summit, room
92, enemy type 0x1A0, and leaves only flag 129.

By bytes, from RA's notes (from `0x801D93FB` to `0x801D9419`; each bit's meaning, room and item are in `Ram Addresses.txt`):

| Bytes | What the bits record |
|---|---|
| `0x801D93FB` bits 4-7, `0x801D93FC`-`0x801D93FD` | Story scenes seen |
| `0x801D93FE`-`0x801D9400` bit 4 | Movies seen, mostly (`0x801D93FE` bit 0 is a scene, flag 112) |
| `0x801D9400` bits 5-7, `0x801D9401`-`0x801D9403` bit 0 | Bosses beaten (some also mark a save point opened) |
| `0x801D9403` bit 2 to `0x801D9416` | Items taken and puzzle steps done (some "repeatable") |
| `0x801D9417`-`0x801D9418` | The creature's 16 hints heard |
| `0x801D9419` bits 0-2 | Music puzzle, Flare Brooch, the doll table |

These power the NEXT guide and the progress meter (0.14), and the map (rooms, items, doors).

### The rooms' scripts (code, 2026-12-24)
A room's script (section 2 of its file) calls the game's routines by number: jump table `0x80016000`, entry = number − 1, 146 entries,
the default `0x80070D74`. The ones the app or its notes rely on:

| Routine | What it does |
|---|---|
| 1, 2 | The event's value; its number (the events are listed below) |
| 3, 4; 5, 6 | The room, its section (P+0x150); which of eight ways the leader faces, as a number and as a bit |
| 10(type, bits, section or −1, event, zone, key), 11(key) | Put a zone on the script's list, take it off (type −1: that zone says nothing) |
| 12, 13; 14; 15, 85 | The next section of this room (a camera's strip); another spot in this room; another room (15 a door, 85 a climb). The place is arguments 2, 3 and 4: x, y, z |
| 16, 25, 76 | Free the leader; they also end a picture close by |
| 21 | A picture close by (its own camera file) |
| 30(id, ticks), 31(id) | Start a clock, stop it (rooms 21, 24, 41, 43, 45, 60, 65, 69, 84) |
| 52, 53, 54 | Read, set, clear a flag |
| 63, 64; 65 | A question's answers, the question; the save screens |
| 60 | A message. All 1,193 of them in the 92 rooms are examine texts, captions, things found, locks and a few event lines: real conversations are only in movies and story scenes |
| 91 | Start the room's battle |
| 100 | Pick an item up |
| 130 | Fade the picture out (rooms 20, 55, 81; in 20 that is what drops the party to 24 after movie 3) |
| 140(group, shut) | Shut (1) or open (0) the floor triangles of a group (byte +37; "Room files") |
| 93(n) | The party's size |
| 95(n), 97(n), 98(x) | Movie n; story scene n; the end. Their code: 95 at `0x80070A2C`, 97 at `0x80070A44` (it calls `0x80079D64(A, n)`). With 97's address put in 95's place in the table, a room that asks for a movie shows a story scene: that is how the tests reach scenes that no state is near |
| 115, 116, 118 | Give an item, take it, does the party have it |
| 145, 146 | The battle's background and its music |

**How a script runs** (code, 2026-12-26: one instruction at `0x80077C68`, what it does at `0x80077EA8`; `tests/guide/play.js` has every instruction and runs
all 92). The file: u32 size, "SACNOTH RURI0110", the code's length at +20, the code from +24, then the texts' length and the texts. Every event starts it
at its first instruction with an empty stack; it asks for the event (routine 2) and its value (1). Its variables are 0 when the room is loaded and stay
until it's left. What speaks for it: the story, played on it in the guide's order, goes through to the last fight, and what it asks for on the way fits the
user's saves and three walkthroughs.

| Event | When | Value |
|---|---|---|
| 3, 5, 7 | Near a zone, on it, the button pressed at it. First the script's own list (routine 10) is asked at `0x8007D024`: zone, event, section, facing; a zone that isn't on it goes to the script all the same. Zones 64, 80, 146, 154 and 255 never do | The zone |
| 10, 11, 14, 15 | The room is loaded; another section; moved within it; then, for all three, ready | |
| 13 | The picture close by is up | |
| 30, 31 | A message is closed; a question is answered | The message's number; the answer's |
| 32 | A clock has run down | Its id |
| 34, 35 | The save screens are closed; an item is picked up or left | |
| 36, 37, 38 | A movie, a story scene, a battle is over | Its number; for a battle 1 won, 2 got away, 0 lost |
| 39 | The picture has faded | |

A camera's strips come in pairs across the way: the first turns the camera and with it the section, and that arms the second. In room 20 the
second (zone 16, in section 0) is the trap; it spans the floor.

**Save points** (zone 160, nine rooms): stepping on one starts what guards it, for as long as that fight's flag isn't set: 19 (137), 31 (139), 37 (140), 48 (142),
64 (143), 72 (147), 83 (148). Room 13's has no guard, 88's only while the party hasn't got the Pendant.

**Puzzles, as their scripts judge them:** room 24, zones 96 and 112 have to be looked at before the bars (144) do anything. 43, the last four different tiles
have to be 130, 128, 129, 131 in this order; four wrong ones, or coming in again, clear 171-174. 73, the scale takes 25 (the third line, then the
sixth). 84, the organ's list 3, 2, 1, 4. 79 and 40: flags 209 and 301-308 above. 16, the chest's four numbers can be tried at any time (the window in 19 shows them once 160 is set). None can be spoilt for good.

**The hall in two:** room 50's floor between z −2567 and −2040 is shut until 107, so its doors to 49 and 52 (north) and to 68 (south) can't be reached from
one another. The same routine keeps 56 from 61 until 187 and 65 from 67 until 195.

**Rooms whose scripts start a battle (22):** 1, 13, 14, 17, 19, 22 (twice), 24, 26, 31, 37, 39, 48, 54 (twice), 64, 72, 83, 86, 87, 88, 90, 91, 92.
Rooms 10, 38, 55 and 67 have such a fight's set on the disc (10 and 38 the same as 13's and 39's) that no script starts.
**Story scenes:** *n* has flag 91 + *n* for 1 to 21; 22 follows the last battle's movie.
**Room 22:** the furniture first; then with flag 197 and item 120, flag 145 and movie 11 and no second fight, else story scene 8,
flag 99, a second fight and flag 145. **Room 54:** after the movie flag 123, a party of one and a fight; won: 144 and another spot in
54; got away: room 55. Its strip (zone 16) leaves 28 units along the wall, so it can be walked past; flag 38 (room 55 seen) then says the nave is behind the
party. The door back from 55 opens for the fight again with 105. **Rooms 90 and 91:** zones 2 (y −4000) and 3 (y −8000) bring a message, music 2 and the fights 0x19F and 0x1A1. **Room
92:** zone 145, up its stairs, starts movie 18 and the last battle.

## Time

| Address | Size | Meaning | Conf | How established |
|---|---|---|---|---|
| `0x801D9490` | 32 | Play time in seconds; updated when the save or inventory screen opens | T | RA note. The old page reads it as G+0x1C4 (driver: equal). Driver: 67,512 after loading save 1 and 65,845 after save 2, which are the 18:45:12 and 18:17:25 on the card's titles; it's set as soon as the load is confirmed, before the disc swap |
| `0x800A4540` | 32 | Frame counter; drives play time | t | RA note; old page. Driver: counts up from power-on |
| G+0x00 | 32 | Seconds (frame counter / 60) when play time was last brought up to date | t | Old page: shown time = G+0x1C4 + (`0x800A4540`/60 − G+0x00), capped at 100 hours. Driver: gives 42 to 44 s more than the saved time a few hundred frames after each load, which fits |

## Code (instruction patches, not data)

| Address | Patch | What it does | Conf | How established |
|---|---|---|---|---|
| `0x8008AC0A` | `A602` to `2A00` | Infinite MP (the spend) | ? | libretro cheat DB, Game Buster "World": which disc and region isn't said |
| `0x8008B312` | `A083` to `2A00` | Infinite items and ammunition | ? | Same |
| `0x8008AFB6` | | "items/ammo?" | N | RA note, unsigned |

## Memory cards

**A save's first sector** (T, both cards, 2026-12-24; `CardFile.java`, `tests/card/run.sh`): "SC", the icon's kind, the number of blocks,
then the title at +4, 32 double-width Shift-JIS letters: `Koudelka/`, the save's number in the game's list, `/`, the play time and,
for a save made with the menu's TEMPORARY, `/TEMPORARY`. The app shows it as "SAVE 1, 18:45:12, TEMPORARY". The file name's
five digits are the same number.

## Driver read-back (2026-12-09)

How to get there in the driver, all by RAM and frame brightness (no pictures looked at):
- **Title menu:** START skips the opening movie, START again opens the menu. NEW GAME is first; DOWN opens an options
  screen (CROSS toggles there, TRIANGLE backs out); **RIGHT is CONTINUE**. Directions in that menu don't wrap.
- **CONTINUE:** CROSS for the card in slot 1, CROSS into its list, DOWN to the save, CROSS, CROSS on the confirmation.
  The save is in RAM at once. If it's from a later disc the game then waits on a still screen until that disc is in:
  the app's pause-menu disc swap (driver: `setdisc`) is enough, no lid prompt to answer.
- **After a load** one message is open (menus 1); CROSS closes it and the pad walks.
- **Saving at a save point** (2026-12-27, `tests/scripts/kd_save_test.py`): step on zone 160; CROSS closes the message, CROSS takes the card in slot 1, and the
  list of places comes up. DOWN to a free one, CROSS, CROSS for the first line of the box that opens; the question then starts on NO, so UP and CROSS. The
  screens, by how many menus deep and how bright: the card 2 and 64, the list 1 and 64, the box 2 and 66, the question 3 and 63, saved 1 and 77. With a
  PlayStation's BIOS "reading the card" comes between them (1 and 55; at CONTINUE 1 and 16, then 37). The built-in one reads at once, so a count of presses
  that fits the one is wrong for the other: wait for the screen.
- **The core needs `pcsx_rearmed_memcard1 = libretro`** (MainActivity sets it). Without it the core plugs in no
  card at all; `tests/scripts/kd.py` sets the same options as the app.

What reads right in all three states is marked T in the tables above. Seen since (2026-12-24): doors, in-game movies, the epilogue's
scene, random battles, a save point's message and save screens (room 88, stand at (−3540, 5993); CROSS closes the message, 95
frames later the screens are up), the level-up screen (2026-12-25), a save written at a save point (2026-12-27).

**Walking in the driver** (`tests/scripts/kd_walk.py`): the leader goes to a zone of the room by the kit's map, in steps of up to 260
units; the game ignores a direction pressed again within two frames of letting it go, for as long as it's held (so the app rests
the buttons for four frames after REWIND). From 81 to 84 is locked by flag 124.

### Save states (2026-12-24)
A state of this core is exactly 0x440000 = 4,456,448 bytes, begins with "STv4 PCSXra c881679" and has its version, `0x8B410006`, at +32
(RetroArch's own file has 16 bytes more in front, "RASTATE"). **A file that isn't one takes the core down with the app, and one cut
short plays on with nonsense**: `whole_state()` in `psxlink.c` looks at the size and the head before the core gets it, and before
a running game is closed (`tests/slot_files`, the rig's `badstate`).

**A state and its disc** (live, Discs 1 to 4):
- A state goes back to its disc **by the place in the drive's list**. With a Disc 3 state and the list 3, 1, 2, 4 the game stops for good
  at the next thing it reads. So the list is always 1, 2, 3, 4, with a stand-in for a disc that's missing (`discPlaces`).
- Loaded while another disc is in, the core changes the disc inside the load, and the game stands still, at the wrong brightness, for
  430-760 frames (7-13 s). With the state's disc put in first, or the state loaded twice, it plays on at once (`loadStateFile`,
  `settleDisc`; `tests/scripts/kd_state_disc_test.py`).

## First-start capture
**0.3: the kit; 0.4: version 2; 0.5: version 3; 0.6: version 4.** The menu page makes it from the player's disc the first time one is chosen
(`app/assets/link/kdart.js`, `KDArt.KIT`), keeps it in `files/gen/kit` (`App.kitWrite`; `kit/manifest.json` last, with version
`v`: an older one is made again by itself), and both pages show it. Nothing of it ships in the APK. Version 2 (0.4) adds
`sacnoth`, `card/0-2` and makes `face/0-2` from the menu's sheet instead of the models: 130 pictures. Version 3 (0.5) adds
`kit/map.json`, the rooms' maps (`kdmap.js`, "Room files" below), made first (about 0.15 s in Node; 185 KB) and marked
`map: 1` in the manifest. Version 4 (0.6) adds each room's plan (`room/<id>`, written as the map is made; `kdmap.js`'s
`plan`), the items' pictures (`it/1-136`) and every camera's picture (`cam/<sector>`, 288, kept as JPEG at quality 0.88: `f: 'jpg'`
in the manifest); four are blank (items 115, 118, 120 and camera 50702) and are kept as `{none: 1}` with no file: 554 pictures
counted, 92 plans, 644 files, about 11 MB, 32 s in headless Chromium on the desktop. Tested: `tests/kit/kdart_test.js` and `tests/kit/kdmap_test.js` (the four discs),
`tests/kit/menu_movie_check.js` (against the game's video memory) and `tests/scripts/menu_kit_test.py` (the page, Disc 1),
numbers only. Version 5 (0.8) adds the 230 description pages, version 6 the items' names (`ITMTBL.ITM`), version 7 (0.14)
`kit/foes.json`: which monsters each room has and what they drop (`kdmap.js`'s `foes`, below). Version 8 (0.24) adds `border`, the room beside
the game ("Camera pictures", below), made before all else: 785 pictures counted, 867 files. An older kit keeps what it has (`KIT_KEEPS`).

### Pictures on the disc (established 2026-12-09)
Read from the four USA discs' ISO 9660 trees (`kdart.js`'s `KDArt.iso`; Disc 1 has 2479 files, the others 2480).
Every file under `DATA/` is byte-for-byte the same on all four discs (MD5 per file), and so are `MENU/TAROT.KD8`,
`MENU/MEMFONT.TX4` and `MOVIE/SC00.STR` (frame 140 decodes to the same picture), so any chosen disc makes the same kit.

| File | Format | What it is | How it was established |
|---|---|---|---|
| `DATA/BACK1.TEX`, `DATA/BACK2.TEX` | .TEX, 160 x 240, 8 bits | The title screen's picture, left and right halves (320 x 240) | The title screen's video memory, from a driver state at the title, holds exactly these two (and the menu words below). The kit cuts the joined picture to its ink (pixels brighter than 16 of 255): **291 x 220**, the same hash from each disc. T |
| `DATA/LOGOL.TEX`, `DATA/LOGOR.TEX` | .TEX | The same two files again | Same MD5 as BACK1/BACK2 on all four discs. T |
| `DATA/LOGO8.TEX` | .TEX, 160 x 32, 8 bits, see-through ground | SACNOTH's line, "Sacnoth Presents", not the game's name (0.3 to 0.9 took it for the wordmark and used it as the menu's logo; 0.10 put the title painting there) | Its ink is 156 x 23 in 9 blobs, 8 of them letter-sized. Not in the title screen's video memory; where the game shows it isn't known. The kit cuts it to its ink: **156 x 23**. t |
| `DATA/NEWGAME.TEX`, `CONTINUE.TEX`, `OPTION.TEX` (96 x 16), `PRESS.TEX` (144 x 32) | .TEX | The title menu's words | In the title screen's video memory. Not used. T |
| `MENU/ITEMS/001.TX8` | TX8, 136 entries of 128 x 128, **each on a 2048-byte boundary** (the rest of its last sector 0xFF) | The items' pictures: entry *k* is item id *k* + 1; 115, 118 and 120 are blank. 0.6's kit `it/1-136` | All 136 equal 0.1's item pictures to within 2 of 255 (`tests/kit/old_pics_check.py`). Read entry by entry the TX way, only the first is found: the next starts at the next sector (`KDArt.txSectors`). T |
| `MENU/ITEMS/001.TX4` | TX41, 230 entries of 256 x 128, 4 bits, one 16-colour palette (16432 bytes), **each on a 2048-byte boundary** | The items' descriptions as pictures of text: black letters (palette 1, 0x8000) with a tan shadow (palette 2, 0xB633: 156, 140, 107) on nothing (palette 0); the game draws them on its parchment window. Pages for item *id* follow those of ids 1 to *id* - 1 (counts in `EXPLAIN.BIN`). Ink from (1-2, 4), up to 255 x 111. 9 are blank: items 76-78 (no weapon, armour, accessory) and 113, 114, 116, 117, 119, 129. 0.8's kit `desc/<id>-<page>` | 2026-12-16, by numbers (Disc 1, the same on all four): 230 entries read sector by sector; the counts add up to exactly 230; the three many-page items are the three whose item picture is blank (115, 118, 120), and their pages are the wide ones (ink 220-255 against 120-232 for the rest); the 221 pages with ink are all different. Not seen in the game's own menu in the driver. t |
| `MENU/ITEMS/EXPLAIN.BIN` | 144 bytes | **How many description pages each item has**: byte *id* (1-136); byte 0 and bytes 137-143 are 0xFF. 1 for every item but 115 (37), 118 (46) and 120 (14), the letters and diaries | Disc 1, 2026-12-16: the counts sum to 230, the entries in `001.TX4`; 0.1's own table (first page, pages) per item gives the same numbers. t |
| `MENU/ITEMS/ITMTBL.ITM` | 22400 bytes | 140 records of 160 bytes. ID at +0, ASCII base name at +0x2A, NUL terminated, underscores for spaces | Disc 1, IDs 1–136 checked. 116, 117, 119 and 129 are placeholders. Kit v6 caches 132 base names for drops. Elemental variants still use inventory names when held. |
| `MENU/TAROT.KD8` | TX81, one 128 x 256 8-bit entry with **four palettes** (16 + 4 x 512 + 32768 = 34832 bytes) | The party's tarot cards: card *k* (52 x 96) in cell *k* of a 2 x 2 grid of 64 x 128 cells, under palette *k*. Cards 0-2 are the kit's `card/0`-`2`; card 3 (154 colours) isn't used | Cards 0, 1, 2 equal 0.1's `card0`-`2` pixel for pixel. **The game's own menu shows cards 0 to 2** on its first page (2026-12-31, the driver, two states of that page): all 256 rows of the sheet are in video memory at (384, 256), the four palettes at (0, 248) to (0, 251), and card *k* is drawn under palette *k*, the three beside one another between x 30 and 119, y 92 and 196; L1 and R1 turn them. T. That *k* is the character id is taken from the order this file, MEMFONT's faces and 0.1 all use. t |
| `MENU/MEMFONT.TX4` | TX41, one 256 x 256 4-bit entry with **four palettes** (16 + 4 x 32 + 32768 = 32912 bytes) | The in-game menu's sheet: the party's 32 x 40 faces at (32*k*, 0) under palette *k* (*k* = 0-2; cell 3 is empty), the kit's `face/0`-`2`, and the memory-card letters | The in-game menu's video memory (`menu_triangle.state`) holds all 256 rows at (384, 256) and the four palettes at (112-160, 240) (`tests/kit/menu_movie_check.js`). Faces 0-2 equal 0.1's `face0`-`2` pixel for pixel. T |
| `MOVIE/SC00.STR` | STR movie, 1425 frames of 320 x 240 (MDEC, bitstream version 2), 15 a second, ten 2048-byte sectors a frame (nine video, one XA sound) | The opening: Infogrames' logo (frames 1-~105), **SACNOTH's card** (125-162, still from 129 to 158), the story (189 on; its place-and-date caption card at 1302-1386) | Disc 1 booted with no buttons shows the card at frames 960-1110; the display is then 24-bit at (0, 0) and the rows are in RAM in 16-pixel MDEC strips. `kdstr.js`'s decode of frame 140 equals that frame to 0.036 levels a channel on average, 4 at most over three channels (`sacnoth.state`). The words: Windows' OCR reads INFOGRAMES on frame 90's logo and the caption at 1350 but not the card (a joined script logotype over a line of small text); it is the one credit card between the publisher's logo and the story. The kit's `sacnoth` is frame 140 cut to its ink (brighter than 24) plus 2: **275 x 48**, black made see-through. T |
| `MOVIE/SC00.STR`, its sound | XA-ADPCM in every eighth sector (the first at index 7): 1,782 of 14,256, submode 0x64, coding 1 (stereo, 37,800 Hz, 4 bits), 2,016 samples a side in each. Needs whole 2352-byte sectors: an `.iso` hasn't got it | **The launcher's menu music** (0.14, `app/assets/menu/kdmusic.js`): the title screen is silent, so it's the music of the opening that leads to it. 0-6 s the first company card's jingle, 6.00-12.33 s silence, **12.33-94.98 s the music** (82.6 s), with wind-like noise and four loud booms (about 29, 46, 57 and 75 s) in the same track | Decoded from the disc it is what the driver's sound has while the movie plays: 0.9989 alike over the whole piece, no drift, at 0.398 of the disc's level (`tests/scripts/kd_music_test.py`). The same sound (MD5) on all four discs. T |
| `MOVIE/SC01_0.MCF` to `SC21_0.MCF` | Sectors of 2048 bytes, data only, each with a head of 32: u16 `0x0160`, u16 type, u16 chunk, u16 how many chunks, u32 the piece's number, u32 the file's sectors less one. After a first sector of type 0 the types go round 1 2 1 4 4, one round a picture, 15 a second (single speed) | The 21 story scenes, drawn in the game's 3D, **with voices: 64.4 minutes in all** (the 20 story movies: 23.7). Disc 1 has 01 to 07, Disc 2 09, 11, 12, 13 and 15, Disc 3 08, 10, 14, 16 to 19 and 21, Disc 4 20 | 2027-01-01. Type 4 is the sound, left then right: 1,680 bytes of the sound chip's ADPCM (105 blocks, 2,940 samples, 44,100 a second), the rest zeros; decoded, it is what the game plays in scene 20 (alike 0.93 to 0.98 in ten places of a minute), and in 15 more of the 21 ("Which movie or scene", under "Game modes"). T. Type 1, two a picture, should be the movement. ? |
| (the voices' words) | | Not written down for the films: no plain sentences in any file of Disc 1 but the pictures, models, music and movies, which weren't searched. What is read aloud in them is on the letters' pages, as pictures (`MENU/ITEMS/001.TX4`, above): movie 6 reads from item 118. `MENU/GETMAGIC.BIN` has the lines for a learned spell. The app shows lines of its own, or a file of the player's in their place (`Subs`, 0.26 and 0.27); `tools/subs` makes them out of the sound | 2027-01-01, by Windows' text recognition on the 230 pages, held against the speech recognition. t |
| `MENU/FONTS.FT4` | `"FT40"`: 16 bytes of head, six palettes of 16 colours, two sheets of 256 x 256 at 4 bits (from bytes 208 and 32976), 512 bytes more (not worked out) | The game's letters, and **the parchment of its menu windows**: 16 x 16 dots at (0, 64) of the second sheet under the second palette (byte 48), repeated by a texture window (E2: mask 240, 240, offset 0, 64) and shaded from the upper left (255) to the lower right (15). A window has no drawn frame, only lines of 2 dots: left 255, 255, 255 (191 in some), right 63, 63, 63, bottom 56, 40, 24. Not used (the app has its own letters and windows) | In video memory in every state seen. `menu_triangle.state`: the palettes at (16-96, 240), the first sheet at (64, 256), all 256 rows, the second at (640, 0), 217 rows (the others are written over); the windows' faces, lines and texture window read out of its draw lists in RAM. T |
| `BDT/G0`-`G7/BTnn.BDT`, `BDT/BT1`-`BT7.BDT` | `"bdt0"`, 102168 bytes each; from byte 20 laid out like section 0 of a room file (below): one palette and 3 sheets of 128 x 256 dots at 8 bits, whose dots begin at bytes 564, 33348 and 66132 | **The floors of the fights, 78.** Sheets 1 and 2 side by side are a square of 256 x 256 dots that lies on the ground in 256 pieces ("How a fight is drawn", below). Sheet 3 has smaller things for the floor; in its right half are four square frames of 64 x 64, one of which lies on the ground in each fight looked at. Which one a room has: P+0x198. Not used | All 78 read by `kdmap.js`'s `cam` from byte 20. In three running fights (`G6/BT61`, `G0/BT00`, `G7/BT70`) all three sheets are in video memory byte for byte, at (128, 256), (192, 256) and (256, 256), the palette at (0, 241). Before that they were taken for painted backdrops 320 dots wide, from the files alone: wrong. T |
| `MODEL/CAP_KO.SDR`, `CAP_ED`, `CAP_JA` | SDR model (`0112`): an 8-bit 128 x 256 texture, then the parts and a 2-frame pose | The party's battle models. **0.3's kit drew their heads** (parts Head, Hair, Neck) as the portraits, `face/0`-`2`: 47 x 55, 45 x 63, 35 x 63; 0.4 uses the 2D faces and cards above instead | `CAP_KO`'s texture and palette equal the first battle's video memory byte for byte, at (512, 256) and (0, 251) (`tests/kit/vram_check.js`). 0.3 said no 2D portraits exist on Disc 1; **wrong**: the scan read TX41/TX81 files with one palette, so their pixels started 96 (or 1536) bytes too early, and MEMFONT's faces sat at the wrong place under the wrong colours (`docs/kit-monsters.md`). T |
| `MONSTER/BIM.AR` | 332 battle sets, each on a 2048-byte sector; each enemy slot a 1164-byte record (byte 0 = type - 0x100, byte 2 = boss) and an SDR model | The enemies: **121 types** (0x100-0x1A1), each drawn by the kit in its idle pose (`MOTION/GROUPg/nnn/IDLE_nnn.MTN`) as `foe/<type>` | The first battle's enemy (type 0x114) rebuilt from it equals that battle's video memory byte for byte: pixels at (384, 256), palette at (0, 249); its live part angles in RAM fit `IDLE_020` (mean error 0.31/4096). The same file on all four discs. Full format: `docs/kit-monsters.md`. T |

Formats:
- **.TEX:** u32 `0xFFFFFFFF`, u32 id, u32 file size, u16 1, u16 width (byte 14), u16 height (16), u8 1, u8 bits per pixel
  (19), u32 0; the palette (256 PlayStation colours) at byte 24; then the pixels, one byte each.
- **TX4 / TX8** (`"TX4 "`, `"TX8 "`, `"TX41"`, `"TX81"`): entries back to back, each u32 magic, u32 entry size, u16 width,
  u16 height, u8 bits per pixel (4 or 8), three bytes `0xAB`, the palettes (16 or 256 colours each, as many as the entry size
  leaves room for: (size - 16 - pixel bytes) / palette bytes; four in TAROT.KD8 and MEMFONT.TX4, one elsewhere seen), the pixels
  (4-bit: the low nibble is the left pixel).
- **STR** (movies): see `app/assets/link/kdstr.js`'s header: video sectors start `0x0160 0x8001`, then chunk, chunks, frame
  number, data size, width, height; 2016 bytes of frame data each. MPEG-1's AC table and default intra matrix, column-major
  macroblocks, Cr Cb Y1-Y4.
- A PlayStation colour of `0x0000` is see-through.

Before 0.2, the launcher shipped the game's menu font as `kfont.js` (from Link 1.2) and the page had it again as `FONT_PNG`;
none of it came forward.

### Camera pictures and room plans (established 2026-12-11)
0.1's MAP showed each room as a picture (92, in its `img/room`) with the camera's picture beside it (287, `img/bg`), made by a
tool that's lost. 0.6 makes both on the device from the room files (below), and `tests/kit/old_pics_check.py` compares them with
0.1's by numbers only:

| Picture | Where | How it's made | Against 0.1's |
|---|---|---|---|
| A camera's picture, 320 x 240 | Section 0 of its room file (`KMC`) | 4 or 5 palettes and 4 sheets of 128 x 256 8-bit pixels, then groups of 16 x 16 tiles placed on the screen with a depth each (8000 the background; less is drawn over the characters), and animations that step through groups. Drawn far to near, each animation's first frame, no blending; colour 0 is clear. The full layout is in `kdmap.js`'s header | All 288 files read exactly to their section's end. 287 against 0.1's JPEGs: a median difference of 3.4 of 255, the worst 6.8 (JPEG's loss, and other frames of some animated tiles; blending by the group's flags made it worse). 0.1 had none for 50702, which is all black. Two files hold the same picture. T |
| A room's plan, long side 256 | Section 1, the floor (the triangles with their zones and bytes 37-39) | Fitted to 240 with 8 to spare; greys lighter the higher the floor; exits orange, the save point green, stairs (zones 64-95, 154-159) lilac, other event zones (10-63, 144) blue-green, byte 37 set tan, blocked (u16 +38 bit 15) dark; a white line round the floor's edge. Every colour rule was worked out from 0.1's pictures' numbers | Drawn in 0.1's own frames: 92.4% of pixels the same kind of colour, 84.9% within 12 of 255, a mean difference of 10.9. 0.1's frames: the same scale in 89 rooms (`kdmap_test.js`). Not reproduced: some lines 0.1 drew inside the floor (no field of the triangles explains them). t |

**The border's room** (0.24; `KDArt.BORDER`, `RoomBorder.ART`) is the picture of `MDT/AZU/AZU01020.MDT`: room 62, first sector 67727 on all four discs, the same
picture from each (`tests/kit/kdart_test.js`). Beside a 4:3 picture on a 16:9 screen the outer 53 columns at each side show, so the 288 pictures (and the 78 fights'
floors, then taken for pictures too) were ranked by those: how light they are, how little of them is black, how alike the two sides are (one of them mirrored). This one is among the best. The
middle one of the 288 has a light of 19 of 255 on the whole (0.299 R + 0.587 G + 0.114 B); the border is brought to 18, so that it doesn't outshine the game. T

**Nothing lies beside a room's picture** (2026-12-31, all 288 files read, numbers only). Every camera's tiles cover x 0 to 319 and y 0 to 239, no tile reaches over an edge, and no sheet has a dot with something in it that no tile takes. The size in the file is always
320 x 240, so no room scrolls. The 288 files hold 246 different views, the others are variants of one of them. No two different views of a room are from one spot: the nearest two are 5 units apart and nearly the same view (`HAB00010`, `HAB00011`), all others 60 or more.
So no room has more of its picture for a 16:9 screen, and neither have the save point's screens, which lie over it. T

**How a fight is drawn** (2026-12-31, from the draw lists of running fights in the driver: the first one, a random one in room 81, the last one). All of it is 3D, and the game sends what lies past both edges of the 4:3 picture by itself:
- **Behind:** two shaded rectangles from x 0 to 320, one above the other: a colour at the top that is black from a line between y 23 and y 74 on, by the view, and black below it.
- **The floor:** the fight's `BDT` file as 256 textured pieces (0x2C, colour 808080) of 16 x 16 dots, every cell of its 256 x 256 dots once, from pages (128, 256) and (192, 256). In a wide view all 256 are sent, in a close one about 61: pieces that are too large or behind the camera are left out, in 4:3 too.
  Lying beside the screen is no reason to be left out (x -951 to 1,023 in room 81).
- **The figures:** shaded, textured triangles and quads, each figure with a page and a palette of its own (`CAP_KO` at page (512, 256), `CAP_ED` at (576, 256), `CAP_JA` at (768, 256)). Beside the screen they are sent whole as well: with the menu open in room 81 Koudelka stands at x 323 to 354, all 278 pieces of her. Shadows and flashes are from page (0, 256).
- **The windows** alone have draw areas of their own: the commands x 8 to 84, y 167 to 226, the party's lines x 84 to 317, y 167 to 222.
- **54 columns further at each side** (a 16:9 picture is 428 x 240) the sides are filled like the picture's own edges on every one of the 78 floors: 46 to 74 % of their dots are dark, at the edges 46 to 76 %. In 236 moments of three fights played on, the floor had no gap at the sides; in the middle it had one twice, 138 dots at most, the game's own.
- **What ends at the old edges** and has to be drawn further in a wide picture: the two rectangles behind, and the flashes over the whole screen (textured, half see-through, x 0 to 320, y 0 to 240, uv (32, 16) to (46, 30)). And while it opens, a fight lays the picture before, out of the other buffer, half see-through over the new one (two quads at 15 bits; frame by frame below).
  The flashes come with the spells too (u 64 on, v 0 or 16, palettes (0, 249), (0, 253), (0, 254) and (256, 240)); their texture is a gradient of 76 values. T
- **Only drawing touches the two picture buffers in a fight:** nothing is uploaded there, read from there or filled, and the one copy in video memory is (0, 0) onto itself, 2 x 1 (four fights, some 1,580 looks of three pictures each). So the draw lists hold all that a wide picture
  needs (`core/wide/kd_wide.c`). T

**Into a fight and out of it** (2026-12-31, room 81, every frame, numbers only). T

| Frames from the step | A+0x368, A+0x398 | The picture |
|---|---|---|
| 0 to 131 | 2, 1 | The room's last picture turns, grows and goes dark: two quads at 15 bits, half see-through, colour b0a0a0, take it out of the other buffer (pages 5 and 7 into buffer 0, 0 and 2 into buffer 1; u 0 to 160 and 32 to 191, v 0 to 239). Their corners go from (-1, -1) on to about (-50, -79), (365, -49) and (341, 286) |
| 132 to about 194 | 2, 2 | Black |
| 195 to 349 | 2, 2 | The fight, still without the two rectangles behind it. Last of all come the same two quads, colour f7f7f7 and 4 less with every picture: the picture before, 1.47 times as large up to about 247, then about its own size, turned some 6.5 degrees and drifting outwards. From about 254 to 310 they leave up to 26 columns open at the lower right and upper left corner of the 4:3 picture itself, so a brighter wedge shows there for about a second |
| from 350 on | 2, 2 | All of it |

The last fight opens without those quads, and in some 13,700 frames of fights played on there were none either. A fight that is won ends with a rectangle over the whole picture that takes light away (0x62, colour 202020 and up): black in about five pictures, some 80 black ones, then scene 1 with
A+0x398 1.

**The camera in a room file** (the 176 bytes from the second `\1\0MK`, counted from its first byte; 2026-12-31): byte 16 a kind (1 in 87 files, 2 in 200, 0 in one); s32 x, y, z of its place at +20, +24, +28; s16 at +36 the GTE's H, 143 to 1,787 and 0 in one file (the H found in the GTE of four field states, 179, 390, 299 and 171, is
each time one the files have); s16 angles at +40, +42 and +44, 4096 a full turn. Places and angles weren't held against the running game, and the rest isn't worked out. A fight's GTE had other values of H (646, 302, 752) than the `BDT` files it was held against (three, from 558 to 1,396). t

**The title, the menus and the other flat screens** (2026-12-31, each opened in the driver and read off its draw lists and video memory, numbers only). The game's two picture buffers lie side by side, at (0, 0) and (320, 0). The light, 0 to 255, is that of the outermost columns, left and right:

| Screen | What it is made of | Light at the edges |
|---|---|---|
| The title: PRESS START, then the row NEW GAME, CONTINUE, OPTION | Its painting, `BACK1` at (704, 0) and `BACK2` at (832, 0), as two sprites of 160 x 240 under the palettes (0, 241) and (0, 242); both stay in video memory in fights and in the menu too. The words over it: PRESS START x 102 to 230, the row x 48 to 282 | 0.1 and 2.6; the first 31 columns are black |
| OPTIONS, and CONTINUE's card, list and question | The same painting at a brightness of 2 of 128, so black, and windows over it | 0 and 0 |
| The game's own menu (TRIANGLE): eight pages and what's under them, 31 layouts | A black rectangle of 320 x 240; windows of parchment between x 9 and 311, the first page's list at 225 to 319; the party's faces and cards; a lamp (x 128 to 288, y 48 to 240) and Koudelka as a 3D model. Nothing of the room is in video memory then | 0 and 0 |
| Its formation page | The floor at x 108 to 347: 28 dots of it lie past the right edge | 0 and 3.4 |
| Its settings page | The picture of a pad from x -16 on: 16 dots of it lie past the left edge | 0 and 0 |
| Its map | x 0 to 320, y 32 to 224 | 0 and 0 |
| The save point's screens | Windows over the room's picture, which isn't dimmed | The room's |
| Waiting for a disc | `DISK/DISK1.TX8` to `DISK4.TX8`, 384 x 256 each, the painting in the left 320 x 240 | 27.8 and 73.9 |
| Scene 5: GAME OVER (A+0x338 0) and THE END (A+0x338 1, 26,400 frames after `end_won`) | A picture each; `MENU/GAMEOVER/OVER1.TX8` has five, all nearly black at both edges | 0 and 0 |
| The credits | Letters on black | 0 and 0 |

T

**How the flat screens come and go** (2026-12-31, every frame, numbers only). T
- **From power-on:** 640 x 480 up to frame 207, 256 x 240 up to 216, then 320 x 240. Scene 0 is there from frame 312 (A+0x398 1, and 2 from 377), black, and the opening movie, 24 bits, from 429: a black second of the title's scene comes before its movie.
- **The title** comes up out of black, some 160 black frames after its movie ends or is cut off: its two sprites at a colour that rises from 000000 to 808080 by 020202 a picture. NEW GAME takes it down the same way, and about 300 black pictures later scene 1 is there. Left alone for about 550 frames it starts its movie again, from a
  black picture.
- **Waiting for a disc** is scene 0 as well, with A+0x398 2 and `0x800AE630` 0 like the title: only what is drawn tells the two apart. It has three sprites, 128, 128 and 64 dots wide, from the pages (128, 256), (192, 256) and (256, 256) under the palette (0, 241), colour 787878; the title's two come from (704, 0) and (832, 0). With
  the right disc in, scene 1 with A+0x398 1 follows 600 to 800 frames later, from a black picture. A wrong disc changes nothing.
- **Scene 5,** both ends: three such sprites, colour 7f7f7f, and the rectangle 0x62 to fade with. CROSS at THE END starts the console again: 256 x 240, and no A for some frames.
- **The credits:** 66 pieces a picture, among them a black rectangle, half see-through, over all of it; the letters are rows of 160 x 8 at 4 bits from the pages (640, 0), (896, 0) and (960, 0), and scroll up.

### Room files (established 2026-12-09)
`MDT/<area>/<area><room 2><camera 1><variant 1>.MDT`: 288 files, 92 rooms (the first five letters name the room), the same bytes
at the same sectors on all four discs. `kdmap.js` reads the first file of each room, sections 1 and 2 only (two ranged reads).
Its header has the full layout; in short:

| Part | Format | How it was established |
|---|---|---|
| Header | `"mdt0"`, u32 size - 12, u32 `0x5A5A5A08`, eight (u32 offset, u32 size) pairs at 12-0x4B | All 288 files. Section 0 is the camera's background picture (`KMC`, read from 0.6: above); 1-5 are the same in all of a room's camera files; 6 and 7 the same in every file. T |
| Section 1, the floor | u16 count at +14, s32 x, y, z offset at +16, +20, +24; 40-byte triangles from +64: three (s16 x, y, z, 0) at +12, +20, +28, zone byte at +36, flag bits at +37 and +38 | Drawn x right, z up, it matches 0.7's 92 room pictures (made by the lost tool) at 0.98 overlap on average, 0.96 at worst, once the offset is added. The leader's position in slot 1's RAM falls on room 89's floor. Zone triangles can lie over floor ones (21 exact repeats). T |
| Section 2, the script | `RURI0110` after "SACNOTH "; a stack machine; instruction lengths, the game routines used and the patterns are in `kdmap.js` | Every room's code reads through cleanly with those lengths, and every jump lands on an instruction. What each routine number does was read from how the rooms use it, then checked against 0.7's table (below). t |

| Section 1's triangles | Byte 38 bit 7 (0x8000 of the u16 at +38): not walkable. Byte 37: the group that routine 140 shuts and opens, 0 none. Bit 7 (0x80) of the same u16: a raised step that joins what it touches. Where triangles lie on one another the topmost decides (y grows downward) | The leader can't be walked onto them. T. The rest (code, 2026-12-26): with it every door and thing the story needs can be walked to when the script lets one, and not before |
| Section 3, the monsters | 8-byte entries (u32 the disc sector, inside `MONSTER/BIM.AR`; u32 the length; 0 none), 5 of them, 10 in rooms 22 and 54. Of each five, the first is the scripted fight's set, the other four the random groups | 2026-12-24: every sector and length falls exactly on a set of `BIM.AR`; the driver's fights in rooms 1, 81, 90, 91 and 92 had the types listed. 90 rooms have monsters, at most 8 kinds in one, 121 kinds and 332 sets in all; 4 rooms list a fight no script starts ("The rooms' scripts"). T |
| Sections 4 and 5 | Sound | By their heads. t |

**A set in `BIM.AR`:** the first 40,960 bytes, then its records on 2048-byte steps: 1,164 bytes (byte 0 the kind = type − 0x100, byte 2 boss, +30
the experience, +40 and +41 the first and last item it can drop), then its model (`0112`, its size at +8 after its first 12
bytes); the next record is at the 2048-step after offset + 1,164 + 12 + size. **The record's +4 and +12 are packed stat bytes, not
hit points** (the live maximum is something else: 1,764 for a 0x175). The bosses' own drops: 0x190 (room 13) item 99, 0x11D (19) 97, 0x191 (31) 98,
0x192 (37) 93, 0x107 (39) 110 with 0x12D beside it 109, 0x193 (48) 100, 0x19A (26) 112, 0x19C (22) 95, 0x165 (88) 96, the Pendant.

What `kdmap.js` takes from them, and how it compares with Koudelka Link 0.7's hand-made `ROOMS` (numbers only,
`tests/kit/kdmap_test.js`):
- **Seen flag** (0.7's `mk`): the flag the room's starting routine sets first thing. 92 of 92.
- **Exits**: a routine that calls a go-to-room routine (12, 13, 15; 14 is a scene and isn't counted), and the floor zone (or event)
  of the switch case it's called under. All 182 of 0.7's, at its spots (181 within 14 of its pixels; 0.7 has room 70's two
  doors to 76 as one). 8 more that 0.7 didn't list (rooms 4, 70, 84, 86, 90-92); 5 have no spot on the floor (84 to 86, 86 to 84, 90 to
  89, 91 to 90, 92 to 91): leftovers that nobody can take, so there is no way back from the wall and none down the tower (2026-12-26).
- **Locks**: the flag tests (routine 52, compared with numbers, joined by && and ||) the go-to calls sit under. 30 open on the
  same flags as 0.7's (some written shorter, the same logic); 4 differ because the script says more than 0.7 had: 49 to 50
  (flag 107 only picks the room's version), 55 to 54 (also opens with 123 clear, to another version of 54), 61 to 62 (also
  opens once flag 277 is set), 70 to 76 (two doors). 10 locks 0.7 didn't have, mostly doors that do nothing until a story flag.
  On slot 1's flags, the page and Python agree on all 45 (5 shut). Three doors have none but a floor that is shut: 50 to 68, 56 to 61, 65 to 67
  (above; `guide.js` puts them on the map as locks, `mend`).
- **Items**: all 99, by flag and item number, at 0.7's spots; hidden or not the same as 0.7 for all 81 with a spot (22 hidden,
  which 0.7 drew dashed: the pickup routine sets the flag itself instead of calling the helper that also takes the item's marker
  away). 17 have no spot: gifts (routine 115 next to a flag set), 2 of them unnamed (no message names them).
- **Save points**: zone 160, all 9, at 0.7's spots. Names from the room's event 15; room 88's has none (0.7's name was its own).
- **Captions**: shown by the starting routine (style `0x60 0x60`) in 30 rooms. 0.7's floor labels (1F, B1, ...) can't be made:
  each room's floor height is its own (most near 0), and the areas cross floors. The page shows the caption, or the last one
  the game showed.

## Warps and staging
None in the app. In the driver a state is moved by walking it (`kd_walk.py`), or within a room by writing the leader's x, y and z.

## Traps
- The discs are cdzs CHDs: see Discs.
- RetroAchievements numbers RAM from 0. Write the full address everywhere else.
- Level-up bonus points move: use `[A+0x358]` (Party).
- The scene is at `[0x800AF470]`+0x368, a pointer away. An earlier draft of this file wrote `0x800AF7D8`, adding
  0x368 to the root's own address; that was wrong.
- In a new game Edward's and James's character pointers are already in P+0xC0, before they join: the party is the
  first G+0x1FB of them.
- The title menu's CONTINUE is RIGHT, not DOWN (DOWN is the options screen, which also counts as one menu open).
- The game's title templates sit in RAM from boot (`0x800B7CC0`, `0x800B7D60`): search for a save's own bytes, not
  "BASLUS-01051" or "KDL", to tell whether the card was read. Card titles are Shift-JIS.
- Save states: look at the file before the core does, keep the discs in their places, and put the state's disc in first ("Save states").
- `0x800AE630` is a level, not a set of bits, and a message window counts as a menu: A+0x4C0 tells them apart.
- A+0x398 is a scene's load. For a door read `0x800AF410` or P+0x1A4.
- RA's slot and the old page's item record start 0x18 apart, and RA's record and the page's character object 0x410
  apart. Say which base an offset is from.

## Unknowns
- The camera.
- Which disc is in (a RAM byte, or the room number's range).
- Where the game shows card 3 of TAROT.KD8, and LOGO8.TEX.

### Enemy names

In the app since 0.16: `app/assets/link/foenames.js`, by the full type ID at enemy +0x404, in decimal (256 + kind). Over it, name by name, goes an optional
Koudelka-enemies.json with the same keys, in link/ or beside a selected disc; from 0.13 to 0.15 that file was all there was.
The names come from the recovered 0.1 LINK window.MON list, not confirmed game strings. They match RetroAchievements' code notes (enemy +0x404): all 121
numbers and 115 of the names; the other six are bosses worded differently (checked 2026-12-25).
All 121 kinds match Disc 1 BIM.AR boss byte +2, XP +30 and both drops +40/+41; the list's base and top are the packed bytes at +4 and
+12 (corrected 2026-12-24: stat bytes, not hit points).
A number in neither keeps its slot letter. Restart the app after adding or changing the file.
