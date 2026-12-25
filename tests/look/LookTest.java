package com.jack.koudelka;

import android.opengl.GLES20;
import java.io.File;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.FloatBuffer;
import java.nio.file.Files;
import java.util.Arrays;

/** SCREEN LOOK's game side (0.14): the app's own ScreenLook.java on this PC's GLES driver, against the plain picture GameView draws (run.sh).
 *  Made-up pictures first; then, with a folder of the game's frames (frames.py, deleted after), how much light each look leaves of them. */
public final class LookTest {
    static native int open(int w, int h, int version);
    static final int MW = 1440, MH = 1080;
    static final String[] LOOK = { "off", "LCD GRID", "CRT CURVED", "CRT FLAT" };
    static int pass, fail;
    static void ok(String n, boolean c, Object x) { if (c) pass++; else { fail++; System.out.println("FAIL " + n + "  " + x); } }

    // ---- as GameView hands a frame over: RGB565, clamped, SMOOTH PICTURE's filter
    static final ByteBuffer up = ByteBuffer.allocateDirect(1024 * 512 * 2).order(ByteOrder.nativeOrder()), down = ByteBuffer.allocateDirect(MW * MH * 4).order(ByteOrder.nativeOrder());
    static int tex(int[] rgb, int w, int h, boolean smooth) {
        int[] t = new int[1]; GLES20.glGenTextures(1, t, 0); GLES20.glBindTexture(GLES20.GL_TEXTURE_2D, t[0]);
        GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D, GLES20.GL_TEXTURE_WRAP_S, GLES20.GL_CLAMP_TO_EDGE); GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D, GLES20.GL_TEXTURE_WRAP_T, GLES20.GL_CLAMP_TO_EDGE);
        int f = smooth ? GLES20.GL_LINEAR : GLES20.GL_NEAREST; GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D, GLES20.GL_TEXTURE_MIN_FILTER, f); GLES20.glTexParameteri(GLES20.GL_TEXTURE_2D, GLES20.GL_TEXTURE_MAG_FILTER, f);
        GLES20.glPixelStorei(GLES20.GL_UNPACK_ALIGNMENT, 2); up.clear();
        for (int i = 0; i < w * h; i++) { int c = rgb[i]; up.putShort((short) ((c >> 19 & 31) << 11 | (c >> 10 & 63) << 5 | c >> 3 & 31)); }
        up.position(0); GLES20.glTexImage2D(GLES20.GL_TEXTURE_2D, 0, GLES20.GL_RGB, w, h, 0, GLES20.GL_RGB, GLES20.GL_UNSIGNED_SHORT_5_6_5, up); return t[0];
    }
    static int plain, seenErr;
    static int sh(int t, String s) { int k = GLES20.glCreateShader(t); GLES20.glShaderSource(k, s); GLES20.glCompileShader(k); return k; }
    /** the plain picture, a pixel a pixel (light is the same with SMOOTH PICTURE on) */
    static void plain(int tex) {
        if (plain == 0) { plain = GLES20.glCreateProgram(); GLES20.glAttachShader(plain, sh(GLES20.GL_VERTEX_SHADER, "attribute vec2 p; varying vec2 v; void main(){ v=vec2(p.x*.5+.5,.5-p.y*.5); gl_Position=vec4(p,0.,1.); }"));
            GLES20.glAttachShader(plain, sh(GLES20.GL_FRAGMENT_SHADER, "precision highp float; varying vec2 v; uniform sampler2D s; uniform vec2 z; void main(){ gl_FragColor=texture2D(s,(floor(v*z)+.5)/z); }")); GLES20.glBindAttribLocation(plain, 0, "p"); GLES20.glLinkProgram(plain); }
        GLES20.glUseProgram(plain); GLES20.glBindTexture(GLES20.GL_TEXTURE_2D, tex); GLES20.glUniform2f(GLES20.glGetUniformLocation(plain, "z"), pw, ph);
        FloatBuffer q = ByteBuffer.allocateDirect(32).order(ByteOrder.nativeOrder()).asFloatBuffer(); q.put(new float[] { -1, -1, 1, -1, -1, 1, 1, 1 }); q.position(0);
        GLES20.glVertexAttribPointer(0, 2, GLES20.GL_FLOAT, false, 0, q); GLES20.glEnableVertexAttribArray(0); GLES20.glDrawArrays(GLES20.GL_TRIANGLE_STRIP, 0, 4);
    }
    static int pw, ph;
    /** the picture on a W x H piece of screen, top row first; null when the look says it isn't drawing */
    static int[] draw(ScreenLook l, int look, int tex, int w, int h, int W, int H) {
        pw = w; ph = h; GLES20.glViewport(0, 0, W, H); GLES20.glClearColor(0, 0, 0, 1); GLES20.glClear(GLES20.GL_COLOR_BUFFER_BIT);
        boolean did = false; if (l != null) { l.screen = look; did = l.look(tex, w, h, W, H); if (!did) return null; } else plain(tex);
        GLES20.glPixelStorei(0x0D05, 1); down.clear(); GLES20.glReadPixels(0, 0, W, H, GLES20.GL_RGBA, GLES20.GL_UNSIGNED_BYTE, down); int e = GLES20.glGetError(); if (e != 0) seenErr = e;
        int[] o = new int[W * H]; for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { int p = ((H - 1 - y) * W + x) * 4; o[y * W + x] = (down.get(p) & 255) << 16 | (down.get(p + 1) & 255) << 8 | down.get(p + 2) & 255; }
        return o;
    }
    static final double[] LIN = new double[256]; static { for (int i = 0; i < 256; i++) { double c = i / 255.0; LIN[i] = c <= .04045 ? c / 12.92 : Math.pow((c + .055) / 1.055, 2.4); } }
    static double lin(int c) { return .2126 * LIN[c >> 16 & 255] + .7152 * LIN[c >> 8 & 255] + .0722 * LIN[c & 255]; }
    static double light(int[] px) { double s = 0; for (int c : px) s += lin(c); return s / px.length; }
    static int most(int[] a, int[] b) { int m = 0; for (int i = 0; i < a.length; i++) for (int k = 0; k < 24; k += 8) m = Math.max(m, Math.abs((a[i] >> k & 255) - (b[i] >> k & 255))); return m; }
    /** a flat picture's 240 lines: how much light is missing round each edge between two (LCD), or in each (CRT); the least against the most */
    static double even(int[] p, int W, int H, boolean edge) {
        double[] r = new double[H], d = new double[241]; double top = 0; for (int y = 0; y < H; y++) { for (int x = W / 3; x < W * 2 / 3; x++) r[y] += lin(p[y * W + x]); top = Math.max(top, r[y]); }
        for (int y = 0; y < H; y++) for (int q = 0; q < 64; q++) { double g = (y + (q + .5) / 64) * 240 / H; d[(int) (edge ? g + .5 : g)] += edge ? top - r[y] : r[y]; }   /* a screen row's share goes to the line it lies on */
        double a = 1e18, b = 0; for (int i = 2; i < 238; i++) { a = Math.min(a, d[i]); b = Math.max(b, d[i]); } return a / b;
    }
    static int level(double l) { return (int) Math.round(255 * (l <= .0031308 ? 12.92 * l : 1.055 * Math.pow(l, 1 / 2.4) - .055)); }
    /** Symphony of the Night Dual 0.23's limits, patch by patch (16 x 12 of the game's pixels) against the plain picture: { the most a patch goes up, down (levels of 255),
     *  how much more of the picture is near-white (over 215 in every colour), in tenths of a percent } */
    static int[] patches(int[] p, int[] q, int W, int H) {
        int up = 0, down = 0, wp = 0, wq = 0, n = 0;
        for (int by = 0; by < 20; by++) for (int bx = 0; bx < 20; bx++) { double a = 0, b = 0; double[] ca = new double[3], cb = new double[3]; int k = 0;
            for (int y = by * H / 20; y < (by + 1) * H / 20; y++) for (int x = bx * W / 20; x < (bx + 1) * W / 20; x++) { int c = p[y * W + x], d = q[y * W + x]; a += lin(c); b += lin(d); k++; for (int z = 0; z < 3; z++) { ca[z] += LIN[c >> z * 8 & 255]; cb[z] += LIN[d >> z * 8 & 255]; } }
            int e = level(b / k) - level(a / k); up = Math.max(up, e); down = Math.max(down, -e); n++; if (level(Math.min(ca[0], Math.min(ca[1], ca[2])) / k) > 215) wp++; if (level(Math.min(cb[0], Math.min(cb[1], cb[2])) / k) > 215) wq++; }
        return new int[] { up, down, (wq - wp) * 1000 / n };
    }
    static int[] flat(int w, int h, int c) { int[] p = new int[w * h]; Arrays.fill(p, c); return p; }
    /** something like a game's picture: soft shapes of many colours, dark to bright; doubled: two pixels to one of the game's, with detail of its own */
    static int[] scene(int w, int h, int seed) {
        int[] p = new int[w * h];
        for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { double u = x / (double) w * 6.3 + seed, v = y / (double) h * 5.1 - seed * .7;
            double a = .5 + .5 * Math.sin(u * 1.7 + Math.cos(v * 2.3)), b = .5 + .5 * Math.sin(v * 2.9 + Math.sin(u * 3.1)), c = .5 + .5 * Math.cos(u * 2.2 - v * 1.3), k = .15 + .85 * (.5 + .5 * Math.sin(u * .8 + v * .9 + seed));
            p[y * w + x] = (int) (248 * a * k) << 16 | (int) (248 * b * k) << 8 | (int) (248 * c * k); }
        return p;
    }

    public static void main(String[] a) throws Exception {
        GLES20.glGetIntegerv(0, new int[1], 0); int r = open(MW, MH, 2); if (r != 0) { System.out.println("SKIP: no GLES context here, step " + r); return; }
        while (GLES20.glGetError() != 0) { }
        ScreenLook l = new ScreenLook(); l.contextLost();
        int t = tex(scene(320, 240, 1), 320, 240, true); ok("off: the look draws nothing, GameView's own picture stays", draw(l, 0, t, 320, 240, 1440, 1080) == null && draw(l, 4, t, 320, 240, 1440, 1080) == null && draw(l, -1, t, 320, 240, 1440, 1080) == null, "");
        // ---- light: every size the game's pictures come in, single and doubled (HIGH-RES 3D), on the devices' screens
        int[][] sizes = { { 320, 240 }, { 640, 480 }, { 256, 240 }, { 512, 240 }, { 512, 480 }, { 1024, 480 }, { 368, 240 }, { 640, 240 }, { 320, 224 }, { 640, 448 } };
        int[][] screens = { { 1440, 1080 }, { 1280, 960 }, { 1240, 930 }, { 853, 640 } }; String worst = ""; double lo = 9, hi = 0;
        for (int[] s : sizes) for (int[] W : screens) for (int seed = 0; seed < 3; seed++) {
            t = tex(scene(s[0], s[1], seed), s[0], s[1], seed != 1); double p = light(draw(null, 0, t, s[0], s[1], W[0], W[1]));
            for (int k = 1; k <= 3; k++) { int[] q = draw(l, k, t, s[0], s[1], W[0], W[1]); if (q == null) { ok(LOOK[k] + " draws " + s[0] + "x" + s[1], false, l.failed); return; }
                double x = light(q) / p; if (x < lo) lo = x; if (x > hi) hi = x; if (x < .8 || x > 1.15) worst += LOOK[k] + " " + s[0] + "x" + s[1] + " on " + W[0] + "x" + W[1] + ": " + String.format("%.2f  ", x); }
            GLES20.glDeleteTextures(1, new int[] { t }, 0);
        }
        ok("every look keeps 0.8 to 1.15 of the light, at " + sizes.length + " picture sizes on " + screens.length + " screens", worst.isEmpty(), worst); System.out.println(String.format("made-up pictures: %.2f to %.2f of the light", lo, hi));
        // ---- a flat patch of any brightness keeps its light: a beam that swells must not carry more for it (until 24 Dec white came out a third brighter, black patches a sixth darker)
        for (int k = 1; k <= 3; k++) { String o = "", bad = ""; for (int c : new int[] { 0x181818, 0x303030, 0x505050, 0x787878, 0xA0A0A0, 0xC0C0C0, 0xE0E0E0, 0xF8F8F8, 0xA04020, 0x3050A0, 0x40A050 }) {
                t = tex(flat(320, 240, c), 320, 240, true); int[] p0 = draw(null, 0, t, 320, 240, 1440, 1080), q0 = draw(l, k, t, 320, 240, 1440, 1080); GLES20.glDeleteTextures(1, new int[] { t }, 0); double a0 = 0, a1 = 0;
                for (int y = 405; y < 675; y++) for (int x = 540; x < 900; x++) { a0 += lin(p0[y * 1440 + x]); a1 += lin(q0[y * 1440 + x]); } double r0 = a1 / a0; o += String.format("%06X %.2f  ", c, r0); boolean pale = (c & 255) > 0xB0; if (r0 > 1.06 || r0 < (pale ? .7 : .94)) bad += String.format("%06X %.2f  ", c, r0); }
            System.out.println(LOOK[k] + ", flat patches: " + o); ok(LOOK[k] + ": a patch of any brightness keeps its light (the palest lose a little, none gains)", bad.isEmpty(), bad); }
        // ---- the pattern is on the game's own pixels, doubled or not
        int w1 = tex(flat(320, 240, 0xC0C0C0), 320, 240, true), w2 = tex(flat(640, 480, 0xC0C0C0), 640, 480, true);
        for (int k = 1; k <= 3; k++) { int[] p = draw(l, k, w1, 320, 240, 1280, 960), q = draw(l, k, w2, 640, 480, 1280, 960); ok(LOOK[k] + ": the same pattern on a doubled picture", most(p, q) <= 1, most(p, q));
            if (k != 2) { double[] row = new double[4]; for (int y = 400; y < 560; y++) for (int x = 400; x < 880; x++) row[y & 3] += lin(p[y * 1280 + x]); double m = Math.max(Math.max(row[0], row[1]), Math.max(row[2], row[3])), n = Math.min(Math.min(row[0], row[1]), Math.min(row[2], row[3]));
                int bad = 0; for (int y = 400; y < 556; y++) for (int x = 400; x < 880; x++) { int c = p[y * 1280 + x], d = p[(y + 4) * 1280 + x]; if (Math.abs((c & 255) - (d & 255)) > 1) bad++; }
                ok(LOOK[k] + ": its lines come every game pixel, dark between bright", n / m < (k == 1 ? .9 : .85) && bad == 0, n / m + ", " + bad); } }
        // ---- a doubled picture keeps its detail: a game pixel whose two halves differ shows both
        int[] half = new int[640 * 480]; for (int i = 0; i < half.length; i++) half[i] = (i % 640 & 1) == 0 ? 0xF8F8F8 : 0x080808; t = tex(half, 640, 480, true); int[] p = draw(l, 1, t, 640, 480, 1280, 960); double le = 0, ri = 0;
        for (int y = 400; y < 560; y++) for (int x = 400; x < 880; x += 4) { le += lin(p[y * 1280 + x]) + lin(p[y * 1280 + x + 1]); ri += lin(p[y * 1280 + x + 2]) + lin(p[y * 1280 + x + 3]); } ok("LCD GRID on a doubled picture: its finer detail still there", le > 8 * ri, le / ri);
        // ---- nothing moves: one bright pixel stays where it is, the right way up
        for (int k = 1; k <= 3; k += 2) { String o = ""; for (int[] s : new int[][] { { 320, 240, 40, 30 }, { 320, 240, 300, 200 }, { 640, 480, 81, 61 }, { 512, 240, 400, 100 } }) {
                int[] d = flat(s[0], s[1], 0); d[s[3] * s[0] + s[2]] = 0xF8F8F8; t = tex(d, s[0], s[1], true); p = draw(l, k, t, s[0], s[1], 1280, 960); double sx = 0, sy = 0, sw = 0;
                for (int y = 0; y < 960; y++) for (int x = 0; x < 1280; x++) { double c = lin(p[y * 1280 + x]); sx += c * (x + .5); sy += c * (y + .5); sw += c; }
                double ex = (s[2] + .5) * 1280 / s[0], ey = (s[3] + .5) * 960 / s[1], gy = 960.0 / s[1] * (s[1] > 288 ? 2 : 1); if (sw <= 0 || Math.abs(sx / sw - ex) > 1.2 || Math.abs(sy / sw - ey) > gy * .5) o += Arrays.toString(s) + String.format(" at %.1f, %.1f for %.1f, %.1f  ", sx / sw, sy / sw, ex, ey); }
            ok(LOOK[k] + ": a pixel stays in its place", o.isEmpty(), o); }
        // ---- the glass
        p = draw(l, 2, w1, 320, 240, 1440, 1080); int[] f = draw(l, 3, w1, 320, 240, 1440, 1080); double c0 = 0, c1 = 0, m0 = 0, m1 = 0; for (int y = 0; y < 12; y++) for (int x = 0; x < 12; x++) { c0 += lin(p[y * 1440 + x]); c1 += lin(f[y * 1440 + x]); m0 += lin(p[(y + 20) * 1440 + 714 + x]); m1 += lin(p[(y + 520) * 1440 + 714 + x]); }
        ok("CRT CURVED: black past the glass's corners, the picture to the middle of its edges; CRT FLAT: to the corners", c0 == 0 && c1 > 0 && m0 > .3 * m1, c0 + " " + c1 + " " + m0 / m1);
        // ---- small pictures: weaker under 3 screen pixels to one of the game's, gone at 1.5
        int s1 = tex(scene(320, 240, 2), 320, 240, true); String o = "";
        for (int k = 1; k <= 3; k += 2) { int[] q = draw(l, k, s1, 320, 240, 480, 360), z = draw(null, 0, s1, 320, 240, 480, 360); double d = 0; for (int i = 0; i < q.length; i++) d += Math.abs(lin(q[i]) - lin(z[i])); d /= q.length; if (d / light(z) > (k == 1 ? .01 : .12)) o += LOOK[k] + String.format(" %.3f  ", d / light(z)); }
        ok("at 1.5 screen pixels to a game pixel the lines are gone", o.isEmpty(), o); double[] deep = new double[4];
        for (int i = 0; i < 4; i++) { int h = new int[] { 360, 480, 600, 960 }[i], w = h * 4 / 3; p = draw(l, 1, w1, 320, 240, w, h); double n = 1e9, m = 0; for (int y = h / 2; y < h / 2 + 24; y++) { double s = 0; for (int x = w / 2; x < w / 2 + 96; x++) s += lin(p[y * w + x]); n = Math.min(n, s); m = Math.max(m, s); } deep[i] = 1 - n / m; }
        ok("and there from 2.5 (at 2 a line falls on both pixels alike)", deep[0] < .02 && deep[2] > .1 && deep[3] > deep[2], Arrays.toString(deep));
        // ---- every line there and as strong as the next, though a game pixel is rarely a whole number of screen pixels (4.5 on the Pocket Duo, 2.67 on the Konkr)
        for (int k = 1; k <= 3; k += 2) { String u = ""; for (int[] W : new int[][] { { 1440, 1080 }, { 1240, 930 }, { 1080, 810 }, { 853, 640 }, { 1350, 1012 } }) { double q = even(draw(l, k, w1, 320, 240, W[0], W[1]), W[0], W[1], k == 1); u += String.format("%dx%d %.2f  ", W[0], W[1], q); if (q < .9) o += LOOK[k] + String.format(" %dx%d %.2f  ", W[0], W[1], q); } System.out.println(LOOK[k] + "'s weakest line against its strongest: " + u); }
        ok("no line missing or doubled at any of the devices' sizes", o.isEmpty(), o);
        // ---- a lost GL context
        p = draw(l, 1, w1, 320, 240, 1280, 960); l.contextLost(); ok("after a lost context: its program made again, the same picture", most(p, draw(l, 1, w1, 320, 240, 1280, 960)) == 0, l.failed);
        l.failed = "x"; ok("a device that can't draw it: the plain picture", draw(l, 1, w1, 320, 240, 1280, 960) == null, ""); l.contextLost(); ok("and tried again with the next context", draw(l, 1, w1, 320, 240, 1280, 960) != null, "");
        ok("no GL errors", seenErr == 0, seenErr);
        // ---- the game's own frames
        if (a.length > 1) for (int[] W : new int[][] { { 1440, 1080 }, { 853, 640 }, { 1280, 960 } }) { t = tex(scene(320, 240, 1), 320, 240, true); for (int k = 0; k <= 3; k++) { p = k == 0 ? draw(null, 0, t, 320, 240, W[0], W[1]) : draw(l, k, t, 320, 240, W[0], W[1]); java.awt.image.BufferedImage im = new java.awt.image.BufferedImage(120, 90, 1); im.setRGB(0, 0, 120, 90, p, W[1] / 2 * W[0] + W[0] / 2, W[0]); javax.imageio.ImageIO.write(im, "png", new File(a[1], "look-" + W[1] + "-" + k + ".png")); } }
        File[] g = a.length > 0 ? new File(a[0]).listFiles() : null; if (g != null) Arrays.sort(g); int n = 0; worst = ""; int[][] far = new int[4][3]; double[] sum = new double[4], min = { 9, 9, 9, 9 }, max = new double[4];
        if (g != null) for (File x : g) { byte[] b = Files.readAllBytes(x.toPath()); int nl = 0; while (b[nl] != 10) nl++; String[] hd = new String(b, 0, nl, "US-ASCII").split(" "); int w = Integer.parseInt(hd[1]), h = Integer.parseInt(hd[2]); int[] q = new int[w * h];
            for (int i = 0; i < q.length; i++) { int z = nl + 1 + i * 3; q[i] = (b[z] & 255) << 16 | (b[z + 1] & 255) << 8 | b[z + 2] & 255; }
            t = tex(q, w, h, true); double d = light(draw(null, 0, t, w, h, 1440, 1080)); if (d < 1e-3) continue; n++; String s = String.format("%-22s %4dx%-4d", x.getName().replace(".ppm", ""), w, h);
            int[] p0 = draw(null, 0, t, w, h, 1440, 1080);
            for (int k = 1; k <= 3; k++) { int[] q0 = draw(l, k, t, w, h, 1440, 1080); double v = light(q0) / d; if (k != 2) { int[] e = patches(p0, q0, 1440, 1080); for (int z = 0; z < 3; z++) far[k][z] = Math.max(far[k][z], e[z]); } sum[k] += v; min[k] = Math.min(min[k], v); max[k] = Math.max(max[k], v); s += String.format("  %s %.2f", LOOK[k], v); if (v < .8 || v > 1.15) worst += x.getName() + " " + LOOK[k] + String.format(" %.2f  ", v); }
            System.out.println(s); GLES20.glDeleteTextures(1, new int[] { t }, 0); }
        if (n > 0) { for (int k = 1; k <= 3; k += 2) { System.out.println(LOOK[k] + ", the game's frames patch by patch: up by at most " + far[k][0] + ", down by " + far[k][1] + " of 255; near-white " + far[k][2] / 10.0 + "% more"); ok(LOOK[k] + ": no patch of the game's pictures much brighter or darker", far[k][0] <= 12 && far[k][1] <= 30 && far[k][2] <= 20, Arrays.toString(far[k])); }
            ok("the game's own frames (" + n + "): 0.8 to 1.15 of their light", worst.isEmpty(), worst); System.out.println(String.format("mean: LCD GRID %.2f (%.2f to %.2f), CRT CURVED %.2f (%.2f to %.2f), CRT FLAT %.2f (%.2f to %.2f)", sum[1] / n, min[1], max[1], sum[2] / n, min[2], max[2], sum[3] / n, min[3], max[3])); }
        System.out.println(fail == 0 ? "ALL PASS (" + pass + " checks)" : fail + " of " + (pass + fail) + " FAILED"); System.exit(fail == 0 ? 0 : 1);
    }
}
