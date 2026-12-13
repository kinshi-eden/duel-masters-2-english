"""findrecs.py - find side-menu label records (12x2 u16 tilemap entries, a highlighted copy with palette bit 0x1000
followed by the normal copy) in the data around each menu sheet of the asset table 0x6E7488 (sheet, palette)."""
import sys, os, struct, json
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
rom = open(os.path.join(os.path.dirname(T), "dm2.gba"), "rb").read()
from lzscan import lz77
def u16s(a, n): return list(struct.unpack_from("<%dH" % n, rom, a))
res = {}
for k in range(7):
    sheet, pal = struct.unpack_from("<2I", rom, 0x6E7488 + 8 * k); sheet -= 0x08000000; pal -= 0x08000000
    nt = len(lz77(rom, sheet)[0]) // 32
    lo, hi = pal, sheet + 0x3000
    found = []
    a = lo
    while a < hi:
        h = u16s(a, 24); n = u16s(a + 48, 24)
        if all(e & 0xEC00 in (0, 0x1000) for e in h) and any(e & 0x3FF for e in h) and \
           all((x & 0x3FF) == (y & 0x3FF) for x, y in zip(h, n)) and any(x & 0x1000 for x in h) and not any(y & 0x1000 for y in n) \
           and max(e & 0x3FF for e in h) < nt:
            found.append(a); a += 96
        else: a += 2
    res[hex(sheet)] = [hex(x) for x in found]
    print(hex(sheet), "pal", hex(pal), "tiles", nt, "records", [hex(x) for x in found])
