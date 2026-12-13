"""controls_gfx.py ROM    Options > Controls: the button labels on the controller pictures (Duel Masters 2)
The two control types are sprite pictures from OBJ sheet LZ 0x100E2C (256 tiles, loaded at OBJ tile 720), 12 pieces
each (OAM dumps emu/k1/ct0.bin, ct1.bin; tools/oamview.py composes them in screen coordinates). The labels are white F
with outline 2 on transparent 0, next to yellow pointer lines (8 / 9), which stay:
  type A: R:せつめいひょうじ / START:ステップしんこう -> R: Show help / START: Next step
  type B: R:ステップしんこう / START:せつめいひょうじ -> R: Next step / START: Show help
English: the thin 5x7 capitals, white with outline 2."""
import sys, os
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
import textgfx
from textgfx import Sheet
from oamview import OAMView
from menu_gfx import store

SHEET = 0x100E2C
# (screen x, y, w, h, first sheet tile, hflip, vflip) in OAM order
TYPE_A = [(111, 56, 8, 16, 29, 1, 0), (17, 56, 8, 16, 29, 0, 0), (72, 92, 8, 8, 237, 0, 0), (80, 92, 16, 8, 57, 0, 0),
          (96, 84, 32, 16, 0, 0, 0), (40, 92, 32, 8, 25, 0, 0), (8, 84, 32, 16, 64, 0, 0), (24, 36, 8, 8, 236, 0, 0),
          (96, 76, 8, 8, 204, 0, 0), (96, 44, 8, 32, 76, 0, 0), (96, 28, 16, 16, 12, 0, 0), (32, 28, 64, 64, 4, 0, 0)]
TYPE_B = [(110, 56, 8, 16, 29, 1, 0), (18, 56, 8, 16, 29, 0, 0), (114, 92, 16, 16, 173, 0, 0), (82, 92, 32, 16, 89, 0, 0),
          (50, 92, 32, 16, 192, 0, 0), (18, 92, 32, 16, 128, 0, 0), (34, 76, 8, 8, 141, 0, 0), (66, 84, 32, 8, 185, 0, 0),
          (34, 84, 32, 8, 153, 0, 0), (106, 20, 16, 32, 14, 0, 0), (34, 20, 8, 16, 16, 0, 0), (42, 20, 64, 64, 17, 0, 0)]
LABELS = [(TYPE_A, (33, 28, 114, 37), "R: Show help"), (TYPE_A, (12, 88, 122, 98), "START: Next step"),
          (TYPE_B, (35, 20, 120, 31), "R: Next step"), (TYPE_B, (16, 96, 124, 105), "START: Show help")]

def main():
    rom = bytearray(open(sys.argv[1], "rb").read())
    s = Sheet(rom, SHEET)
    for pieces, (x0, y0, x1, y1), text in LABELS:
        v = OAMView(s, pieces)
        for y in range(y0, y1):
            for x in range(x0, x1):
                if v.get(x, y) in (2, 15): v.put(x, y, 0)
        m = textgfx.small_mask(text, "thin")
        if len(m) < 7: m = [[0] * len(m[0])] * (7 - len(m)) + m
        if len(m[0]) > x1 - x0 - 2: raise SystemExit("controls: %r is %d px" % (text, len(m[0])))
        tx, ty = x0 + 1, y0 + 1
        P = {(tx + x, ty + y) for y in range(len(m)) for x in range(len(m[0])) if m[y][x]}
        for (px, py) in P:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    q = (px + dx, py + dy)
                    if q not in P and v.get(*q) in (0, None) and v.loc(*q) is not None: v.put(q[0], q[1], 2)
        for (px, py) in P: v.put(px, py, 15)
    print("controls pictures: 4 labels, %s" % store(rom, SHEET, bytes(s.data), s.clen))
    open(sys.argv[1], "wb").write(rom)

if __name__ == "__main__":
    main()
