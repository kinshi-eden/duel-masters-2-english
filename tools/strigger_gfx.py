"""strigger_gfx.py ROM    duel effect banners: shield trigger, W / T / crew breaker (Duel Masters 2)
When a broken shield is a shield trigger, a sprite banner shows Sトリガー / 発動 (S-Trigger / activate). Its sheet is
LZ 0x8D294 (256 tiles) and an identical copy LZ 0x70D914 (248 tiles; the lesson and the duel each load one). The final
frame's sprite pieces (OAM dump emu/tut/st40b.bin, How to Play > Attack and Block) cover every tile with lettering:
Sトリガー at screen x 42-213, y 24-66; 発 and 動 as two 64x64 squares at x 50-113 / 130-193, y 72-135, with a 16-px
gap between them that no piece covers. English in the banner's own style (draw_chrome as in Duel Masters 3: outline
rings 14 / 15, edge 2, gradient 4 -> 11 top to bottom, drop shadow 13): SHIELD TRIGGER on top, GO / ! in the squares
(one word per square, as the gap cuts any word spanning both).
With the user's drawing (analysis/strigger/strigger_en.png, made by strigger_fit.py from strigger_user.webp) the
shield trigger banner is the picture instead, in a new piece layout (LAYOUT, relayout: two rows of five 32x32
pieces); the breaker banners stay drawn."""
import sys, os, struct
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
import textgfx
from textgfx import Sheet
from oamview import OAMView
from menu_gfx import store, live_addr

SHEETS = [0x8D294, 0x70D914]
PIECES = [(162, 104, 32, 32, 148, 0, 0), (130, 104, 32, 32, 144, 0, 0), (162, 72, 32, 32, 132, 0, 0),
          (130, 72, 32, 32, 128, 0, 0), (82, 104, 32, 32, 140, 0, 0), (50, 104, 32, 32, 136, 0, 0),
          (82, 72, 32, 32, 26, 0, 0), (50, 72, 32, 32, 22, 0, 0), (181, 44, 32, 8, 50, 0, 0), (177, 34, 8, 8, 115, 0, 0),
          (153, 26, 32, 8, 18, 0, 0), (169, 34, 8, 32, 17, 0, 0), (137, 34, 32, 32, 13, 0, 0), (116, 56, 16, 8, 116, 0, 0),
          (108, 24, 32, 32, 9, 0, 0), (81, 58, 8, 8, 114, 0, 0), (73, 26, 32, 32, 5, 0, 0), (42, 59, 32, 8, 82, 0, 0),
          (42, 27, 32, 32, 1, 0, 0)]
STYLE = dict(out=[14, 15], inn=[2], fill=[4, 6, 7, 8, 9, 10, 11], shadow=13, shear=0.2)
# (rect, text span x, text, max letter height, erase): the top pieces leave a 3-px hole at x 105-107 (between the
# pieces of ト and リ), so a centred word could only be tiny: SHIELD left of it, TRIGGER right of it (rows 34-55 are
# covered there; right of x 177 only the 8-row tail of the ー). The whole top area is erased with the first word.
TEXTS = [((42, 24, 214, 67), (42, 105), "SHIELD", 30, True), ((42, 24, 214, 67), (108, 177), "TRIGGER", 30, False),
         ((50, 72, 114, 136), None, "GO", 48, True), ((130, 72, 194, 136), None, "!", 48, True)]

# Breaker banners (effect table 0x90D50: entries (sheet, data, flags), 14-byte frame records = OAM attr0/1/2 relative to
# the screen centre 120, 80 + 4 halfwords of motion; pieces of the final frames decoded from the data blocks 0x8E2D0 /
# 0x8F0A8 / 0x8FCA8): Wブレイカー (sheet 0x8E9B8), Tブレイカー (0x8F6F4), クルブレイカー (0x9050C, two lines).
# As in Duel Masters 3 the letter stays and the katakana becomes BREAKER; クル becomes CREW. Style of the original:
# rings 14 / 15, edge 2, gradient 6 8 10 11 10 9 8 7 1, shadow 13.
BRK = dict(out=[14, 15], inn=[2], fill=[6, 8, 10, 11, 10, 9, 8, 7, 1], shadow=13, shear=0.2)
W_PIECES = [(16, 64, 8, 32, 0, 0, 0), (24, 64, 32, 32, 1, 0, 0), (69, 64, 32, 32, 5, 0, 0), (100, 64, 32, 32, 9, 0, 0),
            (85, 56, 16, 8, 13, 0, 0), (131, 64, 32, 32, 16, 0, 0), (164, 64, 32, 32, 20, 0, 0), (195, 72, 32, 16, 24, 0, 0),
            (61, 64, 8, 16, 45, 0, 0), (155, 56, 8, 8, 46, 0, 0), (52, 72, 16, 16, 88, 0, 0), (172, 56, 16, 8, 109, 0, 0)]
T_PIECES = [(19, 64, 32, 32, 0, 0, 0), (69, 64, 32, 32, 4, 0, 0), (100, 64, 32, 32, 8, 0, 0), (131, 64, 32, 32, 12, 0, 0),
            (164, 64, 32, 32, 16, 0, 0), (195, 72, 32, 16, 20, 0, 0), (52, 72, 16, 16, 24, 0, 0), (85, 56, 16, 8, 84, 0, 0),
            (61, 64, 8, 16, 86, 0, 0), (172, 56, 16, 8, 88, 0, 0), (155, 56, 8, 8, 116, 0, 0)]
C_PIECES = [(24, 40, 32, 32, 0, 0, 0), (59, 40, 32, 32, 4, 0, 0), (53, 80, 32, 32, 8, 0, 0), (84, 80, 32, 32, 12, 0, 0),
            (115, 80, 32, 32, 16, 0, 0), (148, 80, 32, 32, 20, 0, 0), (179, 88, 32, 16, 24, 0, 0), (45, 80, 8, 16, 28, 0, 0),
            (139, 72, 8, 8, 88, 0, 0), (32, 32, 8, 8, 89, 0, 0), (51, 56, 8, 16, 92, 0, 0), (156, 72, 16, 8, 120, 0, 0),
            (69, 72, 16, 8, 122, 0, 0)]
# (sheet, pieces, style, [(rect erased, span x, rows y, text, max height, erase)])
BANNERS = [
    ([0x8D294, 0x70D914], PIECES, STYLE, [(r, sp, None, t, h, e) for r, sp, t, h, e in TEXTS]),
    ([0x8E9B8], W_PIECES, BRK, [((52, 54, 228, 97), (61, 196), (64, 96), "BREAKER", 26, True)]),
    ([0x8F6F4], T_PIECES, BRK, [((52, 54, 228, 97), (61, 196), (64, 96), "BREAKER", 26, True)]),
    ([0x9050C], C_PIECES, BRK, [((22, 30, 100, 74), (24, 56), (40, 72), "CR", 16, True),     # hole at x 56-58; both halves 16 px
                                ((22, 30, 100, 74), (59, 91), (40, 72), "EW", 26, False),
                                ((44, 70, 212, 113), (53, 180), (80, 112), "BREAKER", 26, True)]),
]

# A hand-drawn shield trigger banner replaces the drawn letters if present: analysis/strigger/strigger_en.png, the
# final frame at its screen position (240x160, or a whole multiple), transparent background; each pixel on a sprite
# piece takes the nearest of the banner's 16 colours (palette = the first 16 halfwords of the data block 0x8C83C, the
# final blue-gold colours; the fly-in frames use a grey palette with the same indices). `strigger_gfx.py --export`
# (Pillow) writes strigger_jp.png / strigger_now.png / strigger_mask.png / strigger_palette.png there.
PICTURE = os.path.join(T, "..", "analysis", "strigger", "strigger_en.png")
PAL_ADDR = 0x8C83C

def palette(rom):
    return [((c & 31) * 255 // 31, (c >> 5 & 31) * 255 // 31, (c >> 10 & 31) * 255 // 31)
            for c in struct.unpack_from("<16H", rom, PAL_ADDR)]

def picture(rom, v):
    from logo_png import read_png
    w, h, img = read_png(PICTURE)
    if w % 240 or h % 160 or w // 240 != h // 160:
        raise SystemExit("shield trigger: %s is %dx%d; it must be 240x160 or a whole multiple" % (PICTURE, w, h))
    k = w // 240; pal = palette(rom); lost = 0
    from collections import Counter
    for y in range(160):
        for x in range(240):
            r, g, b, al = Counter(img[y * k + j][x * k + i] for j in range(k) for i in range(k)).most_common(1)[0][0]
            c = 0 if al < 128 else min(range(1, 16), key=lambda i: sum((p - q) ** 2 for p, q in zip(pal[i], (r, g, b))))
            if v.loc(x, y) is not None: v.put(x, y, c)
            elif c: lost += 1
    return lost

# The picture (strigger_fit.py: SHIELD TRIGGER over ACTIVATED!, 160 px wide) needs two solid rows; the original pieces
# leave holes (3 px in the top line, 16 px between the two squares). So the pieces are laid out anew in every frame of
# both copies (frame tables 0x8D1B0 / 0x10E704, identical: 25 pointers to frames = count byte + per piece 7 bytes
# attr0 / attr1 / attr2 relative to the screen centre and a flag byte; arriving pieces are affine, double size,
# zooming in around their centre). The pieces arrive in groups: S (tiles 82, 1), ト (114, 5), リ (116, 9),
# ガ (115, 18, 17, 13), ー (50), 超 (22, 26, 136, 140), 動 (128, 132, 144, 148). Top row (y 44): 1 5 9 13 and 18 made
# 32x32 (its tiles 18-21 / 50-53 / 82-85 / 114-117 were the small pieces'), so SHIELD TRIGGER still appears from the
# left; bottom row (y 80): 22 26 136 (超) and 128 132 (動), so ACTIVATED! comes in two steps. The other pieces show
# the blank tile 0 (8x8). The arrival motion is refitted to the new formation (relayout).
FRAME_TABLES, NFRAMES = [0x8D1B0, 0x10E704], 25
LAYOUT = {1: (40, 44, 32, 32), 5: (72, 44, 32, 32), 9: (104, 44, 32, 32), 13: (136, 44, 32, 32), 18: (168, 44, 32, 32),
          22: (40, 80, 32, 32), 26: (72, 80, 32, 32), 136: (104, 80, 32, 32), 128: (136, 80, 32, 32), 132: (168, 80, 32, 32)}
HIDE, BLANK = (82, 114, 116, 115, 17, 50, 140, 144, 148), 0
SZ = {(0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64), (1, 0): (16, 8), (1, 1): (32, 8),
      (1, 2): (32, 16), (1, 3): (64, 32), (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64)}
SHAPE = {v: k for k, v in SZ.items()}

GROUPS = [(82, 1), (114, 5), (116, 9), (115, 18, 17, 13), (50,), (22, 26, 136, 140), (128, 132, 144, 148)]

def relayout(rom):
    """move the pieces to LAYOUT in every frame. A group arrives zooming in: per frame, its pieces' centres are off
    their final centres by T + k * (final centre - group centre); T and k are fitted per frame and group and applied
    to the new formation, so a row assembles as one (a single piece keeps its own offset)."""
    final = {t: (x + w / 2, y + h / 2) for x, y, w, h, t, _, _ in PIECES}
    new = {t: (x + w / 2, y + h / 2) for t, (x, y, w, h) in LAYOUT.items()}
    group = {t: g for g in GROUPS for t in g}
    n = 0
    for table in FRAME_TABLES:
        for i in range(NFRAMES):
            a = struct.unpack_from("<I", rom, table + 4 * i)[0] - 0x08000000
            recs = []
            for j in range(rom[a]):
                o = a + 1 + 7 * j
                a0, a1, a2 = struct.unpack_from("<HHH", rom, o); t = a2 & 0x3FF
                if t not in group: raise SystemExit("shield trigger frames: tile %d not in a group" % t)
                y = a0 & 255; y = y - 256 if y >= 128 else y
                x = a1 & 511; x = x - 512 if x >= 256 else x
                w, h = SZ[(a0 >> 14, a1 >> 14)]
                k = 1 if (a0 >> 8 & 1) and (a0 >> 9 & 1) else 0.5      # centre = stored position + k * size
                recs.append(dict(o=o, a0=a0, a1=a1, a2=a2, t=t, k=k, cx=x + 120 + k * w, cy=y + 80 + k * h))
            fit = {}
            for g in GROUPS:
                rs = [r for r in recs if r["t"] in g]
                if not rs: continue
                off = [(r["cx"] - final[r["t"]][0], r["cy"] - final[r["t"]][1]) for r in rs]
                Tx = sum(v[0] for v in off) / len(rs); Ty = sum(v[1] for v in off) / len(rs)
                Cx = sum(final[r["t"]][0] for r in rs) / len(rs); Cy = sum(final[r["t"]][1] for r in rs) / len(rs)
                d = [(final[r["t"]][0] - Cx, final[r["t"]][1] - Cy) for r in rs]
                den = sum(u * u + v * v for u, v in d)
                kk = sum((o[0] - Tx) * u + (o[1] - Ty) * v for o, (u, v) in zip(off, d)) / den if den else 0
                vis = [t for t in g if t in LAYOUT]
                Nx = sum(new[t][0] for t in vis) / len(vis) if vis else 0; Ny = sum(new[t][1] for t in vis) / len(vis) if vis else 0
                fit[g] = (Tx, Ty, kk, Nx, Ny)
            for r in recs:
                a0, a1, a2, t = r["a0"], r["a1"], r["a2"], r["t"]
                if t in HIDE:
                    y = round(r["cy"] - 80 - r["k"] * SZ[(a0 >> 14, a1 >> 14)][1])
                    x = round(r["cx"] - 120 - r["k"] * SZ[(a0 >> 14, a1 >> 14)][0])
                    a0, a1, a2 = (a0 & 0x3C00) | (y & 255), x & 511, (a2 & 0xFC00) | BLANK
                else:
                    Tx, Ty, kk, Nx, Ny = fit[group[t]]
                    nx, ny, nw, nh = LAYOUT[t]
                    cx = new[t][0] + Tx + kk * (new[t][0] - Nx); cy = new[t][1] + Ty + kk * (new[t][1] - Ny)
                    x, y = round(cx - 120 - r["k"] * nw), round(cy - 80 - r["k"] * nh)
                    sh, sz = SHAPE[(nw, nh)]
                    a0 = (a0 & 0x3F00) | (sh << 14) | (y & 255); a1 = (a1 & 0x3E00) | (sz << 14) | (x & 511)
                struct.pack_into("<HHH", rom, r["o"], a0, a1, a2); n += 1
    return n

def export(rom, jp, out):
    from PIL import Image
    os.makedirs(out, exist_ok=True); pal = palette(jp)
    for name, r in (("strigger_jp", jp), ("strigger_now", rom)):
        v = OAMView(Sheet(r, live_addr(r, SHEETS[0])), PIECES)
        im = Image.new("RGBA", (240, 160))
        for y in range(160):
            for x in range(240):
                c = v.get(x, y) if v.loc(x, y) is not None else None
                if c: im.putpixel((x, y), pal[c] + (255,))
        im.save(os.path.join(out, name + ".png")); im.resize((960, 640), Image.NEAREST).save(os.path.join(out, name + "_4x.png"))
    v = OAMView(Sheet(jp, SHEETS[0]), PIECES); m = Image.new("L", (240, 160))
    for y in range(160):
        for x in range(240):
            if v.loc(x, y) is not None: m.putpixel((x, y), 255)
    m.save(os.path.join(out, "strigger_mask.png"))
    sw = Image.new("RGB", (16 * 24, 24))
    for i in range(1, 16):
        for y in range(24):
            for x in range(24): sw.putpixel((i * 24 + x, y), pal[i])
    sw.save(os.path.join(out, "strigger_palette.png"))

def main():
    rom = bytearray(open(sys.argv[1], "rb").read())
    if "--export" in sys.argv:
        jp = bytearray(open(os.path.join(T, "..", "dm2.gba"), "rb").read())
        export(rom, jp, os.path.join(T, "..", "analysis", "strigger")); return
    if os.path.exists(PICTURE): print("shield trigger: %d frame records laid out anew" % relayout(rom))
    for sheets, pieces, style, texts in BANNERS:
        for sheet in sheets:
            a = live_addr(rom, sheet)
            s = Sheet(rom, a); v = OAMView(s, pieces)
            if pieces is PIECES and os.path.exists(PICTURE):
                s.data[:] = bytes(len(s.data))               # the old letters go; the new layout's pieces get the picture
                v = OAMView(s, [(x, y, w, h, t, 0, 0) for t, (x, y, w, h) in LAYOUT.items()])
                lost = picture(rom, v)
                print("effect banner 0x%X: picture %s%s, %s" % (sheet, os.path.basename(PICTURE),
                      ", %d px off the pieces dropped" % lost if lost else "", store(rom, a, bytes(s.data), s.clen)))
                continue
            sizes = [textgfx.draw_chrome(v, rect, text, span=span, rows=rows, maxh=maxh, minh=10, tol=0.06, erase=erase,
                                         **style)[0] for rect, span, rows, text, maxh, erase in texts]
            print("effect banner 0x%X: %s, letters %s px, %s" % (sheet, "/".join(t[3] for t in texts), sizes,
                                                                 store(rom, a, bytes(s.data), s.clen)))
    open(sys.argv[1], "wb").write(rom)

if __name__ == "__main__":
    main()
