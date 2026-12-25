"""Koudelka Dual's launcher icon, app/res/drawable/icon.png (192 x 192), drawn from scratch: no game art.

A big gold K and DUAL in the menu's own 5 x 7 pixel font (app/assets/menu/menufont.js, the same glyph rows), on the menu's
dark blue panel inside its gold frame. Run from anywhere: python3 tools/make_icon.py (needs Pillow).
"""
import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "app", "res", "drawable", "icon.png")

# menufont.js's rows for the letters used (8 rows of 5 bits, bit 4 the left column)
GLYPH = {"K": "1112141814121100", "D": "1c12111111121c00", "U": "1111111111110e00",
         "A": "0e11111f11111100", "L": "1010101010101f00"}

N = 192
SS = 4                      # drawn at 4x, then scaled down smooth


def lerp(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def letter(d, ch, x0, y0, px, top, bottom, shadow):
    rows = GLYPH[ch]
    for r in range(7):
        bits = int(rows[r * 2:r * 2 + 2], 16)
        for x in range(5):
            if bits >> (4 - x) & 1:
                sx, sy = x0 + x * px, y0 + r * px
                d.rectangle([sx + px // 4, sy + px // 4, sx + px + px // 4 - 1, sy + px + px // 4 - 1], fill=shadow)
    for r in range(7):
        bits = int(rows[r * 2:r * 2 + 2], 16)
        c = lerp(top, bottom, r / 6)
        for x in range(5):
            if bits >> (4 - x) & 1:
                sx, sy = x0 + x * px, y0 + r * px
                d.rectangle([sx, sy, sx + px - 1, sy + px - 1], fill=c)


def main():
    S = N * SS
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # the panel: a rounded square, dark blue fading down
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], radius=34 * SS, fill=255)
    grad = Image.new("RGBA", (S, S))
    gd = ImageDraw.Draw(grad)
    for y in range(S):
        gd.line([(0, y), (S, y)], fill=lerp((0x22, 0x1f, 0x48), (0x0c, 0x0a, 0x1c), y / S) + (255,))
    img.paste(grad, (0, 0), mask)
    # the gold frame: a dark line, the band (light at the top, dark at the foot), a dark line
    for inset, width, col in ((10, 12, (0x2a, 0x1d, 0x08)), (12, 8, None)):
        box = [inset * SS, inset * SS, S - 1 - inset * SS, S - 1 - inset * SS]
        if col:
            d.rounded_rectangle(box, radius=26 * SS, outline=col + (255,), width=width * SS)
        else:
            band = Image.new("RGBA", (S, S), (0, 0, 0, 0))
            bd = ImageDraw.Draw(band)
            for y in range(S):
                bd.line([(0, y), (S, y)], fill=lerp((0xec, 0xd3, 0x94), (0x7a, 0x62, 0x38), y / S) + (255,))
            ring = Image.new("L", (S, S), 0)
            ImageDraw.Draw(ring).rounded_rectangle(box, radius=24 * SS, outline=255, width=width * SS)
            img.paste(band, (0, 0), ring)
    # K, then DUAL under it
    px = 14 * SS
    kx, ky = (S - 5 * px) // 2, 34 * SS
    letter(d, "K", kx, ky, px, (0xff, 0xec, 0xa8), (0xc9, 0xa0, 0x50), (0x08, 0x06, 0x10, 255))
    px2 = 4 * SS
    word = "DUAL"
    w = len(word) * 6 * px2 - px2
    x = (S - w) // 2
    for ch in word:
        letter(d, ch, x, 140 * SS, px2, (0xbf, 0xec, 0xff), (0x7f, 0xd8, 0xff), (0x08, 0x06, 0x10, 255))
        x += 6 * px2
    out = img.resize((N, N), Image.LANCZOS)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    out.save(OUT, optimize=True)
    print("wrote", os.path.normpath(OUT))


if __name__ == "__main__":
    main()
