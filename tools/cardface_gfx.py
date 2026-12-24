"""cardface_gfx.py ROM [--preview N]   English names on the big card pictures (Duel Masters 2)
Ported from the Duel Masters 3 project (tools/cardface_gfx.py there, which also handles the 300 Duel Masters 2
pictures DM3 imports). Each card picture is an 8bpp LZ image (16 KB, loaded at OBJ tile 0, 2D mapping) listed in the
asset table 0x6E6290 as (image, palette) pairs; pair j belongs to card j+1 (500 pairs). The Japanese name is painted
dark into the light bar at the top; it is replaced by the empty bar of the card's civilization and bar style
(bar_templates(), rebuilt from the original pictures; a picture that fits none gets a column-by-column refill) and
the English short name (bank 1376BC / 1383E8 of script_en/, the hand-bar names) in the bar's darkest colour.
tools/cardface_layout.json: (OBJ tile unit, screen x, screen y) of every 8x8 cell (from a DM3 dump; DM2 draws its
pictures with the same layout)."""
import sys, os, struct, json, re
T = os.path.dirname(os.path.abspath(__file__)); B = os.path.dirname(T); sys.path.insert(0, T)
from lzscan import lz77
from gfxcore import compress, find_free, jp_rom

TABLE = 0x6E6290; NPAIRS = 500      # the table ends where the panel asset table 0x6E7230 starts
DB = 0x15CBCC                       # card database, 28 bytes per card id (byte 0 = civilization)
BAR_X0, BAR_X1, BAR_Y0, BAR_Y1 = 14, 102, 6, 22     # card-relative pixels (card left = screen x 128)
TXT_X0, TXT_X1 = 17, 96
FONT = open(os.path.join(B, "build", "en_font.bin"), "rb").read()
WID = {int(k, 16): v for k, v in json.load(open(os.path.join(B, "build", "en_widths.json"))).items()}
LAY = json.load(open(os.path.join(T, "cardface_layout.json")))
SHARED = {t for t in set(t for t, _, _ in LAY) if sum(1 for u, _, _ in LAY if u == t) > 1}

def load_names():
    """English short names by card id (script_en/, made by merge.py)"""
    HDR = re.compile(r"^#### ([0-9A-F]{6}):(\d{3}) .*\n((?:(?!#### ).*\n?)*)", re.M)
    out = []
    for b in ("1376BC", "1383E8"):
        out += [m.group(3).rstrip("\n").strip("　 ") for m in HDR.finditer(open(os.path.join(B, "script_en", "bank_%s.txt" % b), encoding="utf-8").read())]
    return out
# names too long for the 80-px bar even in the thin font
FACE_SHORT = {"Screaming Sunburst": "Screaming Sunbrst", "Invincible Technology": "Invincible Tech",
              "Invincible Cataclysm": "Invinc. Cataclysm", "Rikabu's Screwdriver": "Rikabu's Driver",
              "Cutthroat Skyterror": "Cutthroat Skyterr.", "Cantankerous Giant": "Cantankerous Gnt",
              "Astronaut Skyterror": "Astronaut Skyterr.", "Freezing Icehammer": "Freezing Ice.",
              "Stratosphere Giant": "Stratosph. Giant", "Mirror Force Dragon": "Mirror Force Drgn"}

class Card:
    def __init__(self, data):
        self.d = data; self.cell = {}
        self.ops = {}                # byte offset -> what was written there: ("ink",) the name's colour, ("col", c)
                                     # the palette entry nearest to the 15-bit colour c, ("raw",) a colour of the picture
        for t, x, y in LAY: self.cell[(x - 128) // 8, y // 8] = t
    def off(self, x, y):
        t = self.cell.get((x // 8, y // 8))
        return None if t is None else t * 32 + (y % 8) * 8 + x % 8
    def get(self, x, y):
        o = self.off(x, y); return None if o is None else self.d[o]
    def put(self, x, y, v, what=("raw",)):
        if self.cell.get((x // 8, y // 8)) in SHARED: return
        o = self.off(x, y)
        if o is not None: self.d[o] = v; self.ops[o] = what

def lum(pal, i):
    c = struct.unpack_from("<H", pal, 2 * i)[0]
    return (c & 31) * 3 + (c >> 5 & 31) * 6 + (c >> 10 & 31)

BAR_FIT = 0.8; STATS = {}; _TPL = []
LAST = {}                            # of the last process() call: "ops" (Card.ops) and "ink" (the name's palette index)
_PALRGB = {}                         # palette -> the (r, g, b) of its entries 1-255
def nearest_index(pal, k):
    """palette entry 1-255 of a 512-byte palette nearest to the 15-bit colour k (ties: the lowest index). The
    patcher page has the same function (make_patcher_html.py nearestIndex)."""
    pal = bytes(pal[:512]); r, g, b = k & 31, k >> 5 & 31, k >> 10 & 31
    if pal not in _PALRGB: _PALRGB[pal] = [(c & 31, c >> 5 & 31, c >> 10 & 31) for c in struct.unpack("<256H", pal)[1:]]
    dist = [abs(x - r) + abs(y - g) + abs(z - b) for x, y, z in _PALRGB[pal]]
    return dist.index(min(dist)) + 1
TPL_AREA = [(x, y) for y in range(2, BAR_Y1) for x in range(12, 104)]
def bar_templates():
    """Clean name bars: [{(x, y): 15-bit colour}], the bar of a card picture without a name.
    The frame of a picture is the same for all cards of a civilization and bar style (two styles each: the plain
    bar and the one with the arched picture window); only the name differs. Built from the original ROM's
    pictures (cards 1-695 with a picture of their own):
      - per civilization (card DB) the pictures are grouped by style: the most common colour of every pixel gives
        the bar of the largest style, the pictures that match it (>= 62 % of the pixels; pictures of another style
        match ~25 %) form the group, and the same is repeated with the rest
      - per group and pixel, the name covers the pixel only in some pictures and is dark: the most common colour
        among the lighter two thirds of the pictures is the bar"""
    if _TPL: return _TPL
    import collections
    jp = jp_rom()
    users = collections.Counter(struct.unpack_from("<I", jp, TABLE + 8 * k)[0] for k in range(NPAIRS))
    civs = collections.defaultdict(list)
    for i in range(1, NPAIRS + 1):
        a, p = struct.unpack_from("<II", jp, TABLE + 8 * (i - 1))
        if users[a] != 1: continue
        r = lz77(jp, a - 0x08000000)
        if not r or len(r[0]) != 16384: continue
        c = Card(r[0]); pal = jp[p - 0x08000000:p - 0x08000000 + 512]
        civs[jp[DB + 28 * i]].append({q: struct.unpack_from("<H", pal, 2 * c.get(*q))[0] & 0x7FFF for q in TPL_AREA})
    def lum15(k): return (k & 31) * 3 + (k >> 5 & 31) * 6 + (k >> 10 & 31)
    def common(vals): n = collections.Counter(vals); return min(n, key=lambda k: (-n[k], k))
    for civ in sorted(civs):
        rest = civs[civ]
        while len(rest) >= 3:
            mem = rest
            for _ in range(4):
                t = {q: common(c[q] for c in mem) for q in TPL_AREA}
                new = [c for c in rest if sum(1 for q in TPL_AREA if c[q] == t[q]) >= 0.62 * len(TPL_AREA)]
                if len(new) == len(mem) or not new: break
                mem = new
            if len(new) < 3: break
            _TPL.append({q: common(sorted((c[q] for c in new), key=lum15, reverse=True)[:max(3, len(new) * 2 // 3)]) for q in TPL_AREA})
            rest = [c for c in rest if not any(c is m for m in new)]
    return _TPL

def process(rom, j, name):
    img = struct.unpack_from("<I", rom, TABLE + 8 * j)[0] - 0x08000000
    palp = struct.unpack_from("<I", rom, TABLE + 8 * j + 4)[0] - 0x08000000
    r = lz77(bytes(rom), img)
    if not r or len(r[0]) != 16384: return None
    data, clen = bytearray(r[0]), r[1]
    pal = rom[palp:palp + 512]
    c = Card(data)
    # text = clearly dark pixels inside the bar (the bar itself is light)
    px = [(x, y, c.get(x, y)) for y in range(BAR_Y0, BAR_Y1) for x in range(BAR_X0, BAR_X1)]
    px = [p for p in px if p[2] is not None]
    if not px: return None
    lums = sorted(lum(pal, v) for _, _, v in px)
    light = lums[len(lums) * 3 // 4]
    dark = [(x, y, v) for x, y, v in px if lum(pal, v) < light * 0.55]
    if len(dark) < 8: return None
    ink = min((v for _, _, v in dark), key=lambda v: lum(pal, v))
    textset = set((x, y) for x, y, v in dark)
    # widen by one pixel to catch antialiasing
    grow = set()
    for (x, y) in textset:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                q = (x + dx, y + dy)
                if BAR_X0 <= q[0] < BAR_X1 and BAR_Y0 <= q[1] < BAR_Y1 and c.get(*q) is not None and lum(pal, c.get(*q)) < light * 0.85:
                    grow.add(q)
    textset |= grow
    ys = [y for x, y in textset]; xs = [x for x, y in textset]
    ty0, ty1 = min(ys), max(ys)
    # repaint the whole rectangle around the old name (antialiased edges are only slightly darker than the bar):
    # each column blends from the bar just above to the bar just below
    rx0, rx1 = max(BAR_X0, min(xs) - 2), min(BAR_X1 - 1, max(xs) + 2)
    ry0, ry1 = max(1, ty0 - 1), ty1 + 1
    def near(cands, target):
        return min(cands, key=lambda v: abs(lum(pal, v) - target)) if cands else None
    barcolors = sorted(set(v for _, _, v in px if lum(pal, v) >= light * 0.85), key=lambda v: lum(pal, v))
    # the clean bar of the card's civilization (bar_templates): the one that fits the pixels around the old name
    col = lambda v: struct.unpack_from("<H", pal, 2 * v)[0] & 0x7FFF
    def dist(a, b): return sum(abs((a >> s & 31) - (b >> s & 31)) for s in (0, 5, 10))
    # (compared outside the rectangle of the old name)
    area = [(x, y, col(c.get(x, y))) for x, y in TPL_AREA if c.get(x, y) is not None and not (rx0 <= x <= rx1 and ry0 <= y <= ry1)]
    best = min(bar_templates(), key=lambda t: sum(dist(t[x, y], k) for x, y, k in area)) if area else None
    fit = sum(1 for x, y, k in area if dist(best[x, y], k) <= 3) / len(area) if area else 0
    if fit >= BAR_FIT:
        index = {}
        def slot(k):                       # palette entry of the card with the template's colour (else the nearest)
            if k not in index: index[k] = nearest_index(pal, k)
            return index[k]
        for y in range(ry0, ry1 + 1):
            for x in range(rx0, rx1 + 1):
                if (x, y) in best: c.put(x, y, slot(best[x, y]), ("col", best[x, y]))
    else:
        STATS["no template"] = STATS.get("no template", 0) + 1
        for x in range(rx0, rx1 + 1):
            a = c.get(x, ry0 - 1); b = c.get(x, ry1 + 1)
            if a is None or b is None: continue
            la, lb = lum(pal, a), lum(pal, b)
            for y in range(ry0, ry1 + 1):
                f = (y - ry0 + 1) / (ry1 - ry0 + 2)
                c.put(x, y, near(barcolors, la + (lb - la) * f) if barcolors else a)
    # a single pixel of the repainted rectangle still as dark as the old name, with light bar on all four sides (a
    # template built from few pictures can keep one, e.g. Terror Pit's dot at (41, 9)), takes the colour to its left
    for y in range(ry0, ry1 + 1):
        for x in range(rx0, rx1 + 1):
            v = c.get(x, y)
            if v is None or lum(pal, v) >= light * 0.55: continue
            nb = [c.get(*q) for q in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))]
            if all(w is not None and lum(pal, w) >= light * 0.85 for w in nb): c.put(x, y, nb[0])
    # English name: 12x16 font with 1-px gaps, else the thin 5x7 font (no 0-px gaps: letters merged); centred
    room = TXT_X1 - TXT_X0
    w = sum(WID.get(ord(ch), 12) - 1 for ch in name) + 1; gap = 1
    if w <= room:
        x = TXT_X0 + (room - w) // 2; top = (ty0 + ty1) // 2 - 7
        for ch in name:
            g = FONT[ord(ch) * 96:ord(ch) * 96 + 96]
            for yy in range(16):
                for xx in range(12):
                    bb = g[yy * 6 + xx // 2]; v = (bb >> 4) if xx & 1 else bb & 15
                    if v == 15 and TXT_X0 <= x + xx < TXT_X1: c.put(x + xx, top + yy, ink, ("ink",))
            x += WID.get(ord(ch), 12) - 2 + gap
    else:
        from build_font_vwf8 import F as THIN
        w = sum(max(len(r) for r in THIN[ch]) + 1 if ch != ' ' else 3 for ch in name) - 1
        if w > room: print("WARNING card face name %r does not fit (%d px thin)" % (name, w))
        x = TXT_X0 + max(0, (room - w) // 2); top = (ty0 + ty1) // 2 - 3
        for ch in name:
            if ch == ' ': x += 3; continue
            for yy, row in enumerate(THIN[ch]):
                for xx, cc in enumerate(row):
                    if cc == '#' and TXT_X0 <= x + xx < TXT_X1: c.put(x + xx, top + yy, ink, ("ink",))
            x += max(len(r) for r in THIN[ch]) + 1
    LAST.clear(); LAST.update(ops=c.ops, ink=ink)
    return img, clen, bytes(data), w

# Other direct references to card pictures (outside the table): the How to Play lessons and the duel effect data show
# cards 1 and 9 through their own (image, palette) pointers. A moved picture is repointed there too, or the lesson
# keeps showing the Japanese original (found by scanning the Japanese ROM for the table's image pointers).
EXTRA_REFS = [0x90D3C, 0x90D48, 0x90F0C, 0x90F18, 0x109F58, 0x10A084, 0x10A908, 0x10AA34]

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    rom = bytearray(open(args[0], "rb").read())
    names = load_names(); n = moved = 0; wide = []; skipped = []; repointed = 0
    preview = int(sys.argv[sys.argv.index("--preview") + 1]) if "--preview" in sys.argv else None
    for j in range(NPAIRS):
        name = names[j + 1] if j + 1 < len(names) else ""
        if not name or not re.search("[A-Za-z]", name): skipped.append(j + 1); continue
        img = struct.unpack_from("<I", rom, TABLE + 8 * j)[0] - 0x08000000
        r = process(rom, j, FACE_SHORT.get(name, name))
        if not r: skipped.append(j + 1); continue
        img, clen, data, w = r
        if w > TXT_X1 - TXT_X0: wide.append((name, w))
        if preview is not None:
            open(os.path.join(B, "analysis", "cf_%03d.bin" % j), "wb").write(data); preview -= 1
            if preview == 0: break
            continue
        cdata = compress(data)
        if len(cdata) <= clen: rom[img:img + len(cdata)] = cdata
        else:
            p = find_free(rom, len(cdata)); rom[p:p + len(cdata)] = cdata; moved += 1
            struct.pack_into("<I", rom, TABLE + 8 * j, 0x08000000 + p)     # each picture has exactly one pair
            for a in EXTRA_REFS:
                if struct.unpack_from("<I", rom, a)[0] == 0x08000000 + img:
                    struct.pack_into("<I", rom, a, 0x08000000 + p); repointed += 1
        n += 1
    print("card faces: %d names redrawn, %d moved, %d lesson / effect references repointed; no name / no dark text: %s"
          % (n, moved, repointed, skipped))
    if STATS.get("no template"): print("WARNING card faces: %d pictures fit no name bar template (plain refill)" % STATS["no template"])
    for nm, w in wide: print("WARNING card face name %r is %d px" % (nm, w))
    if preview is None: open(args[0], "wb").write(rom)

if __name__ == "__main__":
    main()
