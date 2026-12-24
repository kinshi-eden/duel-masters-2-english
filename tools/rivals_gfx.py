"""rivals_gfx.py ROM    rival and deck names of the Free Duel screen (Duel Masters 2)
The free duel rival select shows the rival's name plate and the chosen deck's name as BG graphics, one LZ sheet of 187
tiles per rival (asset table 0x6E75D8.., sheets 0x6AE060 .. 0x6B2318 = rivals 14290C:235-250). A sheet is a strip of
16-px-tall cells in pairs of tile rows (cell p: top tile (p // 32) * 64 + p % 32, bottom tile + 32): the name in
cells 1-11, the decks in 13-cell slots from cell 12 (up to six; deck names 14F060:075.. in rival order).
Japanese: white F on 1, rows 2-13 (Ota Q's slots 2-6 are grey boxes "デッキ2".."デッキ6": white on fill 4/5 inside
an F border). English: the 12x16 English font (single strokes), centred; the thin capitals if a name is too wide."""
import sys, os, re, struct
T = os.path.dirname(os.path.abspath(__file__)); B = os.path.dirname(T); sys.path.insert(0, T)
import textgfx
from textgfx import Sheet
from menu_gfx import store

SHEETS = [0x6AE060, 0x6AE430, 0x6AE814, 0x6AEBEC, 0x6AEF84, 0x6AF368, 0x6AF714, 0x6AFAB0, 0x6AFEA8, 0x6B02A4,
          0x6B0664, 0x6B0A30, 0x6B174C, 0x6B1AD8, 0x6B1E58, 0x6B2318]
DECKS = [6, 6, 6, 5, 4, 3, 2, 6, 6, 6, 6, 1, 1, 1, 1, 1]      # named decks per rival (Ota Q: + Deck 2-6)
PLATE = {15: "Dr. Root"}                                        # the plate says Dr.ルート
EXTRA = {14: ["Deck %d" % n for n in range(2, 7)]}

def ents(path):
    s = open(path, encoding="utf-8").read()
    return {int(m.group(2)): m.group(3).rstrip("\n") for m in re.finditer(r"^#### ([0-9A-F]{6}):(\d{3}) [^\n]*\n((?:(?!#### ).*\n?)*)", s, re.M)}

class Cells:
    def __init__(self, s, p0, n): self.s = s; self.p0 = p0; self.n = n
    def loc(self, x, y):
        if not (0 <= x < 8 * self.n and 0 <= y < 16): return None
        p = self.p0 + x // 8; t = (p // 32) * 64 + p % 32 + (32 if y >= 8 else 0)
        return ((t % 32) * 8 + x % 8, (t // 32) * 8 + y % 8)
    def get(self, x, y):
        q = self.loc(x, y); return None if q is None else self.s.get(*q)
    def put(self, x, y, v):
        q = self.loc(x, y)
        if q is not None: self.s.put(*q, v)

def draw(v, text):
    W = 8 * v.n
    border = {x for x in range(W) if v.get(x, 1) == 15 and v.get(x, 14) == 15}
    for y in range(2, 14):
        row = [v.get(x, y) for x in range(W) if x not in border]
        fill = max(set(c for c in row if c not in (14, 15)), key=row.count)
        for x in range(W):          # 14: the last kanji of 牛次郎 / カブト丸 has its own white
            if x not in border and v.get(x, y) in (14, 15): v.put(x, y, fill)
    inner = [x for x in range(W) if x not in border]
    x0 = min(inner) + (1 if border else 0); x1 = max(inner) + (0 if border else 1)
    m = textgfx.en_mask(text, 1)
    if len(m[0]) > x1 - x0 - 2: m = textgfx.small_mask(text, "thin")
    if len(m[0]) > x1 - x0: raise SystemExit("rival names: %r is %d px (%d)" % (text, len(m[0]), x1 - x0))
    h, w = len(m), len(m[0])
    tx = x0 + (x1 - x0 - w) // 2; ty = 2 + (12 - h) // 2
    for y in range(h):
        for x in range(w):
            if m[y][x]: v.put(tx + x, ty + y, 15)

FD_SHEET, FD_MAP = 0x6AC6B8, 0x6ACAD8
BANNER = (68, 0, 173, 16)

def free_duel(rom):
    s = Sheet(rom, FD_SHEET); n0 = s.nt
    v = textgfx.MapView(s, rom, FD_MAP, w=30, h=20)
    v.unshare(BANNER)
    x0, y0, x1, y1 = BANNER
    glyph = (2, 12, 13, 14)
    for y in range(y0, y1):
        row = [v.get(x, y) for x in range(x0, x1)]
        bar = [c for c in row if c not in glyph and c]
        fill = max(set(bar), key=bar.count) if len(bar) > (x1 - x0) // 3 else 0
        for x in range(x0, x1):
            if v.get(x, y) in glyph or (fill == 0 and v.get(x, y)): v.put(x, y, fill)
    m = textgfx.en_mask("FREE DUEL", 2)
    h, w = len(m), len(m[0])
    tx = x0 + (x1 - x0 - w) // 2; ty = 8 - h // 2
    v.unshare((tx - 1, y0, tx + w + 1, y1))      # a word wider than BANNER would draw into the empty tile of the whole screen
    pts = {(tx + x, ty + y) for y in range(h) for x in range(w) if m[y][x]}
    for (px, py) in pts:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if (px + dx, py + dy) not in pts: v.put(px + dx, py + dy, 2)
    for (px, py) in pts: v.put(px, py, 14)
    textgfx.label(v, (28, 135, 96, 145), "Your Deck", ink=1, inkset=(1, 3, 12, 13, 14), bg=15, fonts=("thin",), align="left")
    print("free duel banner: sheet %d -> %d tiles, %s" % (n0, s.nt, store(rom, FD_SHEET, bytes(s.data), s.clen)))

VS_SHEET, VS_PLATES = 0x6B26F4, 0x6B5364
FILL_T, FILL_B = 0x04B, 0x050

def narrow_name(text, width):
    """the name in the English font at most width px wide: columns that repeat their left neighbour (the flat middle
    of M, o, u, n ...) are dropped, widest letter first, at most 2 per letter, so every stroke and every gap stays;
    letters keep their 1-px gaps and a common baseline (resampling the whole word ran M, i, k of Mikuni together)"""
    def glyph(c):
        g = textgfx.EN_FONT[ord(c) * 96:ord(c) * 96 + 96]; w = textgfx.EN_WID.get(ord(c), 12) - 2
        return [[1 if ((g[y * 6 + x // 2] >> 4) if x & 1 else g[y * 6 + x // 2] & 15) == 15 else 0 for x in range(w)]
                for y in range(16)]
    gl = [glyph(c) for c in text]; cut = [0] * len(gl)
    def total(): return sum(len(g[0]) for g in gl) + len(gl) - 1
    def dup(g): return [j for j in range(1, len(g[0])) if all(r[j] == r[j - 1] for r in g) and any(r[j] for r in g)]
    while total() > width:
        cand = [k for k in range(len(gl)) if text[k] != " " and cut[k] < 2 and dup(gl[k])]
        if not cand: raise SystemExit("VS plate: %r cannot be narrowed to %d px" % (text, width))
        k = max(cand, key=lambda k: (len(gl[k][0]), -cut[k]))
        j = dup(gl[k])[len(dup(gl[k])) // 2]
        gl[k] = [r[:j] + r[j + 1:] for r in gl[k]]; cut[k] += 1
    out = [[] for _ in range(16)]
    for i, g in enumerate(gl):
        for y in range(16): out[y] += g[y] + ([0] if i < len(gl) - 1 else [])
    return textgfx.crop(out)

def vs_plates(rom, names):
    s = Sheet(rom, VS_SHEET)
    def ent(k, row, c): return struct.unpack_from("<H", rom, VS_PLATES + 60 * k + 30 * row + 2 * c)[0]
    pool = []
    for k in range(16):
        for c in range(4, 15):
            t, b = ent(k, 0, c) & 0x3FF, ent(k, 1, c) & 0x3FF
            if t != FILL_T and (t, b) not in pool: pool.append((t, b))
    masks = [textgfx.en_mask(names[k], 1) for k in range(16)]
    def need(k): return (len(masks[k][0]) + 2 + 7) // 8
    while sum(need(k) for k in range(16)) > len(pool):
        # narrow the name that loses the least width when it gives up one cell: its widest letters lose a pixel each
        # (narrow_name), the 1-px gaps stay (resampling the whole word ran M, i, k of Mikuni together)
        k = min(range(16), key=lambda k: (len(masks[k][0]) - (8 * (need(k) - 1) - 2)) / len(masks[k][0]))
        masks[k] = narrow_name(names[k], 8 * (need(k) - 1) - 2)
    def tile_px(t): return [s.get((t % 32) * 8 + x, (t // 32) * 8 + y) for y in range(8) for x in range(8)]
    fill = tile_px(FILL_T) + tile_px(FILL_B)
    nxt = 0
    for k in range(16):
        n = need(k); cells = pool[nxt:nxt + n]; nxt += n
        img = [[fill[(0 if y < 8 else 64) + (y % 8) * 8 + (x % 8)] for x in range(8 * n)] for y in range(16)]
        m = masks[k]; h, w = len(m), len(m[0])
        tx = (8 * n - w) // 2; ty = 2 + (12 - h) // 2
        pts = {(tx + x, ty + y) for y in range(h) for x in range(w) if m[y][x]}
        for (px, py) in pts:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    q = (px + dx, py + dy)
                    if q not in pts and 0 <= q[0] < 8 * n and 0 <= q[1] < 16: img[q[1]][q[0]] = 2
        for (px, py) in pts: img[py][px] = 15
        for i, (t, b) in enumerate(cells):
            for y in range(16):
                tt = t if y < 8 else b
                for x in range(8): s.put((tt % 32) * 8 + x, (tt // 32) * 8 + y % 8, img[y][8 * i + x])
        start = 4 + max(0, (9 - n) // 2)
        ft, fb = [e for e in (ent(k, 0, c) for c in range(4, 15)) if e & 0x3FF == FILL_T][0], [e for e in (ent(k, 1, c) for c in range(4, 15)) if e & 0x3FF == FILL_B][0]
        for c in range(4, 15):
            i = c - start
            top, bot = (cells[i][0], cells[i][1]) if 0 <= i < n else (ft, fb)
            struct.pack_into("<H", rom, VS_PLATES + 60 * k + 2 * c, top)
            struct.pack_into("<H", rom, VS_PLATES + 60 * k + 30 + 2 * c, bot)
    print("VS plates: %d of %d cells, narrowed %s, %s" % (nxt, len(pool), [names[k] for k in range(16) if len(masks[k][0]) < len(textgfx.en_mask(names[k], 1)[0])],
                                                            store(rom, VS_SHEET, bytes(s.data), s.clen)))

def main():
    rom = bytearray(open(sys.argv[1], "rb").read())
    rivals = ents(os.path.join(B, "script_en", "bank_14290C.txt"))
    decks = ents(os.path.join(B, "script_en", "bank_14F060.txt"))
    nxt = 75; moved = 0
    for k, a in enumerate(SHEETS):
        s = Sheet(rom, a)
        names = [PLATE.get(k, rivals[235 + k])] + [decks[nxt + j] for j in range(DECKS[k])] + EXTRA.get(k, [])
        nxt += DECKS[k]
        draw(Cells(s, 1, 11), names[0])
        for j, name in enumerate(names[1:]): draw(Cells(s, 12 + 13 * j, 13), name)
        if not store(rom, a, bytes(s.data), s.clen).startswith("in place"): moved += 1
    free_duel(rom)
    vs_plates(rom, [rivals[235 + k] if k != 15 else "Dr. Root" for k in range(16)])
    print("rival names: 16 sheets, %d deck names, %d moved" % (nxt - 75 + 5, moved))
    open(sys.argv[1], "wb").write(rom)

if __name__ == "__main__":
    main()
