"""findtitle.py DUMP.bin [BG] [SB] - find the ROM copies of the title-bar tilemap (rows 0-2, BG1) seen in a RAM dump"""
import sys, struct
from vramview import layers, VOFF
d = open(sys.argv[1], "rb").read(); V = d[VOFF:]
bg = int(sys.argv[2]) if len(sys.argv) > 2 else 1
L = layers(d)[bg]; sb = L["sb"]
rom = open(__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__))), "dm2.gba"), "rb").read()
rows = [[struct.unpack_from("<H", V, sb + 2 * (r * 32 + i))[0] for i in range(22)] for r in range(3)]
n = max([i for r in rows for i, e in enumerate(r) if e] + [0]) + 1
for palfix in (8, 0):
    rb = [struct.pack("<%dH" % n, *[(e & 0xFFF) | ((((e >> 12) - palfix) & 15) << 12) for e in r[:n]]) for r in rows]
    i = rom.find(rb[0]); out = []
    while i >= 0:
        for stride in range(2 * n, 2 * 64, 2):
            if rom[i + stride:i + stride + len(rb[1])] == rb[1] and rom[i + 2 * stride:i + 2 * stride + len(rb[2])] == rb[2]:
                out.append((hex(i), stride // 2)); break
        i = rom.find(rb[0], i + 1)
    print("cb %X width %d palette-%d:" % (L["cb"], n, palfix), out)
