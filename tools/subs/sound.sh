#!/bin/bash
# KD_SUBS=WORK bash tools/subs/sound.sh DISC.chd ...      the first step: every film's sound off the discs, in three versions
#   WORK/st     stereo, as the disc has it: for the page to check the lines by ear
#   WORK/wav    one channel at 16,000: what Whisper listens to, and what the times are measured on
#   WORK/voice  the same with the voices brought forward and the rest pushed back: for a second hearing
#   WORK/wav10, wav20, voice10, voice20   the movies with 10 and 20 seconds of near silence in front, for more hearings of those: Whisper listens in pieces of
#               30 seconds, and where a piece begins changes what it makes of a hard spot
# It is the game's sound: WORK stays on your computer, outside this folder. Needs node, gcc, ffmpeg and about 1 GB.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"; W="${KD_SUBS:?set KD_SUBS to a work folder outside the source}"
[ $# -gt 0 ] || { echo "sound.sh DISC.chd ..."; exit 2; }
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT; mkdir -p "$W/st" "$W/wav" "$W/voice"
gcc -O2 -o "$T/spudec" "$HERE/spudec.c"

i=0; P=(); for d in "$@"; do i=$((i+1)); mkdir -p "$T/$i"; node "$HERE/films.js" "$d" "$T/$i" > "$T/$i.log" & P+=($!); done
for p in "${P[@]}"; do wait "$p"; done; cat "$T"/*.log
# a movie can be on more than one disc: the same file, so the last one in does
find "$T" -name '*.xa' -print0 | xargs -0 -r -P 6 -I{} sh -c 'node "$1/xa2wav.js" "$2" "$3/st/$(basename "$2" .xa).wav" > /dev/null' _ "$HERE" {} "$W"
find "$T" -name '*.l' -print0 | xargs -0 -r -P 6 -I{} sh -c '"$1/spudec" "${2%.l}" "$3/st/$(basename "$2" .l).wav" > /dev/null' _ "$T" {} "$W"

V='aresample=48000,dialoguenhance=original=0.3:enhance=1.5:voice=4,pan=mono|c0=c2,highpass=f=90,speechnorm=e=6:r=0.0002,aresample=16000'
ls "$W"/st/SC*.wav | xargs -d '\n' -P 6 -I{} sh -c 'n=$(basename "$1"); ffmpeg -v error -y -i "$1" -ac 1 -ar 16000 -c:a pcm_s16le "$2/wav/$n"; ffmpeg -v error -y -i "$1" -af "$3" -ac 1 -c:a pcm_s16le "$2/voice/$n"' _ {} "$W" "$V"
python3 - "$W" <<'E'
import glob, os, sys, wave
import numpy as np
r = np.random.default_rng(1)
for src in ('wav', 'voice'):
    for sec in (10, 20):
        d = '%s/%s%d' % (sys.argv[1], src, sec); os.makedirs(d, exist_ok=True)
        for f in glob.glob('%s/%s/SC??.wav' % (sys.argv[1], src)):
            w = wave.open(f); o = wave.open(d + '/' + os.path.basename(f), 'wb'); o.setparams(w.getparams())
            o.writeframes(r.integers(-3, 4, sec * w.getframerate()).astype('<i2').tobytes() + w.readframes(w.getnframes())); o.close()
E
for d in st wav voice wav10 voice20; do echo "$d: $(ls "$W/$d" | wc -l) films"; done
