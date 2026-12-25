package com.jack.koudelka;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Which key does what (0.14, Dual Playbook 05 "Remapping: CONTROLLER BUTTONS"): each controller button or keyboard key has one job,
 * a PlayStation button or one of the app's own hotkeys. Until 0.13 this was two tables in MainActivity, and a button given to a
 * hotkey simply left its PlayStation button with nothing.
 *
 * Plain Java, keycodes as numbers (Android's KeyEvent values), so tests/keys/KeysTest.java runs it on a desktop JVM.
 *
 * Kept in the same two prefs as before, so 0.13 still reads them: "keyBinds" {"keycode": the core's button number} and "hotkeys"
 * {"keycode": hotkey index}. Both numberings are an API: a later hotkey goes at the end of HOT. "hotKnown" says how many hotkeys
 * the version that saved them had, so one added since gets its default key and one the player cleared stays cleared.
 */
final class Keys {
    /** The app's own functions. 4 to 6 came in 0.14. Rewind is held; the rest act once a press. */
    static final String[] HOT = { "Quick save", "Quick load", "Fast forward", "Link panel", "Pause menu", "Swap screens", "Rewind" };
    static final int SAVE = 0, LOAD = 1, FAST = 2, PANEL = 3, PAUSE = 4, SWAP = 5, REWIND = 6;
    /** Every pad button is the PlayStation's, so the hotkeys' defaults are a keyboard's (F5, F7, Tab, F4, Esc); a pad has the L3 combos. */
    static final int[][] HOT_DEFAULTS = { { 135, SAVE }, { 137, LOAD }, { 61, FAST }, { 134, PANEL }, { 111, PAUSE } };
    /** Android's pad keys to the core's button numbers (Native.CROSS and the rest): A is Cross, B Circle, X Square, Y Triangle. */
    static final int[][] PAD_DEFAULTS = { { 96, 0 }, { 97, 8 }, { 99, 1 }, { 100, 9 }, { 102, 10 }, { 103, 11 }, { 104, 12 }, { 105, 13 },
            { 106, 14 }, { 107, 15 }, { 108, 3 }, { 109, 2 }, { 19, 4 }, { 20, 5 }, { 21, 6 }, { 22, 7 } };
    /** A function's number here: a button's own (0 to 15), or HOT0 + a hotkey's index. */
    static final int BUTTONS = 16, HOT0 = 100;

    private final TreeMap<Integer, Integer> map = new TreeMap<Integer, Integer>();   // keycode -> function

    /** Keys no function can have: Back and the pad's home button open the menu, and the rest are the device's own. */
    static boolean reserved(int code) {
        return code == 4 || code == 110 || code == 3 || code == 24 || code == 25 || code == 26 || code == 164 || code == 187 || code <= 0;
    }
    /** A controller's key; else a keyboard's. The two are kept apart: a function can have one of each. */
    static boolean pad(int code) { return code >= 96 && code <= 110 || code >= 188 && code <= 203 || code >= 19 && code <= 23; }

    /** What this key does: a function's number, or -1. */
    int of(int code) { Integer f = map.get(code); return f == null ? -1 : f; }
    /** The PlayStation button this key presses, or -1. */
    int button(int code) { int f = of(code); return f < HOT0 ? f : -1; }
    /** The hotkey this key is, or -1. */
    int hot(int code) { int f = of(code); return f >= HOT0 ? f - HOT0 : -1; }

    /** The keys a function has, the controller's first. */
    List<Integer> keys(int f) {
        List<Integer> out = new ArrayList<Integer>();
        for (int k = 0; k < 2; k++)
            for (Map.Entry<Integer, Integer> e : map.entrySet()) if (e.getValue() == f && pad(e.getKey()) == (k == 0)) out.add(e.getKey());
        return out;
    }

    /**
     * Gives function f the key. Its own old key of the same kind (a controller's or a keyboard's) goes to whatever had this one, so
     * nothing is lost; with no such key to give, the other function is left without one (the page shows NONE).
     */
    boolean bind(int f, int code) {
        if (reserved(code) || !valid(f)) return false;
        int had = of(code), old = -1;
        for (int k : keys(f)) if (k != code && pad(k) == pad(code)) { if (old < 0) old = k; map.remove(k); }
        map.put(code, f);
        if (had >= 0 && had != f && old >= 0) map.put(old, had);
        return true;
    }

    /** A table of its own to change, while another thread reads this one. */
    Keys copy() { Keys k = new Keys(); k.map.putAll(map); return k; }

    /** Takes every key off a function. */
    void clear(int f) { for (int k : keys(f)) map.remove(k); }

    private static boolean valid(int f) { return f >= 0 && f < BUTTONS || f >= HOT0 && f < HOT0 + HOT.length; }

    void defaults() {
        map.clear();
        for (int[] d : PAD_DEFAULTS) map.put(d[0], d[1]);
        for (int[] d : HOT_DEFAULTS) map.put(d[0], HOT0 + d[1]);
    }

    private static final Pattern PAIR = Pattern.compile("\"(\\d+)\"\\s*:\\s*(\\d+)");
    private static final Pattern WHOLE = Pattern.compile("\\s*\\{\\s*(\"\\d+\"\\s*:\\s*\\d+\\s*(,\\s*\"\\d+\"\\s*:\\s*\\d+\\s*)*)?\\}\\s*");

    /**
     * From the prefs. Nothing saved, or anything unreadable, gives the defaults; a number past this version's (saved by a later one)
     * is dropped, not the whole table; a key both prefs name is the hotkey's, as it was when 0.13 saved them.
     */
    static Keys load(String binds, String hot, int hotKnown) {
        Keys k = new Keys();
        boolean okB = binds != null && !binds.isEmpty() && WHOLE.matcher(binds).matches();
        boolean okH = hot != null && !hot.isEmpty() && WHOLE.matcher(hot).matches();
        if (okB) { for (int[] p : pairs(binds)) if (p[1] < BUTTONS && !reserved(p[0])) k.map.put(p[0], p[1]); }
        else for (int[] d : PAD_DEFAULTS) k.map.put(d[0], d[1]);
        if (okH) for (int[] p : pairs(hot)) if (p[1] < HOT.length && !reserved(p[0])) k.map.put(p[0], HOT0 + p[1]);
        for (int[] d : HOT_DEFAULTS)
            if ((!okH || d[1] >= hotKnown) && k.keys(HOT0 + d[1]).isEmpty() && !k.map.containsKey(d[0])) k.map.put(d[0], HOT0 + d[1]);
        return k;
    }

    private static List<int[]> pairs(String s) {
        List<int[]> out = new ArrayList<int[]>();
        Matcher m = PAIR.matcher(s);
        while (m.find()) try { out.add(new int[] { Integer.parseInt(m.group(1)), Integer.parseInt(m.group(2)) }); } catch (NumberFormatException ignored) {}
        return out;
    }

    String saveButtons() { return save(0, BUTTONS); }
    String saveHot() { return save(HOT0, HOT0 + HOT.length); }
    private String save(int from, int to) {
        StringBuilder s = new StringBuilder("{");
        for (Map.Entry<Integer, Integer> e : map.entrySet())
            if (e.getValue() >= from && e.getValue() < to) s.append(s.length() > 1 ? "," : "").append('"').append(e.getKey()).append("\":").append(e.getValue() - from);
        return s.append('}').toString();
    }
}
