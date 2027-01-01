package com.jack.koudelka;

import java.awt.Font;
import java.awt.font.FontRenderContext;
import java.io.File;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.TreeSet;

/**
 * The app's own subtitles (app/assets/subtitles, 0.27) through the app's own reader: a file for every film in which somebody speaks, each line of it read, on at some
 * moment before its film ends, and never more than three rows. What they say is for an ear to judge; no word of them is in here or printed.
 *   java com.jack.koudelka.OwnTest <app/assets/subtitles>
 */
public final class OwnTest {
    private static int pass, fail;
    private static void t(String what, boolean ok, Object... got) {
        if (ok) { pass++; System.out.println("PASS " + what); } else { fail++; System.out.println("FAIL " + what + "  " + Arrays.deepToString(got)); }
    }
    /** how long the films are by their sound on the discs, in seconds: SC00 to SC20, then SC01_0 to SC21_0 */
    private static final double[] MOVIE = { 95.04, 171.68, 43.63, 21.55, 24.27, 60.37, 77.01, 47.2, 29.81, 77.33, 216.75, 96.96, 14.29, 26.03, 54.13, 47.63, 65.23, 20.48, 39.09, 106.08, 184.59 };
    private static final double[] SCENE = { 180.87, 148.4, 181.67, 96.67, 180, 98.07, 97.67, 111.53, 135, 69, 138, 185, 111.73, 264, 168.33, 226.73, 274, 287.4, 235.73, 529.33, 143.33 };
    /** the movies in which nobody speaks */
    private static final List<Integer> SILENT = Arrays.asList(8, 12, 16, 17, 18);
    /** the opening's picture is all black from here to there, but for a card in its middle */
    private static final double BLACK = 7, LIGHT = 12;

    public static void main(String[] a) throws Exception {
        File dir = new File(a[0]);
        final Font f = new Font("SansSerif", Font.BOLD, 100);
        final FontRenderContext c = new FontRenderContext(null, true, true);
        Subs.Ruler ruler = new Subs.Ruler() { public float wide(String s) { return (float) f.getStringBounds(s, c).getWidth() / 100f; } };
        float[] room = { 300f / 13, 20f, 18f };                     // the picture's 300 dots in letters of 13 dots, then small upright screens with letters of 13 dp
        TreeSet<String> there = new TreeSet<String>(Arrays.asList(dir.list())), want = new TreeSet<String>();
        want.add("ABOUT.txt");
        for (int i = 0; i <= Subs.MOVIES; i++) if (!SILENT.contains(i)) want.add(Subs.name(i));
        for (int i = 1; i <= Subs.SCENES; i++) want.add(Subs.name(Subs.SCENE + i));
        t("a file for every film in which somebody speaks and for the opening, by its exact name, and the note about them", there.equals(want), there, want);

        int lines = 0;
        List<String> lost = new ArrayList<String>(), never = new ArrayList<String>(), late = new ArrayList<String>(), rows = new ArrayList<String>(), both = new ArrayList<String>(), odd = new ArrayList<String>();
        for (int i = 0; i <= Subs.SCENE + Subs.SCENES; i++) {
            if (i > Subs.MOVIES && i <= Subs.SCENE || !there.contains(Subs.name(i))) continue;
            File s = new File(dir, Subs.name(i));
            List<Subs.Line> l = Subs.read(s);
            String all = new String(Files.readAllBytes(s.toPath()), "UTF-8");
            double ends = i > Subs.SCENE ? SCENE[i - Subs.SCENE - 1] : MOVIE[i], last = 0;
            lines += l.size();
            if (l.isEmpty() || l.size() != all.split("-->", -1).length - 1) lost.add(s.getName() + ": " + l.size());
            if (all.indexOf('\uFFFD') >= 0 || java.util.regex.Pattern.compile("(?i)[\\[\\]<>{}\\\\\u266A]|amara|thanks for watching|subscribe|www\\.|https?:").matcher(all.replace("-->", "")).find()) odd.add(s.getName());
            boolean[] on = new boolean[l.size()];
            for (int n = 1; (n - 1) / Subs.PICTURES < ends; n++) {                // the film's clock counts its pictures from 1 on
                String w = Subs.at(l, (n - 1) / Subs.PICTURES);
                if (w != null) for (int k = 0; k < l.size(); k++) if (l.get(k).text == w) on[k] = true;
            }
            for (int k = 0; k < l.size(); k++) {
                Subs.Line p = l.get(k);
                String at = s.getName() + " line " + (k + 1);
                if (!on[k]) never.add(at);
                if (p.to > ends + .5) late.add(at);
                if (last - p.from > .25) both.add(at);                            // a line mended, and the one it was made from left beside it
                last = Math.max(last, p.to);
                for (float r : room) if (Subs.rows(p.text, r, ruler).size() > 3) { rows.add(at); break; }
            }
        }
        t("every line of theirs is read (" + lines + ")", lost.isEmpty() && lines > 1000, lost);
        t("each is on at some moment of its film", never.isEmpty(), never);
        t("none goes on after its film", late.isEmpty(), late);
        t("no two are on at once", both.isEmpty(), both);
        t("none takes more than three rows, on a small upright screen either", rows.isEmpty(), rows);
        t("no marks, no broken letters, and none of what a speech recogniser makes up in a silence", odd.isEmpty(), odd);

        List<Subs.Line> l = Subs.read(new File(dir, "SC00.srt"));
        Subs.Line d = l.get(0);
        t("the opening has one line, the disclaimer", l.size() == 1 && d.text.contains("Fan-made") && d.text.contains("not official") && d.text.contains("mistakes"), l.size());
        t("  while the picture is black, for more than four seconds", d.from >= BLACK && d.to <= LIGHT && d.to - d.from > 4, d.from, d.to);
        t("  in two rows at the most on the game's picture", Subs.rows(d.text, room[0], ruler).size() <= 2, Subs.rows(d.text, room[0], ruler));
        String note = new String(Files.readAllBytes(new File(dir, "ABOUT.txt").toPath()), "UTF-8").replaceAll("\\s+", " ");
        t("the note beside them says the same, and whose the words are", note.contains("fan-made and not official") && note.contains("can still have mistakes") && note.contains("belongs to the owners of Koudelka"));
        System.out.println(fail == 0 ? "ALL PASS (" + pass + ")" : fail + " FAILED of " + (pass + fail));
        System.exit(fail == 0 ? 0 : 1);
    }
}
