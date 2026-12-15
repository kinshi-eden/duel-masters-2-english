"""build_font.py ROM OUTDIR   (Duel Masters 2 version of the Duel Masters 3 tool)
Builds the English variable-width font for codes 0x20-0x7F as 12x16 4bpp cells (96 bytes per glyph, 6 bytes per
row, low nibble = left pixel; the VWF draws all 16 rows of the text line). Pixels: 0 = transparent, F = ink.
DM2's 12x12 font (0x1153E8, 72 bytes per glyph, background 2, ink 15, no outline) is drawn into rows 4-15 of a
16-row cell; the English capitals are its own ink strokes moved up one row (cell rows 4-13, baseline 13), so the
lowercase descenders fit in rows 14-15. Lowercase and a few symbols are drawn below. Ink starts at column 0, advance = ink width +
2 (DM2's capitals are up to 2 px wider than DM3's; merge.py places choice options with these widths). Outputs en_font.bin (128 * 96 bytes), en_widths.bin (128 bytes, advance in px)
and en_widths.json, plus a preview PNG."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from png import write_png

FONT_A = 0x1153E8   # DM2 12x12 font
SPACE_W = 4
GAP = 2          # advance = ink width + GAP (1 px outline each side)

# rows 4..15 of the 16-row cell ('#' = ink). Baseline is row 13, x-height starts at row 7.
B = "....."
LOWER = {
 'a': [B,B,B,".###.","....#",".####","#...#","#...#","#..##",".##.#",B,B],
 'b': ["#....","#....","#....","####.","#...#","#...#","#...#","#...#","#...#","####.",B,B],
 'c': [B,B,B,".###.","#...#","#....","#....","#....","#...#",".###.",B,B],
 'd': ["....#","....#","....#",".####","#...#","#...#","#...#","#...#","#...#",".####",B,B],
 'e': [B,B,B,".###.","#...#","#...#","#####","#....","#...#",".###.",B,B],
 'f': ["..##",".#..",".#..","####",".#..",".#..",".#..",".#..",".#..",".#..","....","...."],
 'g': [B,B,B,".####","#...#","#...#","#...#","#...#",".####","....#","#...#",".###."],
 'h': ["#....","#....","#....","####.","#...#","#...#","#...#","#...#","#...#","#...#",B,B],
 'i': [".","#",".","#","#","#","#","#","#","#",".","."],
 'j': ["...","..#","...","..#","..#","..#","..#","..#","..#","..#","..#","##."],
 'k': ["#...","#...","#...","#..#","#.#.","##..","##..","#.#.","#..#","#..#","....","...."],
 'l': ["#.","#.","#.","#.","#.","#.","#.","#.","#.",".#","..",".."],
 'm': [".......",".......",".......","###.##.","#..#..#","#..#..#","#..#..#","#..#..#","#..#..#","#..#..#",".......","......."],
 'n': [B,B,B,"####.","#...#","#...#","#...#","#...#","#...#","#...#",B,B],
 'o': [B,B,B,".###.","#...#","#...#","#...#","#...#","#...#",".###.",B,B],
 'p': [B,B,B,"####.","#...#","#...#","#...#","#...#","####.","#....","#....","#...."],
 'q': [B,B,B,".####","#...#","#...#","#...#","#...#",".####","....#","....#","....#"],
 'r': ["....","....","....","#.##","##..","#...","#...","#...","#...","#...","....","...."],
 's': [B,B,B,".####","#....","#....",".###.","....#","....#","####.",B,B],
 't': ["....",".#..",".#..","####",".#..",".#..",".#..",".#..",".#..","..##","....","...."],
 'u': [B,B,B,"#...#","#...#","#...#","#...#","#...#","#...#",".####",B,B],
 'v': [B,B,B,"#...#","#...#","#...#","#...#",".#.#.",".#.#.","..#..",B,B],
 'w': [".......",".......",".......","#..#..#","#..#..#","#..#..#","#..#..#","#..#..#","#.#.#.#",".#...#.",".......","......."],
 'x': [B,B,B,"#...#",".#.#.",".#.#.","..#..",".#.#.",".#.#.","#...#",B,B],
 'y': [B,B,B,"#...#","#...#","#...#","#...#","#...#",".####","....#","#...#",".###."],
 'z': [B,B,B,"#####","....#","...#.","..#..",".#...","#....","#####",B,B],
 ',': ["..","..","..","..","..","..","..","..","##","##",".#","#."],
 '.': ["..","..","..","..","..","..","..","..","##","##","..",".."],
 '-': ["....","....","....","....","....","....","####","....","....","....","....","...."],
 "'": ["#","#","#",".",".",".",".",".",".",".",".","."],
 '"': ["#.#","#.#","#.#","...","...","...","...","...","...","...","...","..."],
 ':': [".",".",".",".","#",".",".",".",".","#",".","."],
 ';': ["..","..","..","..",".#","..","..","..",".#",".#","#.",".."],
}
# Italian: a-grave e-grave e-acute i-grave o-grave u-grave E-grave sit in the codes of [ \\ ] ^ { | }
def _acc(ch, acute=False):
    r = list(LOWER[ch]); w = len(r[-1]); r[0] = "....."; r[1] = "....."; r[2] = "....."
    r[0], r[1] = ("...#.", "..#..") if acute else (".#...", "..#..")
    return r
LOWER['['] = _acc('a'); LOWER['\\'] = _acc('e'); LOWER[']'] = _acc('e', True); LOWER['{'] = _acc('o'); LOWER['|'] = _acc('u')
LOWER['^'] = ["#.", ".#", "..", ".#", ".#", ".#", ".#", ".#", ".#", ".#", "..", ".."]
# codes taken from the game's font (ink pixels only)
FROM_GAME = [0x21, 0x25, 0x26, 0x28, 0x29, 0x2A, 0x2B, 0x2F] + list(range(0x30, 0x3A)) + [0x3D, 0x3F] + list(range(0x41, 0x5B))

def game_ink(rom, code):
    g = rom[FONT_A + code * 72:FONT_A + code * 72 + 72]
    ink = [[0] * 12 for _ in range(16)]
    for y in range(12):                     # glyph row y -> cell row y + 3
        for x in range(12):
            if ((g[y * 6 + x // 2] >> (4 if x & 1 else 0)) & 15) == 15: ink[y + 3][x] = 1
    return ink

def from_rows(rows):
    w = max(len(r) for r in rows)
    ink = [[0] * 12 for _ in range(16)]
    for i, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch == '#': ink[4 + i][x] = 1
    return ink, w

def crop(ink):
    cols = [x for x in range(12) if any(ink[y][x] for y in range(16))]
    if not cols: return ink, 0
    a, b = cols[0], cols[-1]
    return [[ink[y][x] if a <= x <= b else 0 for x in range(a, a + 12)] for y in range(16)], b - a + 1

def cell(ink, w):
    """ink starts at column 0 (no outline in DM2's font); returns 16x12 nibble grid"""
    px = [[0] * 12 for _ in range(16)]
    for y in range(16):
        for x in range(w):
            if ink[y][x]: px[y][x] = 15
    return px

def main():
    rom = open(sys.argv[1], 'rb').read(); out = sys.argv[2]
    font = bytearray(128 * 96); widths = [0] * 128; grids = {}
    for code in range(0x20, 0x80):   # 0x7F = U-umlaut (Uberdragon cards)
        ch = chr(code)
        if code == 0x20:
            widths[code] = SPACE_W; continue
        if ch in LOWER:
            ink, w = from_rows(LOWER[ch])
            ink, w = crop(ink)
        elif code in FROM_GAME:
            ink, w = crop(game_ink(rom, code))
        elif code == 0x7D:                       # E-grave: the game's E plus an accent
            ink, w = crop(game_ink(rom, 0x45))
            ink[0][1] = 1; ink[1][2] = 1
        elif code == 0x7F:                       # U-umlaut: the game's U plus two dots on row 1
            ink, w = crop(game_ink(rom, 0x55))
            cols = [x for x in range(w) if any(ink[y][x] for y in range(16))]
            ink[1][cols[1]] = 1; ink[1][cols[-2]] = 1
        else:
            continue
        assert w <= 12, (ch, w)          # the VWF draws at most 12 columns of a cell
        px = cell(ink, w); grids[code] = px
        widths[code] = w + GAP
        for y in range(16):
            for x in range(0, 12, 2):
                font[code * 96 + y * 6 + x // 2] = px[y][x] | (px[y][x + 1] << 4)
    open(os.path.join(out, "en_font.bin"), "wb").write(font)
    open(os.path.join(out, "en_widths.bin"), "wb").write(bytes(widths))
    json.dump({"%02X" % c: w for c, w in enumerate(widths) if w}, open(os.path.join(out, "en_widths.json"), "w"), indent=0)
    # preview: sample sentence on the striped box background
    text = "The quick brown fox jumps over the lazy dog. ABCDEFGHIJKLM NOPQRSTUVWXYZ 0123456789 \"Hi!\" (x+y=z) 50% & me, too? I'll go: yes-no"
    lines = ["The quick brown fox jumps over", "the lazy dog. Hey, what's up?", "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "0123456789 \"Hi!\" (x+y=z) 50%&/?"]
    W, S = 240, 3
    H = 16 * len(lines)
    pal = {0: None, 2: (40, 70, 200), 13: (30, 50, 170), 8: (10, 10, 40), 15: (255, 255, 255)}
    img = bytearray(W * S * H * S)
    for li, line in enumerate(lines):
        x = 4
        canvas = [[None] * W for _ in range(16)]
        for c in line:
            code = ord(c)
            if code in grids:
                for y in range(16):
                    for xx in range(12):
                        v = grids[code][y][xx]
                        if v and x + xx < W: canvas[y][x + xx] = v
            x += widths[code]
        for y in range(16):
            for xx in range(W):
                v = canvas[y][xx]
                gray = 255 if v == 15 else 60
                for sy in range(S):
                    row = (li * 16 + y) * S + sy
                    for sx in range(S): img[row * W * S + xx * S + sx] = gray
        print("line %d width %d px: %s" % (li, x - 4, line))
    write_png(os.path.join(out, "en_font_preview.png"), W * S, H * S, bytes(img))

if __name__ == "__main__":
    main()
