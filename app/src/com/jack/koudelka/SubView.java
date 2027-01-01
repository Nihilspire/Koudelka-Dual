package com.jack.koudelka;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Typeface;
import android.view.View;

import java.util.List;

/**
 * The subtitles over the game's picture (0.26; Subs says which words, and when): in the middle of its foot, white with a dark edge, since no movie leaves a black
 * bar for them. As tall as 13 of the picture's 240 lines, so they grow with it, but never under 13 dp: on a small upright screen those 13 lines would be too small
 * to read. It takes no touches.
 */
final class SubView extends View {
    /** in lines of the game's picture: the letters, the room under the last row, the room at each side */
    static final float SIZE = 13, FOOT = 9, SIDE = 10;
    /** the smallest letters, in dp */
    static final float LEAST = 13;
    /** in parts of the letters' size: from one row to the next, the dark edge, and how far a letter's tail goes under its row */
    static final float STEP = 1.2f, EDGE = 0.2f, TAIL = 0.24f;
    static final int INK = 0xFFF8F4EA, DARK = 0xF0000000;

    private final GameView game;
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.SUBPIXEL_TEXT_FLAG);
    private final Subs.Ruler ruler = new Subs.Ruler() { public float wide(String s) { return paint.measureText(s); } };
    private String text;

    SubView(Context c, GameView game) {
        super(c);
        this.game = game;
        paint.setTypeface(Typeface.DEFAULT_BOLD);
        paint.setTextAlign(Paint.Align.CENTER);
        paint.setStrokeJoin(Paint.Join.ROUND);
    }

    /** The words from now on, null for none. */
    void show(String s) {
        if (s == null ? text == null : s.equals(text)) return;
        text = s;
        invalidate();
    }

    @Override protected void onDraw(Canvas c) {
        String s = text;
        if (s == null) return;
        int[] p = game.gameRect(getWidth(), getHeight());
        if (p[2] <= 0 || p[3] <= 0) return;
        float dot = p[3] / 240f, size = Math.max(SIZE * dot, LEAST * getResources().getDisplayMetrics().density), step = STEP * size;
        paint.setTextSize(size);
        List<String> rows = Subs.rows(s, p[2] - 2 * SIDE * dot, ruler);
        float x = p[0] + p[2] / 2f, y = p[1] + p[3] - FOOT * dot - TAIL * size - (rows.size() - 1) * step;
        for (String w : rows) {
            paint.setStyle(Paint.Style.STROKE);
            paint.setStrokeWidth(EDGE * size);
            paint.setColor(DARK);
            c.drawText(w, x, y, paint);
            paint.setStyle(Paint.Style.FILL);
            paint.setColor(INK);
            c.drawText(w, x, y, paint);
            y += step;
        }
    }
}
