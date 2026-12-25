package com.jack.koudelka;

/**
 * PICTURE > SCREEN LAYOUT (0.14, Dual Playbook 05 "Single screen: the slide-in panel"; Fire Emblem Dual 0.79's): whether Link is the
 * slide-in panel, from the player's pick and the screens there are now. No Android parts, so tests/layout runs it on the PC.
 *   AUTO (the default): the panel where there is one screen; with a second display, or a fold the app is spanned over, Link has that.
 *   SINGLE SCREEN: always the panel, over the game.
 *   SECOND SCREEN: never; with no screen of its own Link waits, or shares this one from LINK ON THIS SCREEN.
 *
 * The pref "layout" is an int. 0 and 1 are what 0.13 and before wrote (SECOND SCREEN, THIS SCREEN) and still mean the same; -1 is AUTO, and
 * so is no pref at all, which is how 0.7 to 0.13 behaved until one was picked. A pick made before AUTO is kept.
 */
final class LayoutPick {
    private LayoutPick() {}

    static final int AUTO = -1, SECOND = 0, SINGLE = 1;

    /** @param saved whether the pref is there; @param oldPanel an older Xenogears-style switch ("rails", "linkPanel") was on */
    static int pick(boolean saved, int pref, boolean oldPanel) {
        if (!saved) return oldPanel ? SINGLE : AUTO;
        return pref == SECOND ? SECOND : pref == AUTO ? AUTO : SINGLE;      // 2 was a 16:9 layout until Xenogears Dual 0.38: the panel
    }

    /** @param fold the app is spanned over two halves; @param display there's a second display */
    static boolean panel(int pick, boolean fold, boolean display) {
        return pick == SINGLE || pick == AUTO && !fold && !display;
    }
}
