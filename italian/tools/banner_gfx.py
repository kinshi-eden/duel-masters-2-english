"""banner_gfx.py ROM [--png DIR]    English duel step banners (Duel Masters 2)
The step banner at the top left of the duel screen is a raw 80x16 image (10 tiles x 2 rows, 4bpp, 640 bytes) copied
to OBJ tiles 0x10 (2D mapping). 12 banners from 0x155A58: アンタップ ドロー マナチャージ メイン コスト ターゲット
セレクト しんか かくにん アタック ブロック エンド. The Japanese uses background C, white ink F with 2-px strokes and
a shade (D) to the right of and below the strokes; the English capitals (DM2's English font, strokes doubled) are
drawn the same way, centred. Same size, written in place."""
import sys, os, json
T = os.path.dirname(os.path.abspath(__file__)); B = os.path.dirname(T); sys.path.insert(0, T)
BASE = 0x155A58; N = 12; SIZE = 0x280
WORDS = ["STAPPA", "PESCA", "CARICA", "PRINC.", "COSTO", "MIRA", "SCEGLI", "EVOLVE", "GUARDA", "ATTACCO", "BLOCCO", "FINE"]
BG, INK, SHADE = 0xC, 0xF, 0xD
FONT = open(os.path.join(B, "build", "en_font.bin"), "rb").read()
WID = {int(k, 16): v for k, v in json.load(open(os.path.join(B, "build", "en_widths.json"))).items()}

def image(word):
    pts = set(); x = 0; slim = len(word) > 6
    for c in word:
        g = FONT[ord(c) * 96:ord(c) * 96 + 96]
        for y in range(16):
            for xx in range(12):
                b = g[y * 6 + xx // 2]; v = (b >> 4) if xx & 1 else b & 15
                if v == 15: pts.add((x + xx, y)); slim or pts.add((x + xx + 1, y))
        x += WID.get(ord(c), 12) + (1 if not slim else -1 if c == 'T' else 0)
    w = max(p[0] for p in pts) + 1; top = min(p[1] for p in pts); h = max(p[1] for p in pts) - top + 1
    if w > 78: raise SystemExit("banner %r is %d px wide" % (word, w))
    x0 = (80 - w) // 2; y0 = (16 - h) // 2 - 1
    img = [[BG] * 80 for _ in range(16)]
    for (px, py) in pts:
        for dx, dy in ((1, 0), (0, 1), (1, 1)):
            q = (px + dx, py + dy)
            if q not in pts: img[py - top + y0 + dy][px + x0 + dx] = SHADE
    for (px, py) in pts: img[py - top + y0][px + x0] = INK
    return img

def pack(img):
    out = bytearray(SIZE)
    for ty in range(2):
        for tx in range(10):
            for y in range(8):
                for x in range(8):
                    out[ty * 0x140 + tx * 32 + y * 4 + x // 2] |= img[ty * 8 + y][tx * 8 + x] << (4 * (x & 1))
    return bytes(out)

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    rom = bytearray(open(args[0], "rb").read())
    for k, word in enumerate(WORDS):
        a = BASE + k * SIZE
        assert rom[a] == 0xCC, "banner %d not found at 0x%X" % (k, a)      # top row: background only
        img = image(word); rom[a:a + SIZE] = pack(img)
        if "--png" in sys.argv:
            from montage import write_rgb
            from gfxinspect import PAL
            write_rgb(os.path.join(sys.argv[sys.argv.index("--png") + 1], "banner_%d.png" % k), 240, 48, [[PAL[img[y // 3][x // 3]] for x in range(240)] for y in range(48)])
    print("step banners: %d redrawn" % len(WORDS))
    open(args[0], "wb").write(rom)

if __name__ == "__main__":
    main()
