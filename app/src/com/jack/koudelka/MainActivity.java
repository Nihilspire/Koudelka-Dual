package com.jack.koudelka;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.app.Presentation;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.content.res.Configuration;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.graphics.Rect;
import android.hardware.display.DisplayManager;
import android.os.Bundle;
import android.os.Environment;
import android.os.Handler;
import android.os.Looper;
import android.util.Base64;
import android.view.Display;
import android.view.InputDevice;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.io.RandomAccessFile;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Comparator;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * Koudelka Dual: the game on one screen, Koudelka Link on the other. Forked from Xenogears Dual 0.51 on 2026-12-09
 * (docs/recovery-2026-12-08.md): its Koudelka layer (four discs, the old Link page) comes from Koudelka Dual 0.1.
 *
 * The one activity. In file order:
 *   start-up                 onCreate, the WebViews
 *   storage and options      the Koudelka folder, core and input settings
 *   layout                   where the game, Link and the menu go (Duo halves, a second display, or split)
 *   Link on a second display LinkPresentation
 *   window events            displays coming and going, rotation, immersive mode
 *   game                     starting a disc (fresh or CONTINUE)
 *   continue + pictures      the place to CONTINUE from, the 5-minute safety save, save-state pictures
 *   stopping the game
 *   mods                     GameShark codes, the diagnostics report
 *   menu and life cycle      showing the menu, the menu music, the playtest codes, pause/resume/destroy
 *   input                    touch pad, controller buttons and sticks, rebinding, hotkeys, combos
 *   over the game            rewind, the lines a hotkey shows, the FPS, the subtitles
 *   helpers, memory card     toasts, the menu's JavaScript, card files, IMPORT and EXPORT, save-state files
 *   bridges                  window.App for the menu, window.KoudelkaLink and window.Native for Link
 * The emulator itself runs on the GL thread (Emu, GameView); jni/psxlink.c is the native side.
 */
public class MainActivity extends Activity implements TouchPad.Listener, Emu.Listener, DisplayManager.DisplayListener {
    /** Android 8+ frames the view that has key focus once buttons are used (this theme: a thin green line), and the game view
     *  keeps the focus, so the line stayed round the picture. Call this on every view that can take focus.
     *  By name: the build's android.jar is API 23's, and the method came in 26. */
    private static void noFocusFrame(android.view.View v) {
        if (android.os.Build.VERSION.SDK_INT < 26) return;
        try { android.view.View.class.getMethod("setDefaultFocusHighlightEnabled", boolean.class).invoke(v, false); }
        catch (Exception e) { android.util.Log.w("Dual", "focus frame stays on", e); }
    }

    static final String VERSION = "0.27";
    /** Koudelka comes on four discs (prefs "disc1" to "disc4"). */
    static final int DISCS = 4;
    /** Files that can be chosen for a disc. */
    private static final String[] DISC_EXT = { ".cue", ".chd", ".pbp", ".m3u", ".iso", ".bin", ".img", ".ccd", ".ecm" };

    // views and screens
    private final Handler ui = new Handler(Looper.getMainLooper());
    private final Emu emu = new Emu();
    private SharedPreferences prefs;
    private FrameLayout root, gamePane;
    private RailPane linkPane;
    private GameView gameView;
    private TouchPad pad;
    private BezelView bezel;
    /** RetroAchievements' cards over the game (0.49) */
    private CardView cards;
    /** the movies' and story scenes' lines (0.26) */
    private SubView subView;
    /** 0.14: what a hotkey or a combo just did ("SAVED TO SLOT 1"), and SHOW FPS's number */
    private android.widget.TextView osd, fpsView;
    private WebView menu, link;
    private LinkPresentation presentation;
    private DisplayManager displays;
    // folders: the Koudelka folder (saves, states, link, bezels, mods.txt) and the app's own system folder (BIOS)
    private File baseDir, sysDir, saveDir, stateDir;
    // where things stand
    private volatile boolean running = false, menuVisible = true;
    private boolean linkOnPhone = false;
    private volatile boolean spanned = false;
    private boolean resumed = false;
    private volatile String gameId = "";
    /** The disc booted first, and which disc (0 = Disc 1 ... 3 = Disc 4) sits at each of the core's places. A save state names its disc by
     *  place, so from 0.14 every disc keeps its place whether it's been chosen or not: the boot disc, then the others from Disc 1 up
     *  (SlotFiles.places). Where a disc isn't chosen the boot disc's file stands in; placeOwn is false there. */
    private volatile int bootSlot;
    private volatile int[] discSlot = { 0, 1, 2, 3 };
    private volatile boolean[] placeOwn = { true, false, false, false };
    /** frame count when this game started, and whether it picked up from a save (CONTINUE or a loaded slot) */
    private long sessionStart;
    private volatile boolean sessionFromSave;
    /** a fresh boot played for less than this doesn't replace the place to CONTINUE from (2 minutes) */
    private static final long RESUME_MIN_FRAMES = 60 * 120;
    // save-state pictures: a buffer for the newest frame
    private ByteBuffer shotBuf;
    private final int[] shotSeq = new int[2];

    // input from each source; pushInput() combines them
    private int touchMask, touchLx, touchLy, touchRx, touchRy, padLx, padLy, padRx, padRy;
    /** the keys held in play, by keycode: the hat and the analog triggers come in as the keys they stand for (0.14) */
    private final java.util.HashSet<Integer> held = new java.util.HashSet<Integer>();
    private final boolean[] hat = new boolean[4];          // up, down, left, right
    private final Triggers trig = new Triggers();
    /** Link's RAM polls run here, off the UI thread. */
    private final ExecutorService linkIo = Executors.newSingleThreadExecutor();

    // ---------------------------------------------------------------- start-up
    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        // 0.14 (Dual Playbook 15): this run's trail starts, and an error on any thread is written down for the next start's report
        freshRun = CrashReport.begin(new File(getFilesDir(), "crash"), "start: Koudelka Dual " + VERSION + ", pid " + android.os.Process.myPid()
                + ", Android " + android.os.Build.VERSION.RELEASE + ", " + android.os.Build.MANUFACTURER + " " + android.os.Build.MODEL);
        if (freshRun) { CrashReport.installJavaHandler(); CrashCollect.watch(); }
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON | WindowManager.LayoutParams.FLAG_FULLSCREEN);
        prefs = getSharedPreferences("koudelka", MODE_PRIVATE);

        root = new FrameLayout(this);
        root.setBackgroundColor(Color.BLACK);
        gamePane = new FrameLayout(this);
        linkPane = new RailPane(this);
        linkPane.setBackgroundColor(Color.BLACK);
        gameView = new GameView(this);
        noFocusFrame(gameView);
        gameView.setFocusable(true);                    // the game holds the key focus in play, after a tap too: else Android drops the
        gameView.setFocusableInTouchMode(true);         // first D-pad press after one, looking for something to focus (porting log)
        pad = new TouchPad(this);
        noFocusFrame(pad);
        pad.setListener(this);
        gamePane.addView(gameView, match());
        bezel = new BezelView(this, gameView);
        bezel.setGen(genRoot());
        gamePane.addView(bezel, match());
        gamePane.addView(pad, match());
        subView = new SubView(this, gameView);  // these two are over the touch pad; they take no touches
        gamePane.addView(subView, match());
        cards = new CardView(this, gameView);
        gamePane.addView(cards, match());
        int op = Math.round(8 * getResources().getDisplayMetrics().density);
        osd = new android.widget.TextView(this);
        osd.setTextColor(0xFFF0E8D8); osd.setTextSize(14); osd.setLetterSpacing(0.12f);
        osd.setTypeface(android.graphics.Typeface.MONOSPACE, android.graphics.Typeface.BOLD);
        osd.setShadowLayer(3, 1, 1, 0xFF000000); osd.setBackgroundColor(0xB0120E14);
        osd.setPadding(op * 2, op, op * 2, op);
        osd.setVisibility(View.GONE);
        FrameLayout.LayoutParams osdAt = new FrameLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT,
                android.view.Gravity.TOP | android.view.Gravity.CENTER_HORIZONTAL);
        osdAt.topMargin = op * 3;
        gamePane.addView(osd, osdAt);
        fpsView = new android.widget.TextView(this);    // PICTURE > SHOW FPS: the game's frames a second, top left
        fpsView.setTextColor(Color.WHITE); fpsView.setBackgroundColor(0x88000000); fpsView.setTextSize(12); fpsView.setPadding(8, 2, 8, 2);
        fpsView.setVisibility(View.GONE);
        gamePane.addView(fpsView, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        gameView.onPictureChanged = new Runnable() { public void run() { applyLayout(); } };
        root.addView(gamePane, new FrameLayout.LayoutParams(0, 0));
        root.addView(linkPane, new FrameLayout.LayoutParams(0, 0));
        menu = makeWebView(this);
        menu.addJavascriptInterface(new MenuBridge(), "App");
        root.addView(menu, new FrameLayout.LayoutParams(0, 0));
        setContentView(root);
        root.addOnLayoutChangeListener(new View.OnLayoutChangeListener() {
            public void onLayoutChange(View v, int l, int t, int r, int bt, int ol, int ot, int or, int ob) {
                if (r - l != or - ol || bt - t != ob - ot) ui.post(new Runnable() { public void run() { applyLayout(); } });
            }
        });
        hideSystemUi();

        displays = (DisplayManager) getSystemService(Context.DISPLAY_SERVICE);
        displays.registerDisplayListener(this, ui);
        ((android.hardware.input.InputManager) getSystemService(Context.INPUT_SERVICE)).registerInputDeviceListener(padWatch, ui);
        upgradeDefaults();
        signed = new SignedCards(new File(getFilesDir(), "signed-cards"));
        titleMusic = new TitleMusic(musicApp, genRoot(), prefs, ui);

        setupDirs();
        files = new FilePick(this, prefs, Environment.getExternalStorageDirectory(), pickHost);
        files.tidy();
        if (b != null) { picking = b.getBoolean("picking"); pickNext = b.getInt("pickNext", -1); }   // Android closed the app while its file picker was up (0.17)
        CrashReport.step("loading the native library");
        Native.crashInstall(CrashReport.nativeFile.getAbsolutePath());
        cardWatch = new CardWatch(this, files.where, ui, cardHost);
        cardWatch.start();
        Native.init(sysDir.getAbsolutePath(), saveDir.getAbsolutePath());
        CrashReport.step("core started; storage permission " + (hasStorage() ? "given" : "not given") + ", folder " + CrashCollect.shortPath(baseDir));
        bezel.setFolder(new File(baseDir, "bezels"));
        bezel.setStyle(prefs.getString("bezel", RoomBorder.STYLE));
        applyCoreOptions();
        applyInputOptions();
        emu.setListener(this);
        gameView.emu = emu;
        emu.displayHz = getWindowManager().getDefaultDisplay().getRefreshRate();

        menu.loadUrl("file:///android_asset/menu/index.html");

        // RetroAchievements (0.49): the client at once, the network only once it's on and logged in
        ra = new Ra(raCore, raStore, raUi, "KoudelkaDual/" + VERSION + " (Android " + android.os.Build.VERSION.RELEASE + ")");
        ra.images(new File(getFilesDir(), "ra-badges"), Ra.IMAGE_BASE);   // RA's badges and the game's icon, kept
        ra.start();
        ui.post(raTick);

        ui.postDelayed(safetyTick, 30000);
        storageIn = hasStorage();
        if (storageIn) { findDiscs(false); if (!picking) maybeSkipLauncher(); }
        else if (!picking && pickNext < 0) requestStorage();
        CrashReport.step("launcher ready: layout " + layoutPick() + ", Link " + prefs.getBoolean("link", true) + ", displays " + displays.getDisplays().length
                + ", RetroAchievements " + (ra.on() ? "on" : "off"));
        if (freshRun) CrashCollect.checkLastRun(this, prefs, new File(baseDir, "reports"), VERSION, crashHost);
    }

    // the crash report (0.14, Dual Playbook 15): CrashReport keeps the trail, CrashCollect makes the report at the next start
    private boolean freshRun;
    /** a line for the launcher, such as "CRASH REPORT SAVED BY THE DISC", until a game starts */
    private volatile String crashLine;
    private final CrashCollect.Host crashHost = new CrashCollect.Host() {
        public void crashLine(String s) { crashLine = s; menuJs("refresh()"); }
        public void crashDialogClosed() { hideSystemUi(); (menuVisible ? menu : gameView).requestFocus(); }
    };

    @Override protected void onActivityResult(int req, int res, Intent data) {
        if (CrashCollect.onActivityResult(this, prefs, req, res, data, crashHost)) return;
        if (req == PICK_EXPORT) { exportTo(res, data); return; }
        if (files.result(req, res, data)) { picking = false; return; }
        super.onActivityResult(req, res, data);
    }
    @Override protected void onSaveInstanceState(Bundle b) {
        super.onSaveInstanceState(b);
        b.putBoolean("picking", picking);
        b.putInt("pickNext", pickNext);
    }

    /** Fills its parent. */
    private static FrameLayout.LayoutParams match() {
        return new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT);
    }

    /** A WebView for the menu or Link: JavaScript and file access on (both pages load other local files), black behind. */
    @SuppressLint("SetJavaScriptEnabled")
    static WebView makeWebView(Context c) {
        WebView w = new WebView(c);
        noFocusFrame(w);
        WebSettings s = w.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(true);
        s.setAllowFileAccessFromFileURLs(true);
        s.setAllowUniversalAccessFromFileURLs(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setTextZoom(100);
        w.setWebViewClient(new WebViewClient());
        w.setWebChromeClient(new WebChromeClient() {
            /** A page's own error goes into the crash trail (0.14): once while it repeats, and 50 in all. */
            @Override public boolean onConsoleMessage(android.webkit.ConsoleMessage m) {
                if (m.messageLevel() != android.webkit.ConsoleMessage.MessageLevel.ERROR) return false;
                String src = m.sourceId() == null ? "" : m.sourceId(), s = m.message() + " (" + src.substring(src.lastIndexOf('/') + 1) + ":" + m.lineNumber() + ")";
                if (!s.equals(pageError) && pageErrors++ < 50) CrashReport.step("page error: " + s);
                pageError = s;
                return false;
            }
        });
        w.setBackgroundColor(Color.BLACK);
        return w;
    }
    private static String pageError = "";
    private static int pageErrors;

    // ---------------------------------------------------------------- storage
    // The Koudelka folder on shared storage when the app may write there (Android 10 and earlier, permission given),
    // else the app's own external files folder. Disc paths are kept in prefs ("disc1" to "disc4"), as Koudelka Dual 0.1 kept them.
    private boolean hasStorage() {
        return checkSelfPermission(Manifest.permission.READ_EXTERNAL_STORAGE) == PackageManager.PERMISSION_GRANTED;
    }

    private void requestStorage() {
        askedAt = android.os.SystemClock.uptimeMillis();
        requestPermissions(new String[] { Manifest.permission.READ_EXTERNAL_STORAGE, Manifest.permission.WRITE_EXTERNAL_STORAGE }, 1);
    }
    private long askedAt;
    private boolean storageIn, askedByRow, findNext;

    @Override public void onRequestPermissionsResult(int code, String[] perms, int[] res) {
        CrashReport.step("storage permission " + (hasStorage() ? "given" : "not given"));
        int pick = pickNext;
        boolean find = findNext;
        pickNext = -1; findNext = false;
        storageReady(find, pick < 0 && !find);
        if (pick >= 0) choose(pick, false);                // PICK DISC asked for it: now the picker, whatever the answer was (0.17)
        // Refused twice, Android answers by itself at once and shows nothing, so ALLOW FILE ACCESS did nothing (0.14): the app's own page in
        // Android's settings is the only place left to allow it
        if (askedByRow && !hasStorage() && !shouldShowRequestPermissionRationale(Manifest.permission.READ_EXTERNAL_STORAGE)
                && android.os.SystemClock.uptimeMillis() - askedAt < 400) {
            toast("Android doesn't ask again: allow storage for Koudelka Dual under Permissions, then come back");
            try { startActivity(new Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS, android.net.Uri.parse("package:" + getPackageName()))); }
            catch (Exception e) { CrashReport.step("no settings page", e); }
        } else if (find && !hasStorage()) toast("Allow file access first: your discs can't be looked for without it");
        askedByRow = false;
    }

    /** The folders for what the permission allows now, then the discs. After Android's answer, or coming back with it given in the settings. */
    private void storageReady(boolean find, boolean skip) {
        storageIn = hasStorage();
        setupDirs();
        Native.init(sysDir.getAbsolutePath(), saveDir.getAbsolutePath());
        bezel.setFolder(new File(baseDir, "bezels"));
        bezel.setStyle(prefs.getString("bezel", RoomBorder.STYLE));
        applyLayout();
        menuJs("refresh()");
        findDiscs(find);
        if (skip) maybeSkipLauncher();
    }

    private void setupDirs() {
        File ext = new File(Environment.getExternalStorageDirectory(), "Koudelka");
        if (hasStorage() && (ext.isDirectory() || ext.mkdirs()) && ext.canWrite()) baseDir = ext;
        else baseDir = getExternalFilesDir(null) != null ? getExternalFilesDir(null) : getFilesDir();
        sysDir = new File(getFilesDir(), "system");
        saveDir = new File(baseDir, "saves");
        stateDir = new File(baseDir, "states");
        File[] mk = { sysDir, saveDir, stateDir, new File(baseDir, "link"), new File(baseDir, "bezels"), new File(baseDir, Subs.FOLDER) };
        for (File f : mk) f.mkdirs();
        SlotFiles.dropOld(stateDir);   // 0.48: four slots; 5 to 8 of older versions go (CHANGELOG says so)
        File readme = new File(baseDir, "README.txt");
        if (!readme.exists()) {
            try (OutputStream o = new FileOutputStream(readme)) {
                o.write(("Koudelka folder\n\nsaves/    memory card\nstates/   save states\nreports/  crash reports\n"
                        + "link/index.html   Koudelka Link page shown on the second screen (replaces the built-in one)\n"
                        + "subtitles/   your own lines for the movies and story scenes, shown in place of the app's: SC00.srt (the opening) to SC20.srt, SC01_0.srt to SC21_0.srt\n"
                        + "mods.txt  extra mods, one per line:  Name | 80012345 0001\n").getBytes("UTF-8"));
            } catch (Exception ignored) {}
        }
    }

    private String discPath(int slot) { return slot < 0 || slot >= DISCS ? "" : prefs.getString("disc" + (slot + 1), ""); }
    /** It's chosen and there. One on a card that is going out isn't, though it can still be read for a moment (0.19: CardWatch). */
    private boolean discOk(int slot) { String p = discPath(slot); return !p.isEmpty() && !CardWatch.going(files.where, new File(p)) && new File(p).isFile(); }
    private boolean anyDisc() { for (int s = 0; s < DISCS; s++) if (discOk(s)) return true; return false; }

    /**
     * Looking for the discs (DiscFinder): by itself while no disc slot holds a file that's there (first run, or the discs moved), and by FIND MY DISCS
     * (asked) for the ones that are missing. Through the app's own folder, the device's storage and every card, in the background, and only with the
     * storage permission. What it comes across goes to the menu page, which reads each file's own ID before it's chosen (findTake, index.html's
     * findLoop); a disc the player has chosen is never overwritten.
     */
    private volatile DiscFinder.Search search;
    private int searchN;
    private void findDiscs(boolean asked) {
        if (!hasStorage() || search != null && !search.over && !search.stop || !asked && (running || anyDisc())) return;
        final DiscFinder.Search s = new DiscFinder.Search();
        s.asked = asked; s.number = ++searchN;
        for (File top : CardWatch.going(files.where)) s.leave(top);
        search = s;
        final File own = baseDir;
        CrashReport.step("looking for the discs" + (asked ? " (FIND MY DISCS)" : ""));
        new Thread(new Runnable() { public void run() {
            List<File> roots = new ArrayList<File>();
            roots.add(own);
            roots.addAll(FilePick.storages(MainActivity.this, files.where));
            s.run(roots, DiscFinder.DEPTH, DiscFinder.DIRS, DiscFinder.MILLIS);
            CrashReport.step("the search ended: " + (roots.size() - 1) + (roots.size() == 2 ? " storage, " : " storages, ") + s.dirs + " folders" + (s.stop ? ", called off" : s.cut ? ", not all of them" : ""));
        }}, "disc-finder").start();
        menuJs("refresh()");
    }
    private void findStop() { DiscFinder.Search s = search; if (s != null) s.stop = s.told = true; }

    // ---- an SD card or a drive that goes out or comes in while the app is open (0.19: CardWatch)
    private CardWatch cardWatch;
    /** The game was closed because the card with its disc went out: for the launcher's line, until that file is there again, another one is chosen in its place, or a game starts. */
    private static final class Cut {
        int slot; String path; File data;                      // the place it was chosen for, the file that was chosen, and the one a list (.m3u, .cue) leads to: the list can be there without it
        boolean kept;                                          // the player's place was
    }
    private volatile Cut cut;
    private boolean cutOver(Cut c) { return discOk(c.slot) && (!c.path.equals(discPath(c.slot)) || !CardWatch.going(files.where, c.data) && c.data.isFile()); }
    private final CardWatch.Host cardHost = new CardWatch.Host() {
        public void cardGoes(boolean held) {
            DiscFinder.Search s = search;
            if (s != null) for (File top : CardWatch.going(files.where)) s.leave(top);
            files.cardGoes(held);
            if (running && (held || driveGoes())) closeForCard();
            else discsMoved();
        }
        public void closeFiles() { closeDisc1(); closePick(); for (int i = 0; i < DISCS; i++) raClose(i); }
        public void cardCame(File top) {
            DiscFinder.Search s = search;
            if (s == null || !s.also(top)) findDiscs(false);     // the discs may be on it: only while none is there
            discsMoved();
        }
        public void cardGone() { discsMoved(); }
        public boolean inFront() { return resumed; }
    };
    /** The launcher and DISCS show which discs are there. In play the menu isn't up; it's read when it comes up. */
    private void discsMoved() { if (menuVisible) menuJs("refresh()"); }
    /** The place of the file that's in the drive: a list (.m3u) the game was started from has all its discs in one. */
    private int driveSlot() { return isM3u(discPath(bootSlot)) ? bootSlot : currentDisc(); }
    /** The disc in the drive is on a card that's going: its own file, the list (.m3u) the game was started from, or the file that a list leads to. */
    private boolean driveGoes() {
        File f = new File(discPath(driveSlot()));
        return CardWatch.going(files.where, f) || CardWatch.going(files.where, DiscFile.data(f));
    }
    /** The card with the disc that's in the drive goes out. Five seconds on, Android ends the app if that file is still open, so the game is closed as QUIT TO TITLE closes it, with
     *  the place kept, and the launcher says why. To 0.18 the app was gone at once, with nothing kept but the last safety save. */
    private void closeForCard() {
        int d = currentDisc();
        Cut c = new Cut();
        c.slot = driveSlot();
        c.path = discPath(c.slot);
        c.data = DiscFile.data(new File(c.path));
        boolean kept = c.kept = saveOnLeave();
        stopGame();
        cut = c;
        CrashReport.step("the card with Disc " + (d + 1) + " goes out: the game was closed" + (kept ? ", the place kept" : ""));
        showMenu(true);
        menuJs(kept ? "openLauncher('cont')" : "openLauncher()");   // the pointer on CONTINUE, for when the card is back
        if (!resumed) menuJs("sceneSleep()");
    }
    /** The disc isn't there because its card isn't in: then the card has to go back, not another file be picked. */
    private boolean cardOut(int slot) { String p = discPath(slot); return !p.isEmpty() && cardWatch.out(new File(p)); }
    /** What to say of a disc that isn't there: `say`, or that its card is out. */
    private String orCard(int slot, String say) { return cardOut(slot) ? "Disc " + (slot + 1) + " is on the SD card, which is out. Put the card back first." : say; }
    /** The same for the SAVE STATES page. */
    private String first(int slot) { return cardOut(slot) ? "PUT THE SD CARD BACK FIRST" : "PICK DISC " + (slot + 1) + " FIRST"; }

    // ---- choosing files in Android's own picker (0.17: FilePick)
    private FilePick files;
    /** the picker is up, or its answer hasn't come yet: an app that Android made anew meanwhile stays on the launcher */
    private boolean picking;
    /** what was asked for (a request code of FilePick's), while Android asks about the storage permission; -1 nothing */
    private int pickNext = -1;
    private final FilePick.Host pickHost = new FilePick.Host() {
        public File folder() { return baseDir; }
        public String disc(int slot) { return discPath(slot); }
        public File likely() { DiscFinder.Search s = search; return s == null ? null : s.likely; }
        public void changed() { menuJs("refresh()"); }
        public void small(int kind, String name, byte[] b) {
            if (kind == FilePick.CARD) { if (b == null) toast(CardFile.READ_FAILED); else importCard(b); return; }
            toast(b == null ? "That file couldn't be read" : importBios(name, b) ? "BIOS added" : "That isn\u2019t a 512 KB PlayStation BIOS file");
            menuJs("refresh()");
        }
    };
    /** PICK DISC, BIOS and IMPORT SAVE. A disc is played from where it is, which takes the storage permission: that's asked for first (ask), and the picker opens
     *  after the answer either way, since a disc picked without it can still be copied in. No picker on the device: the menu's own list (pickOwn). */
    private void choose(int code, boolean ask) {
        if (running) return;
        boolean may = hasStorage();
        if (!may && ask && code >= FilePick.DISC) { pickNext = code; requestStorage(); return; }
        if (files.open(code)) { picking = true; return; }
        if (may) menuJs("pickOwn('" + (code == FilePick.BIOS ? "bios" : code == FilePick.CARD ? "card" : "disc") + "'," + Math.max(0, code - FilePick.DISC) + ")");
        else if (ask) { pickNext = code; requestStorage(); }
        else toast("Allow file access first");
    }

    // Disc 1's sectors for Link's page, which reads what it shows from the disc (none of it is in the APK). A .cue or .m3u only points at the file that has them,
    // so this follows it (DiscFile). The file stays open between reads: a .chd takes thousands of small ones, and opening a file on shared storage isn't free.
    private String disc1For;
    private File disc1File;
    private RandomAccessFile disc1Open;
    private synchronized File disc1Data() {
        String p = discPath(0);
        if (CardWatch.going(files.where, new File(p))) return null;
        if (!p.equals(disc1For)) {
            closeDisc1();
            disc1For = p;
            disc1File = p.isEmpty() ? null : DiscFile.data(new File(p));
        }
        return CardWatch.going(files.where, disc1File) ? null : disc1File;
    }
    private synchronized void closeDisc1() {
        try { if (disc1Open != null) disc1Open.close(); } catch (Exception ignored) {}
        disc1Open = null;
        disc1For = null;                                   // a list is followed anew: its disc may have been away with a card (0.19)
    }
    /** Base64, or "ERR:why". */
    private synchronized String readDisc1(double off, int len) {
        if (len <= 0 || len > (16 << 20)) return "ERR:bad length";
        try {
            File f = disc1Data();
            if (f == null) return "ERR:no disc chosen";
            if (disc1Open == null) disc1Open = new RandomAccessFile(f, "r");
            byte[] b = new byte[len];
            disc1Open.seek((long) off);
            int n = 0, r;
            while (n < len && (r = disc1Open.read(b, n, len - n)) > 0) n += r;
            return Base64.encodeToString(b, 0, n, Base64.NO_WRAP);
        } catch (Exception e) {
            closeDisc1();
            return "ERR:" + e.getClass().getSimpleName() + ": " + e.getMessage();
        }
    }

    /** Subsequent boots: go straight into the game when the launcher is switched off (picking up where you left off, if on). */
    private void maybeSkipLauncher() {
        if (running || prefs.getBoolean("showAtStart", true)) return;
        if (resumeOn() && resumeInfo() != null) { continueGame(); return; }
        int boot = prefs.getInt("bootDisc", 0);
        if (discOk(boot)) startGame();
    }

    // ---------------------------------------------------------------- options
    /** The core's settings (pcsx_rearmed_* variables); BIOS and high-res 3D come from Settings, the rest is fixed. */
    private void applyCoreOptions() {
        Native.setVariable("pcsx_rearmed_bios", prefs.getBoolean("hleBios", false) ? "HLE" : "auto");
        Native.setVariable("pcsx_rearmed_drc", "enabled");
        Native.setVariable("pcsx_rearmed_frameskip_type", "disabled");
        Native.setVariable("pcsx_rearmed_neon_enhancement_enable", prefs.getBoolean("hires", false) ? "enabled" : "disabled");
        Native.setVariable("pcsx_rearmed_neon_enhancement_no_main", "disabled");
        Native.setVariable("pcsx_rearmed_memcard1", "libretro");
        Native.setVariable("pcsx_rearmed_memcard2", "disabled");
        Native.setVariable("pcsx_rearmed_display_fps_v2", "disabled");
        Native.setVariable("pcsx_rearmed_show_bios_bootlogo", "disabled");
        Native.setVariable("pcsx_rearmed_spu_interpolation", "simple");
        Native.setVariable("pcsx_rearmed_analog_combo", "l3+r3");
        Native.setVariable("pcsx_rearmed_psxclock", "auto");       // Emu raises it in a fight, with NO SLOWDOWN on (0.14)
        emu.resetClock();
    }

    /**
     * Touch controls and the on-screen stick: AUTO (the default), ON or OFF, prefs touchMode and stickMode (0, 1, 2). AUTO shows
     * them only while no controller is connected; a handheld's own buttons count (the Thor's and the Pocket Duo's do), so there
     * they stay hidden, and a pad that connects or goes hides or brings them back at once (padWatch). The Dual Playbook's standard
     * (05 "Touch pad", should-be-standard item 20), as Vagrant Story Dual 0.26 has it. Until 0.48 both were plain switches, on by
     * default, so the pad sat over the game on both of those handhelds (touch point evaluation, 4 Dec).
     */
    static final int AUTO = 0, ON = 1, OFF = 2;
    boolean hasController() {
        for (int id : InputDevice.getDeviceIds()) {
            InputDevice d = InputDevice.getDevice(id);
            if (d == null || d.isVirtual()) continue;
            int s = d.getSources();
            if ((s & InputDevice.SOURCE_GAMEPAD) == InputDevice.SOURCE_GAMEPAD || (s & InputDevice.SOURCE_JOYSTICK) == InputDevice.SOURCE_JOYSTICK) return true;
        }
        return false;
    }
    /** TOUCH OPACITY (0.9, Dual Playbook 05): 70% unless set, 20 to 100 (until 0.8 55%, 15 to 100: a saved 15 reads as 20). */
    int padOpacity() { return Math.max(20, Math.min(100, prefs.getInt("opacity", 70))); }
    /** A default that changes with a version reaches an install that has the old one only through here (Dual Playbook 05): the pref
     *  "defaults" is the last version that has been through, so each step runs once. */
    private static final int DEFAULTS = 24;
    private void upgradeDefaults() {
        if (prefs.getInt("defaults", 0) >= DEFAULTS) return;
        SharedPreferences.Editor e = prefs.edit();
        // Xenogears Dual 0.48 and before kept two booleans: an explicit OFF carries over, anything else starts on AUTO
        if (!prefs.contains("touchMode")) e.putInt("touchMode", prefs.contains("touch") && !prefs.getBoolean("touch", true) ? OFF : AUTO);
        if (!prefs.contains("stickMode")) e.putInt("stickMode", prefs.contains("stick") && !prefs.getBoolean("stick", true) ? OFF : AUTO);
        // 0.24: BORDER is the room by default. Until then it was GAME WINDOW, so where that is stored it goes, this once. OFF and a player's own
        // picture stay, and so does whatever is chosen from now on
        if ("window".equals(prefs.getString("bezel", null))) e.remove("bezel");
        e.putInt("defaults", DEFAULTS).apply();
    }
    private final android.hardware.input.InputManager.InputDeviceListener padWatch = new android.hardware.input.InputManager.InputDeviceListener() {
        public void onInputDeviceAdded(int id) { padsChanged(); }
        public void onInputDeviceRemoved(int id) { padsChanged(); }
        public void onInputDeviceChanged(int id) { padsChanged(); }
    };
    private void padsChanged() { applyInputOptions(); applyLayout(); menuJs("refresh()"); }

    /** Touch pad, picture and stick settings from prefs (called whenever Settings changes one, and when pads come and go). */
    private void applyInputOptions() {
        boolean pads = hasController();
        int tm = prefs.getInt("touchMode", AUTO), sm = prefs.getInt("stickMode", AUTO);
        pad.setVisibility(tm == ON || (tm == AUTO && !pads) ? View.VISIBLE : View.GONE);
        pad.opacity = padOpacity() / 100f;
        pad.showStick = sm == ON || (sm == AUTO && !pads);
        pad.relayout();
        gameView.smooth = prefs.getBoolean("smooth", true);
        gameView.integerScale = prefs.getBoolean("integer", false);
        Native.setStickDpad(prefs.getBoolean("stickDpad", true), prefs.getInt("stickThreshold", 40) * 32767 / 100);
        emu.muted = prefs.getBoolean("muted", false);
        emu.noSlowdown = prefs.getBoolean("overclock", true);
        gameView.look.screen = prefs.getInt("screen", 0);          // SCREEN LOOK (0.14): 0 off, 1 LCD grid, 2 CRT curved, 3 CRT flat
        fpsTick.run();
    }

    // ---------------------------------------------------------------- layout
    /**
     * Places the game pane, Link and the menu. SCREEN LAYOUT (LayoutPick) says whether Link is a panel over the game; if not, a spanned
     * Duo has the game on one half and Link on the other, and a real second display has Link's window (LinkPresentation). SWAP SCREENS
     * flips the halves or, from 0.14, moves the game's pane to the second display and Link here. With neither, the game fills the
     * screen, or shares it with Link when "Link on this screen" is on. Also works out the bezel's picture area and where the touch pad
     * starts. It runs again whenever a display comes or goes, so AUTO follows.
     */
    void applyLayout() {
        hideSystemUi();                                    // the status bar came back over the launcher on the Retroid after waking (MML Dual)
        int w = root.getWidth(), h = root.getHeight();
        if (w == 0 || h == 0) return;
        Rect hinge = Duo.hingeInWindow(this);
        spanned = hinge != null;
        boolean swap = prefs.getBoolean("swapScreens", false), wantLink = prefs.getBoolean("link", true);
        Rect whole = new Rect(0, 0, w, h), g = whole, l = null, a = null, bb = null;
        boolean gameAway = false;                          // the game's pane is on the second display
        if (hinge != null) {
            boolean vertical = hinge.height() >= hinge.width();
            a = vertical ? new Rect(0, 0, hinge.left, h) : new Rect(0, 0, w, hinge.top);
            bb = vertical ? new Rect(hinge.right, 0, w, h) : new Rect(0, hinge.bottom, w, h);
        }
        Display second = secondDisplay();
        int mode = wantLink && LayoutPick.panel(layoutPick(), hinge != null, second != null) ? 1 : 0;
        if (mode == 1) {
            closePresentation();
            g = l = hinge == null ? whole : swap ? bb : a;  // the game as it is without Link (with its bezel), Link's page over it, see-through but for its arrow and panel
        } else if (hinge != null) {
            closePresentation();
            g = swap ? bb : a;
            l = swap ? a : bb;
        } else {
            if (wantLink && second != null) openPresentation(second);
            else closePresentation();
            if (presentation != null && swap) {
                android.graphics.Point p = new android.graphics.Point();
                presentation.getDisplay().getRealSize(p);
                g = new Rect(0, 0, p.x, p.y);
                l = whole;
                gameAway = true;
            } else if (presentation != null) ensureLink(presentation.host);
            else if (linkOnPhone) {
                Rect r1 = h > w ? new Rect(0, 0, w, h / 2) : new Rect(0, 0, w / 2, h), r2 = h > w ? new Rect(0, h / 2, w, h) : new Rect(w / 2, 0, w, h);
                g = swap ? r2 : r1;
                l = swap ? r1 : r2;
                if (padUp && !menuVisible) l = whole;      // the signing field covers the whole screen, the game's half too
            }
        }
        if (!wantLink) l = null;
        homeGamePane(gameAway ? presentation.host : root);
        emu.displayHz = (gameAway ? presentation.getDisplay() : getWindowManager().getDefaultDisplay()).getRefreshRate();
        setRailMode(mode);
        place(gamePane, g);
        if (l != null) { place(linkPane, l); linkPane.setVisibility(View.VISIBLE); ensureLink(linkPane); }
        else { linkPane.setVisibility(View.GONE); if (presentation == null) dropLink(); }
        place(menu, gameAway ? whole : g);
        boolean portrait = g.height() > g.width() * 1.15f;
        gameView.alignTop = portrait && pad.getVisibility() == View.VISIBLE;
        int n = WidePick.columns(g.width(), g.height(), gameView.integerScale);    // WIDESCREEN (0.25): fights, the title and the other flat screens
        wideHere = n > 0;
        if (!prefs.getBoolean("wide", true)) n = 0;
        if (n != wideN) { wideN = n; Native.setWide(n); }
        Rect area = bezel.pictureArea(g.width(), g.height(), gameView.alignTop);
        gameView.fitArea = area;
        int[] pic = gameView.gameRect(g.width(), g.height());
        pad.gameBottom = portrait ? pic[1] + pic[3] + bezel.below(g.width(), g.height(), pic) : 0;
        if (n > 0) bezel.place(g.width(), g.height(), gameView.rect(g.width(), g.height(), n - WidePick.OWN));      // the other place it has: both are kept
        bezel.place(g.width(), g.height(), pic);
        bezel.invalidate();
        subView.invalidate();
        pad.relayout();
        menuJs("layoutChanged()");
        // Moving a pane between windows can take the key focus with it, and the menu page draws its cursor only while it has it
        // (Vagrant Story Dual 0.37); in play the game keeps it, except while a text box on Link's page has the keyboard
        if (menuVisible) { if (!menu.hasFocus()) menu.requestFocus(); }
        else if (!linkTyping && !gameView.hasFocus()) gameView.requestFocus();
    }

    // ---------------------------------------------------------------- the single-screen layout (0.23, 0.24, 0.38)
    // Link's whole page in a panel that slides in from the right, over the game laid out as it is without Link; a see-through arrow
    // on the screen's right edge, or the Link panel hotkey, slides it. Mode 2 (Link's quick-info bars either side of a 4:3 game,
    // railDraw in the page) was the 16:9 layout until 0.37; the page still has it, the app no longer asks for it.
    /** PICTURE > SCREEN LAYOUT (0.14): AUTO, SINGLE SCREEN or SECOND SCREEN, LayoutPick's numbers */
    int layoutPick() {
        return LayoutPick.pick(prefs.contains("layout"), prefs.getInt("layout", LayoutPick.AUTO), prefs.getBoolean("rails", false) || prefs.getBoolean("linkPanel", false));
    }
    /** WIDESCREEN: the game's pane has room for a wide picture, and the columns the core was told (0: off, or no room) */
    private volatile boolean wideHere;
    private volatile int wideN;
    /** there are two places to swap: the Duo's halves, a second display, or this screen's two */
    boolean canSwap() { return spanned || prefs.getBoolean("link", true) && railMode == 0 && (presentation != null || linkOnPhone); }
    /** what's showing: 0 off, 1 Link's panel; read by Link's page and by RailPane */
    private volatile int railMode;
    /** the page's panel width and arrow size, as fractions of the screen: its sizes snap to whole pixels, so it reports what they came to */
    private volatile double railPanelW = 2 / 3.0, railArrowW = 0.06, railArrowH = 0.14;
    /** Link's panel is out */
    private volatile boolean railDrawerOpen;

    /** Link's signing field is up over the whole screen (0.14), and when it last went: the tap that shut it mustn't reach the game */
    private volatile boolean padUp;
    private volatile long padShutAt;
    private void setPadUp(boolean on) {
        if (padUp == on) return;
        if (!on) padShutAt = android.os.SystemClock.uptimeMillis();
        padUp = on;
        ui.post(new Runnable() { public void run() { if (linkOnPhone && railMode == 0) applyLayout(); } });
    }
    /** The controller's Back: the field goes and the page keeps what was drawn, unsaved. */
    private void dropPad() {
        if (!padUp) return;
        setPadUp(false);
        if (link != null) link.evaluateJavascript("window.onPadShut&&onPadShut()", null);
    }

    /** Link's page picks its layout when it loads, so a change reloads it; the menu's rows follow what was found. */
    private void setRailMode(int mode) {
        if (mode == railMode) return;
        boolean on = mode != 0;
        railMode = mode;
        railDrawerOpen = false;
        padUp = false;
        linkPane.setBackgroundColor(on ? Color.TRANSPARENT : Color.BLACK);
        if (link != null) { link.setBackgroundColor(on ? Color.TRANSPARENT : Color.BLACK); link.loadUrl(linkUrl()); }
        menuJs("refresh()");
    }

    /**
     * Holds Link's page. Over the game, touches pass through to the touch pad beneath; the page only takes them on the arrow
     * and, when it's out, on the panel. While its signing field is up it takes them all.
     */
    private final class RailPane extends FrameLayout {
        RailPane(Context c) { super(c); }
        @Override public boolean dispatchTouchEvent(MotionEvent e) {
            if (railMode != 0 && !padUp && e.getActionMasked() == MotionEvent.ACTION_DOWN) {
                if (android.os.SystemClock.uptimeMillis() - padShutAt < 250) return true;
                int w = getWidth(), h = getHeight();
                float x = e.getX(), y = e.getY();
                int edge = railDrawerOpen ? (int) (w - w * railPanelW) : w;     // Link's #railBtn sits against this edge, half way up
                boolean onArrow = Math.abs(y - h / 2f) <= h * railArrowH / 2 && x >= edge - w * railArrowW && x < edge;
                if (!onArrow && x < edge) return false;
            }
            return super.dispatchTouchEvent(e);
        }
    }

    private static void place(View v, Rect r) {
        FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(r.width(), r.height());
        lp.leftMargin = r.left; lp.topMargin = r.top;
        v.setLayoutParams(lp);
    }

    private Display secondDisplay() {
        for (Display d : displays.getDisplays(DisplayManager.DISPLAY_CATEGORY_PRESENTATION))
            if (d.getDisplayId() != Display.DEFAULT_DISPLAY) return d;
        return null;
    }

    private void openPresentation(Display d) {
        if (presentation != null && presentation.getDisplay().getDisplayId() == d.getDisplayId()) return;
        closePresentation();
        try {
            presentation = new LinkPresentation(this, d);
            final LinkPresentation mine = presentation;
            presentation.setOnDismissListener(new android.content.DialogInterface.OnDismissListener() {
                public void onDismiss(android.content.DialogInterface di) {
                    // closed by something other than us (system, other app): put Link back on the bottom screen
                    if (presentation == mine) {
                        if (link != null && link.getParent() == mine.host) mine.host.removeView(link);
                        if (gamePane.getParent() == mine.host) homeGamePane(root);
                        presentation = null;
                        if (!isFinishing() && resumed) ui.postDelayed(new Runnable() { public void run() { applyLayout(); } }, 400);
                    }
                }
            });
            presentation.show();
            if (!prefs.getBoolean("swapScreens", false)) ensureLink(presentation.host);
        } catch (Throwable t) {
            presentation = null;
            toast("Couldn't open the second screen: " + t.getMessage());
        }
    }

    private void closePresentation() {
        if (presentation == null) return;
        LinkPresentation p = presentation;
        presentation = null;                     // first, so onDismiss knows we closed it on purpose
        if (link != null && link.getParent() == p.host) p.host.removeView(link);
        if (gamePane.getParent() == p.host) homeGamePane(root);
        try { p.dismiss(); } catch (Throwable ignored) {}
    }

    /** The game's pane lives in the main window, or in the second display's while SWAP SCREENS is on there (0.14; to 0.13 the row did
     *  nothing with a real second display). Its GL surface is made again in the new window; the game itself doesn't notice. */
    private void homeGamePane(ViewGroup to) {
        if (gamePane.getParent() == to) return;
        CrashReport.step(to == root ? "the game's pane is on this display" : "the game's pane is on the second display (swap screens)");
        if (gamePane.getParent() != null) ((ViewGroup) gamePane.getParent()).removeView(gamePane);
        to.addView(gamePane, 0, new FrameLayout.LayoutParams(0, 0));
    }

    private void ensureLink(FrameLayout host) {
        if (link != null && link.getParent() == host) return;
        if (link != null) {
            ViewGroup p = (ViewGroup) link.getParent();
            if (p != null) p.removeView(link);
            if (link.getContext() != host.getContext()) { link.destroy(); link = null; }
        }
        if (link == null) {
            link = makeWebView(host.getContext());
            linkFocus(false);                              // a tap on Link never takes the controller from the game
            link.addJavascriptInterface(new LinkBridge(), "KoudelkaLink");
            link.addJavascriptInterface(new LinkNative(), "Native");   // what Koudelka Link's web app talks to (its Android app's bridge)
            if (railMode != 0) link.setBackgroundColor(Color.TRANSPARENT);
            padUp = false;
            link.loadUrl(linkUrl());
        }
        host.addView(link, match());
    }

    /** Link has no place to be (LINK off, or SECOND SCREEN with none there): its page ends. To 0.13 it was only taken off the screen, and
     *  went on reading the game several times a second. */
    private void dropLink() {
        if (link == null) return;
        if (link.getParent() != null) ((ViewGroup) link.getParent()).removeView(link);
        link.destroy();
        link = null;
        linkTyping = padUp = false;
    }

    /** Link's page takes the key focus only while one of its text boxes has the keyboard (0.14, Dual Playbook 05 "Input focus"). */
    private volatile boolean linkTyping;
    private void linkFocus(boolean on) {
        linkTyping = on;
        if (link == null) return;
        link.setFocusable(on);
        link.setFocusableInTouchMode(on);
        if (on) link.requestFocus(); else (menuVisible ? menu : gameView).requestFocus();
    }

    /** Koudelka/link/index.html if the player put their own Link page there, else the built-in one. */
    private String linkUrl() {
        File user = new File(baseDir, "link/index.html");
        return user.isFile() ? "file://" + user.getAbsolutePath() : "file:///android_asset/link/index.html";
    }

    // ---------------------------------------------------------------- Link on a second display
    /** Link's window on a second display. It can't be closed by B/BACK and never takes the controller from the game. */
    class LinkPresentation extends Presentation {
        final FrameLayout host;
        LinkPresentation(Context c, Display d) {
            super(c, d);
            host = new FrameLayout(getContext());
            host.setBackgroundColor(Color.BLACK);
        }
        @Override protected void onCreate(Bundle b) {
            super.onCreate(b);
            setCancelable(false);
            setCanceledOnTouchOutside(false);
            // Touch still works on the Link screen, but it never takes keyboard/controller focus from the game,
            // so B (which Android falls back to BACK when nothing handles it) can't close it.
            getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON
                    | WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE
                    | WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL);
            setContentView(host);
        }
        // if it does get focus anyway, every button goes to the game
        @Override public boolean dispatchKeyEvent(KeyEvent e) { return MainActivity.this.dispatchKeyEvent(e); }
        @Override public boolean dispatchGenericMotionEvent(MotionEvent e) {
            return MainActivity.this.dispatchGenericMotionEvent(e) || super.dispatchGenericMotionEvent(e);
        }
        @Override public void onBackPressed() { }
    }

    // ---------------------------------------------------------------- window events
    // Displays coming and going, rotation and folding, and keeping the app full screen (immersive).
    @Override public void onDisplayAdded(int id) { CrashReport.step("display " + id + " added"); applyLayout(); menuJs("refresh()"); }
    @Override public void onDisplayRemoved(int id) { CrashReport.step("display " + id + " removed"); applyLayout(); menuJs("refresh()"); }
    @Override public void onDisplayChanged(int id) { }

    @Override public void onConfigurationChanged(Configuration c) {
        super.onConfigurationChanged(c);
        hideSystemUi();
        ui.postDelayed(new Runnable() { public void run() { applyLayout(); } }, 150);
    }

    private void hideSystemUi() {
        getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
                | View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                | View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
                | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN);
    }

    @Override public void onWindowFocusChanged(boolean f) {
        super.onWindowFocusChanged(f);
        if (f) { hideSystemUi(); if (presentation == null && secondDisplay() != null && prefs.getBoolean("link", true)) applyLayout(); }
        else letGo();                                      // the notification shade or a box over the game: a key's release may not come
    }

    // ---------------------------------------------------------------- game
    /** START: boots the disc picked as "Boot" in the launcher. */
    void startGame() { startGame(prefs.getInt("bootDisc", 0), null, 0); }

    /** The SAVE STATES page's answer when a slot didn't load: LOAD FAILED, or the reason. */
    private void loadSaid(int slot, String why) { if (slot > 0) menuJs("stateDone(" + slot + ",false,'load'," + JSONObject.quote(why) + ")"); }
    private static boolean isM3u(String p) { return p.toLowerCase(Locale.US).endsWith(".m3u"); }

    /**
     * Boots disc `boot` (0-3), then queues the others, each in its place (discPlaces); with a state file, jumps straight into it.
     * fromSlot: 1-4 LOAD STATE in the launcher, 0 START or CONTINUE, -1 a state that needs another disc booted first (loadInto).
     * A slot that won't load leaves the game off and the launcher's SAVE STATES page saying LOAD FAILED. True when the game is on.
     */
    boolean startGame(int boot, File state, int fromSlot) {
        if (importing) { toast("Still putting the imported save in place"); loadSaid(fromSlot, ""); return false; }
        if (running) { showMenu(false); return true; }
        CrashReport.step((state == null ? "START" : fromSlot == 0 ? "CONTINUE" : fromSlot > 0 ? "LOAD STATE (slot " + fromSlot + ")" : "a state that boots another disc")
                + ", Disc " + (boot + 1));
        if (!discOk(boot)) {                               // gone since the page was drawn: it's read again (0.19)
            toast(orCard(boot, "Pick Disc " + (boot + 1) + " first"));
            loadSaid(fromSlot, first(boot));
            menuJs("refresh()");
            return false;
        }
        titleMusic.stop();                                 // silent at once, and the disc free if its music is being read (0.14)
        findStop();
        String path = discPath(boot);
        applyCoreOptions();
        int padType = prefs.getInt("padType", 0);
        File pf = new File(path);
        CrashReport.step("loading the disc (" + pf.getName().replaceAll("^.*\\.", ".") + ", " + pf.length() + " bytes, pad " + padType + ")");
        // one memory card shared by all four discs; the native side refuses another game's disc before it opens the card
        if (!Native.loadGame(path, cardFile().getAbsolutePath(), padType)) {
            int why = Native.cardStatus();
            CrashReport.step("disc not loaded: " + (why == 4 ? "its ID is " + Native.badDisc() : why == 3 ? "the memory card can't be read" : "the core refused it"));
            toast(why == 4 ? pf.getName() + " isn't Koudelka (USA): its ID is " + Native.badDisc()
                    : why == 3 ? "The memory card file can't be read, so the game wasn't started: " + CrashCollect.shortPath(cardFile())
                    : "Couldn't load " + pf.getName() + (path.getBytes(java.nio.charset.StandardCharsets.UTF_8).length > 255 ? ": its folders and name are too long together" : ""));      // the core's own limit (0.20)
            loadSaid(fromSlot, "");
            menuJs("musicWake()");                         // still the launcher
            return false;
        }
        bootSlot = boot;
        discPlaces(boot);
        running = true;
        devUsed = false;
        crashLine = null;
        cut = null;
        applyRewind();
        gameId = Native.gameId();
        CrashReport.step("disc loaded: game ID " + gameId + ", memory card " + Native.cardStatus());
        if (Native.cardStatus() == 2) toast("The memory card file wasn't a formatted card. Kept a copy in saves/ and started a fresh card.");
        int is = CrashReport.discOf(gameId);
        if (is >= 0 && is != boot && !isM3u(path)) toast("The file for Disc " + (boot + 1) + " is Disc " + (is + 1) + ". Check CHANGE DISCS.");
        applyMods();
        sessionFromSave = false;
        if (state != null) {
            if (loadStateFile(state)) { sessionFromSave = true; devUsed |= SlotFiles.dev(state); }
            else if (fromSlot != 0) { stopGame(); loadSaid(fromSlot, ""); menuJs("musicWake()"); return false; }
            else toast("Couldn't pick up where you left off. Starting the disc instead.");
        }
        // RetroAchievements: the set for the disc in the drive now (a state may have put another one in). Fresh: no state, so
        // the set's counts start again. A disc not read for its hash yet: the menu page reads it, and raHashDone brings it.
        String hash = raHash(currentDisc());
        ra.gameStart(hash, !sessionFromSave);
        if (hash.isEmpty() && ra.on()) menuJs("window.raHashNow&&raHashNow()");
        sessionStart = emu.frameCount;
        lastSafety = emu.frameCount;
        emu.paused = false;
        CrashReport.step("game running: Disc " + (currentDisc() + 1) + (sessionFromSave ? ", from a state" : ", from the title") + (wideN > 0 ? ", widescreen with " + wideN + " columns" : ""));
        emu.start();
        showMenu(false);
        applyLayout();
        if (link != null) link.loadUrl(linkUrl());
        if (fromSlot > 0) osd("LOADED SLOT " + fromSlot);
        return true;
    }

    /** Every disc in its place (0.14): the boot disc, then the others from Disc 1 up, one not chosen held by the boot disc's own file. To
     *  0.13 the queue had only the chosen ones, so a state saved with other discs chosen could name the wrong one. */
    private void discPlaces(int boot) {
        if (isM3u(discPath(boot))) {                       // the list has the discs in order
            int n = Math.max(1, Math.min(DISCS, Native.discCount()));
            int[] s = new int[n]; boolean[] own = new boolean[n];
            for (int i = 0; i < n; i++) { s[i] = i; own[i] = true; }
            discSlot = s; placeOwn = own;
            return;
        }
        int[] order = SlotFiles.places(boot);
        boolean[] own = new boolean[order.length];
        own[0] = true;
        int n = 1;
        for (int i = 1; i < order.length; i++) {
            boolean mine = discOk(order[i]) && !isM3u(discPath(order[i]));
            if (Native.appendDisc(mine ? discPath(order[i]) : discPath(boot)) < 0) break;
            own[i] = mine;
            n++;
        }
        discSlot = Arrays.copyOf(order, n);
        placeOwn = Arrays.copyOf(own, n);
    }
    /** The core's place for a disc (0-3) that's in the queue itself, or -1. */
    private int placeOf(int disc) {
        int[] s = discSlot; boolean[] own = placeOwn;
        for (int i = 0; i < s.length; i++) if (s[i] == disc && own[i]) return i;
        return -1;
    }
    /** Loads a state with its disc put in the drive first (0.14). Left to the load, the change of disc reaches the game as a lid opened in
     *  the middle of what it was reading, and it stands still for 7 to 13 seconds (tests/scripts/kd_state_disc_test.py: 430 to 760
     *  frames against 40). A state with no note says its disc only by being loaded: once more then, with that disc in. A load that fails
     *  puts the old disc back. */
    private boolean loadStateFile(File state) {
        int was = Native.discIndex();
        settleDisc(state);
        int in = Native.discIndex();
        boolean ok = Native.loadState(state.getAbsolutePath());
        if (ok && Native.discIndex() != in) ok = Native.loadState(state.getAbsolutePath());
        if (ok) settleDisc(state);
        else if (Native.discIndex() != was) Native.setDisc(was);
        return ok;
    }
    /** The disc a state's note names goes in, if the drive has another. After a load too: a state from 0.13 or before, saved with other discs
     *  chosen, comes back with the wrong one. A state with no note stays as it is. */
    private void settleDisc(File state) {
        int d = SlotFiles.disc(state, -1), p = d < 0 ? -1 : placeOf(d);
        if (p < 0 || Native.discIndex() == p) return;
        CrashReport.step("the state is on Disc " + (d + 1) + ": put in");
        Native.setDisc(p);
    }
    /** The disc a state needs that isn't there (the one booted first, or the one in the drive), or -1. */
    private int missingDisc(File state, int dflt) {
        int boot = SlotFiles.boot(state, dflt);
        if (!discOk(boot)) return boot;
        int d = SlotFiles.disc(state, boot);
        return isM3u(discPath(boot)) || discOk(d) ? -1 : d;
    }

    /** LOAD STATE in the launcher (no game on): starts the game from slot n, booting the disc that was booted first when it was saved. */
    void startFromSlot(int n) {
        if (running) return;   // the page asks loadState then
        File f = statePath(n);
        int dflt = prefs.getInt("bootDisc", 0);            // a slot saved by 0.1 has no note: the disc START boots
        if (n < 1 || n > SLOTS || !f.isFile()) { loadSaid(n, ""); return; }
        if (!Native.wholeState(f.getAbsolutePath())) { loadSaid(n, DAMAGED); return; }
        int d = missingDisc(f, dflt);
        if (d >= 0) { toast(orCard(d, "Pick Disc " + (d + 1) + " first")); loadSaid(n, first(d)); return; }
        startGame(SlotFiles.boot(f, dflt), f, n);
    }

    interface Loaded { void done(boolean ok, String why); }
    private static final String DAMAGED = "THE SAVE FILE IS DAMAGED";
    /**
     * Every load into a running game (the pause menu's, Link's, the quick load and L3 & L2) goes through here, on the UI thread; so does
     * the answer. A state saved with another disc booted first starts the game again from that disc, since a state names its disc by
     * place (0.14: only the launcher's LOAD did that; the others came back with the wrong disc in). The file is looked at first, and
     * where you are is kept for CONTINUE, so a load that fails never costs the game that was on.
     */
    void loadInto(final File f, final Loaded then) {
        if (!running || !f.isFile()) { then.done(false, ""); return; }
        if (!Native.wholeState(f.getAbsolutePath())) { CrashReport.step("a state that isn't whole, " + f.length() + " bytes: not loaded"); then.done(false, DAMAGED); return; }
        int d = missingDisc(f, bootSlot);
        if (d >= 0) { then.done(false, first(d)); return; }
        int boot = SlotFiles.boot(f, bootSlot);
        if (boot != bootSlot) {
            saveOnLeave();
            stopGame();
            boolean ok = startGame(boot, f, -1);
            if (!ok) { showMenu(true); menuJs("openLauncher()"); }
            then.done(ok, "");
            return;
        }
        emu.post(new Runnable() { public void run() {
            final boolean ok = loadStateFile(f);
            if (ok) { sessionFromSave = true; devUsed = SlotFiles.dev(f) || modsOn || codesOn(); raAfterLoad(true); }
            CrashReport.step(ok ? "state loaded" : "state not loaded");
            ui.post(new Runnable() { public void run() { then.done(ok, ""); } });
        }});
    }

    // ---------------------------------------------------------------- continue + save-state pictures
    // The place to CONTINUE from is a save state plus its picture and a small file naming the disc it was on. It's
    // written when the app leaves the game (saveOnLeave) and every 5 minutes of play (safetySave).
    File resumeState() { return new File(stateDir, "Koudelka.resume.state"); }
    private File resumeMeta() { return new File(stateDir, "Koudelka.resume.json"); }
    boolean resumeOn() { return prefs.getBoolean("resume", true); }

    /** {disc, t} for the place to CONTINUE from, or null if there isn't one. */
    JSONObject resumeInfo() {
        File f = resumeState();
        if (!f.isFile()) return null;
        JSONObject o;
        try { o = new JSONObject(new String(readAll(resumeMeta()), "UTF-8")); } catch (Exception e) { o = new JSONObject(); }
        try { o.put("t", SlotFiles.savedAt(f)); o.put("img", thumbUrl(f)); o.put("disc", o.optInt("disc", 0)); } catch (Exception ignored) {}
        return o;
    }

    void continueGame() {
        JSONObject r = resumeInfo();
        if (r == null) { startGame(); return; }
        int disc = r.optInt("disc", 0);
        if (!discOk(disc)) { toast(orCard(disc, "Disc " + (disc + 1) + " isn't where it was. Choose it again in the launcher.")); menuJs("refresh()"); return; }
        // 0.48: boot the discs in the order they were in when it was saved (a state names its disc by place in the list). Until then
        // CONTINUE booted the disc that was in, so after a swap from Disc 1 to Disc 2 it came back with Disc 1 in the drive.
        int boot = r.optInt("boot", disc);
        if (!discOk(boot)) boot = disc;
        startGame(boot, resumeState(), 0);
    }

    /** Which disc (0-3) is in the drive now. */
    private int currentDisc() {
        int[] s = discSlot; boolean[] own = placeOwn;
        int i = running ? Native.discIndex() : 0;
        return i >= 0 && i < s.length && i < own.length && own[i] ? s[i] : s[0];
    }

    /**
     * The app is going to the background, back to the launcher or closing: save the memory card, and where you are
     * for CONTINUE. Runs at once (see Emu.runNow). A fresh boot played under two minutes doesn't replace an existing
     * place to continue from, so starting the disc by mistake can't lose it. True when the place was kept.
     */
    private boolean saveOnLeave() {
        if (!running) return false;
        final boolean resume = resumeOn() && (sessionFromSave || emu.frameCount - sessionStart >= RESUME_MIN_FRAMES || !resumeState().isFile());
        final int disc = currentDisc();
        final boolean[] kept = { false };
        CrashReport.step("saving the card" + (resume ? " and where you are" : ""));
        emu.runNow(new Runnable() { public void run() {
            if (resume) synchronized (resumeIo) {
                resumeGen.incrementAndGet();                // a safety save still waiting to be written is older than this
                kept[0] = saveSlot(resumeState());
                if (kept[0]) SlotFiles.writeNote(resumeState(), bootSlot, disc, devUsed);
                else toast("Couldn't save where you are. Check the free space.");
            }
            if (!Native.saveMemcard()) toast("Couldn't save the memory card. Check the free space.");
        }});
        return kept[0];
    }

    /**
     * Safety save (0.20): every 5 minutes of play, where you are is saved for CONTINUE as it is on leaving, in case the app
     * never gets to leave (a crash, a flat battery). Same rules as saveOnLeave. The emulator thread only copies the state and
     * the frame (a few ms); the 4 MB file and the picture are written on saveIo, so the game doesn't hitch.
     */
    private static final long SAFETY_FRAMES = 60 * 60 * 5;
    private long lastSafety;
    private final Object resumeIo = new Object();              // one writer of the resume files at a time
    /** goes up with every save of the place to continue from, and with an import: a safety save written late checks it's still the newest */
    private final java.util.concurrent.atomic.AtomicLong resumeGen = new java.util.concurrent.atomic.AtomicLong();
    private final ExecutorService saveIo = Executors.newSingleThreadExecutor();
    private final Runnable safetyTick = new Runnable() { public void run() { ui.postDelayed(this, 30000); safetySave(); } };

    private void safetySave() {
        if (!running || emu.paused || menuVisible || emu.rewinding || !resumeOn()) return;
        if (!(sessionFromSave || emu.frameCount - sessionStart >= RESUME_MIN_FRAMES)) return;
        if (emu.frameCount - lastSafety < SAFETY_FRAMES) return;
        lastSafety = emu.frameCount;
        final int disc = currentDisc(), boot = bootSlot;
        final boolean dev = devUsed;
        final File f = resumeState(), raPart = new File(f.getPath() + ".pending.ra"), raFile = new File(f.getPath() + ".ra");
        emu.post(new Runnable() { public void run() {
            final byte[] st = Native.stateBytes();
            if (st == null) return;
            final long gen = resumeGen.incrementAndGet();
            Native.raStateSaved(f.getPath() + ".pending");      // RetroAchievements' progress as the bytes are taken, beside them once they're in
            final Bitmap shot = grabFrame();
            saveIo.execute(new Runnable() { public void run() {
                synchronized (resumeIo) {
                    boolean ok = false;
                    if (gen == resumeGen.get()) try { CardFile.writeCard(f, st); ok = true; } catch (Exception e) { CrashReport.step("the safety save wasn't written", e); }
                    if (!ok) { raPart.delete(); if (shot != null) shot.recycle(); return; }
                    raFile.delete();
                    if (raPart.isFile()) raPart.renameTo(raFile);
                    if (shot != null) writeJpeg(shot, thumbFile(f));
                    SlotFiles.writeNote(f, boot, disc, dev);
                }
            }});
        }});
    }

    /** Saves a state and a picture of the current frame beside it (emulator thread). */
    boolean saveSlot(File f) {
        if (!Native.saveState(f.getAbsolutePath())) return false;
        writeThumb(thumbFile(f));
        return true;
    }

    static File thumbFile(File state) { return new File(state.getPath().replaceAll("\\.state$", "") + ".jpg"); }

    /** file:// address of a state's picture for the menu and Link ("" if none); the time stops the WebView reusing an old one. */
    static String thumbUrl(File state) {
        File t = thumbFile(state);
        return t.isFile() ? "file://" + t.getAbsolutePath() + "?" + SlotFiles.savedAt(state) : "";
    }

    /** Save-state slots: four, the same files behind the menu's SAVE STATES page and Link's (0.48; 8 until then). */
    static final int SLOTS = SlotFiles.SLOTS;

    /** {t, img, w, h}: when it was saved (0 = empty), its picture and the picture's size (the menu's card takes its shape). */
    private JSONObject slotJson(File f) {
        JSONObject s = new JSONObject();
        try {
            boolean used = f.isFile();
            s.put("t", SlotFiles.savedAt(f)); s.put("img", used ? thumbUrl(f) : "");
            File p = thumbFile(f);
            if (used && p.isFile()) {
                android.graphics.BitmapFactory.Options o = new android.graphics.BitmapFactory.Options();
                o.inJustDecodeBounds = true;
                android.graphics.BitmapFactory.decodeFile(p.getAbsolutePath(), o);
                if (o.outWidth > 0 && o.outHeight > 0) { s.put("w", o.outWidth); s.put("h", o.outHeight); }
            }
        } catch (Exception ignored) {}
        return s;
    }

    /** Saves slot n (emulator thread): the state, its picture (the game's own frame, never the menu) and its note (which disc was booted
     *  first, which is in, and whether a playtest code or a mod was used). The quick state has a note too from 0.14. */
    boolean saveToSlot(int n) { return saveNoted(statePath(n)); }
    boolean saveNoted(File f) {
        if (!saveSlot(f)) return false;
        SlotFiles.writeNote(f, bootSlot, currentDisc(), devUsed);
        return true;
    }

    /** slotJson per slot 1-SLOTS. */
    JSONArray slotList() {
        JSONArray a = new JSONArray();
        for (int i = 1; i <= SLOTS; i++) a.put(slotJson(statePath(i)));
        return a;
    }

    /** The game's newest frame as a 192-pixel-wide picture, or null (emulator thread; the frame is the game, never the menu). */
    private Bitmap grabFrame() {
        try {
            if (shotBuf == null) shotBuf = ByteBuffer.allocateDirect(2048 * 1024 * 2).order(ByteOrder.nativeOrder());
            int wh = Native.copyFrame(shotBuf, Integer.MIN_VALUE, shotSeq);
            if (wh == 0) return null;
            int w = wh >>> 16, h = wh & 0xffff, more = shotSeq[1];
            if (more > 0) {                                // a wide one without its sides (0.25): all of these pictures have one shape
                byte[] line = new byte[(w - more) * 2];
                for (int y = 0; y < h; y++) {
                    shotBuf.position((y * w + more / 2) * 2); shotBuf.get(line);
                    shotBuf.position(y * line.length); shotBuf.put(line);
                }
                w -= more;
            }
            shotBuf.position(0);
            Bitmap src = Bitmap.createBitmap(w, h, Bitmap.Config.RGB_565);
            src.copyPixelsFromBuffer(shotBuf);
            float aspect = Native.aspect();
            if (aspect <= 0) aspect = 4f / 3f;
            Bitmap t = Bitmap.createScaledBitmap(src, 192, Math.round(192 / aspect), true);
            src.recycle();
            return t;
        } catch (Throwable e) { return null; }
    }

    /** Writes a picture as JPEG (any thread) and frees it. */
    private static void writeJpeg(Bitmap b, File out) {
        try (OutputStream o = new FileOutputStream(out)) { b.compress(Bitmap.CompressFormat.JPEG, 85, o); }
        catch (Throwable e) { out.delete(); }
        b.recycle();
    }

    /** A save state's picture, from the newest frame (emulator thread); no frame, no picture. */
    private void writeThumb(File out) {
        Bitmap b = grabFrame();
        if (b == null) out.delete(); else writeJpeg(b, out);
    }

    // ---------------------------------------------------------------- stopping the game
    /** Stops the emulator (which saves the memory card) and unloads the disc. Link goes back to waiting. Fast forward, a held rewind and
     *  the playtest codes end with it (0.14: fast forward stayed on for the next game). */
    void stopGame() {
        if (!running) return;
        emu.fastForward = false;
        rwKey = rwCombo = false;
        holdRewind();
        codesOff();
        emu.stop();
        Native.unload();
        running = false;
        gameId = "";
        ra.gameOver();
        cards.drop();
        subTick.run();
        CrashReport.step("game stopped");
        if (link != null) link.loadUrl(linkUrl());
    }

    /** RESET, from the menu or Link: the disc boots again, a fresh game for CONTINUE's two-minute rule. */
    void resetGame() {
        emu.post(new Runnable() { public void run() {
            CrashReport.step("reset");
            Native.reset();
            sessionFromSave = false;
            devUsed = modsOn || codesOn();                 // a new game: only what's still on marks it
            sessionStart = lastSafety = emu.frameCount;
        }});
    }

    // ---------------------------------------------------------------- mods + the diagnostics report
    // Mods are GameShark codes from mods.txt or added in the Mods screen; they go to the core's cheat list. (Xenogears Dual's
    // analog controls installer patched Xenogears' code, so it didn't come in the fork.)
    /** What the Mods screen shows: mods.txt's codes, then the ones added here. */
    JSONArray modList() {
        JSONArray out = new JSONArray();
        try {
            readMods(new FileInputStream(new File(baseDir, "mods.txt")), "mods.txt", out);
        } catch (Exception ignored) {}
        try {
            JSONArray user = new JSONArray(prefs.getString("userMods", "[]"));
            for (int i = 0; i < user.length(); i++) {
                JSONObject m = user.getJSONObject(i);
                m.put("id", "mod:" + m.optString("name"));
                m.put("source", "Added here"); m.put("removable", true);
                m.put("on", prefs.getBoolean("mod:" + m.optString("name"), false));
                out.put(m);
            }
        } catch (Exception ignored) {}
        return out;
    }

    private void readMods(InputStream in, String src, JSONArray out) {
        try (BufferedReader r = new BufferedReader(new InputStreamReader(in, "UTF-8"))) {
            String line;
            while ((line = r.readLine()) != null) {
                line = line.trim();
                if (line.isEmpty() || line.startsWith("#")) continue;
                int bar = line.indexOf('|');
                String name = bar > 0 ? line.substring(0, bar).trim() : "Mod " + (out.length() + 1);
                String code = bar > 0 ? line.substring(bar + 1).trim() : line;
                JSONObject m = new JSONObject();
                m.put("id", "mod:" + name); m.put("name", name); m.put("code", code); m.put("source", src);
                m.put("on", prefs.getBoolean("mod:" + name, false));
                out.put(m);
            }
        } catch (Exception ignored) {}
    }

    /**
     * What the emulator and the memory card look like right now, also written to diagnostics.txt. It has no menu entry
     * (as in Xenogears Dual since 0.17); App.diagnostics() returns it for when a report is needed.
     */
    String diagnosticsReport() {
        StringBuilder r = new StringBuilder();
        r.append("Koudelka Dual ").append(VERSION).append("  ").append(new java.util.Date()).append('\n');
        r.append("device ").append(android.os.Build.MANUFACTURER).append(' ').append(android.os.Build.MODEL).append("  Android ").append(android.os.Build.VERSION.RELEASE).append('\n');
        File[] bs = sysDir.listFiles();
        r.append("system folder ").append(sysDir).append(": ");
        if (bs != null) for (File f : bs) r.append(f.getName()).append(" (").append(f.length()).append(") ");
        r.append("\nbuilt-in BIOS only ").append(prefs.getBoolean("hleBios", false)).append("  running ").append(running).append("  disc ").append(discOk(0) ? new File(discPath(0)).getName() : "-").append('\n');
        File cf = cardFile();
        r.append("card file ").append(cf).append(" exists ").append(cf.isFile()).append(" size ").append(cf.length()).append('\n');
        try { r.append("card info ").append(cardInfo().toString()).append('\n'); } catch (Exception e) { r.append("card info error ").append(e).append('\n'); }
        JSONArray mods = modList();
        for (int i = 0; i < mods.length(); i++) {
            JSONObject m = mods.optJSONObject(i);
            if (m == null || !m.optBoolean("on")) continue;
            String c = m.optString("code");
            r.append("mod on: ").append(m.optString("name")).append(" [").append(m.optString("source")).append("] ").append(c.length() > 60 ? c.substring(0, 60) + "..." : c).append('\n');
        }
        r.append("sticks now: L ").append(padLx).append(',').append(padLy).append("  R ").append(padRx).append(',').append(padRy).append('\n');
        for (int id : InputDevice.getDeviceIds()) {
            InputDevice d = InputDevice.getDevice(id);
            if (d == null || (d.getSources() & InputDevice.SOURCE_JOYSTICK) != InputDevice.SOURCE_JOYSTICK) continue;
            r.append("pad ").append(d.getName()).append(" axes:");
            for (InputDevice.MotionRange mr : d.getMotionRanges()) r.append(' ').append(MotionEvent.axisToString(mr.getAxis()).replace("AXIS_", ""));
            r.append('\n');
        }
        r.append(Native.diagnostics());
        try (FileOutputStream o = new FileOutputStream(new File(baseDir, "diagnostics.txt"))) { o.write(r.toString().getBytes("UTF-8")); }
        catch (Exception e) { r.append("\n(couldn't write diagnostics.txt: ").append(e.getMessage()).append(")"); }
        return r.toString();
    }

    /** The mods that are on go to the core's cheat list. */
    private void applyMods() {
        if (!running) return;
        final List<String> codes = new ArrayList<>();
        JSONArray all = modList();
        for (int i = 0; i < all.length(); i++) {
            JSONObject m = all.optJSONObject(i);
            if (m != null && m.optBoolean("on")) codes.add(m.optString("code"));
        }
        modsOn = !codes.isEmpty();
        if (modsOn) devUsed = true;                        // the end card says so (Dual Playbook 05 "Playtest codes")
        emu.post(new Runnable() { public void run() {
            Native.clearCheats();
            for (int i = 0; i < codes.size(); i++) Native.setCheat(i, true, codes.get(i));
        }});
    }
    private volatile boolean modsOn;

    // ---------------------------------------------------------------- menu and life cycle
    /** Shows or hides the menu page (launcher, settings, pause); the game is paused while it's up. */
    void showMenu(boolean show) {
        if (show != menuVisible) CrashReport.step(show ? "menu opened" : "menu closed");
        if (!show) titleMusic.stop();                      // the menu music is the launcher's (0.14)
        if (show) {
            dropPad();                                                    // Link's signing field and its panel are above the menu
            if (railMode != 0 && railDrawerOpen) shutPanel(true);         // 0.9: without the slide
        }
        menuVisible = show;
        if (show) letGo(); else { bindWait = -1; typing = false; }
        menu.setVisibility(show ? View.VISIBLE : View.GONE);
        if (running) emu.paused = show;
        holdRewind();
        cards.hold(show);                   // RetroAchievements' cards wait for the game
        if (!show && running) ra.resumed(); // a set that couldn't be fetched is asked for again
        if (show) { menu.requestFocus(); menuJs("refresh()"); }
        else gameView.requestFocus();
        menuJs(show ? "sceneWake()" : "sceneSleep()");   // 0.7: the backdrop's animation only while the menu is up
        fpsTick.run();
        subTick.run();
        applyLayout();
    }

    /** The launcher's menu music (0.14, Dual Playbook 05): the music of the game's opening, which the menu page makes from the player's disc
     *  (menu/kdmusic.js) and asks for (its music()); TitleMusic keeps the file and plays it. */
    private TitleMusic titleMusic;
    private final TitleMusic.App musicApp = new TitleMusic.App() {
        public boolean onLauncher() { return resumed && menuVisible && !running; }
        public void changed() { menuJs("refresh()"); }
    };

    /** Lets go of everything the controller and the touch pad hold (0.14): with the menu up, or the app away, a key's release may never
     *  come, and the button stayed pressed when the game went on. */
    private void letGo() {
        combos().releaseAll();
        rwKey = rwCombo = false;
        held.clear();
        Arrays.fill(hat, false);
        padLx = padLy = padRx = padRy = 0;
        touchMask = touchLx = touchLy = touchRx = touchRy = 0;
        pushInput();
        holdRewind();
    }

    /** The touch pad's MENU, Back, the pad's home button, SELECT + START, the PAUSE MENU key: one step a press (0.14), first Link's signing
     *  field, then its panel, then the pause menu. */
    @Override public void onMenu() {
        if (menuVisible) return;
        if (padUp) { dropPad(); return; }
        if (railMode != 0 && railDrawerOpen) { shutPanel(false); return; }
        pauseMenu();
    }
    void pauseMenu() { showMenu(true); menuJs(running ? "openPause()" : "openLauncher()"); }

    /** THIS SCREEN's panel in (0.9): at once (now: the pause menu is opening over it) or with its slide (Back). The page tells
     *  railDrawer(false) too; this stops the panel taking taps in between. */
    void shutPanel(boolean now) {
        railDrawerOpen = false;
        if (link != null) link.evaluateJavascript("window.railOpen&&railOpen(false" + (now ? ",true" : "") + ")", null);
    }

    // ---------------------------------------------------------------- playtest codes (Konami code)
    /** Up up down down left right left right B A on a controller with the menu up shows or hides the playtest codes (0.9): their page in
     *  SETTINGS (0.14) and the debug lines on Link's. Off by default; hiding them switches them off. */
    private void toggleDev() {
        boolean on = !prefs.getBoolean("devUnlock", false);
        prefs.edit().putBoolean("devUnlock", on).apply();
        if (!on) codesOff();
        toast(on ? "Playtest codes shown: SETTINGS > GAMEPLAY" : "Playtest codes hidden and switched off");
        menuJs("refresh()");
    }

    /** A code or a mod has been on in this game: the end card says so. It goes with a save state (its note's "dev") and comes back with it. */
    volatile boolean devUsed;
    private volatile boolean codeHp, codeFoes, codeSteps;
    private boolean codesOn() { return codeHp || codeFoes || codeSteps; }
    private void codesOff() { codeHp = codeFoes = codeSteps = false; ui.removeCallbacks(codeTick); }
    private final PlayCodes.Ram codeRam = new PlayCodes.Ram() {
        public byte[] read(int a, int n) { return Native.readRam(a, n); }
        public boolean write(int a, byte[] b) { return Native.writeRam(a, b); }
    };
    private final Runnable codeRun = new Runnable() { public void run() { if (running) PlayCodes.apply(codeRam, codeHp, codeFoes, codeSteps); } };
    private final Runnable codeTick = new Runnable() { public void run() {
        if (!running || !codesOn()) return;
        if (!emu.paused) emu.post(codeRun);
        ui.postDelayed(this, 200);
    } };
    /** One press on the PLAYTEST CODES page: hp, foes or steps on or off, or end (Link shows the end card, nothing else changes). What came of
     *  it, for the menu's line. */
    String devAction(String what) {
        if (!prefs.getBoolean("devUnlock", false)) return "";
        if (!running) return "START A GAME FIRST";
        if ("end".equals(what)) {
            ui.post(new Runnable() { public void run() {
                if (railMode != 0) showMenu(false);        // the panel is under the menu
                if (link != null) link.evaluateJavascript("window.endView&&endView()", null);
            }});
            return prefs.getBoolean("link", true) ? "THE END CARD IS ON LINK'S SCREEN" : "LINK IS OFF";
        }
        boolean on;
        if ("hp".equals(what)) on = codeHp = !codeHp;
        else if ("foes".equals(what)) on = codeFoes = !codeFoes;
        else if ("steps".equals(what)) on = codeSteps = !codeSteps;
        else return "";
        if (on) { devUsed = true; CrashReport.step("playtest code on: " + what); }
        ui.removeCallbacks(codeTick);
        ui.post(codeTick);
        return "";
    }
    /** What the core has to say, as a short message. Its line about a missing BIOS file ("No PlayStation BIOS file found - add for better compatibility", at the first
     *  game after every start of the app) is kept back (0.22): one is built in and no file is needed, so it told most players of a fault that isn't there.
     *  SETTINGS > SYSTEM > BIOS says which one there is, and the core's log keeps the line for a report. */
    @Override public void onCoreMessage(String msg) { if (msg.indexOf("BIOS") < 0) toast(msg); }

    /** Leaving the app: pause, then save the memory card and where you are, at once (see saveOnLeave). */
    @Override protected void onPause() {
        super.onPause();
        CrashReport.step(CrashReport.BG);
        resumed = false;
        letGo();
        titleMusic.stop();
        gameView.onPause();
        if (running) { emu.paused = true; saveOnLeave(); }
        menuJs("sceneSleep()");
    }

    @Override protected void onResume() {
        super.onResume();
        CrashReport.step(CrashReport.FG);
        cardWatch.resumed();
        resumed = true;
        gameView.onResume();
        hideSystemUi();
        if (running && !menuVisible) emu.paused = false;
        subTick.run();
        if (menuVisible) { menuJs("sceneWake()"); menuJs("musicWake()"); }
        if (!running && !storageIn && hasStorage()) { CrashReport.step("storage permission given in Android's settings"); storageReady(false, !picking); }
        ui.postDelayed(new Runnable() { public void run() { applyLayout(); } }, 200);
    }

    @Override protected void onDestroy() {
        cardWatch.close();
        displays.unregisterDisplayListener(this);
        ((android.hardware.input.InputManager) getSystemService(Context.INPUT_SERVICE)).unregisterInputDeviceListener(padWatch);
        findStop();
        files.stopCopy();
        closePresentation();
        stopGame();
        titleMusic.close();
        ui.removeCallbacksAndMessages(null);               // this screen's timers and threads end with it (0.14: Android can make it again
        saveIo.shutdown();                                 // in the same process, and the old ones went on beside the new)
        synchronized (linkIo) { linkIo.shutdownNow(); }
        if (ra != null) ra.close();
        closeDisc1();
        closePick();
        for (int i = 0; i < DISCS; i++) raClose(i);
        dropLink();                                        // the pages too: a WebView that isn't destroyed runs on without its window
        root.removeView(menu);
        menu.destroy();
        CrashReport.step(CrashReport.CLOSED);
        super.onDestroy();
    }

    // ---------------------------------------------------------------- input
    // Port 1 gets the touch pad, controller buttons, the d-pad hat, analog triggers and both sticks, combined in
    // pushInput(). A controller stick that's pushed wins over the touch stick.
    @Override public void onPadChanged(int mask, int lx, int ly, int rx, int ry) {
        touchMask = mask; touchLx = lx; touchLy = ly; touchRx = rx; touchRy = ry; pushInput();
    }

    private void pushInput() {
        int mask = touchMask;
        for (int c : held) { int b = keys().button(c); if (b >= 0) mask |= 1 << b; }
        Native.setButtons(0, mask);
        boolean padStick = Math.abs(padLx) > 3000 || Math.abs(padLy) > 3000;
        boolean padR = Math.abs(padRx) > 3000 || Math.abs(padRy) > 3000;
        Native.setAxes(0, padStick ? padLx : touchLx, padStick ? padLy : touchLy, padR ? padRx : touchRx, padR ? padRy : touchRy);
    }
    /** A key bound to this PlayStation button is held. */
    private boolean pressed(int bit) { for (int c : held) if (keys().button(c) == bit) return true; return false; }

    // ---------------------------------------------------------------- CONTROLLER BUTTONS (0.14: Keys and Combos, Dual Playbook 05)
    // Every key has one job, a PlayStation button's or a hotkey's (Keys; prefs "keyBinds" and "hotkeys" as before, and "hotKnown"), and
    // the combos (Combos; pref "comboBinds") are the COMBO KEY held with a second key.
    static final int[] BIND_BITS = { Native.CROSS, Native.CIRCLE, Native.SQUARE, Native.TRIANGLE, Native.L, Native.R, Native.L2, Native.R2,
            Native.L3, Native.R3, Native.START, Native.SELECT, Native.UP, Native.DOWN, Native.LEFT, Native.RIGHT };
    static final String[] BIND_NAMES = { "Cross", "Circle", "Square", "Triangle", "L1", "R1", "L2", "R2",
            "L3", "R3", "Start", "Select", "Up", "Down", "Left", "Right" };
    private volatile Keys keys;
    private volatile Combos combos;
    /** Read by the page's thread too, so a change is made on a copy and put in place whole (keepKeys). */
    Keys keys() {
        if (keys == null) keys = Keys.load(prefs.getString("keyBinds", ""), prefs.getString("hotkeys", ""), prefs.getInt("hotKnown", 4));   // 0.13 and before had four hotkeys
        return keys;
    }
    private void keepKeys(Keys k) {
        keys = k;
        prefs.edit().putString("keyBinds", k.saveButtons()).putString("hotkeys", k.saveHot()).putInt("hotKnown", Keys.HOT.length).apply();
    }
    Combos combos() { if (combos == null) combos = Combos.load(prefs.getString("comboBinds", "")); return combos; }
    private void saveCombos() { prefs.edit().putString("comboBinds", combos().save()).apply(); }

    /** What the page waits for a key for: a button's bit, Keys.HOT0 + a hotkey, COMBO_WAIT for the COMBO KEY, COMBO_WAIT + 1 + a combo; -1 nothing. */
    static final int COMBO_WAIT = 200;
    volatile int bindWait = -1;
    /** why the last key wasn't taken, for the page's line */
    volatile String bindMsg = "";
    /** Up up down down left right left right B A with the menu up shows or hides the playtest codes. */
    private final Konami konami = new Konami();
    /** The key just given to something: its release, its repeats and a second press within 250 ms do nothing else (a pad can send a trigger as
     *  a key and as an axis). swallowAt: when it was let go, 0 while it's still down. */
    private int swallow = -1;
    private long swallowAt;
    /** keys pressed while the menu was up and not let go yet: they don't reach the game when the menu closes under them */
    private final java.util.HashSet<Integer> menuHeld = new java.util.HashSet<Integer>();
    /** the caret is in a text box on the menu (MODS): a keyboard's keys are the box's */
    private volatile boolean typing;

    private void bindCaught(int what, int code) {
        if (what < COMBO_WAIT) { Keys k = keys().copy(); k.bind(what, code); keepKeys(k); }
        else {
            if (what == COMBO_WAIT) combos().setComboKey(code);
            else if (!combos().setKey(what - COMBO_WAIT - 1, code)) bindMsg = "NOT CHANGED: THAT IS THE COMBO KEY";
            saveCombos();
        }
    }

    static String keyLabel(int code) {
        if (code == KeyEvent.KEYCODE_BUTTON_THUMBL) return "L3";
        if (code == KeyEvent.KEYCODE_BUTTON_THUMBR) return "R3";
        String n = KeyEvent.keyCodeToString(code);
        return n.replace("KEYCODE_BUTTON_", "").replace("KEYCODE_DPAD_", "DPAD ").replace("KEYCODE_", "").replace('_', ' ');
    }
    /** A function's keys as the page shows them, the controller's first: "START / ENTER", "" for none. */
    private String keyNames(int f) {
        StringBuilder s = new StringBuilder();
        for (int c : keys().keys(f)) s.append(s.length() > 0 ? " / " : "").append(keyLabel(c));
        return s.toString();
    }
    JSONArray bindList() throws Exception {
        JSONArray out = new JSONArray();
        for (int i = 0; i < BIND_BITS.length; i++) out.put(new JSONObject().put("bit", BIND_BITS[i]).put("name", BIND_NAMES[i]).put("key", keyNames(BIND_BITS[i])));
        return out;
    }
    JSONArray hotList() throws Exception {
        JSONArray out = new JSONArray();
        for (int i = 0; i < Keys.HOT.length; i++) out.put(new JSONObject().put("i", i).put("name", Keys.HOT[i]).put("key", keyNames(Keys.HOT0 + i)));
        return out;
    }
    /** The COMBO KEY (i -1), then the combos: "L3 & L1". */
    JSONArray comboList() throws Exception {
        Combos c = combos();
        String ck = keyLabel(c.comboKey);
        JSONArray out = new JSONArray().put(new JSONObject().put("i", -1).put("name", "Combo key").put("key", ck));
        for (int i = 0; i < Combos.NAMES.length; i++)
            out.put(new JSONObject().put("i", i).put("name", Combos.NAMES[i]).put("key", c.keys[i] < 0 ? "" : ck + " & " + keyLabel(c.keys[i])));
        return out;
    }

    /** A hotkey pressed (Keys.HOT); REWIND is held, so onKey does that one. */
    private void doHotkey(int i) {
        if (i == Keys.PAUSE) { onMenu(); return; }
        if (!running || menuVisible) return;
        final File q = quickState();
        switch (i) {
            case Keys.SAVE:
                emu.post(new Runnable() { public void run() { osd(saveNoted(q) ? "QUICK SAVED" : "QUICK SAVE FAILED"); } });
                break;
            case Keys.LOAD:
                if (!q.isFile()) { osd("NO QUICK SAVE YET"); break; }
                loadInto(q, new Loaded() { public void done(boolean ok, String why) { osd(ok ? "QUICK LOADED" : why.isEmpty() ? "QUICK LOAD FAILED" : why); } });
                break;
            case Keys.FAST: toggleFast(); break;
            case Keys.PANEL: if (railMode != 0 && link != null) link.evaluateJavascript("window.railToggle&&railToggle()", null); break;
            case Keys.SWAP:
                if (!canSwap()) { osd("NO SECOND SCREEN TO SWAP WITH"); break; }
                prefs.edit().putBoolean("swapScreens", !prefs.getBoolean("swapScreens", false)).apply();
                applyLayout();
                menuJs("refresh()");
                break;
        }
    }
    /** A combo made (Combos.NAMES). */
    private void doCombo(int i) {
        if (!running) return;
        switch (i) {
            case Combos.SAVE1:
                emu.post(new Runnable() { public void run() { osd(saveToSlot(1) ? "SAVED TO SLOT 1" : "SAVE FAILED"); } });
                break;
            case Combos.LOAD1:
                if (!statePath(1).isFile()) { osd("SLOT 1 IS EMPTY"); break; }
                loadInto(statePath(1), new Loaded() { public void done(boolean ok, String why) { osd(ok ? "LOADED SLOT 1" : why.isEmpty() ? "LOAD FAILED" : why); } });
                break;
            case Combos.FAST: toggleFast(); break;
            case Combos.REWIND: rwCombo = true; rewindStart(); break;
        }
    }
    private void toggleFast() {
        emu.fastForward = !emu.fastForward;
        osd(emu.fastForward ? "FAST FORWARD" : "NORMAL SPEED");
    }

    // ---------------------------------------------------------------- controller and keyboard events
    /** Every key comes here first, whatever has the focus. L2 and R2 may come as a key, an axis or both: one pull is one press (Triggers). */
    @Override public boolean dispatchKeyEvent(KeyEvent e) {
        int code = e.getKeyCode(), act = e.getAction();
        if (act != KeyEvent.ACTION_DOWN && act != KeyEvent.ACTION_UP) return super.dispatchKeyEvent(e);
        boolean down = act == KeyEvent.ACTION_DOWN, repeat = e.getRepeatCount() > 0;
        if ((code == KeyEvent.KEYCODE_BUTTON_L2 || code == KeyEvent.KEYCODE_BUTTON_R2) && !repeat
                && !trig.key(code == KeyEvent.KEYCODE_BUTTON_L2 ? 0 : 1, down)) return true;
        return onKey(code, down, repeat, e.getEventTime()) || super.dispatchKeyEvent(e);
    }

    /**
     * One key, in this order: a key CONTROLLER BUTTONS is waiting for (BACK cancels); a text box's; the combos, in play; the Konami code, in
     * the menu; BACK and the controller's home button (one step back); then with the menu up the menu's own moves, and in play a hotkey, else
     * the PlayStation button it's bound to. SELECT + START together open the pause menu. False: Android may have it.
     */
    private boolean onKey(int code, boolean down, boolean repeat, long now) {
        boolean back = code == KeyEvent.KEYCODE_BACK || code == KeyEvent.KEYCODE_BUTTON_MODE;
        if (bindWait >= 0 && menuVisible && down && !repeat) {
            if (!back && Keys.reserved(code)) return false;          // the volume keys stay the device's
            int what = bindWait;
            bindWait = -1;
            bindMsg = "";
            if (!back) bindCaught(what, code);
            swallow = code; swallowAt = 0;
            menuJs("refresh()");
            return true;
        }
        if (code == swallow) {
            if (!down) { swallowAt = now; return true; }
            if (swallowAt == 0 || now - swallowAt < 250) return true;
            swallow = -1;
        }
        if (menuVisible && typing && !back && code != KeyEvent.KEYCODE_ESCAPE && !Keys.pad(code)) return false;

        if (!down && rwCombo && (code == combos().keys[Combos.REWIND] || code == combos().comboKey)) { rwCombo = false; holdRewind(); }
        int cr = combos().key(code, down, repeat, now, running && !menuVisible);
        if (cr == Combos.EAT) return true;
        if (cr >= 0) { doCombo(cr); return true; }
        if (cr == Combos.SOLO) { int h = keys().hot(code); if (h >= 0 && h != Keys.REWIND) doHotkey(h); }   // the COMBO KEY's own job, now it's let go

        if (menuVisible && down && !repeat) {
            int kc = konami.feed(code);                              // up up down down left right left right B A (0.9)
            if (kc == Konami.HOLD || kc == Konami.DONE) { menuHeld.add(code); if (kc == Konami.DONE) toggleDev(); return true; }
            if (kc == Konami.RELEASE) menuJs("navKey('back')");
        }
        if (back) { if (!down) { if (menuVisible) menuJs("back()"); else onMenu(); } return true; }

        if (menuVisible) {
            String m = menuKey(code);
            if (!down) { menuHeld.remove(code); return m != null || Keys.pad(code); }
            if (m == null) return Keys.pad(code);                    // left to Android, a pad's key with no job here becomes BACK, OK or MENU
            if (!repeat) menuHeld.add(code);
            if (!repeat || m.equals("up") || m.equals("down") || m.equals("left") || m.equals("right")) menuJs("navKey('" + m + "')");
            return true;
        }
        if (menuHeld.contains(code)) {
            if (!down) { menuHeld.remove(code); return true; }
            if (repeat) return true;
            menuHeld.remove(code);                                   // its release never came (it does happen); this is a new press
        }

        int h = keys().hot(code);
        if (h == Keys.REWIND) {
            if (down && !repeat) { rwKey = true; rewindStart(); }
            else if (!down) { rwKey = false; holdRewind(); }
            return true;
        }
        if (h >= 0) { if (down && !repeat && code != combos().comboKey) doHotkey(h); return true; }
        if (keys().button(code) < 0) return Keys.pad(code);
        if (!down) held.remove(code);
        else if (!repeat) held.add(code);
        if (down && !repeat && pressed(Native.SELECT) && pressed(Native.START)) {
            menuHeld.addAll(held);
            held.clear();
            pushInput();
            onMenu();
            return true;
        }
        pushInput();
        return true;
    }

    /** What a key does in the menu, or null: a pad's and a keyboard's plain keys as they're marked, so the menu can always be worked, then the
     *  keys bound to the PlayStation's (Dual Playbook 05 "The menu's own moves"). */
    private String menuKey(int code) {
        switch (code) {
            case KeyEvent.KEYCODE_DPAD_UP: return "up";
            case KeyEvent.KEYCODE_DPAD_DOWN: return "down";
            case KeyEvent.KEYCODE_DPAD_LEFT: return "left";
            case KeyEvent.KEYCODE_DPAD_RIGHT: return "right";
            case KeyEvent.KEYCODE_BUTTON_A: case KeyEvent.KEYCODE_DPAD_CENTER: case KeyEvent.KEYCODE_ENTER: case KeyEvent.KEYCODE_NUMPAD_ENTER: return "ok";
            case KeyEvent.KEYCODE_BUTTON_B: case KeyEvent.KEYCODE_ESCAPE: return "back";
            case KeyEvent.KEYCODE_BUTTON_START: return "start";
        }
        switch (keys().button(code)) {
            case Native.UP: return "up";
            case Native.DOWN: return "down";
            case Native.LEFT: return "left";
            case Native.RIGHT: return "right";
            case Native.CROSS: return "ok";
            case Native.CIRCLE: return "back";
            case Native.START: return "start";
        }
        return keys().hot(code) == Keys.PAUSE ? "back" : null;
    }

    /** Controller sticks, the d-pad hat and analog triggers. The hat and the triggers go on as the keys they stand for (0.14), so rebinding,
     *  hotkeys and combos hold for them too. With the menu up Android makes d-pad keys of the hat and the left stick. */
    @Override public boolean dispatchGenericMotionEvent(MotionEvent e) {
        if ((e.getSource() & InputDevice.SOURCE_JOYSTICK) != InputDevice.SOURCE_JOYSTICK || e.getAction() != MotionEvent.ACTION_MOVE)
            return super.dispatchGenericMotionEvent(e);
        // Right stick: Z/RZ on most pads, RX/RY on some. A pair that never goes below 0, or has only been seen away from its centre, is the
        // analog triggers (a DualShock 4 has them on RX/RY).
        InputDevice dev = e.getDevice();
        boolean z = stick(dev, e, MotionEvent.AXIS_Z, MotionEvent.AXIS_RZ, 0), r = !z && stick(dev, e, MotionEvent.AXIS_RX, MotionEvent.AXIS_RY, 1);
        float lt = Math.max(e.getAxisValue(MotionEvent.AXIS_LTRIGGER), e.getAxisValue(MotionEvent.AXIS_BRAKE));
        float rt = Math.max(e.getAxisValue(MotionEvent.AXIS_RTRIGGER), e.getAxisValue(MotionEvent.AXIS_GAS));
        if (!z) { lt = Math.max(lt, e.getAxisValue(MotionEvent.AXIS_Z)); rt = Math.max(rt, e.getAxisValue(MotionEvent.AXIS_RZ)); }
        else if (oneSided(dev, e, MotionEvent.AXIS_RX, MotionEvent.AXIS_RY)) { lt = Math.max(lt, e.getAxisValue(MotionEvent.AXIS_RX)); rt = Math.max(rt, e.getAxisValue(MotionEvent.AXIS_RY)); }
        int t = trig.axis(0, lt);
        if (t != 0) onKey(KeyEvent.KEYCODE_BUTTON_L2, t > 0, false, e.getEventTime());
        t = trig.axis(1, rt);
        if (t != 0) onKey(KeyEvent.KEYCODE_BUTTON_R2, t > 0, false, e.getEventTime());
        if (menuVisible) return super.dispatchGenericMotionEvent(e);

        float hx = e.getAxisValue(MotionEvent.AXIS_HAT_X), hy = e.getAxisValue(MotionEvent.AXIS_HAT_Y);
        hatKey(0, hy < -0.5f, KeyEvent.KEYCODE_DPAD_UP, e.getEventTime());
        hatKey(1, hy > 0.5f, KeyEvent.KEYCODE_DPAD_DOWN, e.getEventTime());
        hatKey(2, hx < -0.5f, KeyEvent.KEYCODE_DPAD_LEFT, e.getEventTime());
        hatKey(3, hx > 0.5f, KeyEvent.KEYCODE_DPAD_RIGHT, e.getEventTime());
        if (menuVisible) return true;                                // a direction bound to PAUSE MENU just opened it
        padLx = axis(e, MotionEvent.AXIS_X); padLy = axis(e, MotionEvent.AXIS_Y);
        padRx = z ? axis(e, MotionEvent.AXIS_Z) : r ? axis(e, MotionEvent.AXIS_RX) : 0;
        padRy = z ? axis(e, MotionEvent.AXIS_RZ) : r ? axis(e, MotionEvent.AXIS_RY) : 0;
        pushInput();
        return true;
    }
    private void hatKey(int i, boolean on, int code, long now) {
        if (hat[i] == on) return;
        hat[i] = on;
        onKey(code, on, false, now);
    }

    /** the pads' axis pairs (0 Z/RZ, 1 RX/RY) seen with both near the middle, by device id: a stick's; triggers that go from -1 to 1 rest at -1 */
    private final java.util.HashSet<Integer>[] centred = twoSets();
    @SuppressWarnings("unchecked") private static java.util.HashSet<Integer>[] twoSets() {
        return new java.util.HashSet[] { new java.util.HashSet<Integer>(), new java.util.HashSet<Integer>() };
    }
    private boolean stick(InputDevice dev, MotionEvent e, int ax, int ay, int pair) {
        if (dev == null) return pair == 0;
        InputDevice.MotionRange x = dev.getMotionRange(ax, e.getSource()), y = dev.getMotionRange(ay, e.getSource());
        if (x == null || y == null || x.getMin() >= 0 || y.getMin() >= 0) return false;
        if (Math.abs(e.getAxisValue(ax)) < 0.5f && Math.abs(e.getAxisValue(ay)) < 0.5f) centred[pair].add(dev.getId());
        return centred[pair].contains(dev.getId());
    }
    private static boolean oneSided(InputDevice dev, MotionEvent e, int ax, int ay) {
        if (dev == null) return false;
        InputDevice.MotionRange x = dev.getMotionRange(ax, e.getSource()), y = dev.getMotionRange(ay, e.getSource());
        return x != null && y != null && x.getMin() >= 0 && y.getMin() >= 0;
    }

    private static int axis(MotionEvent e, int a) {
        float v = e.getAxisValue(a);
        if (Math.abs(v) < 0.12f) v = 0;
        return Math.max(-32767, Math.min(32767, Math.round(v * 32767)));
    }

    // ---------------------------------------------------------------- over the game: rewind, a hotkey's line, the FPS (0.14)
    // Rewind (Symphony of the Night Dual's; jni/psxlink.c keeps the states): every second frame, up to 64 MB of them. ON
    // unless GAMEPLAY > REWIND is off; held by L3 & X or a key of its own, in play only; a slot or quick load and a new game clear it.
    static final int REWIND_EVERY = 2, REWIND_MB = 64;
    private boolean rwKey, rwCombo, rwHeld;                // its own key, its combo, what the native side was last told
    private final int[] rwInfo = new int[10];
    boolean rewindOn() { return prefs.getBoolean("rewind", true); }
    private void applyRewind() {
        final boolean on = running && rewindOn();
        emu.post(new Runnable() { public void run() { Native.rewind(on, REWIND_EVERY, REWIND_MB); } });
        holdRewind();
    }
    private void rewindStart() {
        if (!running) return;
        if (!rewindOn()) { osd("REWIND IS OFF"); return; }
        osd("REWIND");
        holdRewind();
    }
    private void holdRewind() {
        boolean h = (rwKey || rwCombo) && running && !menuVisible && rewindOn();
        emu.rewinding = h;
        if (h == rwHeld) return;
        rwHeld = h;
        Native.rewindHold(h);
        ui.removeCallbacks(rwWatch);
        if (h) ui.postDelayed(rwWatch, 100);
        else if (osdShows("REWIND") || osdShows("NO FURTHER BACK")) { ui.removeCallbacks(osdHide); osdHide.run(); }
    }
    private final Runnable rwWatch = new Runnable() { public void run() {
        if (!rwHeld) return;
        Native.rewindInfo(rwInfo);
        osd(rwInfo[8] <= 0 ? "NO FURTHER BACK" : "REWIND");
        ui.postDelayed(this, 100);
    } };

    /** What a hotkey or a combo just did, over the game for a second and a half (any thread). */
    void osd(final String s) {
        ui.post(new Runnable() { public void run() {
            if (!s.contentEquals(osd.getText())) osd.setText(s);
            osd.setVisibility(View.VISIBLE);
            ui.removeCallbacks(osdHide);
            ui.postDelayed(osdHide, 1500);
        }});
    }
    private boolean osdShows(String s) { return osd.getVisibility() == View.VISIBLE && s.contentEquals(osd.getText()); }
    private final Runnable osdHide = new Runnable() { public void run() { osd.setVisibility(View.GONE); } };

    /** SHOW FPS: the game's frames in the last second, in play. */
    private long fpsFrames = -1, fpsAt;
    private final Runnable fpsTick = new Runnable() { public void run() {
        boolean on = prefs.getBoolean("showFps", false) && running && !menuVisible;
        long now = android.os.SystemClock.uptimeMillis(), fc = emu.frameCount;
        if (on && fpsFrames >= 0 && now > fpsAt) fpsView.setText(Math.round((fc - fpsFrames) * 1000.0 / (now - fpsAt)) + " FPS");
        else if (on) fpsView.setText("-- FPS");
        fpsView.setVisibility(on ? View.VISIBLE : View.GONE);
        fpsFrames = on ? fc : -1; fpsAt = now;
        ui.removeCallbacks(this);
        if (on) ui.postDelayed(this, 1000);
    } };

    /** SUBTITLES (0.26): what Subs finds for now, looked up 30 times a second while a film is on and 4 times otherwise. With the menu up, or the app away,
     *  the picture stands still, and so does its line. */
    private final Subs subs = new Subs(new Subs.Ram() { public byte[] read(int a, int n) { return Native.readRam(a, n); } },
            new Subs.Own() { public InputStream open(String name) throws java.io.IOException { return getAssets().open(Subs.FOLDER + "/" + name); } });
    private final Runnable subTick = new Runnable() { public void run() {
        ui.removeCallbacks(this);
        if (!running || !prefs.getBoolean("subs", true)) { subs.none(); subView.show(null); return; }
        if (menuVisible || !resumed) return;
        subView.show(subs.look(new File(baseDir, Subs.FOLDER)));
        if (subs.trouble != null) { CrashReport.step("subtitles: " + subs.trouble); subs.trouble = null; }
        ui.postDelayed(this, subs.film() == Subs.NONE ? 250 : 33);
    } };

    // ---------------------------------------------------------------- helpers
    /** A short message, from any thread. */
    void toast(final String s) {
        ui.post(new Runnable() { public void run() { Toast.makeText(MainActivity.this, s, Toast.LENGTH_SHORT).show(); } });
    }

    /** Calls a function on the menu page, e.g. menuJs("refresh()"), only if the page has it (it may still be loading). */
    void menuJs(final String js) {
        ui.post(new Runnable() { public void run() {
            if (menu != null) menu.evaluateJavascript("window." + js.replaceAll("\\(.*", "") + "&&" + js, null);
        }});
    }

    // ---------------------------------------------------------------- memory card
    // One card, saves/Koudelka.srm, shared by all four discs. SETTINGS > MEMORY CARD shows it and can format, import and export it (0.14:
    // CardFile, Dual Playbook 16).
    File cardFile() { return new File(saveDir, "Koudelka.srm"); }

    private static final int BIOS_SIZE = 512 << 10;
    /** A BIOS file goes into the app's own system folder under its own name; false when it isn't one by the core's own test (libretro.c, try_use_bios). */
    private boolean importBios(String name, byte[] b) {
        if (b == null || b.length != BIOS_SIZE) return false;
        if (!(b[1] == 0 && b[2] == 8 && b[3] == 0x3c && b[4] == 0x3f) && !new String(b, 0x12c, 13, java.nio.charset.StandardCharsets.ISO_8859_1).equals("PS compatible")) return false;
        try (OutputStream o = new FileOutputStream(new File(sysDir, FilePick.safe(name)))) { o.write(b); }
        catch (Exception e) { CrashReport.step("the BIOS wasn't added", e); return false; }
        CrashReport.step("BIOS added");
        return true;
    }

    /** A small file's bytes (up to 1 MB), or null. */
    private static byte[] readAll(File f) {
        if (!f.isFile() || f.length() > (1 << 20)) return null;
        byte[] b = new byte[(int) f.length()];
        try (FileInputStream in = new FileInputStream(f)) { int n = 0, r; while (n < b.length && (r = in.read(b, n, b.length - n)) > 0) n += r; return b; }
        catch (Exception e) { return null; }
    }

    /** The card as the game sees it right now (live while playing, otherwise the file). */
    byte[] currentCard() {
        byte[] live = running ? Native.readMemcard() : null;
        if (live != null) return live;
        return readAll(cardFile());
    }

    /** FORMAT: the card there now goes to saves/backup/, then the new one is written, or swapped into a running game. False, and nothing
     *  changed, when the old one is there but can't be read or copied (to 0.13 the new one went over it all the same). */
    boolean installCard(final byte[] card) {
        try {
            File f = cardFile(), dir = new File(saveDir, "backup");
            byte[] old = currentCard();
            if (old == null && f.exists()) return false;
            if (old != null) {
                dir.mkdirs();
                CardFile.writeCard(new File(dir, "Koudelka-" + new java.text.SimpleDateFormat("yyyyMMdd-HHmmss", Locale.US).format(new java.util.Date()) + ".srm"), old);
            }
            if (!running) { CardFile.writeCard(f, card); return true; }
            final boolean[] ok = { false };
            emu.runNow(new Runnable() { public void run() { ok[0] = Native.writeMemcard(card); } });
            return ok[0];
        } catch (Exception e) { CrashReport.step("the card wasn't formatted", e); return false; }
    }

    /** startActivityForResult code of EXPORT SAVE's file box */
    static final int PICK_EXPORT = 16;
    private volatile byte[] importData;                    // the checked card, while the menu asks REPLACE SAVE AND STATES?
    private volatile boolean importWaits;                  // the menu hasn't asked yet (its page may still be loading: 0.17)
    private volatile boolean importing;                    // it's being put in place: no game may start
    /** The old card and every state go here together before an import (the newest three). */
    private File backupRoot() { return new File(getFilesDir(), CardFile.BACKUPS); }

    /** IMPORT SAVE, a file picked in the menu's own list: read and checked off the UI thread. */
    void importSave(final String path) {
        if (running) { toast(CardFile.QUIT_FIRST); return; }
        importData = null;
        new Thread(new Runnable() { public void run() {
            try { importCard(CardFile.readAll(new File(path), CardFile.MAX_READ)); }
            catch (Exception e) { CrashReport.step("import: the file can't be read", e); toast(CardFile.READ_FAILED); }
        }}, "import").start();
    }
    /** A picked file's bytes: checked, then the page asks (importAsk), or a line says why not. Off the UI thread. */
    private void importCard(byte[] b) {
        if (running) { toast(CardFile.QUIT_FIRST); return; }
        importData = null;
        CardFile.Parsed p = CardFile.parse(b);
        CrashReport.step("import: " + p.note + (p.error == null ? "" : ": " + p.error));
        if (p.error != null) { toast(p.error); return; }
        importData = p.card;
        importWaits = true;
        menuJs("importAsk()");
    }
    /** YES: the old card and every state are set aside together (a state from before would bring the old game back), then the new card goes in. */
    void importConfirm() {
        final byte[] data = importData;
        importData = null;
        if (data == null || importing) return;
        if (running) { toast(CardFile.QUIT_FIRST); return; }
        importing = true;
        saveIo.execute(new Runnable() { public void run() {
            String said = CardFile.IMPORT_FAILED;
            synchronized (resumeIo) {
                resumeGen.incrementAndGet();               // a safety save still waiting belongs to the old card's game
                try {
                    File aside = CardFile.importCard(cardFile(), stateDir, backupRoot(), data, System.currentTimeMillis());
                    CrashReport.step("save imported; " + (aside == null ? "nothing to set aside" : "the old one and its states set aside"));
                    said = CardFile.IMPORTED;
                } catch (Exception e) { CrashReport.step("import failed", e); }
            }
            importing = false;
            toast(said);
            menuJs("refresh()");
        }});
    }

    /** EXPORT SAVE: Android's own file box asks where; with none on the device, saves/export/. */
    void exportSave() {
        if (currentCard() == null) { toast(CardFile.NO_CARD); return; }
        String disc = discPath(running ? bootSlot : prefs.getInt("bootDisc", 0));
        Intent i = new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("application/octet-stream")
                .putExtra(Intent.EXTRA_TITLE, CardFile.exportName(disc));
        try { startActivityForResult(i, PICK_EXPORT); }
        catch (Exception e) {
            CrashReport.step("no file box for the export", e);
            File dir = new File(saveDir, "export"), f = new File(dir, "Koudelka-" + new java.text.SimpleDateFormat("yyyyMMdd-HHmmss", Locale.US).format(new java.util.Date()) + ".srm");
            dir.mkdirs();
            try { CardFile.writeCard(f, currentCard()); toast("Saved as " + CrashCollect.shortPath(f)); }
            catch (Exception x) { toast(CardFile.EXPORT_FAILED); }
        }
    }
    private void exportTo(int res, Intent data) {
        final android.net.Uri to = res == RESULT_OK && data != null ? data.getData() : null;
        if (to == null) return;
        if (running) emu.runNow(new Runnable() { public void run() { Native.saveMemcard(); } });
        new Thread(new Runnable() { public void run() {
            try {
                byte[] c = CardFile.readAll(cardFile(), CardFile.MAX_READ);
                if (c.length != CardFile.SIZE) throw new java.io.IOException(c.length + " bytes");
                OutputStream o = getContentResolver().openOutputStream(to);
                if (o == null) throw new java.io.IOException("no stream");
                try { o.write(c); } finally { o.close(); }
                CrashReport.step("save exported");
                toast(CardFile.EXPORTED);
            } catch (Exception e) { CrashReport.step("export failed", e); toast(CardFile.EXPORT_FAILED); }
        }}, "export").start();
    }

    /** For Settings > Card: whether the card exists and is formatted, blocks used, and the saves by their titles. */
    JSONObject cardInfo() throws Exception {
        JSONObject o = new JSONObject();
        byte[] b = currentCard();
        o.put("exists", b != null);
        boolean fmt = b != null && b.length == 131072 && b[0] == 'M' && b[1] == 'C';
        o.put("formatted", fmt);
        JSONArray saves = new JSONArray();
        int used = 0;
        if (fmt) for (int i = 1; i <= 15; i++) {
            int base = i * 128, st = b[base] & 0xff;
            if (st >= 0x51 && st <= 0x53) used++;
            if (st == 0x51) saves.put(CardFile.title(b, i));
        }
        o.put("blocksUsed", used);
        o.put("saves", saves);
        o.put("file", cardFile().getAbsolutePath());
        return o;
    }

    // ---------------------------------------------------------------- save-state files
    /** states/Koudelka.slotN.state for slots 1-4 (SlotFiles); slot 0 is the hotkeys' hidden quick state. Each has a .jpg picture beside it. */
    private File statePath(int slot) { return slot == 0 ? quickState() : SlotFiles.state(stateDir, slot); }
    File quickState() { return new File(stateDir, "Koudelka.quick.state"); }
    // ---------------------------------------------------------------- a disc file being picked (0.14)
    // The menu page reads the file's own ID (menu/rahash.js, RH.id) before it's put in a disc's place, so another game, or the wrong one of the
    // four, never replaces the one there. One file is kept open: a .chd takes hundreds of small reads.
    private RandomAccessFile pickOpen;
    private String pickFor;
    private static boolean discName(String n) { n = n.toLowerCase(Locale.US); for (String x : DISC_EXT) if (n.endsWith(x)) return true; return false; }
    private synchronized RandomAccessFile pickFile(String path) throws Exception {
        if (path == null || !discName(path)) throw new Exception("not a disc file");
        if (CardWatch.going(files.where, new File(path))) throw new Exception("the SD card is out");
        if (pickOpen == null || !path.equals(pickFor)) {
            closePick();
            File f = DiscFile.data(new File(path));
            if (CardWatch.going(files.where, f)) throw new Exception("the SD card is out");
            pickOpen = new RandomAccessFile(f, "r");
            pickFor = path;
        }
        return pickOpen;
    }
    synchronized double pickSize(String path) { try { return pickFile(path).length(); } catch (Exception e) { return 0; } }
    synchronized String pickRead(String path, double off, int len) {
        if (len <= 0 || len > (16 << 20)) return "ERR:bad length";
        try {
            RandomAccessFile f = pickFile(path);
            byte[] b = new byte[len];
            f.seek((long) off);
            int n = 0, r;
            while (n < len && (r = f.read(b, n, len - n)) > 0) n += r;
            return Base64.encodeToString(b, 0, n, Base64.NO_WRAP);
        } catch (Exception e) { closePick(); return "ERR:" + e.getClass().getSimpleName() + ": " + e.getMessage(); }
    }
    synchronized void closePick() {
        try { if (pickOpen != null) pickOpen.close(); } catch (Exception ignored) {}
        pickOpen = null;
        pickFor = null;
    }

    /** The end cards the player has signed (0.14): Link's page hands each one over at SAVE; the menu's SIGNED CARDS shows them. */
    private SignedCards signed;

    // ---------------------------------------------------------------- RetroAchievements (0.49, softcore only)
    // Fire Emblem Dual 0.43's way (Dual Playbook 13): Ra.java drives jni/ra.c (the login, the set at each game, the network,
    // the messages); this gives it the native calls, the preferences, the cards, the login box and the disc's hash. The frames
    // are runFrame's own (psxlink.c), and progress goes beside each state there ("<state>.ra"); the safety save's in safetySave.
    Ra ra;

    // The set is asked for by the disc's hash (rcheevos' PlayStation hash: the boot file's name and its contents). The menu page
    // works it out from the disc file (menu/rahash.js; it reads a .chd too, which nothing in Java does) and hands it back with the
    // file's key. Kept per disc slot in prefs ("raHash0", "raHash1": the key, a new line, the hash), so each file is read once.
    /** The file a disc slot's sectors are in (a .cue or .m3u followed), or null. */
    File raData(int slot) {
        if (!discOk(slot)) return null;
        File f = DiscFile.data(new File(discPath(slot)));
        return CardWatch.going(files.where, f) ? null : f;
    }
    /** The disc file's key: its path, size and time, so another file (or the same one changed) is read again. */
    String raKey(int slot) { File f = raData(slot); return f == null ? "" : f.getAbsolutePath() + "|" + f.length() + "|" + f.lastModified(); }
    /** The slot's disc hash, "" if it hasn't been read (or the file has changed since). */
    String raHash(int slot) {
        String k = raKey(slot), v = prefs.getString("raHash" + slot, "");
        int nl = v.indexOf('\n');
        return !k.isEmpty() && nl > 0 && v.substring(0, nl).equals(k) ? v.substring(nl + 1) : "";
    }
    /** The page's hash for a slot's file (UI thread): kept, and given to the set in play if that disc is in. */
    void raHashSet(int slot, String key, String hash) {
        raClose(slot);
        if (slot < 0 || slot >= DISCS || key == null || hash == null || !hash.matches("[0-9a-f]{32}") || !key.equals(raKey(slot))) return;
        prefs.edit().putString("raHash" + slot, key + "\n" + hash).apply();
        if (running && slot == currentDisc()) ra.disc(hash);
        menuJs("refresh()");
    }
    /** After a state loads (state) or a disc goes in while playing (emulator thread): the disc in the drive may be another
     *  one, and after a state the game is no longer a fresh one (Ra.stateLoaded). */
    void raAfterLoad(final boolean state) { ui.post(new Runnable() { public void run() {
        if (!running) return;
        if (state) ra.stateLoaded();
        ra.disc(raHash(currentDisc()));
    } }); }

    private final RandomAccessFile[] raOpen = new RandomAccessFile[DISCS];
    private final String[] raOpenFor = new String[DISCS];
    /** The page's reads of a disc file for its hash: base64, or "ERR:why". The file stays open until the hash is in. */
    synchronized String raRead(int slot, double off, int len) {
        if (slot < 0 || slot >= DISCS) return "ERR:no such disc";
        if (len <= 0 || len > (16 << 20)) return "ERR:bad length";
        try {
            File f = raData(slot);
            if (f == null) return "ERR:no disc chosen";
            if (raOpen[slot] == null || !f.getAbsolutePath().equals(raOpenFor[slot])) {
                raClose(slot);
                raOpen[slot] = new RandomAccessFile(f, "r");
                raOpenFor[slot] = f.getAbsolutePath();
            }
            byte[] b = new byte[len];
            raOpen[slot].seek((long) off);
            int n = 0, r;
            while (n < len && (r = raOpen[slot].read(b, n, len - n)) > 0) n += r;
            return Base64.encodeToString(b, 0, n, Base64.NO_WRAP);
        } catch (Exception e) {
            raClose(slot);
            return "ERR:" + e.getClass().getSimpleName() + ": " + e.getMessage();
        }
    }
    private synchronized void raClose(int slot) {
        if (slot < 0 || slot >= DISCS) return;
        try { if (raOpen[slot] != null) raOpen[slot].close(); } catch (Exception ignored) {}
        raOpen[slot] = null;
        raOpenFor[slot] = null;
    }

    final Ra.Core raCore = new Ra.Core() {
        public boolean init() { return Native.raInit(); }
        public void login(byte[] u, byte[] s, boolean token) { Native.raLogin(u, s, token); }
        public void logout() { Native.raLogout(); }
        public void load(String hash) { Native.raLoad(hash); }
        public void media(String hash) { Native.raMedia(hash); }
        public void unload() { Native.raUnload(); }
        public void reset() { Native.raReset(); }
        public void idle() { Native.raIdle(); }
        public String[] next(int ms) { return Native.raNext(ms); }
        public void reply(int id, int status, byte[] body) { Native.raReply(id, status, body); }
        public byte[] poll() { return Native.raPoll(); }
        public byte[] user() { return Native.raUser(); }
        public byte[] game() { return Native.raGame(); }
        public byte[] list() { return Native.raList(); }
        public String agentClause() { return Native.raUserAgent(); }
    };

    final Ra.Store raStore = new Ra.Store() {
        public boolean flag(String k) { return prefs.getBoolean(k, false); }
        public void flag(String k, boolean v) { prefs.edit().putBoolean(k, v).apply(); }
        public String str(String k) { return prefs.getString(k, null); }
        public void str(String k, String v) {
            if (v == null) prefs.edit().remove(k).apply(); else prefs.edit().putString(k, v).apply();
        }
    };

    final Ra.Ui raUi = new Ra.Ui() {
        /** Cards over the game: only while a game runs (the menu says the rest in its own lines). */
        public void card(String head, String title, String desc, String image) { if (running) cards.show(head, title, desc, image); }
        /** A line on the menu page; a toast while the menu isn't up. */
        public void say(String m) {
            String p = Ra.plain(m);
            if (menuVisible) menuJs("window.raSay&&raSay(" + JSONObject.quote(p) + ")"); else toast(p);
        }
        public void refresh() { if (menuVisible) menuJs("window.raRefresh&&raRefresh()"); }
    };

    /** Five times a second, the events as messages; once a second rc_client's pings and retries while no frames run
     *  (the menu, paused, the launcher, the app behind another). */
    private int raTicks;
    private final Runnable raTick = new Runnable() { public void run() {
        ra.pump();
        if (++raTicks % 5 == 0 && !(running && !menuVisible && resumed)) ra.idle();
        ui.postDelayed(this, 200);
    } };

    private android.app.AlertDialog raDialog;

    /** SETTINGS > RETROACHIEVEMENTS > LOG IN: the player's RetroAchievements.org name and password, typed here (the
     *  password field never reaches the menu page). The password goes to Ra.login once and the field is cleared. */
    void showRaLogin() {
        if (raDialog != null) return;
        float dp = getResources().getDisplayMetrics().density;
        int padPx = (int) (20 * dp);
        android.widget.LinearLayout box = new android.widget.LinearLayout(this);
        box.setOrientation(android.widget.LinearLayout.VERTICAL);
        box.setPadding(padPx, padPx / 2, padPx, 0);
        android.widget.TextView note = new android.widget.TextView(this);
        note.setText("Your RetroAchievements.org account. The password is sent once, to retroachievements.org, and "
                + "not kept: the app keeps the login token it gets back. Softcore only.");
        note.setPadding(0, 0, 0, padPx / 2);
        final android.widget.EditText name = new android.widget.EditText(this);
        name.setHint("User name");
        name.setSingleLine(true);
        name.setInputType(android.text.InputType.TYPE_CLASS_TEXT | android.text.InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        autofill(name, "username");
        name.setText(ra.savedName());
        final android.widget.EditText pass = new android.widget.EditText(this);
        pass.setHint("Password");
        pass.setSingleLine(true);
        pass.setInputType(android.text.InputType.TYPE_CLASS_TEXT | android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD);
        autofill(pass, "password");
        box.addView(note);
        box.addView(name);
        box.addView(pass);
        final android.app.AlertDialog d = new android.app.AlertDialog.Builder(this,
                android.R.style.Theme_DeviceDefault_Dialog_Alert)
                .setTitle("RetroAchievements")
                .setView(box)
                .setPositiveButton("Log in", null)
                .setNegativeButton("Cancel", null)
                .create();
        d.setOnShowListener(new android.content.DialogInterface.OnShowListener() {
            public void onShow(android.content.DialogInterface di) {
                d.getButton(android.app.AlertDialog.BUTTON_POSITIVE).setOnClickListener(new View.OnClickListener() {
                    public void onClick(View v) {
                        String n = name.getText().toString().trim();
                        android.text.Editable e = pass.getText();
                        if (n.isEmpty() || e.length() == 0) return;
                        char[] pw = new char[e.length()];
                        e.getChars(0, e.length(), pw, 0);
                        e.clear();
                        ra.login(n, pw);   // wipes pw
                        d.dismiss();
                    }
                });
                (name.length() == 0 ? name : pass).requestFocus();
            }
        });
        d.setOnDismissListener(new android.content.DialogInterface.OnDismissListener() {
            public void onDismiss(android.content.DialogInterface di) {
                pass.getText().clear();
                raDialog = null;
                hideSystemUi();
                if (menuVisible) menu.requestFocus();
                menuJs("refresh()");
            }
        });
        d.getWindow().setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_STATE_VISIBLE);
        raDialog = d;
        d.show();
    }

    /** View.setAutofillHints (Android 8 and up; View.AUTOFILL_HINT_USERNAME is "username"), by reflection: the app builds
     *  against Android 6's library. A password manager can then fill the login box. */
    private static void autofill(View v, String hint) {
        if (android.os.Build.VERSION.SDK_INT < 26) return;
        try { View.class.getMethod("setAutofillHints", String[].class).invoke(v, (Object) new String[] { hint }); }
        catch (Throwable ignored) {}
    }

    /** The menu's view of RetroAchievements (App.state()'s "ra"), its text in the game's letters (Ra.plain). Any thread. */
    JSONObject raJson() throws Exception {
        JSONObject r = new JSONObject();
        if (ra == null) return r;
        r.put("on", ra.on());
        String[] u = ra.userInfo();
        r.put("user", u != null ? Ra.plain(u[0]) : "");
        r.put("points", u != null ? u[1] : "");
        r.put("saved", Ra.plain(ra.savedName()));
        r.put("kept", ra.token() != null);                       // a log-in kept from before, reached or not
        r.put("state", ra.user == Ra.USER_LOGGING_IN ? "busy" : ra.user == Ra.USER_FAILED ? "failed"
                : ra.user == Ra.USER_IN ? "in" : "none");
        r.put("err", Ra.plain(ra.userErr));
        String[] g = ra.gameInfo();
        if (g != null) { r.put("game", Ra.plain(g[0])); r.put("unlocked", g[1]); r.put("total", g[2]); }
        r.put("loading", ra.game == Ra.GAME_LOADING);
        r.put("noSet", ra.game == Ra.GAME_NO_SET);
        r.put("noSetWhy", ra.game == Ra.GAME_NO_SET ? Ra.plain(ra.noSetWhy) : "");
        r.put("gameErr", ra.game == Ra.GAME_FAILED ? Ra.plain(ra.gameErr) : "");
        r.put("reading", ra.playing && ra.playHash.isEmpty());   // the disc in play hasn't been read for its hash yet
        r.put("hashErr", Ra.plain(ra.hashErr));
        return r;
    }

    // ---------------------------------------------------------------- bridges
    // The two pages talk to the app through JavaScript interfaces: the menu through window.App (MenuBridge), Link through
    // window.KoudelkaLink (LinkBridge, this app's own API) and window.Native (LinkNative, the API Link's own app gives it).
    /** window.App — launcher, settings and pause menu (assets/menu/index.html). */
    final class MenuBridge {
        // ---- what the menu shows: everything in one JSON object, re-read on every refresh()
        @JavascriptInterface public String state() {
            try {
                JSONObject o = new JSONObject();
                o.put("version", VERSION);
                o.put("storage", hasStorage());
                o.put("folder", baseDir.getAbsolutePath());
                o.put("running", running);
                o.put("gameId", gameId);
                JSONArray discs = new JSONArray();
                for (int s = 0; s < DISCS; s++) {
                    JSONObject d = new JSONObject();
                    String p = discPath(s);
                    boolean ok = discOk(s);
                    d.put("path", p); d.put("name", p.isEmpty() ? "" : new File(p).getName()); d.put("ok", ok);
                    if (CardWatch.vol(files.where, new File(p)) != null) { d.put("card", true); if (!ok && cardOut(s)) d.put("out", true); }   // 0.19: on an SD card or a drive, and that isn't in
                    d.put("raKey", raKey(s)); d.put("raHash", !raHash(s).isEmpty());   // RetroAchievements: read for its hash yet?
                    discs.put(d);
                }
                o.put("discs", discs);
                o.put("bootDisc", prefs.getInt("bootDisc", 0));
                o.put("inserted", running ? currentDisc() : -1);
                JSONArray bios = new JSONArray();
                File[] bs = sysDir.listFiles();
                if (bs != null) for (File f : bs) if (f.length() == 524288) bios.put(f.getName());
                o.put("bios", bios);
                o.put("spanned", spanned);
                o.put("secondScreen", secondDisplay() != null);
                o.put("linkOnPhone", linkOnPhone);
                o.put("panel", railMode != 0);                     // 0.3: Link's panel is over the game, so the pause menu has LINK PANEL
                o.put("canSwap", canSwap());                       // 0.14: there are two places to swap
                o.put("wideHere", wideHere);                       // 0.25: the game's pane has room for WIDESCREEN
                o.put("subs", Subs.count(new File(baseDir, Subs.FOLDER)));   // 0.26: how many movies and story scenes have a file of the player's own (0.27: the app has its own for the rest)
                o.put("kit", new JSONObject().put("dir", genRoot().getAbsolutePath()).put("man", genText("kit/manifest.json")));   // 0.3: the pictures made from the disc
                o.put("titleMusic", titleMusic.state);             // 0.14: none, working, ready or failed
                o.put("customLink", new File(baseDir, "link/index.html").isFile());
                o.put("fastForward", emu.fastForward);
                if (crashLine != null) o.put("crash", crashLine);
                Cut cu = cut;
                if (cu != null) { if (cutOver(cu)) cut = null; else o.put("cut", new JSONObject().put("kept", cu.kept)); }
                files.state(o);                                    // 0.17: picked, picking, copy
                DiscFinder.Search se = search;
                if (se != null && !se.told) o.put("find", new JSONObject().put("n", se.number).put("asked", se.asked));
                if (importWaits) o.put("importWaits", true);
                o.put("importing", importing);
                o.put("cards", signed.count());
                o.put("devUsed", devUsed);
                o.put("codes", new JSONObject().put("hp", codeHp).put("foes", codeFoes).put("steps", codeSteps));
                JSONObject opts = new JSONObject();
                String[] bools = { "showAtStart:true", "stickDpad:true", "smooth:true", "integer:false",
                        "hires:false", "wide:true", "hleBios:false", "link:true", "swapScreens:false", "muted:false", "resume:true",
                        "scene:true",     // 0.7: SYSTEM > MENU BACKDROP, the drawn night scene (on) or the title picture
                        "rewind:true", "overclock:true", "showFps:false", "devUnlock:false",
                        "music:true",     // 0.14: GAMEPLAY > MENU MUSIC
                        "subs:true" };    // 0.26: GAMEPLAY > SUBTITLES
                for (String bb : bools) { String[] kv = bb.split(":"); opts.put(kv[0], prefs.getBoolean(kv[0], Boolean.parseBoolean(kv[1]))); }
                opts.put("touchMode", prefs.getInt("touchMode", AUTO));
                opts.put("stickMode", prefs.getInt("stickMode", AUTO));
                o.put("controller", hasController());
                opts.put("opacity", padOpacity());
                opts.put("padType", prefs.getInt("padType", 0));
                opts.put("layout", layoutPick());                  // -1 AUTO, 0 SECOND SCREEN, 1 SINGLE SCREEN; "panel" says what it came to
                opts.put("screen", prefs.getInt("screen", 0));     // SCREEN LOOK
                opts.put("stickThreshold", prefs.getInt("stickThreshold", 40));
                o.put("opts", opts);
                o.put("mods", modList());
                o.put("binds", bindList());
                o.put("hotkeys", hotList());
                o.put("combos", comboList());
                o.put("bindWait", bindWait);
                o.put("bindMsg", bindMsg);
                try { o.put("card", cardInfo()); } catch (Exception ignored) {}
                o.put("bezel", bezel.style());
                o.put("borderArt", bezel.hasRoom());               // 0.24: the room BORDER shows has been read from the disc
                JSONArray bz = new JSONArray();
                File[] bf = new File(baseDir, "bezels").listFiles();
                if (bf != null) { Arrays.sort(bf); for (File f : bf) if (f.getName().toLowerCase(Locale.US).endsWith(".png")) bz.put(f.getName()); }
                o.put("bezels", bz);
                o.put("slots", slotList());
                JSONObject r = resumeInfo();
                if (r != null) o.put("resume", r);
                o.put("ra", raJson());
                return o.toString();
            } catch (Exception e) { return "{}"; }
        }

        @JavascriptInterface public boolean menuUp() { return menuVisible; }
        // ---- the kit (0.3): the game's pictures the menu makes from the player's disc (kdart.js), under files/gen/kit
        @JavascriptInterface public String kitDir() { return genRoot().getAbsolutePath(); }
        @JavascriptInterface public String kitRead(String p) { return p != null && p.startsWith("kit/") ? genText(p) : ""; }
        @JavascriptInterface public String kitWrite(String p, String b64) {
            if (p == null || !p.startsWith("kit/")) return "ERR:not the kit";
            String r = genPut(p, b64);
            if (r.equals("ok") && RoomBorder.isArt(p)) ui.post(new Runnable() { public void run() { if (bezel.roomCame()) { applyLayout(); menuJs("refresh()"); } } });   // 0.24: the border's room
            return r;
        }
        @JavascriptInterface public void kitClear() { try { delTree(genPath("kit")); } catch (Exception ignored) {} }

        // ---- the menu music (0.14): the page makes it from the disc and sends it in pieces, then says when it should be heard. musicBegin: the
        // number of this making, or 0 for no; musicLive: false once it's called off; musicPut: "ok" or "ERR:why"; musicEnd: "" when it's whole, or why not
        @JavascriptInterface public int musicBegin(boolean again) {
            int run = titleMusic.begin(again);
            if (run != 0) CrashReport.step("menu music: reading it from the disc" + (again ? " again" : ""));
            return run;
        }
        @JavascriptInterface public boolean musicLive(int run) { return titleMusic.live(run); }
        @JavascriptInterface public String musicPut(int run, String b64) { return titleMusic.put(run, b64); }
        @JavascriptInterface public void musicEnd(int run, String why) {
            boolean ok = titleMusic.end(run, why == null || why.isEmpty());
            CrashReport.step("menu music: " + (ok ? "made" : "not made: " + (why == null || why.isEmpty() ? "the file isn't whole" : why)));
        }
        @JavascriptInterface public void musicStopped(int run) { titleMusic.stopped(run); CrashReport.step("menu music: put off"); }
        @JavascriptInterface public void titleMusic(final boolean on) { ui.post(new Runnable() { public void run() { titleMusic.play(on); } }); }

        // ---- RetroAchievements (softcore only, from Xenogears Dual 0.49): on / off, the login box (the password never reaches this page), log
        // out, the ACHIEVEMENTS page's list (Ra.achievementsJson) or "null", the font for the cards, and the disc's hash:
        // this page reads each disc file (menu/rahash.js) and hands the hash back with the file's key (raKey)
        @JavascriptInterface public void raOn(final boolean on) { ui.post(new Runnable() { public void run() { ra.setOn(on); } }); }
        @JavascriptInterface public void raLogin() { ui.post(new Runnable() { public void run() { showRaLogin(); } }); }
        @JavascriptInterface public void raLogout() { ui.post(new Runnable() { public void run() { ra.logout(); } }); }
        @JavascriptInterface public String raList() { return ra.achievementsJson(); }
        @JavascriptInterface public void raFont(String dataUrl) { if (!cards.hasFont()) cards.setFont(dataUrl); }
        @JavascriptInterface public double raDiscSize(int slot) { File f = raData(slot); return f != null ? f.length() : 0; }
        @JavascriptInterface public String raDiscRead(int slot, double off, int len) { return raRead(slot, off, len); }
        @JavascriptInterface public void raHashDone(final int slot, final String key, final String hash) {
            ui.post(new Runnable() { public void run() { raHashSet(slot, key, hash); } });
        }
        @JavascriptInterface public void raHashFailed(final int slot, final String key, final String why) {
            ui.post(new Runnable() { public void run() {
                raClose(slot);
                if (running && slot == currentDisc() && key.equals(raKey(slot))) ra.hashFailed(why);
            }});
        }

        // ---- choosing files (0.17): "disc" (slot 0 to 3), "bios" or "card" in Android's own picker. A picked disc waits in state() ("picked") until pickedTaken;
        // one with no path the app can read is copied in once the page has asked (copyPicked: [{uri, name, size}]), and copyDrop throws away a copy that turns out wrong
        @JavascriptInterface public void pickFile(String kind, int slot) {
            final int code = "bios".equals(kind) ? FilePick.BIOS : "card".equals(kind) ? FilePick.CARD : FilePick.DISC + Math.max(0, Math.min(DISCS - 1, slot));
            ui.post(new Runnable() { public void run() { choose(code, true); } });
        }
        @JavascriptInterface public void pickedTaken(int n) { files.taken(n); }
        @JavascriptInterface public String discsBeside(String path) {
            JSONArray a = new JSONArray();
            try { if (!CardWatch.going(files.where, new File(path))) for (File f : DiscFinder.beside(new File(path))) a.put(files.json(f)); } catch (Exception e) { CrashReport.step("the discs beside a picked one: " + FilePick.why(e)); }
            return a.toString();
        }
        @JavascriptInterface public void copyPicked(int slot, String list) { files.copy(slot, list); }
        @JavascriptInterface public String copyState() { return files.copyState(); }
        @JavascriptInterface public void copyStop() { files.stopCopy(); }
        @JavascriptInterface public void copyDrop(String path) { files.drop(path); }
        @JavascriptInterface public double copyRoom() { return files.room(); }
        // ---- FIND MY DISCS, and what the search under way has found since the last time: {over, dirs, cut, packed, groups: a folder's files each}; "off" when it was called off
        @JavascriptInterface public void findDiscs() { ui.post(new Runnable() { public void run() {
            if (hasStorage()) MainActivity.this.findDiscs(true);
            else { findNext = askedByRow = true; MainActivity.this.requestStorage(); }
        } }); }
        @JavascriptInterface public String findTake(int n) {
            try {
                DiscFinder.Search s = search;
                JSONObject o = new JSONObject();
                if (s == null || s.stop || n != s.number) { if (s != null && s.stop) s.told = true; return o.put("over", true).put("off", true).toString(); }   // another number: a new search has begun, and has its own loop (0.19)
                boolean over = s.over;                             // asked before what it found: nothing can come after it
                JSONArray gs = new JSONArray();
                for (List<File> l : s.take()) { JSONArray g = new JSONArray(); for (File f : l) g.put(files.json(f)); gs.put(g); }
                if (over) s.told = true;
                return o.put("over", over).put("cut", s.cut).put("dirs", s.dirs).put("packed", s.packed == null ? "" : s.packed).put("groups", gs).toString();
            } catch (Exception e) { CrashReport.step("the search's finds", e); return "{\"over\":true,\"off\":true}"; }
        }
        @JavascriptInterface public void findStop() { MainActivity.this.findStop(); }

        // ---- the menu's own file list, for a device without a picker: from the device's storage, or from a list of the storages where there's a card too (path ":")
        @JavascriptInterface public String listDir(String path) {
            try {
                List<File> all = FilePick.storages(MainActivity.this, files.where);
                File dir = path == null || path.isEmpty() || path.equals(":") ? null : new File(path);
                if (dir != null && !dir.isDirectory()) dir = null;
                boolean top = dir == null && all.size() > 1;
                if (dir == null) dir = Environment.getExternalStorageDirectory();
                JSONObject o = new JSONObject();
                JSONArray arr = new JSONArray();
                if (top) {
                    for (File f : all) arr.put(new JSONObject().put("name", files.where.onCard(f) ? "SD CARD " + f.getName() : "THIS DEVICE").put("path", f.getAbsolutePath()).put("dir", true).put("size", 0));
                    return o.put("path", "").put("parent", "").put("entries", arr).toString();
                }
                o.put("path", dir.getAbsolutePath());
                File parent = dir.getParentFile();
                o.put("parent", all.contains(dir) ? (all.size() > 1 ? ":" : "") : parent != null && parent.canRead() ? parent.getAbsolutePath() : "");
                File[] fs = dir.listFiles();
                if (fs != null) {
                    Arrays.sort(fs, new Comparator<File>() { public int compare(File a, File b) {
                        if (a.isDirectory() != b.isDirectory()) return a.isDirectory() ? -1 : 1;
                        return a.getName().compareToIgnoreCase(b.getName()); } });
                    for (File f : fs) {
                        if (f.getName().startsWith(".")) continue;
                        JSONObject e = new JSONObject();
                        e.put("name", f.getName()); e.put("path", f.getAbsolutePath());
                        e.put("dir", f.isDirectory()); e.put("size", f.isDirectory() ? 0 : f.length());
                        e.put("disc", discName(f.getName()));
                        e.put("slot", DiscFinder.slot(f.getName()));
                        e.put("bios", !f.isDirectory() && f.length() == 524288);
                        e.put("card", !f.isDirectory() && CardFile.listable(f.getName(), f.length()));
                        arr.put(e);
                    }
                }
                o.put("entries", arr);
                return o.toString();
            } catch (Exception e) { return "{\"entries\":[]}"; }
        }

        @JavascriptInterface public void requestStorage() { ui.post(new Runnable() { public void run() { askedByRow = true; MainActivity.this.requestStorage(); } }); }

        @JavascriptInterface public void setDisc(int slot, String path) {
            if (slot < 0 || slot >= DISCS) return;
            prefs.edit().putString("disc" + (slot + 1), path == null ? "" : path).apply();
            CrashReport.step("Disc " + (slot + 1) + (path == null || path.isEmpty() ? " cleared" : " chosen"));
        }
        // the page reads a file's own disc ID before it calls setDisc (0.14)
        @JavascriptInterface public double pickSize(String path) { return MainActivity.this.pickSize(path); }
        @JavascriptInterface public String pickRead(String path, double off, int len) { return MainActivity.this.pickRead(path, off, len); }
        @JavascriptInterface public void pickDone() { closePick(); }

        @JavascriptInterface public void setBootDisc(int slot) { if (slot >= 0 && slot < DISCS) prefs.edit().putInt("bootDisc", slot).apply(); }

        @JavascriptInterface public boolean importBios(String path) {
            File src = new File(path);
            return src.isFile() && src.length() == BIOS_SIZE && MainActivity.this.importBios(src.getName(), readAll(src));
        }

        @JavascriptInterface public void removeBios(String name) { new File(sysDir, new File(name).getName()).delete(); }

        // ---- playing: START / CONTINUE / RESUME, back to the launcher, reset, save states, disc swap
        @JavascriptInterface public void start() { ui.post(new Runnable() { public void run() { startGame(); } }); }
        @JavascriptInterface public void continueGame() { ui.post(new Runnable() { public void run() { MainActivity.this.continueGame(); } }); }
        @JavascriptInterface public void resume() { ui.post(new Runnable() { public void run() { if (running) showMenu(false); } }); }
        @JavascriptInterface public void toLauncher() { ui.post(new Runnable() { public void run() { saveOnLeave(); stopGame(); showMenu(true); menuJs("openLauncher()"); } }); }
        @JavascriptInterface public void reset() { ui.post(new Runnable() { public void run() { if (running) { resetGame(); showMenu(false); } } }); }
        /** The pause menu's LINK PANEL (0.3, the standard layout): back to the game with Link's panel slid out (or in), as the hotkey does. */
        @JavascriptInterface public void linkPanel() { ui.post(new Runnable() { public void run() {
            if (running) showMenu(false);
            if (railMode != 0 && link != null) link.evaluateJavascript("window.railToggle&&railToggle()", null);
        } }); }

        // SAVE STATES (0.48): the page asks only once it has its second tap (or for a save to an empty slot), and says what came of it
        // (stateDone). After a save the page stays with the new picture; after a load the menu closes and the game plays on.
        @JavascriptInterface public void saveState(final int slot) {
            if (slot < 1 || slot > SLOTS || !running) { menuJs("stateDone(" + slot + ",false,'save')"); return; }
            emu.post(new Runnable() { public void run() {
                menuJs("stateDone(" + slot + "," + saveToSlot(slot) + ",'save')");
            }});
        }

        @JavascriptInterface public void loadState(final int slot) {
            ui.post(new Runnable() { public void run() {
                if (slot < 1 || slot > SLOTS) { loadSaid(slot, ""); return; }
                loadInto(statePath(slot), new Loaded() { public void done(boolean ok, String why) {
                    if (!ok) { loadSaid(slot, why); return; }
                    if (running) showMenu(false);
                    osd("LOADED SLOT " + slot);
                } });
            }});
        }

        /** LOAD STATE in the launcher with no game on: start the game from that slot. */
        @JavascriptInterface public void startFromSlot(final int slot) {
            ui.post(new Runnable() { public void run() { MainActivity.this.startFromSlot(slot); } });
        }

        /** Swap to Disc 1-4 while playing. */
        @JavascriptInterface public void insertDisc(final int slot) {
            emu.post(new Runnable() { public void run() {
                // looked at first (0.19): a swap to a file that isn't there leaves the drive empty. One that fails after all puts the old disc back
                int at = placeOf(slot), was = Native.discIndex();
                boolean there = isM3u(discPath(bootSlot)) || discOk(slot), can = there && at >= 0 && at < Native.discCount(), ok = can && Native.setDisc(at);
                if (can && !ok) Native.setDisc(was);
                CrashReport.step("Disc " + (slot + 1) + (ok ? " inserted" : " not inserted"));
                if (ok) raAfterLoad(false);   // RetroAchievements: another disc of the set (a media change)
                toast(ok ? "Disc " + (slot + 1) + " inserted" : there && at < 0 ? "Disc " + (slot + 1) + " wasn't there when the game started. QUIT TO TITLE and CONTINUE, then insert it."
                        : there ? "Disc " + (slot + 1) + " can't be read" : orCard(slot, "Pick Disc " + (slot + 1) + " in the launcher first"));
                menuJs("refresh()");
            }});
        }

        // ---- settings (prefs), fast forward, rebinding and hotkeys
        @JavascriptInterface public void setBool(final String key, final boolean v) {
            prefs.edit().putBoolean(key, v).apply();
            ui.post(new Runnable() { public void run() {
                applyInputOptions();
                if (key.equals("hires") || key.equals("hleBios")) applyCoreOptions();
                if (key.equals("rewind")) applyRewind();
                if (key.equals("subs")) subTick.run();
                if (key.equals("link") || key.equals("swapScreens") || key.equals("touch") || key.equals("hires") || key.equals("integer") || key.equals("wide")) applyLayout();   // integer: the picture's place, so the border's and the touch pad's too
            }});
        }

        @JavascriptInterface public void setInt(final String key, final int v) {
            prefs.edit().putInt(key, v).apply();
            ui.post(new Runnable() { public void run() {
                applyInputOptions();
                if (key.equals("padType") && running) Native.setPadType(v);
                if (key.equals("layout") || key.equals("touchMode")) { applyLayout(); menuJs("refresh()"); }   // AUTO: what it came to
                if (key.equals("screen") && link != null) link.evaluateJavascript("window.lookIs&&lookIs(" + v + ")", null);
            }});
        }

        @JavascriptInterface public void setFastForward(boolean on) { emu.fastForward = on; }

        // CONTROLLER BUTTONS: the page waits for a key for a button (its bit), a hotkey or a combo (-1 the COMBO KEY); the key comes through onKey
        private void waitFor(final int what) { ui.post(new Runnable() { public void run() { bindWait = what; bindMsg = ""; menuJs("refresh()"); } }); }
        @JavascriptInterface public void bindStart(int bit) { if (bit >= 0 && bit < Keys.BUTTONS) waitFor(bit); }
        @JavascriptInterface public void hotStart(int i) { if (i >= 0 && i < Keys.HOT.length) waitFor(Keys.HOT0 + i); }
        @JavascriptInterface public void comboStart(int i) { if (i >= -1 && i < Combos.NAMES.length) waitFor(COMBO_WAIT + 1 + i); }
        @JavascriptInterface public void bindCancel() { waitFor(-1); }
        @JavascriptInterface public void hotClear(final int i) { ui.post(new Runnable() { public void run() {
            bindWait = -1; Keys k = keys().copy(); k.clear(Keys.HOT0 + i); keepKeys(k); menuJs("refresh()"); } }); }
        /** BACK TO DEFAULTS: the buttons, the hotkeys and the combos. */
        @JavascriptInterface public void bindReset() { ui.post(new Runnable() { public void run() {
            bindWait = -1; bindMsg = "";
            Keys k = new Keys(); k.defaults(); keepKeys(k);
            combos().reset(); saveCombos();
            menuJs("refresh()"); } }); }
        /** The caret is in one of the menu's text boxes (MODS): a keyboard's keys are the box's until it leaves. */
        @JavascriptInterface public void typing(boolean on) { typing = on; }

        /** SYSTEM > LICENCES: the licences of the free software inside, from the APK (assets/licence), the core's GPL first. */
        @JavascriptInterface public String licence() {
            StringBuilder s = new StringBuilder();
            for (String n : new String[] { "pcsx_rearmed-AUTHORS.txt", "pcsx_rearmed-COPYING.txt", "libchdr-LICENSE.txt", "rcheevos-LICENSE.txt" }) {
                try (InputStream in = getAssets().open("licence/" + n)) {
                    java.io.ByteArrayOutputStream o = new java.io.ByteArrayOutputStream();
                    byte[] b = new byte[8192];
                    for (int r; (r = in.read(b)) > 0; ) o.write(b, 0, r);
                    s.append("\n---- ").append(n, 0, n.length() - 4).append(" ----\n\n").append(o.toString("UTF-8")).append('\n');
                } catch (Exception ignored) {}
            }
            return s.toString();
        }

        // ---- the playtest codes' page, and the signed end cards
        @JavascriptInterface public String dev(String what) { return devAction(what); }
        @JavascriptInterface public String cards() { return signed.list(); }
        @JavascriptInterface public void cardDelete(double ts) { signed.delete((long) ts); menuJs("refresh()"); }

        // ---- the diagnostics report, memory card tools, bezels, Link on this screen, mods, quitting
        @JavascriptInterface public String diagnostics() { try { return diagnosticsReport(); } catch (Throwable t) { return "report failed: " + t; } }

        /** SETTINGS > MEMORY CARD: FORMAT, IMPORT SAVE (from the launcher) and EXPORT SAVE. */
        @JavascriptInterface public void formatCard() {
            ui.post(new Runnable() { public void run() {
                toast(installCard(CardFile.blankCard()) ? "Memory card formatted. The old card is in saves/backup." : "Couldn't format the memory card");
                menuJs("refresh()");
            }});
        }
        @JavascriptInterface public void importSave(final String path) { ui.post(new Runnable() { public void run() { MainActivity.this.importSave(path); } }); }
        @JavascriptInterface public void importConfirm() { ui.post(new Runnable() { public void run() { MainActivity.this.importConfirm(); } }); }
        @JavascriptInterface public void importCancel() { importData = null; importWaits = false; }
        @JavascriptInterface public void importSeen() { importWaits = false; }
        @JavascriptInterface public void exportSave() { ui.post(new Runnable() { public void run() { MainActivity.this.exportSave(); } }); }

        /** room | off | window | a PNG in the bezels folder */
        @JavascriptInterface public void setBezel(final String style) {
            prefs.edit().putString("bezel", style).apply();
            ui.post(new Runnable() { public void run() { bezel.setStyle(style); applyLayout(); menuJs("refresh()"); } });
        }

        @JavascriptInterface public void toggleLinkOnPhone() {
            ui.post(new Runnable() { public void run() { linkOnPhone = !linkOnPhone; applyLayout(); menuJs("refresh()"); } });
        }

        @JavascriptInterface public void setMod(String id, boolean on) {
            prefs.edit().putBoolean(id, on).apply();
            ui.post(new Runnable() { public void run() { applyMods(); } });
        }

        @JavascriptInterface public boolean addMod(String name, String code) {
            try {
                if (name == null || name.trim().isEmpty() || code == null || code.trim().isEmpty()) return false;
                JSONArray user = new JSONArray(prefs.getString("userMods", "[]"));
                JSONObject m = new JSONObject();
                m.put("name", name.trim()); m.put("code", code.trim());
                user.put(m);
                prefs.edit().putString("userMods", user.toString()).putBoolean("mod:" + name.trim(), true).apply();
                ui.post(new Runnable() { public void run() { applyMods(); } });
                return true;
            } catch (Exception e) { return false; }
        }

        @JavascriptInterface public void removeMod(String name) {
            try {
                JSONArray user = new JSONArray(prefs.getString("userMods", "[]")), keep = new JSONArray();
                for (int i = 0; i < user.length(); i++) if (!user.getJSONObject(i).optString("name").equals(name)) keep.put(user.get(i));
                prefs.edit().putString("userMods", keep.toString()).remove("mod:" + name).apply();
                ui.post(new Runnable() { public void run() { applyMods(); } });
            } catch (Exception ignored) {}
        }

        @JavascriptInterface public void exitApp() { ui.post(new Runnable() { public void run() { saveOnLeave(); stopGame(); finish(); } }); }
        @JavascriptInterface public void toast(String s) { MainActivity.this.toast(s); }
    }

    /** window.KoudelkaLink — live RAM for the Koudelka Link screen (Koudelka Dual 0.1's API, as Xenogears Dual's window.XenoLink). */
    final class LinkBridge {
        @JavascriptInterface public String gameId() { return gameId; }
        @JavascriptInterface public boolean running() { return running && !emu.paused; }
        @JavascriptInterface public int disc() { return running ? currentDisc() + 1 : 0; }
        @JavascriptInterface public double frame() { return emu.frameCount; }
        @JavascriptInterface public String version() { return VERSION; }

        @JavascriptInterface public String readHex(int addr, int len) {
            byte[] b = running ? Native.readRam(addr, len) : null;
            if (b == null) return "";
            StringBuilder sb = new StringBuilder(len * 2);
            for (byte x : b) sb.append(Character.forDigit((x >> 4) & 15, 16)).append(Character.forDigit(x & 15, 16));
            return sb.toString();
        }
        @JavascriptInterface public int u8(int addr) { byte[] b = running ? Native.readRam(addr, 1) : null; return b == null ? -1 : b[0] & 0xff; }
        @JavascriptInterface public int u16(int addr) { byte[] b = running ? Native.readRam(addr, 2) : null; return b == null ? -1 : (b[0] & 0xff) | (b[1] & 0xff) << 8; }
        @JavascriptInterface public double u32(int addr) {
            byte[] b = running ? Native.readRam(addr, 4) : null;
            if (b == null) return -1;
            return (double) (((long) (b[0] & 0xff)) | ((long) (b[1] & 0xff) << 8) | ((long) (b[2] & 0xff) << 16) | ((long) (b[3] & 0xff) << 24));
        }
        @JavascriptInterface public boolean writeHex(int addr, String hex) {
            if (!running || hex == null || (hex.length() & 1) != 0) return false;
            byte[] b = new byte[hex.length() / 2];
            for (int i = 0; i < b.length; i++) b[i] = (byte) Integer.parseInt(hex.substring(i * 2, i * 2 + 2), 16);
            return Native.writeRam(addr, b);
        }

        /** Same reply text as RetroArch's UDP commands, so existing Link code keeps working. */
        @JavascriptInterface public String command(String cmd) {
            if (cmd == null) return "";
            String[] p = cmd.trim().split("\\s+");
            if (p.length == 0) return "";
            String c = p[0].toUpperCase(Locale.US);
            try {
                if ((c.equals("READ_CORE_MEMORY") || c.equals("READ_CORE_RAM")) && p.length >= 3) {
                    int addr = (int) Long.parseLong(p[1].replace("0x", ""), 16);
                    byte[] b = running ? Native.readRam(addr, Integer.parseInt(p[2])) : null;
                    if (b == null) return c + " " + p[1] + " -1";
                    StringBuilder sb = new StringBuilder(c).append(' ').append(p[1]);
                    for (byte x : b) sb.append(' ').append(Character.forDigit((x >> 4) & 15, 16)).append(Character.forDigit(x & 15, 16));
                    return sb.toString();
                }
                if ((c.equals("WRITE_CORE_MEMORY") || c.equals("WRITE_CORE_RAM")) && p.length >= 3) {
                    int addr = (int) Long.parseLong(p[1].replace("0x", ""), 16);
                    byte[] b = new byte[p.length - 2];
                    for (int i = 2; i < p.length; i++) b[i - 2] = (byte) Integer.parseInt(p[i], 16);
                    return c + " " + p[1] + " " + (running && Native.writeRam(addr, b) ? b.length : -1);
                }
                if (c.equals("GET_STATUS")) {
                    if (!running) return "GET_STATUS CONTENTLESS";
                    return "GET_STATUS " + (emu.paused ? "PAUSED" : "PLAYING") + " playstation,Koudelka,crc32=0";
                }
                if (c.equals("VERSION")) return "1.19.1";
            } catch (Exception ignored) {}
            return "";
        }
    }

    /**
     * window.Native — the same bridge Koudelka Link's Android app gives its web page, answered from the
     * emulator instead of RetroArch's UDP port. poll() replies through onMem() in the exact format of Link's
     * own Link.poll: {seq, sent, got, err, ok: {pageHex: 512 hex chars}}.
     */
    /* ---- files made from the player's disc, kept in the app's files/gen folder: Link's (LinkNative.gen*) and, from 0.3, the menu's kit
       of pictures (MenuBridge.kit*, under gen/kit). One folder, so both pages load them as file:// URLs from the same place. */
    File genRoot() { File d = new File(getFilesDir(), "gen"); d.mkdirs(); return d; }
    File genPath(String p) throws Exception {
        if (p == null || p.contains("..") || p.startsWith("/")) throw new Exception("bad path");
        return new File(genRoot(), p);
    }
    /** a text file there (a manifest), "" when it isn't there or is over 1 MB */
    String genText(String p) {
        try {
            File f = genPath(p);
            if (!f.isFile() || f.length() > (1 << 20)) return "";
            byte[] b = new byte[(int) f.length()];
            try (FileInputStream in = new FileInputStream(f)) { int n = 0, r; while (n < b.length && (r = in.read(b, n, b.length - n)) > 0) n += r; }
            return new String(b, "UTF-8");
        } catch (Exception e) { return ""; }
    }
    /** writes base64 bytes there, whole or not at all (a .part file renamed); "ok" or "ERR:why" */
    String genPut(String p, String b64) {
        try {
            File f = genPath(p), part = new File(f.getPath() + ".part");
            f.getParentFile().mkdirs();
            try (FileOutputStream o = new FileOutputStream(part)) { o.write(Base64.decode(b64, Base64.DEFAULT)); }
            if (!part.renameTo(f)) { f.delete(); if (!part.renameTo(f)) return "ERR:rename"; }
            return "ok";
        } catch (Exception e) { return "ERR:" + e.getMessage(); }
    }
    static void delTree(File f) { File[] k = f.listFiles(); if (k != null) for (File x : k) delTree(x); f.delete(); }

    final class LinkNative {
        // Optional, player-supplied display labels, over the page's own (0.16: foenames.js). Read only this fixed filename.
        @JavascriptInterface public String enemyNames() {
            for (int slot = -1; slot < DISCS; slot++) {
                if (slot >= 0 && !discOk(slot)) continue;
                File dir = slot < 0 ? new File(baseDir, "link") : new File(discPath(slot)).getParentFile();
                if (dir == null) continue;
                File file = new File(dir, "Koudelka-enemies.json");
                if (!file.isFile() || file.length() > 16384) continue;
                byte[] data = readAll(file);
                if (data != null) return new String(data, java.nio.charset.StandardCharsets.UTF_8);
            }
            return "";
        }
        private File gen() { return genRoot(); }
        private File genFile(String p) throws Exception { return genPath(p); }
        private void js(final String code) {
            ui.post(new Runnable() { public void run() { if (link != null) link.evaluateJavascript(code, null); } });
        }
        private String q(String v) { return "'" + v.replace("\\", "\\\\").replace("'", "\\'") + "'"; }

        // ---- the single-screen layout: whether the page is the panel, and the panel going in and out
        @JavascriptInterface public boolean panelOn() { return railMode == 1; }
        @JavascriptInterface public void railDrawer(boolean open) { railDrawerOpen = open; }
        @JavascriptInterface public void railGeom(double panelW, double arrowW, double arrowH) { railPanelW = panelW; railArrowW = arrowW; railArrowH = arrowH; }

        // ---- RAM polls and commands: what Link's own app does over RetroArch's UDP port, answered from the emulator
        @JavascriptInterface public void poll(String host, int port, final String mode, final String pagesCsv, final int seq) {
            synchronized (linkIo) { if (linkIo.isShutdown()) return; linkIo.execute(new Runnable() { public void run() {
                String[] pages = pagesCsv == null || pagesCsv.isEmpty() ? new String[0] : pagesCsv.split(",");
                StringBuilder ok = new StringBuilder();
                int got = 0;
                String err = "";
                for (String ph : pages) {
                    try {
                        long page = Long.parseLong(ph.trim(), 16) & 0x1FFF;
                        byte[] b = running ? Native.readRam((int) (0x80000000L + (page << 8)), 256) : null;
                        if (b == null) { err = "timeout"; continue; }
                        if (ok.length() > 0) ok.append(',');
                        ok.append('"').append(Long.toHexString(page)).append("\":\"");
                        for (byte x : b) ok.append(Character.forDigit((x >> 4) & 15, 16)).append(Character.forDigit(x & 15, 16));
                        ok.append('"');
                        got++;
                    } catch (Exception e) { err = "short"; }
                }
                if (!running && pages.length > 0) {      // like a link with nothing on the other end
                    try { Thread.sleep(400); } catch (InterruptedException ignored) {}
                    err = "timeout"; got = 0; ok.setLength(0);
                }
                js("window.onMem&&onMem({seq:" + seq + ",sent:" + pages.length + ",got:" + got + ",err:\"" + err + "\",ok:{" + ok + "}})");
            }}); }
        }

        /** Link's FF button and other RetroArch commands. */
        @JavascriptInterface public void send(String host, int port, String cmd) {
            String c = cmd == null ? "" : cmd.trim().toUpperCase(Locale.US);
            if (c.equals("FAST_FORWARD")) emu.fastForward = !emu.fastForward;
            else if (c.equals("PAUSE_TOGGLE")) ui.post(new Runnable() { public void run() { if (running) { if (menuVisible) showMenu(false); else pauseMenu(); } } });
            else if (c.equals("RESET")) ui.post(new Runnable() { public void run() { if (running) resetGame(); } });
        }

        /** Link's FF tab (0.9, Dual Playbook 05 `ff(mode)`): -1 reads, 0 off, 1 on, 2 toggles; the answer is the speed after, 1 fast.
         *  The tab reads it on every draw, so the hotkey and the pause menu's FAST FORWARD show there too. */
        @JavascriptInterface public int ff(int mode) {
            if (mode == 0 || mode == 1) emu.fastForward = mode == 1;
            else if (mode == 2) emu.fastForward = !emu.fastForward;
            return emu.fastForward ? 1 : 0;
        }

        /** Link's PAUSE GAME (0.9, Dual Playbook 05 "Link page"): the pause menu at once, whatever of Link's is over the game. */
        @JavascriptInterface public void pauseGame() {
            ui.post(new Runnable() { public void run() { if (running && !menuVisible) pauseMenu(); } });
        }

        // ---- 0.14: SCREEN LOOK, the end card's signing field over the whole screen, and the cards signed there
        /** SCREEN LOOK as the page starts; lookIs(v) tells it of a change. */
        @JavascriptInterface public int screenLook() { return prefs.getInt("screen", 0); }
        /** The signing field is up: every touch is the page's, and the controller's Back shuts it (onPadShut). */
        @JavascriptInterface public void panelFull(final boolean on) { setPadUp(on); }
        /** A signed card (JSON), kept by its time: the same time again replaces it. True once it's on disk. */
        @JavascriptInterface public boolean cardSave(double ts, String json) {
            boolean ok = signed.save((long) ts, json);
            if (!ok) CrashReport.step("a signed card wasn't kept");
            menuJs("refresh()");
            return ok;
        }
        @JavascriptInterface public String cards() { return signed.list(); }
        /** A playtest code or a GameShark mod has been on in this game: the card says so. */
        @JavascriptInterface public boolean devUsed() { return devUsed; }

        /** Whether the playtest codes are shown (the Konami code, 0.9): Link's SETTINGS shows its debug lines only then. */
        @JavascriptInterface public boolean devUnlocked() { return prefs.getBoolean("devUnlock", false); }

        // ---- the app's version (Koudelka Link's settings show it), and Disc 1 for what the page builds from the disc: this app
        // already knows where it is, so no file picker
        @JavascriptInterface public String version() { return VERSION; }
        @JavascriptInterface public String discName() { File f = discOk(0) ? disc1Data() : null; return f == null ? "" : f.getName(); }
        @JavascriptInterface public double discSize() { File f = discOk(0) ? disc1Data() : null; return f == null ? 0 : f.length(); }
        @JavascriptInterface public void discPick() {
            if (!discOk(0)) { toast("Choose Disc 1 in the launcher first"); js("window.onDiscPicked&&onDiscPicked(null)"); return; }
            File f = disc1Data();
            js("window.onDiscPicked&&onDiscPicked(" + q(f.getName()) + "," + f.length() + ")");
        }
        @JavascriptInterface public String discRead(double off, int len) { return readDisc1(off, len); }

        // ---- files Link builds from the disc (maps, pictures, names), kept in the app's files/gen folder
        @JavascriptInterface public String genDir() { return gen().getAbsolutePath(); }
        @JavascriptInterface public boolean genHas(String p) { try { return genFile(p).isFile(); } catch (Exception e) { return false; } }
        @JavascriptInterface public String genRead(String p) { return genText(p); }
        @JavascriptInterface public String genWrite(String p, String b64) { return genPut(p, b64); }
        @JavascriptInterface public void genClear() { delTree(gen()); }

        // ---- keyboard focus while one of the page's text boxes has the caret
        @JavascriptInterface public void focusable(final boolean on) { ui.post(new Runnable() { public void run() { linkFocus(on); } }); }
        // ---- save states from Link's settings panel (same 4 slots as the pause menu) ----
        @JavascriptInterface public String stateInfo() {
            JSONArray a = new JSONArray();
            for (int i = 1; i <= 4; i++) a.put(SlotFiles.savedAt(statePath(i)));
            return a.toString();
        }
        /** the slot's picture ("" if none), from 0.18 */
        @JavascriptInterface public String stateThumb(int slot) { return slot >= 1 && slot <= 4 && statePath(slot).isFile() ? thumbUrl(statePath(slot)) : ""; }
        @JavascriptInterface public void stateSave(final int slot) {
            ui.post(new Runnable() { public void run() {
                if (!running || slot < 1 || slot > SLOTS) { stateSaid(slot, false, "save", ""); return; }
                emu.post(new Runnable() { public void run() { stateSaid(slot, saveToSlot(slot), "save", ""); menuJs("refresh()"); } });
            }});
        }
        @JavascriptInterface public void stateLoad(final int slot) {
            ui.post(new Runnable() { public void run() {
                if (!running || slot < 1 || slot > SLOTS) { stateSaid(slot, false, "load", ""); return; }
                loadInto(statePath(slot), new Loaded() { public void done(boolean ok, String why) { stateSaid(slot, ok, "load", why); menuJs("refresh()"); } });
            }});
        }
        private void stateSaid(int slot, boolean ok, String what, String why) {
            js("window.onStateDone&&onStateDone(" + slot + "," + ok + ",'" + what + "'," + JSONObject.quote(why) + ")");
        }

        /** What the page is doing, for the freeze report (CrashCollect.watch). */
        @JavascriptInterface public void beat(String stage) { CrashCollect.stage = stage; CrashCollect.stageAt = android.os.SystemClock.uptimeMillis(); }
    }
}
