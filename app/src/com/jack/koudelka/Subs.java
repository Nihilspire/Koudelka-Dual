package com.jack.koudelka;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.Charset;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.List;

/**
 * Subtitles for the movies and the voiced story scenes (0.26; GAMEPLAY > SUBTITLES). The discs have no written words for them. Since 0.27 the app has files of its
 * own, assets/subtitles, named after the discs' own: SC01.srt to SC20.srt for the story's movies (none where nobody speaks), SC01_0.srt to SC21_0.srt for the
 * story scenes. They are fan-made and say so: in the opening, whose SC00.srt is that line alone, on the SUBTITLES row, under LICENCES and in ABOUT.txt beside them.
 * A file of the same name in the Koudelka folder's subtitles comes before the app's, film by film.
 *
 * Which one is on and how far it is, is read from the game's memory (RAM-MAP, "Game modes"), so the lines follow a pause, REWIND, fast forward and a loaded state
 * by themselves. A film's file is read when the film starts: one put in or changed meanwhile counts from the next film on. No Android in here (tests/subs).
 */
final class Subs {
    /** The game's memory: n bytes from a, or null. */
    interface Ram { byte[] read(int a, int n); }
    /** The app's own files: one by its name, open. Throws where there is none. */
    interface Own { InputStream open(String name) throws IOException; }

    static final String FOLDER = "subtitles";
    /** A film: 0 to 20 are the movies SC00 to SC20, SCENE + 1 to SCENE + 21 the story scenes SC01_0 to SC21_0. */
    static final int NONE = -1, MOVIES = 20, SCENE = 100, SCENES = 21;
    /** Both clocks count pictures from 1 on, so many a second. */
    static final double PICTURES = 15;
    /** A clock that goes this far between two looks didn't run there: another film's number was still in it, or a state was loaded. */
    static final int JUMP = 30;
    /** More of a file than this is no subtitles. */
    static final int MOST = 1 << 20;

    private static final int GAME = 0x800AF470, NUMBER = 0x334, SCENE_AT = 0x368, LOAD = 0x398;
    private static final int MOVIE_WORD = 0x800AC734, MOVIE_ON = 0x00F001E0, MOVIE_CLOCK = 0x800B6AE4, SCENE_CLOCK = 0x800B1A48;

    /** The film the game says is on. The opening plays in the title's scene, and only the movie word tells it from the title. */
    static int film(int scene, int number, int load, boolean movie) {
        if (load != 2) return NONE;
        if (scene == 0) return movie ? 0 : NONE;
        if (scene == 3) return movie && number >= 2 && number <= MOVIES + 1 ? number - 1 : NONE;
        if (scene == 4) return number >= 1 && number <= SCENES ? SCENE + number : NONE;       // 22 is the credits
        return NONE;
    }

    /** Its file's name. */
    static String name(int film) {
        int n = film >= SCENE ? film - SCENE : film;
        return "SC" + (n < 10 ? "0" : "") + n + (film >= SCENE ? "_0" : "") + ".srt";
    }

    /** The file of a film, whatever the case of its name, or null. */
    static File file(File dir, int film) {
        File f = new File(dir, name(film));
        if (f.isFile()) return f;
        String[] l = dir.list();
        if (l != null) for (String s : l) if (s.equalsIgnoreCase(name(film))) return new File(dir, s);
        return null;
    }

    /** How many films have a file there. */
    static int count(File dir) {
        String[] l = dir == null ? null : dir.list();
        if (l == null) return 0;
        java.util.HashSet<String> there = new java.util.HashSet<String>();
        for (String s : l) there.add(s.toUpperCase(java.util.Locale.US));
        int n = 0;
        for (int i = 0; i <= MOVIES; i++) if (there.contains(name(i).toUpperCase(java.util.Locale.US))) n++;
        for (int i = 1; i <= SCENES; i++) if (there.contains(name(SCENE + i).toUpperCase(java.util.Locale.US))) n++;
        return n;
    }

    // ---- a file
    static final class Line {
        final double from, to;
        final String text;
        Line(double from, double to, String text) { this.from = from; this.to = to; this.text = text; }
    }

    static List<Line> read(File f) throws IOException {
        if (f.length() > MOST) throw new IOException("too large for subtitles");
        return read(new FileInputStream(f));
    }
    /** All of it, and closes it. */
    static List<Line> read(InputStream in) throws IOException {
        try {
            ByteArrayOutputStream o = new ByteArrayOutputStream();
            byte[] b = new byte[16384];
            for (int n; (n = in.read(b)) > 0; ) o.write(b, 0, n);
            return parse(o.toByteArray());
        } finally { in.close(); }
    }

    /** An .srt: a number (or none), the times, the words up to an empty line. What isn't that is passed over, never an error. */
    static List<Line> parse(byte[] b) {
        String[] row = text(b).split("\r\n|\r|\n", -1);
        List<Line> out = new ArrayList<Line>();
        for (int i = 0; i < row.length; i++) {
            double[] t = times(row[i]);
            if (t == null) continue;
            StringBuilder s = new StringBuilder();
            int k = i + 1;
            for (; k < row.length && !row[k].trim().isEmpty() && times(row[k]) == null; k++) {
                if (k + 1 < row.length && times(row[k + 1]) != null && number(row[k])) break;      // the next one's number, its empty line forgotten
                String w = plain(row[k]);
                if (!w.isEmpty()) s.append(s.length() > 0 ? "\n" : "").append(w);
            }
            i = k - 1;
            if (s.length() > 0 && t[1] > t[0]) out.add(new Line(t[0], t[1], s.toString()));
        }
        Collections.sort(out, new Comparator<Line>() { public int compare(Line a, Line c) { return Double.compare(a.from, c.from); } });
        return out;
    }

    /** UTF-8, or what Windows wrote before it. */
    private static String text(byte[] b) {
        try {
            String s = Charset.forName("UTF-8").newDecoder().decode(ByteBuffer.wrap(b)).toString();
            return s.startsWith("\uFEFF") ? s.substring(1) : s;
        } catch (CharacterCodingException e) {
            return new String(b, Charset.forName(Charset.isSupported("windows-1252") ? "windows-1252" : "ISO-8859-1"));
        }
    }

    private static boolean number(String s) {
        s = s.trim();
        if (s.isEmpty() || s.length() > 6) return false;
        for (int i = 0; i < s.length(); i++) if (s.charAt(i) < '0' || s.charAt(i) > '9') return false;
        return true;
    }

    /** Words without the marks some programs put in: {@literal <i>}, {\an8}. */
    private static String plain(String s) { return s.replaceAll("</?[A-Za-z][^<>]*>", "").replaceAll("\\{\\\\[^{}]*\\}", "").replace('\u00A0', ' ').trim(); }

    /** "00:01:02,500 --> 00:01:04,000" in seconds, or null. */
    private static double[] times(String s) {
        int i = s.indexOf("-->");
        if (i < 0) return null;
        String e = s.substring(i + 3).trim();
        int gap = e.indexOf(' ');
        double a = time(s.substring(0, i).trim()), b = time(gap < 0 ? e : e.substring(0, gap));     // a place on the screen can follow the times
        return a < 0 || b < 0 ? null : new double[] { a, b };
    }
    private static double time(String s) {
        String[] p = s.split(":");
        if (p.length < 2 || p.length > 3) return -1;
        double t = 0;
        try { for (String q : p) { double v = Double.parseDouble(q.trim().replace(',', '.')); if (!(v >= 0 && v < 100000)) return -1; t = t * 60 + v; } }
        catch (NumberFormatException e) { return -1; }
        return t;
    }

    /** The words on at that second: of two lines at once the later one. Null: none. */
    static String at(List<Line> l, double sec) {
        String s = null;
        for (Line k : l) { if (k.from > sec) break; if (sec < k.to) s = k.text; }
        return s;
    }

    // ---- rows
    /** How wide some words are. */
    interface Ruler { float wide(String s); }

    /** The words in rows no wider than `most` (a longer word has a row of its own). Rows the file made stay apart; one that doesn't fit takes as few as it can,
     *  made as even as they get. */
    static List<String> rows(String s, float most, Ruler r) {
        List<String> out = new ArrayList<String>();
        for (String k : s.split("\n")) {
            List<String> l = fill(k, most, r);
            if (l.size() > 1) {
                float lo = 0, hi = most;                       // the narrowest width that takes no more rows
                for (int i = 0; i < 12; i++) {
                    float mid = (lo + hi) / 2;
                    List<String> t = fill(k, mid, r);
                    if (t.size() == l.size()) { hi = mid; l = t; } else lo = mid;
                }
            }
            out.addAll(l);
        }
        return out;
    }
    private static List<String> fill(String s, float most, Ruler r) {
        List<String> out = new ArrayList<String>();
        String row = "";
        for (String w : s.trim().split("\\s+")) {
            String t = row.isEmpty() ? w : row + " " + w;
            if (row.isEmpty() || r.wide(t) <= most) { row = t; continue; }
            out.add(row);
            row = w;
        }
        if (!row.isEmpty()) out.add(row);
        return out;
    }

    // ---- what's on now
    private final Ram ram;
    private final Own own;
    /** the film on now, its clock at the last look, and whether that clock has been seen to run since the film began */
    private int film = NONE, clock;
    private boolean runs;
    private List<Line> lines = Collections.emptyList();
    /** Why the player's file for the last film doesn't count, once; null otherwise. */
    String trouble;

    Subs(Ram ram, Own own) { this.ram = ram; this.own = own; }

    int film() { return film; }

    /** Nothing is on any more (the game closed, the lines switched off). */
    void none() { film = NONE; runs = false; lines = Collections.emptyList(); }

    /**
     * The words for now, or null. Before a film starts, its clock still has the number at which the last one ended, for up to some seconds: so nothing is said
     * until it has been seen to run.
     */
    String look(File dir) {
        int f = NONE, c = 0;
        int a = word(ram.read(GAME, 4), 0);
        if (a >>> 21 == 0x400) {
            byte[] b = ram.read(a + NUMBER, LOAD + 4 - NUMBER);
            if (b != null && b.length == LOAD + 4 - NUMBER) f = film(word(b, SCENE_AT - NUMBER), word(b, 0), word(b, LOAD - NUMBER), word(ram.read(MOVIE_WORD, 4), 0) == MOVIE_ON);
        }
        if (f == NONE) { none(); return null; }
        byte[] k = ram.read(f >= SCENE ? SCENE_CLOCK : MOVIE_CLOCK, 2);
        if (k != null && k.length == 2) c = (k[0] & 0xff) | (k[1] & 0xff) << 8;
        if (f != film) { film = f; clock = c; runs = false; open(dir); return null; }
        if (Math.abs(c - clock) > JUMP) runs = false;
        else if (c != clock) runs = true;
        clock = c;
        return runs ? at(lines, (c - 1) / PICTURES) : null;
    }

    /** The film's lines: out of the player's file, or the app's own where there is none or nothing in it can be read. */
    private void open(File dir) {
        lines = Collections.emptyList();
        File f = file(dir, film);
        if (f != null) {
            try { lines = read(f); if (lines.isEmpty()) trouble = f.getName() + ": no lines in it"; }
            catch (IOException e) { trouble = f.getName() + ": " + e.getClass().getSimpleName(); }
        }
        if (lines.isEmpty()) try { lines = read(own.open(name(film))); } catch (IOException none) { /* nobody speaks in this film */ }
    }

    private static int word(byte[] b, int at) {
        return b == null || b.length < at + 4 ? 0 : (b[at] & 0xff) | (b[at + 1] & 0xff) << 8 | (b[at + 2] & 0xff) << 16 | (b[at + 3] & 0xff) << 24;
    }
}
