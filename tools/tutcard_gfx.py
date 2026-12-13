"""tutcard_gfx.py ROM    the card pictures of the rules lesson (Duel Masters 2)
Rules lesson > reading cards: Bolshack Dragon (BG1) and Solar Ray (BG2), 8bpp BG pictures from one LZ sheet
0x6EE3FC (438 tiles of 64 bytes), raw 30-wide maps 0x6F2B00 / 0x6F3460, palette 0x6EE27C. The Japanese name is dark
text in the light name bar (map rows 12-22 of the picture, the screen scrolls it up by 8): every pixel there clearly
darker than its row's bar colour (the most common light colour of the row inside the bar) gets that colour, then the
English name is drawn in the thin 5x7 capitals (the bar holds 6-px kana) in the darkest colour of the Japanese text, centred on the bar.
The "cards have 2 states" lesson also shows Bolshack Dragon tapped (map 0x6F2FB0, BG2 there): a rotated drawing with the
name in a vertical bar on its right edge (screen x 212-219, y 52-107, the card's top to the right). It is handled in
bar coordinates (u along the bar = screen y, v across it = 219 - screen x), so the name reads top to bottom with the
letters' tops to the right. The bar is 56 px long: the tiny capitals with a 2-column word space fit exactly."""
import sys, os, struct
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from menu_gfx import store
import textgfx

SHEET, PAL = 0x6EE3FC, 0x6EE27C
# (map, rect, name, top row of the text, font, rotation: None or (screen x of v = 0, screen y of u = 0))
CARDS = [(0x6F2B00, (40, 13, 99, 23), "Bolshack Dragon", 13, "thin", None),
         (0x6F3460, (152, 13, 209, 20), "Solar Ray", 13, "thin", None),
         (0x6F2FB0, (0, 0, 56, 8), "Bolshack Dragon", 1, "tiny", (219, 52))]

def main():
    rom = bytearray(open(sys.argv[1], "rb").read())
    data, clen = lz77(rom, SHEET)[:2]; data = bytearray(data)
    pal = struct.unpack_from("<256H", rom, PAL)
    lum = lambda i: ((pal[i] & 31) * 3 + ((pal[i] >> 5) & 31) * 6 + ((pal[i] >> 10) & 31)) / 10
    for m, (x0, y0, x1, y1), name, ty, font, rot in CARDS:
        def loc(x, y):
            if rot: x, y = rot[0] - y, rot[1] + x
            e = struct.unpack_from("<H", rom, m + 2 * ((y // 8) * 30 + x // 8))[0]; t = e & 0x3FF
            sx, sy = x % 8, y % 8
            if e & 0x400: sx = 7 - sx
            if e & 0x800: sy = 7 - sy
            return t * 64 + sy * 8 + sx
        ink = min((data[loc(x, y)] for y in range(y0, y1) for x in range(x0, x1)), key=lum)
        for y in range(y0, y1):
            row = [data[loc(x, y)] for x in range(x0, x1)]
            light = [c for c in row if lum(c) >= max(lum(c2) for c2 in row) - 4]
            base = max(set(light), key=light.count)
            for x in range(x0, x1):
                if lum(data[loc(x, y)]) < lum(base) - 3: data[loc(x, y)] = base
        mm = textgfx.small_mask(name, font)
        if font == "tiny":                       # word spaces 2 columns (blank runs of 3 or more)
            keep, run = [], 0
            for x in range(len(mm[0])):
                blank = not any(r[x] for r in mm); run = run + 1 if blank else 0
                if run <= 2: keep.append(x)
            mm = [[r[x] for x in keep] for r in mm]
        if len(mm) < 7: mm = [[0] * len(mm[0])] * (7 - len(mm)) + mm
        room = x1 - x0 - (0 if rot else 4)            # the tapped card's bar: the name fills it
        if len(mm[0]) > room: mm = textgfx.resample(mm, room, len(mm))
        h, w = len(mm), len(mm[0])
        tx = x0 + (x1 - x0 - w) // 2
        for y in range(h):
            for x in range(w):
                if mm[y][x]: data[loc(tx + x, ty + y)] = ink
        if rot:                                   # the tail of ン past the bar's end (u 56-59, where the bar fades):
            from collections import Counter       # each dark pixel takes the commonest of its lighter neighbours
            for u in range(x1, x1 + 4):
                for v in range(y0, y1):
                    if lum(data[loc(u, v)]) >= 9: continue
                    nb = [data[loc(u + du, v + dv)] for du in (-1, 0, 1) for dv in (-1, 0, 1) if (du or dv)
                          and x1 <= u + du < x1 + 6 and y0 <= v + dv < y1]
                    nb = [c for c in nb if lum(c) >= 9]
                    if nb: data[loc(u, v)] = Counter(nb).most_common(1)[0][0]
    print("lesson cards: %s" % store(rom, SHEET, bytes(data), clen))
    open(sys.argv[1], "wb").write(rom)

if __name__ == "__main__":
    main()
