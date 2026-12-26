package com.jack.koudelka;

import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;

/** DiscFile on made-up files (0.19; Xenogears Dual's test, with lists that name a whole path): which file has the disc's sectors. Run by tests/disc_file/run.sh. */
public class DiscFileTest {
    static int fails = 0, n = 0;
    static File dir;
    static File put(String name, String text) throws Exception {
        File f = new File(dir, name); f.getParentFile().mkdirs();
        Files.write(f.toPath(), text.getBytes(StandardCharsets.UTF_8));
        return f;
    }
    static void check(String name, File in, File want) {
        File got = DiscFile.data(in);
        boolean ok = got.equals(want); n++;
        if (!ok) fails++;
        System.out.println((ok ? "PASS " : "FAIL ") + name + (ok ? "" : "  got " + got + " want " + want));
    }
    static void del(File f) { File[] l = f.listFiles(); if (l != null) for (File g : l) del(g); f.delete(); }

    public static void main(String[] a) throws Exception {
        dir = Files.createTempDirectory("discfile").toFile();
        try { all(); } finally { del(dir); }
        System.out.println(fails == 0 ? "ALL PASS (" + n + ")" : fails + " FAILED of " + n);
        System.exit(fails == 0 ? 0 : 1);
    }
    static void all() throws Exception {
        File bin = put("Koudelka (USA) (Disc 1).bin", "sectors"), chd = put("Koudelka.chd", "sectors"), pbp = put("Koudelka.pbp", "sectors"), plain = put("plain.bin", "sectors");
        check("a .bin is itself", bin, bin);
        check("a .chd is itself", chd, chd);
        check("a .pbp can't be followed, so it's itself", pbp, pbp);
        check("a .cue with a quoted name", put("a.cue", "FILE \"Koudelka (USA) (Disc 1).bin\" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n"), bin);
        check("a .cue with no quotes", put("b.cue", "file plain.bin binary\n  TRACK 01 MODE2/2352\n"), plain);
        check("the first FILE of several", put("c.cue", "FILE \"plain.bin\" BINARY\n  TRACK 01 MODE2/2352\nFILE \"track2.bin\" BINARY\n  TRACK 02 AUDIO\n"), plain);
        check("a byte-order mark in front", put("bom.cue", "\uFEFFFILE \"plain.bin\" BINARY\n"), plain);
        check("other capitals than the file's", put("d.cue", "FILE \"PLAIN.BIN\" BINARY\n"), plain);
        check("a Windows path in the .cue", put("e.cue", "FILE \"C:\\Games\\PSX\\plain.bin\" BINARY\n"), plain);
        File sub = put("disc/inner.bin", "sectors");
        check("a sub-folder in the .cue", put("f.cue", "FILE \"disc/inner.bin\" BINARY\n"), sub);
        File missing = put("g.cue", "FILE \"gone.bin\" BINARY\n");
        check("a .cue whose .bin is gone stays the .cue, so the reader can say so", missing, missing);
        File empty = put("h.cue", "REM nothing here\n");
        check("a .cue with no FILE stays the .cue", empty, empty);
        check("an .m3u to a .cue to a .bin", put("i.m3u", "# Koudelka\n\na.cue\nh.cue\n"), bin);
        check("an .m3u straight to a .chd", put("j.m3u", "Koudelka.chd\n"), chd);
        File gone = put("k.m3u", "not there.cue\n");
        check("an .m3u to nothing stays the .m3u", gone, gone);
        File self = put("l.m3u", "l.m3u\n");
        check("an .m3u pointing at itself stops", self, self);
        File img = put("Clone.img", "sectors");
        check("a .ccd to its .img", put("Clone.ccd", "[CloneCD]\nVersion=3\n"), img);
        File lone = put("Lone.ccd", "[CloneCD]\n");
        check("a .ccd with no .img stays the .ccd", lone, lone);
        File no = new File(dir, "nothing.cue");
        check("a file that isn't there comes back as it was", no, no);
        // a whole path in a list: a disc on a card, its list on the device (0.19)
        File far = put("card/psx/Koudelka (USA) (Disc 1).chd", "sectors"), list = put("m.m3u", far.getPath() + "\r\n"), cue = put("card/psx/one.cue", "FILE \"Koudelka (USA) (Disc 1).chd\" BINARY\n");
        check("an .m3u with a whole path", list, far);
        check("one to a .cue somewhere else, and on from there", put("n.m3u", cue.getPath() + "\n"), far);
        check("a .cue with a whole path", put("o.cue", "FILE \"" + far.getPath() + "\" BINARY\n"), far);
        far.renameTo(new File(dir, "card/psx/away"));
        check("the disc of that list gone: the list, which is still there", list, list);
    }
}
