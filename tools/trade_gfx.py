"""trade_gfx.py ROM    the link trade screens' BG text (Duel Masters 2)
Sheet LZ 0x6DE624 (510 tiles, 512 fit), four raw 30x20 maps: 0x6DF780 card trade (cards to give), 0x6DFC30 card trade
(give / get), 0x6E00E0 deck trade (choose a deck), 0x6E0590 deck trade (confirm), and two 30x2 strips at 0x6E0C34 for rows
2-3 of the second one: give / get, and got / gave after the trade (code 0x08055AC8). The English words are drawn on the
composed screens; their cells take over the tiles that only the Japanese words used."""
import sys, os, struct
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
import textgfx
from textgfx import Sheet
from menu_gfx import store, live_addr
SHEET = 0x6DE624
MAPS = {0x6DF780: 20, 0x6DFC30: 20, 0x6E00E0: 20, 0x6E0590: 20, 0x6E0C34: 4}      # address: rows
FIRST, END = 0x6DF780, 0x6E0E0C                     # further raw strips in this range use the sheet, too
TAB = (14, 2, 94, 12)
DARK = dict(ink=1, inkset=(1, 3, 12, 13, 14), bg=15); HEAD = dict(DARK, align="left")
LIGHT = dict(ink=15, inkset=(12, 13, 14, 15), bg=1); LEFT = dict(LIGHT, align="left")
INFO = [((143, 4, 176, 13), "OK", LEFT), ((198, 4, 238, 13), "Cancel", LEFT)]      # "START:" and "B:" are English already
TEXTS = {0x6DF780: [(TAB, "Card Trade", DARK), *INFO, ((104, 19, 200, 29), "You give", HEAD)],
         0x6DFC30: [(TAB, "Card Trade", DARK), *INFO, ((8, 19, 104, 29), "You give", HEAD), ((126, 19, 222, 29), "You get", HEAD)],
         0x6E0C34: [((8, 3, 104, 13), "You give", HEAD), ((126, 3, 222, 13), "You get", HEAD),
                    ((8, 19, 104, 29), "You got", HEAD), ((126, 19, 222, 29), "You gave", HEAD)],
         0x6E00E0: [(TAB, "Deck Trade", DARK)],
         0x6E0590: [(TAB, "Deck Trade", DARK), ((16, 36, 88, 45), "You give", dict(ink=15, inkset=(15,), bg=13)),
                    ((16, 76, 88, 85), "You get", dict(ink=15, inkset=(15,), bg=13)), ((5, 96, 98, 116), "Check decks", LIGHT),
                    ((55, 120, 88, 129), "OK", LEFT), ((38, 132, 78, 141), "Cancel", LEFT)]}
class Canvas:
    def __init__(self, sheet, rom, m, h):
        self.e = list(struct.unpack_from("<%dH" % (30 * h), rom, m)); self.px = {}
        for i, e in enumerate(self.e):
            t = e & 0x3FF
            for y in range(8):
                for x in range(8):
                    xx, yy = 7 - x if e & 0x400 else x, 7 - y if e & 0x800 else y
                    self.px[i % 30 * 8 + x, i // 30 * 8 + y] = sheet.get(t % 32 * 8 + xx, t // 32 * 8 + yy) if t < sheet.nt else None
    def get(self, x, y): return self.px.get((x, y))
    def put(self, x, y, v): self.px[x, y] = v
def main():
    rom = bytearray(open(sys.argv[1], "rb").read()); addr = live_addr(rom, SHEET); s = Sheet(rom, addr); n0 = s.nt
    cv = {m: Canvas(s, rom, m, h) for m, h in MAPS.items()}; cells = {}
    for m in MAPS:
        for rect, text, style in TEXTS[m]:
            x0, y0, x1, y1 = rect
            textgfx.label(cv[m], rect, text, fonts=("thin", "tiny"), **style)
            for cy in range(y0 // 8, (y1 + 7) // 8):
                for cx in range(x0 // 8, (x1 + 7) // 8): cells[m, cy * 30 + cx] = None
    redrawn = {m + 2 * i for m, i in cells}
    kept = {struct.unpack_from("<H", rom, a)[0] & 0x3FF for a in range(FIRST, END, 2) if a not in redrawn}
    free = sorted({cv[m].e[i] & 0x3FF for m, i in cells} - kept) + list(range(s.nt, 512))
    tile = lambda t: bytes(s.data[32 * t:32 * t + 32])
    have = {tile(t): t for t in sorted(kept) if t < s.nt}
    s.data += bytes(32 * (512 - s.nt)); s.nt = 512; used = 0
    for m, i in cells:
        x0, y0 = i % 30 * 8, i // 30 * 8; c = cv[m]
        t = bytes(c.get(x0 + x, y0 + y) | c.get(x0 + x + 1, y0 + y) << 4 for y in range(8) for x in range(0, 8, 2))
        if t not in have:
            if used == len(free): raise SystemExit("trade screens: out of tiles")
            have[t] = n = free[used]; used += 1; s.data[32 * n:32 * n + 32] = t
        struct.pack_into("<H", rom, m + 2 * i, (c.e[i] & 0xF000) | have[t])
    print("trade screens: %d of %d freed tiles used, %s" % (used, len(free), store(rom, addr, bytes(s.data), s.clen)))
    open(sys.argv[1], "wb").write(rom)
if __name__ == "__main__": main()
