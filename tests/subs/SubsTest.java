package com.jack.koudelka;

import java.io.File;
import java.io.FileOutputStream;
import java.util.Arrays;
import java.util.List;

/** Subs.java alone: which film is on, its file, and which words when. The words here are made up; none are the game's. */
public final class SubsTest {
    private static int pass, fail;
    private static void t(String what, boolean ok, Object... got) {
        if (ok) { pass++; System.out.println("PASS " + what); } else { fail++; System.out.println("FAIL " + what + "  " + Arrays.deepToString(got)); }
    }
    private static String told(List<Subs.Line> l) { StringBuilder s = new StringBuilder(); for (Subs.Line k : l) s.append(k.from).append('-').append(k.to).append('=').append(k.text.replace("\n", "|")).append(';'); return s.toString(); }
    private static String parsed(String s) throws Exception { return told(Subs.parse(s.getBytes("UTF-8"))); }
    private static void put(File f, String s) throws Exception { FileOutputStream o = new FileOutputStream(f); o.write(s.getBytes("UTF-8")); o.close(); }

    /** the words of the game's memory that Subs reads, as the driver saw them (RAM-MAP) */
    private static final class Game implements Subs.Ram {
        int a = 0x800BE258, scene, number, load = 2, movieClock, sceneClock, reads;
        boolean movie, gone;
        private byte[] w(int v, int n) { byte[] b = new byte[n]; for (int i = 0; i < n && i < 4; i++) b[i] = (byte) (v >>> 8 * i); return b; }
        public byte[] read(int at, int n) {
            reads++;
            if (gone) return null;
            if (at == 0x800AF470) return w(a, n);
            if (at == a + 0x334 && n == 0x68) { byte[] b = new byte[n]; System.arraycopy(w(number, 4), 0, b, 0, 4); System.arraycopy(w(scene, 4), 0, b, 0x34, 4); System.arraycopy(w(load, 4), 0, b, 0x64, 4); return b; }
            if (at == 0x800AC734) return w(movie ? 0x00F001E0 : 0x00F00140, n);
            if (at == 0x800B6AE4) return w(movieClock, n);
            if (at == 0x800B1A48) return w(sceneClock, n);
            throw new IllegalStateException("reads " + Integer.toHexString(at) + ", " + n);
        }
        Game at(int scene, int number, int load, boolean movie) { this.scene = scene; this.number = number; this.load = load; this.movie = movie; return this; }
    }

    /** the app's own files: made-up ones here, handed over a few bytes at a time, as an APK's packed ones can be */
    private static final class Mine implements Subs.Own {
        final java.util.Map<String, byte[]> has = new java.util.HashMap<String, byte[]>();
        int opened, closed;
        boolean breaks;
        Mine put(String name, String words) throws Exception { has.put(name, ("1\n00:00:00,000 --> 00:00:09,000\n" + words + "\n").getBytes("UTF-8")); return this; }
        public java.io.InputStream open(String name) throws java.io.IOException {
            byte[] b = has.get(name);
            if (b == null) throw new java.io.FileNotFoundException(name);
            opened++;
            return new java.io.FilterInputStream(new java.io.ByteArrayInputStream(b)) {
                @Override public int read(byte[] o, int at, int n) throws java.io.IOException { if (breaks) throw new java.io.IOException("broken"); return super.read(o, at, Math.min(n, 7)); }
                @Override public void close() throws java.io.IOException { closed++; super.close(); }
            };
        }
    }

    public static void main(String[] x) throws Exception {
        // ---- which film
        t("the opening plays in the title's scene", Subs.film(0, 0, 2, true) == 0 && Subs.film(0, 17, 2, true) == 0);
        t("the title itself is none", Subs.film(0, 0, 2, false) == Subs.NONE);
        boolean ok = true; for (int n = 1; n <= 20; n++) ok &= Subs.film(3, n + 1, 2, true) == n;
        t("a movie's number in memory is one more than its file's", ok);
        t("no movie before its picture is there, or while it loads", Subs.film(3, 5, 2, false) == Subs.NONE && Subs.film(3, 5, 1, true) == Subs.NONE && Subs.film(3, 5, 0, true) == Subs.NONE && Subs.film(4, 5, 0, false) == Subs.NONE);
        t("no movie outside 1 to 20", Subs.film(3, 1, 2, true) == Subs.NONE && Subs.film(3, 0, 2, true) == Subs.NONE && Subs.film(3, 22, 2, true) == Subs.NONE);
        ok = true; for (int n = 1; n <= 21; n++) ok &= Subs.film(4, n, 2, false) == 100 + n;
        t("a story scene's number is its file's", ok); t("the credits are none, nor is a scene that loads", Subs.film(4, 22, 2, false) == Subs.NONE && Subs.film(4, 0, 2, false) == Subs.NONE && Subs.film(4, 5, 1, false) == Subs.NONE);
        ok = true; for (int s : new int[] { -1, 1, 2, 5, 6 }) ok &= Subs.film(s, 5, 2, true) == Subs.NONE;
        t("rooms, fights and the end are none, whatever number is left there", ok);
        t("the files' names", Subs.name(0).equals("SC00.srt") && Subs.name(9).equals("SC09.srt") && Subs.name(10).equals("SC10.srt") && Subs.name(109).equals("SC09_0.srt") && Subs.name(110).equals("SC10_0.srt") && Subs.name(20).equals("SC20.srt") && Subs.name(101).equals("SC01_0.srt") && Subs.name(121).equals("SC21_0.srt"), Subs.name(0), Subs.name(101));

        // ---- a file
        String two = "1\n00:00:01,000 --> 00:00:02,500\nOne.\n\n2\n00:01:03,250 --> 01:00:04,000\nTwo,\nin rows.\n";
        String want = "1.0-2.5=One.;63.25-3604.0=Two,|in rows.;";
        t("an .srt as it should be", parsed(two).equals(want), parsed(two));
        t("with Windows' line ends, with a Mac's", parsed(two.replace("\n", "\r\n")).equals(want) && parsed(two.replace("\n", "\r")).equals(want), parsed(two.replace("\n", "\r\n")));
        t("with the mark of UTF-8 in front", parsed("\uFEFF" + two).equals(want), parsed("\uFEFF" + two));
        t("  and no number after it", parsed("\uFEFF00:00:01,000 --> 00:00:02,500\nOne.\n").equals("1.0-2.5=One.;"), parsed("\uFEFF00:00:01,000 --> 00:00:02,500\nOne.\n"));
        t("no numbers and no empty lines: words before the next times are still words", parsed("00:00:01,000 --> 00:00:02,500\nOne.\n00:00:03,000 --> 00:00:04,000\nTwo.\n").equals("1.0-2.5=One.;3.0-4.0=Two.;"), parsed("00:00:01,000 --> 00:00:02,500\nOne.\n00:00:03,000 --> 00:00:04,000\nTwo.\n"));
        t("a space that holds words together is a space like any other", parsed("1\n00:00:01,000 --> 00:00:02,500\nOne\u00A0two.\n").equals("1.0-2.5=One two.;"));
        t("without numbers", parsed("00:00:01,000 --> 00:00:02,500\nOne.\n\n00:01:03,250 --> 01:00:04,000\nTwo,\nin rows.").equals(want));
        t("with the empty lines forgotten", parsed("1\n00:00:01,000 --> 00:00:02,500\nOne.\n2\n00:01:03,250 --> 01:00:04,000\nTwo,\nin rows.\n").equals(want), parsed("1\n00:00:01,000 --> 00:00:02,500\nOne.\n2\n00:01:03,250 --> 01:00:04,000\nTwo,\nin rows.\n"));
        t("with points for commas, no hours, spaces and a place behind the times", parsed("1\n 00:01.0  -->  0:2.5 X1:40 X2:600 Y1:20 Y2:50\n One. \n\n2\n1:03.25-->1:00:04\nTwo,\n in rows.").equals(want), parsed("1\n 00:01.0  -->  0:2.5 X1:40\n One. \n\n2\n1:03.25-->1:00:04\nTwo,\n in rows."));
        t("marks some programs put in are taken out", parsed("1\n00:00:01,000 --> 00:00:02,500\n{\\an8}<i>One.</i><font color=\"#ffffff\"></font>\n").equals("1.0-2.5=One.;"), parsed("1\n00:00:01,000 --> 00:00:02,500\n{\\an8}<i>One.</i>\n"));
        t("signs that aren't marks stay", parsed("1\n00:00:01,000 --> 00:00:02,500\n3 < 4 > 2 {so}\n").equals("1.0-2.5=3 < 4 > 2 {so};"), parsed("1\n00:00:01,000 --> 00:00:02,500\n3 < 4 > 2 {so}\n"));
        t("a number can be all that's said", parsed("1\n00:00:01,000 --> 00:00:02,000\n1234\n\n2\n00:00:03,000 --> 00:00:04,000\n5\n").equals("1.0-2.0=1234;3.0-4.0=5;"), parsed("1\n00:00:01,000 --> 00:00:02,000\n1234\n\n2\n00:00:03,000 --> 00:00:04,000\n5\n"));
        t("in the order of the times", parsed("2\n00:00:05,000 --> 00:00:06,000\nB\n\n1\n00:00:01,000 --> 00:00:02,000\nA\n").equals("1.0-2.0=A;5.0-6.0=B;"));
        t("nothing said, or over before it begins: passed over", parsed("1\n00:00:01,000 --> 00:00:02,000\n\n2\n00:00:05,000 --> 00:00:04,000\nB\n\n3\n00:00:05,000 --> 00:00:05,000\nC\n\n4\n00:00:07,000 --> 00:00:08,000\nD").equals("7.0-8.0=D;"));
        t("what is no .srt at all", parsed("").isEmpty() && parsed("\n\n\n").isEmpty() && parsed("-->\n--> -->\n1:2:3:4 --> 5\na:b --> c:d\nwords\n-1:00 --> 0:05\nx").isEmpty() && parsed("NaN:1 --> 0:5\nx\n\n0:1 --> Infinity:0\ny").isEmpty(), parsed("-->\n--> -->\n1:2:3:4 --> 5\na:b --> c:d\nwords\n-1:00 --> 0:05\nx"));
        byte[] noise = new byte[200000]; new java.util.Random(7).nextBytes(noise); t("nor noise", Subs.parse(noise).isEmpty());
        t("letters beyond ASCII, in UTF-8 and as Windows wrote them", told(Subs.parse("1\n00:00:01,000 --> 00:00:02,000\nÉté \u2026\n".getBytes("UTF-8"))).equals("1.0-2.0=\u00C9t\u00E9 \u2026;") && told(Subs.parse("1\n00:00:01,000 --> 00:00:02,000\nÉté \u2026\n".getBytes("windows-1252"))).equals("1.0-2.0=\u00C9t\u00E9 \u2026;"));

        // ---- when
        List<Subs.Line> l = Subs.parse("1\n00:00:01,000 --> 00:00:02,000\nA\n\n2\n00:00:02,000 --> 00:00:04,000\nB\n\n3\n00:00:03,000 --> 00:00:03,500\nC\n".getBytes("UTF-8"));
        t("from its first moment to just before its last", Subs.at(l, 0.99) == null && Subs.at(l, 1).equals("A") && Subs.at(l, 1.99).equals("A") && Subs.at(l, 2).equals("B") && Subs.at(l, 4) == null && Subs.at(l, 99) == null);
        t("of two at once the later one, then the first again", Subs.at(l, 3.2).equals("C") && Subs.at(l, 3.6).equals("B"));

        // ---- rows
        Subs.Ruler one = new Subs.Ruler() { public float wide(String s) { return s.length(); } };
        t("words that fit are one row", Subs.rows("aaa bbb", 7, one).equals(Arrays.asList("aaa bbb")));
        t("too long: two rows, as even as they get", Subs.rows("aaaa bbbb cccc dddd", 18, one).equals(Arrays.asList("aaaa bbbb", "cccc dddd")), Subs.rows("aaaa bbbb cccc dddd", 18, one));
        t("the file's own rows stay apart", Subs.rows("- aa\n- bb", 40, one).equals(Arrays.asList("- aa", "- bb"))); t("and each is cut by itself", Subs.rows("- aaaa bbbb cccc\n- dd", 12, one).equals(Arrays.asList("- aaaa", "bbbb cccc", "- dd")) || Subs.rows("- aaaa bbbb cccc\n- dd", 12, one).equals(Arrays.asList("- aaaa bbbb", "cccc", "- dd")), Subs.rows("- aaaa bbbb cccc\n- dd", 12, one));
        t("a word wider than the picture has a row of its own", Subs.rows("a bbbbbbbbbbbb c", 5, one).equals(Arrays.asList("a", "bbbbbbbbbbbb", "c")), Subs.rows("a bbbbbbbbbbbb c", 5, one));
        java.util.Random r = new java.util.Random(3); ok = true; String bad = "";
        for (int i = 0; i < 3000; i++) {
            StringBuilder s = new StringBuilder(); for (int k = 1 + r.nextInt(25); k > 0; k--) { for (int q = 1 + r.nextInt(9); q > 0; q--) s.append((char) ('a' + r.nextInt(26))); s.append(' '); }
            float most = 9 + r.nextInt(40); List<String> g = Subs.rows(s.toString(), most, one); StringBuilder j = new StringBuilder(); int least = (int) Math.ceil((s.toString().trim().length() + 1) / (double) (most + 1));   // a break takes the space there
            for (String q : g) { j.append(q).append(' '); if (q.length() > most) { ok = false; bad = "too wide: " + q; } } if (!j.toString().trim().equals(s.toString().trim())) { ok = false; bad = s + " -> " + g; } if (g.size() < least) { ok = false; bad = "fewer than can be"; }
        }
        t("3,000 lines at random: no word lost, none out of order, no row too wide", ok, bad);

        // ---- the files in the folder
        File d = java.nio.file.Files.createTempDirectory("subs").toFile(); t("no folder, and an empty one: no films", Subs.count(null) == 0 && Subs.count(new File(d, "no")) == 0 && Subs.count(d) == 0);
        put(new File(d, "SC19.srt"), "1\n00:00:00,000 --> 00:00:01,000\nA\n\n2\n00:00:01,000 --> 00:00:03,000\nB\n\n3\n00:02:13,000 --> 00:02:14,000\nLate\n"); put(new File(d, "sc20_0.SRT"), "1\n00:00:00,200 --> 00:00:20,000\nS\n"); put(new File(d, "SC00.srt"), "x"); put(new File(d, "SC21_0.srt"), "x"); put(new File(d, "SC22.srt"), "x"); put(new File(d, "SC22_0.srt"), "x"); put(new File(d, "SC00_0.srt"), "x"); put(new File(d, "notes.txt"), "x");
        t("counted by name, whatever the case, and nothing else", Subs.count(d) == 4, Subs.count(d)); t("found by name, whatever the case", Subs.file(d, 19).getName().equals("SC19.srt") && Subs.file(d, 120).isFile() && Subs.file(d, 1) == null && Subs.file(new File(d, "no"), 1) == null);

        // ---- what's on, look by look: the clocks as the game's were when they were recorded
        Game g = new Game(); Mine own = new Mine(); Subs s = new Subs(g, own); t("nothing is read on into nonsense without a game", look(s, g, d, 0) == null); g.gone = true; t("nor from memory that can't be read", s.look(d) == null && s.film() == Subs.NONE); g.gone = false; g.at(3, 20, 2, true); ok = true; for (int a : new int[] { 0, 0x1000, 0x00800000, 0x80A00000, -1 }) { g.a = a; ok &= s.look(d) == null && s.film() == Subs.NONE; } t("nor before the game has its table", ok, s.film()); g.a = 0x800BE258; g.movie = false;
        g.at(1, 20, 2, false); t("a room, with a film's number left there", s.look(d) == null && s.film() == Subs.NONE);
        g.at(3, 20, 1, false).movieClock = 2000; t("a movie loads", s.look(d) == null && s.film() == Subs.NONE); g.load = 2; t("  not yet its picture", s.look(d) == null && s.film() == Subs.NONE); g.movie = true;
        t("its picture, the clock still at the last movie's end: no words from there", s.look(d) == null && s.film() == 19 && s.look(d) == null && s.look(d) == null);
        t("  the clock starts again: still none", look(s, g, d, 1) == null); t("  and runs: the words", "A".equals(look(s, g, d, 2)) && "A".equals(look(s, g, d, 15)) && "B".equals(look(s, g, d, 16)) && "B".equals(look(s, g, d, 45)) && look(s, g, d, 46) == null, s.film());
        t("  it stands still (a slow moment): the same words", look(s, g, d, 44) != null && "B".equals(s.look(d)) && "B".equals(s.look(d))); t("  back a little: REWIND", "A".equals(look(s, g, d, 14)) && "A".equals(look(s, g, d, 11)));
        t("  a state loaded far off: none at the first look, then its words", look(s, g, d, 133 * 15 + 2) == null && "Late".equals(look(s, g, d, 133 * 15 + 3))); t("  a state from before the clock started again: nothing from its old number", look(s, g, d, 1) == null && look(s, g, d, 133 * 15 + 2) == null && s.look(d) == null && s.look(d) == null && look(s, g, d, 1) == null && "A".equals(look(s, g, d, 2)));
        look(s, g, d, 5); look(s, g, d, 6); t("  29 pictures on or back are the same film going on, 31 aren't", "B".equals(look(s, g, d, 35)) && "A".equals(look(s, g, d, 6)) && look(s, g, d, 37) == null && "B".equals(look(s, g, d, 38)) && look(s, g, d, 7) == null && "A".equals(look(s, g, d, 8)));
        g.movie = false; t("  it ends", s.look(d) == null && s.film() == Subs.NONE); g.movie = true; t("the same one again: it waits for the clock again", look(s, g, d, 3) == null && "A".equals(look(s, g, d, 4)));
        g.movieClock = 6; s.none(); t("a clock that was just short of where it starts again", s.look(d) == null && s.look(d) == null && "A".equals(look(s, g, d, 1)) && "A".equals(look(s, g, d, 2)));
        g.at(4, 20, 2, false); g.sceneClock = 900; g.movieClock = 238; t("a story scene right after: its own clock", s.look(d) == null && s.film() == 120 && s.look(d) == null); g.sceneClock = 0; t("  its clock starts again at 0", s.look(d) == null); g.sceneClock = 1; t("  too early for its first line", s.look(d) == null); g.sceneClock = 5; t("  then its words, from a file with small letters in its name", "S".equals(s.look(d)));
        g.number = 22; t("the credits after it", s.look(d) == null && s.film() == Subs.NONE); g.at(4, 1, 2, false); g.sceneClock = 7; s.look(d); g.sceneClock = 8; t("a film without a file: nothing, and no trouble", s.look(d) == null && s.film() == 101 && s.trouble == null);
        g.at(3, 20, 2, true); look(s, g, d, 20); look(s, g, d, 21); put(new File(d, "SC19.srt"), "1\n00:00:00,000 --> 00:00:09,000\nNew\n"); t("a file changed while its film is on counts from the next time", "B".equals(look(s, g, d, 22))); s.none(); look(s, g, d, 23); t("  which has it", "New".equals(look(s, g, d, 24)));
        FileOutputStream o = new FileOutputStream(new File(d, "SC18.srt")); o.write(new byte[Subs.MOST + 1]); o.close(); g.number = 19; look(s, g, d, 30); t("a file too large to be one: no words, and the reason, for the trail", look(s, g, d, 31) == null && s.trouble != null && s.trouble.startsWith("SC18.srt") && !s.trouble.contains(d.getPath()), s.trouble);
        t("up to here the app had nothing of its own, and nothing came of it", own.opened == 0);

        // ---- the app's own files, behind the player's
        for (File f : d.listFiles()) f.delete(); s.trouble = null; own.put("SC05.srt", "app 5").put("SC06.srt", "app 6").put("SC05_0.srt", "app scene 5").put("SC00.srt", "app 0");
        t("nothing of the player's: the app's own lines, in a movie", "app 5".equals(film(s, g, d, 3, 6)) && s.trouble == null, s.trouble); t("  in a story scene of the same number", "app scene 5".equals(film(s, g, d, 4, 5))); t("  and in the opening", "app 0".equals(film(s, g, d, 0, 0)));
        int n0 = own.opened; film(s, g, d, 3, 6); for (int i = 5; i < 90; i++) look(s, g, d, i); t("read once for a film, and shut again", own.opened == n0 + 1 && own.closed == own.opened, own.opened - n0, own.opened, own.closed);
        t("a film that has none at all: no words, and no trouble", film(s, g, d, 3, 9) == null && film(s, g, d, 4, 8) == null && s.trouble == null, s.trouble);
        film(s, g, d, 3, 6); g.at(4, 8, 2, false); g.sceneClock = 1; s.look(d); g.sceneClock = 2; t("from one film straight into one that has none: nothing of the last one's", s.look(d) == null && s.film() == 108, s.film());
        put(new File(d, "sc05.SRT"), "1\n00:00:00,000 --> 00:00:02,000\nthe player's\n"); n0 = own.opened; t("a file of the player's comes first, whatever the case of its name", "the player's".equals(film(s, g, d, 3, 6)) && own.opened == n0 && s.trouble == null, s.trouble);
        t("  for its own film alone", "app 6".equals(film(s, g, d, 3, 7)) && "app scene 5".equals(film(s, g, d, 4, 5))); t("  and where its lines have gaps, the app's don't fill them", "the player's".equals(film(s, g, d, 3, 6)) && "the player's".equals(look(s, g, d, 30)) && look(s, g, d, 31) == null && look(s, g, d, 60) == null);
        for (String no : new String[] { "", "\n\n", "words, and no times\n", "1\n00:00:05,000 --> 00:00:04,000\nbackwards\n" }) {
            new File(d, "sc05.SRT").delete(); put(new File(d, "sc05.SRT"), no); String w = film(s, g, d, 3, 6);
            t("one with no lines in it doesn't count (" + no.trim().length() + " letters): the app's, and the reason", "app 5".equals(w) && "sc05.SRT: no lines in it".equals(s.trouble), w, s.trouble); s.trouble = null;
        }
        new File(d, "sc05.SRT").delete(); o = new FileOutputStream(new File(d, "SC05.srt")); o.write(new byte[Subs.MOST + 1]); o.close(); String w = film(s, g, d, 3, 6); t("nor one that is too large", "app 5".equals(w) && "SC05.srt: IOException".equals(s.trouble), w, s.trouble); s.trouble = null;
        new File(d, "SC05.srt").delete(); new File(d, "SC05.srt").mkdir(); w = film(s, g, d, 3, 6); t("nor a folder of that name", "app 5".equals(w) && s.trouble != null && s.trouble.startsWith("SC05.srt: ") && !s.trouble.contains(d.getPath()), w, s.trouble); s.trouble = null; new File(d, "SC05.srt").delete();
        t("without the player's folder", "app 5".equals(film(s, g, new File(d, "no"), 3, 6)) && s.trouble == null); own.breaks = true; w = film(s, g, d, 3, 6); t("one of the app's that breaks off: no words, and the film goes on", w == null && s.film() == 5 && own.closed == own.opened, w, s.film()); own.breaks = false;

        for (File f : d.listFiles()) f.delete(); d.delete(); g.reads = 0; g.at(1, 5, 2, false); s.look(d); t("little is read while nothing is on", g.reads <= 3, g.reads);
        System.out.println(fail == 0 ? "ALL PASS (" + pass + ")" : fail + " FAILED of " + (pass + fail)); System.exit(fail == 0 ? 0 : 1);
    }
    private static String look(Subs s, Game g, File d, int clock) { g.movieClock = clock; return s.look(d); }
    /** what a film of that scene and number says as it begins: none of it is on before */
    private static String film(Subs s, Game g, File d, int scene, int number) {
        s.none(); g.at(scene, number, 2, scene != 4);
        g.movieClock = g.sceneClock = 1; s.look(d); g.movieClock = g.sceneClock = 2; return s.look(d);
    }
}
