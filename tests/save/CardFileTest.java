package com.jack.koudelka;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.security.MessageDigest;
import java.text.SimpleDateFormat;
import java.util.Arrays;
import java.util.Date;
import java.util.Locale;
import java.util.Random;
import java.util.zip.Deflater;

/**
 * tests/save: CardFile.java (the app's own file) on the PC's JVM, Dual Playbook 16 (0.14, after Vagrant Story Dual's test, itself Tomb
 * Raider Dual 0.20's). Cards are built here byte by byte; real cards are only read. Run: bash tests/save/run.sh
 * Args: a work folder (emptied first), and optionally the folder of real cards (~/koudelka-work/saves: koudelka.1071.mcd, whose two
 * saves the game lists and loads in the driver, and koudelka.24643.mcd, a European one the USA game doesn't list).
 */
public class CardFileTest {
    static int ok, bad;
    static void check(String what, boolean c) { if (c) ok++; else bad++; System.out.println((c ? "ok   " : "FAIL ") + what); }

    // ------------------------------------------------------------------ building cards
    /** psxlink.c format_card, pointer arithmetic and all, so CardFile.blankCard is checked against the core's own blank card. */
    static byte[] formatCard() {
        byte[] d = new byte[131072]; int off = 0;
        d[off++] = 'M'; d[off++] = 'C'; off += 0x7d; d[off++] = 0x0e;
        for (int i = 0; i < 15; i++) { d[off++] = (byte) 0xa0; off += 0x07; d[off++] = (byte) 0xff; d[off++] = (byte) 0xff; off += 0x75; d[off++] = (byte) 0xa0; }
        for (int i = 0; i < 20; i++) { d[off++] = (byte) 0xff; d[off++] = (byte) 0xff; d[off++] = (byte) 0xff; d[off++] = (byte) 0xff; off += 0x04; d[off++] = (byte) 0xff; d[off++] = (byte) 0xff; off += 0x76; }
        return d;
    }
    static void fix(byte[] c, int frame) { int f = frame * 128; c[f + 127] = (byte) CardFile.xor(c, f); }
    /** A file of `blocks` blocks from directory frame `first` on (consecutive), as a BIOS writes it, with a title frame "SC". */
    static byte[] withSave(byte[] card, int first, String name, int blocks, long seed) {
        byte[] c = card.clone();
        Random r = new Random(seed);
        for (int k = 0; k < blocks; k++) {
            int fr = first + k, f = fr * 128;
            Arrays.fill(c, f, f + 128, (byte) 0);
            c[f] = (byte) (k == 0 ? 0x51 : k == blocks - 1 ? 0x53 : 0x52);
            if (k == 0) { int sz = blocks * 8192; c[f + 4] = (byte) sz; c[f + 5] = (byte) (sz >> 8); c[f + 6] = (byte) (sz >> 16); for (int i = 0; i < name.length(); i++) c[f + 10 + i] = (byte) name.charAt(i); }
            c[f + 8] = (byte) (k == blocks - 1 ? 0xff : fr); c[f + 9] = (byte) (k == blocks - 1 ? 0xff : 0);
            fix(c, fr);
            byte[] data = new byte[8192]; r.nextBytes(data);
            System.arraycopy(data, 0, c, fr * 8192, 8192);
        }
        c[first * 8192] = 'S'; c[first * 8192 + 1] = 'C'; c[first * 8192 + 2] = 0x11; c[first * 8192 + 3] = (byte) blocks;
        return c;
    }
    /** The game's save with this title in its title frame, written as the game writes it (wide Shift-JIS). */
    static byte[] titled(String title) throws Exception {
        StringBuilder w = new StringBuilder();
        for (char ch : title.toCharArray()) w.append(ch == ' ' ? '\u3000' : (char) (ch + 0xFEE0));
        byte[] c = trCard(), s = w.toString().getBytes("Shift_JIS");
        Arrays.fill(c, 8192 + 4, 8192 + 68, (byte) 0); System.arraycopy(s, 0, c, 8192 + 4, Math.min(64, s.length));
        return c;
    }
    static final String TR = CardFile.SAVE_NAME + "00001";   // the first save in the game's list (3 blocks here, to test a chain)
    static byte[] trCard() { return withSave(CardFile.blankCard(), 1, TR, 3, 7); }
    static byte[] cat(byte[] a, byte[] b) { byte[] o = Arrays.copyOf(a, a.length + b.length); System.arraycopy(b, 0, o, a.length, b.length); return o; }
    static byte[] header(String magic, int n) { byte[] h = new byte[n]; for (int i = 0; i < magic.length(); i++) h[i] = (byte) magic.charAt(i); return h; }

    /** RetroArch's RZIP as its rzip_stream writes it: "#RZIPv" + version + "#", u32 chunk size, u64 size, (u32, zlib) chunks. */
    static byte[] rzip(byte[] data, int version, int chunk) {
        ByteArrayOutputStream o = new ByteArrayOutputStream();
        o.write('#'); o.write('R'); o.write('Z'); o.write('I'); o.write('P'); o.write('v'); o.write(version); o.write('#');
        le(o, chunk, 4); le(o, data.length, 8);
        for (int at = 0; at < data.length; at += chunk) {
            Deflater d = new Deflater(6);
            d.setInput(data, at, Math.min(chunk, data.length - at)); d.finish();
            byte[] buf = new byte[chunk + 1024]; int n = d.deflate(buf); d.end();
            le(o, n, 4); o.write(buf, 0, n);
        }
        return o.toByteArray();
    }
    static void le(ByteArrayOutputStream o, long v, int n) { for (int i = 0; i < n; i++) o.write((int) (v >> (8 * i)) & 255); }
    static void le32(byte[] b, int at, int v) { for (int i = 0; i < 4; i++) b[at + i] = (byte) (v >> (8 * i)); }

    /** A PS3 .psv of one PS1 save, laid out like the user's (header 0x84: "\0VSP", type 1 at 0x3C, size 0x40, offset 0x44, name 0x64). */
    static byte[] psv(String name, byte[] data) {
        byte[] h = new byte[0x84];
        h[1] = 'V'; h[2] = 'S'; h[3] = 'P';
        le32(h, 0x38, 0x14); le32(h, 0x3C, 1); le32(h, 0x40, data.length); le32(h, 0x44, 0x84); le32(h, 0x48, 0x200);
        le32(h, 0x5C, 0x2000); le32(h, 0x60, 0x9003);
        for (int i = 0; i < name.length(); i++) h[0x64 + i] = (byte) name.charAt(i);
        return cat(h, data);
    }

    static String md5(byte[] b) throws Exception {
        byte[] d = MessageDigest.getInstance("MD5").digest(b);
        StringBuilder s = new StringBuilder(); for (byte x : d) s.append(String.format("%02x", x)); return s.toString();
    }
    static String md5(File f) throws Exception { return f.isFile() ? md5(CardFile.readAll(f, 1 << 24)) : "none"; }
    static void put(File f, byte[] b) throws Exception { f.getParentFile().mkdirs(); FileOutputStream o = new FileOutputStream(f); o.write(b); o.close(); }
    static boolean is(CardFile.Parsed p, String err) { return err == null ? p.error == null && p.card != null : err.equals(p.error) && p.card == null; }
    static String say(CardFile.Parsed p) { return (p.error == null ? "taken" : p.error) + " (" + p.note + ")"; }

    public static void main(String[] a) throws Exception {
        File w = new File(a[0]);
        File real = a.length > 1 ? new File(a[1]) : null;

        // ---------------------------------------------------------------- the card format
        check("blankCard is the core's own blank card (psxlink.c format_card)", Arrays.equals(CardFile.blankCard(), formatCard()));
        byte[] trc = trCard();
        CardFile.Parsed p = CardFile.parse(trc);
        check("a formatted card with the game's save: " + say(p), is(p, null) && Arrays.equals(p.card, trc) && p.slot == 1);
        byte[] at9 = withSave(withSave(CardFile.blankCard(), 1, "BASCUS-94163FF7-S01", 1, 1), 9, TR, 1, 2);
        p = CardFile.parse(at9);
        check("the save in block 9 after another game's: " + say(p), is(p, null) && p.slot == 9 && p.saves.size() == 2);
        byte[] five = CardFile.blankCard();
        for (int i = 0; i < 5; i++) five = withSave(five, 1 + 3 * i, CardFile.SAVE_NAME + "0000" + (i + 1), 3, 20 + i);
        p = CardFile.parse(five);
        check("a full card, files 1 to 5 (15 blocks): " + say(p), is(p, null) && p.games == 5 && p.intact == 5 && p.slot == 1);
        p = CardFile.parse(withSave(CardFile.blankCard(), 3, TR, 2, 3));
        check("a 2-block file (0x51, 0x53) is followed: " + say(p), is(p, null));
        p = CardFile.parse(withSave(CardFile.blankCard(), 3, TR, 5, 3));
        check("a 5-block file (0x51, 0x52 x3, 0x53): " + say(p), is(p, null));

        // how the menu names a save (its title frame: 32 wide Shift-JIS letters)
        check("a save's title: number, time, kind: " + CardFile.title(titled("Koudelka/01/18:45:12/TEMPORARY"), 1), CardFile.title(titled("Koudelka/01/18:45:12/TEMPORARY"), 1).equals("SAVE 1, 18:45:12, TEMPORARY"));
        check("a save point's has no kind", CardFile.title(titled("Koudelka/02/18:17:25 "), 1).equals("SAVE 2, 18:17:25"));
        check("a tenth save, over 100 hours", CardFile.title(titled("Koudelka/10/100:00:59"), 1).equals("SAVE 10, 100:00:59"));
        check("a title of another kind gives the file's name", CardFile.title(titled("Koudelka demo"), 1).equals(TR));
        check("a block with no title frame gives the file's name", CardFile.title(trc, 1).equals(TR));
        byte[] odd = titled("Koudelka/01/18:45:12"); for (int i = 4; i < 68; i++) odd[8192 + i] = (byte) 0x82;
        check("a spoilt title gives the file's name", CardFile.title(odd, 1).equals(TR));

        // what is refused
        p = CardFile.parse(new byte[0]);
        check("an empty file: " + say(p), is(p, CardFile.EMPTY));
        p = CardFile.parse(withSave(CardFile.blankCard(), 1, "BASCUS-94163FF7-S01", 1, 1));
        check("a card with another game only: " + say(p), is(p, CardFile.NO_SAVE) && p.note.contains("BASCUS-94163FF7-S01"));
        p = CardFile.parse(CardFile.blankCard());
        check("a blank formatted card: " + say(p), is(p, CardFile.NO_SAVE));
        p = CardFile.parse(new byte[131072]);
        check("128 KB of 00 (never formatted): " + say(p), is(p, CardFile.NOT_CARD));
        byte[] ff = new byte[131072]; Arrays.fill(ff, (byte) 0xff);
        p = CardFile.parse(ff);
        check("128 KB of FF: " + say(p), is(p, CardFile.NOT_CARD));
        byte[] rnd = new byte[131072]; new Random(5).nextBytes(rnd);
        p = CardFile.parse(rnd);
        check("128 KB of random bytes: " + say(p), is(p, CardFile.NOT_CARD));
        byte[] shifted = cat(new byte[] { 0 }, Arrays.copyOf(trc, 131071));
        p = CardFile.parse(shifted);
        check("the card shifted by a byte: " + say(p), is(p, CardFile.NOT_CARD));
        // names: the files the USA release writes (BASLUS-01051KDL and five digits, whatever disc saved)
        boolean digits = true;
        for (String d : new String[] { "00000", "00002", "00015", "99999" }) digits &= is(CardFile.parse(withSave(CardFile.blankCard(), 1, CardFile.SAVE_NAME + d, 3, d.hashCode())), null);
        check("files KDL00000 to KDL99999 all taken", digits);
        p = CardFile.parse(withSave(CardFile.blankCard(), 1, TR + "X", 3, 1));
        check("a longer name (" + TR + "X): " + say(p), is(p, CardFile.NO_SAVE));
        p = CardFile.parse(withSave(CardFile.blankCard(), 1, CardFile.SAVE_NAME, 3, 1));
        check("the name with no number: " + say(p), is(p, CardFile.NO_SAVE));
        p = CardFile.parse(withSave(CardFile.blankCard(), 1, "BASLUS-01051", 3, 1));
        check("the serial alone: " + say(p), is(p, CardFile.NO_SAVE));
        p = CardFile.parse(withSave(CardFile.blankCard(), 1, "BESLES-99999KDL00001", 3, 1));
        check("another serial with KDL00001: " + say(p), is(p, CardFile.NO_SAVE));
        p = CardFile.parse(withSave(CardFile.blankCard(), 1, "BASLUS-01100KDL00001", 3, 1));
        check("Disc 2's serial (the game always saves under Disc 1's): " + say(p), is(p, CardFile.NO_SAVE));
        p = CardFile.parse(withSave(withSave(CardFile.blankCard(), 1, "BASCUS-94163FF7-S01", 1, 1), 2, "BESLES-02901KDL00001", 3, 1));
        check("a European Koudelka save: " + say(p), is(p, CardFile.EUROPEAN));
        p = CardFile.parse(withSave(withSave(CardFile.blankCard(), 1, "BESLES-02901KDL00001", 1, 1), 2, TR, 3, 1));
        check("a European one beside a USA one: " + say(p), is(p, null) && p.slot == 2 && p.games == 1);
        byte[] del = trCard(); del[128] = (byte) 0xa1; fix(del, 1);
        p = CardFile.parse(del);
        check("the game's save deleted (A1): " + say(p), is(p, CardFile.NO_SAVE));
        // the game's own file damaged
        byte[] chk = trCard(); chk[128 + 127] ^= 1;
        p = CardFile.parse(chk);
        check("its directory frame's checksum off: " + say(p), is(p, CardFile.DAMAGED));
        byte[] nosc = trCard(); nosc[8192] = 0; nosc[8193] = 0;
        p = CardFile.parse(nosc);
        check("its block without the title frame (SC): " + say(p), is(p, CardFile.DAMAGED));
        byte[] two = withSave(CardFile.blankCard(), 3, TR, 3, 4);
        byte[] c1 = two.clone(); c1[4 * 128 + 8] = (byte) 0xff; c1[4 * 128 + 9] = (byte) 0xff; fix(c1, 4);
        p = CardFile.parse(c1);
        check("its chain stops on a middle block (0x52): " + say(p), is(p, CardFile.DAMAGED));
        byte[] c2 = two.clone(); c2[4 * 128 + 8] = 2; fix(c2, 4);
        p = CardFile.parse(c2);
        check("its chain loops back: " + say(p), is(p, CardFile.DAMAGED));
        byte[] c3 = two.clone(); c3[3 * 128 + 8] = 15; fix(c3, 3);
        p = CardFile.parse(c3);
        check("its chain points past block 15: " + say(p), is(p, CardFile.DAMAGED));
        byte[] c4 = two.clone(); c4[5 * 128 + 127] ^= 0x40;
        p = CardFile.parse(c4);
        check("its last block's checksum off: " + say(p), is(p, CardFile.DAMAGED));
        byte[] c5 = two.clone(); c5[4 * 128] = (byte) 0xa0; fix(c5, 4);
        p = CardFile.parse(c5);
        check("its chain runs into a free block: " + say(p), is(p, CardFile.DAMAGED));
        // several files: the game lists them all, so one intact file is enough; the damaged ones go to the note
        String second2 = CardFile.SAVE_NAME + "00002";
        byte[] first = withSave(withSave(CardFile.blankCard(), 1, TR, 3, 1), 4, second2, 3, 2); first[128 + 127] ^= 1;
        p = CardFile.parse(first);
        check("file 1 damaged, file 2 intact: taken, file 2 named: " + say(p), is(p, null) && p.slot == 4 && p.games == 2 && p.intact == 1
                && p.note.contains(TR + " in block 1"));
        byte[] both = first.clone(); both[4 * 8192] = 0;
        p = CardFile.parse(both);
        check("both files damaged: " + say(p), is(p, CardFile.DAMAGED) && p.games == 2 && p.intact == 0);

        // what the game never reads is no reason to refuse (ch16 trap 2): seen in real cards
        byte[] wa = trCard(); wa[127] = 0x0f;
        p = CardFile.parse(wa);
        check("header frame checksum 0F, as 4 Wild Arms .gme have it: " + say(p), is(p, null) && p.note.contains("header checksum"));
        byte[] dx = trCard(); for (int i = 4; i <= 15; i++) Arrays.fill(dx, i * 128, i * 128 + 128, (byte) 0);   // the file is 1-3
        p = CardFile.parse(dx);
        check("directory frames left 00, as 21 DexDrive .gme have them: " + say(p), is(p, null) && p.note.contains("state 00"));
        byte[] hle = withSave(withSave(CardFile.blankCard(), 1, TR, 3, 1), 4, "BASLUS-00664", 2, 2);
        hle[4 * 128] = (byte) 0xa1;    // pcsx_rearmed's built-in BIOS deletes so: A1, checksum not fixed, the 0x53 left behind
        p = CardFile.parse(hle);
        check("another file deleted by the built-in BIOS (stale checksum, 0x53 left): " + say(p), is(p, null) && p.note.contains("frame 4 checksum"));
        byte[] stale = trCard(); for (int i = 0; i < 6; i++) stale[2 * 128 + 10 + i] = (byte) "BASCUS".charAt(i); fix(stale, 2);
        p = CardFile.parse(stale);
        check("a middle block with another game's old name in it: " + say(p), is(p, null));
        byte[] junk = trCard(); for (int i = 4; i <= 15; i++) { junk[i * 128] = 0x52; junk[i * 128 + 127] = 0x33; }
        p = CardFile.parse(junk);
        check("other frames full of nonsense, the game's file sound: " + say(p), is(p, null));

        // ---------------------------------------------------------------- sizes and headers
        p = CardFile.parse(new byte[8192]);
        check("8 KB: " + say(p), is(p, CardFile.NOT_CARD) && p.note.startsWith("8192 bytes"));
        p = CardFile.parse(Arrays.copyOf(trc, 131071));
        check("one byte short: " + say(p), is(p, CardFile.NOT_CARD));
        p = CardFile.parse(Arrays.copyOf(trc, 131072 + 48));
        check("48 extra bytes left out: " + say(p), is(p, null) && Arrays.equals(p.card, trc) && p.note.contains("48 extra"));
        p = CardFile.parse(Arrays.copyOf(trc, 131072 + 64));
        check("64 extra bytes left out (raw card, not a header): " + say(p), is(p, null) && Arrays.equals(p.card, trc) && p.note.contains("64 extra"));
        p = CardFile.parse(Arrays.copyOf(trc, 131072 + 65));
        check("65 extra bytes: " + say(p), is(p, CardFile.NOT_CARD));
        p = CardFile.parse(cat(header("VgsM", 64), trc));
        check("64-byte header (VGS .mem): " + say(p), is(p, null) && Arrays.equals(p.card, trc) && p.note.contains("64-byte header"));
        p = CardFile.parse(cat(header("\0PMV", 128), trc));
        check("128-byte header (PSP .vmp): " + say(p), is(p, null) && Arrays.equals(p.card, trc));
        byte[] gme = cat(header("123-456-STD", 3904), trc);
        p = CardFile.parse(gme);
        check(".gme (3904-byte header): " + say(p), is(p, null) && Arrays.equals(p.card, trc) && p.note.contains("3904-byte header"));
        p = CardFile.parse(Arrays.copyOf(gme, gme.length + 64));
        check(".gme with 64 extra bytes: " + say(p), is(p, null) && Arrays.equals(p.card, trc));
        p = CardFile.parse(Arrays.copyOf(gme, gme.length + 65));
        check(".gme with 65 extra bytes: " + say(p), is(p, CardFile.NOT_CARD));
        p = CardFile.parse(cat(header("123-456-STD", 3904), new byte[131072]));
        check(".gme holding no formatted card: " + say(p), is(p, CardFile.NOT_CARD));

        // ---------------------------------------------------------------- RetroArch's RZIP
        byte[] rz = rzip(trc, 1, 131072);
        p = CardFile.parse(rz);
        check("RZIP v1 (SAVERAM COMPRESSION), " + rz.length + " bytes: " + say(p), is(p, null) && Arrays.equals(p.card, trc) && p.note.contains("RZIP"));
        p = CardFile.parse(rzip(trc, 1, 4096));
        check("RZIP v1 in 4 KB chunks", is(p, null) && Arrays.equals(p.card, trc));
        p = CardFile.parse(rzip(Arrays.copyOf(trc, 131072 + 20), 1, 131072));
        check("RZIP v1 with a footer: " + say(p), is(p, null) && Arrays.equals(p.card, trc) && p.note.contains("20 extra"));
        p = CardFile.parse(rzip(gme, 1, 131072));
        check("RZIP v1 of a .gme", is(p, null) && Arrays.equals(p.card, trc));
        p = CardFile.parse(rzip(trc, 2, 131072));
        check("RZIP v2 (zstd): " + say(p), is(p, CardFile.RZIP_V2));
        p = CardFile.parse(Arrays.copyOf(rz, rz.length - 10));
        check("RZIP cut short: " + say(p), is(p, CardFile.RZIP_BAD));
        byte[] rzSmall = rzip(trc, 1, 4096);
        p = CardFile.parse(Arrays.copyOf(rzSmall, rzSmall.length / 2));
        check("RZIP in chunks, cut in half: " + say(p), is(p, CardFile.RZIP_BAD));
        byte[] dmg = rz.clone(); for (int i = 30; i < 60; i++) dmg[i] ^= 0x5A;
        p = CardFile.parse(dmg);
        check("RZIP with damaged data: " + say(p), is(p, CardFile.RZIP_BAD));
        byte[] huge = rz.clone(); huge[19] = 0x7f;
        p = CardFile.parse(huge);
        check("RZIP claiming an absurd size: " + say(p), is(p, CardFile.RZIP_BAD));
        p = CardFile.parse(rzip(new byte[32768], 1, 131072));
        check("RZIP of a 32 KB cartridge save: " + say(p), is(p, CardFile.NOT_CARD));
        p = CardFile.parse(rzip(CardFile.blankCard(), 1, 131072));
        check("RZIP of a blank card: " + say(p), is(p, CardFile.NO_SAVE));

        // ---------------------------------------------------------------- single saves (.psv, .mcs) put on a new card
        byte[] blk = Arrays.copyOfRange(trc, 8192, 4 * 8192);
        p = CardFile.parse(psv(TR, blk));
        check("PS3 .psv of the game's save (3 blocks): " + say(p), is(p, null) && p.slot == 1 && Arrays.equals(p.card, trc));
        p = CardFile.parse(psv("BASCUS-94163FF7-S01", blk));
        check(".psv of another game: " + say(p), is(p, CardFile.NO_SAVE));
        byte[] badPsv = psv(TR, blk); le32(badPsv, 0x40, 9000);
        p = CardFile.parse(badPsv);
        check(".psv with a size that isn't whole blocks: " + say(p), is(p, CardFile.NOT_CARD));
        byte[] mcs = cat(Arrays.copyOfRange(trc, 128, 256), blk);   // frame 1 and the 3 blocks
        p = CardFile.parse(mcs);
        check(".mcs of the game's save: " + say(p), is(p, null) && Arrays.equals(p.card, trc));
        byte[] two3 = withSave(CardFile.blankCard(), 6, TR, 2, 9);
        byte[] mcs2 = cat(Arrays.copyOfRange(two3, 6 * 128, 7 * 128), Arrays.copyOfRange(two3, 6 * 8192, 8 * 8192));
        p = CardFile.parse(mcs2);
        check(".mcs of 2 blocks (re-linked from block 1): " + say(p), is(p, null) && p.card[128] == 0x51 && p.card[256] == 0x53 && p.card[128 + 8] == 1
                && Arrays.equals(Arrays.copyOfRange(p.card, 8192, 3 * 8192), Arrays.copyOfRange(two3, 6 * 8192, 8 * 8192)));

        // ---------------------------------------------------------------- messages fit the menu (one line, about 28 letters)
        boolean fit = true; int longest = 0;
        for (String m : CardFile.MESSAGES) { fit &= m.length() <= 28 && m.matches("[A-Z0-9 .,'?!-]+"); longest = Math.max(longest, m.length()); }
        check("every message fits one line of the menu (longest " + longest + " letters)", fit);

        // ---------------------------------------------------------------- the exported file's name
        String[][] names = {
            { "/storage/emulated/0/Koudelka/Koudelka (USA) (Disc 1).chd", "Koudelka (USA) (Disc 1).srm" },
            { "Koudelka (USA) (Disc 1).cue", "Koudelka (USA) (Disc 1).srm" },
            { "Koudelka (USA) (Disc 1) (Track 1).bin", "Koudelka (USA) (Disc 1).srm" },
            { "Koudelka [NTSC-U] [SLUS-01051].bin", "Koudelka [NTSC-U] [SLUS-01051].srm" },
            { "k1.chd", "k1.srm" }, { "Koudelka.m3u", "Koudelka.srm" }, { "Koudelka.PBP", "Koudelka.srm" },
            { "msf:73883", CardFile.DEFAULT_NAME }, { null, CardFile.DEFAULT_NAME }, { "", CardFile.DEFAULT_NAME },
            { "disc", CardFile.DEFAULT_NAME }, { ".cue", CardFile.DEFAULT_NAME }, { "/sdcard/x/", CardFile.DEFAULT_NAME } };
        boolean nm = true;
        for (String[] n : names) { String got = CardFile.exportName(n[0]); if (!got.equals(n[1])) { nm = false; System.out.println("     " + n[0] + " -> " + got + ", wanted " + n[1]); } }
        check("export names (" + names.length + "), default " + CardFile.DEFAULT_NAME, nm && CardFile.DEFAULT_NAME.equals("Koudelka (USA).srm"));
        check("the menu's file list: cards, .gme, .psv, .mcs, an RZIP .srm; not a disc or a BIOS",
                CardFile.listable("x.bin", 131072) && CardFile.listable("x.gme", 134976) && CardFile.listable("x.psv", 8324)
                && CardFile.listable("x.mcs", 8320) && CardFile.listable("x.srm", 3170) && !CardFile.listable("x.bin", 600000000L)
                && !CardFile.listable("scph1001.bin", 524288) && !CardFile.listable("x.cue", 3686) && !CardFile.listable("x.srm", 0));

        // ---------------------------------------------------------------- set aside: the old card and every state go together
        CardFile.deleteTree(w); w.mkdirs();
        File saves = new File(w, "Koudelka/saves"), states = new File(w, "Koudelka/states"), root = new File(w, "files/" + CardFile.BACKUPS);
        File card = new File(saves, "Koudelka.srm");
        byte[] old = withSave(CardFile.blankCard(), 1, TR, 1, 99);          // "the player's own card"
        put(card, old);
        String[] sts = { "Koudelka.slot1.state", "Koudelka.slot1.jpg", "Koudelka.slot1.state.ra", "Koudelka.slot2.state",
                "Koudelka.slot2.jpg", "Koudelka.slot3.state", "Koudelka.slot4.state", "Koudelka.slot4.jpg", "Koudelka.slot4.state.ra",
                "Koudelka.quick.state", "Koudelka.quick.jpg", "Koudelka.quick.state.ra", "Koudelka.resume.state",
                "Koudelka.resume.json", "Koudelka.resume.state.ra", "Koudelka.resume.state.part", "Koudelka.slot3.state.tmp" };
        String[] stays = { "README.txt", "Xenogears.slot1.state", "Koudelka.notes.txt" };
        Random r = new Random(11);
        String[] before = new String[sts.length];
        for (int i = 0; i < sts.length; i++) { byte[] b = new byte[1000 + r.nextInt(50000)]; r.nextBytes(b); put(new File(states, sts[i]), b); before[i] = md5(b); }
        for (String s : stays) put(new File(states, s), new byte[] { 1, 2, 3 });
        String oldMd5 = md5(old);
        long t0 = 1765300000000L;
        String stamp = new SimpleDateFormat("yyyy-MM-dd HH-mm-ss", Locale.US).format(new Date(t0)) + " before import";
        byte[] imp = CardFile.parse(trc).card;
        File aside = CardFile.importCard(card, states, root, imp, t0);
        check("set aside into files/save-backups/" + (aside == null ? "null" : aside.getName()), aside != null && aside.getName().equals(stamp) && aside.getParentFile().equals(root));
        check("the new card is in place, no temporary file left", md5(card).equals(md5(trc)) && !new File(card.getPath() + ".import").exists() && saves.list().length == 1);
        boolean same = md5(new File(aside, "Koudelka.srm")).equals(oldMd5);
        for (int i = 0; i < sts.length; i++) same &= md5(new File(aside, "states/" + sts[i])).equals(before[i]);
        check("the old card and all " + sts.length + " state files kept byte for byte", same);
        boolean gone = true; for (String s : sts) gone &= !new File(states, s).exists();
        check("no state of the game left (CONTINUE and the slots can't bring the old card back)", gone);
        boolean kept = true; for (String s : stays) kept &= new File(states, s).isFile() && !new File(aside, "states/" + s).exists();
        check("other files in the states folder left alone", kept);

        put(new File(states, "Koudelka.resume.state"), new byte[] { 4, 5, 6 });   // played a little after the import
        File second = CardFile.importCard(card, states, root, old, t0 + 60000);
        check("a second import keeps the first folder untouched", md5(new File(aside, "Koudelka.srm")).equals(oldMd5)
                && md5(new File(second, "Koudelka.srm")).equals(md5(trc)) && new File(second, "states/Koudelka.resume.state").length() == 3
                && md5(card).equals(oldMd5));
        File same1 = CardFile.importCard(card, states, root, trc, t0 + 60000);
        File same2 = CardFile.importCard(card, states, root, old, t0 + 60500);
        check("two more imports in the same second: their own folders (" + same1.getName().substring(20) + ", " + same2.getName().substring(20) + ")",
                same1.getName().endsWith(" before import 2") && same2.getName().endsWith(" before import 3"));
        String[] left = root.list(); Arrays.sort(left);
        check("only the newest 3 kept: " + Arrays.toString(left), left.length == 3 && !new File(root, stamp).exists() && same2.isDirectory());

        // nothing to set aside: the card is still written, no folder made
        File e1 = new File(w, "empty"), eCard = new File(e1, "saves/Koudelka.srm"), eStates = new File(e1, "states"), eRoot = new File(e1, "b");
        eCard.getParentFile().mkdirs(); eStates.mkdirs();
        File none = CardFile.importCard(eCard, eStates, eRoot, trc, t0);
        check("a first import with no card and no states: no folder, the card written", none == null && !eRoot.exists() && md5(eCard).equals(md5(trc)));
        // a wrong card is refused before anything moves
        put(new File(eStates, "Koudelka.slot1.state"), new byte[] { 9 });
        boolean threw = false;
        try { CardFile.importCard(eCard, eStates, eRoot, new byte[100], t0); } catch (java.io.IOException x) { threw = true; }
        check("importCard refuses 100 bytes and changes nothing", threw && md5(eCard).equals(md5(trc)) && new File(eStates, "Koudelka.slot1.state").isFile() && !eRoot.exists());

        // prune: by name (time, then the same second's number), and nothing but its own folders
        File pr = new File(w, "prune");
        String[] ds = { "2026-12-01 10-00-00 before import", "2026-12-01 10-00-00 before import 2", "2026-12-01 10-00-00 before import 10",
                "2026-12-02 09-00-00 before import", "2026-11-30 23-59-59 before import", "keep me", "2026-12-09 10-00-00 something else" };
        for (String d : ds) new File(pr, d).mkdirs();
        put(new File(pr, "2026-12-01 10-00-00 before import 10/Koudelka.srm"), new byte[] { 1 });
        put(new File(pr, "note.txt"), new byte[] { 1 });
        CardFile.prune(pr, 3);
        String[] pl = pr.list(); Arrays.sort(pl);
        check("prune keeps the newest 3 (10 after 2 in one second) and nothing else is touched: " + Arrays.toString(pl), pl.length == 6
                && new File(pr, "2026-12-02 09-00-00 before import").isDirectory() && new File(pr, "2026-12-01 10-00-00 before import 10").isDirectory()
                && new File(pr, "2026-12-01 10-00-00 before import 2").isDirectory() && new File(pr, "keep me").isDirectory()
                && new File(pr, "2026-12-09 10-00-00 something else").isDirectory() && new File(pr, "note.txt").isFile());

        // the move across file systems (states on shared storage, backups in the app's files): copy, sync, delete
        File mv = new File(w, "mv/a.state"), mvTo = new File(w, "mv/b/a.state");
        byte[] mvb = new byte[300000]; r.nextBytes(mvb); put(mv, mvb); mvTo.getParentFile().mkdirs();
        CardFile.copyAndDelete(mv, mvTo);
        check("copy-and-delete moves a state byte for byte", !mv.exists() && md5(mvTo).equals(md5(mvb)));
        CardFile.writeCard(new File(w, "w.srm"), trc);
        check("writeCard: written whole, no temporary file", md5(new File(w, "w.srm")).equals(md5(trc)) && !new File(w, "w.srm.import").exists());

        // ---------------------------------------------------------------- real cards (read from a scratch copy)
        if (real != null && real.isDirectory()) {
            // name, USA saves on it, how many of them intact, and what the import says
            Object[][] want = { { "koudelka.1071.mcd", 2, 2, null }, { "koudelka.24643.mcd", 0, 0, CardFile.EUROPEAN } };
            int seen = 0;
            for (Object[] t : want) {
                File f = new File(real, (String) t[0]);
                if (!f.isFile()) { System.out.println("skip " + t[0] + " (not there)"); continue; }
                seen++;
                byte[] b = CardFile.readAll(f, CardFile.MAX_READ);
                p = CardFile.parse(b);
                boolean good = is(p, (String) t[3]) && p.games == (Integer) t[1] && p.intact == (Integer) t[2];
                if (t[3] == null) good &= Arrays.equals(p.card, b);
                check("real: " + t[0] + ": " + say(p), good);
                if (t[3] != null) continue;
                StringBuilder titles = new StringBuilder();
                for (int k = 1; k <= 15; k++) if ((b[k * 128] & 255) == 0x51) titles.append(CardFile.title(b, k)).append("; ");
                check("real: its saves' titles read: " + titles, titles.toString().matches("(SAVE \\d+, \\d+:\\d\\d:\\d\\d(, [A-Z]+)?; )+"));
                CardFile.Parsed q = CardFile.parse(rzip(b, 1, 131072));
                check("real: the same through RZIP v1", is(q, null) && Arrays.equals(q.card, b));
                q = CardFile.parse(cat(header("123-456-STD", 3904), b));
                check("real: the same as a .gme", is(q, null) && Arrays.equals(q.card, b));
                int one = p.slot, n = 1;                       // the first save's own blocks, in its chain's order
                ByteArrayOutputStream file = new ByteArrayOutputStream();
                for (int at = one; ; n++) { file.write(b, at * 8192, 8192); int next = (b[at * 128 + 8] & 255) | (b[at * 128 + 9] & 255) << 8; if (next == 0xFFFF) break; at = next + 1; }
                q = CardFile.parse(psv(CardFile.name(b, one), file.toByteArray()));
                check("real: its first save (" + n + (n == 1 ? " block" : " blocks") + ") as a .psv, put on a new card: " + say(q), is(q, null) && q.slot == 1
                        && Arrays.equals(Arrays.copyOfRange(q.card, 8192, 8192 + file.size()), file.toByteArray()));
                byte[] bc = b.clone(); bc[one * 128 + 127] ^= 1;
                q = CardFile.parse(bc);
                check("real: with its first save's checksum off the second still counts: " + say(q), is(q, null) && q.intact == 1);
                for (int k = 1; k <= 15; k++) if ((bc[k * 128] & 255) == 0x51) bc[k * 128 + 127] = (byte) (CardFile.xor(bc, k * 128) ^ 1);
                check("real: with both off: " + CardFile.parse(bc).error, is(CardFile.parse(bc), CardFile.DAMAGED));
            }
            check("real cards read: " + seen + " of " + want.length, seen == want.length);
        }

        System.out.println(ok + " ok, " + bad + " failed");
        System.exit(bad == 0 ? 0 : 1);
    }
}
