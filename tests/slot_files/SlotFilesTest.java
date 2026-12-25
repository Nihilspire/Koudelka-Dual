package com.jack.koudelka;

import java.io.File;
import java.io.FileOutputStream;
import java.nio.file.Files;
import java.util.Arrays;

/**
 * SlotFiles on the PC (Dual Playbook 12's "Test it"). Over a states/ folder holding slots 1 to 8 with pictures, the quick state
 * and the resume state, dropOld removes slots 5 to 8 and touches nothing else; a second run finds nothing (Koudelka Dual 0.1 had
 * four slots, so on a real device it finds nothing at all). Then the note beside a state that says which of the four discs was
 * booted first, and when a state was saved (0.15). Run with run.sh.
 */
public class SlotFilesTest {
    static int fails = 0;
    static void check(String name, boolean ok) { System.out.println((ok ? "PASS " : "FAIL ") + name); if (!ok) fails++; }
    static void put(File f, String s) throws Exception { try (FileOutputStream o = new FileOutputStream(f)) { o.write(s.getBytes("UTF-8")); } }

    public static void main(String[] a) throws Exception {
        File dir = Files.createTempDirectory("slots").toFile();
        for (int i = 1; i <= 8; i++) { put(new File(dir, "Koudelka.slot" + i + ".state"), "state " + i); put(new File(dir, "Koudelka.slot" + i + ".jpg"), "pic " + i); }
        for (String n : new String[] { "quick", "resume" }) { put(new File(dir, "Koudelka." + n + ".state"), n); put(new File(dir, "Koudelka." + n + ".jpg"), n + " pic"); }
        put(new File(dir, "Koudelka.resume.json"), "{\"disc\":1}");
        put(new File(dir, "Koudelka.slot6.state.part"), "half");
        long t = System.currentTimeMillis() - 86400000L;
        for (File f : dir.listFiles()) f.setLastModified(t);
        String[] before = dir.list(); Arrays.sort(before);

        check("slot N is Koudelka.slotN.state, the name 0.1 used", SlotFiles.state(dir, 3).getName().equals("Koudelka.slot3.state"));
        int gone = SlotFiles.dropOld(dir);
        String[] after = dir.list(); Arrays.sort(after);
        check("slots 5 to 8 and their pictures are gone (9 files, a half-written one too): " + gone, gone == 9);
        boolean none = true;
        for (String n : after) for (int i = 5; i <= 8; i++) if (n.startsWith("Koudelka.slot" + i + ".")) none = false;
        check("nothing of slots 5 to 8 is left", none);
        boolean same = true;
        for (int i = 1; i <= 4; i++) {
            File s = new File(dir, "Koudelka.slot" + i + ".state"), p = new File(dir, "Koudelka.slot" + i + ".jpg");
            same &= s.isFile() && new String(Files.readAllBytes(s.toPath()), "UTF-8").equals("state " + i);
            same &= p.isFile() && new String(Files.readAllBytes(p.toPath()), "UTF-8").equals("pic " + i);
        }
        check("slots 1 to 4 and their pictures are untouched", same);
        File q = new File(dir, "Koudelka.quick.state"), r = new File(dir, "Koudelka.resume.state");
        check("the quick state and the resume state (and their pictures and note) are untouched",
              q.isFile() && new String(Files.readAllBytes(q.toPath()), "UTF-8").equals("quick") && new File(dir, "Koudelka.quick.jpg").isFile()
              && r.isFile() && new File(dir, "Koudelka.resume.jpg").isFile() && new File(dir, "Koudelka.resume.json").isFile());
        check(before.length + " files before, " + after.length + " after: only those 9 went", after.length == before.length - 9);
        check("a second start finds nothing to do", SlotFiles.dropOld(dir) == 0);

        File s1 = SlotFiles.state(dir, 1);
        check("a slot with no note (as 0.1 left them) boots the default disc", SlotFiles.boot(s1, 0) == 0 && SlotFiles.boot(s1, 2) == 2);
        check("the note is written beside the state, under its name", SlotFiles.writeNote(s1, 3, 3) && new File(dir, "Koudelka.slot1.json").isFile());
        check("and read back: booted Disc 4 first", SlotFiles.boot(s1, 0) == 3);
        SlotFiles.writeNote(s1, 0, 2);
        check("booted Disc 1 first, then swapped to Disc 3", SlotFiles.boot(s1, 3) == 0);
        SlotFiles.writeNote(s1, 2, 1);
        check("booted Disc 3 first", SlotFiles.boot(s1, 0) == 2);
        check("a resume note with no boot ({\"disc\":1}) gives the default", SlotFiles.boot(r, 1) == 1 && SlotFiles.boot(r, 0) == 0);
        put(SlotFiles.note(s1), "{\"boot\":4}");
        check("a note naming a fifth disc gives the default", SlotFiles.boot(s1, 0) == 0);
        put(SlotFiles.note(s1), "{\"boot\":7}");
        check("a note with a disc that can't be gives the default", SlotFiles.boot(s1, 1) == 1);
        put(SlotFiles.note(s1), "not json");
        check("a broken note gives the default", SlotFiles.boot(s1, 3) == 3);

        // 0.14: the disc in the drive, the mark of a playtest code or a mod, and the order the core gets the discs in
        SlotFiles.writeNote(s1, 0, 2);
        check("the disc in the drive is in the note too (Disc 3), and no mark", SlotFiles.disc(s1, 0) == 2 && !SlotFiles.dev(s1));
        SlotFiles.writeNote(s1, 1, 1, true);
        check("a game with a code or a mod on carries its mark", SlotFiles.dev(s1) && SlotFiles.boot(s1, 0) == 1 && SlotFiles.disc(s1, 0) == 1);
        put(SlotFiles.note(s1), "{\"boot\":0,\"disc\":0,\"dev\":10}");
        check("only a 1 is the mark, and no note has none", !SlotFiles.dev(s1) && !SlotFiles.dev(SlotFiles.state(dir, 4)));
        check("a note from 0.13 (no disc) gives the default for it", SlotFiles.disc(r, 3) == 1 && SlotFiles.disc(SlotFiles.state(dir, 4), 3) == 3);
        boolean order = true;
        for (int b = 0; b < 4; b++) {
            int[] p = SlotFiles.places(b), s = p.clone();
            Arrays.sort(s);
            order &= p[0] == b && Arrays.equals(s, new int[] { 0, 1, 2, 3 });
            for (int i = 2; i < 4; i++) order &= p[i] > p[i - 1];
        }
        check("the discs' order: the one booted first, then the others from Disc 1 up, each once", order && Arrays.equals(SlotFiles.places(2), new int[] { 2, 0, 1, 3 }));

        // 0.15: when it was saved. The Retroid's shared storage can leave a state that took an old one's place with the old one's date
        long old = t - 14 * 86400000L, dec17 = t - 6 * 86400000L, a0 = System.currentTimeMillis();
        SlotFiles.writeNote(s1, 0, 2, true);
        long a1 = System.currentTimeMillis(), at = SlotFiles.savedAt(s1);
        check("a save has its time in its note, with the discs and the mark: " + new String(Files.readAllBytes(SlotFiles.note(s1).toPath()), "UTF-8"),
              at >= a0 && at <= a1 && SlotFiles.boot(s1, 3) == 0 && SlotFiles.disc(s1, 3) == 2 && SlotFiles.dev(s1));
        check("and the state file has the same date", Math.abs(s1.lastModified() - at) < 1000);
        s1.setLastModified(old);
        check("an old date on the state file changes nothing", SlotFiles.savedAt(s1) == at);
        for (File f : new File[] { s1, SlotFiles.picture(s1), SlotFiles.note(s1) }) f.setLastModified(at + 5 * 86400000L);
        check("nor do new dates on all three (the folder copied to another device)", SlotFiles.savedAt(s1) == at);
        File p1 = SlotFiles.picture(r), n1 = SlotFiles.note(r);
        put(n1, "{\"boot\":0,\"disc\":0}"); r.setLastModified(old); p1.setLastModified(dec17); n1.setLastModified(dec17);
        check("saved before 0.15, the state's date left old: its picture's and note's date", SlotFiles.savedAt(r) == dec17);
        r.setLastModified(dec17 + 60000);
        check("the state's own when that's the newest", SlotFiles.savedAt(r) == dec17 + 60000);
        n1.delete(); r.setLastModified(old);
        check("no note: the picture's", SlotFiles.savedAt(r) == dec17);
        p1.delete();
        check("neither: its own", SlotFiles.savedAt(r) == old);
        put(p1, "left over"); put(n1, "{\"t\":5}"); r.delete();
        check("no state: 0, whatever is left beside it", SlotFiles.savedAt(r) == 0);
        boolean bad = true;
        for (String s : new String[] { "", "not json", "{\"t\":0}", "{\"t\":-5}", "{\"t\":\"x\"}", "{\"t\":99999999999999999999999}", "{\"dt\":123}", "{\"t\":" }) {
            put(SlotFiles.note(s1), s);
            SlotFiles.note(s1).setLastModified(old); SlotFiles.picture(s1).setLastModified(old); s1.setLastModified(dec17);
            if (SlotFiles.savedAt(s1) != dec17) { bad = false; System.out.println("     " + s + " gave " + SlotFiles.savedAt(s1)); }
        }
        check("a note with no time that can be read: the files' dates", bad);
        SlotFiles.writeNote(s1, 3, 3); s1.setLastModified(old); SlotFiles.note(s1).setReadOnly();
        long b0 = System.currentTimeMillis() / 1000 * 1000;
        check("a note that can't be written is gone, not left to speak for the save before, and the time is still right",
              !SlotFiles.writeNote(s1, 1, 1) && !SlotFiles.note(s1).exists() && SlotFiles.boot(s1, 2) == 2 && SlotFiles.savedAt(s1) >= b0);

        for (File f : dir.listFiles()) f.delete();
        dir.delete();
        System.out.println(fails == 0 ? "ALL PASS" : fails + " FAILED");
        System.exit(fails == 0 ? 0 : 1);
    }
}
