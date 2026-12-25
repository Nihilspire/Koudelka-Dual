package com.jack.koudelka;

import android.content.SharedPreferences;
import android.media.AudioAttributes;
import android.media.MediaPlayer;
import android.os.Handler;
import android.util.Base64;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.RandomAccessFile;

/**
 * The launcher's menu music (0.14, Dual Playbook 05 "Launcher: menu music"): the music of the game's own opening, made from the player's disc the
 * first time the launcher is up, kept in the app's private files and played on the launcher only.
 *
 * Playing it is the GBA Duals' (Aria of Sorrow Dual 0.13's TitleMusic.java). Making it isn't: they run the game unseen and record it. Koudelka's
 * title is silent and its opening's music lies on the disc as a sound track of its own, so the menu page reads and decodes it (menu/kdmusic.js),
 * as it does the disc's pictures, and sends it here in pieces: begin, put, then end or stopped. All four discs carry the same track, so it isn't
 * kept by disc.
 *
 * Nothing waits for it. START, leaving the app or picking another disc calls it off (live), and it's made the next time the launcher is up. One
 * that fails isn't tried again by itself, nor is one that took the app down twice; RECORD TITLE MUSIC does.
 *
 * The making is called on the page's own thread, everything else on the UI thread.
 */
final class TitleMusic {
    /** Up by one when the recording changes: installed apps then make it once more. */
    static final int VER = 1;
    private static final String TRIES = "musicTry" + VER;
    private static final int GIVE_UP = 9, GAP_MS = 2000, LEAST = 44 + 10 * 44100;      // under ten seconds is a failure

    /** What it needs from the app. */
    interface App {
        /** The launcher is up and in front, and no game is on. */
        boolean onLauncher();
        /** state changed: the page reads App.state again (and calls play). */
        void changed();
    }

    private final App app;
    private final File dir;
    private final SharedPreferences prefs;
    private final Handler ui;
    /** none, working, ready or failed, for App.state. */
    volatile String state;
    private volatile int run;                              // the one being made, 0 none
    private int last, before;
    private FileOutputStream out;
    private volatile boolean closed;
    private MediaPlayer player;
    private boolean wanted, ended, gap;

    TitleMusic(App app, File dir, SharedPreferences prefs, Handler ui) {
        this.app = app; this.dir = dir; this.prefs = prefs; this.ui = ui;
        state = resting();
    }

    File file() { return new File(dir, "music-" + VER + ".wav"); }
    private File part() { return new File(dir, "music-" + VER + ".wav.part"); }
    /** What there is while none is being made. */
    private String resting() { return file().isFile() ? "ready" : prefs.getInt(TRIES, 0) >= 2 ? "failed" : "none"; }
    private void become(String s) { if (!s.equals(state)) { state = s; app.changed(); } }

    // ------------------------------------------------------------------ making it

    /** The page is about to make it: this one's number, or 0 when it shouldn't (it's there, it was given up, the launcher isn't up, one is
     *  being made). again: RECORD TITLE MUSIC. */
    synchronized int begin(boolean again) {
        if (closed || run != 0 || !app.onLauncher() || !again && !"none".equals(resting())) return 0;
        before = again ? 0 : prefs.getInt(TRIES, 0);
        prefs.edit().putInt(TRIES, before + 1).commit();   // on disk first: if this takes the app down, it counts
        try { dir.mkdirs(); out = new FileOutputStream(part()); }
        catch (IOException e) { out = null; prefs.edit().putInt(TRIES, GIVE_UP).apply(); become(resting()); return 0; }
        run = ++last;
        ui.post(new Runnable() { public void run() { drop(); } });       // a player keeps the file it opened: the old music would play on
        become("working");
        return run;
    }

    /** False once it has been called off: the page looks at every break it takes. */
    boolean live(int r) { return r != 0 && r == run; }

    /** The next piece of the file: "ok" or "ERR:why". */
    synchronized String put(int r, String b64) {
        if (!live(r)) return "ERR:stopped";
        try { out.write(Base64.decode(b64, Base64.DEFAULT)); return "ok"; }
        catch (Exception e) { return "ERR:" + e.getMessage(); }
    }

    /** The page is done with it, or failed. True when the new one is in place. */
    synchronized boolean end(int r, boolean ok) {
        if (!live(r)) return false;
        shut();
        if (ok && whole(part())) {
            ok = part().renameTo(file());
            if (!ok) { file().delete(); ok = part().renameTo(file()); }
        } else ok = false;
        if (ok) {
            prefs.edit().remove(TRIES).apply();
            File[] all = dir.listFiles();
            if (all != null) for (File f : all) if (f.getName().startsWith("music-") && !f.equals(file())) f.delete();
        } else {
            part().delete();
            prefs.edit().putInt(TRIES, GIVE_UP).apply();
        }
        become(resting());
        return ok;
    }

    /** Called off, by the page (another disc) or by stop(): it isn't a try, and what was written goes. */
    synchronized void stopped(int r) {
        if (!live(r)) return;
        shut();
        part().delete();
        if (before > 0) prefs.edit().putInt(TRIES, before).apply(); else prefs.edit().remove(TRIES).apply();
        become(resting());
    }

    private void shut() {
        run = 0;
        try { if (out != null) out.close(); } catch (IOException ignored) {}
        out = null;
    }

    /** A WAV as long as its own first bytes say, and not a short one. */
    private static boolean whole(File f) {
        try (RandomAccessFile in = new RandomAccessFile(f, "r")) {
            if (in.length() < LEAST || in.readInt() != 0x52494646) return false;                   // RIFF
            return Integer.reverseBytes(in.readInt()) == in.length() - 8;
        } catch (IOException e) { return false; }
    }

    // ------------------------------------------------------------------ playing: once through, two seconds, again

    private final Runnable next = new Runnable() { public void run() { gap = false; if (wanted) start(); } };
    private void again() { if (!gap) { gap = true; ui.postDelayed(next, GAP_MS); } }
    private void noGap() { gap = false; ui.removeCallbacks(next); }

    /** From the page's music(), which knows the settings; asked at every refresh, so it changes nothing when it's already so. */
    void play(boolean on) {
        wanted = on && !closed && "ready".equals(state) && app.onLauncher();
        if (!wanted) {
            noGap();
            try { if (player != null && player.isPlaying()) player.pause(); } catch (IllegalStateException e) { drop(); }
        } else if (player == null || !ended) start();
        else again();
    }

    /** Silent, and nothing being made: a game starts, or the app leaves the front. */
    void stop() { synchronized (this) { stopped(run); } play(false); }

    void close() { stop(); closed = true; drop(); }

    private void start() {
        try {
            if (player == null) {
                MediaPlayer p = player = new MediaPlayer();
                ended = false;
                p.setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_GAME).setContentType(AudioAttributes.CONTENT_TYPE_MUSIC).build());
                p.setDataSource(file().getAbsolutePath());
                p.setVolume(.6f, .6f);
                p.setOnCompletionListener(new MediaPlayer.OnCompletionListener() { public void onCompletion(MediaPlayer m) {
                    if (m != player) return;
                    ended = true;
                    if (wanted) again();
                } });
                p.setOnErrorListener(new MediaPlayer.OnErrorListener() { public boolean onError(MediaPlayer m, int what, int extra) {
                    if (m == player) drop();
                    return true;
                } });
                p.prepare();
            }
            if (ended) { ended = false; player.seekTo(0); }
            if (!player.isPlaying()) player.start();
        } catch (Exception e) { drop(); }                  // silent, and everything else works
    }

    private void drop() {
        noGap();
        MediaPlayer p = player; player = null; ended = false;
        if (p != null) p.release();
    }
}
