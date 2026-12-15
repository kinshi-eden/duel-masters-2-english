"""titlemenu_gfx.py ROM [--png DIR]    title menu words (Duel Masters 2)
The title menu shows one choice at a time: はじめから / つづきから / GCリンク, each a sprite frame of five 16x16 letter
sprites (sheet LZ 0x73E874 at OBJ tile 0, 2D mapping, palette 0 orange, palette 1 green = highlighted). The object's
frame table 0x10F324 (pointers): frames 0-11 PUSH START (English letters, kept), 12-20 つづきから, 21-29 はじめから,
30-38 GCリンク (per word: frame 0 highlighted, 8 frames of a wave, y per letter -8..-10). A frame is a count byte and
7-byte sprite records (attr0, attr1, attr2 halfwords + 0xFF), positions relative to the object.
English: NEW GAME / CONTINUE / GC LINK, each drawn whole (letters in the style of the sheet's own P U S H T A R G C:
4-px strokes, light rim 5-7 and red-to-yellow core 1-4 by row, outline E, shadow F to the lower right) into new tile
rows 4-7 of the sheet (OBJ VRAM there is empty on the title screen), shown as 32x16 sprites. New frames are written
to free space and the 27 pointers repointed; the wave keeps its timing: each 32-px piece takes the y of the Japanese
letter nearest to its centre in the same frame."""
import sys, os, struct
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from menu_gfx import store
from gfxcore import find_free

SHEET, FRAMES = 0x73E874, 0x10F324
WORDS = [(12, "CONTINUA", 144), (21, "INIZIA", 128), (30, "GC LINK", 192)]   # first frame, word, first tile (2D)
RIM = {1: 5, 2: 6, 3: 6, 4: 7, 5: 7, 6: 7, 7: 7, 8: 6, 9: 6, 10: 6, 11: 5, 12: 5, 13: 5}
CORE = {2: 2, 3: 3, 4: 4, 5: 4, 6: 4, 7: 4, 8: 3, 9: 3, 10: 2, 11: 2, 12: 1}
OUTLINE, SHADOW = 14, 15
NEW = {
 'Z': ["##########"] * 3 + [".....####.", "....####..", "....####..", "...####...", "..####....", "..####....", ".####....."] + ["##########"] * 3,   # 13 rows (sheet rows 1-13), like the sheet's own letters
 'N': ["####...####", "#####..####", "######.####", "###########", "###########", "###########", "###########",
       "###########", "####.######", "####..#####", "####...####", "####...####", "####...####"],
 'E': ["##########", "##########", "##########", "####......", "####......", "#########.", "#########.",
       "#########.", "####......", "####......", "##########", "##########", "##########"],
 'W': ["####.....####", "####.....####", "####.....####", "####..#..####", "####.###.####", "####.###.####",
       "#############", "#############", "#############", "#############", "######.######", ".####...####.", ".###.....###."],
 'M': ["####.....####", "#####...#####", "######.######", "#############", "#############", "#############",
       "####.###.####", "####..#..####", "####.....####", "####.....####", "####.....####", "####.....####", "####.....####"],
 'O': ["...######...", ".##########.", "############", "#####..#####", "####....####", "####....####", "####....####",
       "####....####", "####....####", "#####..#####", "############", ".##########.", "...######..."],
 'I': ["####"] * 13,
 'L': ["####......"] * 10 + ["##########"] * 3,
 'K': ["####...####", "####..####.", "####.####..", "########...", "#######....", "######.....", "#######....",
       "########...", "####.####..", "####..####.", "####...####", "####...####", "####...####"],
}
SHEET_LETTERS = {"P": 0x00, "U": 0x02, "S": 0x04, "H": 0x06, "T": 0x08, "A": 0x0A, "R": 0x0C, "G": 0x1E, "C": 0x40}

def tile_px(d, t, x, y):
    t += x // 8 + 32 * (y // 8)
    return (d[t * 32 + (y % 8) * 4 + (x % 8) // 2] >> (4 * (x & 1))) & 15

def letter_mask(d, c):
    t = SHEET_LETTERS[c]
    rows = [[tile_px(d, t, x, y) not in (0, OUTLINE, SHADOW) for x in range(16)] for y in range(1, 14)]
    w = max(x for r in rows for x in range(16) if r[x]) + 1; x0 = min(x for r in rows for x in range(16) if r[x])
    return [r[x0:w] for r in rows]

def word_image(d, word):
    pts = set(); x = 1
    for c in word:
        if c == ' ': x += 4; continue
        m = [[ch == '#' for ch in r] for r in NEW[c]] if c in NEW else letter_mask(d, c)
        for yy, r in enumerate(m):
            for xx, v in enumerate(r):
                if v: pts.add((x + xx, 1 + yy))
        x += len(m[0]) + 2
    w = max(p[0] for p in pts) + 3
    img = [[0] * w for _ in range(16)]
    out = set()
    for (px, py) in pts:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                q = (px + dx, py + dy)
                if q not in pts: out.add(q)
    for (px, py) in out:
        q = (px + 1, py + 1)
        if q not in pts and q not in out and 0 <= q[1] < 16: img[q[1]][q[0]] = SHADOW
    for (px, py) in out: img[py][px] = OUTLINE
    for (px, py) in pts:
        edge = any((px + dx, py + dy) not in pts for dx in (-1, 0, 1) for dy in (-1, 0, 1))
        img[py][px] = RIM[py] if edge or py not in CORE else CORE[py]
    return img

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    rom = bytearray(open(args[0], "rb").read())
    d, clen = lz77(rom, SHEET)[:2]
    data = bytearray(d) + bytes(256 * 32 - len(d))          # rows 4-7 (tiles 128-255)
    frames = bytearray(); ptrs = []
    for f0, word, t0 in WORDS:
        img = word_image(d, word); w = len(img[0]); n = (w + 31) // 32
        for i in range(n):
            for y in range(16):
                for x in range(32):
                    X = 32 * i + x; v = img[y][X] if X < w else 0
                    t = t0 + 4 * i + x // 8 + 32 * (y // 8)
                    a = t * 32 + (y % 8) * 4 + (x % 8) // 2
                    data[a] = (data[a] & (0xF0 if x & 1 == 0 else 0x0F)) | (v << (4 * (x & 1)))
        left = -(w // 2)
        for f in range(9):
            old = struct.unpack_from("<I", rom, FRAMES + 4 * (f0 + f))[0] - 0x08000000
            cnt = rom[old]; recs = [struct.unpack_from("<3H", rom, old + 1 + 7 * k) for k in range(cnt)]
            pal = recs[0][2] & 0xF000
            ptrs.append(len(frames)); frames.append(n)
            for i in range(n):
                cx = left + 32 * i + 16
                near = min(recs, key=lambda r: abs(((r[1] & 0x1FF) ^ 0x100) - 0x100 + 8 - cx))
                y = near[0] & 0xFF
                frames += struct.pack("<3HB", 0x4000 | y, 0x8000 | ((left + 32 * i) & 0x1FF), pal | (t0 + 4 * i), 0xFF)
        if "--png" in sys.argv:
            from montage import write_rgb
            from gfxinspect import PAL
            write_rgb(os.path.join(sys.argv[sys.argv.index("--png") + 1], "menu_%s.png" % word.replace(" ", "_")), w * 4, 64,
                      [[PAL[img[y // 4][x // 4]] for x in range(w * 4)] for y in range(64)])
    p = find_free(rom, len(frames) + 4) ; p = (p + 3) & ~3
    rom[p:p + len(frames)] = frames
    k = 0
    for f0, word, _ in WORDS:
        for f in range(9):
            struct.pack_into("<I", rom, FRAMES + 4 * (f0 + f), 0x08000000 + p + ptrs[k]); k += 1
    print("title menu: NEW GAME / CONTINUE / GC LINK, sheet 104 -> 256 tiles, %s; frames at 0x%X" % (store(rom, SHEET, bytes(data), clen), p))
    open(args[0], "wb").write(rom)

if __name__ == "__main__":
    main()
