package com.jack.koudelka;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Save-state files in states/ (no Android in here, so tests/slot_files runs it on the PC).
 * Koudelka.slotN.state for SLOT 1-4, each with its picture (.jpg) and a note (.json) beside it under the same name.
 * Koudelka.quick.state (the quick save and load hotkeys) and Koudelka.resume.state (CONTINUE) aren't slots.
 * Koudelka Dual 0.1 wrote Koudelka.slotN.state too (no picture or note): those load as they are, booting the launcher's disc.
 */
final class SlotFiles {
    /** Four slots everywhere: the pause menu, the launcher and Link's page (Dual Playbook 12). */
    static final int SLOTS = 4;
    /** Xenogears Dual had 8 until its 0.47; Koudelka Dual 0.1 had 4, so this finds nothing here, but it costs nothing to keep. */
    static final int OLD_SLOTS = 8;

    private SlotFiles() {}

    static File state(File dir, int n) { return new File(dir, "Koudelka.slot" + n + ".state"); }
    static File picture(File state) { return new File(state.getPath().replaceAll("\\.state$", "") + ".jpg"); }
    static File note(File state) { return new File(state.getPath().replaceAll("\\.state$", "") + ".json"); }

    /**
     * 0.48: slots 5 to 8 of older versions are deleted with their pictures (Dual Playbook 12). Slots 1-4,
     * the quick state and the resume state stay as they are. Safe to run on every start: once they're gone there's nothing to do.
     * Returns how many files went.
     */
    static int dropOld(File dir) {
        int gone = 0;
        for (int i = SLOTS + 1; i <= OLD_SLOTS; i++) {
            File s = state(dir, i);
            for (File f : new File[] { s, picture(s), note(s), new File(s.getPath() + ".part") })
                if (f.isFile() && f.delete()) gone++;
        }
        return gone;
    }

    private static final Pattern BOOT = Pattern.compile("\"boot\"\\s*:\\s*(\\d+)"), DISC = Pattern.compile("\"disc\"\\s*:\\s*(\\d+)"),
            DEV = Pattern.compile("\"dev\"\\s*:\\s*1\\b"), TIME = Pattern.compile("\"t\"\\s*:\\s*(\\d{1,15})\\b");

    /**
     * The disc booted first (0 = Disc 1 ... 3 = Disc 4) when this state was saved, or `dflt` if its note doesn't say (a state from
     * Koudelka Dual 0.1). It matters because a state remembers its disc by place in the list (the core's disk index), not by name:
     * loading it after booting another disc first puts the wrong disc in.
     */
    static int boot(File state, int dflt) { return num(state, BOOT, dflt); }
    /** The disc in the drive when it was saved, or `dflt` if its note doesn't say. */
    static int disc(File state, int dflt) { return num(state, DISC, dflt); }
    /** A playtest code or a GameShark mod had been used in that game (0.14): the mark goes on with the state. */
    static boolean dev(File state) { return DEV.matcher(text(note(state))).find(); }

    /**
     * When a state was saved, 0 for none (0.15): the time in its note. A state saved before 0.15 has none there: then the newest date of the
     * state, its picture and its note. The state file's own date isn't enough: on the Retroid's shared storage a state that takes an old one's
     * place can keep the old one's date (CONTINUE read Dec 9 there for a place left on Dec 17), while the picture and the note, written into
     * the files that were there, had the right one.
     */
    static long savedAt(File state) {
        if (!state.isFile()) return 0;
        Matcher m = TIME.matcher(text(note(state)));
        long t = m.find() ? Long.parseLong(m.group(1)) : 0;
        return t > 0 ? t : Math.max(state.lastModified(), Math.max(picture(state).lastModified(), note(state).lastModified()));
    }

    private static int num(File state, Pattern p, int dflt) {
        Matcher m = p.matcher(text(note(state)));
        try { if (m.find()) { int v = Integer.parseInt(m.group(1)); if (v >= 0 && v < 4) return v; } } catch (NumberFormatException ignored) {}
        return dflt;
    }
    private static String text(File n) {
        if (!n.isFile()) return "";
        try (InputStream in = new FileInputStream(n)) {
            byte[] b = new byte[(int) Math.min(n.length(), 4096)];
            int len = in.read(b);
            return new String(b, 0, Math.max(len, 0), "UTF-8");
        } catch (Exception e) { return ""; }
    }

    /** The order the core gets the four discs in: the one booted first, then the others from Disc 1 up (Koudelka Dual 0.1's). */
    static int[] places(int boot) {
        int[] out = new int[4];
        out[0] = boot;
        for (int d = 0, i = 1; d < 4; d++) if (d != boot) out[i++] = d;
        return out;
    }

    /**
     * Writes the note of a state just saved: {"boot": the disc booted first, "disc": the disc in the drive, "t": now (0.15)}, and "dev":1 after a
     * code or a mod. The state file gets the same date, for anyone who looks in the folder. If it can't be written, the old note goes: it
     * would speak for the save before.
     */
    static boolean writeNote(File state, int boot, int disc) { return writeNote(state, boot, disc, false); }
    static boolean writeNote(File state, int boot, int disc, boolean dev) {
        long now = System.currentTimeMillis();
        state.setLastModified(now);
        try (OutputStream o = new FileOutputStream(note(state))) {
            o.write(("{\"boot\":" + boot + ",\"disc\":" + disc + ",\"t\":" + now + (dev ? ",\"dev\":1" : "") + "}").getBytes("UTF-8"));
            return true;
        } catch (Exception e) { note(state).delete(); return false; }
    }
}
