"""lessondetail_gfx.py ROM    the card-detail screen of the How to Play lesson (Duel Masters 2)
Rules lesson > reading cards, "press L to see the card's information": a fixed picture of the detail screen for
Bolshack Dragon, BG1 4bpp: tiles LZ 0x6F3E00 (359), raw 30x20 map 0x6F5068 (pointer at 0x7166DC; right after
the compressed tiles; an identical copy at 0x6F3950 is written too), entries palette 0 / 1, shown as banks 8 / 9. All its text was Japanese. Redrawn like the real detail
screen (panel_gfx.py, the text engine):
  name        ボルシャック・ドラゴン -> Bolshack Dragon (en_font, white, y 0)
  labels      パワー / コスト / タイプ -> Power / Cost / Type (panel_gfx's thin outlined labels, same places); No. stays
  type        アーマード・ドラゴン -> Armored Dragon (en_font, centred in the field)
  rarity      V・レア -> VR (panel_gfx's 8x8 capitals after the icon and a blank cell)
  set         第1弾 -> DM-01 (capitals, then the digits 0 / 1 taken from the picture's own 8/110)
  text        the first three lines of the card text 13C2BC:076 (icon, bullet kept; en_font from x 20)
The tile set is rebuilt from the finished picture within the original 359 tiles (the message box uses the
tiles after them)."""
import sys, os, struct, json
T = os.path.dirname(os.path.abspath(__file__)); B = os.path.dirname(T); sys.path.insert(0, T)
from lzscan import lz77
from menu_gfx import store, live_addr
from panel_gfx import BIG, LABELS, text_width_thin
from build_font_vwf8 import F as THIN

TILES, MAP, MAP2, MW, MH = 0x6F3E00, 0x6F5068, 0x6F3950, 30, 20     # MAP2: an identical copy
FONT = open(os.path.join(B, "build", "en_font.bin"), "rb").read()
WID = {int(k, 16): v for k, v in json.load(open(os.path.join(B, "build", "en_widths.json"))).items()}
VWF8 = open(os.path.join(B, "build", "en_vwf8.bin"), "rb").read()
W8 = {int(k, 16): v for k, v in json.load(open(os.path.join(B, "build", "en_widths8.json"))).items()}
NAME = "Bolshack Dragon"; TYPE = "Armored Dragon"
TEXT = ["Double breaker", "While attacking, this creature", "gets +1000 power for each fire"]

def main():
    rom = bytearray(open(sys.argv[1], "rb").read())
    a = live_addr(rom, TILES)
    ts, clen = lz77(bytes(rom), a)[:2]; ts = bytearray(ts); nt = len(ts) // 32
    m = [struct.unpack_from("<H", rom, MAP + 2 * i)[0] for i in range(MW * MH)]
    gp = lambda t, x, y: (ts[t * 32 + y * 4 + x // 2] >> (4 * (x & 1))) & 15
    img = [[0] * (MW * 8) for _ in range(MH * 8)]
    for cy in range(MH):
        for cx in range(MW):
            e = m[cy * MW + cx]; t = e & 0x3FF; hf, vf = e >> 10 & 1, e >> 11 & 1
            for y in range(8):
                for x in range(8): img[cy * 8 + y][cx * 8 + x] = gp(t, 7 - x if hf else x, 7 - y if vf else y)
    orig = [r[:] for r in img]

    def en(text, x, y, ink=15):                   # en_font cells (12x16, value 15 = ink) at cell top y
        for ch in text:
            g = FONT[ord(ch) * 96:ord(ch) * 96 + 96]
            for yy in range(16):
                for xx in range(12):
                    if (g[yy * 6 + xx // 2] >> (4 * (xx & 1))) & 15 == 15 and 0 <= x + xx < 240: img[y + yy][x + xx] = ink
            x += WID.get(ord(ch), 12)
    def en_w(text): return sum(WID.get(ord(c), 12) for c in text) - 2
    def en_rows():
        rows = [yy for ch in "Adgy" for yy in range(16) for xx in range(12)
                if (FONT[ord(ch) * 96 + yy * 6 + xx // 2] >> (4 * (xx & 1))) & 15 == 15]
        return min(rows), max(rows)
    cap0, _ = en_rows()

    # name: white on transparent, rows 1-15
    for y in range(0, 18):
        for x in range(240):
            if img[y][x] == 15: img[y][x] = 0
    en(NAME, 0, 0)
    # labels (panel_gfx.process, the same rectangles and colours)
    for (x0, y0, x1, y1, word) in LABELS:
        fs = [(x, y) for y in range(y0, y1) for x in range(x0, x1) if img[y][x] == 15]
        bx0 = min(x for x, y in fs) - 1; bx1 = max(x for x, y in fs) + 1
        by0 = min(y for x, y in fs) - 1; by1 = max(y for x, y in fs) + 1
        TEXTC = (15, 13, 11, 10, 9)
        for y in range(by0 - 2, by1 + 2):
            row = [orig[y][x] for x in range(bx0 - 1, bx1 + 1) if orig[y][x] not in TEXTC + (0,)]
            bgc = max(set(row), key=row.count) if row else 5
            for x in range(bx0 - 1, bx1 + 1):
                if orig[y][x] != 0: img[y][x] = bgc
        w = text_width_thin(word); ty = (by0 + by1) // 2 - 3
        ink = set(); x = bx1 - w
        for c in word:
            g = THIN[c]
            for yy, row in enumerate(g):
                for xx, cc in enumerate(row):
                    if cc == '#': ink.add((x + xx, ty + yy))
            x += max(len(r) for r in g) + 1
        for (px, py) in ink:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if (px + dx, py + dy) not in ink: img[py + dy][px + dx] = 11
        for (px, py) in ink: img[py][px] = 15
    # fields (their interiors are transparent; the Japanese is white, 1-px strokes): type rows 59-68 (8x8 text at
    # 60-67), rarity rows 75-84 (77-83, V・レア from x 192), set rows 91-100 (第1弾 x 128-151 / 8/110 x 185-222, 92-99)
    def clear(x0, y0, x1, y1):                    # white, and 14 (第 has a few grey-white pixels)
        for y in range(y0, y1):
            for x in range(x0, x1):
                if img[y][x] in (14, 15): img[y][x] = 0
    def big(ch, x0, y0):
        for y, row in enumerate(BIG[ch]):
            for x, c in enumerate(row):
                if c == 'f': img[y0 + y][x0 + x] = 15
    clear(118, 59, 228, 69)                       # type: the thin 5x7 font of the 8x8 mode (en_vwf8), centred
    inner = [x for x in range(112, 232) if img[64][x] == 0]
    fx0, fx1 = min(inner), max(inner) + 1
    w = sum(W8[ord(c)] for c in TYPE) - 1; x = fx0 + (fx1 - fx0 - w) // 2
    for c in TYPE:
        for y in range(8):
            bits = VWF8[ord(c) * 8 + y]
            for xx in range(8):
                if bits & (0x80 >> xx): img[59 + y][x + xx] = 15
        x += W8[ord(c)]
    clear(186, 75, 228, 85)                       # rarity: VR in panel_gfx's capitals (the icon x 176-184 stays)
    big("V", 191, 77); big("R", 199, 77)
    clear(118, 91, 160, 101)                      # set: DM-01, the digits 0 / 1 from the picture's 8/110
    for k, ch in enumerate("DM-"): big(ch, 127 + 8 * k, 93)
    for k, src in ((3, 216), (4, 208)):           # cells of 8/110: 1 at x 208, 0 at x 216
        for y in range(92, 100):
            for x in range(8): img[y][128 + 8 * k + x] = orig[y][src + x]
    # card text: rows 112 / 128 / 144 (the Japanese 12x12 glyphs fill rows 4-15 of 16-row cells from y 108)
    for k, line in enumerate(TEXT):
        y0 = 108 + 16 * k
        for y in range(y0 + 4, min(y0 + 20, 160)):
            for x in range(20, 240):
                if img[y][x] == 15: img[y][x] = 2
        en(line, 20 + (WID[32] if k == 0 else 0), y0)

    # back to tiles: the whole set is rebuilt from the picture (duplicates and flipped copies shared), within the
    # original 359 tiles: the message box below the picture puts its own text tiles right after them
    def pack(cell):
        out = bytearray(32)
        for i, v in enumerate(cell): out[i // 2] |= v << (4 * (i & 1))
        return bytes(out)
    tiles = {bytes(32): 0}; order = [bytes(32)]
    for cy in range(MH):
        for cx in range(MW):
            g = [[img[cy * 8 + y][cx * 8 + x] for x in range(8)] for y in range(8)]
            e = m[cy * MW + cx]; hit = None
            for hf in (0, 1):
                for vf in (0, 1):
                    rows = g[::-1] if vf else g
                    v = pack([r[7 - x] if hf else r[x] for r in rows for x in range(8)])
                    if v in tiles and hit is None: hit = (tiles[v], hf, vf)
            if hit is None:
                v = pack([g[y][x] for y in range(8) for x in range(8)]); tiles[v] = len(order); order.append(v); hit = (tiles[v], 0, 0)
            t, hf, vf = hit
            m[cy * MW + cx] = (e & 0xF000) | (vf << 11) | (hf << 10) | t
    if len(order) > nt: raise SystemExit("lesson detail: %d tiles, more than the original %d" % (len(order), nt))
    ts = b"".join(order) + bytes(32 * (nt - len(order)))
    for mp in (MAP, MAP2):
        for i, e in enumerate(m): struct.pack_into("<H", rom, mp + 2 * i, e)
    print("lesson detail screen: %d of %d tiles, %s" % (len(order), nt, store(rom, a, ts, clen)))
    open(sys.argv[1], "wb").write(rom)

if __name__ == "__main__":
    main()
