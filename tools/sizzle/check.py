"""tools/sizzle: every finished GIF opened again and measured: python3 check.py FOLDER or FILES   Numbers only.
"LOOK" stands by one that is over 10 MB, doesn't loop for ever, has frames too short for a browser, opens on a dark picture (its thumbnail), or has a picture that jumps out
for a single frame and back over a good part of the screen. That last is a fault of the filming: a game's sparks and the edge of a sliding panel take up far less."""
import glob, multiprocessing, os, sys
import numpy as np
from PIL import Image
B = 40                                                                                                 # a block's side


def apart(a, b):
    """how far two pictures are apart, block by block"""
    d = np.abs(a - b); h, w = (q // B * B for q in d.shape); return d[:h, :w].reshape(h // B, B, w // B, B).mean((1, 3))


def look(f):
    im = Image.open(f); n = im.n_frames; ms = []; light = []; move = []; pic = []; ab = None; jump = (0, 0)
    for k in range(n + 2):                                                                             # two more than there are: from the end into the beginning
        im.seek(k % n); c = np.asarray(im.convert('L'), np.int16)
        if k < n: ms.append(im.info.get('duration', 0)); light.append(float(c.mean()))
        if pic:
            bc = apart(pic[-1], c); move.append(float(bc.mean())); b = (k - 1) % n
            if len(pic) == 2 and ms[b] <= 40: jump = max(jump, (int((np.minimum(ab, bc) - apart(pic[0], c) > 5).sum()), round(sum(ms[:b]) * .03)))     # unlike the one before and the one after, which are alike
            ab = bc
        pic = pic[-1:] + [c]
    return dict(size=im.size, mb=os.path.getsize(f) / 1e6, frames=n, seconds=sum(ms) / 1000, delays=sorted(set(ms)), loops=im.info.get('loop'), light=light, step=float(np.median([m for m in move[:n - 1] if m > 0] or [0])), most=max(move[:n - 1]), seam=move[n - 1], jump=jump)


if __name__ == '__main__':
    bad = 0; files = sorted(g for a in sys.argv[1:] for g in ([a] if a.endswith('.gif') else glob.glob(a + '/*.gif')))
    for f, r in zip(files, multiprocessing.Pool(4).imap(look, files)):
        L = r['light']; mean = sum(L) / len(L)
        why = [w for w, q in (('over 10 MB', r['mb'] > 10), ('no loop', r['loops'] != 0), ('frames too short', min(r['delays']) < 20), ('opens dark', L[0] < .4 * mean), ('a jump at film frame %d' % r['jump'][1], r['jump'][0] > 100)) if q]; bad += bool(why)
        print('%-42s %4dx%-4d %5.2f MB %3d frames %5.2f s, delays %s ms, light %.0f, opens at %.0f, a frame moves %.2f (most %.1f), last to first %.2f, jumps %d blocks at most %s' % (
            os.path.basename(f), *r['size'], r['mb'], r['frames'], r['seconds'], '/'.join(map(str, r['delays'])), mean, L[0], r['step'], r['most'], r['seam'], r['jump'][0], '  <-- LOOK: ' + ', '.join(why) if why else ''), flush=True)
    print('all fine' if not bad else '%d to look at' % bad); sys.exit(bool(bad))
