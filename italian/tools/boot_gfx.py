"""boot_gfx.py ROM    copyright screen at power-on (Duel Masters 2)
BG0, sheet LZ 0x73AD80 (139 tiles), raw 30-wide map 0x714D40. Second line (rows 11-12): 創作・著作物 ©TAKARA
CO.,LTD.2004; the Japanese (x 0-73, white F on 1) -> "Produced by", right-aligned 3 px before the ©."""
import sys, os
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
import textgfx
from textgfx import Sheet, MapView
from menu_gfx import store

SHEET, MAP = 0x73AD80, 0x714D40
RECT = (0, 89, 74, 102)

def main():
    rom = bytearray(open(sys.argv[1], "rb").read())
    s = Sheet(rom, SHEET); n0 = s.nt
    v = MapView(s, rom, MAP, w=30, h=20)
    v.unshare(RECT)
    textgfx.label(v, RECT, "Prodotto da", ink=15, inkset=(15,), bg=1, fonts=("thin",), align="right")
    print("boot screen: sheet %d -> %d tiles, %s" % (n0, s.nt, store(rom, SHEET, bytes(s.data), s.clen)))
    open(sys.argv[1], "wb").write(rom)

if __name__ == "__main__":
    main()
