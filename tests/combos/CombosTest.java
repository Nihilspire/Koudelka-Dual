package com.jack.koudelka;

import java.util.Arrays;
import java.util.HashSet;
import java.util.Random;

/**
 * Combos.java on the PC (0.14, Dual Playbook 05 "Combos"; after Symphony of the Night Dual's test): bash tests/combos/run.sh
 * The key path (a combo only while the COMBO KEY is held and in play, its second key swallowed down, repeated and up, the COMBO KEY
 * itself passing to the game, the 250 ms guard, SOLO when it's let go with no combo made, the menu letting go of everything), the
 * binding rules (swaps, the COMBO KEY refused as a combo's second key), the pref (round trip, unreadable, a later version's combo, one
 * missing) and 20000 random rebinds in which no combo loses its key and no two share one.
 */
public class CombosTest {
    static int pass, fail;
    static void check(boolean ok, String msg) { if (ok) { pass++; System.out.println("PASS " + msg); } else { fail++; System.out.println("FAIL " + msg); } }
    static final int A = 96, B = 97, X = 99, R2 = 105, SELECT = 109, F4 = 134;

    public static void main(String[] a) {
        Combos c = new Combos();
        check(c.comboKey == Combos.L3 && c.keys[0] == Combos.L1 && c.keys[1] == Combos.L2 && c.keys[2] == Combos.R1 && c.keys[3] == X,
              "defaults: L3, then L1 save, L2 load, R1 fast forward, X rewind");
        check(Combos.NAMES.length == 4 && Combos.NAMES[Combos.SAVE1].equals("Save slot 1") && Combos.NAMES[Combos.LOAD1].equals("Load slot 1")
              && Combos.NAMES[Combos.FAST].equals("Fast forward") && Combos.NAMES[Combos.REWIND].equals("Rewind") && Combos.REWIND == 3,
              "the four, in the order the pref counts them (rewind fourth, as in the other Duals)");

        long t = 10000;
        check(c.key(Combos.L1, true, false, t, true) == Combos.PASS && c.key(Combos.L1, false, false, t + 50, true) == Combos.PASS, "L1 alone goes to the game");
        // L3 held: L3 itself passes (it's a game button), L1 makes SAVE SLOT 1 and is swallowed
        check(c.key(Combos.L3, true, false, t += 1000, true) == Combos.PASS && c.held(), "the COMBO KEY passes to the game, and is held");
        check(c.key(Combos.L3, true, true, t += 300, true) == Combos.PASS && c.held(), "  its repeats pass too, and it stays held");
        check(c.key(Combos.L1, true, false, t += 20, true) == Combos.SAVE1, "L3 & L1: save slot 1");
        check(c.key(Combos.L1, true, true, t += 400, true) == Combos.EAT, "  L1's repeats are swallowed (one save a press)");
        check(c.key(Combos.L3, false, false, t += 10, true) == Combos.PASS, "  L3 let go after a combo passes, not SOLO");
        check(c.key(Combos.L1, true, true, t += 10, true) == Combos.EAT, "  L1 still down after L3 is up: its repeats stay swallowed");
        check(c.key(Combos.L1, false, false, t += 10, true) == Combos.EAT, "  and so is its release");
        check(c.key(Combos.L1, true, false, t += 10, true) == Combos.PASS, "  L1 again, L3 up: the game's");
        c.key(Combos.L1, false, false, t += 10, true);
        // two combos while L3 stays down
        c.key(Combos.L3, true, false, t += 1000, true);
        check(c.key(Combos.R1, true, false, t += 30, true) == Combos.FAST && c.key(Combos.R1, false, false, t += 30, true) == Combos.EAT, "L3 & R1: fast forward, R1's release swallowed");
        check(c.key(Combos.L2, true, false, t += 300, true) == Combos.LOAD1, "L3 & L2 with L3 still held: load slot 1");
        check(c.key(Combos.L2, false, false, t += 5, true) == Combos.EAT && c.key(Combos.L2, true, false, t += 5, true) == Combos.EAT,
              "the same trigger again within 250 ms (key, then axis) makes no second combo");
        c.key(Combos.L2, false, false, t += 5, true);
        check(c.key(Combos.L2, true, false, t += 300, true) == Combos.LOAD1, "  past 250 ms it does");
        c.key(Combos.L2, false, false, t += 5, true);
        check(c.key(SELECT, true, false, t += 5, true) == Combos.PASS && c.key(SELECT, false, false, t += 5, true) == Combos.PASS, "a key that isn't a combo's (Select) still works with L3 held");
        c.key(Combos.L3, false, false, t += 5, true);
        // the COMBO KEY by itself: SOLO, once, for a hotkey on it
        c.key(Combos.L3, true, false, t += 1000, true);
        check(c.key(Combos.L3, false, false, t += 90, true) == Combos.SOLO, "L3 pressed and let go with no combo made: SOLO");
        check(c.key(Combos.L3, false, false, t += 5, true) == Combos.PASS, "  a second release (no press before it) is nothing");
        c.key(Combos.L3, true, false, t += 1000, true);
        c.key(SELECT, true, false, t += 20, true); c.key(SELECT, false, false, t += 20, true);
        check(c.key(Combos.L3, false, false, t += 20, true) == Combos.SOLO, "  a key that made no combo meanwhile doesn't count against it");
        // REWIND: held, and quick taps each count (no 250 ms guard)
        c.key(Combos.L3, true, false, t += 1000, true);
        check(c.key(X, true, false, t += 20, true) == Combos.REWIND, "L3 & X: rewind");
        check(c.key(X, true, true, t += 300, true) == Combos.EAT, "  X's repeats while held are swallowed");
        check(c.key(X, false, false, t += 10, true) == Combos.EAT, "  X let go is swallowed (the caller ends the rewind)");
        check(c.key(X, true, false, t += 40, true) == Combos.REWIND, "  a quick second tap counts too");
        c.key(X, false, false, t += 10, true);
        c.key(Combos.L3, false, false, t += 5, true);
        check(c.key(X, true, false, t += 10, true) == Combos.PASS, "X with L3 up is the game's (Square)");
        c.key(X, false, false, t, true);
        // only in play
        c.key(Combos.L3, true, false, t += 1000, false);
        check(!c.held() && c.key(Combos.L1, true, false, t += 20, false) == Combos.PASS, "the menu up: no combo");
        c.key(Combos.L1, false, false, t, false);
        check(c.key(Combos.L3, false, false, t, false) == Combos.PASS, "  and no SOLO");
        c.key(Combos.L3, true, false, t += 1000, false);
        check(c.key(Combos.L1, true, false, t += 20, true) == Combos.PASS, "L3 pressed in the menu and still down as the game goes on: no combo");
        c.key(Combos.L1, false, false, t, true); c.key(Combos.L3, false, false, t, true);
        c.key(Combos.L3, true, false, t += 1000, true);
        check(c.key(Combos.L1, true, false, t += 20, true) == Combos.SAVE1, "L3 held in play, then L1: a combo");
        c.releaseAll();                                    // the menu opened: L1's and L3's ups may never come
        check(!c.held() && c.key(Combos.L1, true, false, t += 600, true) == Combos.PASS, "after the menu let go of everything, L1 is the game's again");
        c.key(Combos.L1, false, false, t, true);
        check(c.key(Combos.L3, false, false, t, true) == Combos.PASS, "  and L3's late release makes no SOLO");

        // binding
        Combos b = new Combos();
        check(!b.setKey(0, Combos.L3) && b.keys[0] == Combos.L1, "the COMBO KEY is refused as a combo's second key");
        check(!b.setKey(-1, A) && !b.setKey(4, A), "a combo that isn't there is refused");
        check(b.setKey(0, Combos.R1) && b.keys[0] == Combos.R1 && b.keys[2] == Combos.L1, "a key another combo has swaps");
        b.setComboKey(Combos.L2);
        check(b.comboKey == Combos.L2 && b.keys[1] == Combos.L3, "the COMBO KEY onto a combo's key swaps: that combo takes L3");
        check(b.setKey(2, F4) && b.keys[2] == F4, "any other key will do (F4)");
        // the pref
        Combos r = Combos.load(b.save());
        check(r.comboKey == b.comboKey && Arrays.equals(r.keys, b.keys), "the pref round trip: " + b.save());
        check(Combos.load("junk").comboKey == Combos.L3 && Combos.load("").keys[0] == Combos.L1 && Combos.load(null).keys[2] == Combos.R1, "unreadable or none: the defaults");
        Combos later = Combos.load("106|102:0,104:1,103:2,99:3,134:9");
        check(later.keys.length == 4 && later.keys[0] == Combos.L1 && later.indexOf(F4) < 0, "a later version's combo (index 9) is dropped, not the pref");
        Combos older = Combos.load("106|103:0,102:1,99:2");
        check(older.keys[0] == Combos.R1 && older.keys[1] == Combos.L1 && older.keys[2] == X && older.keys[3] == -1, "a combo the pref has no key for gets its default only where it's free (X taken: none)");
        Combos older2 = Combos.load("106|102:0,104:1,103:2");
        check(older2.keys[3] == X && older2.keys[2] == Combos.R1, "  and where free, its default (a three-combo pref gets rewind on X)");
        Combos none = Combos.load(older.save());
        check(none.comboKey == older.comboKey && Arrays.equals(none.keys, older.keys), "  one with no key is read back so: " + older.save());
        check(older.setKey(3, B) && older.keys[3] == B, "  and takes a key when it's given one");
        check(Combos.load("104|104:0,102:1").keys[0] != 104, "a combo on the COMBO KEY in a pref isn't taken");
        b.reset();
        check(b.comboKey == Combos.L3 && Arrays.equals(b.keys, Combos.DEFAULTS), "BACK TO DEFAULTS puts them back");
        c.setKey(0, A);
        check(Combos.DEFAULTS[0] == Combos.L1 && new Combos().keys[0] == Combos.L1, "changing one table leaves the defaults alone");

        // a random rebind run: no combo loses its key, no two share one, none is the COMBO KEY
        Random rnd = new Random(31);
        int[] pool = { 96, 97, 99, 100, 102, 103, 104, 105, 106, 107, 108, 109, 19, 20, 21, 22, F4 };
        Combos z = new Combos();
        boolean ok = true; String why = "";
        for (int i = 0; i < 20000 && ok; i++) {
            int code = pool[rnd.nextInt(pool.length)];
            if (rnd.nextInt(5) == 0) z.setComboKey(code); else z.setKey(rnd.nextInt(Combos.NAMES.length), code);
            HashSet<Integer> seen = new HashSet<Integer>();
            for (int k : z.keys) { if (k < 0 || k == z.comboKey || !seen.add(k)) { ok = false; why = "step " + i + ": " + z.save(); } }
            Combos back = Combos.load(z.save());
            if (back.comboKey != z.comboKey || !Arrays.equals(back.keys, z.keys)) { ok = false; why = "step " + i + " pref: " + z.save(); }
        }
        check(ok, "20000 random rebinds: every combo keeps a key of its own, never the COMBO KEY, and the pref reads back " + why);

        // random presses: whatever comes, a second key's down that was swallowed has its up swallowed, and one that passed has its up passed
        Combos p = new Combos();
        HashSet<Integer> down = new HashSet<Integer>(), eaten = new HashSet<Integer>();
        String odd = "";
        long now = 1000;
        for (int i = 0; i < 200000 && odd.isEmpty(); i++) {
            int code = pool[rnd.nextInt(pool.length)];
            now += rnd.nextInt(120);
            if (down.contains(code)) {
                boolean rep = rnd.nextBoolean();
                int k = p.key(code, rep, rep, now, true);
                boolean want = eaten.contains(code);
                if (want != (k == Combos.EAT)) odd = "step " + i + ": key " + code + (rep ? " repeat" : " up") + " gave " + k + ", its press was " + (want ? "swallowed" : "passed");
                if (!rep) { down.remove(code); eaten.remove(code); }
            } else {
                int k = p.key(code, true, false, now, true);
                down.add(code);
                if (k != Combos.PASS) eaten.add(code);
                if (code == p.comboKey && k != Combos.PASS) odd = "step " + i + ": the COMBO KEY didn't pass";
            }
        }
        check(odd.isEmpty(), "200000 random presses: no key's down goes to the game without its up, and none the other way " + odd);

        System.out.println(fail == 0 ? "ALL PASS (" + pass + " checks)" : fail + " of " + (pass + fail) + " FAILED");
        System.exit(fail == 0 ? 0 : 1);
    }
}
