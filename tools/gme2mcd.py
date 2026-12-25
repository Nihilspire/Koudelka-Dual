"""DexDrive .gme -> raw 128 KB .mcd, and a listing of the card's saves.
    python3 -I gme2mcd.py OUTDIR file.gme [file.gme ...]
.gme = 3904-byte DexDrive header (magic "123-456-STD") + the 131072-byte card.
"""
import os, sys

HDR = 3904
CARD = 131072


def sjis_title(b):
    # The save's title is Shift-JIS, often full-width ASCII; fold full-width to plain.
    try:
        s = b.split(b"\x00", 1)[0].decode("shift_jis", "replace")
    except Exception:
        return repr(b[:32])
    out = []
    for ch in s:
        o = ord(ch)
        if 0xFF01 <= o <= 0xFF5E:
            out.append(chr(o - 0xFEE0))
        elif o == 0x3000:
            out.append(" ")
        else:
            out.append(ch)
    return "".join(out).strip()


def listing(card):
    rows = []
    for i in range(1, 16):
        d = card[i * 128:(i + 1) * 128]
        state = int.from_bytes(d[0:4], "little")
        if state != 0x51:            # only a save's first block
            continue
        size = int.from_bytes(d[4:8], "little")
        name = d[10:30].split(b"\x00", 1)[0].decode("ascii", "replace")
        blk = card[i * 8192:(i + 1) * 8192]
        title = sjis_title(blk[4:68]) if blk[:2] == b"SC" else "(no SC header)"
        rows.append((i, size // 8192, name, title))
    return rows


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for p in sys.argv[2:]:
        data = open(p, "rb").read()
        base = os.path.splitext(os.path.basename(p))[0]
        if len(data) != HDR + CARD or not data.startswith(b"123-456-STD"):
            print(f"{base}: not a DexDrive card ({len(data)} bytes, starts {data[:11]!r})")
            continue
        card = data[HDR:]
        if card[:2] != b"MC":
            print(f"{base}: card has no MC header")
        dst = os.path.join(out, base + ".mcd")
        open(dst, "wb").write(card)
        print(f"{base}: -> {dst}")
        for i, blocks, name, title in listing(card):
            print(f"   block {i:2d}  {blocks} blk  {name:20s}  {title}")


if __name__ == "__main__":
    main()
