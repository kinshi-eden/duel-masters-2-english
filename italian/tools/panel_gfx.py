"""panel_gfx.py ROM [--png DIR]    English graphics for the card-detail panel (Duel Masters 2)
Ported from the Duel Masters 3 project. 10 variants (5 civilizations x creature / spell), as in DM3:
LZ tileset + palette pairs at 0x6E7230 + 8k (tileset loaded at BG tile 0), and at 0x6E7280 + 20k five pointers:
raw 30x21 tilemap, digits (12 u16), rarity (5 x 6 u16: icon + glyphs), set (7 x 5 u16), "survivor" (5 u16).
Changes:
  labels  パワー / コスト / タイプ  -> Power / Cost / Type (redrawn on the panel art, thin font, white, outlined)
  type    じゅもん                  -> SPELL (bold capitals, centred in the type field)
  rarity  コモン ... スーパーレア     -> C, U, R, VR, SR (as printed on real cards; the icon stays)
  set     第1弾 .. 第6弾             -> DM-01 .. DM-06 (DM2's sets 1-6), プロモ -> PROMO
  サバイバー                         -> Survivor (thin font)
New letters go into tiles that only the Japanese table glyphs used, or blank unreferenced tiles."""
import sys, os, struct
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
from lzscan import lz77
from build_font_vwf8 import F as THIN
from gfxcore import compress, find_free

ASSETS_TS = 0x6E7230; ASSETS_MAP = 0x6E7280; NVAR = 10
MW, MH = 30, 21
BIG = {  # 8x8, 2-px strokes
 'C': ["00ffff00", "0ff00ff0", "0ff00000", "0ff00000", "0ff00000", "0ff00ff0", "00ffff00"],
 'U': ["0ff00ff0", "0ff00ff0", "0ff00ff0", "0ff00ff0", "0ff00ff0", "0ff00ff0", "00ffff00"],
 'R': ["0fffff00", "0ff00ff0", "0ff00ff0", "0fffff00", "0ff0ff00", "0ff00ff0", "0ff00ff0"],
 'V': ["0ff00ff0", "0ff00ff0", "0ff00ff0", "0ff00ff0", "0ff00ff0", "00ffff00", "000ff000"],
 'S': ["00fffff0", "0ff00000", "0ff00000", "00ffff00", "00000ff0", "00000ff0", "0fffff00"],
 'D': ["0ffff000", "0ff0ff00", "0ff00ff0", "0ff00ff0", "0ff00ff0", "0ff0ff00", "0ffff000"],
 'M': ["ff000ff0", "fff0fff0", "fffffff0", "ff0f0ff0", "ff000ff0", "ff000ff0", "ff000ff0"],
 'P': ["0fffff00", "0ff00ff0", "0ff00ff0", "0fffff00", "0ff00000", "0ff00000", "0ff00000"],
 'O': ["00ffff00", "0ff00ff0", "0ff00ff0", "0ff00ff0", "0ff00ff0", "0ff00ff0", "00ffff00"],
 'A': ["00ffff00", "0ff00ff0", "0ff00ff0", "0ffffff0", "0ff00ff0", "0ff00ff0", "0ff00ff0"],
 'G': ["00ffff00", "0ff00ff0", "0ff00000", "0ff0fff0", "0ff00ff0", "0ff00ff0", "00ffff00"],
 'I': ["00ffff00", "000ff000", "000ff000", "000ff000", "000ff000", "000ff000", "00ffff00"],
 'E': ["0ffffff0", "0ff00000", "0ff00000", "0fffff00", "0ff00000", "0ff00000", "0ffffff0"],
 'L': ["0ff00000", "0ff00000", "0ff00000", "0ff00000", "0ff00000", "0ff00000", "0ffffff0"],
 '-': ["00000000", "00000000", "00000000", "0ffffff0", "00000000", "00000000", "00000000"],
}
LABELS = [(84, 40, 116, 57, "Pot."), (172, 40, 203, 57, "Costo"), (84, 58, 116, 75, "Tipo")]   # POWER (29 px) ran into the picture frame

def getpx(ts, t, x, y):
    b = ts[t * 32 + y * 4 + x // 2]; return (b >> 4) if x & 1 else b & 15
def setpx(ts, t, x, y, v):
    i = t * 32 + y * 4 + x // 2
    ts[i] = (ts[i] & 0x0F) | (v << 4) if x & 1 else (ts[i] & 0xF0) | v

def draw_big(ts, t, ch, color):
    for y in range(8):
        for x in range(8): setpx(ts, t, x, y, 0)
    for y, row in enumerate(BIG[ch]):
        for x, c in enumerate(row):
            if c == 'f': setpx(ts, t, x, y + 1, color)

def thin_strip(text, tiles, ts, color, align="left"):
    w = text_width_thin(text); W = len(tiles) * 8
    x0 = 0 if align == "left" else max(0, (W - w) // 2)
    canvas = [[0] * W for _ in range(8)]; x = x0
    for c in text:
        if c == ' ': x += 3; continue
        g = THIN[c]
        for y, row in enumerate(g):
            for xx, cc in enumerate(row):
                if cc == '#' and x + xx < W: canvas[y + 1][x + xx] = color
        x += max(len(r) for r in g) + 1
    for k, t in enumerate(tiles):
        for y in range(8):
            for xx in range(8): setpx(ts, t, xx, y, canvas[y][k * 8 + xx])

def text_width_thin(text):
    return sum(max(len(r) for r in THIN[c]) + 1 if c != ' ' else 3 for c in text) - 1

def process(rom, k, log):
    P = lambda a: struct.unpack_from("<I", rom, a)[0] - 0x08000000
    ts_ptr = P(ASSETS_TS + 8 * k)
    tm, dg, ra, se, sv = [P(ASSETS_MAP + 20 * k + 4 * j) for j in range(5)]
    ts, clen = lz77(rom, ts_ptr); ts = bytearray(ts); NT = len(ts) // 32
    H = lambda a, n: [struct.unpack_from("<H", rom, a + 2 * i)[0] for i in range(n)]
    tmap = H(tm, MW * MH); dig = H(dg, 12)
    rar = [H(ra + 12 * r, 6) for r in range(5)]; sets = [H(se + 10 * r, 5) for r in range(7)]; surv = H(sv, 5)
    tid = lambda e: e & 0x3FF
    white = 15; B = 0
    # type field: じゅもん (tilemap row 8, cols 16-19) on spell panels
    jm = [tid(tmap[8 * MW + c]) for c in range(16, 20)]
    spell = len(set(jm)) == 4 and all(0 < t < NT for t in jm)
    keep = set(tid(e) for e in dig) | set(tid(r[0]) for r in rar)
    in_map = set(tid(e) for i, e in enumerate(tmap) if not (spell and 8 * MW + 16 <= i < 8 * MW + 20))
    glyphs = set(tid(e) for tbl in rar for e in tbl[1:]) | set(tid(e) for tbl in sets for e in tbl) | set(tid(e) for e in surv)
    if spell: glyphs |= set(jm)
    free = sorted(t for t in glyphs if t and t not in keep and t not in in_map)
    for t in range(NT - 1, 0, -1):          # blank, unreferenced tiles at the end of the set
        if t not in in_map and t not in keep and t not in glyphs and t not in free and not any(ts[t * 32:t * 32 + 32]):
            free.append(t)
    def alloc():
        if not free: raise SystemExit("panel variant %d: no free tile" % k)
        return free.pop(0)
    new = {}
    for ch in "CURVSDMPO-": new[ch] = alloc(); draw_big(ts, new[ch], ch, white)
    if spell:
        for ch in "AGI": new[ch] = alloc(); draw_big(ts, new[ch], ch, white)
    for r, word in enumerate(["C", "U", "R", "VR", "SR"]):
        rar[r] = [rar[r][0], B] + [new[c] for c in word] + [B] * (4 - len(word))
    for s in range(6): sets[s] = [new['D'], new['M'], new['-'], dig[0], dig[1 + s]]
    sets[6] = [new['P'], new['R'], new['O'], new['M'], new['O']]
    st = [alloc() for _ in range(5)]
    thin_strip("Sopravv.", st, ts, white, "center"); surv = st
    if spell:
        pal = tmap[8 * MW + 16] & 0xF000
        for c in range(15, 27): tmap[8 * MW + c] = pal | B
        for c, ch in zip(range(18, 23), "MAGIA"): tmap[8 * MW + c] = pal | new[ch]
    # --- labels
    def compose():
        img = [[0] * (MW * 8) for _ in range(MH * 8)]
        for cy in range(MH):
            for cx in range(MW):
                en = tmap[cy * MW + cx]; t = tid(en)
                if not (0 <= t < NT): continue
                hf, vf = en >> 10 & 1, en >> 11 & 1
                for y in range(8):
                    for x in range(8):
                        img[cy * 8 + y][cx * 8 + x] = getpx(ts, t, 7 - x if hf else x, 7 - y if vf else y)
        return img
    img = compose(); orig = [row[:] for row in img]
    for (x0, y0, x1, y1, word) in LABELS:
        fs = [(x, y) for y in range(y0, y1) for x in range(x0, x1) if img[y][x] == 15]
        if not fs: log.append("variant %d: label %s not found" % (k, word)); continue
        bx0 = min(x for x, y in fs) - 1; bx1 = max(x for x, y in fs) + 1
        by0 = min(y for x, y in fs) - 1; by1 = max(y for x, y in fs) + 1
        TEXTC = (15, 13, 11, 10, 9)
        ex0, ex1, ey0, ey1 = bx0 - 1, bx1, by0 - 2, by1 + 1
        for y in range(ey0, ey1 + 1):
            row = [orig[y][x] for x in range(ex0, ex1 + 1) if orig[y][x] not in TEXTC + (0,)]
            bgc = max(set(row), key=row.count) if row else 5
            for x in range(ex0, ex1 + 1):
                if orig[y][x] != 0: img[y][x] = bgc
        w = text_width_thin(word); h = 7
        tx = bx1 - w; ty = (by0 + by1) // 2 - h // 2
        ink = set(); x = tx
        for c in word:
            g = THIN[c]
            for yy, row in enumerate(g):
                for xx, cc in enumerate(row):
                    if cc == '#': ink.add((x + xx, ty + yy))
            x += max(len(r) for r in g) + 1
        for (px, py) in ink:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    q = (px + dx, py + dy)
                    if q not in ink: img[q[1]][q[0]] = 11
        for (px, py) in ink: img[py][px] = 15
    count = {}
    for en in tmap: count[tid(en)] = count.get(tid(en), 0) + 1
    for cy in range(MH):
        for cx in range(MW):
            if all(img[cy * 8 + y][cx * 8 + x] == orig[cy * 8 + y][cx * 8 + x] for y in range(8) for x in range(8)): continue
            en = tmap[cy * MW + cx]; t = tid(en)
            if not (0 < t < NT) or count.get(t, 0) > 1:
                t = alloc(); tmap[cy * MW + cx] = (en & 0xF000) | t; hf = vf = 0
            else: hf, vf = en >> 10 & 1, en >> 11 & 1
            for y in range(8):
                for x in range(8):
                    setpx(ts, t, 7 - x if hf else x, 7 - y if vf else y, img[cy * 8 + y][cx * 8 + x])
    return ts_ptr, clen, bytes(ts), (tm, tmap), (ra, rar), (se, sets), (sv, surv), len(free)

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    rom = bytearray(open(args[0], "rb").read()); log = []
    for k in range(NVAR):
        ts_ptr, clen, ts, (tm, tmap), (ra, rar), (se, sets), (sv, surv), nfree = process(bytes(rom), k, log)
        for a, vals in [(tm, tmap)] + [(ra + 12 * r, rar[r]) for r in range(5)] + [(se + 10 * r, sets[r]) for r in range(7)] + [(sv, surv)]:
            for i, v in enumerate(vals): struct.pack_into("<H", rom, a + 2 * i, v)
        c = compress(ts)
        assert lz77(bytes(c) + b"\0" * 8, 0)[0] == ts
        if len(c) <= clen: rom[ts_ptr:ts_ptr + len(c)] = c; where = "in place"
        else:
            p = find_free(rom, len(c)); rom[p:p + len(c)] = c
            struct.pack_into("<I", rom, ASSETS_TS + 8 * k, 0x08000000 + p); where = "moved to 0x%X" % p
        print("panel variant %d: %d -> %d bytes, %s, %d free tiles left" % (k, clen, len(c), where, nfree))
    for l in log: print("WARNING", l)
    open(args[0], "wb").write(rom)

if __name__ == "__main__":
    main()
