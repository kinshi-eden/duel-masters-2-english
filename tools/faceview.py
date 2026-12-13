"""faceview.py ROM OUT.png ID... - compose card pictures (table 0x6E6290, layout tools/cardface_layout.json) in colour"""
import sys, os, struct, json
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from montage import write_rgb
rom = open(sys.argv[1], "rb").read(); ids = [int(a) for a in sys.argv[3:]]
LAY = json.load(open(os.path.join(T, "cardface_layout.json")))
xs = [x for _, x, _ in LAY]; ys = [y for _, _, y in LAY]; X0, Y0 = min(xs), min(ys); W = max(xs) - X0 + 8; H = max(ys) - Y0 + 8
S = 2; out = [[(40, 40, 40)] * ((W + 4) * len(ids) * S) for _ in range(H * S)]
for n, cid in enumerate(ids):
    a, p = struct.unpack_from("<II", rom, 0x6E6290 + 8 * (cid - 1)); d = lz77(rom, a - 0x08000000)[0]
    pal = rom[p - 0x08000000:p - 0x08000000 + 512]
    for t, x, y in LAY:
        for yy in range(8):
            for xx in range(8):
                v = d[t * 32 + yy * 8 + xx] if t * 32 + 64 <= len(d) else 0
                c = struct.unpack_from("<H", pal, 2 * v)[0]
                col = ((c & 31) * 8, (c >> 5 & 31) * 8, (c >> 10 & 31) * 8)
                for i in range(S):
                    for j in range(S): out[(y - Y0 + yy) * S + i][((x - X0 + xx) + n * (W + 4)) * S + j] = col
write_rgb(sys.argv[2], len(out[0]), len(out), out)
