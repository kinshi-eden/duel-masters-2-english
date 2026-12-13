"""crop.py IN.png OUT.png X0 Y0 X1 Y1 [SCALE]    cut a rectangle out of a screenshot and enlarge it (pixel copies)"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "Duel Masters 3", "tools"))
from montage import read_png, write_rgb
w, h, px = None, None, None
img = read_png(sys.argv[1])
x0, y0, x1, y1 = map(int, sys.argv[3:7]); S = int(sys.argv[7]) if len(sys.argv) > 7 else 4
rows = img[2] if isinstance(img, tuple) else img
def pix(x, y):
    r = rows[y]
    if isinstance(r[0], (tuple, list)): return tuple(r[x][:3])
    return tuple(r[3 * x:3 * x + 3])
write_rgb(sys.argv[2], (x1 - x0) * S, (y1 - y0) * S, [[pix(x0 + x // S, y0 + y // S) for x in range((x1 - x0) * S)] for y in range((y1 - y0) * S)])
