"""rivalsel_gfx.py ROM    rival strength screen (new game, and Options > Rival Level; Duel Masters 2)
BG2: LZ sheet 0x6E2FA0 (256 tiles; VRAM room up to 512), raw 30-wide map 0x6E3B0C:
  title bar ライバルのつよさ (rows 0-2, title-bar style) -> Rival Strength (title_gfx erase / doubled English font)
  ライバルの つよさを せっていします (rows 4-5) and ゲームを はじめたあとも / オプションで へんこうできます (rows 10-13):
      white F (antialias D / E), outline 2 with a thicker lower right, on transparent 0 -> English in the doubled
      English font, outline 2 plus a shadow ring to the lower right
The chosen strength is a sprite word (OBJ sheet LZ 0x10874C, 128 tiles): 64x24 at sheet x 0 / 64 / 128 (rows 0-15 as
two 32x16 sprites, rows 16-23 as two 32x8): つよい / ふつう / よわい -> Strong / Normal / Weak in Arial Black (masks in
tools/banner_masks.json), outline 1, filled row by row with the Japanese word's own colours."""
import sys, os
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
import textgfx
from textgfx import Sheet, MapView
from menu_gfx import store
import title_gfx

SHEET, MAP = 0x6E2FA0, 0x6E3B0C
TITLE = ((12, 5, 128, 18), "Rival Strength")
LINES = [((0, 32, 240, 48), "Set the rivals' strength."),
         ((0, 80, 240, 96), "You can change it later"),
         ((0, 96, 240, 112), "under Options."), ]
WORDS = [(0, "Strong"), (64, "Normal"), (128, "Weak")]
WSHEET = 0x10874C

def line(v, rect, text):
    x0, y0, x1, y1 = rect
    for y in range(y0, y1):
        for x in range(x0, x1):
            if v.get(x, y): v.put(x, y, 0)
    pts, w = title_gfx.mask(text)
    if w > x1 - x0 - 4: raise SystemExit("rival strength: %r is %d px" % (text, w))
    tx = x0 + (x1 - x0 - w) // 2; ty = y0 + 3
    P = {(tx + px, ty + py) for px, py in pts}
    ring = {(px + dx, py + dy) for (px, py) in P for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - P
    shadow = {(px + 1, py + 1) for (px, py) in ring} - P - ring
    for p in ring | shadow:            # only inside the (unshared) rect: outside it lies the blank tile 0 of the map
        if x0 <= p[0] < x1 and y0 <= p[1] < y1: v.put(p[0], p[1], 2)
    for (px, py) in P: v.put(px, py, 13 if py - ty >= 9 else 15)

def words(rom):
    s = Sheet(rom, WSHEET)
    for x0, text in WORDS:
        prof = {}
        for y in range(24):
            row = [s.get(x0 + x, y) for x in range(64)]
            fill = [c for c in row if c not in (0, 1)]
            prof[y] = max(set(fill), key=fill.count) if fill else None
        for y in range(24):
            for x in range(64): s.put(x0 + x, y, 0)
        m = textgfx.banner_mask(text, 15, 0.0, 0, xscale=0.74)
        h, w = len(m), len(m[0])
        tx = x0 + (64 - w) // 2; ty = 3
        P = {(tx + x, ty + y) for y in range(h) for x in range(w) if m[y][x]}
        fills = [prof[y] for y in sorted(prof) if prof[y] is not None]
        for (px, py) in P:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    q = (px + dx, py + dy)
                    if q not in P and x0 <= q[0] < x0 + 64 and 0 <= q[1] < 24: s.put(q[0], q[1], 1)
        for (px, py) in P:
            k = (py - ty) * len(fills) // h        # the Japanese word's colour sequence spread over the letters
            s.put(px, py, fills[min(k, len(fills) - 1)])
    return store(rom, WSHEET, bytes(s.data), s.clen)

def main():
    rom = bytearray(open(sys.argv[1], "rb").read())
    s = Sheet(rom, SHEET); n0 = s.nt
    v = MapView(s, rom, MAP, w=30, h=20)
    rect, text = TITLE
    v.unshare(rect)
    title_gfx.erase(v, rect)
    pts, w = title_gfx.mask(text)
    tx = rect[0] + (rect[2] - rect[0] - w) // 2; ty = 6
    for (px, py) in pts:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if (px + dx, py + dy) not in pts: v.put(tx + px + dx, ty + py + dy, title_gfx.OUT)
    for (px, py) in pts: v.put(tx + px, ty + py, title_gfx.INK2 if py >= 8 else title_gfx.INK)
    for rect, text in LINES:
        v.unshare(rect); line(v, rect, text)
    if s.nt > 512: raise SystemExit("rival strength: %d tiles" % s.nt)
    print("rival strength: sheet %d -> %d tiles, %s; words %s" % (n0, s.nt, store(rom, SHEET, bytes(s.data), s.clen), words(rom)))
    open(sys.argv[1], "wb").write(rom)

if __name__ == "__main__":
    main()
