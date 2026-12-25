# Koudelka (USA): enemy pictures and party portraits from the disc

Worked out on 2026-12-09 for Koudelka Dual 0.3, from Disc 1 by numbers only: no picture was looked at or kept. Formats and numbers
only; no game data. The app makes the pictures on the device from the player's own disc (the menu's kit, `RAM-MAP.md`, "First-start
capture").

| File | What it is |
|---|---|
| `app/assets/link/kdmonster.js` | The decoder and renderer (no dependencies; Node `module.exports`, browser `window.KDMonster`). |
| `app/assets/link/kdart.js` | The kit: lists and makes its pictures (`KDArt.steps`, `KDArt.make`), reading the disc through `rahash.js`'s `RH.open`. |
| `tests/kit/kdart_test.js` | All 126 pictures from Disc 1, the lists of all four discs; numbers only. |
| `tests/kit/vram_check.js` | The first battle's enemy and Koudelka's textures against the save state's video memory, byte for byte. |

**All four discs hold the same `MONSTER/BIM.AR` (43,243,520 bytes, one MD5), `MODEL/CAP_KO/ED/JA.SDR` and 61 idle motions, and list the
same 121 types with the same model hashes** (2026-12-09), so any chosen disc makes the same kit.

## API

| Call | Returns |
|---|---|
| `await list(read)` | 121 entries: `{i, type, kind, variant A/B/C/boss, boss, motion, off, len, parts, texW, texH, bpp, hash}`. |
| `await picture(read, i, opt)` | `{w, h, rgba}`. `rgba` is a `Uint32Array` of 0xAABBGGRR words, and alpha 0 is see-through. The default size fits 256 by 190 px. |
| `await texture(read, i)` | `{w, h, bpp, clut, pix}`, the texture as the game uploads it. |
| `await portraits(read, opt)` | `[{name, w, h, rgba}]` for Koudelka, Edward and James. Default size 48 by 64. |

How `read` works:
- `read(path)` returns the bytes of a disc file, for example `MONSTER/BIM.AR`.
- If `read.range(path, off, len)` and `read.size(path)` exist, BIM.AR (43 MB) is read 4 MB at a time and never held whole.
- Otherwise BIM.AR is read once per reader and kept. `forget(read)` releases it.

Options for `opt`:
- View: `yaw` (default 25°), `pitch` (12°) and supersampling `ss` (2).
- Pose: `frame` (IDLE frame, default 0) and `rest` (use the model's own pose instead).
- `parts`: a subset of parts to draw.
- `semi`: `'add'` (default) or `'avg'`.

## BIM.AR: what is inside

**Size and entries.** `MONSTER/BIM.AR` is 43,243,520 bytes. It holds 332 battle sets ("entries"), each starting on a 2048-byte sector and each beginning with the same 596-byte head.
- No index table was found. The search covered BIN, SLUS, MODEL, MOTION, MENU, DATA and BDT for the entry offsets and sector numbers. Scanning is cheap: 0.1 s from a file, about 1.5 s from the CHD.

**One entry, in order:**

| Offset in the entry | Contents |
|---|---|
| +0 | Code and data, about 23 KB. In the first battle the entry sits as one block in RAM at 0x800D5DAC (see "Monster ID → entry", below). |
| up to +33824 | `*` fill. |
| +33824 | A `BTCM` block. |
| +38912 | Slot header: u16 pairs, then per-slot buffer sizes. Not decoded. |
| +40960 | The first enemy slot. |

**Slots.** Each slot is a 1164-byte stats record at a 2048-aligned offset, followed straight away by that slot's model (the first model is at +42124). The next slot's record starts at the next 2048 boundary, and the gap is filled with 0xFF.
- An entry holds 1, 2 or 3 slots: 125 entries have one model, 172 have two and 35 have three.
- In the stats record, byte 0 is the **kind** (enemy type − 0x100) and byte 2 is a boss flag. The other fields (HP and so on) are not decoded.

**Finding slots.** Scan every sector q for an SDR header at q+1164:
- magic `0112`;
- u16 at +6 equal to 1;
- part count below 200;
- texture width and height each 64, 128 or 256;
- bpp 4 or 8.

`list()` keeps the first slot for each kind.

**Types.**
- There are 121 distinct types: A 39, B 32, C 33 and 17 bosses.
- Variant ranges:
  - A kinds: 0x00–0x2F.
  - B kinds: A + 0x30.
  - C kinds: A + 0x60.
  - Bosses: 0x90–0xA1.
- B and C models have the same parts and size as their A model, but a different texture, CLUT and geometry bytes.
- There are 119 distinct model blobs:
  - 0x13F is byte-identical to 0x10F.
  - 0x1A1 (Elaine B) is byte-identical to 0x19F.

### SDR model (the same format for monsters and for `MODEL/CAP_*.SDR`)

**Header.** 24 bytes:

| Offset | Size | Field |
|---|---|---|
| +0 | 4 | `'0112'` |
| +4 | u16 | parts |
| +6 | u16 | 1 |
| +8 | u32 | size of everything after the first 12 bytes |
| +12 | u16 | 1 |
| +14 | u16 | texW |
| +16 | u16 | texH |
| +18 | u8 | 1 |
| +19 | u8 | bpp |
| +20 | u16, u16 | not decoded |

**CLUT and texels.**
- The CLUT follows the header: 256 entries of u16 for 8bpp (16 for 4bpp), in 15-bit colour.
- Colour 0x0000 is see-through, and bit 15 (STP) marks the texels a semi-transparent face blends.
- Then the texW × texH texels follow. All 121 monsters are 8bpp; the 4bpp path is untested.

**Parts.** Each part starts with a 64-byte header:

| Offset | Size | Field |
|---|---|---|
| +0 | u16 | id |
| +2 | u16 | vertices |
| +4 | u16 | flags |
| +6 | u16 | triangles |
| +8 | u16 | quads |
| +10 | i16 | parent |
| +12 | i32 × 3 | translation |
| +30 | u16 | null type |
| +32 | 32 bytes | name (ASCII, for example `Head`, `Hair`, `Neck`, `HandR_nul`) |

After the header come:
- **Vertices**, 16 bytes each: i16 x, y, z, then 2 pad bytes; i16 nx, ny, nz, then 2 pad bytes.
- **Triangles**, 28 bytes each:
  - u8 flags; vertex indices as u16 at +2, +4 and +6; i16 normal at +8.
  - If flags & 2 (lit): UVs at +16 and colour+command at +24.
  - Otherwise: colour+command at +16 and UVs at +20.
- **Quads**, 32 bytes each:
  - flags at +0; indices at +4 to +10; normal at +12.
  - If lit: UVs at +20 and colour+command at +28.
  - Otherwise: colour+command at +20 and UVs at +24.
  - A quad is drawn as (v0,v1,v2) and (v1,v2,v3).
- The **command byte** is the GPU primitive:
  - 0x24 / 0x2C: flat textured.
  - 0x34 / 0x3C: gouraud textured.
  - +2 means semi-transparent.
  - Kinds seen across all models (flags & 0x2F / cmd), with face counts:

    | Kind | Faces |
    |---|---|
    | e/34 | 17,934 |
    | f/3c | 24,609 |
    | e/36 | 1,665 |
    | f/3e | 2,933 |
    | 2e/34 and 2f/3c | 279 |
    | 2c/26 and 2d/2e | 36 |
    | 8/24, 9/2c, d/2c and a/34 | the rest |

**The model's own pose.** After the last part, a 2-frame MTN (see below) holds the model's own pose. For 88 of the 121 monsters it equals IDLE frame 0.

**Sanity check.** Over all 47,714 faces: 6 have a UV outside the texture, and 0.5% have a UV centroid on a see-through texel. Winding is not consistent (on the Werewolf, 487 faces agree with their normal and 390 do not), so the renderer draws both sides.

### MTN motion (`MOTION/GROUPg/nnn/*.MTN`, and the tail of each SDR)

**Header.** 12 bytes: `"01"`, then u16 fields. The field at +6 is the number of bones and the field at +8 is the number of frames.

**Root track.** Starting at +12, one 16-byte record per frame: a u32 (meaning not known) followed by i32 x, y, z. This is the translation of part 1 (`Kosi_nul`/`koshi_nul`).

**Keys.**
- After the root track comes one more u32, and the keys start at 12 + 16·frames + 4. This was checked on every IDLE file; the code also accepts the keys starting at 12 + 16·frames.
- Keys are stored for each frame, then for each bone: 12 bytes holding u16 bone (= k mod bones), i16 rx, ry, rz (4096 = one turn), u16, and u16 time.
- Bone b drives part b.
- A model can have more parts than bones: the Werewolf has 38 parts and 37 bones, with `damage_nul` not animated.

**Posing.**
- local = Rz·Ry·Rx.
- Part 1's translation comes from the root track; every other part uses its own translation.
- world = parent·local, and the offset is parent·t + parent's offset.

### Rebuilding the VRAM texture

- **8bpp model:** the texels go to VRAM as (texW/2) × texH halfwords, unchanged, and the 256-entry CLUT is one VRAM row of 256 halfwords.
- **4bpp:** this would be texW/4 halfwords wide with a 16-entry CLUT. It is untested.
- **Result:** `texture()` returns exactly what the game uploads, verified byte for byte (see below).

## Monster ID → BIM.AR entry → MOTION

**From RAM to the picture:**
- RAM's enemy objects are at `[0x800AFA58 + 4i]`, and **type = u16 at object + 0x404 = 0x100 + kind**.
- `list()` has one entry per type, so a type picks its picture directly.

**From kind to motion:**
- Motion folder f = kind for bosses (kind ≥ 0x90); otherwise f = kind mod 0x30, because B and C share the A motions.
- Group: f < 20 → GROUP1, f < 40 → GROUP2, f < 144 → GROUP3, otherwise GROUP4.
- The idle file is `MOTION/GROUPg/fff/IDLE_fff.MTN`.
- Folders on Disc 1:
  - GROUP1: 000–019, with no 016.
  - GROUP2: 020–038.
  - GROUP3: 040–045.
  - GROUP4: 144–160.
- Kind 161 (Elaine B, 0x1A1) has no folder, so it borrows the IDLE of the type with the same model (0x19F, folder 159).

**How this was established (save state `newgame`, the first battle, pcsx_rearmed):**

1. **The type in RAM.** Enemy 1's object is at 0x80171890, and its type is 0x114.
2. **The entry.** BIM.AR entry 4 (sector 282) is the only entry whose first slot is kind 0x14. Its BTCM block is in RAM at 0x800DE1CC, which is 0x800D5DAC + 33824, so the entry is loaded there as one block.
3. **The texture.** The texture and CLUT rebuilt from that slot equal the VRAM rectangle byte for byte:

   | | VRAM position | Rows equal |
   |---|---|---|
   | Texels | (384, 256), 128 × 256 halfwords | 256 of 256 |
   | CLUT | (0, 249) | found |

   `tests/kit/vram_check.js` repeats this, reading the disc and the state the way the app does.
4. **The party's texture.** Koudelka's `MODEL/CAP_KO.SDR` texture is also byte-exact in the same VRAM: texels at (512, 256), CLUT at (0, 251).
5. **The motion and bones.** The Werewolf's live part records are in RAM at 0x801C1FE8 + 108·(part − 1): angles at +40, translation at +48, and part id at +72 (there is no record for `Root_nul`).
   - They fit `GROUP2/020/IDLE_020.MTN` (folder 020 = kind 0x14), between frames 15 and 16 at t = 0.60.
   - The mean angle error is 0.31/4096 over 36 parts × 3 axes, with bone b = part b.
   - The interpolated root y (−1424) equals the live part-1 y.
6. **The Euler order.** Rz·Ry·Rx reproduces the game's own part matrices found in RAM, with errors of a few units in 4096.
7. **The face commands.** All 877 Werewolf faces were found as GPU packets in RAM (matched on their CLUT+UV word).
   - The command bytes are the file's own; the few mismatches come from collisions on the UV word.
   - Every packet's tpage has blend mode 1 (B+F, additive). That is why `semi: 'add'` is the default.
8. **The facing.** Models face −z, and y points down. For all three CAP models and the Werewolf, the feet reach 200–250 units toward −z but only 20–75 toward +z, and the faces lean toward −z too. The renderer's camera looks along +z, so it sees the front.

**Not decoded:** which entry an encounter loads (the encounter → entry table). It isn't needed, because the type in RAM selects the picture.

## Portraits

**Corrected 2026-12-09 (0.4): the 2D portraits are on the disc; this section's finding was wrong.** `MENU/MEMFONT.TX4` holds the
party's 32 x 40 faces and `MENU/TAROT.KD8` their 52 x 96 tarot cards (RAM-MAP, "Pictures on the disc"). Both are TX41/TX81 entries
with **four palettes** before the pixels; check 2 below read them with one, so the pixels started 96 or 1536 bytes early and the faces
came out shifted and in the wrong colours. Check 1 matched the menu's video memory against files the same way and credited
MEMFONT.TX4 only as letters. `KDArt.tx` now counts the palettes from the entry size. Since 0.4 the kit uses the faces and cards and
`portraits()` below is no longer called; it stays for reference. What was written then:

No 2D portraits of the party were found on Disc 1. Three checks supported this:

1. **What the battle and menu screens load.** Every 32-byte chunk (16 halfwords) of VRAM from the battle (`newgame`) and from the in-game menu (`menu_triangle`) was matched against every Disc 1 file (`kdre/vmatch.js`).
   - The only picture sources found were: FONTS.FT4, MEMFONT.TX4, BACK1/2.TEX, OPTION/NEWGAME/CONTINUE.TEX, SHADOW.TEX, CAP_KO.SDR, IT_*.SDR, BIM.AR, BT*.BDT, plus stray single chunks.
   - None of them is a face.
2. **Every TX picture file.** All TX4/TX8 entries outside MONSTER, MOTION and BDT were scanned for face-sized pictures or ink blobs (24–48 × 28–56).
   - Files covered: FORMATN, GAMEOVER, ITEMS 001.TX4 (230 pages) and 001.TX8 (136 pages), LAMPBG, MEMFONT, MEMICON, MENUHELP, MENUMAPS, MENUPAD, PICMES (77 pages) and TAROT.
   - The only hits were 4 blobs on ITEMS/001.TX8 pages, which are item pictures.
3. **The FMV movies (STR).** These were not searched.

**So `portraits()` renders heads from the party's battle models (0.3's kit only):**
- Models: `MODEL/CAP_KO.SDR` (20 parts), `CAP_ED.SDR` (20) and `CAP_JA.SDR` (19). They use the SDR format above, with a 2-frame pose of their own.
- Parts drawn: `Head`, the parts under it (`Hair`) and its `Neck`. That is 3 parts for Koudelka and Edward and 2 for James, who has no Hair part.
- View: yaw 20°, pitch 5°, 4× supersampling.
- Other models with the same layout, which could also be used: `SHAPE_KO.SDR` (22 parts, with Damage_nul and HandL_nul) and `CAP_AL.SDR` (19 parts).
- `MODEL/PLAYERS.SDP` starts `SDP_` / `CAPK`, followed by offsets. Its layout is not decoded.

## Rendering choices (kdmonster.js)

- **Projection and pose.** Orthographic with a 3/4 view (yaw 25°, pitch 12°), posed on IDLE frame 0.
- **Size.** Each picture is scaled to fit 256 × 190 px. On Disc 1 the heights run from 100 to 190 px.
- **Lighting.** Flat and two-sided:
  - Lit faces (flags & 2) are shaded 0.62 + 0.55·|n·L|.
  - Unlit faces use their own colour × rgb/128.
  - The game lights each vertex on the GTE; this is an approximation.
- **Depth and texels.** A z-buffer is used, and texel colour 0 is skipped.
- **Semi-transparent faces.** These are drawn in a second pass, and only their STP texels blend:
  - B+F, clamped, over ink.
  - Over the see-through background, the light goes into alpha.
- **Antialiasing.** 2× supersampling, then box downsampling with alpha.

## Open questions

- **Joint gaps.**
  - Giant Roach (0x100): the parts directly under `koshi_nul` sit 283 and 286 units from their parent.
  - Some bosses have gaps of 500–600 units.
  - These may be real offsets, such as wings or magic nulls, or something not decoded in part 1 / the root track. The pictures are not flagged by the checks.
- **Face flag 0x20.** Its meaning is unknown (279 faces). The Werewolf has none, so the RAM packet test could not settle it. It is treated as not semi-transparent.
- **Unread fields.** The u32 in each root-track record, the MTN header fields, the SDR u16 pair at +20, the stats record beyond kind and boss, and the entry's slot header.
- **Lookalikes.** 0x13F's picture equals 0x10F's, and 0x1A1's equals 0x19F's, because their models are byte-identical. In the game the B variant may be recoloured some other way.
- **Coverage of the VRAM check.** Only the first battle's monster was compared against VRAM. The other 120 rely on the format being the same for all, and every one of them parsed and rendered without a flag.
- **Other discs.** Settled: all four discs hold the same files and list the same 121 types (above).
