"""logo_fit.py [BX BY]    (not a build step; needs Pillow and numpy) analysis/title/logo_user.webp -> logo_en.png
The English title logo was drawn by the user as an enlarged picture (1944x809, magenta background) of the whole logo.
It lines up with the game's 240x95 logo at scale 8.1, offset (0, -2) (found by matching the DUEL MASTERS 2 part).
Pixels from x BX / y BY on (default 108, 63: the subtitle plate) are taken from it: transparent where most of the
8.1x8.1 block is magenta, else the median colour of the block's other pixels; everything else is logo_base.png (the
original logo without the Japanese lines). logo_gfx.py then maps the result to the logo's palette."""
import sys, numpy as np
from PIL import Image
S, OX, OY = 8.1, 0.0, -2.0
BX, BY = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (108, 63)
u = np.array(Image.open("analysis/title/logo_user.webp").convert("RGB")).astype(float)
mag = (u[..., 0] > 180) & (u[..., 2] > 180) & (u[..., 1] < 110)
base = np.array(Image.open("analysis/title/logo_base.png").convert("RGBA"))
mask = np.array(Image.open("analysis/title/logo_drawable_mask.png"))
out = base.copy(); lost = 0
for y in range(95):
    for x in range(240):
        if x < BX or y < BY: continue
        x0, x1 = int(OX + x * S), int(OX + (x + 1) * S); y0, y1 = int(OY + y * S), int(OY + (y + 1) * S)
        y0 = max(y0, 0); y1 = min(y1, u.shape[0])
        if y1 <= y0: out[y, x] = 0; continue
        m = mag[y0:y1, x0:x1]; blk = u[y0:y1, x0:x1]
        if (~m).mean() < 0.5: out[y, x] = 0; continue
        c = np.median(blk[~m], axis=0)
        out[y, x] = list(c.astype(int)) + [255]
        if not mask[y, x]: lost += 1
print("box from", BX, BY, "pixels outside tiles:", lost)
Image.fromarray(out).save("analysis/title/logo_en.png")
Image.fromarray(out).resize((960, 380), Image.NEAREST).save("analysis/title/logo_en_4x.png")
