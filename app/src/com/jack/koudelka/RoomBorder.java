package com.jack.koudelka;

import java.util.Arrays;

/**
 * BORDER: BLOODSTAINED ROOM (0.24). What lies round the game's picture, for any pane and any place of the picture in it: a room of the game's own,
 * as if it went on behind the picture. Its left side stands at the pane's left edge and its right side at the right one; on a tall pane its upper
 * part lies above the picture and its lower part below. It's darker than most of the game's rooms, darkest at the pane's edge and beside the
 * picture, and a thin line runs round the picture. All of it lies outside: the picture is as large as without a border, and none of it is covered.
 *
 * The room is one camera's picture from the player's disc. The launcher's page reads it (kdart.js, "border"). Until that is done, the one the map
 * keeps of the same camera does; without either, BezelView draws its gold frame.
 *
 * No Android in here: tests/border runs this very class on the PC.
 */
final class RoomBorder {
    private RoomBorder() {}

    /** Its name in the setting (pref "bezel"), and the default. */
    static final String STYLE = "room";
    /** Where the room's picture is, under files/gen, the best first: as the disc has it (0.24), and as the map has it since 0.6: a JPEG, named by the
     *  first sector of its file (MDT/AZU/AZU01020.MDT), which is the same on all four discs. */
    static final String[] ART = { "kit/border.png", "kit/cam/67727.jpg" };
    static final int AW = 320, AH = 240;

    /** How light the border is on the whole, of 255. Half of the game's rooms are lighter than 19, and a border must not outshine them. */
    private static final float LIGHT = 18;
    /** Darker towards the pane's edge: over so many of the game's dots, by so much. And the shadow of the picture on what's beside it. */
    private static final float EDGE = 26, EDGE_BY = .45f, SHADOW = 12, SHADOW_BY = .6f;
    /** The line round the picture: the outer half and, next to the picture, the inner one. */
    private static final int TAN = 0xFF4E3926, DARK = 0xFF0E0A06;

    static boolean isArt(String path) { return Arrays.asList(ART).contains(path); }

    /** How thick the line is, in screen dots: two of the game's. s: screen dots to one of the game's. */
    static int line(float s) { return Math.max(2, Math.round(2 * s)); }

    /**
     * What there is to draw of a pane of w x h, with the picture from x0, y0 up to x1, y1: {left, top, right, bottom} each. To the left and the
     * right of the picture in the pane's whole height, above and below it as wide as the picture. None where there's no room.
     */
    static int[][] parts(int w, int h, int x0, int y0, int x1, int y1) {
        int[][] all = { { 0, 0, x0, h }, { x1, 0, w, h }, { x0, 0, x1, y0 }, { x0, y1, x1, h } };
        int n = 0;
        for (int[] p : all) if (p[0] < p[2] && p[1] < p[3]) all[n++] = p;
        return Arrays.copyOf(all, n);
    }

    /**
     * The colours of each of those parts (ARGB, line by line, all solid), or null when the room's picture has nothing to see. art: the room, AW x AH.
     * s: screen dots to one of the game's.
     */
    static int[][] draw(int[] art, int w, int h, int x0, int y0, int x1, int y1, float s) {
        int[][] at = parts(w, h, x0, y0, x1, y1), out = new int[at.length][];
        // where most of the free room is: at the picture's sides, or above and below it. That way the room is as large as the pane, and its two
        // halves stand at the pane's two edges; so large at least that one of its halves is never asked for more than the whole
        boolean beside = (long) (x0 + w - x1) * h >= (long) (y0 + h - y1) * w;
        double k = beside ? Math.max(h / (double) AH, Math.max(x0, w - x1) / (double) AW) : Math.max(w / (double) AW, Math.max(y0, h - y1) / (double) AH);
        float[][] across = mix(w, AW, k, beside, x0, x1), down = mix(h, AH, k, !beside, y0, y1);
        double light = 0, dots = 0;
        for (int i = 0; i < at.length; i++) {
            int[] p = at[i], c = out[i] = grow(art, across, down, p);
            int pw = p[2] - p[0];
            double sum = 0;
            for (int j = 0; j < c.length; j++) {
                int v = c[j];
                sum += (.299f * (v >> 16 & 255) + .587f * (v >> 8 & 255) + .114f * (v & 255)) * shade(p[0] + j % pw, p[1] + j / pw, w, h, x0, y0, x1, y1, s, beside);
            }
            light += sum; dots += c.length;
        }
        if (at.length > 0 && light / dots < 1) return null;
        float all = (float) Math.min(1, LIGHT * dots / light);
        int n = line(s);
        for (int i = 0; i < at.length; i++) {
            int[] p = at[i], c = out[i];
            int pw = p[2] - p[0];
            for (int j = 0; j < c.length; j++) {
                int x = p[0] + j % pw, y = p[1] + j / pw, off = Math.max(Math.max(x0 - x, x - x1 + 1), Math.max(y0 - y, y - y1 + 1));
                if (off <= n) { c[j] = off <= n / 2 ? DARK : TAN; continue; }
                float q = all * shade(x, y, w, h, x0, y0, x1, y1, s, beside);
                int v = c[j];
                c[j] = 0xFF000000 | (int) ((v >> 16 & 255) * q) << 16 | (int) ((v >> 8 & 255) * q) << 8 | (int) ((v & 255) * q);
            }
        }
        return out;
    }

    private static float shade(int x, int y, int w, int h, int x0, int y0, int x1, int y1, float s, boolean beside) {
        int out = beside ? Math.min(x, w - 1 - x) : Math.min(y, h - 1 - y);
        int dx = Math.max(0, Math.max(x0 - x, x - x1 + 1)), dy = Math.max(0, Math.max(y0 - y, y - y1 + 1));
        float near = dy == 0 ? dx : dx == 0 ? dy : (float) Math.sqrt((double) dx * dx + (double) dy * dy);
        return (1 - EDGE_BY * square(1 - out / s / EDGE)) * (1 - SHADOW_BY * square(1 - near / s / SHADOW));
    }
    private static float square(float v) { return v <= 0 ? 0 : v >= 1 ? 1 : v * v; }

    // ---------------------------------------------------------------- the room, as large as it's needed

    /** The part p of the pane, out of the room's dots that count there. */
    private static int[] grow(int[] art, float[][] across, float[][] down, int[] p) {
        int pw = p[2] - p[0], ph = p[3] - p[1];
        float[] rows = new float[AH * pw * 3];                      // the room's own lines, each already as long as the part is wide
        for (int y = 0; y < AH; y++) for (int x = 0; x < pw; x++) {
            float r = 0, g = 0, b = 0;
            float[] q = across[p[0] + x];
            for (int i = 0; i < q.length; i += 2) { int c = art[y * AW + (int) q[i]]; float by = q[i + 1]; r += (c >> 16 & 255) * by; g += (c >> 8 & 255) * by; b += (c & 255) * by; }
            int o = (y * pw + x) * 3;
            rows[o] = r; rows[o + 1] = g; rows[o + 2] = b;
        }
        int[] out = new int[pw * ph];
        for (int y = 0; y < ph; y++) {
            float[] q = down[p[1] + y];
            for (int x = 0; x < pw; x++) {
                float r = 0, g = 0, b = 0;
                for (int i = 0; i < q.length; i += 2) { int o = ((int) q[i] * pw + x) * 3; float by = q[i + 1]; r += rows[o] * by; g += rows[o + 1] * by; b += rows[o + 2] * by; }
                out[y * pw + x] = 0xFF000000 | clip(r) << 16 | clip(g) << 8 | clip(b);
            }
        }
        return out;
    }
    private static int clip(float v) { return v <= 0 ? 0 : v >= 255 ? 255 : (int) (v + .5f); }

    /**
     * For each of the n screen dots along one side of the pane, which of the room's m dots count and by how much: a dot, its share, the next dot.
     * k: screen dots to one of the room's. apart: the room's first half starts at the pane's start and its other half ends at the pane's end; between
     * a and b, where the picture is, the one gives way to the other bit by bit, for a strip above or below it. Otherwise the room's middle is the pane's.
     */
    private static float[][] mix(int n, int m, double k, boolean apart, int a, int b) {
        float[][] out = new float[n][];
        for (int i = 0; i < n; i++) {
            if (!apart) { out[i] = dots((i + .5 - n / 2.) / k + m / 2., k, m, 1); continue; }
            double t = i < a ? 0 : i >= b ? 1 : (i + .5 - a) / (b - a);
            float[] one = t < 1 ? dots((i + .5) / k, k, m, 1 - t) : new float[0], two = t > 0 ? dots(m - (n - i - .5) / k, k, m, t) : new float[0];
            out[i] = Arrays.copyOf(one, one.length + two.length);
            System.arraycopy(two, 0, out[i], one.length, two.length);
        }
        return out;
    }
    /** The room's dots round the place c (the middle of the first is at .5), cubic, their shares adding up to all. */
    private static float[] dots(double c, double k, int m, double all) {
        c = Math.max(0, Math.min(m, c));
        double wide = Math.max(1, 1 / k), sum = 0;                  // smaller than on the disc: more of them count
        int from = Math.max(0, (int) (c - 2 * wide + .5)), to = Math.min(m, (int) (c + 2 * wide + .5));
        double[] by = new double[to - from];
        for (int i = 0; i < by.length; i++) sum += by[i] = cubic((from + i + .5 - c) / wide);
        float[] out = new float[by.length * 2];
        for (int i = 0; i < by.length; i++) { out[i * 2] = from + i; out[i * 2 + 1] = (float) (by[i] / sum * all); }
        return out;
    }
    private static double cubic(double d) { d = Math.abs(d); return d < 1 ? (1.5 * d - 2.5) * d * d + 1 : d < 2 ? ((-.5 * d + 2.5) * d - 4) * d + 2 : 0; }
}
