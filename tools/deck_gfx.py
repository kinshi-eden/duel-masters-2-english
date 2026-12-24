"""deck_gfx.py ROM [--png DIR]    deck screens' BG text (Duel Masters 2)
Sheet LZ 0x653308 (409 tiles, the deck menu / tune / select screens; up to 512 tiles fit below the next charblock):
  title tab (rows 0-1 of four raw 30-wide maps; dark ink 1/3/C/E on white F, text x 16-90, y 3-10):
    0x655678, 0x657922 デッキメニュー -> Deck Menu; 0x654868 デッキチューン -> Deck Tune; 0x6551C8 デッキバランス ->
    Deck Balance; 0x654D18 ファイル (deck tune > File, shorter tab) -> File; 0x657E3A (11x2 strip) デッキコピー -> Copy Deck. デッキ (tiles 0xEA-0xEF / 0x10A-0x10F) is shared by all of them: each map gets its own copies.
  own sheets, same tab style: deck library (0x69780C, map 0x697F58) デッキライブラリ -> Deck Library; deck select
  before a duel (0x6DACC0, map 0x6DB4D4) デッキセレクト -> Deck Select
  balance screen labels トータル / クリーチャー / じゅもん (tiles 0xCB-0xD7, 0x191) -> Total / Creature / Spell
  枚 after the deck boxes' card counts (tile 0xAA, "40枚"): blanked (the counts stand alone, as on the status screen)."""
import sys, os
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
import textgfx
from textgfx import Sheet, MapView
from menu_gfx import store, live_addr

SHEET = 0x653308
RECT = (14, 2, 94, 12)
TITLES = [(0x655678, "Deck Menu", RECT, 30), (0x657922, "Deck Menu", RECT, 30), (0x654868, "Deck Tune", RECT, 30),
          (0x6551C8, "Deck Balance", RECT, 30), (0x654D18, "File", (8, 2, 76, 12), 30),      # file screen: a shorter tab
          # Copy Deck (choosing the target case): an 11 x 2 strip that the game writes over the title rows, デッキコピー
          (0x657E3A, "Copy Deck", (14, 2, 86, 12), 11)]
# second copies of two titles (same entries in the Japanese ROM): (30-wide map, copy, its width)
COPIES = [(0x6551C8, 0x657604, 13),       # the balance screen draws its left panel from this 13-wide map
          (0x655678, 0x657E0E, 11)]       # 11 x 2 strip: the title written back when Copy Deck ends
INKS = (1, 3, 12, 14)
UNIT = 0xAA
UNIT_SHEETS = [0x6DACC0, 0x6DE624]      # deck select before a duel, and another deck screen sheet
# deck balance screen (map 0x6551C8 rows 2-4): the counts' labels, white ink F (antialias C-E) on 1
LABELS = [([0xCB, 0xCC, 0xCD, 0xCE], "Total"), ([0xCF, 0xD0, 0xD1, 0xD2, 0xD3], "Creature"),
          ([0xD4, 0xD5, 0xD6, 0xD7, 0x191], "Spell")]

# screens with their own sheet and the same title tab: (sheet, map, English, text rect)
OWN_TITLES = [(0x69780C, 0x697F58, "Deck Library", (8, 2, 94, 12)),      # its Japanese starts at x 9
              (0x6DACC0, 0x6DB4D4, "Deck Select", (4, 2, 76, 12))]       # deck select before a duel (narrow tab)

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    rom = bytearray(open(args[0], "rb").read())
    s = Sheet(rom, SHEET); n0 = s.nt
    MAI = bytes(s.data[UNIT * 32:UNIT * 32 + 32])      # the Japanese 枚 tile, before it is blanked
    for m, text, rect, w in TITLES:
        others = [(a, aw, 2) for a, _, _, aw in TITLES if a != m]
        v = MapView(s, rom, m, w=w, h=2, maps=others)
        v.unshare(rect)
        textgfx.label(v, rect, text, ink=1, inkset=INKS, bg=15, fonts=("thin", "tiny"))
    for src, dst, dw in COPIES:
        for r in (0, 1): rom[dst + 2 * dw * r:dst + 2 * dw * (r + 1)] = rom[src + 60 * r:src + 60 * r + 2 * dw]
    for sh, m, text, rect in OWN_TITLES:
        ls = Sheet(rom, sh); v = MapView(ls, rom, m, w=30, h=2)
        v.unshare(rect); textgfx.label(v, rect, text, ink=1, inkset=INKS, bg=15, fonts=("thin", "tiny"))
        print("%s title: %s" % (text, store(rom, sh, bytes(ls.data), ls.clen)))
    for tiles, text in LABELS:
        v = textgfx.TileGrid(s, [tiles])
        textgfx.label(v, (3, 0, 8 * len(tiles), 8), text, ink=15, inkset=(12, 13, 14, 15), bg=1, fonts=("thin", "tiny"),
                      align="left")
    t = UNIT
    bg = 1
    for y in range(8):
        for x in range(8): s.put((t % 32) * 8 + x, (t // 32) * 8 + y, bg)
    if s.nt > 512: raise SystemExit("deck sheet: %d tiles (512 fit)" % s.nt)
    for sh in UNIT_SHEETS:                 # other deck screens' sheets carry the same 枚 tile at the same index
        o = Sheet(rom, live_addr(rom, sh))
        assert bytes(o.data[UNIT * 32:UNIT * 32 + 32]) in (MAI, bytes([0x11]) * 32), "0x%X: tile 0x%X is not the unit tile" % (sh, UNIT)
        for y in range(8):
            for x in range(8): o.put((UNIT % 32) * 8 + x, (UNIT // 32) * 8 + y, 1)
        print("unit tile blanked in 0x%X: %s" % (sh, store(rom, live_addr(rom, sh), bytes(o.data), o.clen)))
    print("deck screens: sheet %d -> %d tiles, %s" % (n0, s.nt, store(rom, SHEET, bytes(s.data), s.clen)))
    open(args[0], "wb").write(rom)

if __name__ == "__main__":
    main()
