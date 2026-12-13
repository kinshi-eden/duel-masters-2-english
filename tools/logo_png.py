"""logo_png.py    read a replacement title logo picture (analysis/title/logo_en.png) for logo_gfx.py
The build runs under python -I without Pillow, so this is a small PNG reader (8-bit greyscale / RGB / RGBA / palette,
not interlaced). The picture is the logo at 240x95 (as tools extracted it to analysis/title/logo_jp.png) or a whole
multiple of that size (an upscaled edit: each block is reduced to its most common colour). Pixels with alpha < 128 are
transparent (colour 0); the others get the nearest colour of the logo's palette."""
import struct, zlib
from collections import Counter

W, H = 240, 95

def read_png(path):
    d = open(path, "rb").read()
    if d[:8] != b"\x89PNG\r\n\x1a\n": raise SystemExit("logo: %s is not a PNG" % path)
    p = 8; idat = b""; plte = None; trns = None
    while p < len(d):
        n, t = struct.unpack(">I4s", d[p:p + 8]); c = d[p + 8:p + 8 + n]; p += 12 + n
        if t == b"IHDR": w, h, bd, ct, _, _, il = struct.unpack(">IIBBBBB", c)
        elif t == b"PLTE": plte = [tuple(c[i:i + 3]) for i in range(0, len(c), 3)]
        elif t == b"tRNS": trns = c
        elif t == b"IDAT": idat += c
    if bd != 8 or il or ct not in (0, 2, 3, 4, 6):
        raise SystemExit("logo: %s: only 8-bit, not interlaced PNGs (this one: depth %d, type %d)" % (path, bd, ct))
    bpp = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ct]
    raw = zlib.decompress(idat); stride = w * bpp
    rows = []; prev = bytearray(stride); q = 0
    for y in range(h):
        f = raw[q]; line = bytearray(raw[q + 1:q + 1 + stride]); q += 1 + stride
        for i in range(stride):
            a = line[i - bpp] if i >= bpp else 0; b = prev[i]; c = prev[i - bpp] if i >= bpp else 0
            if f == 1: line[i] = (line[i] + a) & 255
            elif f == 2: line[i] = (line[i] + b) & 255
            elif f == 3: line[i] = (line[i] + (a + b) // 2) & 255
            elif f == 4:
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(line); prev = line
    def px(line, x):
        v = line[x * bpp:x * bpp + bpp]
        if ct == 0: return (v[0], v[0], v[0], 255)
        if ct == 4: return (v[0], v[0], v[0], v[1])
        if ct == 2: return (v[0], v[1], v[2], 255)
        if ct == 6: return tuple(v)
        r, g, b = plte[v[0]]
        return (r, g, b, trns[v[0]] if trns and v[0] < len(trns) else 255)
    return w, h, [[px(line, x) for x in range(w)] for line in rows]

def logo_indices(path, pal):
    """240x95 rows of palette indices (0 = transparent) from the picture"""
    w, h, img = read_png(path)
    if w % W or h % H or w // W != h // H:
        raise SystemExit("logo: %s is %dx%d; it must be %dx%d or a whole multiple of that" % (path, w, h, W, H))
    k = w // W
    rgb = [((c & 31) * 255 // 31, (c >> 5 & 31) * 255 // 31, (c >> 10 & 31) * 255 // 31) for c in pal]
    cache = {}
    def nearest(c):
        if c not in cache:
            cache[c] = min(range(1, 256), key=lambda i: sum((a - b) ** 2 for a, b in zip(rgb[i], c)))
        return cache[c]
    out = []
    for y in range(H):
        row = []
        for x in range(W):
            block = Counter(img[y * k + j][x * k + i] for j in range(k) for i in range(k))
            r, g, b, a = block.most_common(1)[0][0]
            row.append(0 if a < 128 else nearest((r, g, b)))
        out.append(row)
    return out
