"""oamdump.py DUMP.bin [MINTILE MAXTILE] - list the visible OAM entries of an emu 'ram' dump (2D sheet coordinates)"""
import sys, struct
SZ = {(0,0):(8,8),(0,1):(16,16),(0,2):(32,32),(0,3):(64,64),(1,0):(16,8),(1,1):(32,8),(1,2):(32,16),(1,3):(64,32),
      (2,0):(8,16),(2,1):(8,32),(2,2):(16,32),(2,3):(32,64)}
def entries(path, lo=0, hi=1024):
    d = open(path, "rb").read(); O = 0x48000 + 0x18000 + 0x400 + 0x60; out = []
    for i in range(128):
        a0, a1, a2 = struct.unpack_from("<3H", d, O + 8 * i)
        if (a0 >> 8) & 3 == 2: continue
        t = a2 & 0x3FF
        if not lo <= t < hi: continue
        w, h = SZ[(a0 >> 14, a1 >> 14)]
        x = a1 & 511; x = x - 512 if x >= 256 else x
        y = a0 & 255; y = y - 256 if y >= 160 else y
        out.append(dict(i=i, x=x, y=y, w=w, h=h, t=t, sx=(t % 32) * 8, sy=(t // 32) * 8, pal=a2 >> 12, hf=(a1 >> 12) & 1, vf=(a1 >> 13) & 1))
    return out
if __name__ == "__main__":
    lo, hi = (int(sys.argv[2], 0), int(sys.argv[3], 0)) if len(sys.argv) > 3 else (0, 1024)
    for e in sorted(entries(sys.argv[1], lo, hi), key=lambda e: (e["y"], e["x"])):
        print("x%4d y%4d %2dx%2d tile %3d sheet (%3d,%3d) pal %d%s" % (e["x"], e["y"], e["w"], e["h"], e["t"], e["sx"], e["sy"], e["pal"], " H" if e["hf"] else ""))
