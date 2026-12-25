package com.jack.koudelka;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Comparator;
import java.util.Date;
import java.util.List;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.zip.Inflater;

/**
 * IMPORT SAVE and EXPORT SAVE (Dual Playbook 16, 0.14). Here the battery save is the PS1 memory card, saves/Koudelka.srm (128 KB), one for
 * all four discs. The disc family's CardFile (Tomb Raider Dual 0.20's, by way of Vagrant Story Dual). Plain Java, no Android classes
 * and nothing newer than API 23, so tests/save runs it on the PC (javac --release 8).
 *
 * The verdict (ch16 rule 1, "use the game's own check" for a disc game, where booting the disc to check a card isn't practical):
 * Koudelka (USA) saves files named "BASLUS-01051KDL" and five digits, the number of the save in its list (RAM-MAP "Memory cards": the
 * user's card has ...KDL00001 and ...KDL00002, which the game lists and loads in the driver; Disc 1's ID whatever disc saved it).
 * The BIOS finds a file by a directory frame whose state is "first block of a file" (0x51) and whose name it is, then the game reads
 * its blocks, which begin with the save's title frame ("SC"). The European game's (BESLES-02901...) aren't listed by the USA one.
 * So a card is taken when:
 *   - it is a formatted card: frame 0 begins "MC" (the core also refuses a card without it: psxlink.c card_formatted);
 *   - it holds a Koudelka save: a 0x51 directory frame named BASLUS-01051KDL and digits;
 *   - one of those is intact: its directory frames' XOR checksums match, its block chain is sound (0x52 middles, a 0x53 end, in
 *     range, no loops) and its first block begins "SC". A damaged one beside an intact one is noted, not refused: the game lists
 *     the files it can read.
 * Rules of the card format that the game never reads are NOT a reason to refuse (ch16 trap 2: a check built from one tool's files
 * refuses another's). Real cards break them: DexDrive .gme files with directory frames left 00 instead of A0, a header frame whose
 * checksum is off, and pcsx_rearmed's built-in BIOS marks a deleted file A1 without fixing the frame's checksum or the file's later
 * blocks. Those findings go into Parsed.note for the crash trail only. Other games' saves on the card are kept as they are.
 *
 * Also opened: RetroArch's RZIP v1 (SAVERAM COMPRESSION; v2 is named), the usual headers (64-byte VGS, 128-byte PSP .vmp,
 * 3904-byte DexDrive .gme), up to 64 extra bytes at the end, and single saves (PS3 .psv, MemcardRex .mcs), which are put on a
 * freshly formatted card the way the built-in BIOS creates the file.
 */
final class CardFile {
    static final int SIZE = 131072, FRAME = 128, BLOCK = 8192, BLOCKS = 15;
    static final int MAX_FOOTER = 64;
    /** Where the card starts: raw (.srm .mcr .mcd .mc .vm1), VGS (.mem .vgs), PSP (.vmp), DexDrive (.gme). */
    static final int[] HEADERS = { 0, 64, 128, 3904 };
    static final int MAX_READ = 1 << 20;
    /** What the game's file names begin with; five digits follow. */
    static final String SAVE_NAME = "BASLUS-01051KDL";
    /** ... and the European game's, whose saves the USA game doesn't list. */
    static final String EUROPE = "BESLES-02901";
    static final String DEFAULT_NAME = "Koudelka (USA).srm";
    static final String BACKUPS = "save-backups";
    static final String WHY = "before import";
    static final int KEEP = 3;
    static final String STATE_PREFIX = "Koudelka.";
    /** slots (.state + .jpg), quick, resume (+ .json), a write in progress (.part, .tmp) and RetroAchievements' "<state>.ra" */
    static final String[] STATE_EXTS = { ".state", ".jpg", ".json", ".part", ".tmp", ".ra" };

    // One line each in the menu's toast and question (about 28 letters, ch16 rule 9). Details go to Parsed.note.
    static final String EMPTY = "THE FILE IS EMPTY";
    static final String NOT_CARD = "NOT A MEMORY CARD";
    static final String NO_SAVE = "NO KOUDELKA SAVE ON IT";
    static final String EUROPEAN = "EUROPEAN SAVE, NOT FOR USA";
    static final String DAMAGED = "KOUDELKA SAVE DAMAGED";
    static final String RZIP_V2 = "TURN OFF SAVE COMPRESSION";
    static final String RZIP_BAD = "COMPRESSED FILE IS DAMAGED";
    static final String ASK = "REPLACE SAVE AND STATES?";
    static final String IMPORTED = "SAVE IMPORTED";
    static final String EXPORTED = "SAVE EXPORTED";
    static final String QUIT_FIRST = "QUIT TO TITLE FIRST";
    static final String READ_FAILED = "COULD NOT READ FILE";
    static final String IMPORT_FAILED = "COULD NOT IMPORT IT";
    static final String EXPORT_FAILED = "COULD NOT EXPORT IT";
    static final String NO_CARD = "NO SAVE YET";
    static final String NO_PICKER = "NO FILE PICKER";
    static final String[] MESSAGES = { EMPTY, NOT_CARD, NO_SAVE, EUROPEAN, DAMAGED, RZIP_V2, RZIP_BAD, ASK, IMPORTED, EXPORTED,
            QUIT_FIRST, READ_FAILED, IMPORT_FAILED, EXPORT_FAILED, NO_CARD, NO_PICKER };

    private CardFile() {}

    /** The file as the core takes it, or why not. */
    static final class Parsed {
        byte[] card;        // SIZE bytes, ready to write as saves/Koudelka.srm; null when refused
        String error;       // one of the messages above, or null when taken
        String note;        // for the crash trail: what the file was and what was done ("RZIP, .gme header"), never null
        int slot;           // the directory frame (1-15) of the first intact Koudelka save, 0 if none
        int games;          // Koudelka saves on the card, intact or not
        int intact;         // ... and how many of them are intact
        List<String> saves = new ArrayList<String>();   // names of the files on the card (state 0x51)
    }

    static Parsed parse(byte[] in) {
        Parsed p = new Parsed();
        StringBuilder note = new StringBuilder();
        if (in == null || in.length == 0) { p.error = EMPTY; p.note = "0 bytes"; return p; }
        note.append(in.length).append(" bytes");
        byte[] b = in;
        if (isRzip(in)) {
            int v = in[6] & 255;
            if (v != 1) { p.error = RZIP_V2; p.note = note + ", RZIP version " + v; return p; }
            try { b = unrzip(in); }
            catch (Exception e) { p.error = RZIP_BAD; p.note = note + ", RZIP: " + e.getMessage(); return p; }
            note.append(", RZIP ").append(b.length).append(" bytes inside");
        }
        byte[] card = single(b, note);
        if (card == null) {
            for (int h : HEADERS) {
                if (b.length < SIZE + h || b.length > SIZE + h + MAX_FOOTER || b[h] != 'M' || b[h + 1] != 'C') continue;
                card = Arrays.copyOfRange(b, h, h + SIZE);
                if (h > 0) note.append(", ").append(h).append("-byte header");
                if (b.length > SIZE + h) note.append(", ").append(b.length - SIZE - h).append(" extra bytes left out");
                break;
            }
        }
        if (card == null) { p.error = NOT_CARD; p.note = note.toString(); return p; }
        p.error = verdict(card, p, note);
        if (p.error == null) p.card = card;
        p.note = note.toString();
        return p;
    }

    /** The game's check on a 128 KB card (see the class notes). Null when taken; fills p.slot, p.saves and the note. */
    static String verdict(byte[] c, Parsed p, StringBuilder note) {
        if (c == null || c.length != SIZE) return NOT_CARD;
        if (c[0] != 'M' || c[1] != 'C') return NOT_CARD;
        // what the game doesn't read: noted, never refused
        List<String> odd = new ArrayList<String>();
        if (xor(c, 0) != (c[FRAME - 1] & 255)) odd.add("header checksum");
        for (int i = 1; i <= BLOCKS; i++) {
            int st = state(c, i);
            if (xor(c, i * FRAME) != (c[i * FRAME + FRAME - 1] & 255)) odd.add("frame " + i + " checksum");
            if (st != 0x51 && st != 0x52 && st != 0x53 && (st & 0xF0) != 0xA0) odd.add("frame " + i + " state " + hex2(st));
            if (st == 0x51) p.saves.add(name(c, i));
        }
        if (odd.size() > 4) { int more = odd.size() - 3; odd = new ArrayList<String>(odd.subList(0, 3)); odd.add("and " + more + " more"); }
        if (!odd.isEmpty()) note.append(", card: ").append(join(odd));
        note.append(", saves: ").append(p.saves.isEmpty() ? "none" : join(p.saves));
        List<String> bad = new ArrayList<String>();
        for (int i = 1; i <= BLOCKS; i++) {
            if (state(c, i) != 0x51 || !isGameSave(name(c, i))) continue;
            p.games++;
            String why = chain(c, i);
            if (why == null && (c[i * BLOCK] != 'S' || c[i * BLOCK + 1] != 'C')) why = "no title frame";
            if (why != null) { bad.add(name(c, i) + " in block " + i + ": " + why); continue; }
            p.intact++;
            if (p.slot == 0) p.slot = i;
        }
        if (p.games == 0) { for (String n : p.saves) if (n.startsWith(EUROPE)) return EUROPEAN; return NO_SAVE; }
        note.append(", ").append(p.intact).append(" of ").append(p.games).append(p.games == 1 ? " Koudelka save" : " Koudelka saves").append(" intact");
        if (!bad.isEmpty()) note.append(" (").append(join(bad)).append(")");
        return p.intact == 0 ? DAMAGED : null;
    }

    /** A name the USA game lists: BASLUS-01051KDL and digits. */
    static boolean isGameSave(String n) { return n.startsWith(SAVE_NAME) && n.substring(SAVE_NAME.length()).matches("\\d+"); }

    /** Null when the file starting at directory frame `first` is sound: checksums, 0x52 middles, a 0x53 end, no loop. */
    static String chain(byte[] c, int first) {
        boolean[] seen = new boolean[BLOCKS + 1];
        int b = first, n = 1;
        while (true) {
            if (xor(c, b * FRAME) != (c[b * FRAME + FRAME - 1] & 255)) return "frame " + b + " checksum";
            seen[b] = true;
            int next = (c[b * FRAME + 8] & 255) | (c[b * FRAME + 9] & 255) << 8;
            if (next == 0xFFFF) return n == 1 || state(c, b) == 0x53 ? null : "chain ends on " + hex2(state(c, b));
            if (state(c, b) == 0x53) return "end block " + b + " points on";
            if (next > BLOCKS - 1) return "frame " + b + " points to " + next;
            b = next + 1; n++;
            if (seen[b]) return "chain loops at " + b;
            if (state(c, b) != 0x52 && state(c, b) != 0x53) return "block " + b + " state " + hex2(state(c, b));
        }
    }

    // ------------------------------------------------------------------ single saves: PS3 .psv, MemcardRex .mcs

    /** A single save put on a fresh card, or null when the file isn't one. */
    static byte[] single(byte[] b, StringBuilder note) {
        String name = null; int at = 0, len = 0;
        if (b.length >= 0x84 && b[0] == 0 && b[1] == 'V' && b[2] == 'S' && b[3] == 'P' && le(b, 0x3C, 4) == 1) {
            len = (int) Math.min(le(b, 0x40, 4), Integer.MAX_VALUE); at = (int) Math.min(le(b, 0x44, 4), Integer.MAX_VALUE);
            if (at < 0x84 || len <= 0 || len % BLOCK != 0 || len > BLOCKS * BLOCK || (long) at + len > b.length) return null;
            name = cstr(b, 0x64, 20);
            note.append(", PS3 .psv");
        } else if (b.length > FRAME && (b.length - FRAME) % BLOCK == 0 && b.length - FRAME <= BLOCKS * BLOCK && (b[0] & 255) == 0x51) {
            at = FRAME; len = b.length - FRAME;
            name = cstr(b, 0x0A, 20);
            note.append(", .mcs");
        }
        if (name == null || name.isEmpty()) return null;
        byte[] c = blankCard();
        int n = len / BLOCK;
        for (int k = 1; k <= n; k++) {
            int f = k * FRAME;
            Arrays.fill(c, f, f + FRAME, (byte) 0);
            c[f] = (byte) (k == 1 ? 0x51 : k == n ? 0x53 : 0x52);
            if (k == 1) {
                c[f + 4] = (byte) len; c[f + 5] = (byte) (len >> 8); c[f + 6] = (byte) (len >> 16);
                for (int i = 0; i < name.length() && i < 20; i++) c[f + 0x0A + i] = (byte) name.charAt(i);   // the bytes cstr read
            }
            c[f + 8] = (byte) (k == n ? 0xFF : k); c[f + 9] = (byte) (k == n ? 0xFF : 0);
            c[f + FRAME - 1] = (byte) xor(c, f);
        }
        System.arraycopy(b, at, c, BLOCK, len);
        note.append(" ").append(name).append(", ").append(n).append(n == 1 ? " block" : " blocks").append(", put on a new card");
        return c;
    }

    /** A formatted, empty card: the same bytes as the core's (psxlink.c format_card). FORMAT on the MEMORY CARD page writes it. */
    static byte[] blankCard() {
        byte[] d = new byte[SIZE];
        d[0] = 'M'; d[1] = 'C'; d[0x7F] = 0x0E;
        for (int i = 1; i <= BLOCKS; i++) { int f = i * FRAME; d[f] = (byte) 0xA0; d[f + 8] = d[f + 9] = (byte) 0xFF; d[f + 0x7F] = (byte) 0xA0; }
        for (int i = 16; i < 36; i++) { int f = i * FRAME; for (int k = 0; k < 4; k++) d[f + k] = (byte) 0xFF; d[f + 8] = d[f + 9] = (byte) 0xFF; }
        return d;
    }

    // ------------------------------------------------------------------ RetroArch's RZIP

    static boolean isRzip(byte[] b) {
        return b.length >= 20 && b[0] == '#' && b[1] == 'R' && b[2] == 'Z' && b[3] == 'I' && b[4] == 'P' && b[5] == 'v' && b[7] == '#';
    }

    /** "#RZIPv" version "#", u32 chunk size, u64 total, then (u32 length, zlib stream) chunks, all little-endian. */
    static byte[] unrzip(byte[] b) throws Exception {
        long total = le(b, 12, 8);
        if (total <= 0 || total > 4 * MAX_READ) throw new Exception("size " + total);
        ByteArrayOutputStream o = new ByteArrayOutputStream((int) total);
        byte[] buf = new byte[65536];
        int i = 20;
        while (o.size() < total) {
            if (i + 4 > b.length) throw new Exception("cut short at " + o.size() + " of " + total);
            long n = le(b, i, 4); i += 4;
            if (n <= 0 || i + n > b.length) throw new Exception("chunk of " + n + " at " + i);
            Inflater inf = new Inflater();
            try {
                inf.setInput(b, i, (int) n);
                while (!inf.finished()) {
                    int k = inf.inflate(buf);
                    if (k == 0 && (inf.needsInput() || inf.needsDictionary())) throw new Exception("chunk cut short");
                    o.write(buf, 0, k);
                    if (o.size() > total) throw new Exception("more than " + total);
                }
            } catch (java.util.zip.DataFormatException e) {
                throw new Exception("bad data: " + e.getMessage());
            } finally { inf.end(); }
            i += (int) n;
        }
        return o.toByteArray();
    }

    // ------------------------------------------------------------------ the exported file's name

    /** "<the disc's name>.srm" (RetroArch looks for that beside its saves); DEFAULT_NAME when there's no real name. */
    static String exportName(String disc) {
        if (disc == null) return DEFAULT_NAME;
        String n = disc.trim();
        int s = Math.max(n.lastIndexOf('/'), n.lastIndexOf('\\'));
        if (s >= 0) n = n.substring(s + 1);
        int dot = n.lastIndexOf('.');
        if (dot <= 0 || n.indexOf(':') >= 0) return DEFAULT_NAME;     // "msf:73883": a picker's id, not a name
        String base = n.substring(0, dot).trim();
        String ext = n.substring(dot + 1).toLowerCase(Locale.US);
        if (ext.equals("bin") || ext.equals("img")) base = base.replaceFirst("(?i)\\s*\\(Track 0*1\\)$", "");
        return base.isEmpty() ? DEFAULT_NAME : base + ".srm";
    }

    /** For the menu's file list: files the import can open (any size up to MAX_READ for the known endings, or a card's size). */
    static boolean listable(String name, long length) {
        if (length <= 0 || length > MAX_READ) return false;
        for (int h : HEADERS) if (length >= SIZE + h && length <= SIZE + h + MAX_FOOTER) return true;
        String n = name == null ? "" : name.toLowerCase(Locale.US);
        String[] ends = { ".srm", ".mcr", ".mcd", ".mc", ".gme", ".vmp", ".mem", ".vgs", ".vm1", ".psv", ".mcs" };
        for (String e : ends) if (n.endsWith(e)) return true;
        return false;
    }

    // ------------------------------------------------------------------ the old card and every state, set aside together

    /**
     * The player said yes. Writes the new card through a temporary file, sets the old card (copied) and every Koudelka.* state
     * file (moved: slots, quick, resume, their pictures, .json and .ra) aside into root/"yyyy-MM-dd HH-mm-ss before import"/, puts the
     * new card in place with a rename and keeps the newest KEEP folders. Returns the folder, or null when there was nothing to set
     * aside. A failure before the rename leaves the old card where it was.
     */
    static File importCard(File card, File stateDir, File root, byte[] data, long now) throws IOException {
        if (data == null || data.length != SIZE) throw new IOException("not a card: " + (data == null ? "null" : data.length + " bytes"));
        File tmp = new File(card.getPath() + ".import");
        writeSynced(tmp, data, 0, data.length);
        File aside;
        try { aside = setAside(card, stateDir, root, now); }
        catch (IOException e) { tmp.delete(); throw e; }
        if (!tmp.renameTo(card)) {
            card.delete();
            if (!tmp.renameTo(card)) throw new IOException("could not put the new card in place");
        }
        prune(root, KEEP);
        return aside;
    }

    /** Copies the card and moves the state files into a new folder under root; returns it (null if there was nothing). */
    static File setAside(File card, File stateDir, File root, long now) throws IOException {
        List<File> states = stateFiles(stateDir);
        if (!card.isFile() && states.isEmpty()) return null;
        String base = new SimpleDateFormat("yyyy-MM-dd HH-mm-ss", Locale.US).format(new Date(now)) + " " + WHY;
        File d = new File(root, base);
        for (int k = 2; d.exists(); k++) d = new File(root, base + " " + k);
        File ds = new File(d, "states");
        if (!ds.mkdirs()) throw new IOException("no backup folder " + d);
        if (card.isFile()) copy(card, new File(d, card.getName()));
        for (File f : states) move(f, new File(ds, f.getName()));
        return d;
    }

    /** Koudelka.* .state / .jpg / .json / .part / .tmp / .ra in dir: every state, which can bring the old game back over the import. */
    static List<File> stateFiles(File dir) {
        List<File> out = new ArrayList<File>();
        File[] fs = dir == null ? null : dir.listFiles();
        if (fs == null) return out;
        Arrays.sort(fs);
        for (File f : fs) {
            String n = f.getName();
            if (!f.isFile() || !n.startsWith(STATE_PREFIX)) continue;
            for (String e : STATE_EXTS) if (n.endsWith(e)) { out.add(f); break; }
        }
        return out;
    }

    private static final Pattern ASIDE = Pattern.compile("(\\d{4}-\\d\\d-\\d\\d \\d\\d-\\d\\d-\\d\\d) " + WHY + "(?: (\\d+))?");

    /** Keeps the newest n of the set-aside folders (by their names: time, then the same second's number); nothing else is touched. */
    static void prune(File root, int n) {
        File[] all = root.listFiles();
        if (all == null) return;
        List<File> ds = new ArrayList<File>();
        for (File f : all) if (f.isDirectory() && ASIDE.matcher(f.getName()).matches()) ds.add(f);
        if (ds.size() <= n) return;
        File[] a = ds.toArray(new File[0]);
        Arrays.sort(a, new Comparator<File>() { public int compare(File x, File y) { return key(y.getName()).compareTo(key(x.getName())); } });
        for (int i = n; i < a.length; i++) deleteTree(a[i]);
    }

    private static String key(String name) {
        Matcher m = ASIDE.matcher(name);
        if (!m.matches()) return name;
        String k = m.group(2) == null ? "1" : m.group(2);
        while (k.length() < 6) k = "0" + k;
        return m.group(1) + " " + k;
    }

    // ------------------------------------------------------------------ files

    /** Writes the card through a temporary file (write, fsync, rename), so a failed write leaves the old one. */
    static void writeCard(File card, byte[] data) throws IOException {
        File tmp = new File(card.getPath() + ".import");
        writeSynced(tmp, data, 0, data.length);
        if (!tmp.renameTo(card)) {
            card.delete();
            if (!tmp.renameTo(card)) { tmp.delete(); throw new IOException("rename to " + card.getName()); }
        }
    }

    static void writeSynced(File f, byte[] b, int off, int len) throws IOException {
        FileOutputStream o = new FileOutputStream(f);
        try { o.write(b, off, len); o.flush(); o.getFD().sync(); }
        catch (IOException e) { o.close(); f.delete(); throw e; }
        o.close();
    }

    /** At most max + 1 bytes, so a caller can tell a file was too big. */
    static byte[] readAll(InputStream in, int max) throws IOException {
        ByteArrayOutputStream o = new ByteArrayOutputStream();
        byte[] buf = new byte[65536];
        try {
            int n;
            while (o.size() <= max && (n = in.read(buf, 0, Math.min(buf.length, max + 1 - o.size()))) > 0) o.write(buf, 0, n);
        } finally { in.close(); }
        return o.toByteArray();
    }

    static byte[] readAll(File f, int max) throws IOException { return readAll(new FileInputStream(f), max); }

    static void copy(File a, File b) throws IOException {
        FileInputStream in = new FileInputStream(a);
        FileOutputStream o = new FileOutputStream(b);
        try {
            byte[] buf = new byte[65536]; int n;
            while ((n = in.read(buf)) > 0) o.write(buf, 0, n);
            o.flush(); o.getFD().sync();
        } finally { in.close(); o.close(); }
        if (b.length() != a.length()) throw new IOException("short copy of " + a.getName());
    }

    /** Rename, or copy and delete when they are on different file systems (the states folder is on shared storage). */
    static void move(File a, File b) throws IOException {
        if (a.renameTo(b)) return;
        copyAndDelete(a, b);
    }

    static void copyAndDelete(File a, File b) throws IOException {
        copy(a, b);
        if (!a.delete()) throw new IOException("could not move " + a.getName());
    }

    static void deleteTree(File f) {
        File[] c = f.listFiles();
        if (c != null) for (File x : c) deleteTree(x);
        f.delete();
    }

    // ------------------------------------------------------------------ a save's title
    private static final Pattern TITLE = Pattern.compile("Koudelka/(\\d+)/(\\d+:\\d\\d:\\d\\d)(?:/(.*))?");

    /**
     * How the menu names the save whose first block is `block` (1 to 15): "SAVE 1, 18:45:12, TEMPORARY". The game's own title is in the
     * block's title frame (after "SC", its icon's kind and the number of blocks), 32 wide Shift-JIS letters: Koudelka/01/18:45:12/TEMPORARY,
     * the number in its list, the time played and what kind of save it is (a save point's has nothing there). A title of another kind,
     * or none, gives the file's name.
     */
    static String title(byte[] c, int block) {
        int at = block * BLOCK;
        String file = name(c, block);
        if (at + 68 > c.length || c[at] != 'S' || c[at + 1] != 'C') return file;
        Matcher m = TITLE.matcher(wide(c, at + 4, 64).trim());
        if (!m.matches()) return file;
        String kind = m.group(3) == null ? "" : m.group(3).trim();
        return "SAVE " + Integer.parseInt(m.group(1)) + ", " + m.group(2) + (kind.isEmpty() ? "" : ", " + kind.toUpperCase(Locale.US));
    }

    /** Shift-JIS's wide digits, letters and signs as plain ones; anything else a space. Up to n bytes, or the first 0. */
    static String wide(byte[] b, int at, int n) {
        StringBuilder s = new StringBuilder();
        for (int i = at; i < at + n && b[i] != 0; i++) {
            int x = b[i] & 255;
            if (x < 0x80) { s.append(x < 32 ? ' ' : (char) x); continue; }
            if (i + 1 >= at + n) break;
            int y = b[++i] & 255;
            if (x == 0x82 && y >= 0x4F && y <= 0x58) s.append((char) ('0' + y - 0x4F));
            else if (x == 0x82 && y >= 0x60 && y <= 0x79) s.append((char) ('A' + y - 0x60));
            else if (x == 0x82 && y >= 0x81 && y <= 0x9A) s.append((char) ('a' + y - 0x81));
            else s.append(x != 0x81 ? ' ' : y == 0x5E ? '/' : y == 0x46 ? ':' : y == 0x7C ? '-' : y == 0x44 ? '.' : ' ');
        }
        return s.toString();
    }

    // ------------------------------------------------------------------ bytes

    static int state(byte[] c, int frame) { return c[frame * FRAME] & 255; }

    /** The directory frame's file name (C string at 0x0A, as the BIOS compares it). */
    static String name(byte[] c, int frame) { return cstr(c, frame * FRAME + 0x0A, FRAME - 1 - 0x0A); }

    static String cstr(byte[] b, int at, int max) {
        StringBuilder s = new StringBuilder();
        for (int i = at; i < at + max && i < b.length && b[i] != 0; i++) s.append((char) (b[i] & 255));
        return s.toString();
    }

    /** XOR of the frame's first 127 bytes (its checksum is the 128th). */
    static int xor(byte[] c, int at) { int x = 0; for (int i = 0; i < FRAME - 1; i++) x ^= c[at + i]; return x & 255; }

    static long le(byte[] b, int at, int n) { long v = 0; for (int k = n - 1; k >= 0; k--) v = v << 8 | (b[at + k] & 255); return v; }

    private static String hex2(int v) { String h = Integer.toHexString(v).toUpperCase(Locale.US); return h.length() < 2 ? "0" + h : h; }

    private static String join(List<String> l) {
        StringBuilder s = new StringBuilder();
        for (String x : l) { if (s.length() > 0) s.append("; "); s.append(x); }
        return s.toString();
    }
}
