package android.media;
/** Android's sound output: a ring of so many frames that the speaker empties at the sample rate (advance). refuse: play() throws, as when another app holds it. */
public class AudioTrack {
    public static final int MODE_STREAM = 1, WRITE_NON_BLOCKING = 1, PLAYSTATE_PLAYING = 3, PLAYSTATE_PAUSED = 2;
    public static AudioTrack last;
    public static boolean refuse;
    public long written, played, under, drops;
    private final int rate, cap;
    private double part;
    private int state = PLAYSTATE_PAUSED;
    public AudioTrack(int stream, int rate, int channels, int enc, int bytes, int mode) { this.rate = rate; cap = bytes / 4; last = this; }
    public static int getMinBufferSize(int r, int c, int e) { return 3528 * 4; }
    public void play() { if (refuse) throw new IllegalStateException("play() called on uninitialized AudioTrack."); state = PLAYSTATE_PLAYING; }
    public void pause() { state = PLAYSTATE_PAUSED; }
    public void flush() { written = played = 0; }
    public void release() { state = 0; }
    public int getPlayState() { return state; }
    public int getPlaybackHeadPosition() { return (int) played; }
    public void advance(long ns) {
        if (state != PLAYSTATE_PLAYING) return;
        part += ns * (double) rate / 1e9;
        long want = (long) part; part -= want;
        long got = Math.min(want, written - played); played += got; under += want - got;
    }
    public int write(short[] d, int off, int n, int mode) {
        int fr = (int) Math.min(n / 2, cap - (written - played)); drops += n / 2 - fr; written += fr; return fr * 2;
    }
}
