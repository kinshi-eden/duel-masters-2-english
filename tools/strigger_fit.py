"""strigger_fit.py [SRC]    the user's shield trigger drawing -> analysis/strigger/strigger_en.png (Pillow; run by hand)
SRC (default analysis/strigger/strigger_user.webp, 1536x1024, transparent background): SHIELD TRIGGER over
ACTIVATED!. Each line is cut out by its rows (the specks between the lines stay out), both are scaled by one
factor so that ACTIVATED! is 32 px tall (the height of a sprite row), and they are placed on the 240x160 screen in
the two rows of five 32x32 pieces that strigger_gfx.py lays out (x 40-199; SHIELD TRIGGER centred in y 44-75,
ACTIVATED! in y 80-111). Alpha below 128 becomes transparent; strigger_gfx.py maps the colours to the banner's
palette at the next build."""
import sys, os
from PIL import Image
T = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(T, "..", "analysis", "strigger")
ROW_X, ROW_W, ROWS = 40, 160, (44, 80)       # the layout of strigger_gfx.LAYOUT

def lines(im, gap=20):
    """row ranges of the drawing (rows with more than `gap` opaque pixels), and each range's x extent"""
    W, H = im.size; a = im.getchannel("A").load(); segs = []; cur = None
    for y in range(H + 1):
        n = sum(1 for x in range(0, W, 2) if a[x, y] > 128) * 2 if y < H else 0
        if n > gap and cur is None: cur = y
        if n <= gap and cur is not None: segs.append((cur, y)); cur = None
    out = []
    for y0, y1 in segs:
        xs = [x for x in range(W) if any(a[x, y] > 128 for y in range(y0, y1, 2))]
        out.append((xs[0], y0, xs[-1] + 1, y1))
    return out

def main():
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(D, "strigger_user.webp")
    im = Image.open(src).convert("RGBA")
    boxes = lines(im)
    assert len(boxes) == 2, boxes
    s = min(32 / (boxes[1][3] - boxes[1][1]), ROW_W / max(b[2] - b[0] for b in boxes))
    out = Image.new("RGBA", (240, 160), (0, 0, 0, 0))
    for (x0, y0, x1, y1), ry in zip(boxes, ROWS):
        w, h = round((x1 - x0) * s), round((y1 - y0) * s)
        part = im.crop((x0, y0, x1, y1)).resize((w, h), Image.LANCZOS)
        a = part.getchannel("A").point(lambda v: 255 if v >= 128 else 0); part.putalpha(a)
        out.paste(part, (ROW_X + (ROW_W - w) // 2, ry + (32 - h) // 2), part)
    dst = os.path.join(D, "strigger_en.png"); out.save(dst)
    out.resize((960, 640), Image.NEAREST).save(os.path.join(D, "strigger_en_4x.png"))
    print("%s: lines %s, scale %.4f -> %s" % (os.path.basename(src), boxes, s, dst))

if __name__ == "__main__":
    main()
