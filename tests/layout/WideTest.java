package com.jack.koudelka;

/**
 * WidePick.java on the PC (0.25, PICTURE > WIDESCREEN): bash tests/layout/run.sh
 * How many of the game's columns each screen has room for, how wide the picture is with them, and, over every size there can be, that it covers the
 * pane or has all the columns there are, and never reaches past its edges by more than a column.
 */
public class WideTest {
    static int pass, fail;
    static void check(boolean ok, String msg) { if (ok) { pass++; System.out.println("PASS " + msg); } else { fail++; System.out.println("FAIL " + msg); } }
    /** how tall the picture is there, as GameView.fit has it for 240 lines and a 4:3 shape */
    static int tall(int w, int h, boolean whole) { int t = Math.min(h, Math.round(w * 3 / 4f)); return whole && t >= 240 ? t - t % 240 : t; }

    public static void main(String[] a) {
        int[][] s = { { 1920, 1080, 428, 1926 }, { 1280, 720, 428, 1284 }, { 960, 640, 360, 960 }, { 1280, 800, 384, 1280 }, { 2400, 1080, 432, 1944 }, { 2340, 1080, 432, 1944 }, { 2160, 1440, 360, 2160 },
                      { 1280, 960, 0, 0 }, { 1024, 768, 0, 0 }, { 640, 480, 0, 0 }, { 1240, 1080, 0, 0 }, { 720, 720, 0, 0 }, { 1080, 2340, 0, 0 }, { 480, 640, 0, 0 }, { 1350, 1800, 0, 0 } };
        for (int[] q : s) {
            int n = WidePick.columns(q[0], q[1], false);
            check(n == q[2] && (n == 0 || WidePick.across(tall(q[0], q[1], false), n - WidePick.OWN) == q[3]), q[0] + " x " + q[1] + ": " + (q[2] == 0 ? "no room for it" : q[2] + " columns, " + q[3] + " dots wide"));
        }
        int n = WidePick.columns(1920, 1080, true); check(n == 432 && WidePick.across(960, n - 320) == 1728, "INTEGER SCALING, 1920 x 1080: 432 columns of four dots");
        n = WidePick.columns(1280, 720, true); check(n == 428 && WidePick.across(720, n - 320) == 1284, "INTEGER SCALING, 1280 x 720, three times 240 lines: as without it");
        n = WidePick.columns(960, 640, true); check(n == 432 && WidePick.across(480, n - 320) == 864, "INTEGER SCALING, 960 x 640: twice the dots, so 432 columns");
        n = WidePick.columns(300, 200, true); check(n == 360, "INTEGER SCALING on less than 240 lines: as without it");
        check(WidePick.columns(0, 0, false) == 0 && WidePick.columns(-5, 400, false) == 0 && WidePick.columns(400, 0, true) == 0, "a pane that has no size yet: none");
        check(WidePick.columns(1400, 1000, false) == 336 && WidePick.columns(1380, 1000, false) == 0, "from about 7:5 on");
        int odd = 0, bare = 0, out = 0, sizes = 0; String e = "";
        for (int w = 200; w < 4200; w += 7) for (int h = 150; h < 2600; h += 11) for (int k = 0; k < 2; k++) {
            int c = WidePick.columns(w, h, k == 1), t = tall(w, h, k == 1); sizes++;
            if (c == 0) { if (w * 240L > t * 336L) { odd++; e = w + "x" + h; } continue; }
            int x = WidePick.across(t, c - 320);
            if (c < 336 || c > 432 || (c & 1) != 0) { odd++; e = w + "x" + h + ": " + c; }
            if (x < w && c < 432) { bare++; e = w + "x" + h + ": " + x; }
            if (x > w + 2 * t / 240f + 1) { out++; e = w + "x" + h + ": " + x; }
        }
        check(odd == 0, "336 to 432 columns, an even number, wherever there is room for 336 (" + sizes + " panes) " + e);
        check(bare == 0, "with fewer than 432 the picture covers the pane from edge to edge " + e);
        check(out == 0, "and never reaches past its edges by more than a column each " + e);
        System.out.println(fail == 0 ? "ALL PASS (" + pass + " checks)" : fail + " of " + (pass + fail) + " FAILED");
        System.exit(fail == 0 ? 0 : 1);
    }
}
