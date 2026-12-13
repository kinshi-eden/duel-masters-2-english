"""fontsheet.py ROM OUT.png KIND START COUNT  - render a font as a 16-wide sheet (scale 3), row labels in the console.
KIND: f8 (8x8 1bpp at 0x1273E8), f12 (12x12 4bpp at 0x1153E8), f16 (16x16 1bpp 4 tiles at 0x10FD88)"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "duel-masters-3-english", "tools"))   # the Duel Masters 3 repository next to this one
from png import write_png
rom = open(sys.argv[1], "rb").read(); out = sys.argv[2]; kind = sys.argv[3]
start = int(sys.argv[4], 16); count = int(sys.argv[5], 16)
def glyph(code):
    if kind == "f8":
        b = rom[0x1273E8 + code * 8:][:8]
        return 8, 8, [[255 if b[y] & (0x80 >> x) else 0 for x in range(8)] for y in range(8)]
    if kind == "f12":
        b = rom[0x1153E8 + code * 72:][:72]
        rows = []
        for y in range(12):
            r = b[y * 6:y * 6 + 6]; px = []
            for v in r: px += [v & 15, v >> 4]
            rows.append([min(255, p * 17) for p in px])
        return 12, 12, rows
    if kind == "f16":
        b = rom[0x10FD88 + code * 32:][:32]
        rows = [[0] * 16 for _ in range(16)]
        for t, (tx, ty) in enumerate(((0, 0), (8, 0), (0, 8), (8, 8))):
            for y in range(8):
                for x in range(8):
                    if b[t * 8 + y] & (0x80 >> x): rows[ty + y][tx + x] = 255
        return 16, 16, rows
gw, gh, _ = glyph(0); cw, ch = gw + 2, gh + 2; S = 3
nrows = (count + 15) // 16; W = 16 * cw * S; H = nrows * ch * S
px = bytearray([70]) * (W * H)
for i in range(count):
    _, _, g = glyph(start + i); cx, cy = (i % 16) * cw, (i // 16) * ch
    for y in range(gh):
        for x in range(gw):
            v = g[y][x]
            for a in range(S):
                o = ((cy + 1 + y) * S + a) * W + (cx + 1 + x) * S
                px[o:o + S] = bytes([v]) * S
write_png(out, W, H, bytes(px))
