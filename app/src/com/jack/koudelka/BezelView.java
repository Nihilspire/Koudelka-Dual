package com.jack.koudelka;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RadialGradient;
import android.graphics.Rect;
import android.graphics.RectF;
import android.graphics.Region;
import android.graphics.Shader;
import android.os.Handler;
import android.os.Looper;
import android.view.View;

import java.io.File;
import java.util.ArrayList;
import java.util.Arrays;

/**
 * Bezel around the game picture, drawn over the GL view with a hole where the picture is.
 *  - "room" (0.24, the default): a room of the game's own beside the picture, which is as large as with "off". RoomBorder draws it, out of a
 *    picture from the player's disc; until the disc has been read, "window" stands in.
 *  - "window": a gold window frame drawn here (makeFrame: no game art; the menu's .win draws the same in CSS), nine-sliced
 *    as Xenogears Dual sliced Xenogears' own frame (64px slices, border 10 game pixels), on a dark backdrop.
 *  - any other value: a PNG from the Koudelka/bezels folder, stretched to the screen; its transparent
 *    middle becomes the picture area.
 * Round a wide picture (WIDESCREEN, 0.25) only the room is drawn, where the picture leaves any of the screen free: on a 16:9 one it doesn't.
 */
final class BezelView extends View {
    private final GameView game;
    private String style = "off";
    private Bitmap frame, custom;
    private Rect customHole;               // in bitmap pixels
    private final Paint paint = new Paint(Paint.FILTER_BITMAP_FLAG);
    private final Paint back = new Paint();
    private File folder, gen;

    BezelView(Context c, GameView game) {
        super(c);
        this.game = game;
        setWillNotDraw(false);
        frame = makeFrame();
    }

    /**
     * The frame, 192 x 192 (64-pixel slices, 6.4 bitmap pixels a game pixel). From its outer edge, in game pixels: a dark line,
     * a gold band (light at the top left, dark at the bottom right), a dark line, then 4 clear: the backdrop shows between the
     * frame and the picture, and the last 2 lap the picture's edge (onDraw's over) without covering it.
     */
    private static Bitmap makeFrame() {
        int n = 192; float u = 6.4f;
        Bitmap b = Bitmap.createBitmap(n, n, Bitmap.Config.ARGB_8888);
        Canvas c = new Canvas(b);
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        p.setColor(0xFF2A1D08);
        c.drawPath(ring(n, 0, 6 * u, 3 * u), p);
        p.setShader(new LinearGradient(0, 0, n, n, new int[] { 0xFFECD394, 0xFFC9A860, 0xFF7A6238 }, null, Shader.TileMode.CLAMP));
        c.drawPath(ring(n, u, 5 * u, 2.5f * u), p);
        return b;
    }

    private static Path ring(int n, float out, float in, float r) {
        Path p = new Path();
        p.setFillType(Path.FillType.EVEN_ODD);
        float ri = Math.max(0, r - (in - out));
        p.addRoundRect(new RectF(out, out, n - out, n - out), r, r, Path.Direction.CW);
        p.addRoundRect(new RectF(in, in, n - in, n - in), ri, ri, Path.Direction.CW);
        return p;
    }

    void setFolder(File f) { folder = f; }
    /** Where the pictures made from the disc are kept (files/gen). */
    void setGen(File f) { gen = f; }
    String style() { return style; }

    /** room | off | window | <file name in the bezels folder> */
    void setStyle(String s) {
        style = s == null ? "off" : s;
        custom = null; customHole = null;
        if (!style.equals("off") && !style.equals(RoomBorder.STYLE) && !style.equals("window") && folder != null) {
            File f = new File(folder, style);
            Bitmap b = f.isFile() ? BitmapFactory.decodeFile(f.getAbsolutePath()) : null;
            if (b != null) { custom = b; customHole = findHole(b); } else style = RoomBorder.STYLE;    // gone: the default
        }
        sheets.clear();
        room = style.equals(RoomBorder.STYLE) ? readRoom() : null;
        setVisibility(style.equals("off") ? GONE : VISIBLE);
        requestLayout();
        invalidate();
    }

    // ---- the picture's area inside the bezel
    /** Border thickness for the window frame: 10 game pixels at the picture's scale. */
    int border(int w, int h) {
        float scale = Math.min(w / 320f, h / 240f);
        return Math.max(6, Math.round(10 * scale));
    }

    /** What of the border lies right under the picture (x, y, w, h), for the touch pad beneath it. */
    int below(int w, int h, int[] pic) { return room != null ? RoomBorder.line(pic[3] / 240f) : custom != null || style.equals("off") ? 0 : border(w, h); }

    /** The area the picture may use inside a pane of this size (null = whole pane). */
    Rect pictureArea(int w, int h, boolean alignTop) {
        if (style.equals("off") || room != null || w <= 0 || h <= 0) return null;
        if (custom != null && customHole != null) {
            float sx = w / (float) custom.getWidth(), sy = h / (float) custom.getHeight();
            return new Rect(Math.round(customHole.left * sx), Math.round(customHole.top * sy),
                    Math.round(customHole.right * sx), Math.round(customHole.bottom * sy));
        }
        int b = border(w, h);
        return new Rect(b, b, w - b, h - b);
    }

    /** Bounding box of the transparent middle of a bezel PNG. */
    private static Rect findHole(Bitmap b) {
        int w = b.getWidth(), h = b.getHeight(), cx = w / 2, cy = h / 2;
        if (Color.alpha(b.getPixel(cx, cy)) > 64) return null;
        int l = cx, r = cx, t = cy, d = cy;
        while (l > 0 && Color.alpha(b.getPixel(l - 1, cy)) <= 64) l--;
        while (r < w - 1 && Color.alpha(b.getPixel(r + 1, cy)) <= 64) r++;
        while (t > 0 && Color.alpha(b.getPixel(cx, t - 1)) <= 64) t--;
        while (d < h - 1 && Color.alpha(b.getPixel(cx, d + 1)) <= 64) d++;
        return new Rect(l, t, r + 1, d + 1);
    }

    // ---- the room (RoomBorder). Drawing one takes a moment, so it's done beside this thread and ahead of time, and kept, for the last two places the
    // picture had. It lies beside the picture in strips, so nothing of it is ever over the game
    private static final int KEEP = 2;
    private static final class Sheet {
        final int w, h; final int[] pic;                   // the pane, and the picture in it: x, y, w, h
        final int[][] at;                                  // the strips
        Bitmap[] part; boolean failed;                     // null until it's drawn
        Sheet(int w, int h, int[] pic) {
            this.w = w; this.h = h; this.pic = pic;
            at = RoomBorder.parts(w, h, pic[0], pic[1], pic[0] + pic[2], pic[1] + pic[3]);
            if (at.length == 0) part = new Bitmap[0];      // a 4:3 pane: all of it is the picture's
        }
        boolean is(int w, int h, int[] pic) { return this.w == w && this.h == h && Arrays.equals(this.pic, pic); }
        Bitmap[] draw(int[] art) {
            int[][] c = RoomBorder.draw(art, w, h, pic[0], pic[1], pic[0] + pic[2], pic[1] + pic[3], pic[3] / 240f);
            if (c == null) return null;
            Bitmap[] b = new Bitmap[c.length];
            for (int i = 0; i < b.length; i++) {
                b[i] = Bitmap.createBitmap(c[i], at[i][2] - at[i][0], at[i][3] - at[i][1], Bitmap.Config.ARGB_8888);
                b[i].prepareToDraw();                      // to the graphics chip now, not at the game's first picture
            }
            return b;
        }
    }
    private final ArrayList<Sheet> sheets = new ArrayList<Sheet>();   // the one in use first, the one before it after it
    private final Handler ui = new Handler(Looper.getMainLooper());
    private int[] room;                                    // the room's picture; null: another style, or the disc hasn't been read
    private boolean making;

    boolean hasRoom() { return room != null; }

    private int[] readRoom() {
        if (gen != null) for (String a : RoomBorder.ART) {
            File f = new File(gen, a);
            Bitmap b = f.isFile() ? BitmapFactory.decodeFile(f.getAbsolutePath()) : null;
            if (b == null) continue;
            int[] c = null;
            if (b.getWidth() == RoomBorder.AW && b.getHeight() == RoomBorder.AH) b.getPixels(c = new int[RoomBorder.AW * RoomBorder.AH], 0, RoomBorder.AW, 0, 0, RoomBorder.AW, RoomBorder.AH);
            b.recycle();
            if (c != null) return c;
        }
        return null;
    }

    /** The launcher's page has made a picture of the room, or made it again. True when the border is another one by it: the layout follows. */
    boolean roomCame() {
        if (!style.equals(RoomBorder.STYLE)) return false;
        int[] now = readRoom();
        if (Arrays.equals(now, room)) return false;
        room = now;
        sheets.clear();
        invalidate();
        return true;
    }

    /** At every layout: the pane's size, and where the picture is in it. The border for that is drawn now, so that it's there when the game shows. */
    void place(int w, int h, int[] pic) { if (room != null && w > 0 && h > 0) sheet(w, h, pic); }

    private Sheet sheet(int w, int h, int[] pic) {
        for (Sheet q : sheets) if (q.is(w, h, pic)) { sheets.remove(q); sheets.add(0, q); return q; }
        Sheet q = new Sheet(w, h, pic);
        sheets.add(0, q);
        while (sheets.size() > KEEP) sheets.remove(sheets.size() - 1);
        make();
        return q;
    }

    private void make() {
        if (making) return;
        Sheet next = null;
        for (Sheet q : sheets) if (q.part == null && !q.failed) { next = q; break; }
        if (next == null) return;
        making = true;
        final Sheet q = next;
        final int[] art = room;
        Thread t = new Thread(new Runnable() { public void run() {
            Bitmap[] made = null;
            try { made = q.draw(art); } catch (Throwable e) { CrashReport.step("border: " + e); }     // no memory for it: black beside the picture, as with "off"
            final Bitmap[] b = made;
            ui.post(new Runnable() { public void run() { making = false; q.part = b; q.failed = b == null; make(); invalidate(); } });
        } }, "border");
        t.setPriority(Thread.MIN_PRIORITY);
        t.start();
    }

    // ---- drawing: the room, a custom PNG stretched over the pane, or the backdrop plus the window frame (nine-sliced)
    @SuppressWarnings("deprecation")
    @Override protected void onDraw(Canvas c) {
        int w = getWidth(), h = getHeight();
        if (w == 0 || h == 0 || style.equals("off") || game.wide() && room == null) return;
        if (custom != null) {
            c.drawBitmap(custom, null, new Rect(0, 0, w, h), paint);
            return;
        }
        int[] g = game.gameRect(w, h);
        if (room != null) {
            Sheet q = sheet(w, h, g);
            if (q.part != null) for (int i = 0; i < q.part.length; i++) c.drawBitmap(q.part[i], q.at[i][0], q.at[i][1], null);
            return;
        }
        Rect pic = new Rect(g[0], g[1], g[0] + g[2], g[1] + g[3]);
        // backdrop everywhere except the picture
        c.save();
        c.clipRect(pic, Region.Op.DIFFERENCE);
        back.setShader(new RadialGradient(w * 0.5f, h * 0.3f, Math.max(w, h) * 0.8f,
                new int[] { 0xFF1A1A3A, 0xFF0B0B1C, 0xFF050509 }, new float[] { 0f, 0.55f, 1f }, Shader.TileMode.CLAMP));
        c.drawRect(0, 0, w, h, back);
        c.restore();
        if (frame == null) return;
        // the window frame around the picture (64px slices, no fill)
        int b = border(w, h), s = 64, fw = frame.getWidth(), fh = frame.getHeight();
        int L = pic.left - b, T = pic.top - b, R = pic.right + b, B = pic.bottom + b;
        int over = Math.max(1, b / 5);                       // like Link's -2rem inset: frame edge laps the picture slightly
        L += over; T += over; R -= over; B -= over;
        drawPart(c, 0, 0, s, s, L, T, L + b, T + b);
        drawPart(c, fw - s, 0, fw, s, R - b, T, R, T + b);
        drawPart(c, 0, fh - s, s, fh, L, B - b, L + b, B);
        drawPart(c, fw - s, fh - s, fw, fh, R - b, B - b, R, B);
        drawPart(c, s, 0, fw - s, s, L + b, T, R - b, T + b);
        drawPart(c, s, fh - s, fw - s, fh, L + b, B - b, R - b, B);
        drawPart(c, 0, s, s, fh - s, L, T + b, L + b, B - b);
        drawPart(c, fw - s, s, fw, fh - s, R - b, T + b, R, B - b);
    }

    private void drawPart(Canvas c, int sl, int st, int sr, int sb, int dl, int dt, int dr, int db) {
        if (dr <= dl || db <= dt) return;
        c.drawBitmap(frame, new Rect(sl, st, sr, sb), new RectF(dl, dt, dr, db), paint);   // filtered: the slices shrink
    }
}
