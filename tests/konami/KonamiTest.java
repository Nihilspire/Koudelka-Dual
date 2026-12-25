package com.jack.koudelka;

import android.view.KeyEvent;

/** Konami.java (0.9) on the PC: what it tells MainActivity to do with each key while the menu is up. */
public class KonamiTest {
    static int fails = 0;
    static final int U = KeyEvent.KEYCODE_DPAD_UP, D = KeyEvent.KEYCODE_DPAD_DOWN, L = KeyEvent.KEYCODE_DPAD_LEFT,
            R = KeyEvent.KEYCODE_DPAD_RIGHT, B = KeyEvent.KEYCODE_BUTTON_B, A = KeyEvent.KEYCODE_BUTTON_A, X = KeyEvent.KEYCODE_BUTTON_X;

    static String run(int... keys) {
        Konami k = new Konami(); StringBuilder s = new StringBuilder();
        for (int c : keys) s.append("PHDR".charAt(k.feed(c)));
        return s.toString();
    }
    static void check(String name, String got, String want) {
        boolean ok = got.equals(want); if (!ok) fails++;
        System.out.println((ok ? "PASS " : "FAIL ") + name + (ok ? "" : "  got " + got + " want " + want));
    }

    public static void main(String[] a) {
        // P pass the key on, H hold B back, D done (show or hide the codes; that A picks nothing), R give the held B back first
        check("the whole code: the eight directions pass, B is held, A completes it", run(U, U, D, D, L, R, L, R, B, A), "PPPPPPPPHD");
        check("B then another key: B is given back, then that key", run(U, U, D, D, L, R, L, R, B, X), "PPPPPPPPHR");
        check("B then up: B given back, and up starts the code again", run(U, U, D, D, L, R, L, R, B, U, U, D, D, L, R, L, R, B, A), "PPPPPPPPHRPPPPPPPHD");
        check("up up up: the last two still count", run(U, U, U, D, D, L, R, L, R, B, A), "PPPPPPPPPHD");
        check("a wrong key part way: no hold, nothing done", run(U, U, D, L, R, L, R, B, A), "PPPPPPPPP");
        check("B and A alone in the menu pass as usual", run(B, A, B, A), "PPPP");
        check("twice in a row: done twice (shown, then hidden)", run(U, U, D, D, L, R, L, R, B, A, U, U, D, D, L, R, L, R, B, A), "PPPPPPPPHDPPPPPPPPHD");
        System.out.println(fails == 0 ? "ALL PASS" : fails + " FAILED");
        if (fails != 0) System.exit(1);
    }
}
