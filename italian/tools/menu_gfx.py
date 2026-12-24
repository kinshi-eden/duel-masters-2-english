"""menu_gfx.py ROM [--png DIR]    English side-menu labels (Duel Masters 2)
The menu screens (asset table 0x6E7488: (LZ sheet, palette) per screen, + the sheet 0x681800) draw each menu item from
a label record: 12 x 2 u16 tilemap entries, a highlighted copy (palette bit 0x1000) followed by the normal copy.
Every label list exists twice in the ROM (two screen variants), and the glyph tiles are shared between labels.
This step renders every English label (DM2's English font, strokes doubled to 2 px, ink 14 with a full outline in
colour 2 on a transparent background, like the Japanese labels), puts the deduplicated tiles into the sheet slots the
Japanese labels used, rewrites all records and recompresses the sheet (in place, or moved with its pointers)."""
import zlib, sys, os, struct, json
T = os.path.dirname(os.path.abspath(__file__)); B = os.path.dirname(T); sys.path.insert(0, T)
from lzscan import lz77
from gfxcore import compress, find_free

# sheet: [([record addresses (highlighted copy; the normal copy follows at +48)], English), ...]
MENUS = {
    0x678414: [([0x677EB0, 0x679260], "Casa mia"), ([0x677F10, 0x6792C0], "Negozio"), ([0x677F70, 0x679320], "Arena"),
               ([0x677FD0, 0x679380], "Tempio"), ([0x678030, 0x6793E0], "Centro DM")],
    0x679C60: [([0x679A50, 0x67A8DC], "Mazzo"), ([0x679AB0, 0x67A93C], "Mazzoteca"), ([0x679B10, 0x67A99C], "Stato"),
               ([0x679B70, 0x67A9FC], "Salva"), ([0x679BD0, 0x67AA5C], "Indietro")],
    0x67B02C: [([0x67AE1C, 0x67B9F6], "Partecipa"), ([0x67AF92, 0x67BB6C], "Indietro")],
    0x67C49C: [([0x67BF38, 0x67D110], "Compra buste"), ([0x67BF98, 0x67D170], "Duello libero"), ([0x67C0AE, 0x67D286], "Indietro")],
    0x67DB10: [([0x67D900, 0x67E75A], "Duello link"), ([0x67D960, 0x67E7BA], "Scambio"), ([0x67D9C0, 0x67E81A], "Opzioni"),
               ([0x67DA20, 0x67E87A], "Password"), ([0x67DA80, 0x67E8DA], "Esci")],
    0x67EEAC: [([0x67EC9C, 0x67FD62], "Come si gioca"), ([0x67ECFC, 0x67FDC2], "Glossario"), ([0x67ED5C, 0x67FE22], "Comandi"),
               ([0x67EDBC, 0x67FE82], "Cambia nome"), ([0x67EE1C, 0x67FEE2], "Livello rivali")],
    0x6804B4: [([0x6802A4, 0x6810B0], "Regole"), ([0x680304, 0x681110], "Highlander"), ([0x680364, 0x681170], "Full Common"),
               ([0x6803C4, 0x6811D0], "Solo Set 6"), ([0x680424, 0x681230], "Indietro")],
    # the Temple elder's screen (sheet loaded by code at 0x080636A0)
    0x681800: [([0x6815F0, 0x6821D6], "Sfida!"), ([0x681650, 0x682236], "Indietro")],
    # new game: the five starter decks (deck names 14F060:070-074), second screen variant +0xBE4
    0x6BF99C: [([0x6BF7BA + 0x60 * k, 0x6BF7BA + 0x60 * k + 0xBE4], t)
               for k, t in enumerate(["Flicker", "Sunrise", "Tropical", "Bulldozer", "Chromium"])],
    # DM Center > Link Duel / Link Trade: records of 2 rows x 13 entries (12 used: the 13th column belongs to the
    # frame), normal copy at +52; second screen variant +0x936 / +0x874 (GBA original cards: allowed / not allowed)
    0x6E118C: [([0x6E0FEE, 0x6E0FEE + 0x936], "Con originali"), ([0x6E1056, 0x6E1056 + 0x936], "Senza orig."),
               ([0x6E10BE, 0x6E10BE + 0x936], "Indietro")],
    0x6DDBFC: [([0x6DDA5E, 0x6DDA5E + 0x874], "Carte"), ([0x6DDAC6, 0x6DDAC6 + 0x874], "Mazzi"),      # the plain copy has 88 px
               ([0x6DDB2E, 0x6DDB2E + 0x874], "Indietro")],
    # options > How to Play: 6 records of 2 rows x 16 entries (15 shown), second copy at +0x40; the screen reads the
    # second set of records at +0xD74 (VRAM map, emu/ht/ht.bin), so both sets get the English
    0x6DCAEC: [([0x6DC73A + 0x80 * k, 0x6DC73A + 0x80 * k + 0xD74], t) for k, t in enumerate(
        ["Basi del gioco", "Leggere le carte", "Stappa e pesca", "Carica del mana", "Fase principale", "Attacco e blocco"])],
    # options > Keywords: 22 records of 2 rows x 15 entries, second copy at +0x3C (order of 14B858:090-111); a second
    # set of records at +0x1DA0 (identical in the Japanese ROM), patched too
    0x69594C: [([0x694EFC + 0x78 * k, 0x694EFC + 0x78 * k + 0x1DA0], t) for k, t in enumerate(
        ["Innesco d'attacco", "Rottura squadra", "Combo", "Sopravvissuto", "Rottura scudi", "Sterm. Nat./Luce", "Debolezza evoc.",
         "Creat. evoluzione", "Attacc. rapido", "Sterminatore", "Salvatore", "Abilit[ tap", "Equilibrio mazzo", "Attacc. potente",
         "Cacciatore", "Bloccante Luce", "Blocc. Fuoco/Nat.", "Bloccante", "Blocc. Oscurit[", "Innesco scudo",
         "Rottura tripla", "Rottura doppia"])],
}
W, H = 12, 2
# other record layouts: sheet -> (entries per label row, bytes per row, offset of the second copy, x of the text)
# sheets that may grow past their size (tiles up to this number are empty in VRAM on their screens, emu/g3 dumps)
GROW = {0x69594C: 512, 0x6DCAEC: 512, 0x6E118C: 256, 0x6DDBFC: 256}      # link sheets: 96 tiles, VRAM empty after them
LAYOUT = {0x6DCAEC: (15, 32, 0x40, 2), 0x69594C: (15, 30, 0x3C, 2), 0x6E118C: (12, 26, 52, 4), 0x6DDBFC: (12, 26, 52, 4)}
# tiles of each sheet that other parts of the screen use (title bar rows of BG1, seen in RAM dumps emu/g1/*.bin):
# the label tiles must not include them
PROTECT = {0x678414: set(range(0, 35)) | {37, 64, 65, 66, 69} | set(range(96, 106)),
           0x67C49C: set(range(0, 35)) | {37, 64, 65, 66, 69} | set(range(96, 104)),
           0x67DB10: set(range(0, 35)) | {37, 64, 65, 66, 69} | set(range(117, 128)),
           0x679C60: set(range(0, 35)) | {37, 64, 65, 66, 69} | set(range(96, 110)) | {156, 157},
           0x67B02C: set(range(0, 31)) | {32, 33, 34, 37, 64, 65, 66, 69},
           0x6804B4: set(range(0, 24)) | {32, 33, 34, 37, 64, 65, 66, 69}}
INK, OUT = 14, 2
FONT = open(os.path.join(B, "build", "en_font.bin"), "rb").read()
WID = {int(k, 16): v for k, v in json.load(open(os.path.join(B, "build", "en_widths.json"))).items()}

def render(text, right=False, bold=True, width=96, left=10, tight=0):
    """96 x 16 colour indices: bold English text (ink rows of the font cell 4-15 -> 1-12), outlined; labels too wide
    in bold are drawn with the font's own 1 px strokes"""
    ink = [[0] * width for _ in range(16)]
    x = 0; pts = []
    for c in text:
        g = FONT[ord(c) * 96:ord(c) * 96 + 96]
        for y in range(16):
            for xx in range(12):
                b = g[y * 6 + xx // 2]; v = (b >> 4) if xx & 1 else b & 15
                if v == 15:
                    pts.append((x + xx, y - 2))
                    if bold: pts.append((x + xx + 1, y - 2))
        x += WID.get(ord(c), 12) - tight    # the font's 2 px gap: 1 px left after doubling the strokes
    w = max(p[0] for p in pts) + 1
    x0 = (width - 6 - w) if right else left                 # Japanese labels start at x 9-10 (after the blank column)
    if x0 < left - 1 or x0 + w > width - 1:
        if bold: return render(text, right, False, width, left)
        if not tight: return render(text, right, False, width, left, 1)      # thin strokes, 1 px gap
        raise SystemExit("menu label %r is %d px wide (max %d)" % (text, w, width - 1 - left))
    for px, py in pts: ink[py][px + x0] = INK
    img = [r[:] for r in ink]
    for y in range(16):
        for xx in range(width):
            if ink[y][xx]: continue
            if any(0 <= y + dy < 16 and 0 <= xx + dx < width and ink[y + dy][xx + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)):
                img[y][xx] = OUT
    return img

def tile_bytes(img, cx, cy):
    out = bytearray(32)
    for y in range(8):
        for x in range(8):
            out[y * 4 + x // 2] |= img[cy * 8 + y][cx * 8 + x] << (4 * (x & 1))
    return bytes(out)

def process(rom, sheet, items, pngdir=None):
    data, clen = lz77(bytes(rom), sheet); data = bytearray(data); nt = len(data) // 32
    w, rs, c2, left = LAYOUT.get(sheet, (W, 2 * W, 4 * W, 10))
    def rd(a): return [struct.unpack_from("<H", rom, a + r * rs + 2 * i)[0] for r in range(H) for i in range(w)]
    recs = []
    for addrs, text in items:
        for a in addrs:
            hi = rd(a); lo = rd(a + c2)
            assert all((x & 0x3FF) == (y & 0x3FF) for x, y in zip(hi, lo)), hex(a)
            recs.append((a, hi, lo, text))
    old = sorted({e & 0x3FF for _, hi, _, _ in recs for e in hi} - {0})
    protect = set(PROTECT.get(sheet, set()))
    from title_gfx import TITLES          # the title bar's tiles are protected as well
    if sheet in TITLES:
        maps, tw, _ = TITLES[sheet]
        protect |= {struct.unpack_from("<H", rom, maps[0] + 2 * i)[0] & 0x3FF for i in range(3 * tw)} - {0}
    clash = set(old) & protect
    if clash: raise SystemExit("menu sheet 0x%X: label tiles also used elsewhere: %s" % (sheet, sorted(clash)))
    free = list(old); index = {bytes(32): 0}; new_recs = []
    for a, hi, lo, text in recs:
        cols = [i % w for i, e in enumerate(hi) if e & 0x3FF]
        right = min(cols) >= 4
        img = render(text, right, True, 8 * w, left)
        ents = []
        for cy in range(H):
            for cx in range(w):
                tb = tile_bytes(img, cx, cy)
                if tb not in index:
                    if free: t = free.pop(0); data[t * 32:t * 32 + 32] = tb
                    else:                       # sheet grows (VRAM after these sheets is empty up to tile 511)
                        t = len(data) // 32
                        if t >= GROW.get(sheet, 0): raise SystemExit("menu sheet 0x%X: not enough tile slots" % sheet)
                        data += tb
                    index[tb] = t
                ents.append(index[tb])
        pal = lambda copy: max(set(e & 0xF000 for e in copy if e & 0x3FF), key=[e & 0xF000 for e in copy if e & 0x3FF].count)
        ph, pl = pal(hi), pal(lo)
        new_recs.append((a, [ph | t if t else 0 for t in ents], [pl | t if t else 0 for t in ents]))
        if pngdir:
            from montage import write_rgb
            from gfxinspect import PAL
            write_rgb(os.path.join(pngdir, "menu_%X.png" % a), 8 * w * 3, 48, [[PAL[img[y // 3][x // 3]] for x in range(8 * w * 3)] for y in range(48)])
    for t in free: data[t * 32:t * 32 + 32] = bytes(32)          # slots no longer used
    for a, hi, lo in new_recs:
        for r in range(H):
            struct.pack_into("<%dH" % w, rom, a + r * rs, *hi[r * w:(r + 1) * w])
            struct.pack_into("<%dH" % w, rom, a + c2 + r * rs, *lo[r * w:(r + 1) * w])
    return bytes(data), clen, len(old), len(old) - len(free)

def store(rom, addr, data, clen):
    c = compress(data)
    assert lz77(bytes(c) + b"\0" * 8, 0)[0] == data
    if len(c) <= clen:
        rom[addr:addr + len(c)] = c; return "in place"
    p = find_free(rom, len(c)); rom[p:p + len(c)] = c
    return "moved to 0x%X (%d pointers)" % (p, repoint(rom, addr, p))

def live_addr(rom, addr):
    """where a sheet is now: an earlier step may have moved it (and repointed its pointers); the pointer slots are
    looked up in the original Japanese ROM"""
    old = struct.pack("<I", 0x08000000 + addr)
    i = rom.find(old)
    while i >= 0 and i % 4: i = rom.find(old, i + 1)
    if i >= 0: return addr
    for name in ("Duel Masters 2 - Kirifuda Shoubu Ver. (Japan).gba", "dm2.gba"):     # build.py's order
        p = os.path.join(B, name)
        if os.path.exists(p) and os.path.getsize(p) == 8388608:
            orig = open(p, "rb").read()
            if zlib.crc32(orig) & 0xFFFFFFFF != 0x4D6A5E1D: continue           # only the right Japanese ROM
            i = orig.find(old)
            while i >= 0 and i % 4: i = orig.find(old, i + 1)
            if i >= 0: return struct.unpack_from("<I", rom, i)[0] - 0x08000000
    raise SystemExit("sheet 0x%X: no pointer to it" % addr)

_INLZ = None
def repoint(rom, old_addr, new_addr):
    """rewrite every 4-aligned word equal to the old pointer, except inside LZ blocks (tools/lzblocks.json), whose
    bytes can look like a pointer by chance"""
    global _INLZ
    if _INLZ is None:
        _INLZ = set()
        for a, _, c in json.load(open(os.path.join(T, "lzblocks.json"))):
            _INLZ.update(range(a // 4, (a + c + 3) // 4))
    old = struct.pack("<I", 0x08000000 + old_addr); new = struct.pack("<I", 0x08000000 + new_addr); n = 0
    i = rom.find(old)
    while i >= 0:
        if i % 4 == 0 and i // 4 not in _INLZ: rom[i:i + 4] = new; n += 1
        i = rom.find(old, i + 4)
    return n

# the "Duel Jacker Show" town tour draws the main menu / card shop labels itself (code 0x080508C6, table 0x086E7500),
# from records of 2 rows x 13 entries: 5 menu lines x (plain, label at column 2; highlighted at +52, label at column 0)
SCENE = {0x679518: (0x677EB0, 0x677F10, 0x677F70, 0x677FD0, 0x678030),      # My House, Card Shop, Arena, Temple, DM Center
         0x67D3C8: (0x67BF38, 0x67BF98, None, None, 0x67C0AE)}              # Buy Packs, Free Duel, -, -, Back

def scene_labels(rom):
    for base, recs in SCENE.items():
        for k, a in enumerate(recs):
            if a is None: continue
            for copy, (src, lead) in enumerate(((a, 2), (a + 4 * W, 0))):
                rows = [struct.unpack_from("<%dH" % W, rom, src + 2 * W * r) for r in range(H)]
                first = min(i for row in rows for i, e in enumerate(row) if e & 0x3FF)
                for r, row in enumerate(rows):
                    out = ([0] * lead + list(row[first:]) + [0] * 13)[:13]
                    struct.pack_into("<13H", rom, base + 52 * (2 * k + copy) + 26 * r, *out)

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    rom = bytearray(open(args[0], "rb").read())
    png = sys.argv[sys.argv.index("--png") + 1] if "--png" in sys.argv else None
    if png: args = [a for a in args if a != png]
    for sheet, items in MENUS.items():
        data, clen, nold, nused = process(rom, sheet, items, png)
        print("menu sheet 0x%X: %d label tiles -> %d, %s" % (sheet, nold, nused, store(rom, sheet, data, clen)))
    scene_labels(rom)
    for a in (0x6DDAC4, 0x6DDAF8, 0x6DE338, 0x6DE36C):          # Link Trade: the cell left of "Deck Trade" (tile 0x55 = left edge of the Japanese label)
        assert struct.unpack_from("<H", rom, a)[0] & 0x3FF == 0x55, hex(a)
        struct.pack_into("<H", rom, a, 0)
    open(args[0], "wb").write(rom)

if __name__ == "__main__":
    main()
