"""shop_gfx.py ROM    card shop BG text (Duel Masters 2)
Pack opening hints (BG2, 8bpp sheet LZ 0x698A54 = the pack pictures, 512 tiles filling its charblock; raw 30-wide map
0x69D7D8, rows 15-16 and 18-19): Aボタンでカット / Bボタンでもどる, white 0x0F with outline 0x03 on transparent 0.
The sheet has no free tile slots, only the 27 tiles of the two Japanese lines: the Italian lines "Tasto A: Apri" /
"Tasto B: Esci" are laid out anew in these (equal tiles once: both lines share "Tasto") and the map cells follow.
枚 in the right column of the (still empty) card list box (8bpp tile 0x1D1, rows 5, 8, .. 17): replaced by the plain
box tile 0x1D2 (the revealed cards show their counts with the list font's x)."""
import sys, os, struct
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from menu_gfx import store
import textgfx

SHEET, MAP, W = 0x698A54, 0x69D7D8, 30
LINES = [((8, 120, 96, 136), "Tasto A: Apri"), ((8, 144, 96, 160), "Tasto B: Esci")]
INK, RING = 0x0F, 0x03
UNIT, UNIT_BG = 0x1D1, 0x1D2

def main():
    rom = bytearray(open(sys.argv[1], "rb").read())
    data, clen = lz77(rom, SHEET)[:2]; data = bytearray(data)
    cells = [MAP + 2 * (cy * W + cx) for (x0, y0, x1, y1), _ in LINES for cy in range(y0 // 8, y1 // 8) for cx in range(x0 // 8, x1 // 8)]
    old = [struct.unpack_from("<H", rom, a)[0] for a in cells]
    slots, tiles, new = sorted({e & 0x3FF for e in old} - {0}), {bytes(64): 0}, []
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
        for cy in range(y0, y1, 8):
            for cx in range(x0, x1, 8):
                t = bytes(img[(cx + x, cy + y)] for y in range(8) for x in range(8))
                if t not in tiles:
                    if not slots: raise SystemExit("shop hint: no tile left for %r" % text)
                    tiles[t] = slots.pop(0); data[tiles[t] * 64:tiles[t] * 64 + 64] = t
                new.append(tiles[t])
    pal = next(e & 0xF000 for e in old if e & 0x3FF)
    for a, t in zip(cells, new): struct.pack_into("<H", rom, a, pal | t if t else 0)
    data[UNIT * 64:UNIT * 64 + 64] = data[UNIT_BG * 64:UNIT_BG * 64 + 64]
    print("shop hints: %s" % store(rom, SHEET, bytes(data), clen))
    open(sys.argv[1], "wb").write(rom)

if __name__ == "__main__":
    main()
