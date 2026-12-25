"""tools/sizzle: teaches a COPY of tests/app's phone to be filmed. Time in it stands still and moves on one screen refresh at a time, so
however long a picture takes to save, the film runs at the game's own speed.
   python3 -I patch_rig.py COPY/tests/app       (setup.sh does it; the project's own tests/app is never touched)
Every place it changes must be there exactly once, or it stops without writing anything."""
import sys
HERE = sys.argv[1]


def patch(name, *pairs):
    f = '%s/fake/%s' % (HERE, name); s = open(f, encoding='utf-8', newline='').read().replace('\r\n', '\n')
    if '/* the reel */' in s: print(name, 'is patched already'); return None
    for a, b in pairs:
        if s.count(a) != 1: sys.exit('%s: %d of\n%s' % (name, s.count(a), a))
        s = s.replace(a, b)
    return f, s


phone = patch('Phone.java',
    ('    static long up() { return System.nanoTime() / 1000000 + 100000; }\n', '''    /* the reel */
    static volatile boolean film; private static volatile long filmNs; private static java.lang.reflect.Field filmClock;
    static long nano() { return film ? filmNs : System.nanoTime(); }
    static long up() { return nano() / 1000000 + 100000; }
    /** time stops here; from now on it goes by step() */
    static void filming() throws Exception {
        filmClock = Class.forName(pkg + ".Emu").getDeclaredField("testClockNs"); filmClock.setAccessible(true);
        filmNs = System.nanoTime(); film = true; filmClock.setLong(null, filmNs);
        Thread.sleep(80);                                                      // the picture being drawn ends
        for (GL g : GL.all.toArray(new GL[0])) synchronized (g) { g.want = g.did; }
        settle();
    }
    /** the main thread has done all it had to by now */
    static void settle() throws Exception {
        for (int i = 0; i < 300; i++) { onMain(() -> null, 60000); synchronized (Q) { Msg m = Q.peek(); if (m == null || m.at > up()) return; } }
        fault("the main thread never rests", null);
    }
    /** n refreshes of a 60 Hz screen: what was due on the main thread, one picture on the GL thread, what that brought */
    static long step(int n) throws Exception {
        for (int i = 0; i < n; i++) {
            filmNs += 16666667L; filmClock.setLong(null, filmNs);
            synchronized (Q) { Q.notifyAll(); }
            settle();
            for (GL g : GL.all.toArray(new GL[0])) g.one();
            settle();
        }
        return filmNs;
    }
    static JSONObject raw(long had) throws Exception {
        synchronized (Phone.class) { JSONObject o = new JSONObject().put("w", picW).put("h", picH).put("n", pics); if (pics != had && picW > 0) o.put("d", java.util.Base64.getEncoder().encodeToString(pic)); return o; }
    }
'''),
    ('    static final class W { int id, gen;', '    static final class W { volatile int said, polls, mems; int id, gen;'),
    ('        GL(GLSurfaceView v) { view = v; all.add(this); }\n', '''        GL(GLSurfaceView v) { view = v; all.add(this); }
        long want, did;                                                        // the reel: pictures asked for and drawn
        void one() throws Exception {
            synchronized (this) {
                if (t == null) return;
                want++; notifyAll();
                long end = System.nanoTime() + 20000000000L;
                while (did < want && t != null && t.isAlive() && System.nanoTime() < end) wait(20);
                if (did < want) { fault("the reel: no picture in 20 s", null); want = did; }
            }
        }
'''),
    ('                    r.onDrawFrame(null);\n                    frames++;\n', '''                    if (film) { synchronized (this) { while (film && !quit && did >= want) wait(20); } if (quit) break; }
                    r.onDrawFrame(null);
                    frames++;
                    if (film) { synchronized (this) { did++; notifyAll(); } continue; }
'''),
    ('            long n = System.nanoTime();\n            if (state == 3)', '            long n = nano();\n            if (state == 3)'),
    ('w.url = (String) a[0]; w.gen++; w.say.clear(); return null; });', 'w.url = (String) a[0]; w.gen++; w.say.clear(); w.said = w.polls = w.mems = 0; return null; });'),
    ('if (!w.dead) w.say.add((String) a[0]); return null; });', 'if (!w.dead) { w.said++; w.say.add((String) a[0]); if (((String) a[0]).startsWith("window.onMem")) w.mems++; } return null; });'))

server = patch('Server.java',
    ('        Object[] v = new Object[a.length()];\n', '        if (name.equals("poll")) w.polls++;                                    /* the reel */\n        Object[] v = new Object[a.length()];\n'),
    ('            case "frame": return frame(c);\n', '''            case "frame": return frame(c);
            case "film": Phone.filming(); return true;
            case "step": return Phone.step(c.optInt("n", 1));
            case "pic": return Phone.raw(c.optLong("had", -1));
            case "quiet": { JSONObject o = new JSONObject(); for (Phone.W w : Phone.webs.toArray(new Phone.W[0])) if (!w.dead) o.put("" + w.id, new JSONArray().put(w.said).put(w.polls).put(w.mems)); return o; }
            case "rect": {                                                       // where the app puts the picture, and its border
                Field f = Phone.act.getClass().getDeclaredField("gameView"); f.setAccessible(true); View g = (View) f.get(Phone.act);
                Method m = g.getClass().getDeclaredMethod("gameRect", int.class, int.class); m.setAccessible(true); int[] r = (int[]) m.invoke(g, g.getWidth(), g.getHeight());
                Field z = Phone.act.getClass().getDeclaredField("bezel"); z.setAccessible(true); Object b = z.get(Phone.act); Method k = b.getClass().getDeclaredMethod("border", int.class, int.class); k.setAccessible(true);
                return new JSONArray().put(r[0]).put(r[1]).put(r[2]).put(r[3]).put(g.getWidth()).put(g.getHeight()).put((Integer) k.invoke(b, g.getWidth(), g.getHeight()));
            }
'''))
for p in (phone, server):
    if p: open(p[0], 'w', encoding='utf-8', newline='\n').write(p[1]); print('patched', p[0])
