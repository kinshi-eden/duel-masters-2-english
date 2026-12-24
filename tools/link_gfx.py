"""link_gfx.py ROM    link connect screen headers (DM Center > Link Duel / Link Trade, after saving; Duel Masters 2)
Sheet LZ 0x6EC6DC (237 tiles, BG charblock 0; room up to 512), raw maps of 3 rows: 0x715B50 / 0x715C94 (22 wide:
通信対戦 オリジナルカードあり / なし) and 0x715BD4 / 0x715C34 (16 wide: デッキトレード / カードトレード). The bar is
the title-bar style (rows of 2-px patterns, white F / D glyphs) with outline colour 5: rows erased with title_gfx.erase,
English in the doubled-stroke English font (single strokes if too wide). Shared bar tiles are unshared per map."""
import sys, os
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
import textgfx
from textgfx import Sheet, MapView
from menu_gfx import store
import title_gfx

SHEET = 0x6EC6DC
HEADERS = [(0x715B50, 22, "Link Duel: Originals OK", (12, 4, 164, 18)),
           (0x715C94, 22, "Link Duel: No Originals", (12, 4, 164, 18)),
           (0x715BD4, 16, "Deck Trade", (12, 4, 116, 18)),
           (0x715C34, 16, "Card Trade", (12, 4, 116, 18))]
INK, INK2, OUT = 15, 13, 5

def main():
    rom = bytearray(open(sys.argv[1], "rb").read())
    s = Sheet(rom, SHEET); n0 = s.nt
    for m, w, text, rect in HEADERS:
        others = [(a, ww, 3) for a, ww, _, _ in HEADERS if a != m]
        v = MapView(s, rom, m, w=w, h=3, maps=others)
        v.unshare(rect)
        title_gfx.erase(v, rect, (INK, 14, INK2, OUT))
        x0, y0, x1, y1 = rect
        pts, wd = title_gfx.mask(text)
        if wd > x1 - x0:
            mm = textgfx.en_mask(text, 1); wd = len(mm[0])
            pts = {(x, y) for y in range(len(mm)) for x in range(wd) if mm[y][x]}
        if wd > x1 - x0: raise SystemExit("link header %r: %d px (%d)" % (text, wd, x1 - x0))
        tx = x0 + (x1 - x0 - wd) // 2; ty = 5
        for (px, py) in pts:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    q = (px + dx, py + dy)
                    if q not in pts: v.put(tx + q[0], ty + q[1], OUT)
        for (px, py) in pts: v.put(tx + px, ty + py, INK2 if py >= 8 else INK)
    if s.nt > 512: raise SystemExit("link headers: %d tiles" % s.nt)
    print("link headers: sheet %d -> %d tiles, %s" % (n0, s.nt, store(rom, SHEET, bytes(s.data), s.clen)))
    open(sys.argv[1], "wb").write(rom)

if __name__ == "__main__":
    main()
