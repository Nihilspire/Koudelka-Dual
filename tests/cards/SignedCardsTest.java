package com.jack.koudelka;

import java.io.File;
import java.io.FileOutputStream;
import java.nio.file.Files;

/**
 * SignedCards.java on the PC (0.14, Dual Playbook 05 "Tap to sign"): bash tests/cards/run.sh
 * A card kept, found again by a new start, replaced under the same time, the newest first, the oldest of more than 20 going, what isn't a
 * card refused, a spoilt file left out of the list, and other files in the folder left alone.
 */
public class SignedCardsTest {
    static int pass, fail;
    static void check(boolean ok, String msg) { if (ok) { pass++; System.out.println("PASS " + msg); } else { fail++; System.out.println("FAIL " + msg); } }
    static void put(File f, String s) throws Exception { try (FileOutputStream o = new FileOutputStream(f)) { o.write(s.getBytes("UTF-8")); } }
    static String card(long ts, String who) { return "{\"ts\":" + ts + ",\"v\":19,\"s\":\"" + who + "\"}"; }

    public static void main(String[] a) throws Exception {
        File top = Files.createTempDirectory("cards").toFile(), dir = new File(top, "cards");
        SignedCards c = new SignedCards(dir);
        check(c.count() == 0 && c.list().equals("[]") && !dir.exists(), "no cards yet: an empty list, and no folder made for it");
        long t = 1766600000000L;
        check(c.save(t, card(t, "one")) && c.count() == 1 && c.list().equals("[" + card(t, "one") + "]"), "a card kept");
        check(new SignedCards(dir).list().equals(c.list()), "it's there at the next start");
        check(c.save(t, card(t, "one again")) && c.count() == 1 && c.list().contains("one again"), "signed again, the same time: it replaces the card");
        check(c.save(t + 5000, " " + card(t + 5000, "two \u00e9") + "\n") && c.list().equals("[" + card(t + 5000, "two \u00e9") + "," + card(t, "one again") + "]"), "a second one comes first, spaces round it dropped, letters whole");
        String[] names = dir.list();
        boolean clean = true; for (String n : names) clean &= n.matches("\\d+\\.json");
        check(clean && names.length == 2, "one file a card, nothing half-written left");
        // what isn't a card
        StringBuilder big = new StringBuilder("{\"s\":\""); while (big.length() < SignedCards.MAX) big.append("0123456789"); big.append("\"}");
        check(!c.save(0, card(1, "x")) && !c.save(-5, card(1, "x")) && !c.save(t, null) && !c.save(t, "") && !c.save(t, "[1]") && !c.save(t, "{\"cut\":1")
              && !c.save(t + 1, big.toString()) && c.count() == 2, "no time, nothing, not an object, cut short, or huge: refused, and nothing lost");
        StringBuilder ink = new StringBuilder("{\"s\":\""); while (ink.length() < SignedCards.MAX - 20) ink.append("0123456789"); ink.append("\"}");
        check(c.save(t + 2, ink.toString()) && c.list().contains(ink.toString()) && c.delete(t + 2), "one just under the limit is kept whole");
        // a file gone bad, and one that isn't ours
        put(new File(dir, (t + 9000) + ".json"), "{\"ts\":1");
        put(new File(dir, "notes.txt"), "mine");
        check(c.list().equals("[" + card(t + 5000, "two \u00e9") + "," + card(t, "one again") + "]"), "a spoilt file is left out, the others stay");
        check(c.delete(t + 9000) && !c.delete(t + 9000) && c.count() == 2, "deleted once, and gone");
        // more than 20
        for (int i = 0; i < 25; i++) c.save(t + 10000 + i, card(t + 10000 + i, "n" + i));
        check(c.count() == SignedCards.KEEP && c.list().startsWith("[" + card(t + 10024, "n24")) && c.list().contains("\"n5\"") && !c.list().contains("\"n4\"")
              && !c.list().contains("one again"), "past 20 the oldest go, the newest stay");
        check(new File(dir, "notes.txt").isFile(), "a file that isn't a card is left alone");
        // nowhere to write
        put(new File(top, "file"), "x");
        check(!new SignedCards(new File(top, "file")).save(t, card(t, "x")) && new SignedCards(new File(top, "file")).list().equals("[]"), "a folder that can't be made: refused, no crash");
        CardFile.deleteTree(top);
        System.out.println(fail == 0 ? "ALL PASS (" + pass + " checks)" : fail + " of " + (pass + fail) + " FAILED");
        System.exit(fail == 0 ? 0 : 1);
    }
}
