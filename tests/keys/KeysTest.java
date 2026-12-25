package com.jack.koudelka;

import java.util.Arrays;
import java.util.HashSet;
import java.util.List;
import java.util.Random;

/**
 * Keys.java and Triggers.java on the PC (0.14, Dual Playbook 05 "Remapping: CONTROLLER BUTTONS"): bash tests/keys/run.sh
 * The defaults (every PlayStation button on a pad key, the hotkeys on a keyboard), a rebind swapping instead of leaving something with
 * no key, a controller's and a keyboard's key kept apart, the two prefs (round trip, 0.13's own, unreadable, a later version's), 20000
 * random rebinds, and one pull of a trigger being one press however the pad reports it.
 */
public class KeysTest {
    static int pass, fail;
    static void check(boolean ok, String msg) { if (ok) { pass++; System.out.println("PASS " + msg); } else { fail++; System.out.println("FAIL " + msg); } }
    static final int A = 96, B = 97, X = 99, Y = 100, L1 = 102, R1 = 103, L2 = 104, R2 = 105, L3 = 106, R3 = 107, START = 108, SELECT = 109, F5 = 135, F7 = 137, TAB = 61, F4 = 134, ESC = 111;
    static final int CROSS = 0, SQUARE = 1, CIRCLE = 8;
    static int hot(int i) { return Keys.HOT0 + i; }
    static Keys fresh() { Keys k = new Keys(); k.defaults(); return k; }

    public static void main(String[] a) {
        Keys d = fresh();
        boolean one = true;
        for (int b = 0; b < Keys.BUTTONS; b++) one &= d.keys(b).size() == 1 && Keys.pad(d.keys(b).get(0));
        check(one, "defaults: each of the 16 PlayStation buttons has one pad key");
        check(d.button(A) == CROSS && d.button(B) == CIRCLE && d.button(X) == SQUARE && d.button(Y) == 9, "  A Cross, B Circle, X Square, Y Triangle");
        check(d.hot(F5) == Keys.SAVE && d.hot(F7) == Keys.LOAD && d.hot(TAB) == Keys.FAST && d.hot(F4) == Keys.PANEL && d.hot(ESC) == Keys.PAUSE,
              "  the hotkeys on a keyboard: F5, F7, Tab, F4, Esc");
        check(d.keys(hot(Keys.SWAP)).isEmpty() && d.keys(hot(Keys.REWIND)).isEmpty(), "  swap screens and rewind have none until one is picked");
        check(d.of(131) == -1 && d.button(131) == -1 && d.hot(131) == -1 && d.button(F5) == -1 && d.hot(A) == -1, "  a key with no job is nothing, and a hotkey's isn't a button");

        // a rebind swaps
        check(d.bind(CROSS, B) && d.button(B) == CROSS && d.button(A) == CIRCLE && d.keys(CROSS).size() == 1, "Cross onto B: Circle takes A");
        d = fresh();
        check(d.bind(hot(Keys.REWIND), R3) && d.hot(R3) == Keys.REWIND && d.keys(15).isEmpty(), "a hotkey with no key takes R3: R3's own button has none (the page says NONE)");
        check(d.bind(15, R2) && d.button(R2) == 15 && d.keys(13).isEmpty(), "  that button onto R2's key: R2 has none now, nothing to swap with");
        d = fresh();
        d.bind(hot(Keys.PANEL), SELECT);
        check(d.hot(SELECT) == Keys.PANEL && d.hot(F4) == Keys.PANEL && d.keys(hot(Keys.PANEL)).get(0) == SELECT, "a pad key for LINK PANEL leaves F4 working, and the pad's is listed first");
        d.bind(hot(Keys.PANEL), START);
        check(d.hot(START) == Keys.PANEL && d.button(SELECT) == 3 && d.hot(F4) == Keys.PANEL, "  moved on to START: SELECT goes to what START was");
        d.bind(hot(Keys.SAVE), F7);
        check(d.hot(F7) == Keys.SAVE && d.hot(F5) == Keys.LOAD, "quick save onto F7: quick load takes F5");
        d = fresh();
        d.bind(CROSS, 62);
        check(d.button(62) == CROSS && d.button(A) == CROSS, "a keyboard's Space for Cross leaves the pad's A");
        d.bind(CROSS, A);
        check(d.button(A) == CROSS && d.keys(CROSS).size() == 2, "the key it already has changes nothing");
        // what no function may have
        boolean res = true;
        for (int code : new int[] { 4, 110, 3, 24, 25, 26, 164, 187, 0, -1 }) res &= !d.bind(CROSS, code) && d.of(code) == -1;
        check(res && d.keys(CROSS).size() == 2, "Back, the home buttons, volume, power and nonsense are refused");
        check(!d.bind(16, B) && !d.bind(99, B) && !d.bind(hot(Keys.HOT.length), B) && !d.bind(-1, B) && d.button(B) == CIRCLE, "a job that isn't there is refused");
        Keys c = d.copy(); c.bind(CIRCLE, Y);
        check(d.button(B) == CIRCLE && c.button(Y) == CIRCLE, "a copy changes alone (the emulator's thread reads the old one)");
        c.clear(CIRCLE);
        check(c.keys(CIRCLE).isEmpty() && d.button(B) == CIRCLE, "clear takes every key off one job");

        // the prefs
        d = fresh(); d.bind(CROSS, B); d.bind(hot(Keys.SWAP), SELECT);
        Keys r = Keys.load(d.saveButtons(), d.saveHot(), Keys.HOT.length);
        check(r.saveButtons().equals(d.saveButtons()) && r.saveHot().equals(d.saveHot()) && r.hot(SELECT) == Keys.SWAP && r.button(B) == CROSS, "the prefs round trip: " + d.saveHot());
        Keys n = Keys.load(null, null, 0), e = Keys.load("", "", 0), f = fresh();
        check(n.saveButtons().equals(f.saveButtons()) && n.saveHot().equals(f.saveHot()) && e.saveHot().equals(f.saveHot()), "nothing saved: the defaults");
        check(Keys.load("{oops", "[1,2]", 7).saveButtons().equals(f.saveButtons()) && Keys.load("{oops", "[1,2]", 7).saveHot().equals(f.saveHot()), "unreadable: the defaults");
        // 0.13's own prefs: four hotkeys known, FAST on a pad button that also had a PlayStation button, F4 for the panel
        Keys old = Keys.load("{\"96\":0,\"97\":8,\"99\":1,\"107\":15}", "{\"107\":2,\"134\":3}", 0);
        check(old.hot(R3) == Keys.FAST && old.button(R3) == -1, "0.13's prefs: a key both name is the hotkey's, as it was");
        check(old.hot(F4) == Keys.PANEL && old.button(A) == CROSS && old.button(Y) == -1, "  the rest as saved, a button it left without a key still without one");
        check(old.hot(ESC) == Keys.PAUSE, "  the hotkeys added since get their default keys (Esc for the pause menu)");
        Keys cleared = Keys.load(f.saveButtons(), "{\"135\":0}", Keys.HOT.length);
        check(cleared.hot(F5) == Keys.SAVE && cleared.keys(hot(Keys.LOAD)).isEmpty() && cleared.keys(hot(Keys.PAUSE)).isEmpty(), "a hotkey the player cleared in this version stays cleared");
        Keys later = Keys.load("{\"96\":0,\"97\":40}", "{\"135\":0,\"131\":31}", 40);
        check(later.button(A) == CROSS && later.of(B) == -1 && later.hot(F5) == Keys.SAVE && later.of(131) == -1, "a later version's jobs are dropped, not the table");
        Keys bad = Keys.load("{\"4\":0,\"96\":0}", "{\"24\":2}", Keys.HOT.length);
        check(bad.of(4) == -1 && bad.of(24) == -1 && bad.button(A) == CROSS, "Back or volume in a pref isn't taken");

        // a random run over pad and keyboard keys
        Random rnd = new Random(7);
        int[] pool = { 96, 97, 99, 100, 102, 103, 104, 105, 106, 107, 108, 109, 19, 20, 21, 22, 188, 189, 61, 62, 66, 111, 131, 134, 135, 137, 29, 47 };
        Keys z = fresh();
        String why = "";
        for (int i = 0; i < 20000 && why.isEmpty(); i++) {
            int fn = rnd.nextInt(Keys.BUTTONS + Keys.HOT.length); if (fn >= Keys.BUTTONS) fn += Keys.HOT0 - Keys.BUTTONS;
            int code = pool[rnd.nextInt(pool.length)];
            int had = z.of(code); boolean gives = false;
            for (int k : z.keys(fn)) gives |= k != code && Keys.pad(k) == Keys.pad(code);
            int hadKeys = had < 0 ? 0 : z.keys(had).size();
            z.bind(fn, code);
            if (z.of(code) != fn) why = "step " + i + ": the key didn't take";
            int same = 0; for (int k : z.keys(fn)) if (Keys.pad(k) == Keys.pad(code)) same++;
            if (same != 1) why = "step " + i + ": " + same + " keys of one kind on a job";
            if (had >= 0 && had != fn && gives && z.keys(had).size() != hadKeys) why = "step " + i + ": the job it was taken from lost its key";
            HashSet<Integer> seen = new HashSet<Integer>();
            for (int j = 0; j < Keys.BUTTONS; j++) for (int k : z.keys(j)) if (!seen.add(k)) why = "step " + i + ": a key with two jobs";
            for (int j = 0; j < Keys.HOT.length; j++) for (int k : z.keys(hot(j))) if (!seen.add(k)) why = "step " + i + ": a key with two jobs";
            Keys back = Keys.load(z.saveButtons(), z.saveHot(), Keys.HOT.length);
            if (!back.saveButtons().equals(z.saveButtons()) || !back.saveHot().equals(z.saveHot())) why = "step " + i + ": the prefs read back differently";
        }
        check(why.isEmpty(), "20000 random rebinds: one job a key, one key of each kind a job, a swap whenever there's a key to give, and the prefs read back " + why);

        // ---- the triggers
        Triggers t = new Triggers();
        check(t.axis(0, 0.5f) == 0 && t.axis(0, 0.61f) == 1 && t.axis(0, 0.9f) == 0 && t.axis(0, 0.4f) == 0 && t.axis(0, 0.29f) == -1 && t.axis(0, 0f) == 0,
              "an axis: down once past 60%, up once under 30%, nothing between");
        check(t.key(0, true) && t.axis(0, 1f) == 0 && !t.key(0, false) && t.axis(0, 0f) == -1, "key first, then the axis: one press, let go when the axis is");
        t = new Triggers();
        check(t.axis(1, 1f) == 1 && !t.key(1, true) && t.axis(1, 0f) == 0 && t.key(1, false), "the axis first, then the key: one press, let go with the key");
        t = new Triggers();
        check(t.key(1, true) && t.key(1, false) && t.axis(0, 1f) == 1 && t.key(1, true), "a pad that only sends keys passes them, and the two triggers don't mix");
        // however the two reports interleave: presses and releases take turns, and it ends let go
        why = "";
        for (int run = 0; run < 20000 && why.isEmpty(); run++) {
            Triggers q = new Triggers();
            boolean down = false, k = false; float v = 0; int presses = 0;
            for (int i = 0; i < 40 && why.isEmpty(); i++) {
                int ev;
                if (rnd.nextBoolean()) { k = !k; ev = q.key(0, k) ? (k ? 1 : -1) : 0; }
                else { v = rnd.nextFloat(); ev = q.axis(0, v); }
                if (ev == 1) { if (down) why = "run " + run + ": pressed twice"; down = true; presses++; }
                if (ev == -1) { if (!down) why = "run " + run + ": let go twice"; down = false; }
            }
            if (k) { if (q.key(0, false)) down = false; }
            if (q.axis(0, 0f) == -1) down = false;
            if (down) why = "run " + run + ": still pressed with both let go";
        }
        check(why.isEmpty(), "20000 random pulls, key and axis mixed: never pressed or let go twice in a row, never left pressed " + why);

        System.out.println(fail == 0 ? "ALL PASS (" + pass + " checks)" : fail + " of " + (pass + fail) + " FAILED");
        System.exit(fail == 0 ? 0 : 1);
    }
}
