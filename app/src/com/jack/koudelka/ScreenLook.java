package com.jack.koudelka;

import android.opengl.GLES20;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.FloatBuffer;

/**
 * 0.14: the game's side of Screen look (Dual Playbook 05): the core's
 * finished frame drawn once through a shader instead of GameView's plain one. Every frame goes through it: the title, movies and
 * the game's menus too. The pages have the same look in assets/menu/screen.js. The shader is Symphony of the Night Dual 0.22's
 * (GameFx.SCREEN), which is Aria of Sorrow Dual's; what's new here is uN, for HIGH-RES 3D.
 *
 * HIGH-RES 3D gives a frame of twice the game's size, and a pattern on those pixels would be too fine to see (2.25 screen pixels
 * each on a 1080-line screen). So the pattern keeps to the game's own pixels, and the picture under it keeps its doubled detail.
 * The two gains (LCD 1.18, CRT 1.41) are set by the light of flat patches of every brightness and of this game's own frames. The CRT's beam swells
 * where the picture is bright, and each beam carries the same light however wide it is (the .42 / w): in Symphony's shader a wider beam also
 * carried more, so pale stone came out a quarter brighter and dark corners a seventh darker, though the whole picture's light was right.
 * No Android code but GLES20, so tests/look runs this very class on the PC.
 */
final class ScreenLook {
    /** 0 off, 1 LCD grid, 2 CRT with curved glass, 3 CRT, flat (the pref "screen"). */
    volatile int screen;
    /** Why this device can't draw it (the plain picture stays), or null. */
    volatile String failed;

    static final String VS = "attribute vec2 aPos;\nvarying vec2 vUv;\nvoid main(){ vUv = aPos * .5 + .5; gl_Position = vec4(aPos, 0., 1.); }\n";
    /**
     * uA the frame; uS the game's own size (the pattern's) and the picture's size on the screen; uN the frame's pixels to one of
     * the game's; uK 1 LCD or 2 CRT, the glass's curve, how strong. In light, not in colour values, and a pattern that averages 1
     * keeps the picture as bright as it was. dark: the grid's lines are a sixth of a game pixel to each side of its edge, and this is how much
     * of one lies up to there, so each screen pixel gets the share that falls inside it. Looking only at its middle (Symphony's way) lost
     * every third line on a 640-line screen and made every other one weaker on a 1080-line one (tests/look).
     */
    static final String FS = "#ifdef GL_FRAGMENT_PRECISION_HIGH\nprecision highp float;\n#else\nprecision mediump float;\n#endif\n"
            + "varying vec2 vUv;\nuniform sampler2D uA;\nuniform vec4 uS;\nuniform vec2 uN;\nuniform vec3 uK;\n"
            + "vec3 pix(vec2 t){ vec3 c = texture2D(uA, (floor(t) + .5) / (uS.xy * uN)).rgb; return c * c; }\n"
            + "vec3 line(vec2 t){ float p = fract(t.x) - .5; vec3 w = exp(-4.3 * vec3((p + 1.) * (p + 1.), p * p, (p - 1.) * (p - 1.)));\n"
            + " return (pix(t - vec2(1., 0.)) * w.x + pix(t) * w.y + pix(t + vec2(1., 0.)) * w.z) / (w.x + w.y + w.z); }\n"
            + "vec3 row(vec2 g){ vec2 t = vec2(g.x * uN.x, (floor(g.y) + .5 / uN.y) * uN.y); vec3 a = line(t); return uN.y < 1.5 ? a : .5 * (a + line(t + vec2(0., 1.))); }\n"
            + "vec2 dark(vec2 e){ vec2 m = min(abs(e), vec2(.16667)); return sign(e) * (m - 3. * m * m); }\n"
            + "vec3 beam(vec3 c, float p){ float w = .30 + .22 * sqrt(dot(c, vec3(.3, .59, .11))); return c * exp(-p * p / (w * w)) * (.42 / w); }\n"
            + "void main(){ vec2 v = vec2(vUv.x, 1. - vUv.y), c = v * 2. - 1., b = c * (1. + uK.y * vec2(.028, .045) * c.yx * c.yx), g = (b * .5 + .5) * uS.xy, f = fract(g); vec3 d;\n"
            + " if (uK.x < 1.5) { d = pix(g * uN); vec2 h = uS.xy / uS.zw, e = f - step(.5, f), l = (dark(e + h * .5) - dark(e - h * .5)) / h;\n"
            + "  float k = 17.4 / (1. + 2.9 * h.x * h.x); vec3 s = abs(f.x - vec3(.1667, .5, .8333)); s = min(s, 1. - s); s = sqrt(k / 17.4) * exp(-s * s * k);\n"
            + "  d *= mix(vec3(1.), (.64 + .86 * s) * (1. - .38 * l.x) * (1. - .55 * l.y) * 1.18, uK.z);\n"
            + " } else { vec3 a = row(g); float p = f.y - .5, q = p < 0. ? -1. : 1.; vec3 t = beam(a, p) + beam(row(g + vec2(0., q)), p - q);\n"
            + "  float m = mod(floor(vUv.x * uS.z * .5), 3.); t *= (vec3(.78) + .52 * vec3(m < .5, m > .5 && m < 1.5, m > 1.5)) * 1.41; d = mix(a, t, uK.z);\n"
            + "  d *= 1. - .24 * clamp(dot(c, c) - .6, 0., 1.) * uK.y; vec2 o = abs(b); d *= step(max(o.x, o.y), 1.); }\n"
            + " gl_FragColor = vec4(sqrt(min(d, 1.)), 1.); }\n";

    private int prog, uS, uN, uK;
    private final int[] one = new int[1];
    private final FloatBuffer quad = ByteBuffer.allocateDirect(32).order(ByteOrder.nativeOrder()).asFloatBuffer();
    { quad.put(new float[] { -1, -1, 1, -1, -1, 1, 1, 1 }); quad.position(0); }

    /** The frame's pixels to one of the game's, across and down. The core doubles pictures of at most 512 x 256 (HIGH-RES 3D), and no
     *  picture the game draws itself is past those sizes with single pixels: a frame past either has two to a pixel there. */
    static int perX(int w) { return w > 512 ? 2 : 1; }
    static int perY(int h) { return h > 288 ? 2 : 1; }

    /** How strong the pattern is with `px` screen pixels to a game pixel: whole from 3, gone at 1.5, where there's no room for it. */
    static float strength(float px) { return Math.max(0, Math.min(1, (px - 1.5f) / 1.5f)); }

    /** A new GL context: the program is made again when it is next needed, and one that failed (a context lost halfway) is tried again. */
    void contextLost() { prog = 0; failed = null; }

    private int shader(int type, String src) {
        int s = GLES20.glCreateShader(type);
        GLES20.glShaderSource(s, src);
        GLES20.glCompileShader(s);
        GLES20.glGetShaderiv(s, GLES20.GL_COMPILE_STATUS, one, 0);
        if (one[0] == 0) { failed = "shader: " + GLES20.glGetShaderInfoLog(s); return 0; }
        return s;
    }

    private boolean make() {
        if (prog != 0) return true;
        int v = shader(GLES20.GL_VERTEX_SHADER, VS), f = shader(GLES20.GL_FRAGMENT_SHADER, FS);
        if (v == 0 || f == 0) return false;
        int p = GLES20.glCreateProgram();
        GLES20.glAttachShader(p, v);
        GLES20.glAttachShader(p, f);
        GLES20.glBindAttribLocation(p, 0, "aPos");
        GLES20.glLinkProgram(p);
        GLES20.glDeleteShader(v);
        GLES20.glDeleteShader(f);
        GLES20.glGetProgramiv(p, GLES20.GL_LINK_STATUS, one, 0);
        if (one[0] == 0) { failed = "link: " + GLES20.glGetProgramInfoLog(p); return false; }
        GLES20.glUseProgram(p);
        GLES20.glUniform1i(GLES20.glGetUniformLocation(p, "uA"), 0);
        uS = GLES20.glGetUniformLocation(p, "uS");
        uN = GLES20.glGetUniformLocation(p, "uN");
        uK = GLES20.glGetUniformLocation(p, "uK");
        prog = p;
        return true;
    }

    /** Frame tex (pw x ph) through the look over the viewport, dw x dh; false with none chosen, and GameView draws it as ever. */
    boolean look(int tex, int pw, int ph, int dw, int dh) {
        int s = screen;
        if (s < 1 || s > 3 || failed != null || pw <= 0 || ph <= 0 || !make()) return false;
        int nx = perX(pw), ny = perY(ph);
        float gw = pw / (float) nx, gh = ph / (float) ny;
        GLES20.glUseProgram(prog);
        GLES20.glUniform4f(uS, gw, gh, dw, dh);
        GLES20.glUniform2f(uN, nx, ny);
        GLES20.glUniform3f(uK, Math.min(s, 2), s == 2 ? 1 : 0, strength(Math.min(dw / gw, dh / gh)));
        GLES20.glActiveTexture(GLES20.GL_TEXTURE0);
        GLES20.glBindTexture(GLES20.GL_TEXTURE_2D, tex);
        quad.position(0);
        GLES20.glVertexAttribPointer(0, 2, GLES20.GL_FLOAT, false, 0, quad);
        GLES20.glEnableVertexAttribArray(0);
        GLES20.glDrawArrays(GLES20.GL_TRIANGLE_STRIP, 0, 4);
        return true;
    }
}
