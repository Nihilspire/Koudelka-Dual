package com.jack.koudelka;

import java.io.File;
import java.io.RandomAccessFile;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/** DiscFinder on made-up storages: where it looks and in which order, what it takes and what it leaves. The page reads each file's own ID after this
 *  (tests/app's find group does the two together, with the real discs). Run by tests/disc_find/run.sh. */
public class DiscFindTest {
    static int fails = 0, n = 0;
    static void check(String what, Object got, Object want) {
        boolean ok = want == null ? got == null : want.equals(got);
        n++;
        System.out.println((ok ? "PASS " : "FAIL ") + what + (ok ? "" : "\n     got  " + got + "\n     want " + want));
        if (!ok) fails++;
    }
    static File put(File root, String rel, long size) throws Exception {
        File f = new File(root, rel); f.getParentFile().mkdirs();
        try (RandomAccessFile r = new RandomAccessFile(f, "rw")) { r.setLength(size); }     // no room is taken: the files are holes
        return f;
    }
    static File text(File root, String rel, String s) throws Exception {
        File f = new File(root, rel); f.getParentFile().mkdirs(); Files.write(f.toPath(), s.getBytes(StandardCharsets.UTF_8)); return f;
    }
    /** a .chd's header, as chdman writes it: version 5 has the disc's length at 32, 3 and 4 at 28 */
    static File chd(File root, String rel, int version, long sectors) throws Exception {
        File f = put(root, rel, 20 << 20);
        try (RandomAccessFile r = new RandomAccessFile(f, "rw")) {
            r.write("MComprHD".getBytes(StandardCharsets.US_ASCII)); r.writeInt(version == 5 ? 124 : version == 4 ? 108 : 120); r.writeInt(version);
            r.seek(version == 5 ? 32 : 28); r.writeLong(sectors * 2448);
        }
        return f;
    }
    static File tree() throws Exception { File f = Files.createTempDirectory("discfind").toFile(); trees.add(f); return f; }
    static final List<File> trees = new ArrayList<File>();
    static void del(File f) { File[] l = f.listFiles(); if (l != null) for (File g : l) del(g); f.delete(); }

    static DiscFinder.Search last;
    static List<List<File>> find(int depth, int dirs, File... roots) {
        last = new DiscFinder.Search();
        last.run(Arrays.asList(roots), depth, dirs, 20000);
        return last.take();
    }
    static List<List<File>> find(File... roots) { return find(DiscFinder.DEPTH, DiscFinder.DIRS, roots); }
    /** "psx: a.chd, b.chd | Games: c.bin": each lot with its folder */
    static String say(List<List<File>> ls) {
        StringBuilder b = new StringBuilder();
        for (List<File> l : ls) {
            if (b.length() > 0) b.append(" | ");
            b.append(l.get(0).getParentFile().getName()).append(":");
            for (int i = 0; i < l.size(); i++) b.append(i > 0 ? ", " : " ").append(l.get(i).getName());
        }
        return b.toString();
    }
    static String flat(List<File> l) { return l.isEmpty() ? "" : say(Arrays.asList(l)); }
    static final long BIG = 300L << 20;
    static final int[] LEN = { 244392, 237865, 303051, 283031 };

    public static void main(String[] a) throws Exception {
        try { all(); } finally { for (File f : trees) del(f); }
        System.out.println(fails == 0 ? "ALL PASS (" + n + ")" : fails + " FAILED of " + n);
        System.exit(fails == 0 ? 0 : 1);
    }

    static void all() throws Exception {
        // ---- the usual handheld: ROMs/psx with all four, and decoys round it
        File sd = tree(), app = new File(sd, "Koudelka"); app.mkdirs();
        for (int d = 1; d <= 4; d++) put(sd, "ROMs/psx/Koudelka (USA) (Disc " + d + ").chd", BIG);
        text(sd, "ROMs/psx/Koudelka (USA) (Disc 1).cue", "FILE \"x.bin\" BINARY\n");
        put(sd, "ROMs/psx/Final Fantasy VII (USA) (Disc 3).chd", BIG);
        put(sd, "Android/data/org.example/files/Koudelka (Disc 1).chd", BIG);         // other apps' data: never looked in
        put(sd, ".hidden/Koudelka (Disc 1).chd", BIG);
        String psx = "psx: Koudelka (USA) (Disc 1).chd, Koudelka (USA) (Disc 2).chd, Koudelka (USA) (Disc 3).chd, Koudelka (USA) (Disc 4).chd, Koudelka (USA) (Disc 1).cue";
        check("all four from ROMs/psx, the .chd files first, nothing from Android or a hidden folder", say(find(app, sd)), psx);
        check("the PlayStation folder is remembered for the file picker", last.likely, new File(sd, "ROMs/psx"));
        check("the end is told, and it wasn't cut short", last.over + " " + last.cut, "true false");
        check("the same storage given twice is gone through once, and one that isn't there does no harm", say(find(sd, sd, new File(sd, "nope"))), psx);

        // ---- .cue and .bin
        File s2 = tree(); text(s2, "Games/PS1/Koudelka (USA) (Disc 1).cue", "x"); put(s2, "Games/PS1/Koudelka (USA) (Disc 1).bin", BIG);
        put(s2, "Games/PS1/Koudelka (USA) (Disc 2).bin", BIG); put(s2, "Games/PS1/Koudelka (USA) (Disc 3) (Track 1).bin", BIG); text(s2, "Games/PS1/Koudelka (USA) (Disc 3).cue", "x");
        check("a .bin is left out where its .cue is beside it, and taken where there's none", say(find(s2)),
              "PS1: Koudelka (USA) (Disc 1).cue, Koudelka (USA) (Disc 3).cue, Koudelka (USA) (Disc 2).bin");

        // ---- spellings; tiny "images" and other games
        File s3 = tree();
        put(s3, "psx/Koudelka_Disc1.pbp", BIG); put(s3, "psx/Koudelka (Disc 2).chd", 4096); put(s3, "psx/koudelka_disk_2.pbp", BIG);
        put(s3, "psx/KOUDELKA-DISC-3.iso", BIG); put(s3, "psx/Koudelka CD4.img", BIG); put(s3, "psx/Disc 4.chd", BIG); put(s3, "psx/Kouldelka 3.pbp", BIG);
        put(s3, "psx/SLUS_011.02.bin", BIG); put(s3, "psx/slus-01100.chd", BIG);
        check("Disk with a k, _ or - or nothing between, CD, the discs' numbers, a slip of the pen; a tiny file and a name with neither are left", say(find(s3)),
              "psx: slus-01100.chd, Koudelka_Disc1.pbp, koudelka_disk_2.pbp, Kouldelka 3.pbp, KOUDELKA-DISC-3.iso, Koudelka CD4.img, SLUS_011.02.bin");

        // ---- which disc, by the name
        String[] nm = { "Koudelka (USA) (Disc 1).chd", "Koudelka (USA) (Disc 4).bin", "koudelka_disk2.iso", "Koudelka CD 3.img", "SLUS_010.51.bin", "slus-01100.chd", "SLUS01101.PBP", "Koudelka [SLUS-01102].bin",
                        "Koudelka 2.chd", "koudelka-3.bin", "Koudelka (1 of 4).chd", "Koudelka 2-4.bin", "Koudelka.chd", "Koudelka (Disc 5).chd", "Koudelka (Disc 12).chd", "Koudelka (2000).chd" };
        StringBuilder b = new StringBuilder(); for (String s : nm) b.append(DiscFinder.slot(s) + 1).append(' ');
        check("which disc a name says", b.toString().trim(), "1 4 2 3 1 2 3 4 2 3 1 2 0 0 0 0");
        check("the folder says it where the file doesn't", DiscFinder.slot(new File("/x/Koudelka (Disc 3)/EBOOT.PBP")), 2);

        // ---- by its length, whatever it's called
        File s4 = tree();
        put(s4, "psx/a.bin", LEN[0] * 2352L); put(s4, "psx/b.iso", LEN[1] * 2048L); chd(s4, "psx/c.chd", 5, 303052); chd(s4, "psx/d.chd", 4, 283032);
        put(s4, "psx/e.bin", 250000 * 2352L); chd(s4, "psx/f.chd", 5, 250000); put(s4, "psx/g.bin", LEN[0] * 2352L + 7); put(s4, "psx/h.chd", LEN[0] * 2352L); put(s4, "psx/notes.bin", 4096);
        put(s4, "psx/i.img", (LEN[3] - 150) * 2352L);
        check("discs with other names by their length: raw, .iso, and what a .chd's header says (versions 5 and 4); other lengths are left", say(find(s4)), "psx: c.chd, d.chd, b.iso, i.img, a.bin");
        b.setLength(0); for (String s : new String[] { "a.bin", "b.iso", "c.chd", "d.chd", "i.img", "e.bin", "f.chd", "g.bin", "h.chd" }) b.append(DiscFinder.byLength(new File(s4, "psx/" + s)) + 1).append(' ');
        check("and which disc each is", b.toString().trim(), "1 2 3 4 4 0 0 0 0");
        put(s4, "psx/Koudelka (USA) (Disc 1).chd", BIG);
        check("those that say so come before them, as a lot of their own", say(find(s4)), "psx: Koudelka (USA) (Disc 1).chd | psx: c.chd, d.chd, b.iso, i.img, a.bin");

        // ---- folders: one that says Koudelka makes its files ours; one named like a file; .m3u; one folder a disc
        File s5 = tree();
        for (int d = 1; d <= 4; d++) put(s5, "Koudelka/disc" + d + ".bin", BIG);
        check("disc1.bin in a folder called Koudelka", say(find(s5)), "Koudelka: disc1.bin, disc2.bin, disc3.bin, disc4.bin");
        File s6 = tree(); put(s6, "ROMs/psx/Koudelka (USA).m3u/Koudelka (USA) (Disc 1).chd", BIG);
        check("a folder that's named like an .m3u (ES-DE)", say(find(s6)), "Koudelka (USA).m3u: Koudelka (USA) (Disc 1).chd");
        File s7 = tree(); put(s7, "ROMs/psx/.discs/kd1.chd", BIG); put(s7, "ROMs/psx/.discs/kd2.chd", BIG); put(s7, "ROMs/psx/tiny.chd", 10);
        text(s7, "ROMs/psx/Koudelka.m3u", "\uFEFF# the set\r\n.discs/kd1.chd\r\n.discs\\kd2.chd\r\n.discs/gone.chd\r\ntiny.chd\r\n\r\n");
        check("the files a Koudelka .m3u lists, in a hidden folder too; what isn't there or isn't a disc is left", say(find(s7)), ".discs: kd1.chd, kd2.chd");
        File s8 = tree(); for (int d = 1; d <= 4; d++) put(s8, "PlayStation/Koudelka (Disc " + d + ")/EBOOT.PBP", BIG);
        List<List<File>> r8 = find(s8); b.setLength(0); for (List<File> l : r8) b.append(DiscFinder.slot(l.get(0)) + 1).append(' ');
        check("a folder for each disc", say(r8) + " / " + b.toString().trim(), "Koudelka (Disc 1): EBOOT.PBP | Koudelka (Disc 2): EBOOT.PBP | Koudelka (Disc 3): EBOOT.PBP | Koudelka (Disc 4): EBOOT.PBP / 1 2 3 4");

        // ---- the order of folders: a card full of other things doesn't keep it from the PlayStation folder
        File big = tree(); int made = 0;
        for (int i = 0; i < 40; i++) for (int k = 0; k < 12; k++) { new File(big, "Artwork " + i + "/set " + k).mkdirs(); made += k == 0 ? 2 : 1; }
        for (int i = 0; i < 300; i++) put(big, "ROMs/snes/game " + i + ".sfc", 10);
        for (int d = 1; d <= 4; d++) put(big, "ROMs/psx/multi/Koudelka (USA) (Disc " + d + ").chd", BIG);
        check("a card with " + made + " other folders: found within the first ten", say(find(DiscFinder.DEPTH, 10, new File(big, "none"), big)),
              "multi: Koudelka (USA) (Disc 1).chd, Koudelka (USA) (Disc 2).chd, Koudelka (USA) (Disc 3).chd, Koudelka (USA) (Disc 4).chd");
        check("and that search says it was cut short, after ten", last.cut + " " + last.dirs, "true 10");
        find(big); check("a whole one says it wasn't, and how many folders there were", last.cut + " " + last.dirs, "false " + (made + 5));
        b.setLength(0);
        for (String s : new String[] { "Koudelka", "SLUS-01051", "psx", "PS1", "Sony - PlayStation", "PlayStation 2", "PSP", "ROMs", "Games", "Emulation", "Download", "downloaded_media", "Pictures", "Movies", "Books" }) b.append(DiscFinder.rank(s, 2)).append(' ');
        check("how soon each kind of folder is looked into", b.toString().trim(), "0 0 1 1 1 3 3 2 2 2 2 5 5 5 3");

        // ---- how deep
        File s9 = tree(); put(s9, "1/2/3/4/5/6/7/8/Koudelka (Disc 1).chd", BIG);
        check("eight folders down is too deep", say(find(s9)), "");
        put(s9, "1/2/3/4/5/6/7/Koudelka (Disc 2).chd", BIG);
        check("seven is found (four was the most up to 0.16)", say(find(s9)), "7: Koudelka (Disc 2).chd");

        // ---- cards beside the device's storage; packed discs
        File in = tree(), card = tree(); put(card, "roms/psx/Koudelka (USA) (Disc 2).chd", BIG); put(card, "roms/psx/Koudelka (USA) (Disc 4).chd", BIG); put(in, "Download/Koudelka (USA).7z", BIG);
        put(in, "Download/Koudelka Dual 0.16 source.zip", 9 << 20);
        check("Discs 2 and 4 from the card", say(find(in, card)), "psx: Koudelka (USA) (Disc 2).chd, Koudelka (USA) (Disc 4).chd");
        check("a packed disc is noticed", last.packed, "Koudelka (USA).7z");
        File z = tree(); put(z, "Download/Koudelka Dual 0.16 source.zip", 9 << 20); find(z); check("a small .zip isn't one", last.packed, null);

        // ---- called off
        DiscFinder.Search st = new DiscFinder.Search(); st.stop = true; st.run(Arrays.asList(sd), 7, 100, 1000);
        check("one that's called off finds nothing and ends", st.take().size() + " " + st.over + " " + st.dirs, "0 true 0");
        DiscFinder.Search t0 = new DiscFinder.Search(); t0.run(Arrays.asList(sd), 7, 100, -1); check("one whose time is up says so", t0.over + " " + t0.cut, "true true");

        // ---- a card that goes out during a search, or comes in (0.19)
        File top = tree(), c1 = new File(top, "1234-5678"), c2 = new File(top, "1234-5678b"), own = new File(top, "own");
        for (File f : new File[] { c1, c2, own }) put(f, "psx/Koudelka (USA) (Disc " + (f == c1 ? 1 : f == c2 ? 2 : 3) + ").chd", BIG);
        DiscFinder.Search g = new DiscFinder.Search(); g.leave(c1); g.run(Arrays.asList(own, c1, c2), 7, 1000, 20000);
        check("a card that's going: nothing on it is looked at; one whose name begins alike is", say(g.take()) + " / " + g.dirs, "psx: Koudelka (USA) (Disc 3).chd | psx: Koudelka (USA) (Disc 2).chd / 4");
        g = new DiscFinder.Search(); g.run(Arrays.asList(own, c1), 7, 1000, 20000); g.leave(c1);
        check("found before it went, and not handed over yet: not any more", say(g.take()), "psx: Koudelka (USA) (Disc 3).chd");
        g = new DiscFinder.Search(); boolean in1 = g.also(c1); g.run(Arrays.asList(own), 7, 1000, 20000);
        check("one that comes in is looked through as well", in1 + " " + say(g.take()), "true psx: Koudelka (USA) (Disc 3).chd | psx: Koudelka (USA) (Disc 1).chd");
        check("after the end it isn't taken in: a new search is wanted", g.over + " " + g.also(c1), "true false");
        g = new DiscFinder.Search(); g.leave(c1); g.leave(c1); g.also(c1); g.run(Arrays.asList(own), 7, 1000, 20000);
        check("gone and back: looked through", say(g.take()), "psx: Koudelka (USA) (Disc 3).chd | psx: Koudelka (USA) (Disc 1).chd");
        g = new DiscFinder.Search(); g.stop = true; check("nor by one that was called off", g.also(c1), false);
        // while it really runs: a big storage beside it, the card out and in again in the middle
        final File wide = tree(), w1 = c1; for (int i = 0; i < 60; i++) for (int j = 0; j < 40; j++) new File(wide, "a" + i + "/b" + j).mkdirs();
        String again = "the search was over too soon";
        for (int go = 0; go < 9 && again.startsWith("the"); go++) {
            final DiscFinder.Search r = new DiscFinder.Search(); int twice = 0;
            Thread th = new Thread(new Runnable() { public void run() { r.run(Arrays.asList(w1, wide), 7, 100000, 20000); } }); th.start();
            while (r.dirs < 100 && !r.over) Thread.yield();
            r.leave(c1); r.take(); if (!r.also(c1)) continue;
            th.join(20000); for (List<File> l : r.take()) for (File f : l) if (f.getPath().startsWith(c1.getPath() + "/")) twice++;
            again = "" + twice;
        }
        check("out and in again in the middle of a search: its disc is found a second time", again, "1");

        // ---- the rest of a set beside a picked file
        check("beside a picked disc: the others of its set", flat(DiscFinder.beside(new File(sd, "ROMs/psx/Koudelka (USA) (Disc 1).chd"))),
              "psx: Koudelka (USA) (Disc 2).chd, Koudelka (USA) (Disc 3).chd, Koudelka (USA) (Disc 4).chd, Koudelka (USA) (Disc 1).cue");
        File k = tree(); for (int d = 1; d <= 4; d++) put(k, "stuff/kdl" + d + "x.bin", BIG); put(k, "stuff/kdl5x.bin", BIG); put(k, "stuff/other.bin", BIG); put(k, "stuff/plain.bin", LEN[3] * 2352L);
        check("named alike but for the number, or as long as a disc of the set", flat(DiscFinder.beside(new File(k, "stuff/kdl1x.bin"))), "stuff: plain.bin, kdl2x.bin, kdl3x.bin, kdl4x.bin");
        List<File> l8 = DiscFinder.beside(new File(s8, "PlayStation/Koudelka (Disc 3)/EBOOT.PBP")); b.setLength(0); for (File f : l8) b.append(f.getParentFile().getName()).append(", ");
        check("a folder for each disc: the other folders", b.toString(), "Koudelka (Disc 1), Koudelka (Disc 2), Koudelka (Disc 4), ");
    }
}
