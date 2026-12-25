package com.jack.koudelka;

import java.io.File;
import java.util.ArrayDeque;
import java.util.List;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Finding the discs by themselves on first run, as the ROCKNIX build does in /storage/roms/psx (Xenogears Dual 0.32).
 *
 * A disc is a file whose name has "Koudelka" in it, a .chd, .cue, .pbp, .iso or .img (best first: a .bin is left for its .cue, an .m3u
 * is never guessed). "Disc 2" to "Disc 4" or "Disk 2" in the name (a space, _ or - between, or none) makes it that disc; anything else
 * is Disc 1. The roots are searched breadth first, a few folders deep, leaving out hidden folders and Android/ (other apps' data: big,
 * and mostly unreadable). The first folder with a Disc 1 decides: every disc that folder has; a disc kept elsewhere is taken from the
 * first folder that has one. Plain Java, so tests/disc_find runs it on a made-up storage tree.
 */
final class DiscFinder {
    static final int DISCS = 4;
    static final String[] EXT = { ".chd", ".cue", ".pbp", ".iso", ".img" };
    private static final Pattern DISC = Pattern.compile("dis[ck][ _-]*([1-4])", Pattern.CASE_INSENSITIVE);
    private static final long MIN_IMAGE = 1 << 20;   // anything but a .cue under 1 MB isn't a disc image

    private DiscFinder() {}

    /** the extension's rank (0 best), or -1 when the name isn't a Koudelka disc */
    static int rank(String name) {
        String n = name.toLowerCase(Locale.US);
        if (!n.contains("koudelka") || n.startsWith(".")) return -1;
        for (int i = 0; i < EXT.length; i++) if (n.endsWith(EXT[i])) return i;
        return -1;
    }

    /** 0 for Disc 1 ... 3 for Disc 4 */
    static int slot(String name) {
        Matcher m = DISC.matcher(name);
        return m.find() ? m.group(1).charAt(0) - '1' : 0;
    }

    /** the best of each disc (paths, any may be null) in one folder */
    static String[] inFolder(File dir) {
        File[] fs = dir.listFiles();
        String[] best = new String[DISCS]; int[] br = { 99, 99, 99, 99 };
        if (fs == null) return best;
        for (File f : fs) {
            int r = rank(f.getName());
            if (r < 0 || !f.isFile()) continue;
            if (!f.getName().toLowerCase(Locale.US).endsWith(".cue") && f.length() < MIN_IMAGE) continue;
            int s = slot(f.getName());
            if (r < br[s] || (r == br[s] && f.getName().compareToIgnoreCase(new File(best[s]).getName()) < 0)) { br[s] = r; best[s] = f.getAbsolutePath(); }
        }
        return best;
    }

    /**
     * Searches the roots in order, breadth first, at most maxDepth folders down, maxDirs folders in all and maxMillis long.
     * Returns { disc1, disc2, disc3, disc4 }, any null when not found.
     */
    static String[] find(List<File> roots, int maxDepth, int maxDirs, long maxMillis) {
        long until = System.currentTimeMillis() + maxMillis;
        String[] out = new String[DISCS];
        ArrayDeque<File> q = new ArrayDeque<File>(); ArrayDeque<Integer> depth = new ArrayDeque<Integer>();
        java.util.HashSet<String> seen = new java.util.HashSet<String>();
        for (File r : roots) {
            if (r == null || !r.isDirectory()) continue;
            String key; try { key = r.getCanonicalPath(); } catch (Exception e) { key = r.getAbsolutePath(); }
            if (seen.contains(key)) continue;
            seen.add(key); q.add(r); depth.add(0);
        }
        int dirs = 0;
        while (!q.isEmpty() && dirs < maxDirs && System.currentTimeMillis() < until) {
            File d = q.poll(); int dep = depth.poll(); dirs++;
            String[] here = inFolder(d);
            if (out[0] == null && here[0] != null) { for (int s = 0; s < DISCS; s++) if (here[s] != null) out[s] = here[s]; }
            else for (int s = 1; s < DISCS; s++) if (out[s] == null && here[s] != null) out[s] = here[s];
            boolean all = true;
            for (String x : out) if (x == null) all = false;
            if (all) break;
            if (dep >= maxDepth) continue;
            File[] subs = d.listFiles();
            if (subs == null) continue;
            java.util.Arrays.sort(subs);
            for (File s : subs) {
                String n = s.getName();
                if (!s.isDirectory() || n.startsWith(".") || n.equals("Android") || n.equals("LOST.DIR")) continue;
                String key; try { key = s.getCanonicalPath(); } catch (Exception e) { key = s.getAbsolutePath(); }
                if (seen.contains(key)) continue;
                seen.add(key); q.add(s); depth.add(dep + 1);
            }
        }
        return out;
    }
}
