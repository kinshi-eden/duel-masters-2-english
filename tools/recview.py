"""recview.py SHEET RECADDR NREC OUT.png [W H] - render NREC tilemap records (W x H u16 entries each, default 12x2)
that use tiles of the 4bpp LZ sheet SHEET; colour = palette index (gfxinspect colours), scale 3"""
import sys, os, struct
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from montage import write_rgb
from gfxinspect import PAL
rom = open(os.path.join(os.path.dirname(T), "dm2.gba"), "rb").read()
sh = int(sys.argv[1], 16); ra = int(sys.argv[2], 16); n = int(sys.argv[3]); out = sys.argv[4]
W, H = (int(sys.argv[5]), int(sys.argv[6])) if len(sys.argv) > 6 else (12, 2)
d = lz77(rom, sh)[0]; S = 3
img = [[(30, 30, 60)] * (W * 8 * S) for _ in range(n * (H * 8 + 2) * S)]
for r in range(n):
    for ty in range(H):
        for tx in range(W):
            e = struct.unpack_from("<H", rom, ra + 2 * ((r * H + ty) * W + tx))[0]; t = e & 0x3FF
            hf, vf = e >> 10 & 1, e >> 11 & 1
            for y in range(8):
                for x in range(8):
                    sx, sy = (7 - x if hf else x), (7 - y if vf else y)
                    o = t * 32 + sy * 4 + sx // 2
                    v = (d[o] >> (4 * (sx & 1))) & 15 if o < len(d) else 0
                    for a in range(S):
                        for b in range(S):
                            img[(r * (H * 8 + 2) + ty * 8 + y) * S + a][(tx * 8 + x) * S + b] = PAL[v]
write_rgb(out, W * 8 * S, len(img), img)
