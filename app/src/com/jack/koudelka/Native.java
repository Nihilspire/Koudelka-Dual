package com.jack.koudelka;

import java.nio.ByteBuffer;

/** JNI surface of libkoudelkalink.so (see jni/psxlink.c), which hosts the pcsx_rearmed core (libpcsx_rearmed.so). */
final class Native {
    static {
        System.loadLibrary("pcsx_rearmed");
        System.loadLibrary("koudelkalink");
    }
    private Native() {}

    // ---- start-up and core options
    /** Before init: a crash in native code writes what it was doing to this file (jni/crashlog.c; CrashReport reads it, 0.14). */
    static native void crashInstall(String path);
    /** Waits until Android asks for the files on a card to be closed (jni/cardsig.c, 0.19: CardWatch's thread). The first call puts the handler in place; false when it can't. */
    static native boolean cardAsked();
    /** It wasn't for a card: the signal does what it always does, and ends the app. */
    static native void cardNot();
    static native void init(String systemDir, String saveDir);
    static native void setVariable(String key, String value);

    // ---- the game: load, run one frame, timing, picture, sound
    /** False: cardStatus() says why (4 not a Koudelka disc, badDisc() its ID; 3 the memory card can't be read; else the disc). */
    static native boolean loadGame(String path, String memcardPath, int padType);
    static native String badDisc();
    static native void setPadType(int padType);
    static native void runFrame();
    static native double fps();
    static native double sampleRate();
    /** The shape of the newest frame: the core's 4:3. */
    static native float aspect();
    /** The newest frame unless lastSeq is its number: w << 16 | h, or 0. seqOut: its number, then the game's columns it has beside its own 320 (0: 4:3). */
    static native int copyFrame(ByteBuffer dst, int lastSeq, int[] seqOut);
    /** WIDESCREEN (0.25): how many of the game's columns there's room for beside each other (WidePick.columns), 0 for off. From the next frame on. */
    static native void setWide(int columns);
    static native int readAudio(short[] out);
    static native void unload();

    // ---- rewind (0.14): on the emulator thread (Emu.post), except rewindHold and rewindInfo
    /** Keeps a state every `every` frames, up to `mb` MB of them; off frees them all. */
    static native void rewind(boolean on, int every, int mb);
    static native void rewindHold(boolean held);
    /** 10 ints: steps to go back, KB, a state's bytes, last take us, mean us, mean step bytes, MB allowed, on, last step (1, 0 the oldest, -1 none), 0. */
    static native void rewindInfo(int[] out);

    // ---- input (port 0 and 1): buttons as a bit mask, sticks -32767..32767
    static native void setButtons(int port, int mask);
    static native void setAxes(int port, int lx, int ly, int rx, int ry);
    static native void setStickDpad(boolean on, int threshold);

    // ---- RAM for Link, the disc's ID, the core's on-screen messages
    static native byte[] readRam(int addr, int len);
    static native boolean writeRam(int addr, byte[] data);
    static native String gameId();
    static native String pollMessage(int[] seq);

    // ---- memory card and save states
    static native boolean saveMemcard();
    static native long memcardHash();
    /** After loadGame: 0 read, 1 none yet, 2 not a card (set aside), 3 can't be read, 4 not a Koudelka disc (3 and 4: not started). */
    static native int cardStatus();
    static native byte[] readMemcard();
    static native boolean writeMemcard(byte[] data);
    static native boolean saveState(String path);
    /** The state as bytes (same contents saveState writes), for writing on another thread; null on failure. */
    static native byte[] stateBytes();
    static native boolean loadState(String path);
    /** Whether a file is a whole state of this core, looked at without a game (0.14): one cut short or of another kind isn't loaded. */
    static native boolean wholeState(String path);
    static native void reset();

    // ---- GameShark codes (mods)
    static native void setCheat(int index, boolean enabled, String code);
    static native void clearCheats();

    // ---- discs: queued with appendDisc at start, swapped with setDisc
    static native int discCount();
    static native int discIndex();
    static native boolean setDisc(int index);
    static native int appendDisc(String path);

    // ---- the diagnostics report
    /** Plain-text report of the emulator, the card and the game's root pointers (MainActivity.diagnosticsReport). */
    static native String diagnostics();

    // ---- RetroAchievements, softcore only (from Xenogears Dual 0.49; jni/ra.c, jni/rajni.c; Ra.java drives them). tests/ra/jvm runs these on
    // the PC's JVM over the same C, with a stand-in for the core.
    static native boolean raInit();
    /** The password (token false) passes through once; its bytes are wiped in C. */
    static native void raLogin(byte[] user, byte[] secret, boolean token);
    static native void raLogout();
    /** The set for the disc with this hash (rcheevos' PlayStation hash, 32 lower-case hex digits, from menu/rahash.js). */
    static native void raLoad(String hash);
    /** The other disc went in: its hash. */
    static native void raMedia(String hash);
    static native void raUnload();
    static native void raReset();
    static native void raIdle();
    /** The safety save's state file (written from stateBytes on another thread): progress beside it, "<state>.ra". */
    static native void raStateSaved(String statePath);
    /** { id, url, post or null, content type or null }, or null after waitMs. */
    static native String[] raNext(int waitMs);
    static native void raReply(int id, int status, byte[] body);
    static native byte[] raPoll();
    static native byte[] raUser();
    static native byte[] raGame();
    static native byte[] raList();
    static native String raUserAgent();

    // ---- in the library but not used by the app (tests/drive.c uses some of them)
    static native int audioQueued();
    static native String gameLabel();
    static native boolean addDisc(String path);
    static native void setAnalogMode(boolean on);

    // libretro joypad bit ids
    static final int B = 0, Y = 1, SELECT = 2, START = 3, UP = 4, DOWN = 5, LEFT = 6, RIGHT = 7,
            A = 8, X = 9, L = 10, R = 11, L2 = 12, R2 = 13, L3 = 14, R3 = 15;
    // PlayStation names for the same bits
    static final int CROSS = B, SQUARE = Y, CIRCLE = A, TRIANGLE = X;
}
