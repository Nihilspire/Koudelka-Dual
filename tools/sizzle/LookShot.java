package com.jack.koudelka;

import java.io.*;
import java.nio.file.*;

/** tools/sizzle: the game's pictures through the app's own ScreenLook.java, on this PC's GLES driver, with tests/look/LookTest.java's hands.
 *  Lines in: look(0-3) w h W H from.rgb565 to.rgb   (W x H of the device's dots; look 0 is the plain picture) */
public final class LookShot {
    public static void main(String[] a) throws Exception {
        android.opengl.GLES20.glGetIntegerv(0, new int[1], 0);                                       // loads the library, as LookTest does
        int r = LookTest.open(LookTest.MW, LookTest.MH, 2); if (r != 0) { System.out.println("no GLES context here, step " + r); System.exit(1); }
        while (android.opengl.GLES20.glGetError() != 0) { }
        ScreenLook l = new ScreenLook(); l.contextLost(); BufferedReader in = new BufferedReader(new InputStreamReader(System.in)); String s; int n = 0;
        while ((s = in.readLine()) != null) {
            String[] q = s.trim().split(" "); if (q.length < 7) continue; int k = Integer.parseInt(q[0]), w = Integer.parseInt(q[1]), h = Integer.parseInt(q[2]), W = Integer.parseInt(q[3]), H = Integer.parseInt(q[4]);
            byte[] b = Files.readAllBytes(Paths.get(q[5])); int[] p = new int[w * h]; for (int i = 0; i < p.length; i++) { int c = (b[i * 2] & 255) | (b[i * 2 + 1] & 255) << 8; p[i] = (c >> 11 & 31) << 19 | (c >> 5 & 63) << 10 | (c & 31) << 3; }
            int t = LookTest.tex(p, w, h, false); int[] o = LookTest.draw(k == 0 ? null : l, k, t, w, h, W, H); android.opengl.GLES20.glDeleteTextures(1, new int[] { t }, 0); if (o == null) { System.out.println("look " + k + " did not draw: " + l.failed); System.exit(1); }
            byte[] z = new byte[W * H * 3]; for (int i = 0; i < o.length; i++) { z[i * 3] = (byte) (o[i] >> 16); z[i * 3 + 1] = (byte) (o[i] >> 8); z[i * 3 + 2] = (byte) o[i]; } Files.write(Paths.get(q[6]), z); n++;
        }
        System.out.println("drew " + n + ", GL errors " + LookTest.seenErr); System.exit(0);
    }
}
