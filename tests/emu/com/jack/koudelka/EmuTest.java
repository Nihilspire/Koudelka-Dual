package com.jack.koudelka;
import android.media.AudioTrack;
import java.util.ArrayList;

public final class EmuTest {
    private static int pass, fail;
    private static void ok(String n, boolean c, Object x) { if (c) pass++; else { fail++; System.out.println("FAIL " + n + "  " + x); } }

    private static long clock;
    private static void tick(Emu e, double hz, int n) {
        long vs = (long) (1e9 / hz);
        for (int i = 0; i < n; i++) { clock += vs; Emu.testClockNs = clock; e.vsync(); if (AudioTrack.last != null) AudioTrack.last.advance(vs); }
    }
    private static Emu fresh(double hz) { Emu e = new Emu(); e.displayHz = (float) hz; Native.vars.clear(); Native.saves = 0; e.start(); return e; }

    static final int A = 0x801F1590, SCENE = A + 0x368, LOAD = A + 0x398;
    static final String FAST = "pcsx_rearmed_psxclock=75", OWN = "pcsx_rearmed_psxclock=auto";

    public static void main(String[] a) {
        clock = 1_000_000_000L;
        // ---- ten minutes at each refresh rate: the game at its own speed, the sound never dry once it's going, nothing thrown away
        for (double hz : new double[] {60, 59.94, 50, 90, 120, 144}) {
            Emu e = fresh(hz); tick(e, hz, (int) (hz * 5)); AudioTrack t = AudioTrack.last; long u = t.under, f0 = e.frameCount; double min = 1e9, max = 0;
            for (int i = 0; i < hz * 600; i++) { tick(e, hz, 1); long fill = t.written - t.played; min = Math.min(min, fill); max = Math.max(max, fill); }
            double fps = (e.frameCount - f0) / 600.0, want = hz > 58 && hz < 62 ? hz : 59.94;
            ok(hz + " Hz: " + want + " frames a second", Math.abs(fps - want) < .02, fps);
            ok(hz + " Hz: the sound never runs dry, and nothing is dropped", t.under == u && t.drops == 0, (t.under - u) + " dry, " + t.drops + " dropped, " + min / 44.1 + ".." + max / 44.1 + " ms queued");
            e.stop();
        }
        // ---- fast forward, REWIND, pause
        Emu e = fresh(60); long f = e.frameCount; tick(e, 60, 10); ok("one frame a refresh", e.frameCount - f == 10, e.frameCount - f);
        e.fastForward = true; f = e.frameCount; tick(e, 60, 10); ok("fast forward: three", e.frameCount - f == 30, e.frameCount - f);
        e.rewinding = true; f = e.frameCount; tick(e, 60, 10); ok("REWIND with fast forward on: one step a refresh", e.frameCount - f == 10, e.frameCount - f);
        e.rewinding = false; e.fastForward = false; e.paused = true; f = e.frameCount; tick(e, 60, 10);
        ok("paused: none, the sound stopped", e.frameCount == f && AudioTrack.last.getPlayState() != AudioTrack.PLAYSTATE_PLAYING, e.frameCount - f);
        e.paused = false; tick(e, 60, 10); ok("on again, with sound", e.frameCount - f == 10 && AudioTrack.last.getPlayState() == AudioTrack.PLAYSTATE_PLAYING, e.frameCount - f);
        e.stop();

        // ---- NO SLOWDOWN
        Native.ram = null; e = fresh(60); tick(e, 60, 60); ok("no game's RAM: the core's own clock, told once", Native.vars.size() == 1 && Native.vars.get(0).equals(OWN), Native.vars); e.stop();
        Native.ram = new byte[0x200000]; Native.put(0x800AF470, A); Native.put(SCENE, 1); Native.put(LOAD, 2);
        e = fresh(60); tick(e, 60, 300); ok("walking about: its own clock", Native.vars.size() == 1 && Native.vars.get(0).equals(OWN), Native.vars);
        Native.vars.clear(); Native.put(SCENE, 2); Native.put(LOAD, 1); tick(e, 60, 120); ok("a fight loading: nothing changes", Native.vars.isEmpty(), Native.vars);
        Native.put(LOAD, 2); tick(e, 60, 31); ok("the fight on: the faster clock within half a second", Native.vars.size() == 1 && Native.vars.get(0).equals(FAST), Native.vars);
        tick(e, 60, 600); ok("told once", Native.vars.size() == 1, Native.vars);
        e.noSlowdown = false; tick(e, 60, 31); ok("switched off in the fight: its own again", Native.vars.size() == 2 && Native.vars.get(1).equals(OWN), Native.vars);
        e.noSlowdown = true; tick(e, 60, 31); ok("and on", Native.vars.size() == 3 && Native.vars.get(2).equals(FAST), Native.vars);
        e.resetClock(); tick(e, 60, 31); ok("the core's options set again: told again", Native.vars.size() == 4 && Native.vars.get(3).equals(FAST), Native.vars);
        Native.put(SCENE, 3); tick(e, 60, 31); ok("a movie: its own", Native.vars.size() == 5 && Native.vars.get(4).equals(OWN), Native.vars);
        Native.put(SCENE, 1); tick(e, 60, 60); Native.put(SCENE, 2); e.fastForward = true; e.frameCount += 1; tick(e, 60, 12); ok("in fast forward too, from any count", Native.vars.size() == 6 && Native.vars.get(5).equals(FAST), Native.vars);
        e.fastForward = false; Native.vars.clear(); Native.put(0x800AF470, 0); tick(e, 60, 31); ok("the game reset, its root pointer gone: its own", Native.vars.size() == 1 && Native.vars.get(0).equals(OWN), Native.vars);
        Native.put(0x800AF470, 0xBFC00000); tick(e, 60, 31); ok("a pointer out of RAM isn't followed", Native.vars.size() == 1, Native.vars);
        e.stop();

        // ---- the memory card, once its writes have settled
        e = fresh(60); tick(e, 60, 400); long s0 = Native.saves; Native.hash = 2; tick(e, 60, 180); Native.hash = 3; tick(e, 60, 180); ok("still being written: not yet", Native.saves == s0, Native.saves - s0);
        tick(e, 60, 360); ok("settled: saved, once", Native.saves == s0 + 1, Native.saves - s0); tick(e, 60, 900); ok("not again", Native.saves == s0 + 1, Native.saves - s0);
        e.fastForward = true; e.frameCount = e.frameCount / 3 * 3 + 1; Native.hash = 4; tick(e, 60, 200); ok("in fast forward too, from a count that isn't a multiple of 3", Native.saves == s0 + 2, Native.saves - s0);
        e.fastForward = false; e.stop(); ok("stopping saves it", Native.saves == s0 + 3, Native.saves - s0);

        // ---- work between frames
        e = fresh(60); tick(e, 60, 5); final ArrayList<String> did = new ArrayList<>();
        e.post(new Runnable() { public void run() { did.add("one"); } }); e.post(new Runnable() { public void run() { did.add("two"); } }); ok("posted while the game runs: waits for the next refresh", did.isEmpty(), did);
        tick(e, 60, 1); ok("then in order", did.toString().equals("[one, two]"), did);
        e.post(new Runnable() { public void run() { did.add("three"); } }); e.runNow(new Runnable() { public void run() { did.add("now"); } }); ok("runNow: what was waiting first, then it", did.toString().equals("[one, two, three, now]"), did);
        clock += 200_000_000L; Emu.testClockNs = clock; e.post(new Runnable() { public void run() { did.add("late"); } }); ok("the screen off: at once", did.get(did.size() - 1).equals("late"), did);
        tick(e, 60, 1); e.post(new Runnable() { public void run() { throw new IllegalStateException("x"); } }); f = e.frameCount; tick(e, 60, 3); ok("work that fails doesn't stop the game", e.frameCount - f == 3 && CrashReport.last.contains("between frames"), CrashReport.last); e.stop();

        // ---- no sound to be had
        e = fresh(60); tick(e, 60, 5); e.paused = true; tick(e, 60, 2); AudioTrack.refuse = true; e.paused = false; f = e.frameCount; tick(e, 60, 60);
        ok("Android won't start the sound again: the game goes on without", e.frameCount - f == 60 && CrashReport.last.contains("goes on without"), CrashReport.last); e.stop();
        e = fresh(60); f = e.frameCount; tick(e, 60, 60); ok("nor at the start", e.frameCount - f == 60 && CrashReport.last.startsWith("no sound"), CrashReport.last); e.stop(); AudioTrack.refuse = false;
        System.out.println(fail == 0 ? "ALL PASS (" + pass + " checks)" : fail + " of " + (pass + fail) + " FAILED");
        System.exit(fail == 0 ? 0 : 1);
    }
}
