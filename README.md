# Koudelka Dual 0.15

*Koudelka* (PlayStation, USA, four discs) on two screens: the game on the main screen, and a companion page (the Link
screen) on the other. The Link screen shows a map of the room you're in with its doors and items, every enemy's HP and
weak points, the party's stats and skills, what each item does, which monsters live in a room, and where the story
goes next. Primariliy for Dual screen handhelds; but works with single screen ones via a slide-out LINK panel.

## AI assisted?
- Feel free to skip if you feel strongly about the topic. Initial RAM mapping and code was done with assistance of
  Claude's `Opus 5.5` and `Opus 5.6` models. Code is open source so feel free to human it up if you want to.

An unofficial fan project for Android. You need your own copy of the game: nothing from the game comes with the app.

## Design Philosophy
The goal of these projects is to take the most common complaints of a game and see if they can be mitigated through more information. Old reviews, internet forums, and videos are researched beforehand to see where extra information can help.

## What it does
- **A map of every room (MAP):** each room's own floor plan, made from your disc, with your arrow moving on it as you
  walk. A green ring is a save point. A red mark is a shut door, with LOCKED and the game's message beside the map;
  both go once it's open. Items are yellow until you take them, then grey, and hidden ones have a dashed outline.

<img width="1000" height="1294" alt="01 The map follows you" src="https://github.com/user-attachments/assets/a9c5374c-2146-4d4b-993c-6d198f76ccb1" />


- **Three map sizes and the camera's view (CAMERA VIEW):** tap the map's corner for WHOLE ROOM, NEAR or CLOSE UP.
  Closer in, the map follows you, and you can drag it to look round the room. Beside it is the picture from the game's
  camera: tap it and the two trade places.

<img width="1000" height="1294" alt="11 Map sizes and the camera view" src="https://github.com/user-attachments/assets/e2a1facd-856f-4533-bd40-0a488577e408" />


- **What lives here (WHAT LIVES HERE):** the map's other corner shows how many kinds of monster the room can have. Tap
  it for their pictures and what they drop. A kind you haven't met is dimmed, and one the story is keeping back is
  only a "?".

<img width="1000" height="1294" alt="12 What lives here" src="https://github.com/user-attachments/assets/5e46846a-ab46-4af5-a5d1-5a06157203cf" />


- **Where the story goes next (NEXT):** under the map: the next place, which door leads there (it's ringed on the map)
  and how many rooms on it is. Tap it for a hint. It never gives the hint before you tap.

<img width="1000" height="1294" alt="07 Where to go next" src="https://github.com/user-attachments/assets/1908629b-fc0d-42dc-9d52-806923e25e28" />


- **What's still open, and how far you are (STORY):** STILL OPEN lists the places worth going back to, with the way
  there. PROGRESS has a meter each for the story, the bosses, the items and the rooms. Tap it to see it part by part.

<img width="1000" height="1294" alt="14 How far you are" src="https://github.com/user-attachments/assets/40b9ebdd-c45e-4d75-b708-5045de3ef9f0" />


- **The fight on the second screen:** when a fight starts, the Link screen turns to it by itself: each enemy's
  picture, HP, level and weak points, where everyone stands, who acts next, and your party's HP, MP and weapon uses.

<img width="1000" height="1294" alt="02 Link reads the fight" src="https://github.com/user-attachments/assets/68c8c2bf-d5e9-450a-b7c9-fa30f45ac08a" />


- **What an enemy can drop (POSSIBLE DROPS):** DROP on the enemy's card says what it can leave behind and how likely
  that is. When it's one of several things, tap LIST to see them all.

<img width="1000" height="1294" alt="13 What an enemy can drop" src="https://github.com/user-attachments/assets/f0b80ff1-6454-48ce-aa68-654ca662b9a3" />


- **The party (PARTY):** each character on their tarot card, with HP, MP, the EXP to their next level, and the uses
  their weapon has left (red at 5 or fewer). Tap a card for the whole sheet. SKILLS, under the cards, has every weapon
  and magic level.

<img width="1000" height="1294" alt="18 Details on a tap" src="https://github.com/user-attachments/assets/684aa97d-beb6-4761-b5cd-340324419aad" />

<img width="1000" height="1294" alt="05 Party and skills" src="https://github.com/user-attachments/assets/44ee6a09-3c9b-4270-9acf-389e71ee25b4" />


- **What you carry (ITEMS):** tap an item for its picture, its numbers and the game's own description.

<img width="1000" height="1294" alt="06 Read what you carry" src="https://github.com/user-attachments/assets/85bb7005-94ee-43f1-bd3d-1b8f8ce3a161" />


- **Letters and diaries:** tap one in the MAP's list of the room's items to read it page by page, in the game's own
  writing.

<img width="1000" height="1294" alt="23 Read the diaries" src="https://github.com/user-attachments/assets/4669ef0f-9c7c-4aca-aef9-595b631f5198" />


- **Level-up tips (LEVEL-UP TIPS):** when the game asks where a character's new points should go, the Link screen
  suggests a spread for their role.

<img width="1000" height="1294" alt="15 Level-up tips" src="https://github.com/user-attachments/assets/810fd08c-8c7a-4d3c-879f-0e1ac3b5802b" />


- **Steps to the next fight (NEXT BATTLE):** a bar at the top of the Link screen runs down to the next random fight.

<img width="1000" height="1294" alt="17 A fight is coming" src="https://github.com/user-attachments/assets/efacab96-4c4c-4d86-a6ac-52f36b21853a" />


- **End card:** when the story ends, the Link screen shows which ending it was, your time, the party and how much you
  saw, with a field to sign. Tap the field and it fills the screen to write on with a finger. SAVE keeps the card in
  SIGNED CARDS (the pause menu, and SETTINGS > LINK PANEL). On one screen, once it's saved, the card shrinks to a
  small box beside the ending; tap it for the whole card.

<img width="1000" height="1294" alt="24 The end card (no spoilers)" src="https://github.com/user-attachments/assets/4469b38b-aef6-48aa-b661-83b7adb5cb5f" />

- **Screen looks (SCREEN LOOK):** LCD GRID, CRT CURVED or CRT FLAT over the game, the Link screen and the menus. The
  picture stays as bright as without one. Off at first.

<img width="1000" height="1294" alt="03 Four screen looks" src="https://github.com/user-attachments/assets/6aedf978-6301-4c7f-8f7a-3bbbde366dbd" />


- **Rewind (REWIND):** hold L3 and X to go back, a minute or more.

<img width="1000" height="1294" alt="04 Rewind a bad turn" src="https://github.com/user-attachments/assets/7b4a03fe-3747-472d-925e-f76584acfdea" />


- **Save states (SAVE STATES):** four slots, each with a picture and the date, plus a quick save and CONTINUE.

<img width="1000" height="1294" alt="19 Save and load from Link" src="https://github.com/user-attachments/assets/7d395af5-c41e-4551-864b-c393a5053fc9" />

<img width="1000" height="626" alt="08 The launcher and save states" src="https://github.com/user-attachments/assets/f439e021-772b-43be-a366-e7f9740b7636" />


- **One screen (SINGLE SCREEN):** the game fills the screen and the Link screen slides in over it as a panel.

<img width="1000" height="726" alt="09 One screen - Link slides in" src="https://github.com/user-attachments/assets/7077ccb0-a7ca-4824-b79e-e7920d8724c8" />


- **The launcher:** a night scene in PlayStation pixels, drawn for this app, with the music of the game's opening
  movie, which the app reads from your disc (MENU BACKDROP and MENU MUSIC change them).

- **No slowdown (NO SLOWDOWN):** fights keep a steadier pace than on the PlayStation. Walking about is as it was.
- **Fast forward:** press L3 + R1, or tap FF on the Link screen; again for normal speed. Three times the speed, no
  sound.

<img width="1000" height="1294" alt="20 Fast forward from Link" src="https://github.com/user-attachments/assets/0f123aeb-9b41-4939-8e8b-d3798fc8a696" />


- **Four discs, one memory card:** the app remembers all four discs. When the game asks for the next one, INSERT DISC
  in the pause menu puts it in.
- **Your own buttons (CONTROLLER BUTTONS):** every button, hotkey and L3 combo on a button you choose.

- **Saves in and out (MEMORY CARD):** bring in a memory card from RetroArch or another emulator, or take yours out.
- **Your own GameShark codes (MODS):** typed in, or from a `mods.txt`. The end card says when codes were used.
- **Tours:** the launcher and the Link screen each show a short tour the first time, saying what each part does. APP
  TOUR (SETTINGS > GAMEPLAY, from the launcher, and the Link screen's SET) shows them again.

<img width="1000" height="1294" alt="21 A tour of Link" src="https://github.com/user-attachments/assets/9dd66dc0-c40e-44ad-b26d-66eb710382a1" />


- **RetroAchievements (softcore):** log in with your RetroAchievements.org account and earn *Koudelka*'s achievements
  as you play. ACHIEVEMENTS lists the whole set with badges, points, what you have and how far along the counted ones
  are.

## What you need
- **Android 6.0 or newer**, 64-bit (arm64-v8a).
- **Two screens or One** for the full layout. Played on the Retroid Pocket Duo. On one screen, the Link screen slides in over
  the game (see Screens).
- **Your own *Koudelka* (USA) discs**, all four (SLUS-01051, SLUS-01100, SLUS-01101 and SLUS-01102), each as a `.chd`,
  or a `.bin` with its `.cue`. The app looks at each disc when you pick it and refuses any other game: NOT KOUDELKA
  (USA). The European and Japanese discs aren't accepted. `.img`, `.iso` and `.pbp` files work too, some with limits
  (see Known issues).
- **No BIOS file:** one is built in. Your own can be used (SETTINGS > SYSTEM > BIOS).
- **RetroAchievements (softcore):** SETTINGS > RETROACHIEVEMENTS, off at first. Turn it on and LOG IN with your
  RetroAchievements.org account (it needs an internet connection). Unlocks show as cards over the game.

## Install
1. Download `Koudelka.Dual.0.15.apk` from the Assets of the latest release: <https://github.com/Nihilspire/Koudelka-Dual/releases/latest>
2. Open it on the device. The first time, Android asks you to allow installs from the app you opened it with (your
   browser or file manager).
3. Start **Koudelka Dual** and allow it to read your storage. On the first start it looks for the discs itself: in a
   `Koudelka` folder, then the device's storage and SD card, for files with "Koudelka" in their names ("Disc 2" in the
   name makes it Disc 2). If it doesn't find them, choose **PICK DISCS** and pick each disc's file.
4. Choose **START GAME**. While the launcher is up, the app makes the Link screen's maps and pictures from your disc
   (once). You can start before it's done: it carries on the next time the launcher is up.

**Updating:** install the new APK over the old one. Your saves stay.

**Uninstalling:** the memory card and save states stay in the `Koudelka` folder on the device's storage. Settings and
signed end cards go with the app. If you didn't allow it to read your storage, the card and states are kept inside the
app and go too: take your saves out first with SETTINGS > MEMORY CARD > EXPORT SAVE.

## Screens
SETTINGS > PICTURE > SCREEN LAYOUT. AUTO is the default.

| SCREEN LAYOUT | Main screen | Second screen |
|---|---|---|
| **AUTO** | The game | The Link screen. With no second screen, the same as SINGLE SCREEN |
| **SECOND SCREEN** | The game | The Link screen |
| **SINGLE SCREEN** | The game fills it; the Link screen slides in over it as a panel (the arrow at the right edge, the pause menu's LINK PANEL, or the Link panel hotkey) | Not used |

- **SWAP SCREENS** makes the game and the Link screen trade places. It shows only where there are two places to swap.
- **LINK ON THIS SCREEN** (SETTINGS > LINK PANEL, with SECOND SCREEN chosen and no second screen) puts the game on one
  half of the screen and the Link screen on the other.

## Controls
| Button | Does |
|---|---|
| D-pad, left stick | D-pad |
| A, B, X, Y | Cross, Circle, Square, Triangle |
| L1, R1, L2, R2, L3, R3 | The PlayStation's buttons of the same names |
| Start, Select | Start, Select |
| L3 + L1 / L3 + L2 | Save to slot 1 / load slot 1 |
| L3 + X (hold) | Rewind |
| L3 + R1 | Fast forward on / off |
| Back, the pad's home button, or Select + Start | Pause menu |

**Hotkeys:** quick save, quick load, fast forward, the Link panel, the pause menu, swap screens and rewind can each
have a button of their own (none until you set them).

Every button, hotkey and combo can be changed in SETTINGS > CONTROLLER BUTTONS: pick one, then press its new button; a
button already in use swaps with it. BACK TO DEFAULTS puts the table above back. On a device without buttons,
on-screen controls show (SETTINGS > CONTROLS: TOUCH CONTROLS AUTO, ON or OFF, ON-SCREEN STICK and TOUCH OPACITY). The
Link screen is used by touch.

**Keyboard:** F5 / F7 quick save / load, Tab fast forward, F4 the Link panel, Esc the pause menu.

## The Link screen
Tap a tab at the bottom to switch:
- **PARTY:** each character's HP, MP, EXP to the next level and weapon. Tap a card for level, status, attributes and
  equipment. **SKILLS**, under the cards, has the weapon and magic levels, each with a bar to the next one; the PARTY
  tab leads back.
- **ITEMS:** your bag, with the uses or the number left. A green name is worn by someone, whose first letter stands
  beside it. Tap an item for its description.
- **MAP:** the room's plan, with its size in one corner and WHAT LIVES HERE in the other. Beside it are the camera's
  view, the room's items and save point, its LOCKED doors, and the ITEMS LEFT and ROOMS SEEN in the whole game. NEXT
  is under it.
- **STORY:** NEXT, STILL OPEN and PROGRESS.
- **FF:** fast forward on and off.

NEXT BATTLE, your play time and SET are at the top. SET opens the Link screen's settings and SAVE STATES. A fight or a
level-up takes over the Link screen, and your tab comes back afterwards. In movies, events and messages, and while a
room loads, the Link screen shows only the game's title picture, dimmed, and FF.

## Default Settings
- **PICTURE:** SCREEN LAYOUT (AUTO), SWAP SCREENS (OFF; where it can swap), SCREEN LOOK (OFF; LCD GRID, CRT CURVED,
  CRT FLAT), HIGH-RES 3D (OFF; from the next start), SMOOTH PICTURE (ON), INTEGER SCALING (OFF), BORDER (GAME WINDOW;
  OFF, or your own PNG from `Koudelka/bezels`), SHOW FPS (OFF).
- **GAMEPLAY:** SOUND (ON), MENU MUSIC (TITLE THEME), REMEMBER MY PLACE (ON), REWIND (ON), NO SLOWDOWN (ON), SHOW
  LAUNCHER AT START (ON), MODS, APP TOUR (from the launcher).
- **LINK PANEL:** KOUDELKA LINK (ON), LINK ON THIS SCREEN (see Screens), SIGNED CARDS (once you've signed one).
- **CONTROLS:** CONTROLLER (DIGITAL; ANALOG or DUALSHOCK), STICK MOVES D-PAD (ON), STICK PUSH NEEDED (40%), TOUCH
  CONTROLS (AUTO), ON-SCREEN STICK (AUTO), TOUCH OPACITY (70%).
- **CONTROLLER BUTTONS:** every button, hotkey and combo (see Controls).
- **MEMORY CARD:** IMPORT SAVE, EXPORT SAVE, FORMAT.
- **RETROACHIEVEMENTS** (OFF): softcore only. ON / OFF, LOG IN or LOG OUT, and ACHIEVEMENTS once the set is loaded.
- **SYSTEM:** BIOS (BUILT-IN), DISC PICTURES (makes the maps and pictures again), RECORD TITLE MUSIC, MENU BACKDROP
  (NIGHT SCENE or TITLE PICTURE), LICENCES.
- **On the Link screen (SET):** SAVE STATES, PAUSE GAME, APP TOUR, SIZE, and, each ON: NEXT GUIDE, NEXT BATTLE, ENEMY
  DETAILS, WHAT LIVES HERE, LEVEL-UP TIPS, MAP ITEMS, CAMERA VIEW, LINK LIGHT.

## Saves
- **The memory card** (`Koudelka/saves/Koudelka.srm`) is shared by all four discs. Save at the game's own save points,
  as on a PlayStation.
- **CONTINUE** starts where you left off: the app saves your place when you leave the game, and quietly every 5
  minutes while you play (REMEMBER MY PLACE).
- **SAVE STATES:** four slots, each with a picture and the date, in the launcher, the pause menu and the Link screen's
  SET. SAVE and LOAD take a second tap (SURE?).
- **Quick save and load** (hotkeys) use a slot of their own. **L3 + L1 / L3 + L2** save and load slot 1 without
  asking.
- **REWIND** goes back through what you played since the last load.
- **IMPORT SAVE** (SETTINGS > MEMORY CARD, from the launcher) brings in a memory card with a *Koudelka* (USA) save:
  RetroArch's `.srm` (compressed too), `.mcr`, `.mcd`, `.mc`, `.gme`, `.vmp`, `.mem`, `.vgs`, `.vm1`, `.psv` or
  `.mcs`. It asks first, then sets your card and save states aside.
- **EXPORT SAVE** writes your card out as a `.srm`, for RetroArch, DuckStation or a backup.
- **FORMAT** empties the card. The old one is kept in `Koudelka/saves/backup`.
- **Pause menu:** RESUME, LINK PANEL (on one screen), SAVE STATES, ACHIEVEMENTS (once a set is loaded), SIGNED CARDS
  (once you've signed one), FAST FORWARD, INSERT DISC, SETTINGS, RESET, QUIT TO TITLE.

## RetroAchievements and your data
- **Your password** is typed into the app's own box and sent once, over HTTPS, to retroachievements.org. The app keeps
  only the login token it gets back. LOG OUT forgets it.
- **What's sent to retroachievements.org:** your user name and token, the game's fingerprint (a hash of the disc, not
  the disc), each achievement you unlock, and every couple of minutes while you play, what you're doing in the game
  (rich presence). Nothing is sent while RETROACHIEVEMENTS is OFF.
- **Pictures:** the badges and the game's icon are downloaded from media.retroachievements.org and kept on the device.
- Save states, rewind and fast forward all stay usable (softcore). Progress toward counted achievements is saved with
  each save state. An unlock made offline still shows, and is sent when the connection comes back.

## Known issues
- **A memory card shared with other games:** if a deleted *Koudelka* save left its name inside another game's file,
  the app can take that file for the save, and saving would write over the other game's data. Import a card that holds
  only *Koudelka*, or use a BIOS file of your own.
- **Enemy names:** enemies are ENEMY A, B and C: their names haven't been found on the disc. For names, download
  `Koudelka-enemies.json` from the release too, put it in `Koudelka/link` on the device's storage (or beside your
  discs), then close and reopen the app. Opening the file is a spoiler: it lists bosses from late in the game.
- **WHAT LIVES HERE** says which monsters a room can have, not how often each one comes.
- **Picture:** 4:3 only, as on the PlayStation. There's no widescreen since the majority of screens use pre-rendered backgrounds.
- **Disc files:** a `.pbp` plays, but the app can't read the Link screen's maps and pictures from it, or the
  fingerprint RetroAchievements needs. An `.iso` has no menu music. Use bin/cue or chd.
- **RetroAchievements:** unlocks made offline wait in memory; if the app is closed before the connection comes back,
  they aren't sent.

Found a problem? Message on discord or put a note on the github. If the app closed by itself, there's a crash report
next to your disc (`Koudelka Dual crash <date>.txt`, with a copy in `Koudelka/reports`), and its next start says so:
please send that with it. It holds the device, the settings, what the app was doing and the error, never your
passwords, account names or saves.

## Source and licence
Koudelka Dual is built on the PCSX-ReARMed core, which is free software under the GNU General Public License, version
2. The source for this version is `Koudelka.Dual.0.15.source.zip`, beside the APK. On Linux (or WSL), its `setup.sh`
gets what the build needs and `tools/build_wsl.sh` builds the app, signed with a key of your own.

## Credits
- **Emulation:** PCSX-ReARMed by notaz and contributors, libretro port (GPL-2.0,
  <https://github.com/libretro/pcsx_rearmed>), with this project's changes to its graphics part.
- **Disc files:** libchdr (BSD-3-Clause, <https://github.com/rtissera/libchdr>) with zstd, miniz and the LZMA SDK, for
  reading `.chd`.
- **Link screen and RAM map:** this project's own work from the game's RAM and disc, starting from RetroAchievements'
  code notes for the game.
- **RetroAchievements:** rcheevos by the RetroAchievements team (MIT,
  <https://github.com/RetroAchievements/rcheevos>); the achievement set and its pictures come from
  retroachievements.org. This app isn't affiliated with RetroAchievements.org.

*Koudelka* is a trademark of its owner. This project isn't affiliated with or endorsed by Sacnoth, SNK, Infogrames or
Sony.
