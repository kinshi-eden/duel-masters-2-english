"""bracket_gfx.py ROM    Temple / Arena bracket screens (Duel Masters 2)
The screen before each knockout duel (Temple > Take Challenge, Arena tournaments): BG1, its own LZ sheet (Temple
0x6E1B14, Arena 0x6AB028; 256 / 224 tiles, VRAM room up to 512) and raw 30-wide map (0x6E2540 / 0x6ABA88).
  title bar (rows 1-3: 神 殿 / アリーナ): grey metal bar like the green title bars: rows erased with their 2-px
      pattern (title_gfx.erase), English in DM2's English font with doubled strokes, white F / D, outline 2
  round label (map rows 4-5, cols 24-29): records of 6 x 2 map entries (top row, bottom row), Temple 4 at 0x6E2EA0
      (1回戦..4回戦), Arena 6 at 0x6AC3E8 (+ 準決勝, 決勝戦), 24 bytes each; Round 1-4 share the columns of "Round"
  opponent (rows 6-7, cols 21-28 after V.S.): records of 8 x 2 entries, Temple 4 at 0x6E2F00 (Mikuni, Mimi, Aizen,
      Gyujiro), Arena 16 at 0x6AC478 (rivals 14290C:235-250), 32 bytes each
The Japanese glyphs are 8x16 columns shared between records (and mirrored), so the English words get new tile
columns appended to the sheet (white F, outline 2, transparent 0; doubled strokes when they fit, else single) and the
records are rewritten to point at them (palette bits 0x1000 kept)."""
import sys, os, re, struct
T = os.path.dirname(os.path.abspath(__file__)); B = os.path.dirname(T); sys.path.insert(0, T)
import textgfx
from textgfx import Sheet, MapView
from menu_gfx import store
import title_gfx

ROUNDS4 = ["Round 1", "Round 2", "Round 3", "Round 4"]
SCREENS = [
    dict(name="Temple", sheet=0x6E1B14, map=0x6E2540, rounds=(0x6E2EA0, ROUNDS4),
         names=(0x6E2F00, ["Mikuni", "Mimi", "Aizen", "Gyujiro"])),
    dict(name="Arena", sheet=0x6AB028, map=0x6ABA88, rounds=(0x6AC3E8, ROUNDS4 + ["Semifinal", "Final"]),
         names=(0x6AC478, None)),
]
TITLE_RECT = (24, 13, 100, 26)
PAL = 0x1000

def word_mask(text, room):
    """doubled-stroke English font if it fits, else single strokes, else the thin capitals"""
    m, w = title_gfx.mask(text)
    if w <= room:
        h = max(p[1] for p in m) + 1
        return [[1 if (x, y) in m else 0 for x in range(w)] for y in range(h)]
    m = textgfx.en_mask(text, 1)
    if len(m[0]) <= room: return m
    m = textgfx.small_mask(text, "thin")
    if len(m[0]) > room: raise SystemExit("bracket: %r does not fit %d px" % (text, room))
    return m

def new_columns(s, mask, cols, align="left", pad=1):
    """append 2 * cols tiles (top row tiles, then bottom row tiles) holding the word (16 px tall, outline 2)"""
    W = 8 * cols; h, w = len(mask), len(mask[0])
    tx = pad if align == "left" else (W - w) // 2 if align == "center" else W - w - pad
    ty = (16 - h) // 2
    img = [[0] * W for _ in range(16)]
    pts = {(tx + x, ty + y) for y in range(h) for x in range(w) if mask[y][x]}
    for (px, py) in pts:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                q = (px + dx, py + dy)
                if q not in pts and 0 <= q[0] < W and 0 <= q[1] < 16: img[q[1]][q[0]] = 2
    for (px, py) in pts: img[py][px] = 15
    first = s.nt
    s.data += bytes(64 * cols); s.nt += 2 * cols
    tiles = []
    for c in range(cols):
        for half in (0, 1):
            t = first + 2 * c + half
            for y in range(8):
                for x in range(8): s.put((t % 32) * 8 + x, (t // 32) * 8 + y, img[8 * half + y][8 * c + x])
        tiles.append((first + 2 * c, first + 2 * c + 1))
    return tiles

def title(rom, s, mp, text):
    v = MapView(s, rom, mp, w=30, h=5)
    v.unshare(TITLE_RECT)
    title_gfx.erase(v, TITLE_RECT)
    m, w = title_gfx.mask(text)
    x0, y0, x1, y1 = TITLE_RECT
    tx = x0 + (x1 - x0 - w) // 2; ty = 14
    for (px, py) in m:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                q = (px + dx, py + dy)
                if q not in m: v.put(tx + q[0], ty + q[1], title_gfx.OUT)
    for (px, py) in m: v.put(tx + px, ty + py, title_gfx.INK2 if py >= 8 else title_gfx.INK)

def main():
    rom = bytearray(open(sys.argv[1], "rb").read())
    s_rivals = open(os.path.join(B, "script_en", "bank_14290C.txt"), encoding="utf-8").read()
    rivals = {int(m.group(1)): m.group(2).strip() for m in re.finditer(r"^#### 14290C:(\d{3}) [^\n]*\n([^\n#]*)", s_rivals, re.M)}
    for sc in SCREENS:
        s = Sheet(rom, sc["sheet"]); n0 = s.nt
        title(rom, s, sc["map"], sc["name"])
        base, words = sc["rounds"]
        prefix = None
        for k, word in enumerate(words):
            if word.startswith("Round "):        # "Round" columns shared by the four labels, the digit in its own column
                if prefix is None: prefix = new_columns(s, word_mask("Round", 36), 5, align="right", pad=3)
                cells = prefix + new_columns(s, word_mask(word[6:], 6), 1, align="left")
            else:
                cells = new_columns(s, word_mask(word, 46), 6, align="center")
            for c, (t, b) in enumerate(cells):
                struct.pack_into("<H", rom, base + 24 * k + 2 * c, PAL | t)
                struct.pack_into("<H", rom, base + 24 * k + 12 + 2 * c, PAL | b)
        base, names = sc["names"]
        if names is None: names = [rivals[235 + k] if k != 15 else "Dr. Root" for k in range(16)]
        for k, name in enumerate(names):
            m = word_mask(name, 62); cols = min(8, (len(m[0]) + 2 + 7) // 8)
            cells = new_columns(s, m, cols)
            for c in range(8):
                t, b = cells[c] if c < cols else (None, None)
                struct.pack_into("<H", rom, base + 32 * k + 2 * c, PAL | t if t is not None else 0)
                struct.pack_into("<H", rom, base + 32 * k + 16 + 2 * c, PAL | b if b is not None else 0)
        if s.nt > 512: raise SystemExit("bracket %s: %d tiles" % (sc["name"], s.nt))
        print("bracket %s: sheet %d -> %d tiles, %s" % (sc["name"], n0, s.nt, store(rom, sc["sheet"], bytes(s.data), s.clen)))
    open(sys.argv[1], "wb").write(rom)

if __name__ == "__main__":
    main()
