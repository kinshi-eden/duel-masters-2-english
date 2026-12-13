"""nameentry_gfx.py ROM [--png DIR]    keyboard screen header in English (Duel Masters 2)
The keyboard screen (player name, deck name, trump-card message, password) uses the LZ sheet 0x672E7C (768 tiles, at
VRAM 0x4000; 0xA000+ is empty) and one raw 30-wide header map per screen and selected tab (16 maps, found by their
tab row). Header rows 3-4: title (cells 4-9) and the tabs L / ひらがな / カタカナ / ABC / R, each tab in a normal and a
selected tile set.
  titles  名前入力 / パスワード / デッキ名 / きりふだ -> Name / Password / Deck Name / Message (dark text 1 on white)
  tabs    ひらがな / カタカナ -> Hira / Kata (thin font, in the tab's own text and background colours); ABC stays
カタカナ repeats one tile (カ) in its 1st and 3rd cell: the 3rd cell gets its own tile copy (appended to the sheet) in
every header map, so the English word can run across all four cells. The kana keyboards themselves stay (DM2's
passwords are Japanese words; the ABC tab has the capitals)."""
import sys, os, struct
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
import textgfx
from textgfx import Sheet
from menu_gfx import store
from build_font_vwf8 import F as THIN

SHEET = 0x672E7C
TAB_UNSEL = {"Hira": ([0x12, 0x13, 0x14, 0x15], [0x32, 0x33, 0x34, 0x35]), "Kata": ([0x17, 0x18, None, 0x19], [0x37, 0x38, None, 0x39])}
TAB_SEL = {"Hira": ([0x40, 0x41, 0x42, 0x43], [0x60, 0x61, 0x62, 0x63]), "Kata": ([0x44, 0x45, None, 0x46], [0x64, 0x65, None, 0x66])}
TITLES = {0x2E0: "Name", 0x2D6: "Password", 0x00A: "Deck Name", 0x04B: "Message"}

def find_maps(rom):
    """row-3 address of the カタカナ tab (its first cell 0x2016) in every header map"""
    out = []
    for a in range(0x670000, 0x680000, 2):
        w = struct.unpack_from("<6H", rom, a)
        if w[0] == 0x2016 and w[5] == 0x2016 and w[1] == w[3] and w[1] in (0x2017, 0x2044) and w[2] in (0x2018, 0x2045) \
           and w[4] in (0x2019, 0x2046):
            for st in (60, 52):          # 30-wide maps (name entry) and 26-wide ones (with the keyboard)
                w4 = struct.unpack_from("<6H", rom, a + st)
                if w4[0] == 0x2036 and w4[5] == 0x2036 and w4[1] == w4[3]: out.append((a, st)); break
            else: raise SystemExit("keyboard header: row 4 of map 0x%X not found" % a)
    return out

class Cells:
    """pixel view over a grid of sheet tiles (rows of tile numbers)"""
    def __init__(self, s, rows): self.s = s; self.rows = rows
    def loc(self, x, y):
        if not (0 <= y < 8 * len(self.rows) and 0 <= x < 8 * len(self.rows[0])): return None
        t = self.rows[y // 8][x // 8]
        return ((t % 32) * 8 + x % 8, (t // 32) * 8 + y % 8)
    def get(self, x, y):
        p = self.loc(x, y); return None if p is None else self.s.get(*p)
    def put(self, x, y, v):
        p = self.loc(x, y)
        if p is not None: self.s.put(p[0], p[1], v)

def thin(v, rect, text, ink, shade=None):
    x0, y0, x1, y1 = rect
    w = sum(max(len(r) for r in THIN[c]) + 1 if c != ' ' else 3 for c in text) - 1
    if w > x1 - x0: raise SystemExit("keyboard header: %r is %d px (%d)" % (text, w, x1 - x0))
    x = x0 + (x1 - x0 - w + 1) // 2; ty = y0 + (y1 - y0 - 7 + 1) // 2
    for c in text:
        if c == ' ': x += 3; continue
        for yy, row in enumerate(THIN[c]):
            for xx, cc in enumerate(row):
                if cc == '#':
                    if shade is not None: v.put(x + xx + 1, ty + yy + 1, shade) if v.get(x + xx + 1, ty + yy + 1) != ink else None
                    v.put(x + xx, ty + yy, ink)
        x += max(len(r) for r in THIN[c]) + 1

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    rom = bytearray(open(args[0], "rb").read())
    s = Sheet(rom, SHEET); n0 = s.nt
    maps = find_maps(rom)
    if len(maps) != 16: raise SystemExit("keyboard header: %d maps found (16 expected)" % len(maps))
    # the 3rd カタカナ cell: own tiles for the normal and the selected tab (rows 3 and 4)
    new = {}
    for key, src in ((0x17, 0x17), (0x37, 0x37), (0x44, 0x44), (0x64, 0x64)):
        new[key] = s.nt; s.data += s.data[src * 32:src * 32 + 32]; s.nt += 1
    for a, st in maps:
        top = struct.unpack_from("<H", rom, a + 6)[0]; bot = struct.unpack_from("<H", rom, a + st + 6)[0]
        assert top & 0x3FF in (0x17, 0x44) and bot & 0x3FF in (0x37, 0x64), hex(a)
        struct.pack_into("<H", rom, a + 6, (top & 0xFC00) | new[top & 0x3FF])
        struct.pack_into("<H", rom, a + st + 6, (bot & 0xFC00) | new[bot & 0x3FF])
    for tabs, k3 in ((TAB_UNSEL, (new[0x17], new[0x37])), (TAB_SEL, (new[0x44], new[0x64]))):
        for word, (r3, r4) in tabs.items():
            r3 = [t if t is not None else k3[0] for t in r3]; r4 = [t if t is not None else k3[1] for t in r4]
            v = Cells(s, [r3, r4])
            rect = (0, 3, 31, 12)                # from x 0: column 0 holds the left edge of ひ / カ
            vals = [v.get(x, y) for y in range(rect[1], rect[3]) for x in range(rect[0], rect[2])]
            bg = max(set(vals), key=vals.count)
            ink = max((c for c in set(vals) if c != bg), key=vals.count)
            for y in range(rect[1], rect[3]):
                for x in range(rect[0], rect[2]): v.put(x, y, bg)
            thin(v, rect, word, ink)
    titles = {}; where = {}
    for a, st in maps:                   # title cells 4-9 of rows 3 and 4 (the tab cell 0x2016 is column 16)
        addrs = [a - 24 + 2 * i for i in range(6)] + [a + st - 24 + 2 * i for i in range(6)]
        key = struct.unpack_from("<H", rom, addrs[0])[0] & 0x3FF
        where.setdefault(key, []).append(addrs)
    # a title tile used anywhere else in the header rows (e.g. the blank 0x008) gets its own copy for this title
    use = {}
    for a, st in maps:
        for r in (a - 32, a + st - 32):
            for i in range(30 if st == 60 else 26):
                t = struct.unpack_from("<H", rom, r + 2 * i)[0] & 0x3FF; use.setdefault(t, set()).add(r + 2 * i)
    for key, lst in where.items():
        own = set(x for addrs in lst for x in addrs)
        cells = []
        for k in range(12):
            t = struct.unpack_from("<H", rom, lst[0][k])[0] & 0x3FF
            if use[t] - own:
                nt = s.nt; s.data += s.data[t * 32:t * 32 + 32]; s.nt += 1
                for addrs in lst:
                    e = struct.unpack_from("<H", rom, addrs[k])[0]; struct.pack_into("<H", rom, addrs[k], (e & 0xFC00) | nt)
                t = nt
            cells.append(t)
        titles[key] = (cells[:6], cells[6:])
    for t0, word in TITLES.items():
        if t0 not in titles: raise SystemExit("keyboard header: title 0x%X not found" % t0)
        v = Cells(s, list(titles[t0]))
        rect = (0, 3, 48, 12)
        for y in range(rect[1], rect[3]):        # ink 1 / 3 and the antialias greys 12-14 (パ left 12 / 14 dots)
            for x in range(rect[0], rect[2]):
                if v.get(x, y) in (1, 3, 12, 13, 14): v.put(x, y, 15)
        for x in range(rect[0], rect[2]):          # パ's ゜ reaches into the dark top edge (row 0)
            if v.get(x, 0) != 1: v.put(x, 0, 1)
        thin(v, rect, word, 1)               # no drop shade: on the thin letters it smears (Deck Name)
    print("keyboard header: sheet %d -> %d tiles, %d header maps, %s" % (n0, s.nt, len(maps), store(rom, SHEET, bytes(s.data), s.clen)))
    open(args[0], "wb").write(rom)

if __name__ == "__main__":
    main()
