"""page.py OUT [sound]   the page to check the lines by ear, from WORK/all.json (make.py): OUT/Check the subtitles.html with lines.js, and with "sound" the films' sound beside it.
   page.py OUT mended    the same page once lines were mended: lines.js anew from the files in OUT/subtitles as they are now, none marked. Needs no work folder
   It opens by itself from a folder, in Chrome or Edge. It has the game's words and sound: for the one who owns the discs, never for a page on the net"""
import json, os, re, shutil, subprocess, sys, time, wave
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1]; WORK = os.environ.get('KD_SUBS'); mended = 'mended' in sys.argv; WORK or mended or sys.exit('set KD_SUBS to the work folder'); os.makedirs(OUT + '/sound', exist_ok=True); films = []
def sec(s): h, m, s = s.replace(',', '.').split(':'); return round(int(h) * 3600 + int(m) * 60 + float(s), 3)
def srt(p):
    b = [x.split('\n', 2) for x in open(p, encoding='utf-8-sig').read().strip().split('\n\n')] if os.path.exists(p) else []                 # a film in which nobody speaks has no file
    return [dict(zip('ab', map(sec, x[1].split(' --> '))), text=x[2], sure=True, note='') for x in b]
if mended:
    for p in json.loads(re.search(r'^window\.FILMS = (.*);$', open(OUT + '/lines.js', encoding='utf-8').read(), re.M)[1]): films.append(dict(p, lines=srt('%s/subtitles/%s.srt' % (OUT, p['film']))))
else:
    for p in json.load(open(WORK + '/all.json', encoding='utf-8')):
        f, scene = p['film'], p['film'].endswith('_0')
        if f == 'SC00' and not p['lines']: continue                 # the opening has a song, and nobody speaks
        with wave.open('%s/wav/%s.wav' % (WORK, f)) as w: films.append(dict(film=f, name='%s %d' % ('Story scene' if scene else 'Movie', int(f[2:4])), len=round(w.getnframes() / w.getframerate(), 1), lines=p['lines']))
films.sort(key=lambda p: (p['film'].endswith('_0'), p['film']))
with open(OUT + '/lines.js', 'w', encoding='utf-8') as f:
    if mended: f.write("window.KEPT = '%s';\n" % time.strftime('%Y-%m-%d %H:%M:%S'))                 # a browser still has its own copy of every film changed there, and would show that one
    f.write('window.FILMS = ' + json.dumps(films, ensure_ascii=False) + ';\n')
shutil.copyfile(HERE + '/check.html', OUT + '/Check the subtitles.html')
if 'sound' in sys.argv and not mended:
    run = []
    for p in films:
        run.append(subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-i', '%s/st/%s.wav' % (WORK, p['film']), '-ac', '1', '-ar', '48000', '-c:a', 'libopus', '-b:a', '40k', '%s/sound/%s.ogg' % (OUT, p['film'])]))
        if len(run) > 5: assert run.pop(0).wait() == 0
    for r in run: assert r.wait() == 0
print('%d films, %d lines, %d to hear; sound %.1f MB' % (len(films), sum(len(p['lines']) for p in films), sum(not l['sure'] for p in films for l in p['lines']), sum(f.stat().st_size for f in os.scandir(OUT + '/sound')) / 1e6))
