package com.jack.koudelka;

/**
 * LayoutPick.java on the PC (0.14, Dual Playbook 05 "Single screen: the slide-in panel"): bash tests/layout/run.sh
 * What the saved pick reads as (nothing saved, 0.13's two choices, the older switch), and whether Link is then the slide-in panel on one
 * screen, on two, and across a fold.
 */
public class LayoutTest {
    static int pass, fail;
    static void check(boolean ok, String msg) { if (ok) { pass++; System.out.println("PASS " + msg); } else { fail++; System.out.println("FAIL " + msg); } }

    public static void main(String[] a) {
        final int AUTO = LayoutPick.AUTO, SECOND = LayoutPick.SECOND, SINGLE = LayoutPick.SINGLE;
        check(LayoutPick.pick(false, 0, false) == AUTO, "nothing saved: AUTO, whatever the number reads");
        check(LayoutPick.pick(false, AUTO, true) == SINGLE, "nothing saved but the old panel switch on: SINGLE SCREEN");
        check(LayoutPick.pick(true, 0, false) == SECOND && LayoutPick.pick(true, 1, false) == SINGLE, "0.13's 0 and 1 mean what they did: SECOND SCREEN, THIS SCREEN");
        check(LayoutPick.pick(true, 0, true) == SECOND, "a saved pick wins over the old switch");
        check(LayoutPick.pick(true, -1, false) == AUTO, "AUTO saved is AUTO");
        check(LayoutPick.pick(true, 2, false) == SINGLE && LayoutPick.pick(true, 9, false) == SINGLE, "an older 2, or anything else, is the panel");
        // one screen, two screens, a fold with the app over both halves, a fold with a second display besides
        boolean[][] dev = { { false, false }, { false, true }, { true, false }, { true, true } };
        String[] name = { "one screen", "a second display", "spanned over a fold", "a fold and a display" };
        for (int i = 0; i < dev.length; i++) {
            check(LayoutPick.panel(AUTO, dev[i][0], dev[i][1]) == (i == 0), "AUTO, " + name[i] + ": " + (i == 0 ? "the panel" : "Link has a screen of its own"));
            check(LayoutPick.panel(SINGLE, dev[i][0], dev[i][1]), "SINGLE SCREEN, " + name[i] + ": the panel");
            check(!LayoutPick.panel(SECOND, dev[i][0], dev[i][1]), "SECOND SCREEN, " + name[i] + ": never the panel");
        }
        System.out.println(fail == 0 ? "ALL PASS (" + pass + " checks)" : fail + " of " + (pass + fail) + " FAILED");
        System.exit(fail == 0 ? 0 : 1);
    }
}
