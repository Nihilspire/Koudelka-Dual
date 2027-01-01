package com.jack.koudelka;

import java.awt.Color;
import java.awt.Graphics2D;
import java.awt.RenderingHints;
import java.awt.image.BufferedImage;
import java.io.File;
import javax.imageio.ImageIO;

/**
 * A pane as the app draws it, with the app's own RoomBorder: Sheet ROOM OUT.png 1920x1080[:whole|:top] [PICTURE]. ROOM: the room as the kit has it
 * (kit/border.png, or the map's kit/cam/67727.jpg). PICTURE: a picture for the game's place, else it's left see-through. What comes out has the game's
 * art in it: it stays out of this folder and off every page.
 */
final class Sheet {
    public static void main(String[] v) throws Exception {
        BufferedImage in = ImageIO.read(new File(v[0]));
        int[] art = in.getRGB(0, 0, RoomBorder.AW, RoomBorder.AH, null, 0, RoomBorder.AW);
        String[] how = v[2].split(":"), size = how[0].split("x");
        int w = Integer.parseInt(size[0]), h = Integer.parseInt(size[1]);
        int[] r = BorderTest.fit(w, h, v[2].endsWith(":whole"), v[2].endsWith(":top"));
        BufferedImage out = new BufferedImage(w, h, BufferedImage.TYPE_INT_ARGB);
        int[][] at = RoomBorder.parts(w, h, r[0], r[1], r[2], r[3]), c = RoomBorder.draw(art, w, h, r[0], r[1], r[2], r[3], (r[3] - r[1]) / 240f);
        for (int i = 0; i < at.length; i++) out.setRGB(at[i][0], at[i][1], at[i][2] - at[i][0], at[i][3] - at[i][1], c[i], 0, at[i][2] - at[i][0]);
        if (v.length > 3) {
            Graphics2D g = out.createGraphics();
            g.setRenderingHint(RenderingHints.KEY_INTERPOLATION, RenderingHints.VALUE_INTERPOLATION_BICUBIC);
            g.drawImage(ImageIO.read(new File(v[3])), r[0], r[1], r[2] - r[0], r[3] - r[1], Color.BLACK, null);
            g.dispose();
        }
        ImageIO.write(out, "png", new File(v[1]));
        System.out.println(v[1] + ": the picture " + (r[2] - r[0]) + " x " + (r[3] - r[1]) + " at " + r[0] + ", " + r[1] + ", " + at.length + " strips beside it");
    }
}
