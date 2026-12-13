"""shop_gfx.py ROM    card shop BG text (Duel Masters 2)
Pack opening hints (BG2, 8bpp sheet LZ 0x698A54 = the pack pictures, 512 tiles filling its charblock; raw 30-wide map
0x69D7D8, rows 15-16 and 18-19): Aボタンでカット / Bボタンでもどる, white 0x0F with outline 0x03 on transparent 0.
The two lines share the tiles of ボタン (x 24-56 of the upper row, x 32-56 of the lower row) and the sheet has no free
tile slots, so both English lines keep "Button" in exactly those pixels: "A Button:Open" / "B Button:Back" (the upper
line has tiles for x 16-79 only: no room for a space after the colon).
枚 in the right column of the (still empty) card list box (8bpp tile 0x1D1, rows 5, 8, .. 17): replaced by the plain
box tile 0x1D2 (the revealed cards show their counts with the list font's x)."""
import sys, os, struct
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from menu_gfx import store
import textgfx

SHEET, MAP, W = 0x698A54, 0x69D7D8, 30
LINES = [((8, 120, 96, 136), "A Button:Open"), ((8, 144, 96, 160), "B Button:Back")]
INK, RING = 0x0F, 0x03
UNIT, UNIT_BG = 0x1D1, 0x1D2

def main():
    rom = bytearray(open(sys.argv[1], "rb").read())
    data, clen = lz77(rom, SHEET)[:2]; data = bytearray(data)
    def loc(x, y):
        e = struct.unpack_from("<H", rom, MAP + 2 * ((y // 8) * W + x // 8))[0]; t = e & 0x3FF
        if t == 0: return None
        sx, sy = x % 8, y % 8
        if e & 0x400: sx = 7 - sx
        if e & 0x800: sy = 7 - sy
        return t * 64 + sy * 8 + sx
    done = {}
    def put(x, y, v):
        a = loc(x, y)
        if a is None:
            if v: raise SystemExit("shop hint: (%d,%d) is on the blank tile" % (x, y))
            return
        if done.get(a, v) != v: raise SystemExit("shop hint: shared pixel (%d,%d) differs between the lines" % (x, y))
        done[a] = v; data[a] = v
    for (x0, y0, x1, y1), text in LINES:
        img = {(x, y): 0 for x in range(x0, x1) for y in range(y0, y1)}
        m = textgfx.small_mask(text, "thin")
        if len(m) < 7: m = [[0] * len(m[0])] * (7 - len(m)) + m
        tx, ty = 17, y0 + 4
        pts = {(tx + x, ty + y) for y, r in enumerate(m) for x, v in enumerate(r) if v}
        for (px, py) in pts:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if (px + dx, py + dy) not in pts: img[(px + dx, py + dy)] = RING
        for p in pts: img[p] = INK
        for (x, y), v in sorted(img.items()): put(x, y, v)
    data[UNIT * 64:UNIT * 64 + 64] = data[UNIT_BG * 64:UNIT_BG * 64 + 64]
    print("shop hints: %s" % store(rom, SHEET, bytes(data), clen))
    open(sys.argv[1], "wb").write(rom)

if __name__ == "__main__":
    main()
