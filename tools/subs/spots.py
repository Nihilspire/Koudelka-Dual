"""spots.py cut           the unclear places out of the films, each three ways, to WORK/spot/{raw,voice,slow}, for whisper.ps1 -pieces
   spots.py show [FILM]    what the hearings of them (WORK/out/s_*) have: each reading once, with how many heard it and how sure the surest was
   WORK/spots.txt lists them, FILM and then FROM-TO in seconds, as many as wanted:  SC01 112-118 143-149"""
import glob, json, os, subprocess, sys
WORK = os.environ.get('KD_SUBS') or sys.exit('set KD_SUBS to the work folder')
WAYS = {'raw': ('wav', ''), 'voice': ('voice', ''), 'slow': ('wav', 'atempo=0.84,')}


def spots(): return [(l.split()[0], *map(float, r.split('-'))) for l in open(WORK + '/spots.txt') if l.strip() for r in l.split()[1:]]
def name(film, a, b): return '%s-%03d-%03d' % (film, a, b)


if sys.argv[1:] == ['cut']:
    run = []
    for d, (src, how) in WAYS.items():
        os.makedirs('%s/spot/%s' % (WORK, d), exist_ok=True)
        for film, a, b in spots():                                 # a moment of silence before and after: Whisper needs it to begin and to end well
            run.append(subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-ss', str(a), '-t', str(b - a), '-i', '%s/%s/%s.wav' % (WORK, src, film), '-af', how + 'adelay=700,apad=pad_dur=0.9', '-ac', '1', '-ar', '16000', '%s/spot/%s/%s.wav' % (WORK, d, name(film, a, b))]))
            if len(run) > 5: assert run.pop(0).wait() == 0
    for r in run: assert r.wait() == 0
    print(len(glob.glob(WORK + '/spot/*/*.wav')), 'pieces')
elif sys.argv[1:2] == ['show']:
    for film, a, b in spots():
        if sys.argv[2:] and film not in sys.argv[2:]: continue
        print('== %s %g-%g' % (film, a, b)); seen = {}
        for g in sorted(glob.glob('%s/out/s_*/%s.json' % (WORK, name(film, a, b)))):
            d = json.load(open(g, encoding='utf-8', errors='replace'))['transcription']; sure = [t['p'] for s in d for t in s['tokens'] if not t['text'].startswith('[_')]
            seen.setdefault(' '.join(s['text'].strip() for s in d), []).append((g.replace('\\', '/').split('/')[-2][2:], sum(sure) / max(1, len(sure))))
        for t, l in sorted(seen.items(), key=lambda x: (-len(x[1]), -max(p for _, p in x[1]))): print('   %d %.2f %-26s %s' % (len(l), max(p for _, p in l), ' '.join(n for n, _ in l), t[:420]))
else: print(__doc__)
