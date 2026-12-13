"""fontroom.py DUMP... - where the list font (LZ 0x657E88) sits in VRAM in each RAM dump, and whether the 128 tiles
after it are empty and unreferenced by the BG maps"""
import sys, os, struct
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from vramview import layers, VOFF
rom = open(os.path.join(os.path.dirname(T), "dm2.gba"), "rb").read()
F = lz77(rom, 0x657E88)[0]; key = F[32:32 * 4]
for p in sys.argv[1:]:
    d = open(p, "rb").read(); V = d[VOFF:VOFF + 0x18000]
    i = V.find(key); locs = []
    while i >= 0 and i < 0x10000:
        if (i - 32) % 32 == 0: locs.append(i - 32)
        i = V.find(key, i + 1)
    out = []
    for base in locs:
        end = base + 0x2000; ext = V[end:end + 0x1000]
        empty = not any(ext)
        refs = 0
        for L in layers(d):
            if not L["on"]: continue
            for k in range(1024):
                e = struct.unpack_from("<H", V, L["sb"] + 2 * k)[0]; a = L["cb"] + (e & 0x3FF) * 32
                if end <= a < end + 0x1000: refs += 1
        sbs = sorted({L["sb"] for L in layers(d) if L["on"]})
        out.append("font at %04X: next 128 tiles %s, %d map refs, maps at %s" % (base, "empty" if empty else "USED", refs, [hex(s) for s in sbs]))
    print(os.path.basename(p), out or "font not loaded")
