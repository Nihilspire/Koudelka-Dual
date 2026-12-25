package com.jack.koudelka;
import java.util.ArrayList;
/** The core: sound for each frame, 2 MB of RAM (null: no game), the options it was given, the memory card's hash and saves. */
final class Native {
    static long ran, saves, hash = 1;
    static byte[] ram;
    static final ArrayList<String> vars = new ArrayList<>();
    private static double part;
    private static int pending;
    static double fps() { return 59.94; }
    static double sampleRate() { return 44100; }
    static void runFrame() { ran++; part += 44100 / 59.94; int n = (int) part; part -= n; pending += n; }
    static int readAudio(short[] o) { int n = Math.min(pending, o.length / 2); pending -= n; return n * 2; }
    static long memcardHash() { return hash; }
    static boolean saveMemcard() { saves++; return true; }
    static String pollMessage(int[] s) { return null; }
    static void setVariable(String k, String v) { vars.add(k + "=" + v); }
    static byte[] readRam(int a, int n) {
        if (ram == null) return null;
        int p = a & 0x1fffff; if (p + n > ram.length) return null;
        byte[] b = new byte[n]; System.arraycopy(ram, p, b, 0, n); return b;
    }
    static void put(int a, int v) { int p = a & 0x1fffff; for (int i = 0; i < 4; i++) ram[p + i] = (byte) (v >>> 8 * i); }
}
