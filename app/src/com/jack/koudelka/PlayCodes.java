package com.jack.koudelka;

/**
 * The playtest codes (0.14, Dual Playbook 05 "Playtest codes"; the Konami code shows their page): what each does to the game's memory while
 * it's on. MainActivity runs apply() five times a second, between frames.
 *   PARTY HP AND MP KEPT FULL  everyone standing goes back to their maximum; someone down stays down
 *   ENEMIES AT 1 HP            every enemy still standing in a battle has 1 left, so any hit ends it
 *   NO RANDOM FIGHTS           the leader's steps to the next fight never run out (scripted fights still come)
 * Plain Java over a small interface, so tests/codes runs it on the desktop over memory dumped from the game. The addresses are RAM-MAP.md's.
 */
final class PlayCodes {
    interface Ram { byte[] read(int addr, int len); boolean write(int addr, byte[] data); }

    private static final int A = 0x800AF470, G = 0x800B4DD0, ENEMY = 0x800AFA58;
    private static final int HP = 0x410, HP_MAX = 0x412, MP = 0x420, MP_MAX = 0x422, STEPS = 0x218, DEAD = 0x4F0;
    /** what a loaded save starts the count at; it's put back there once it falls under STEPS_LOW, well before a fight at 0 */
    private static final int STEPS_FULL = 796, STEPS_LOW = 400;

    private PlayCodes() {}

    private static int u16(Ram r, int a) { byte[] b = r.read(a, 2); return b == null || b.length < 2 ? -1 : b[0] & 255 | (b[1] & 255) << 8; }
    private static int s32(Ram r, int a, int none) {
        byte[] b = r.read(a, 4);
        return b == null || b.length < 4 ? none : b[0] & 255 | (b[1] & 255) << 8 | (b[2] & 255) << 16 | (b[3] & 255) << 24;
    }
    /** What a pointer holds, or 0 when it points outside the game's memory. */
    private static int ptr(Ram r, int a) { int v = s32(r, a, 0); return v >= 0x80010000 && v < 0x80200000 && (v & 3) == 0 ? v : 0; }
    private static int put16(Ram r, int a, int v) { return r.write(a, new byte[] { (byte) v, (byte) (v >> 8) }) ? 1 : 0; }
    private static int put32(Ram r, int a, int v) { return r.write(a, new byte[] { (byte) v, (byte) (v >> 8), (byte) (v >> 16), (byte) (v >> 24) }) ? 1 : 0; }

    /** Does what's on, in the field and in battle only; how many values were written. */
    static int apply(Ram r, boolean hp, boolean foes, boolean steps) {
        int a = ptr(r, A), g = ptr(r, G), p = a == 0 ? 0 : ptr(r, a + 0x328), n = 0;
        if (a == 0 || g == 0 || p == 0) return 0;
        int scene = s32(r, a + 0x368, -1);
        if (scene != 1 && scene != 2) return 0;
        byte[] sz = r.read(g + 0x1FB, 1);
        int party = sz == null || sz.length < 1 ? 0 : sz[0] & 255;
        if (party < 1 || party > 3) return 0;
        for (int i = 0; i < party; i++) {
            int c = ptr(r, p + 0xC0 + 4 * i);
            if (c == 0) continue;
            if (hp && u16(r, c + HP) > 0) n += fill(r, c + HP, c + HP_MAX) + fill(r, c + MP, c + MP_MAX);
            if (steps && i == 0 && scene == 1) {
                int s = s32(r, c + STEPS, 0);
                if (s > 0 && s < STEPS_LOW) n += put32(r, c + STEPS, STEPS_FULL);
            }
        }
        if (foes && scene == 2) for (int i = 0; i < 3; i++) {
            int e = ptr(r, ENEMY + 4 * i);
            if (e == 0) continue;
            byte[] dead = r.read(e + DEAD, 1);
            if (dead != null && dead.length == 1 && dead[0] == 0 && u16(r, e + HP) > 1) n += put16(r, e + HP, 1);
        }
        return n;
    }

    private static int fill(Ram r, int at, int max) {
        int v = u16(r, at), m = u16(r, max);               // the maximum has no roof of 9999: a party at level 62 has 10404
        return v >= 0 && m > 0 && v < m ? put16(r, at, m) : 0;
    }
}
