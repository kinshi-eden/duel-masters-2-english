"""logo_gfx.py ROM [--png DIR]    title logo (Duel Masters 2)
The logo is BG1 of the title screen: 8bpp tiles LZ 0x73BDF8 (243 tiles, each used once), raw 30-wide map 0x7156A0,
256-colour palette 0x73B8C8 (colour 0 transparent). Two Japanese lines are small text on white brush strokes:
  デュエル・マスターズ above MASTERS (x 119-171, y 35-39; ズ's dakuten above it cleared): the glyph rows are filled with the stroke's white (the
          stroke stays, without text; filling from the nearest light pixel left the glyphs' tinted greys)
  きりふだ しょうぶ バージョン, the reading under 切札勝舞Ver. (x 160-231, y 86-93): the stroke is rebuilt from
          the plain underline to its left (colour profile of column 140), without text (the English title above
          already reads KIRIFUDA SHOBU)
切札勝舞 (x 113-187, y 64-86, yellow 54 with outline 63 and a dark 1 shadow on the light plate 62) becomes KIRIFUDA /
SHOBU in two lines of 8-px Arial Black (tools/banner_masks.json), slanted like the kanji, SHOBU set against Ver.:
fill 54, top row 56, bottom row 42, right edges 41, outline 63 and a 1-px shadow 1 to the lower right. Ver. stays.
A replacement picture analysis/title/logo_en.png (an edit of analysis/title/logo_jp.png, read by tools/logo_png.py), if
present, is used instead of all of the above: each pixel of the logo's tiles takes the picture's pixel in the nearest
palette colour. The map stays, so the picture can only change pixels inside the logo's own tiles (the step counts any
it draws on the shared blank tile 0)."""
import sys, os, struct
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from menu_gfx import store
import textgfx

SHEET, MAP, PAL, W = 0x73BDF8, 0x7156A0, 0x73B8C8, 30
KANA = (119, 35, 172, 40)         # glyph rows; the stroke's edges (rows 34, 40) stay
RUBY = (160, 86, 232, 94)
PROFILE_X = 140
KANJI = (113, 64, 188, 87)        # cleared to the plate colour PLATE (transparent pixels stay)
PLATE, OUTLINE, SHADOW = 62, 63, 1
TITLE = [("KIRIFUDA", 117, 68), ("SHOBU", 130, 77)]

class Logo:
    def __init__(self, rom):
        self.rom = rom; self.data, self.clen = lz77(rom, SHEET)[:2]; self.data = bytearray(self.data)
        pal = struct.unpack_from("<256H", rom, PAL)
        self.lum = [((c & 31) * 3 + (c >> 5 & 31) * 6 + (c >> 10 & 31)) / 10 for c in pal]
    def loc(self, x, y):
        e = struct.unpack_from("<H", self.rom, MAP + 2 * ((y // 8) * W + x // 8))[0]
        sx, sy = x % 8, y % 8
        if e & 0x400: sx = 7 - sx
        if e & 0x800: sy = 7 - sy
        return (e & 0x3FF) * 64 + sy * 8 + sx, e & 0x3FF
    def get(self, x, y): return self.data[self.loc(x, y)[0]]
    def put(self, x, y, v):
        a, t = self.loc(x, y)
        if t == 0: raise SystemExit("logo: (%d,%d) is on the shared blank tile" % (x, y))
        self.data[a] = v

PICTURE = os.path.join(T, "..", "analysis", "title", "logo_en.png")

def picture(rom, g):
    from logo_png import logo_indices, H
    img = logo_indices(PICTURE, struct.unpack_from("<256H", rom, PAL))
    lost = 0
    for y in range(H):
        for x in range(240):
            a, t = g.loc(x, y)
            if t: g.data[a] = img[y][x]
            elif img[y][x]: lost += 1
    print("title logo: picture %s%s" % (os.path.basename(PICTURE), ", %d px outside the logo's tiles dropped" % lost if lost else ""))

def redraw(g):
    x0, y0, x1, y1 = KANA
    from collections import Counter
    white = Counter(v for y in range(y0, y1) for x in range(x0, x1) for v in [g.get(x, y)] if v and g.lum[v] == 31).most_common(1)[0][0]
    for x in range(x0, x1):
        for y in range(y0, y1):
            if g.get(x, y): g.put(x, y, white)
    for x in range(160, 172):              # the dakuten of ズ sticks out above the stroke
        if g.get(x, 33): g.put(x, 33, 0)
    x0, y0, x1, y1 = RUBY
    prof = [g.get(PROFILE_X, y) for y in range(y0, y1)]
    for x in range(x0, x1):
        for y in range(y0, y1):
            if g.get(x, y): g.put(x, y, prof[y - y0])
    x0, y0, x1, y1 = KANJI
    for x in range(x0, x1):
        for y in range(y0, y1):
            if g.get(x, y): g.put(x, y, PLATE)
    for text, tx, ty in TITLE:
        m = textgfx.banner_mask(text, 8, 0.25, 0)
        h, w = len(m), len(m[0])
        if tx + w + 2 > x1: raise SystemExit("logo: %r reaches x %d" % (text, tx + w + 2))
        P = {(tx + x, ty + y) for y in range(h) for x in range(w) if m[y][x]}
        for (px, py) in P:
            for dx in (-1, 0, 1, 2):
                for dy in (-1, 0, 1, 2):
                    q = (px + dx, py + dy)
                    if q in P: continue
                    if dx <= 1 and dy <= 1: g.put(q[0], q[1], OUTLINE)
                    elif dx >= 1 and dy >= 1 and g.get(*q) != OUTLINE: g.put(q[0], q[1], SHADOW)
        for (px, py) in P:
            r = py - ty
            c = 56 if r == 0 else 42 if r == h - 1 else 54
            if r > 0 and (px + 1, py) not in P and (px + 1, py + 1) not in P: c = 41
            g.put(px, py, c)

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    rom = bytearray(open(args[0], "rb").read())
    g = Logo(rom)
    if os.path.exists(PICTURE): picture(rom, g)
    else: redraw(g)
    print("title logo: %s" % store(rom, SHEET, bytes(g.data), g.clen))
    if "--png" in sys.argv:
        from montage import write_rgb
        pal = struct.unpack_from("<256H", rom, PAL)
        rgb = [((c & 31) * 8, (c >> 5 & 31) * 8, (c >> 10 & 31) * 8) for c in pal]
        S = 4
        img = [[(255, 0, 255) if not g.get(x // S, y // S) else rgb[g.get(x // S, y // S)] for x in range(240 * S)] for y in range(100 * S)]
        write_rgb(os.path.join(sys.argv[sys.argv.index("--png") + 1], "logo.png"), 240 * S, 100 * S, img)
    open(args[0], "wb").write(rom)

if __name__ == "__main__":
    main()
