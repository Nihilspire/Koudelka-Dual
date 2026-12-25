package com.jack.koudelka;

import java.io.File;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/**
 * PlayCodes.java on the PC (0.14, Dual Playbook 05 "Playtest codes") over the game's own memory, dumped by kd_ramdump.py:
 *   bash tests/codes/run.sh [folder of field.hex and battle.hex]      (default ~/koudelka-work/ram)
 * field.hex is a loaded save in the field (three in the party), battle.hex the first fight of a new game (one in the party). Each code
 * changes what it says and nothing else, someone down stays down, and nothing is written in a title, a movie or a room with bad pointers.
 */
public class PlayCodesTest {
    static int pass, fail;
    static void check(boolean ok, String msg) { if (ok) { pass++; System.out.println("PASS " + msg); } else { fail++; System.out.println("FAIL " + msg); } }

    static final class Mem implements PlayCodes.Ram {
        final byte[] m; final List<int[]> wrote = new ArrayList<int[]>();
        Mem(byte[] m) { this.m = m.clone(); }
        public byte[] read(int addr, int len) { int o = addr & 0x1FFFFF; return (addr & 0x7FE00000) != 0 || o + len > m.length ? null : Arrays.copyOfRange(m, o, o + len); }
        public boolean write(int addr, byte[] d) { int o = addr & 0x1FFFFF; System.arraycopy(d, 0, m, o, d.length); wrote.add(new int[] { o, d.length }); return true; }
        int u8(int a) { return m[a & 0x1FFFFF] & 255; }
        int u16(int a) { return u8(a) | u8(a + 1) << 8; }
        int u32(int a) { return u16(a) | u16(a + 2) << 16; }
        void set(int a, int v, int n) { for (int i = 0; i < n; i++) m[(a & 0x1FFFFF) + i] = (byte) (v >> 8 * i); }
        int A() { return u32(0x800AF470); }
        int G() { return u32(0x800B4DD0); }
        int P() { return u32(A() + 0x328); }
        int who(int i) { return u32(P() + 0xC0 + 4 * i); }
        int foe(int i) { return u32(0x800AFA58 + 4 * i); }
        int party() { return u8(G() + 0x1FB); }
    }
    static byte[] hex(File f) throws Exception {
        byte[] t = Files.readAllBytes(f.toPath()); byte[] out = new byte[1 << 21]; int n = 0, hi = -1;
        for (byte b : t) { int v = Character.digit(b, 16); if (v < 0) continue; if (hi < 0) hi = v; else { out[n++] = (byte) (hi << 4 | v); hi = -1; } }
        if (n != out.length) throw new Exception(f + ": " + n + " bytes");
        return out;
    }
    /** How many bytes differ outside the ranges named {address, length}. */
    static int stray(byte[] a, byte[] b, int[]... but) {
        int n = 0;
        next: for (int i = 0; i < a.length; i++) {
            if (a[i] == b[i]) continue;
            for (int[] r : but) if (i >= (r[0] & 0x1FFFFF) && i < (r[0] & 0x1FFFFF) + r[1]) continue next;
            n++;
        }
        return n;
    }

    public static void main(String[] a) throws Exception {
        byte[] field = hex(new File(a[0], "field.hex")), battle = hex(new File(a[0], "battle.hex"));

        // ---- the field
        Mem m = new Mem(field);
        check(m.u32(m.A() + 0x368) == 1 && m.party() == 3, "field.hex: the field, three in the party");
        check(PlayCodes.apply(m, false, false, false) == 0 && stray(field, m.m) == 0, "nothing on: nothing written");
        check(PlayCodes.apply(m, true, true, true) >= 0 && m.wrote.size() == PlayCodes.apply(new Mem(field), true, true, true), "it counts what it writes (" + m.wrote.size() + ")");
        for (int i = 0; i < 3; i++) { m.set(m.who(i) + 0x410, 1 + i, 2); m.set(m.who(i) + 0x420, i, 2); }
        byte[] was = m.m.clone();
        check(PlayCodes.apply(m, true, false, false) == 6, "PARTY HP AND MP KEPT FULL: six values, HP and MP of three");
        boolean full = true; int[][] own = new int[6][];
        for (int i = 0; i < 3; i++) { int c = m.who(i); full &= m.u16(c + 0x410) == m.u16(c + 0x412) && m.u16(c + 0x420) == m.u16(c + 0x422) && m.u16(c + 0x412) > 100; own[2 * i] = new int[] { c + 0x410, 2 }; own[2 * i + 1] = new int[] { c + 0x420, 2 }; }
        check(full && stray(was, m.m, own) == 0 && m.u16(m.who(0) + 0x410) > 9999, "  each at their own maximum (over 9999 here), and nothing else in memory changed");
        check(PlayCodes.apply(m, true, false, false) == 0, "  the next go finds nothing to do");
        m.set(m.who(1) + 0x410, 0, 2); m.set(m.who(1) + 0x420, 0, 2);
        check(PlayCodes.apply(m, true, false, false) == 0 && m.u16(m.who(1) + 0x410) == 0, "  someone down stays down");
        m = new Mem(field);
        int s = m.who(0) + 0x218;
        m.set(s, 399, 4); int n = PlayCodes.apply(m, false, false, true);
        check(n == 1 && m.u32(s) == 796, "NO RANDOM FIGHTS: under 400 steps the leader's count goes back to 796");
        m.set(s, 400, 4); check(PlayCodes.apply(m, false, false, true) == 0 && m.u32(s) == 400, "  at 400 it's left alone");
        m.set(s, 0, 4); check(PlayCodes.apply(m, false, false, true) == 0 && m.u32(s) == 0, "  a count at 0 (no fights here, or one starting) is left alone");
        m.set(s, -3, 4); check(PlayCodes.apply(m, false, false, true) == 0, "  and one below it");
        m = new Mem(field); was = m.m.clone(); PlayCodes.apply(m, false, true, false);
        check(stray(was, m.m) == 0, "ENEMIES AT 1 HP does nothing in the field");

        // ---- a battle
        m = new Mem(battle);
        int foes = 0; for (int i = 0; i < 3; i++) if (m.foe(i) >= 0x80010000 - 0 && m.foe(i) < 0x80200000 && m.u8(m.foe(i) + 0x4F0) == 0 && m.u16(m.foe(i) + 0x410) > 1) foes++;
        check(m.u32(m.A() + 0x368) == 2 && m.party() == 1 && foes > 0, "battle.hex: a battle, one in the party, " + foes + " standing");
        was = m.m.clone();
        n = PlayCodes.apply(m, false, true, false);
        int[][] hp = new int[3][]; boolean one = true;
        for (int i = 0; i < 3; i++) { int e = m.foe(i); hp[i] = new int[] { e + 0x410, 2 }; if (e != 0 && n > 0 && m.u8(e + 0x4F0) == 0) one &= m.u16(e + 0x410) <= 1; }
        check(n == foes && one && stray(was, m.m, hp) == 0, "ENEMIES AT 1 HP: each standing enemy has 1, nothing else changed");
        check(PlayCodes.apply(m, false, true, false) == 0, "  the next go finds nothing to do");
        m = new Mem(battle); int e0 = 0; for (int i = 0; i < 3; i++) if (m.foe(i) != 0 && e0 == 0) e0 = m.foe(i);
        m.set(e0 + 0x4F0, 1, 1); int hpWas = m.u16(e0 + 0x410);
        PlayCodes.apply(m, false, true, false);
        check(m.u16(e0 + 0x410) == hpWas, "  a dead one is left alone");
        m = new Mem(battle); m.set(m.who(0) + 0x410, 5, 2); int steps = m.u32(m.who(0) + 0x218); m.set(m.who(0) + 0x218, 50, 4);
        check(PlayCodes.apply(m, true, false, true) >= 1 && m.u16(m.who(0) + 0x410) == m.u16(m.who(0) + 0x412) && m.u32(m.who(0) + 0x218) == 50, "in battle HP is kept full and the steps aren't touched (they were " + steps + ")");

        // ---- where nothing may be written
        boolean quiet = true;
        for (int scene : new int[] { 0, 3, 4, 5, 99 }) { m = new Mem(field); m.set(m.A() + 0x368, scene, 4); for (int i = 0; i < 3; i++) m.set(m.who(i) + 0x410, 1, 2); quiet &= PlayCodes.apply(m, true, true, true) == 0 && m.wrote.isEmpty(); }
        check(quiet, "the title, a movie, a story scene, the end: nothing written");
        m = new Mem(new byte[1 << 21]);
        check(PlayCodes.apply(m, true, true, true) == 0 && m.wrote.isEmpty(), "memory all 0 (the machine just switched on): nothing");
        byte[] ff = new byte[1 << 21]; Arrays.fill(ff, (byte) 0xFF); m = new Mem(ff);
        check(PlayCodes.apply(m, true, true, true) == 0 && m.wrote.isEmpty(), "memory all FF: nothing");
        quiet = true;
        java.util.Random rnd = new java.util.Random(3);
        for (int k = 0; k < 40; k++) { byte[] r = new byte[1 << 21]; rnd.nextBytes(r); m = new Mem(r); quiet &= PlayCodes.apply(m, true, true, true) == 0 && m.wrote.isEmpty(); }
        check(quiet, "40 lots of random memory: nothing");
        for (int bad : new int[] { 0, 0x80200000, 0x1F800000, 0x80100001 }) {
            m = new Mem(field); m.set(0x800AF470, bad, 4);
            if (PlayCodes.apply(m, true, true, true) != 0) quiet = false;
            m = new Mem(field); int p = m.P(); m.set(p + 0xC0, bad, 4); m.set(m.G() + 0x1FB, 1, 1);
            if (PlayCodes.apply(m, true, true, true) != 0) quiet = false;
        }
        m = new Mem(field); m.set(m.G() + 0x1FB, 0, 1); quiet &= PlayCodes.apply(m, true, true, true) == 0;
        m = new Mem(field); m.set(m.G() + 0x1FB, 9, 1); quiet &= PlayCodes.apply(m, true, true, true) == 0;
        check(quiet, "a pointer to nowhere, or a party of none or nine: nothing");
        m = new Mem(field); m.set(m.who(0) + 0x410, 1, 2); m.set(m.who(0) + 0x412, 0, 2);
        PlayCodes.apply(m, true, false, false);
        check(m.u16(m.who(0) + 0x410) == 1, "a maximum of 0 is not written");

        System.out.println(fail == 0 ? "ALL PASS (" + pass + " checks)" : fail + " of " + (pass + fail) + " FAILED");
        System.exit(fail == 0 ? 0 : 1);
    }
}
