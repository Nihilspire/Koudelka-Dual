package com.jack.koudelka;

/**
 * PICTURE > WIDESCREEN (0.25): how many of the game's columns the game's pane has room for, and how wide that is on it. The picture stays as tall as
 * it is in 4:3 and every dot as large, so a wide one only has more at both sides. Which pictures are wide, and what is at their sides, is the
 * core's affair (jni/psxlink.c, core/wide).
 *
 * No Android in here: tests/layout runs it on the PC.
 */
final class WidePick {
    private WidePick() {}

    /** The game's own picture. */
    static final int OWN = 320, ROWS = 240;
    /** The most the core keeps (KD_WIDE_MAX): a little more than 16:9 takes, 427. And the least it's worth changing the picture's shape for: 7:5. */
    static final int MOST = 432, LEAST = 336;

    /** The columns for a pane of w x h: as many as reach both its edges, an even number, or 0 where there's no room for a wide picture. whole:
     *  INTEGER SCALING, so the picture is a whole number of times as tall as the game's. */
    static int columns(int w, int h, boolean whole) {
        if (w <= 0 || h <= 0) return 0;
        int tall = Math.min(h, Math.round(w * .75f));           // GameView.fit, for a picture of 240 lines
        if (whole && tall >= ROWS) tall -= tall % ROWS;
        long n = ((long) w * ROWS + tall - 1) / tall;
        n += n & 1;
        return n < LEAST ? 0 : (int) Math.min(MOST, n);
    }

    /** How wide a picture is that stands `tall` dots high on the screen and has `beside` columns more than the game's own. */
    static int across(int tall, int beside) { return Math.round(tall * (OWN + beside) / (float) ROWS); }
}
