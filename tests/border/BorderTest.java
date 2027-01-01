package com.jack.koudelka;

import java.util.Arrays;

/**
 * BORDER: BLOODSTAINED ROOM on the PC: the app's own RoomBorder with made-up rooms, on every kind of screen. It covers all of the pane but the picture and
 * none of the picture; the room's sides stand at the pane's sides; it's as dark as it should be; and it's the same every time.
 */
final class BorderTest {
    static int ok, bad;
    static void check(String what, boolean good, Object got) { if (good) ok++; else { bad++; System.out.println("FAIL " + what + ": " + got); } }
    static final int W = RoomBorder.AW, H = RoomBorder.AH, TAN = 0xFF4E3926, DARK = 0xFF0E0A06;

    /** Where GameView puts a 4:3 picture: as large as it fits, in the middle or at the top, or a whole number of times 240 lines high. */
    static int[] fit(int vw, int vh, boolean whole, boolean top) {
        int w = vw, h = Math.round(vw / (4f / 3));
        if (h > vh) { h = vh; w = Math.round(vh * (4f / 3)); }
        if (whole) { int k = Math.max(1, h / 240); if (k * 240 <= vh) { h = k * 240; w = Math.round(h * (4f / 3)); } }
        int x = (vw - w) / 2, y = top ? 0 : (vh - h) / 2;
        return new int[] { x, y, x + w, y + h };
    }
    static double light(int c) { return .299 * (c >> 16 & 255) + .587 * (c >> 8 & 255) + .114 * (c & 255); }

    interface Room { int at(int x, int y); }
    static int[] room(Room r) { int[] a = new int[W * H]; for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) a[y * W + x] = 0xFF000000 | r.at(x, y); return a; }
    static int grey(double v) { int n = Math.max(0, Math.min(255, (int) Math.round(v))); return n << 16 | n << 8 | n; }
    /** Grainy walls with a light of about 45, as the game's rooms are. */
    static final int[] WALLS = room((x, y) -> grey(45 + ((x * 7919 + y * 104729 ^ x * y) % 23) - 11));

    /** The whole pane as it would look: the border, and where nothing is drawn, 0. Counts what's drawn twice. */
    static int[] pane(int[] art, int w, int h, int[] r, int[] twice) {
        int[][] at = RoomBorder.parts(w, h, r[0], r[1], r[2], r[3]), c = RoomBorder.draw(art, w, h, r[0], r[1], r[2], r[3], (r[3] - r[1]) / 240f);
        if (c == null) return null;
        int[] all = new int[w * h];
        for (int i = 0; i < at.length; i++) {
            int[] p = at[i];
            if (c[i].length != (p[2] - p[0]) * (p[3] - p[1])) { twice[0] = -1; return all; }
            for (int j = 0; j < c[i].length; j++) { int o = (p[1] + j / (p[2] - p[0])) * w + p[0] + j % (p[2] - p[0]); if (all[o] != 0) twice[0]++; all[o] = c[i][j]; }
        }
        return all;
    }

    static void one(int w, int h, boolean whole, boolean top) {
        String name = w + " x " + h + (whole ? ", whole-number scaling" : "") + (top ? ", at the top" : "");
        int[] r = fit(w, h, whole, top), twice = { 0 }, p = pane(WALLS, w, h, r, twice);
        float s = (r[3] - r[1]) / 240f;
        int over = 0, bare = 0, n = RoomBorder.line(s), free = w * h - (r[2] - r[0]) * (r[3] - r[1]);
        double light = 0; int dots = 0;
        for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
            boolean in = x >= r[0] && x < r[2] && y >= r[1] && y < r[3];
            int c = p[y * w + x], off = Math.max(Math.max(r[0] - x, x - r[2] + 1), Math.max(r[1] - y, y - r[3] + 1));
            if (in ? c != 0 : c >>> 24 != 255) { if (in) over++; else bare++; }
            if (!in && off > n) { light += light(c); dots++; }
        }
        check(name + ": all of the pane but the picture, each dot once, none of the picture", over == 0 && bare == 0 && twice[0] == 0, over + " over the picture, " + bare + " bare, " + twice[0] + " twice, " + free + " free");
        if (dots > 4000) check(name + ": as light as it should be", light / dots > 16 && light / dots < 19, light / dots);
        // the line, on every side where there's room: its inner half dark, its outer one tan, and the room beyond
        int mx = (r[0] + r[2]) / 2, my = (r[1] + r[3]) / 2;
        for (int[] q : new int[][] { { r[0], my, -1, 0, r[0] }, { r[2] - 1, my, 1, 0, w - r[2] }, { mx, r[1], 0, -1, r[1] }, { mx, r[3] - 1, 0, 1, h - r[3] } }) {
            if (q[4] <= n) continue;
            boolean good = true;
            for (int d = 1; d <= n + 1; d++) { int c = p[(q[1] + d * q[3]) * w + q[0] + d * q[2]]; good &= d <= n / 2 ? c == DARK : d <= n ? c == TAN : c != TAN && c != DARK; }
            check(name + ": the line, side " + q[2] + "," + q[3], good, n + " thick");
        }
    }

    /** The one bright spot of a black room, as the border shows it: its middle, or null where it doesn't. */
    static double[] spot(int w, int h, int[] r, int u, int v, int x0, int x1) {
        int[] p = pane(room((x, y) -> Math.abs(x - u) <= 1 && Math.abs(y - v) <= 1 ? 0xFFFFFF : 0x040404), w, h, r, new int[1]);
        double sx = 0, sy = 0, sum = 0;
        for (int y = 0; y < h; y++) for (int x = x0; x < x1; x++) { double l = light(p[y * w + x]) - 58; if (l > 10 && p[y * w + x] != TAN) { sx += (x + .5) * l; sy += (y + .5) * l; sum += l; } }
        return sum == 0 ? null : new double[] { sx / sum, sy / sum };
    }
    static void at(String what, double[] got, double x, double y, double off) { check(what, got != null && Math.abs(got[0] - x) <= off && Math.abs(got[1] - y) <= off, got == null ? "nowhere" : got[0] + "," + got[1] + " for " + x + "," + y); }

    public static void main(String[] v) {
        int[][] panes = { { 1920, 1080 }, { 1280, 960 }, { 1240, 1080 }, { 960, 640 }, { 1920, 1200 }, { 2560, 1600 }, { 2340, 1080 }, { 3840, 1080 }, { 1080, 1240 }, { 1080, 2340 }, { 1024, 768 }, { 1280, 720 }, { 854, 480 }, { 480, 640 },
                { 1350, 1800 }, { 1919, 1079 }, { 1366, 1024 }, { 320, 240 }, { 960, 1080 } };
        for (int[] q : panes) { one(q[0], q[1], false, false); one(q[0], q[1], true, false); if (q[1] > q[0]) { one(q[0], q[1], false, true); one(q[0], q[1], true, true); } }
        check("the line: two of the game's dots thick, never less than two of the screen's", RoomBorder.line(4.5f) == 9 && RoomBorder.line(4) == 8 && RoomBorder.line(8 / 3f) == 5 && RoomBorder.line(1) == 2 && RoomBorder.line(.4f) == 2, RoomBorder.line(4.5f));
        check("a 4:3 pane is all picture",RoomBorder.parts(1280, 960, 0, 0, 1280, 960).length == 0 && RoomBorder.draw(WALLS, 1280, 960, 0, 0, 1280, 960, 4).length == 0, "");

        // the room's sides stand at the pane's sides, at the game's own size: on 16:9 the 53 columns at its left and its right, its lines beside the game's
        int[] r = fit(1920, 1080, false, false);
        at("its left side at the left", spot(1920, 1080, r, 20, 60, 0, r[0]), 20.5 * 4.5, 60.5 * 4.5, 1.5);
        at("its right side at the right", spot(1920, 1080, r, 299, 180, r[2], 1920), 1920 - 20.5 * 4.5, 180.5 * 4.5, 1.5);
        check("its left side only there", spot(1920, 1080, r, 20, 60, r[2], 1920) == null && spot(1920, 1080, r, 299, 180, 0, r[0]) == null, "");
        check("its middle is behind the picture", spot(1920, 1080, r, 160, 120, 0, 1920) == null, "");
        // on a tall pane its upper part above, its lower part below
        r = fit(1350, 1800, false, false);
        double k = 1350 / 320.;
        at("a tall pane: its upper part above", spot(1350, 1800, r, 100, 30, 0, 1350), 100.5 * k, 30.5 * k, 1.5);
        at("a tall pane: its lower part below", spot(1350, 1800, r, 220, 209, 0, 1350), 220.5 * k, 1800 - 30.5 * k, 1.5);
        // under a picture at the top there's more room than the room is high at the game's size: it's larger there, its middle in the middle
        r = fit(1080, 2340, false, true); k = (2340 - r[3]) / 240.;
        at("a long strip below", spot(1080, 2340, r, 160, 120, 0, 1080), 540 + .5 * k, 2340 - 119.5 * k, 2);
        // whole-number scaling on 16:9: the pane is higher than the room at the game's size, so the room is larger; above the picture its two sides meet
        r = fit(1920, 1080, true, false);
        at("whole-number scaling: its left side", spot(1920, 1080, r, 30, 60, 0, r[0]), 30.5 * 4.5, 60.5 * 4.5, 1.5);
        at("whole-number scaling: its right side", spot(1920, 1080, r, 289, 60, r[2], 1920), 1920 - 30.5 * 4.5, 60.5 * 4.5, 1.5);
        int[] slope = pane(room((x, y) -> grey(x / 2.)), 1920, 1080, r, new int[1]), flat = pane(room((x, y) -> 0x404040), 1920, 1080, r, new int[1]);
        int most = 0;
        for (int x = 1; x < 1920; x++) if (Math.max(r[0] - x, x - r[2] + 1) != 0) most = Math.max(most, Math.abs((slope[20 * 1920 + x] & 255) - (slope[20 * 1920 + x - 1] & 255)));
        check("no seam above the picture", most <= 3, most);

        // darker towards the pane's edge and towards the picture, and as light at the top as at the middle
        r = fit(1920, 1080, false, false); flat = pane(room((x, y) -> 0x404040), 1920, 1080, r, new int[1]);
        double edge = light(flat[540 * 1920]), mid = light(flat[540 * 1920 + 150]), near = light(flat[540 * 1920 + 230]);
        check("darkest at the pane's edge and beside the picture", edge < mid * .62 && near < mid * .65 && edge > 3 && near > 3, edge + ", " + mid + ", " + near);
        check("the same from top to bottom", flat[150] == flat[1079 * 1920 + 150] && flat[150] == flat[540 * 1920 + 150], "");
        check("the same at both sides", flat[540 * 1920 + 150] == flat[540 * 1920 + 1919 - 150] && flat[540 * 1920] == flat[540 * 1920 + 1919], "");
        // a room darker than that isn't made lighter, and an empty picture is none
        int[] dim = pane(room((x, y) -> 0x080808), 1920, 1080, r, new int[1]);
        check("a dark room stays dark", (dim[540 * 1920 + 150] & 255) <= 8 && (dim[540 * 1920 + 150] & 255) >= 6, dim[540 * 1920 + 150] & 255);
        check("nothing to see: no border", RoomBorder.draw(room((x, y) -> 0), 1920, 1080, r[0], r[1], r[2], r[3], 4.5f) == null, "");
        // colour comes through as it is, only darker
        int red = pane(room((x, y) -> 0x902010), 1920, 1080, r, new int[1])[540 * 1920 + 150];
        check("colours stay", Math.abs((red >> 16 & 255) / (double) Math.max(1, red >> 8 & 255) - 4.5) < 1 && (red & 255) < (red >> 8 & 255), Integer.toHexString(red));

        // sizes that nothing has mustn't end the app all the same
        for (int[] q : new int[][] { { 1, 1 }, { 7, 300 }, { 300, 7 }, { 40, 30 }, { 100, 100 }, { 5000, 100 } }) try { one(q[0], q[1], false, false); } catch (RuntimeException e) { check("a pane of " + q[0] + " x " + q[1], false, e); }
        check("the files it's made of", RoomBorder.isArt("kit/border.png") && !RoomBorder.isArt("kit/title.png") && RoomBorder.ART.length == 2, Arrays.toString(RoomBorder.ART));

        int[] a = pane(WALLS, 1920, 1080, r, new int[1]);
        check("the same every time", Arrays.equals(a, pane(WALLS, 1920, 1080, r, new int[1])), "");
        long t = 0;
        for (int i = 0; i < 4; i++) { t = System.nanoTime(); RoomBorder.draw(WALLS, 1920, 1080, r[0], r[1], r[2], r[3], 4.5f); }
        t = (System.nanoTime() - t) / 1000000;
        check("made in a moment", t < 1500, t + " ms");
        System.out.println((bad == 0 ? "ALL PASS: " : "") + ok + " of " + (ok + bad) + " good; 1920 x 1080 takes " + t + " ms here");
        if (bad > 0) System.exit(1);
    }
}
