"""win_gfx.py ROM    勝利! -> WIN! (Duel Masters 2)
OBJ sheet LZ 0x7033B4 (152 tiles): the same sheet layout as DM3's win oval 0x6C840C (80 tiles byte-identical, same
palette indices): on screen six pieces, 32x32 from sheet x 8 / 40 / 72 (rows 0-31) and 32x16 from (128,0) /
(160,0) / (128,16) below them, one 96x48 picture. DM2's picture is a starburst (DM3's is an oval, so DM3's hand-made
art is not used): the letters (dark 1-4 with a white F outline, x 10-84, rows 10-38) become each row's background
(white 6 / red stripes 7-9), then WIN! in Arial Black (mask in tools/banner_masks.json, 24 px, 78 % width) is drawn
the same way: dark fill 1 with a lighter top-left edge 3, white outline F."""
import sys, os
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
import textgfx
from textgfx import Sheet
from menu_gfx import store

SHEET = 0x7033B4
WPAL = [(255, 0, 255), (32, 32, 32), (72, 72, 72), (96, 96, 96), (160, 160, 160), (216, 216, 216), (248, 248, 248),
        (160, 40, 40), (192, 48, 48), (216, 56, 56), (232, 64, 64), (248, 80, 80), (248, 128, 128), (248, 176, 176)]   # for previews

class Oval:
    def __init__(self, s): self.s = s
    def loc(self, x, y):
        if not (0 <= x < 96 and 0 <= y < 48): return None
        if y < 32: return (8 + x, y)
        return ((128 + x, y - 32) if x < 32 else (160 + x - 32, y - 32) if x < 64 else (128 + x - 64, y - 16))
    def get(self, x, y):
        p = self.loc(x, y); return None if p is None else self.s.get(*p)
    def put(self, x, y, v):
        p = self.loc(x, y)
        if p: self.s.put(p[0], p[1], v)

def main():
    rom = bytearray(open(sys.argv[1], "rb").read())
    s = Sheet(rom, SHEET); ov = Oval(s)
    x0, y0, x1, y1 = 10, 10, 85, 39
    for y in range(y0, y1):
        row = [ov.get(x, y) for x in range(x0, x1) if ov.get(x, y) in (6, 7, 8, 9)]
        base = max(set(row), key=row.count)
        for x in range(x0, x1):
            if ov.get(x, y) in (1, 2, 3, 4, 15): ov.put(x, y, base)
    m = textgfx.banner_mask("WIN!", 24, 0.0, 0, xscale=0.78)
    h, w = len(m), len(m[0])
    tx = x0 + (x1 - x0 - w) // 2; ty = y0 + (y1 - y0 - h) // 2
    pts = {(tx + x, ty + y) for y in range(h) for x in range(w) if m[y][x]}
    for (px, py) in pts:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if (px + dx, py + dy) not in pts: ov.put(px + dx, py + dy, 15)
    for (px, py) in pts:
        ov.put(px, py, 3 if (px - 1, py) not in pts or (px, py - 1) not in pts else 1)
    print("win banner: %s" % store(rom, SHEET, bytes(s.data), s.clen))
    open(sys.argv[1], "wb").write(rom)

if __name__ == "__main__":
    main()
