"""pstatus_gfx.py ROM    player status screen (My House -> Status; Duel Masters 2)
BG1 (64x32 map, two pages side by side), sheet LZ 0x6A9D8C (151 tiles; up to 512 fit below BG0's charblock), raw
32-wide maps 0x6AA2D4 (page 1: cards per set, player box) and 0x6AA914 (page 2: duel record). Labels share tiles
(だん in every set row, トー of トーナメント / トータル, ん / せ ..): MapView unshares them (copies appended).
  headers (dark ink 1/3/C/E on white F): カード, プレイヤー, デュエルせんせき, VSライバル (lower box)
  rows (white F/C/D/E on 1): 1だん..6だん, プロモ, トータル; トーナメントゆうしょう, VSライバル, つうしんたいせん, トータル
  units after the numbers: 回 (tournament wins) removed, 戦 / 勝 (duels / wins) -> Pld / Won
The numbers are written by the game with the digit tiles 0x4F-0x58, which the set rows also use (1だん = digit 1 +
だん): those cells get copies, the digits themselves stay."""
import sys, os
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
import textgfx
from textgfx import Sheet, MapView
from menu_gfx import store

SHEET = 0x6A9D8C
P1, P2 = 0x6AA2D4, 0x6AA914
HEAD = dict(ink=1, inkset=(1, 3, 12, 14), bg=15)
ROW = dict(ink=15, inkset=(12, 13, 14, 15), bg=1)
UNIT = dict(ink=15, inkset=(12, 13, 14, 15), bg=1, align="left")
LABELS = {
    P1: [((126, 9, 200, 21), "Cards", HEAD), ((14, 97, 100, 110), "Player", HEAD)]
        + [((128, 24 + 16 * k, 160, 32 + 16 * k), t, dict(ROW, align="left"))
           for k, t in enumerate(["Set 1", "Set 2", "Set 3", "Set 4", "Set 5", "Set 6", "Promo", "Total"])],
    P2: [((14, 9, 120, 21), "Duel Record", HEAD), ((78, 97, 160, 110), "Vs. Rival", HEAD),
         ((15, 24, 150, 32), "Tournament Wins", dict(ROW, align="left")),
         ((15, 40, 100, 48), "Vs. Rivals", dict(ROW, align="left")),
         ((15, 56, 100, 64), "Link Duels", dict(ROW, align="left")),
         ((15, 72, 100, 80), "Total", dict(ROW, align="left"))],
}
# units: the same tiles in every record row and in the lower box, so drawn straight into the tiles
DIGITS = range(0x4F, 0x59)       # 0-9 of the numbers; 1だん..6だん use 1-6 as their first cell
UNITS = [([0x8A, 0x8B], "Pld"), ([0x8C, 0x8D], "Won"), ([0x8E], "")]

def main():
    rom = bytearray(open(sys.argv[1], "rb").read())
    s = Sheet(rom, SHEET); n0 = s.nt
    for m, other in ((P1, P2), (P2, P1)):
        v = MapView(s, rom, m, w=32, h=20, maps=[(other, 32, 20)])
        for t in DIGITS: v.uses[t] += 2          # the game writes numbers with these tiles: never edit them in place
        for rect, text, st in LABELS[m]:
            v.unshare(rect)
            textgfx.label(v, rect, text, ink=st["ink"], inkset=st["inkset"], bg=st["bg"], fonts=("thin", "tiny"),
                          align=st.get("align", "left"))
    for tiles, text in UNITS:
        v = textgfx.TileGrid(s, [tiles])
        textgfx.label(v, (0, 0, 8 * len(tiles), 8), "", inkset=(12, 13, 14, 15), bg=1)
        textgfx.label(v, (2, 0, 8 * len(tiles), 8), text, ink=15, inkset=(12, 13, 14, 15), bg=1, fonts=("thin", "tiny"),
                      align="left", erase=False)
    if s.nt > 512: raise SystemExit("player status: %d tiles" % s.nt)
    print("player status: sheet %d -> %d tiles, %s" % (n0, s.nt, store(rom, SHEET, bytes(s.data), s.clen)))
    open(sys.argv[1], "wb").write(rom)

if __name__ == "__main__":
    main()
