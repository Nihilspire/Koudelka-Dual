"""judge.py [WORDS]   which of several readings fits the sound best, asked of Whisper's model itself (Windows' Python, no packages): for a spot where the hearings differ
   and one has a better idea than any of them. WORK/judge.txt lists the spots, FILM FROM-TO in seconds and under it the readings, one a line, indented:
       SC01 10.0-12.5
         One way to hear it.
         Another way.
   FROM-TO should hold these words and nothing else. For every reading: how much likelier the best one is by the sound as it is and with the voices brought forward (0 is the best, 2.3 means
   ten times less likely, 4.6 a hundred times), and the same with nothing to hear at all: what the model expects of any English text. A reading that is unlikely there and still does well
   by the sound has the sound on its side. WORDS: only spots with this in a line.
   KD_SUBS is the work folder as Windows knows it, with whisper.cpp's whisper.dll in bin and the model in model (whisper.ps1). Not while whisper.ps1 runs: the model takes 4 to 5 GB"""
import array, ctypes as C, glob, math, os, random, re, sys, wave
WORK = os.environ.get('KD_SUBS') or sys.exit('set KD_SUBS to the work folder'); RATE = 16000
BIN = next((os.path.dirname(f) for f in glob.glob(WORK + '/bin/**/whisper.dll', recursive=True)), None) or sys.exit('no whisper.dll in %s/bin' % WORK)


def spots():
    out = []
    for l in open(WORK + '/judge.txt', encoding='utf-8'):
        m = re.match(r'(SC\w+) ([\d.]+)-([\d.]+)', l)
        if m: out.append((m[1], float(m[2]), float(m[3]), []))
        elif l.strip() and not l.startswith('#'): out[-1][3].append(l.strip())
    want = ' '.join(sys.argv[1:]).lower()
    return [s for s in out if want in ('%s %s' % (s[0], ' '.join(s[3]))).lower()]


def piece(kind, film, a, b):
    """the sound from a to b, as the model wants it: 0.7 s of quiet before it, 0.5 after"""
    with wave.open('%s/%s/%s.wav' % (WORK, kind, film)) as w: w.setpos(int(a * RATE)); x = array.array('h', w.readframes(int((b - a) * RATE)))
    return [0.] * int(.7 * RATE) + [v / 32768 for v in x] + [0.] * (RATE // 2)


class Model:
    def __init__(s):
        # the graphics card's part finds its own DLLs by PATH only; without them everything runs on the processor, ten times slower
        os.environ['PATH'] = BIN + os.pathsep + os.environ['PATH']; os.add_dll_directory(BIN); g = C.CDLL(BIN + '/ggml.dll'); s.w = w = C.CDLL(BIN + '/whisper.dll'); p = C.c_void_p
        s.quiet = C.CFUNCTYPE(None, C.c_int, C.c_char_p, p)(lambda level, text, data: None); w.whisper_log_set.argtypes = [p, p]; w.whisper_log_set(C.cast(s.quiet, p), None)
        g.ggml_backend_load_all_from_path.argtypes = [C.c_char_p]; g.ggml_backend_load_all_from_path(BIN.encode())
        w.whisper_context_default_params_by_ref.restype = p; w.whisper_init_from_file_with_params.restype = p; w.whisper_init_from_file_with_params.argtypes = [C.c_char_p, p]     # a struct by value is its address here (Windows, 64 bits)
        s.c = w.whisper_init_from_file_with_params((WORK + '/model/ggml-large-v3.bin').encode(), w.whisper_context_default_params_by_ref()) or sys.exit('the model was not loaded')
        for n, a in (('pcm_to_mel', [p, C.POINTER(C.c_float), C.c_int, C.c_int]), ('encode', [p, C.c_int, C.c_int]), ('decode', [p, C.POINTER(C.c_int32), C.c_int, C.c_int, C.c_int]), ('tokenize', [p, C.c_char_p, C.POINTER(C.c_int32), C.c_int]), ('get_logits', [p]), ('n_vocab', [p]), ('token_sot', [p]), ('token_eot', [p]), ('token_not', [p]), ('token_transcribe', [p]), ('token_lang', [p, C.c_int]), ('lang_id', [C.c_char_p])):
            getattr(w, 'whisper_' + n).argtypes = a
        w.whisper_get_logits.restype = C.POINTER(C.c_float); s.n = w.whisper_n_vocab(s.c); s.eot = w.whisper_token_eot(s.c)
        s.head = [w.whisper_token_sot(s.c), w.whisper_token_lang(s.c, w.whisper_lang_id(b'en')), w.whisper_token_transcribe(s.c), w.whisper_token_not(s.c)]

    def hear(s, x):
        assert s.w.whisper_pcm_to_mel(s.c, (C.c_float * len(x))(*x), len(x), 6) == 0 and s.w.whisper_encode(s.c, 0, 6) == 0
        s.mind, s.said = {}, []; s.step(s.head, 0)

    def step(s, T, past):
        """gives the model the tokens T behind `past` others, and keeps what it expects next: its value for every token, and the log of their sum"""
        assert s.w.whisper_decode(s.c, (C.c_int32 * len(T))(*T), len(T), past, 6) == 0
        L = s.w.whisper_get_logits(s.c)[(len(T) - 1) * s.n:len(T) * s.n]; top = max(L)            # a row for each token given, but only the last one's is filled in
        s.mind[tuple(s.said)] = L, top + math.log(math.fsum(map(math.exp, [v - top for v in L if v > top - 30])))

    def after(s, P):
        """what it expects after the tokens P. Readings mostly begin alike, so it's asked only once"""
        if tuple(P) not in s.mind:
            k = 0
            while k < min(len(s.said), len(P) - 1) and s.said[k] == P[k]: k += 1                    # so many of them it still has in its memory
            del s.said[k:]
            for t in P[k:]: s.said.append(t); s.step([t], len(s.head) + len(s.said) - 1)
        return s.mind[tuple(P)]

    def tokens(s, text): b = (C.c_int32 * 200)(); n = s.w.whisper_tokenize(s.c, (' ' + text).encode('utf-8'), b, 200); assert n > 0; return list(b[:n])

    def likely(s, text):
        """log of how likely it finds the text, and that it ends there, after what it heard last"""
        T = s.tokens(text) + [s.eot]; total = 0.
        for i, t in enumerate(T): L, n = s.after(T[:i]); total += L[t] - n
        return total


if __name__ == '__main__':
    M = Model(); r = random.Random(1); nothing = [r.uniform(-1e-4, 1e-4) for _ in range(3 * RATE)]; plain = {}
    S = spots(); M.hear(nothing)
    for s in S: plain.update({t: M.likely(t) for t in sorted(s[3])})
    for film, a, b, T in S:
        R = []
        for kind in ('wav', 'voice'): M.hear(piece(kind, film, a, b)); R.append({t: M.likely(t) for t in sorted(T)})
        R.append(plain); best = [max(v[t] for t in T) for v in R]; print('== %s %g-%g    (by the sound, voices forward, nothing to hear)' % (film, a, b))
        for t in sorted(T, key=lambda t: -R[0][t] - R[1][t]): print('   %5.1f %5.1f   %5.1f   %s' % (*(m - v[t] for m, v in zip(best, R)), t), flush=True)
