package com.jack.koudelka;

import java.io.File;
import java.io.RandomAccessFile;
import java.nio.file.Files;
import java.util.Arrays;
import java.util.List;

/** DiscFinder on made-up storage trees: where it looks, what it takes, what it leaves, for all four discs. Run by tests/disc_find/run.sh. */
public class DiscFindTest {
    static int fails = 0;
    static void check(String what, Object got, Object want) {
        boolean ok = want == null ? got == null : want.equals(got);
        System.out.println((ok ? "PASS " : "FAIL ") + what + (ok ? "" : "   got " + got + ", want " + want));
        if (!ok) fails++;
    }
    static File put(File root, String rel, long size) throws Exception {
        File f = new File(root, rel); f.getParentFile().mkdirs();
        try (RandomAccessFile r = new RandomAccessFile(f, "rw")) { r.setLength(size); }
        return f;
    }
    static String name(String p) { return p == null ? null : new File(p).getParentFile().getName() + "/" + new File(p).getName(); }
    static String names(String[] f) { StringBuilder b = new StringBuilder(); for (String s : f) b.append(b.length() > 0 ? " | " : "").append(name(s)); return b.toString(); }
    static File tree() throws Exception { return Files.createTempDirectory("discfind").toFile(); }
    static String[] find(File... roots) { List<File> L = Arrays.asList(roots); return DiscFinder.find(L, 4, 4000, 4000); }
    static final long BIG = 300L << 20;

    public static void main(String[] a) throws Exception {
        // the usual handheld layout: ROMs/psx with all four discs as .chd, and decoys around it
        File sd = tree(), app = new File(sd, "Koudelka"); app.mkdirs();
        for (int d = 1; d <= 4; d++) put(sd, "ROMs/psx/Koudelka (USA) (Disc " + d + ").chd", BIG);
        put(sd, "ROMs/psx/Koudelka (USA) (Disc 1).cue", 200);                        // the .chd wins over a .cue beside it
        put(sd, "Android/data/org.example/files/Koudelka (Disc 1).chd", BIG);         // other apps' data: never looked in
        put(sd, ".hidden/Koudelka (Disc 1).chd", BIG);
        put(sd, "Download/Koudelka.m3u", 100);                                      // never guessed
        put(sd, "Download/Koudelka (USA) (Disc 1) (Track 1).bin", BIG);              // a .bin is left for its .cue
        String[] f = find(app, sd);
        check("all four discs from ROMs/psx", names(f),
              "psx/Koudelka (USA) (Disc 1).chd | psx/Koudelka (USA) (Disc 2).chd | psx/Koudelka (USA) (Disc 3).chd | psx/Koudelka (USA) (Disc 4).chd");

        // a .cue (small, it only names the .bin) is taken when there's no .chd
        File s2 = tree(); put(s2, "Games/PS1/Koudelka (USA) (Disc 1).cue", 120); put(s2, "Games/PS1/Koudelka (USA) (Disc 1).bin", BIG);
        f = find(s2); check("a .cue with its .bin", name(f[0]), "PS1/Koudelka (USA) (Disc 1).cue");
        check("no Disc 2 to 4 there", Arrays.asList(f[1], f[2], f[3]), Arrays.asList((String) null, null, null));

        // spellings: Disk with a k, _ or - or nothing between; discs spread over folders; tiny "images" and other games ignored
        File s3 = tree();
        put(s3, "a/Koudelka_Disc1.pbp", BIG); put(s3, "a/Koudelka (Disc 2).chd", 4096);
        put(s3, "b/koudelka_disk_2.pbp", BIG); put(s3, "c/KOUDELKA-DISC-3.iso", BIG); put(s3, "c/Koudelka Disc4.img", BIG);
        put(s3, "a/Final Fantasy VII (Disc 3).chd", BIG); put(s3, "c/Disc 4.chd", BIG);
        f = find(s3);
        check("Disc 1 from a/", name(f[0]), "a/Koudelka_Disc1.pbp");
        check("Disc 2 from b/ (the tiny one in a/ skipped)", name(f[1]), "b/koudelka_disk_2.pbp");
        check("Disc 3 from c/, spelled in capitals with dashes", name(f[2]), "c/KOUDELKA-DISC-3.iso");
        check("Disc 4 from c/ (a name without Koudelka beside it skipped)", name(f[3]), "c/Koudelka Disc4.img");

        // the folder with Disc 1 decides: its own Disc 3 wins over a stray one found earlier, higher up
        File s7 = tree();
        put(s7, "Koudelka (Disc 3) old copy.chd", BIG);
        for (int d = 1; d <= 4; d++) put(s7, "psx/Koudelka (Disc " + d + ").chd", BIG);
        f = find(s7); check("the Disc 1 folder's Disc 3 over a stray one", name(f[2]), "psx/Koudelka (Disc 3).chd");
        // and a disc the Disc 1 folder lacks is taken from wherever it was found
        File s8 = tree();
        put(s8, "Koudelka (Disc 4).chd", BIG);
        for (int d = 1; d <= 3; d++) put(s8, "psx/Koudelka (Disc " + d + ").chd", BIG);
        f = find(s8); check("Disc 4 kept from another folder", f[3] == null ? null : new File(f[3]).getName(), "Koudelka (Disc 4).chd");

        // no number is Disc 1; the app's own Koudelka folder first, then the storage root; too deep isn't searched
        File s4 = tree(), a4 = new File(s4, "Koudelka");
        put(s4, "Koudelka/Koudelka.iso", BIG); put(s4, "ROMs/psx/Koudelka (Disc 1).chd", BIG);
        f = find(a4, s4); check("the app's folder before the rest; no number is Disc 1", name(f[0]), "Koudelka/Koudelka.iso");
        File s5 = tree(); put(s5, "1/2/3/4/5/Koudelka (Disc 1).chd", BIG);
        f = find(s5); check("five folders down is too deep", f[0], null);
        put(s5, "1/2/3/4/Koudelka (Disc 1).chd", BIG);
        f = find(s5); check("four folders down is found", name(f[0]), "4/Koudelka (Disc 1).chd");

        // a second root (an SD card) when the first has nothing; lone later discs are kept
        File s6 = tree(), card = tree(); put(card, "roms/psx/Koudelka (USA) (Disc 2).chd", BIG); put(card, "roms/psx/Koudelka (USA) (Disc 4).chd", BIG);
        f = find(s6, card); check("nothing for Disc 1", f[0], null);
        check("Discs 2 and 4 from the SD card, no Disc 3", name(f[1]) + " | " + f[2] + " | " + name(f[3]),
              "psx/Koudelka (USA) (Disc 2).chd | null | psx/Koudelka (USA) (Disc 4).chd");

        // the same folder given twice (storage root and its canonical name) is searched once; a missing root is fine
        f = find(sd, sd, new File(sd, "nope")); check("roots given twice", name(f[0]), "psx/Koudelka (USA) (Disc 1).chd");

        // a fifth disc isn't a thing: "Disc 5" is Disc 1 by the rule (no 1-4 after Disc), never a crash
        check("Disc 5 counts as Disc 1", DiscFinder.slot("Koudelka (Disc 5).chd"), 0);

        System.out.println(fails == 0 ? "ALL PASS" : fails + " FAILED");
        System.exit(fails == 0 ? 0 : 1);
    }
}
