"""status_gfx.py ROM [--png DIR]    English duel status screen (SELECT in a duel; Duel Masters 2)
LZ sheet 0x6CB9EC (280 tiles, BG2) with the raw 30x20 map 0x6CCE7C. Changed through textgfx.MapView (shared tiles are
copied; the sheet grows, VRAM after it is empty):
  buttons もどる / じぶんのぼち / あいてのぼち / こうさん -> Back / My Grave / Opp. Grave / Concede: white ink, outline 1,
          on the button's row stripes (each row refilled with its own colour)
  山札 / 墓地 (both players' boxes) -> DECK / GRAVE: the glyphs are inpainted from the texture around them and the
          English is drawn in the thin 5x7 capitals at double height, white with the dark outline 9 of the original
  枚 after the two counts: removed (the counts stand alone, as DM3 did with its units)
Selected button: an OBJ overlay from sheet LZ 0x100694 (OBJ tile 256): two 32x16 sprites per button, taken from eight
32-px halves A-H of the sheet's first tile row pair: Back = G+H, My Grave = C+F, Opp. Grave = E+D, Concede = A+B
(the two grave buttons cross-share their のぼち halves in Japanese). White F text with outline 1 on the button's
striped inside (x 6-57); erased per row with the row's stripe colour, the English drawn in the thin capitals."""
import sys, os, json
T = os.path.dirname(os.path.abspath(__file__)); B = os.path.dirname(T); sys.path.insert(0, T)
import textgfx
from textgfx import Sheet, MapView
from menu_gfx import store

SHEET, MAP = 0x6CB9EC, 0x6CCE7C
BUTTONS = [((94, 113, 146, 124), "Back"), ((94, 125, 146, 136), "My Grave"), ((94, 137, 146, 148), "Opp. Grave"),
           ((94, 149, 146, 160), "Concede")]
TEXTC = (15, 13, 14, 1)                   # button ink (F, D, E) and outline (1)
BIGTEXT = (15, 9, 10, 8)                  # 山札 / 墓地 strokes: F ink, A / 9 / 8 outline and shading
BOXES = [0, 152]                          # x offset of the left / right player box
WORDS = [((10, 124, 44, 136), "DECK"), ((10, 137, 44, 155), "GRAVE")]
UNITS = [(63, 124, 79, 136), (63, 140, 79, 154)]      # 枚
FONT = open(os.path.join(B, "build", "en_font.bin"), "rb").read()
WID = {int(k, 16): v for k, v in json.load(open(os.path.join(B, "build", "en_widths.json"))).items()}

def big(v, rect, word):
    """the thin 5x7 capitals, doubled vertically (14 px, like the 16-px Japanese glyphs), white, outline 9"""
    from build_font_vwf8 import F as THIN
    pts = set(); x = 0
    for c in word:
        g = THIN[c]
        for y, row in enumerate(g):
            for xx, cc in enumerate(row):
                if cc == '#': pts.add((x + xx, 2 * y)); pts.add((x + xx, 2 * y + 1))
        x += max(len(r) for r in g) + 1
    top = min(p[1] for p in pts); w = max(p[0] for p in pts) + 1; h = max(p[1] for p in pts) - top + 1
    x0, y0, x1, y1 = rect
    tx = x0 + (x1 - x0 - w) // 2; ty = y0 + (y1 - y0 - h) // 2 - top
    for (px, py) in pts:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                q = (px + dx, py + dy)
                if q not in pts: v.put(tx + q[0], ty + q[1], 9)
    for (px, py) in pts: v.put(tx + px, ty + py, 15)

SEL_SHEET = 0x100694
SEL = [((192, 224), "Back"), ((64, 160), "My Grave"), ((128, 96), "Opp. Grave"), ((0, 32), "Concede")]

def selected(rom):
    from objtext_gfx import Comp
    sh = Sheet(rom, SEL_SHEET)
    for (a, b), text in SEL:
        v = Comp(sh, [(0, 0, (a, 0, a + 32, 16)), (32, 0, (b, 0, b + 32, 16))])
        rows = [y for y in range(16) if any(v.get(x, y) in (15, 13) for x in range(6, 58))]
        y0, y1 = min(rows) - 1, max(rows) + 2
        for y in range(y0, y1):
            row = [v.get(x, y) for x in range(6, 58)]
            bg = [c for c in row if c not in (1, 12, 13, 15)]
            fill = max(set(bg), key=bg.count)
            for x in range(6, 58):
                if v.get(x, y) in (1, 12, 13, 15): v.put(x, y, fill)
        textgfx.label(v, (6, y0, 58, y1), text, ink=15, inkset=(15,), fonts=("thin", "tiny"), erase=False, ring=1)
    return store(rom, SEL_SHEET, bytes(sh.data), sh.clen)

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    rom = bytearray(open(args[0], "rb").read())
    s = Sheet(rom, SHEET); n0 = s.nt
    v = MapView(s, rom, MAP, w=30, h=20)
    for rect, text in BUTTONS:
        textgfx.label(v, rect, text, ink=15, inkset=TEXTC, fonts=("thin", "tiny"), ring=1)
    for off in BOXES:
        for (x0, y0, x1, y1), word in WORDS:
            r = (x0 + off, y0, x1 + off, y1)
            textgfx.inpaint(v, r, BIGTEXT)
            big(v, r, word)
        for (x0, y0, x1, y1) in UNITS:
            textgfx.inpaint(v, (x0 + off, y0, x1 + off, y1), BIGTEXT)
    print("status screen: sheet %d -> %d tiles, %s; selected buttons %s" % (n0, s.nt, store(rom, SHEET, bytes(s.data), s.clen), selected(rom)))
    if "--png" in sys.argv:
        from montage import write_rgb
        from gfxinspect import PAL
        img = [[PAL[v.get(x // 3, y // 3) or 0] for x in range(720)] for y in range(480)]
        write_rgb(os.path.join(sys.argv[sys.argv.index("--png") + 1], "status.png"), 720, 480, img)
    open(args[0], "wb").write(rom)

if __name__ == "__main__":
    main()
