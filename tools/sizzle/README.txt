tools/sizzle: films the real app for the sizzle GIFs in Renders/sizzle (0.15's: 00 to 10 on 2026-12-24, 11 to 24 on 2026-12-25)
==============================================================================================================================

What it does
  tests/app runs the real MainActivity, the real native code, the player's own discs and the real pages on this PC. Here a private copy of it is
  taught to stand still: the app's clock, the game's and the pages' are stopped and moved on together, 1/30 s for each film frame. So a take runs at
  the game's true speed however busy the PC is, and the game's pictures come out the same every time, to the dot (a fight's sparks may fall another
  way). The pages keep step to the frame, but a glide may be a fraction of a step further, a ring elsewhere in its pulse, the launcher's mist too.

To run it (WSL, four things at a time; no installs: ffmpeg, gifsicle, node, java, gcc, python3 with Pillow, numpy and Playwright)
  bash tools/sizzle/all.sh all "../Koudelka Dual 0.15 source.zip" "../Renders/sizzle"
  One step at a time: all.sh setup | states | takes | clips | check. One clip: takes.py NAME, then clips.py NAME.
  For another version give it folders of its own: KDROOT=~/.cache/koudelka-dual-sizzle-X, KD_APPDIR=~/.cache/kd-sizzle-app-X, KD_SHOOT=~/kd-sizzle-X.
  It needs ~/koudelka-work (discs, states, map.json) and a kit made by "app_test.py kit", as the tests do. From 0.16 the app has
  the enemies' names; 0.15 and before need Koudelka-enemies.json beside koudelka-dual for them (setup.sh takes a copy).

The game's art
  Everything in KD_SHOOT (states, takes, clips) holds the game's art, and the finished GIFs do too, except those that say "no game art". Keep them out
  of the source, out of chats and offline. To look at a layout, film it with made-up pictures: KD_FAKE=1 with takes.py and clips.py, which then use
  KD_SHOOT/fake. For the real ones use check.py's numbers. (The made-up "saves" still gets one real picture: the app's own, of the slot it saves.)

The files
  setup.sh       the studio: the copy of the app, the rig, the made-up kits, the look renderer
  patch_rig.py   what a copy of tests/app needs to be filmed
  film.py        the camera: Film (the phone, a finger that taps or draws), Feet (kd_walk.py's walker on the app's own pad)
  states.py      where the takes start: a copy of a save sent to a room, its story put back; doors.js reads the rooms' doors off the disc
  takes.py       what happens in each take
  signature.py   the made-up name the ending's card is signed with
  compose.py     the layout (two screens, or one), the app's letters, the GIF
  clips.py       the cuts, the montage, the names
  check.py       every GIF opened again: size, length, delays, loop, a dark thumbnail, a picture that jumps out for one frame
  LookShot.java  the game's picture through the app's own ScreenLook.java, built by look.sh
  kits.py        the made-up pictures

Good to know
  The ending gives the end away: its file says SPOILER, and it is in no montage. "credits" is the same card without it: a state from inside the game's credits
  (letters on black, no picture; past the cast list only the staff). Link has seen no ending's movie then, so the card says THE STORY IS OVER.
  The end card shows the party as Link last saw them in play. A state loaded straight into an ending has none on it: load one in play first (takes.py, ended).
  What the first battle's enemy does hangs on the refresh the first button goes down on: KD_FIRSTS=20,21,... takes.py scan finds the moments it strikes.
  A button pressed while the leader still walks is lost: stand still first. Where a step or a ledge holds the leader up, steer(..., ledge=True) presses X with the pad.
  The cuts in clips.py are frame numbers. They hold as long as states.py makes the same states; after a change there, look at a take's marks again.
  After a change to film.py, film a take twice and compare the pictures: what differs besides sparks and the launcher's night ran in real time.
  A take has only the game's own picture in it; what stands round it is drawn by compose.py. border() is the gold frame, as BezelView draws GAME WINDOW, the default up to 0.23, and in every
  clip here. room() is one of the game's rooms, the default from 0.24 on, by the app's own class (tests/border/run.sh sheet); the release reel has it.
  A finger that draws needs a real frame of the page's before each picture (film.py, breathe): a touch still on its way when the picture is taken lands
  at the picture's scale, not the page's. The end card's takes measure their ink against the finger's path and say so if a point is off.

The release reel (release/, made for 0.22 on 2026-12-30): 14 scenes on the launcher's night, each with a small banner that names the feature
  What came out is in Renders/Sizzle reel renders 2026-12-30 release (its README.md says what each file shows, what was set up and what was cut).
  Everything there holds the game's art, and the MP4 its music.
  With the three folders set as above and REL=tools/sizzle/release (that very folder, not the studio's copy; the scripts take the app's source from KDROOT):
    bash tools/sizzle/setup.sh                      the studio, as for the GIFs
    python3 $REL/early.py base                      then: red living -- stairs gallery -- tunnel fight blows level -- workshop shrine -- hall -- store spell
                                                    (those groups can go side by side, inside one the order counts), credits, and ways TAG... for ups.json
    python3 $REL/scenes.py NAME... [-r]             the takes; -r rehearses without pictures. AT MOST FOUR AT ONCE: a take keeps its pictures in memory,
                                                    and six filled WSL's 8 GB
    python3 $REL/cut.py plan | gif FOLDER [NO...] | overview FOLDER | reel FOLDER MUSIC.wav | sheet OUT.jpg NO...
    node $REL/music.js MUSIC.wav                    the opening movie's sound off disc 1, both sides, at its own rate
    python3 $REL/check.py FOLDER [gifs|stills|reel|match|border]   the finished files by numbers: size, length, loop, dark or frozen stretches, jumps, the sound, the MP4 against its takes, the border against the app's own
  The border: cut.py and check.py go by KD_BORDER. room (if nothing is set) is the app as it comes from 0.24 on, the game's picture as tall as the screen; whole the same with INTEGER SCALING; window the
  gold frame of the first version (Renders/Sizzle reel renders 2026-12-30 release). KD_ROOM=FILE names the room's picture, else a kit has it (app_test.py kit makes one). No new filming for any of them.
  From 0.25 on fights, the title and the credits are wide where the screen is; a take made with such a core needs film.py to keep wider pictures first.
  look.py has the names, the lettering, the banner and the layout; night.js draws the launcher's scene (app/assets/menu/scene.js) at any moment of it.
  social.py OUT.png [GUIDE.png] draws the repo's social card (GitHub, Settings > Social preview; 1280 x 640) in the same look, in seconds and without the studio.
  Nothing of the game's is in it. The author's picture on it is no part of the source: PFP=FILE names it, else it's GitHub draft/pfp.png beside koudelka-dual.
  The script says where each line lies and fails when one is nearer than 80 pixels to an edge; GUIDE.png has that border drawn in.
  To look at the layout use KD_FAKE=1 with scenes.py and cut.py (made-up pictures on Link), and blank the game's screen: Koudelka's own pictures stay in a take.
  Good to know: the cuts go by the marks a take keeps (cut.py, SCENES), not by frame numbers, so they hold when a fight goes another way.
  The party, its bag and its practice are made up in early.py. All its spells are learned (G+0x1F9 = 0): Link's SKILLS page listed the
  wrong ones while some were still to be learned, up to 0.22.
