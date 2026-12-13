"""bgview.py DUMP.bin BG X0 Y0 W H OUT.png [SCALE] - render a tile region (tile units) of a 4bpp BG layer from a RAM
dump in its real colours (palette from the dump), plus a second copy with the tile numbers listed in the console"""
import sys, os, struct
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from vramview import layers, VOFF
from montage import write_rgb
d = open(sys.argv[1], "rb").read(); bg = int(sys.argv[2]); x0, y0, w, h = map(int, sys.argv[3:7]); out = sys.argv[7]
S = int(sys.argv[8]) if len(sys.argv) > 8 else 3
L = layers(d)[bg]; V = d[VOFF:VOFF + 0x18000]; P = d[VOFF + 0x18000:VOFF + 0x18400]
def rgb(i):
    c = struct.unpack_from("<H", P, 2 * i)[0]; return ((c & 31) * 8, (c >> 5 & 31) * 8, (c >> 10 & 31) * 8)
img = [[(255, 0, 255)] * (w * 8 * S) for _ in range(h * 8 * S)]
for ty in range(h):
    row = []
    for tx in range(w):
        e = struct.unpack_from("<H", V, L["sb"] + 2 * ((y0 + ty) * 32 + x0 + tx))[0]; t = e & 0x3FF; pal = e >> 12
        hf, vf = e >> 10 & 1, e >> 11 & 1; row.append("%03X%s" % (t, "h" if hf else "") )
        for y in range(8):
            for x in range(8):
                sx, sy = (7 - x if hf else x), (7 - y if vf else y)
                b = V[L["cb"] + t * 32 + sy * 4 + sx // 2]; v = (b >> 4) if sx & 1 else b & 15
                c = rgb(pal * 16 + v) if v else (255, 0, 255)
                for a in range(S):
                    for bb in range(S): img[(ty * 8 + y) * S + a][(tx * 8 + x) * S + bb] = c
    print(ty + y0, " ".join(row))
write_rgb(out, w * 8 * S, h * 8 * S, img)
