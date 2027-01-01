# Subtitles out of the discs' sound

The discs have the movies' and the story scenes' voices, but nowhere what they say. These tools take the sound off a player's own discs, let
[Whisper](https://github.com/ggml-org/whisper.cpp) write it down on the player's own computer, and make the files the app shows (GAMEPLAY > SUBTITLES): `SC01.srt` to
`SC20.srt` for the movies, `SC01_0.srt` to `SC21_0.srt` for the story scenes. Since 0.27 the finished ones are in the app, `app/assets/subtitles`, with a disclaimer:
`ABOUT.txt` beside them, LICENCES in the menu, and a line in the opening (`SC00.srt`, written by hand: nobody speaks there). A file in `Koudelka/subtitles` on the device is
shown in place of the app's.

What comes out on the way is the game's script and the game's sound. So everything lies in a work folder outside the source, `KD_SUBS`, and no word of it is in these files.

**Needed:** the four discs as `.chd` or `.bin`; Linux or WSL with node, gcc, ffmpeg and Python 3 with numpy (Playwright too for `page_test.py`); about 10 GB; and for the
hearing, on Windows: whisper.cpp for your graphics card in `KD_SUBS\bin` and its model `ggml-large-v3.bin` in `KD_SUBS\model`. The card needs 5 GB free.

## The steps

| | What | With |
|---|---|---|
| 1 | The sound of all films: as it is, and with the voices brought forward | `KD_SUBS=/mnt/d/subs bash sound.sh disc1.chd disc2.chd disc3.chd disc4.chd` |
| 2 | Seven hearings (below): half an hour on a fast card | `whisper.ps1` |
| 3 | Where they agree and where they don't | `python3 compare.py SC01_0`, `python3 draft.py -n SC01_0` |
| 4 | The unclear places cut out and heard again, each a few seconds long and in three ways | `spots.txt`, `python3 spots.py cut`, `whisper.ps1 -pieces`, `python3 spots.py show` |
| 5 | Of two or three readings the one that fits the sound best | `judge.txt`, `py judge.py` on Windows |
| 6 | The corrections, in `fixes.txt`; then the files | `python3 make.py` |
| 7 | A page to hear every line and mend it, the unsure ones marked | `python3 page.py FOLDER sound` |
| 8 | Once files in `FOLDER/subtitles` were mended: the page's lines made anew from them | `python3 page.py FOLDER mended` |
| 9 | Is it the right file at the right moment? Asked of the game itself | `python3 films_test.py` |
| 10 | The finished files into the app, and a look at all of them. `build_wsl.sh` stops when one was mended and not put there | `cp FOLDER/subtitles/*.srt` to `app/assets/subtitles`, `bash tests/subs/run.sh` |

Each tool says at its top what it takes and what its files look like. `fixes.txt` is the only thing written by hand, and everything after it can be made again in seconds,
up to the moment when someone mends a line by ear: from then on the files themselves are the newest version, and steps 6 and 7 would bring the old lines back.

The hearings, one after the other (the names are the ones `compare.py` looks for):

```powershell
.\whisper.ps1 -work D:\subs -name a
.\whisper.ps1 -work D:\subs -name c -wavs voice
.\whisper.ps1 -work D:\subs -name p -context 90 -prompt "the names that come up, with commas between"
.\whisper.ps1 -work D:\subs -name m1 -wavs wav10
.\whisper.ps1 -work D:\subs -name m2 -wavs voice10
.\whisper.ps1 -work D:\subs -name m3 -wavs wav20
.\whisper.ps1 -work D:\subs -name m4 -wavs voice20
```

and for the cut-out places `-pieces -wavs spot\raw`, `spot\voice`, `spot\slow`, with names that begin with `s_`.

## What was learned on the way

- **One hearing is not enough.** Each is sure of itself where it is wrong. Where seven agree, the line is almost always right; where they don't, one of them mostly has it. Music and two voices at once are
  the hard places, and a movie is harder than a story scene.
- **Whisper listens in pieces of 30 seconds,** and where a piece begins changes what it makes of a hard spot. That is what the silence in front of the movies is for (`wav10`, `wav20`).
- **Names told beforehand** are spelled right from then on, but that hearing can leave words out or make up a title. So it's one voice among the seven and never the first.
  On a short, noisy piece it only says the names back.
- **The game's own pages have the names,** and letters that are read aloud in a film often word for word.
- **Times:** ask for the moments by the sound (`-dtw`): a word's moment is the voice's own, 0.04 seconds late in the middle of 210 lines. The line's sound goes on for a quarter of a second after its last
  word's moment. The times Whisper writes beside its lines are up to two seconds off.
- **`judge.py`** asks the model how likely it finds each reading, by the sound and with nothing to hear. The second number is what it expects of any English; a reading that is unlikely there and
  still does well by the sound has really been heard. It can only weigh the readings it's given.
- **Lines that stay unsure stay marked** (`?` in `fixes.txt`), with the other reading beside them, for someone to hear. No tool knows what is right.
- **An ear finds more than the marks.** Nine lines had a wrong word; four of them were marked, and the other five lay in the two noisiest movies. Hear those through from end to end.
- **A line written anew can leave the old one beside it.** The app shows the newer of two, so the old one flashes up. Hold a mended file against the one before: two lines at once, the same words twice running.
- **Where a film reads a page of the game's aloud,** the words are there in writing. Look at the page before an ear changes one of them.
