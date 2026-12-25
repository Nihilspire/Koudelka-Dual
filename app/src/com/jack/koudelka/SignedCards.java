package com.jack.koudelka;

import java.io.File;
import java.util.Arrays;
import java.util.Collections;

/**
 * The end cards the player has signed (0.14, Dual Playbook 05 "Tap to sign"): one small JSON file each in the app's own files, named by the
 * time it was signed. Link's page makes them and hands each one over at SAVE; the menu's SIGNED CARDS shows them. The page's own storage
 * goes with a reload of its data or a new page, a file doesn't. Signing again keeps the card's time, so it replaces that card.
 *
 * The files' insides are the page's business: this only checks that one looks like an object and isn't huge. No Android in here, so
 * tests/cards runs it on the PC.
 */
final class SignedCards {
    static final int KEEP = 20, MAX = 400000;
    private final File dir;

    SignedCards(File dir) { this.dir = dir; }

    private File file(long ts) { return new File(dir, ts + ".json"); }

    /** Adds the card, or replaces the one with the same time. Whole or not at all; past KEEP the oldest goes. */
    synchronized boolean save(long ts, String json) {
        if (ts <= 0 || json == null) return false;
        String j = json.trim();
        if (j.length() < 2 || j.length() > MAX || j.charAt(0) != '{' || j.charAt(j.length() - 1) != '}') return false;
        dir.mkdirs();
        try { CardFile.writeCard(file(ts), j.getBytes("UTF-8")); } catch (Exception e) { return false; }
        Long[] t = times();
        for (int i = KEEP; i < t.length; i++) file(t[i]).delete();
        return true;
    }

    /** The cards' times, newest first. */
    private Long[] times() {
        String[] names = dir.list();
        if (names == null) return new Long[0];
        Long[] out = new Long[names.length];
        int n = 0;
        for (String s : names) if (s.matches("\\d{1,18}\\.json")) out[n++] = Long.parseLong(s.substring(0, s.length() - 5));
        out = Arrays.copyOf(out, n);
        Arrays.sort(out, Collections.<Long>reverseOrder());
        return out;
    }

    synchronized int count() { return times().length; }

    /** A JSON array of the cards, newest first; one that can't be read is left out. */
    synchronized String list() {
        StringBuilder s = new StringBuilder("[");
        for (long t : times()) {
            try {
                String j = new String(CardFile.readAll(file(t), 4 * MAX), "UTF-8").trim();
                if (j.startsWith("{") && j.endsWith("}")) s.append(s.length() > 1 ? "," : "").append(j);
            } catch (Exception ignored) {}
        }
        return s.append(']').toString();
    }

    synchronized boolean delete(long ts) { return file(ts).delete(); }
}
