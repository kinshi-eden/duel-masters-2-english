"""listfont_gfx.py ROM | --pool OUT.bin    the list font 0x657E88 (Duel Masters 2)
--pool OUT.bin: writes the slot tiles for the run-time card names (vwf.asm list_row): 11 slots x 12 tiles, the font's
  kana tiles 0x0B-0x9C except 0x7F 0x40 0x2D 0x38 (じゅもん on the spell rows). Run before armips.
ROM: redraws じゅもん (tiles 0x7F 0x40 0x2D 0x38, row 1 of every spell's list record) as SPELL and 枚 (tile 0xCD, after
  the copy counts) as a small x, thin font, ink 15 on the font's background 2."""
import sys, os
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from textgfx import Sheet
from menu_gfx import store
from build_font_vwf8 import F as THIN

FONT = 0x657E88
SPELL_TILES = [0x7F, 0x40, 0x2D, 0x38]
COUNT = 0xCD

def pool():
    p = [t for t in range(0x0B, 0x9D) if t not in SPELL_TILES][:132]
    assert len(p) == 132
    return bytes(p)

def put(s, t, x, y, v): s.put((t % 32) * 8 + x, (t // 32) * 8 + y, v)

def main():
    if sys.argv[1] == "--pool":
        open(sys.argv[2], "wb").write(pool()); return
    rom = bytearray(open(sys.argv[1], "rb").read())
    s = Sheet(rom, FONT)
    for t in SPELL_TILES + [COUNT]:
        for y in range(8):
            for x in range(8): put(s, t, x, y, 2)
    x = 2
    for c in "MAGIA":
        g = THIN[c]
        for yy, row in enumerate(g):
            for xx, cc in enumerate(row):
                if cc == '#':
                    X = x + xx; put(s, SPELL_TILES[X // 8], X % 8, yy + 1, 15)
        x += max(len(r) for r in g) + 1
    for yy, row in enumerate(["...", "...", "#.#", ".#.", "#.#"]):         # x, bottom aligned like the digits
        for xx, cc in enumerate(row):
            if cc == '#': put(s, COUNT, xx + 1, yy + 2, 15)
    print("list font: SPELL, x; %s" % store(rom, FONT, bytes(s.data), s.clen))
    open(sys.argv[1], "wb").write(rom)

if __name__ == "__main__":
    main()
