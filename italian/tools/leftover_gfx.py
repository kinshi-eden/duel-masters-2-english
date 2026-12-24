"""leftover_gfx.py ROM    screens the other steps do not touch (Duel Masters 2)
  card viewers opened from a duel (grave from SELECT > My / Opp. Grave, deck search, evolution): sheets 0x6C0640 / 0x6C21E8 /
      0x6C3E48, 30x20 maps, 12x4 button strips, 4x1 header strips; the counter's あと / まい in the OBJ sheet 0x0F4CE8
  duel status title bars (SELECT in a duel): sheet 0x6CB9EC, ten 18x3 records from 0x6CD36C
  the same bars on the VS screen of the Arena duels (mode byte 0x02014B91 = 2): sheet 0x6B26F4, six records from 0x6B57D8
  link error title: sheet 0x6ED76C, map 0x71600C
  Duel Temple: sheet 0x6B5E84, map 0x6B7988 (title, 勝ち抜き N回), three 10x2 rule labels from 0x6B82E8
Every screen is composed, redrawn and cut into tiles again; the new tiles take the place of the ones only the Japanese used."""
import sys, os, struct
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
import textgfx, title_gfx
from textgfx import Sheet
from menu_gfx import store, live_addr

class Map:
    def __init__(self, s, rom, a, w, h):
        self.a, self.w, self.h = a, w, h; self.e = list(struct.unpack_from("<%dH" % (w * h), rom, a)); self.px = {}
        for i, e in enumerate(self.e):
            t = e & 0x3FF
            if t >= s.nt: continue
            for y in range(8):
                for x in range(8):
                    self.px[i % w * 8 + x, i // w * 8 + y] = s.get(t % 32 * 8 + (7 - x if e & 0x400 else x), t // 32 * 8 + (7 - y if e & 0x800 else y))
        self.old = dict(self.px)
    def get(self, x, y): return self.px.get((x, y))
    def put(self, x, y, v):
        if (x, y) in self.px: self.px[x, y] = v
    def cell(self, i, px): return bytes(px[i % self.w * 8 + x, i // self.w * 8 + y] | px[i % self.w * 8 + x + 1, i // self.w * 8 + y] << 4
                                        for y in range(8) for x in range(0, 8, 2))
def retile(rom, sheet, maps, draw, cap=512, spare=()):
    """maps: [(address, w, h)] = every map that uses the sheet; spare: tiles that nothing uses"""
    addr = live_addr(rom, sheet); s = Sheet(rom, addr); n0 = s.nt; ms = {a: Map(s, rom, a, w, h) for a, w, h in maps}
    draw(ms)
    new = [(m, i) for m in ms.values() for i, e in enumerate(m.e) if (e & 0x3FF) < s.nt and m.cell(i, m.px) != m.cell(i, m.old)]
    ns = {(m.a, i) for m, i in new}
    kept = {e & 0x3FF for m in ms.values() for i, e in enumerate(m.e) if (m.a, i) not in ns}
    free = sorted({m.e[i] & 0x3FF for m, i in new} - kept) + list(spare) + list(range(s.nt, cap)); have = {}; used = 0
    for m, i in new:
        t = m.cell(i, m.px)
        if t not in have:
            if used == len(free): raise SystemExit("0x%X: out of tiles" % sheet)
            n = free[used]; used += 1; have[t] = n
            while s.nt <= n: s.data += bytes(32); s.nt += 1
            s.data[32 * n:32 * n + 32] = t
        struct.pack_into("<H", rom, m.a + 2 * i, (m.e[i] & 0xF000) | have[t])
    print("0x%X: %d -> %d tiles, %s" % (sheet, n0, s.nt, store(rom, addr, bytes(s.data), s.clen)))

def bar(v, rect, text, out, dy=0, left=None):
    title_gfx.erase(v, rect, (15, 14, 13, out)); pts, w = title_gfx.mask(text); x0, y0, x1, y1 = rect
    if w > x1 - x0: raise SystemExit("%r: %d px (%d)" % (text, w, x1 - x0))
    tx = x0 + (x1 - x0 - w) // 2 if left is None else left; ty = 5 + dy
    for px, py in pts:
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                if (px + a, py + b) not in pts: v.put(tx + px + a, ty + py + b, out)
    for px, py in pts: v.put(tx + px, ty + py, 13 if py >= 8 else 15)

VIEW, PICK = ("Vedi carta", "Indietro"), ("Scegli", "OK")
def viewer(plate, m, strips, heads, words, head):
    def draw(ms):
        v = ms[m]
        for y in range(8, 25):                                    # name plate: the stripes over the kanji, then the word
            for x in (list(range(16, 38)) + list(range(58, 82)) if strips else range(8, 88)): v.put(x, y, int("33434445544434333"[y - 8]))
        pts, w = title_gfx.mask(plate); tx = (96 - w) // 2; ty = 9
        for px, py in pts:
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    if (px + a, py + b) not in pts: v.put(tx + px + a, ty + py + b, 2)
        for px, py in pts: v.put(tx + px, ty + py, 15)
        def buttons(c, y, pair):
            for rect, text in (((26, y + 3, 92, y + 14), pair[0]), ((26 if pair == VIEW else 34, y + 17, 92, y + 27), pair[1])):
                textgfx.label(c, rect, text, ink=15, inkset=(15, 2), ring=2, fonts=("thin",))
        buttons(v, 128, words)
        textgfx.label(v, (152, 1, 184, 8), head, ink=15, inkset=(15,), bg=11, fonts=("thin", "tiny"))
        if strips:
            for k, pair in enumerate((VIEW, PICK, PICK)): buttons(ms[strips], 32 * k, pair)
            for k, (t, ink) in enumerate((("Vedi", 15), ("Scegli", 8), ("Scambia", 15))):
                textgfx.label(ms[heads], (32 * k, 0, 32 * k + 32, 8), t, ink=ink, inkset=(15, 8), bg=11, fonts=("thin", "tiny"))
    return draw
STATUS = ["Duello libero", "Tempio Round 1", "Tempio Round 2", "Tempio Round 3", "Arena Round 1", "Arena Round 2", "Arena Round 3",
          "Arena Round 4", "Arena Semifin.", "Arena Finale"]

def main():
    rom = bytearray(open(sys.argv[1], "rb").read())
    A = [(0x6C1B20, 30, 20), (0x6C1FD0, 8, 1), (0x6C1FE0, 8, 1), (0x6C1FF0, 12, 12), (0x6C2110, 12, 1)]
    retile(rom, 0x6C0640, A, viewer("Cimitero", A[0][0], A[3][0], A[4][0], PICK, "Scambia"))
    A = [(0x6C3780, 30, 20), (0x6C3C30, 8, 1), (0x6C3C40, 8, 1), (0x6C3C50, 12, 12), (0x6C3D70, 12, 1)]
    retile(rom, 0x6C21E8, A, viewer("Mazzo", A[0][0], A[3][0], A[4][0], PICK, "Scambia"))
    retile(rom, 0x6C3E48, [(0x6C58F0, 30, 20), (0x6C5DA0, 8, 1)], viewer("Evoluzione", 0x6C58F0, None, None, VIEW, "Vedi"))
    def status(ms):
        for k, t in enumerate(STATUS): bar(ms[0x6CD36C + 108 * k], (13, 4, 131, 18), t, 1, 1)
    retile(rom, 0x6CB9EC, [(0x6CCE7C, 30, 20), (0x6CD32C, 8, 4)] + [(0x6CD36C + 108 * k, 18, 3) for k in range(10)], status)
    def rounds(ms):      # "Arena" at the same x in all six (like the Japanese), so that they share its tiles
        for k, t in enumerate(STATUS[4:]): bar(ms[0x6B57D8 + 108 * k], (13, 4, 131, 18), t, 2, 1, 22)
    retile(rom, 0x6B26F4, [(0x6B4A04, 30, 20), (0x6B4EB4, 30, 20)] + [(0x6B5364 + 60 * k, 15, 2) for k in range(19)] +
           [(0x6B57D8 + 108 * k, 18, 3) for k in range(6)], rounds, spare=range(487, 512))      # empty in the sheet, on no layer
    retile(rom, 0x6ED76C, [(0x71600C, 30, 20)], lambda ms: bar(ms[0x71600C], (12, 4, 88, 18), "Errore link", 5, 1))
    def temple(ms):
        v = ms[0x6B7988]; bar(v, (13, 4, 100, 18), "Tempio", 2, 1)
        for y in range(96, 112):
            for x in range(144, 232):
                if v.get(x, y): v.put(x, y, 0)
        def word(c, x, y, t):
            pts, w = title_gfx.mask(t)
            if x + w >= 8 * c.w and " " in t:      # one pixel too wide for the outline: a narrower space
                k = title_gfx.mask(t[:t.index(" ")])[1]; pts = {(px - (px > k), py) for px, py in pts}
            for px, py in pts:
                for a in (-1, 0, 1):
                    for b in (-1, 0, 1):
                        if (px + a, py + b) not in pts: c.put(x + px + a, y + py + b, 2)
            for px, py in pts: c.put(x + px, y + py, 14)
        word(v, 146, 99, "Vittorie")
        for k, t in enumerate(("Highlander", "Full Common", "Solo Set 6")):
            c = ms[0x6B82E8 + 40 * k]
            for q in c.px: c.px[q] = 0
            word(c, 1, 3, t)
    retile(rom, 0x6B5E84, [(0x6B74D8, 30, 20), (0x6B7988, 30, 20), (0x6B7E38, 30, 20)] + [(0x6B82E8 + 40 * k, 10, 2) for k in range(3)] +
           [(0x6B8360, 10, 2)], temple)
    # the viewers' counter あと N まい (sprites): あと emptied, まい (three sprite pieces) -> "left"
    from objtext_gfx import Comp, LEFT
    a = live_addr(rom, 0x0F4CE8); s = Sheet(rom, a)
    textgfx.label(Comp(s, [(0, 0, (24, 16, 56, 24))]), (0, 0, 32, 8), "", **LEFT)
    textgfx.label(Comp(s, [(0, 0, (56, 9, 72, 16)), (0, 7, (8, 16, 24, 24)), (16, 0, (72, 1, 80, 16))]), (5, 0, 24, 11), "rim.", **LEFT)
    print("counter: %s" % store(rom, a, bytes(s.data), s.clen))
    open(sys.argv[1], "wb").write(rom)
if __name__ == "__main__": main()
