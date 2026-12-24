"""title_gfx.py ROM [--png DIR]    English screen titles in the green title bar (Duel Masters 2)
The title bar (top left, 3 tile rows) is part of each menu screen's LZ sheet; its tilemap is a raw map in the ROM,
22 entries wide, stored once per screen variant (found by searching the rows seen in RAM dumps, emu/g1/*.bin).
The Japanese title (white ink F / D, outline 2) is erased row by row with that row's own background pattern (the rows
are dithered with a 2-px pattern: the most common colours of the row's even and odd columns) and the English title is drawn
in DM2's English font with strokes doubled, outlined. Tiles shared within the map are unshared (copies appended to
the sheet; VRAM tiles 256-511 of these screens are empty) and the other map copies get the same entries."""
import sys, os, struct, json
from collections import Counter
T = os.path.dirname(os.path.abspath(__file__)); B = os.path.dirname(T); sys.path.insert(0, T)
from textgfx import Sheet, MapView
from menu_gfx import store, live_addr

# sheet: ([title map copies], map width, English)
TITLES = {
    0x678414: ([0x677CE2, 0x679134], 22, "Main Menu"),
    0x67C49C: ([0x67BD6A, 0x67CFE4], 22, "Card Shop"),
    0x67DB10: ([0x67D732, 0x67E62E], 22, "DM Center"),
    0x679C60: ([0x679882, 0x67A7B0], 22, "My House"),
    0x67B02C: ([0x67AC4E, 0x67B8CA], 22, "Arena"),
    0x6804B4: ([0x6800D6, 0x680F84], 22, "Temple"),
    0x67EEAC: ([0x67EACE, 0x67FC36], 22, "Options"),
    0x681800: ([0x681422, 0x6820AA], 22, "Temple"),       # the Temple elder's screen
    0x6BF99C: ([0x6BF632, 0x6C02AA], 22, "Deck Select"),  # new game: pick a starter deck
    0x6E118C: ([0x6E1132, 0x6E1A5A], 15, "Link Duel"),    # DM Center > Link Duel (15-wide maps)
    0x6DDBFC: ([0x6DDBA2, 0x6DE408], 15, "Link Trade"),
}
RECT = (13, 4, 127, 18)              # text area of the bar (pixels): the Japanese titles lie in x 13-126, y 4-17
INK, INK2, OUT = 15, 13, 2           # white, the light lower rows of the Japanese ink, outline
FONT = open(os.path.join(B, "build", "en_font.bin"), "rb").read()
WID = {int(k, 16): v for k, v in json.load(open(os.path.join(B, "build", "en_widths.json"))).items()}

def mask(text):
    pts = set(); x = 0
    for c in text:
        g = FONT[ord(c) * 96:ord(c) * 96 + 96]
        for y in range(16):
            for xx in range(12):
                b = g[y * 6 + xx // 2]; v = (b >> 4) if xx & 1 else b & 15
                if v == 15: pts.add((x + xx, y)); pts.add((x + xx + 1, y))
        x += WID.get(ord(c), 12)
    y0 = min(p[1] for p in pts); x1 = max(p[0] for p in pts)
    return {(px, py - y0) for px, py in pts}, x1 + 1

def erase(v, rect, text=(INK, 14, INK2, OUT)):
    x0, y0, x1, y1 = rect
    for y in range(y0, y1):
        # the row's 2-px background pattern: the most common colour of its even and odd columns, text colours and
        # transparent left out (the pixels right of the text area belong to the bar's end on some rows)
        pat = {}
        for p in (0, 1):
            c = Counter(v.get(x, y) for x in range(x0, x1) if x % 2 == p)
            for k in (None, 0) + tuple(text): c.pop(k, None)
            if c: pat[p] = c.most_common(1)[0][0]
        if not pat: continue
        for x in range(x0, x1):
            v.put(x, y, pat.get(x % 2, list(pat.values())[0]))

def bar_rect(v):
    """text area of this bar: from 9 px after its inner left end to 6 px before its inner right end (first / last
    colour-4 pixel of row 12)"""
    row = [x for x in range(8 * v.w) if v.get(x, 12) == 4]      # the Arena / Temple bars start 8 px further right
    return (row[0] + 9, RECT[1], row[-1] - 5, RECT[3])

def draw(v, text, rect):
    m, w = mask(text)
    x0, y0, x1, y1 = rect
    if w > x1 - x0: raise SystemExit("title %r is %d px wide, the bar has %d" % (text, w, x1 - x0))
    tx = x0 + (x1 - x0 - w) // 2; ty = 6
    for (px, py) in m:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                q = (px + dx, py + dy)
                if q not in m: v.put(tx + q[0], ty + q[1], OUT)
    for (px, py) in m: v.put(tx + px, ty + py, INK2 if py >= 8 else INK)

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    rom = bytearray(open(args[0], "rb").read())
    for sheet0, (maps, w, text) in TITLES.items():
        sheet = live_addr(rom, sheet0)            # menu_gfx may have moved it (the link screens' sheets grow)
        s = Sheet(rom, sheet); n0 = s.nt
        first = bytes(rom[maps[0]:maps[0] + 2 * w * 3])
        for m in maps[1:]: assert bytes(rom[m:m + 2 * w * 3]) == first, "title map copies differ: 0x%X" % m
        v = MapView(s, rom, maps[0], w=w, h=3)
        rect = bar_rect(v)
        v.unshare(rect)
        erase(v, rect); draw(v, text, rect)
        for m in maps[1:]: rom[m:m + 2 * w * 3] = rom[maps[0]:maps[0] + 2 * w * 3]
        print("title %r: sheet 0x%X %d -> %d tiles, %s" % (text, sheet, n0, s.nt, store(rom, sheet, bytes(s.data), s.clen)))
        if "--png" in sys.argv:
            from textgfx import compose_map
            from montage import write_rgb
            img = compose_map(v, 3)
            write_rgb(os.path.join(sys.argv[sys.argv.index("--png") + 1], "title_%X.png" % sheet), len(img[0]), len(img), img)
    open(args[0], "wb").write(rom)

if __name__ == "__main__":
    main()
