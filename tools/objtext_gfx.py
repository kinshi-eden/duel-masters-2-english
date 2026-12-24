"""objtext_gfx.py ROM [--png DIR]    English text in sprite sheets (Duel Masters 2)
Menus drawn with sprites keep their words in LZ OBJ sheets (2D mapping: the sheet seen 32 tiles wide is what the
sprites show). A word is redrawn in place: its rectangle is refilled with the background colour and the English is
drawn in the thin 5x7 capitals (tiny 3x7 if too wide). Pieces of one word that lie apart in the sheet (sprites side
by side on screen, or a window put together from several sprites) are joined into one view first (Comp), with the
pieces found in OAM dumps (emu/d2/p*.bin: the deck menu popup with each item selected).

Deck menu popup (sheet 0xDB394, deck menu -> A):
  window 128x112 = sheet (0-128, 0-64) + (128-256, 0-32) + (128-256, 32-48): header メニュー and the six items in grey
  (ink 3 on 2); the selected item is overlaid by an icon + white word (ink F, shading 3, on transparent 0) at sheet
  y 48-96, 80-112 px each."""
import sys, os
T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
import textgfx
from textgfx import Sheet
from menu_gfx import store

class Comp:
    """pieces of a sheet put together: [(view x, view y, (sheet x0, y0, x1, y1)), ...]"""
    def __init__(self, sheet, parts):
        self.s = sheet; self.parts = parts
    def loc(self, x, y):
        for vx, vy, (x0, y0, x1, y1) in self.parts:
            if vx <= x < vx + x1 - x0 and vy <= y < vy + y1 - y0: return (x0 + x - vx, y0 + y - vy)
        return None
    def get(self, x, y):
        p = self.loc(x, y); return None if p is None else self.s.get(*p)
    def put(self, x, y, v):
        p = self.loc(x, y)
        if p is not None: self.s.put(p[0], p[1], v)

def row(*rects):
    """sheet rectangles shown side by side (one sprite row)"""
    out = []; x = 0
    for r in rects: out.append((x, 0, r)); x += r[2] - r[0]
    return out

GREY = dict(ink=3, inkset=(3,), bg=2, fonts=("thin", "tiny"), align="left")
WHITE = dict(ink=15, inkset=(15, 3), bg=0, fonts=("thin", "tiny"), align="left")
HEAD = dict(ink=2, inkset=(2, 3), bg=15, fonts=("thin", "tiny"), align="left")

POPUP_ITEMS = ["Deck Tune", "Deck Name", "Trump Message", "Case Color", "Copy Deck", "Clear Deck"]
POPUP_OVERLAYS = [row((128, 48, 208, 64)), row((208, 48, 256, 64), (0, 64, 32, 80)), row((32, 64, 128, 80)),
                  row((128, 64, 240, 80)), row((0, 80, 96, 96)), row((96, 80, 192, 96))]
POPUP_OVERLAY_X = [10, 8, 10, 8, 8, 8]      # overlay k's left edge in the window: its white word covers the grey one exactly
POPUP_WINDOW = [(0, 0, (0, 0, 128, 64)), (0, 64, (128, 0, 256, 32)), (0, 96, (128, 32, 256, 48))]

# Deck tune START menu (sheet 0xDCB78): five items, each a row of 8-px-tall word pieces at fixed screen x, grey
# (ink 3 on 2) and, for the selected item, white ones on top (ink F on 2). Pieces are shared between items
# (デッキ in four, がめん in three at different x), so every item's English starts at screen x 86 and each piece
# shows its slice of it; がめん / にもどる / もどす (screen / back to / restore) become empty.
# (sheet rect of the piece, its screen x); pieces found in OAM dumps emu/d4/q0-q4.bin
BLANK = True                    # piece shown empty (its word has no English counterpart; pieces on top cover it)
G_DECK = [((136, 40, 160, 48), 84), ((128, 40, 160, 48), 76)]
W_DECK = [((192, 24, 224, 32), 76)]
TUNE_MENU = [
    ("Deck Tune", G_DECK + [((160, 40, 192, 48), 108), ((192, 40, 224, 48), 140, BLANK)],
                  W_DECK + [((160, 32, 192, 40), 108), ((192, 32, 224, 40), 140, BLANK)]),
    ("Deck Balance", G_DECK + [((160, 48, 192, 56), 108), ((192, 40, 224, 48), 132, BLANK)],
                     W_DECK + [((224, 16, 256, 24), 108), ((192, 32, 224, 40), 132, BLANK)]),
    ("File", [((32, 56, 64, 64), 84), ((192, 40, 224, 48), 108, BLANK)], [((192, 16, 224, 24), 84), ((192, 32, 224, 40), 108, BLANK)]),
    ("Deck Reset", G_DECK + [((192, 48, 224, 56), 108), ((224, 48, 256, 56), 140, BLANK)],
                   W_DECK + [((224, 32, 256, 40), 108), ((72, 48, 104, 56), 132, BLANK)]),
    ("Deck Select", G_DECK + [((224, 40, 256, 48), 108), ((128, 48, 160, 56), 140, BLANK)],
                    W_DECK + [((224, 24, 256, 32), 108), ((128, 32, 160, 40), 140, BLANK)]),
]
PHRASES = {0xDCB78: [(text, 86, grey, (3, 2)) for text, grey, white in TUNE_MENU]
                    + [(text, 86, white, (15, 2)) for text, grey, white in TUNE_MENU]}

# Set selector of deck tune (sheet 0xDF468, row y 16-24, white ink F with grey antialias on transparent 0): three 8x8
# sprites 第 + digit + 弾 (digits 1-6 are their own tiles) or プ ロ モ. English: DM + -N + (empty) = "DM-1", PROMO.
SETSEL = dict(ink=15, inkset=tuple(range(1, 16)), bg=0, fonts=("tiny",), align="left")
SETSEL_LABELS = ([([(0, 0, (48, 16, 56, 24))], (0, 0, 8, 8), "DM", SETSEL), ([(0, 0, (64, 16, 72, 24))], (0, 0, 8, 8), "", SETSEL)]
                 + [([(0, 0, (x, 16, x + 8, 24))], (0, 0, 8, 8), "-%d" % n, SETSEL) for n, x in ((1, 56), (2, 72), (3, 80), (4, 88), (5, 96), (6, 104))]
                 + [([(0, 0, (112, 16, 136, 24))], (0, 0, 24, 8), "PROMO", SETSEL)])

# Pack names in the card shop header (sheet 0xFA010, 64 tiles = one strip of 8x8 tiles, white F on 1): each name is
# 3-5 sprites taken from the strip (OAM dumps emu/p2/h0-h5.bin, all six packs unlocked by poke8 0x02013DD0 5), and
# pieces are shared: マスター (tiles 5-8: Duel Masters, Master of ...), ・オブ・ (10-13: four names), ョン (26-27:
# Evolution, Destruction). The English is written into the strip so every piece reads the same in every name:
#   0 Duel Masters      [0-3]@44 [4-7]@76 [8-9]@108       -> "Duel" | "Master" in 5-8 | "s" in 9
#   1 Master of Evolution   [5-8]@20 [10-13]@52 [20-23]@84 [24-27]@116
#   2 Master of Destruction [5-8]@20 [10-13]@52 [14-15]@84 [16-19]@100 [26-27]@132   (26-27 stay empty)
#   3 Challenge of Black Shadow [28-31]@16 [32]@48 [10-13]@56 [33-36]@88 [37-40]@120
#   4 Return of the Survivor    [41-44]@24 [10-13]@56 [45-46]@88 [47]@104 [48-51]@112
#   5 Invincible Soul           [52-55]@40 [56-59]@72 [60-61]@104 [62]@120
# (strip x from, to, text, align): strip x = 8 * tile
PACK_STRIP = [(0, 38, "Duel", "right"), (40, 72, "Master", "right"), (72, 80, "s", "left"), (80, 112, "of", "center"),
              (112, 160, "Destruction", "left"), (160, 208, "Evolution", "left"), (208, 224, "", "left"),
              (224, 264, "Challenge", "left"), (264, 296, "Black", "left"), (296, 328, "Shadow", "left"),
              (328, 360, "Return", "left"), (360, 376, "the", "left"), (376, 416, "Survivor", "left"),
              (416, 504, "Invincible Soul", "center")]

def strip(s, items, ink=15, bg=1):
    def loc(x, y): t = x // 8; return ((t % 32) * 8 + x % 8, (t // 32) * 8 + y)
    for y in range(8):
        for x in range(504): s.put(*loc(x, y), bg)
    for x0, x1, text, align in items:
        if not text: continue
        m = textgfx.small_mask(text, "thin")
        if len(m) < 7: m = [[0] * len(m[0])] * (7 - len(m)) + m
        w = len(m[0])
        if w > x1 - x0: raise SystemExit("pack name %r: %d px, %d room" % (text, w, x1 - x0))
        tx = x0 + (0 if align == "left" else x1 - x0 - w if align == "right" else (x1 - x0 - w) // 2)
        for y, r in enumerate(m):
            for x, v in enumerate(r):
                if v: s.put(*loc(tx + x, 1 + y), ink)

# Deck library popup (sheet 0xE03B4): window 112x64 from six pieces (OAM dumps emu/w2/k0-k1.bin), header メニュー,
# items せつめい / このデッキをくむ in grey; the selected item's white overlay (icon + word, on transparent 0).
LIB_WINDOW = [(0, 0, (0, 0, 64, 32)), (64, 0, (64, 0, 96, 32)), (96, 0, (96, 0, 112, 32)), (0, 32, (112, 0, 128, 32)),
              (16, 32, (128, 0, 192, 32)), (80, 32, (192, 0, 224, 32))]
LIB_ITEMS = [("Info", row((0, 32, 64, 48))), ("Build Deck", row((224, 0, 256, 16), (224, 16, 256, 32), (64, 32, 96, 48)))]
LIB_LABELS = ([(LIB_WINDOW, (6, 2, 60, 10), "Menu", HEAD)]
              + [(LIB_WINDOW, (34, 23 + 16 * k, 108, 33 + 16 * k), w, GREY) for k, (w, _) in enumerate(LIB_ITEMS)]
              + [(ov, (26, 3, 200, 13), w, WHITE) for w, ov in LIB_ITEMS])

# Sprite title bars (How to Play あそびかた, Keywords キーワードとヒント): the green title-bar style as OBJ pieces;
# drawn like the BG title bars (title_gfx.py): rows erased with their 2-px pattern, English font with outline 2.
SPRITE_TITLES = [
    (0x108388, [(0, 0, (0, 0, 96, 16)), (0, 16, (96, 0, 192, 8))], (10, 5, 82, 18), "How to Play"),
    # Keywords (Options > Keywords): キーワードとヒント, sheet 0x1019F0: top 0-136 x 0-16, bottom strip pieces
    (0x1019F0, [(0, 0, (0, 0, 136, 16)), (0, 16, (144, 0, 240, 8)), (96, 16, (144, 8, 176, 16)), (128, 16, (136, 0, 144, 8))],
     (10, 5, 128, 18), "Keywords & Hints"),
]

def sprite_titles(rom):
    import title_gfx
    out = []
    for sheet, parts, rect, text in SPRITE_TITLES:
        s = Sheet(rom, sheet); v = Comp(s, parts)
        title_gfx.erase(v, rect)
        x0, y0, x1, y1 = rect
        pts, w = title_gfx.mask(text)                      # doubled strokes when they fit, else single
        if w > x1 - x0:
            m = textgfx.en_mask(text, 1); w = len(m[0])
            pts = {(x, y) for y in range(len(m)) for x in range(w) if m[y][x]}
        if w > x1 - x0: raise SystemExit("sprite title %r: %d px" % (text, w))
        tx = x0 + (x1 - x0 - w) // 2; ty = 6
        P = {(tx + x, ty + y) for x, y in pts}
        for (px, py) in P:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if (px + dx, py + dy) not in P: v.put(px + dx, py + dy, title_gfx.OUT)
        for (px, py) in P: v.put(px, py, title_gfx.INK2 if py - ty >= 8 else title_gfx.INK)
        out.append("sprite title 0x%X %r: %s" % (sheet, text, store(rom, sheet, bytes(s.data), s.clen)))
    return "; ".join(out)

# Duel OBJ sheet 0x70442C (768 tiles): the step words shown in a purple box (rules lesson field; white F with D / E
# antialias on 12), in three 16-px bands; each word redrawn inside the span its Japanese used (12x16 English font).
# あと N まい (cards left, x 240-256): あと empty, まい -> "left" (white F, outline 1, transparent).
STEP = dict(ink=15, inkset=(13, 14, 15), bg=12, fonts=("en",), align="center", enh=10)
LEFT = dict(ink=15, inkset=(1, 2, 15), bg=0, fonts=("thin", "tiny"), align="left", ring=1)
# each word's rect = the sprite pieces the game shows for it (OAM dumps of the How to Play lessons, emu/tut/w*.bin):
# END 40-88 / UNTAP 88-168 / DRAW 168-216, CHARGE 40-120 / MAIN 120-168 / COST 168-216, ATTACK 0-48 / TARGET 48-112 /
# BLOCK 112-160. (Before: TARGET 48-100 / BLOCK 100-168, so BLOCK's B showed after TARGET as an 'E' and BLOCK as '3LOCK'.)
STEP_WORDS = [((40, 128, 88, 144), "END"), ((88, 128, 168, 144), "UNTAP"), ((168, 128, 216, 144), "DRAW"),
              ((40, 144, 120, 160), "CHARGE"), ((120, 144, 168, 160), "MAIN"), ((168, 144, 216, 160), "COST"),
              ((0, 160, 48, 176), "ATTACK"), ((48, 160, 112, 176), "TARGET"), ((112, 160, 160, 176), "BLOCK")]
DUEL_LABELS = ([([(0, 0, r)], (0, 1, r[2] - r[0], 15), t, STEP) for r, t in STEP_WORDS]
               + [([(0, 0, (240, 96, 256, 105))], (0, 0, 16, 9), "", LEFT),
                  ([(0, 0, (240, 112, 256, 122))], (1, 1, 16, 10), "left", LEFT)])

# The count prompt of deck tune (and of the trade screen; OAM dump emu/st/q0.bin): one strip from (64-256, 56) on to
# (0-64, 64), shown as three lines of 8-px pieces: strip x 0-80 (screen 80-160, y 48) and 80-160 (screen 80-160, y 64)
# このカードをデッキに / なんまいいれますか?, strip x 160-256 (screen 72-168, y 113) スタートで きりふだセット (START: set
# as trump card). White F (antialias 3) on 2. The glyphs are 10 px tall: their top two rows are in the window pieces
# above the bottom line (screen y 105: sheet (104-128, 32), (104-136, 40), (104-128, 48), rows 6-7), cleared to 2.
PROMPT = [(0, 0, (64, 56, 256, 64)), (192, 0, (0, 64, 64, 72))]
PSTYLE = dict(ink=15, inkset=(3, 15), bg=2, fonts=("thin", "tiny"), align="left")
PROMPT_TOPS = [(104, 32, 128, 40), (104, 40, 136, 48), (104, 48, 128, 56)]
def prompt_labels(line1, line2):
    return ([(PROMPT, (0, 0, 1, 8), "", PSTYLE), (PROMPT, (1, 0, 80, 8), line1, PSTYLE), (PROMPT, (80, 0, 81, 8), "", PSTYLE), (PROMPT, (81, 0, 160, 8), line2, PSTYLE),
             (PROMPT, (160, 0, 256, 8), "START: Set trump", PSTYLE)]
            + [([(0, 0, r)], (0, 6, r[2] - r[0], 8), "", PSTYLE) for r in PROMPT_TOPS])

# The duel's own sprite sheet (LZ 0x7E9B0, 512 tiles; in OBJ VRAM during duels, emu/tut/rram.bin): the How to Play
# lesson uses the copy 0x70442C (DUEL_LABELS), real duels this one. Words as in Duel Masters 3 (0x8B8DC there):
# あと N まい (mana / cards still to tap, x 160-191 y 96-105) -> "N left"; マナチャージ (plate x 128-207 y 0-13, light
# ink on grey 12) -> Mana Charge; パワーアップ (white 32x32 plate x 128-159 y 80-111, ink 12) -> Power / Up;
# 酔い (summoning sickness, white plate x 160-191 y 112-127) -> Sick; 相手をまっています (bar x 0-95 y 102-121,
# white ink with outline 3 on 7; its right end cap x 192-207 y 84-107, border x 205-207, held the す) -> Waiting...
DARK = dict(ink=12, inkset=(12,), bg=15, fonts=("thin", "tiny"), align="center")
DUEL_SHEET_LABELS = [
    ([(0, 0, (160, 96, 176, 106))], (0, 0, 16, 10), "", LEFT),
    ([(0, 0, (176, 96, 192, 106))], (1, 1, 16, 10), "left", LEFT),
    ([(0, 0, (128, 0, 208, 14))], (2, 3, 78, 13), "Mana Charge",
     dict(ink=15, inkset=(13, 14, 15), bg=12, fonts=("thin", "tiny"), align="center")),
    ([(0, 0, (128, 80, 160, 112))], (1, 1, 31, 31), "", DARK),          # the whole plate first (the glyphs
    ([(0, 0, (128, 80, 160, 112))], (1, 6, 31, 15), "Power", DARK),     # reach rows 2-27 / 2-14)
    ([(0, 0, (128, 80, 160, 112))], (1, 18, 31, 27), "Up", DARK),
    ([(0, 0, (160, 112, 192, 128))], (1, 1, 31, 15), "", DARK),
    ([(0, 0, (160, 112, 192, 128))], (1, 3, 31, 13), "Sick", DARK),
    ([(0, 0, (0, 102, 96, 122))], (3, 3, 96, 17), "", dict(ink=15, inkset=(3, 9, 12, 13, 15), bg=7, fonts=("thin",), align="center")),
    ([(0, 0, (192, 84, 208, 108))], (0, 5, 13, 20), "", dict(ink=15, inkset=(3, 9, 12, 13, 15), bg=7, fonts=("thin",), align="center")),
    ([(0, 0, (0, 102, 96, 122))], (5, 3, 93, 16), "Waiting...",
     dict(ink=15, inkset=(3, 9, 12, 13, 15), bg=7, fonts=("thin", "tiny"), align="center", ring=3)),
]

# "N left": the まい piece (16x16, now "left") sat below right of the number, outside the swoosh. Its frame records
# (count byte, then per piece 6 bytes attr0 / attr1 / attr2 relative to the display's centre, 0xFF between pieces):
# lesson 0x10BF23 + k * 0x24 (6 frames, tile 0x1DE), duel 0x7E251 / 0x7E26E (tile 0x196). Moved from (+15, +11) to
# (+22, 0): right of the swoosh, the word's baseline on the digit's.
LEFT_RECORDS = [0x10BF23 + k * 0x24 for k in range(6)] + [0x7E251, 0x7E26E]
LEFT_OLD, LEFT_NEW = (0x0B, 0x0F), (0x00, 0x16)

def move_left(rom):
    for a in LEFT_RECORDS:
        assert (rom[a], rom[a + 2]) in (LEFT_OLD, LEFT_NEW) and rom[a + 1] == 0 and rom[a + 3] == 0x40, hex(a)
        rom[a], rom[a + 2] = LEFT_NEW
    return "'left' moved in %d frame records" % len(LEFT_RECORDS)

BLOCKS = [
    (0x7E9B0, DUEL_SHEET_LABELS),
    (0xDB394, [(POPUP_WINDOW, (6, 2, 60, 10), "Menu", HEAD)]
              + [(POPUP_WINDOW, (34, 15 + 16 * k, 124, 25 + 16 * k), w, GREY) for k, w in enumerate(POPUP_ITEMS)]
              + [(POPUP_OVERLAYS[k], (34 - POPUP_OVERLAY_X[k], 3, 200, 13), w, WHITE) for k, w in enumerate(POPUP_ITEMS)]),
    (0xDF468, SETSEL_LABELS),
    (0x70442C, DUEL_LABELS),
    (0xE03B4, LIB_LABELS),
    (0xFA010, []),
    (0xDCB78, [([(0, 0, (0, 0, 40, 16))], (5, 1, 40, 11), "Menu", HEAD), ([(0, 0, (80, 0, 144, 16))], (5, 1, 64, 11), "Pick Up", HEAD)]
              + prompt_labels("How many copies", "to add?")),
    # the trade screen's copy (needs a link partner; not seen): tiles identical to the deck tune sheet's take over its
    # English (main()), its own prompt is redrawn here
    (0x104A90, [([(0, 0, (0, 0, 40, 16))], (5, 1, 40, 11), "Menu", HEAD), ([(0, 0, (80, 0, 144, 16))], (5, 1, 64, 11), "Pick Up", HEAD)]
               + prompt_labels("How many copies", "to give?")),
]

def phrases(s, items):
    """each phrase drawn once at screen x tx (thin font, rows 1-7 of the 8-px pieces); every piece gets its slice"""
    done = {}
    for text, tx, pieces, (ink, bg) in items:
        m = textgfx.small_mask(text, "thin")
        if len(m) != 7: m = [[0] * len(m[0])] * (7 - len(m)) + m
        for piece in pieces:
            (x0, y0, x1, y1), px = piece[:2]; blank = len(piece) > 2
            img = {}
            for x in range(x0, x1):
                for y in range(y0, y1): img[(x, y)] = bg if s.get(x, y) else 0   # transparent stays (the icon shows)
            for my, r in enumerate(m):
                for mx, v in enumerate(r):
                    X = tx + mx - px
                    if v and not blank and 0 <= X < x1 - x0: img[(x0 + X, y0 + 1 + my)] = ink
            for k, v in img.items():
                if done.get(k, v) != v: raise SystemExit("sprite text 0x%X: piece %r differs between items (%r)" % (s.addr, (x0, y0, x1, y1), text))
                done[k] = v; s.put(k[0], k[1], v)

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    rom = bytearray(open(args[0], "rb").read())
    tune0 = bytes(Sheet(rom, 0xDCB78).data); trade0 = bytes(Sheet(rom, 0x104A90).data); tune1 = None
    for sheet, labels in BLOCKS:
        s = Sheet(rom, sheet); n0 = s.nt; s.addr = sheet
        if sheet == 0x104A90:                    # the trade sheet: tiles that equal the deck tune sheet's get its English
            same = 0
            for t in range(min(len(tune0), len(trade0)) // 32):
                a, b = tune0[t * 32:t * 32 + 32], trade0[t * 32:t * 32 + 32]
                if a == b and tune1[t * 32:t * 32 + 32] != a: s.data[t * 32:t * 32 + 32] = tune1[t * 32:t * 32 + 32]; same += 1
        if sheet in PHRASES: phrases(s, PHRASES[sheet])
        if sheet == 0xFA010: strip(s, PACK_STRIP)
        for parts, rect, text, style in labels:
            v = Comp(s, parts)
            x0, y0, x1, y1 = rect
            x1 = min(x1, max(vx + r[2] - r[0] for vx, vy, r in parts))
            st = dict(style)
            for y in range(y0, y1):                  # the background only where the Japanese was (the word's rows)
                for x in range(x0, x1):
                    if v.get(x, y) in st["inkset"]: v.put(x, y, st["bg"])
            if st.get("enh"):                       # one size for a whole set of words: English font at a fixed height
                m = textgfx.en_mask(text, 1); h = st["enh"]
                if round(len(m[0]) * h / len(m)) > x1 - x0 - 2: m = textgfx.small_mask(text, "thin")      # squeezed, its letters would touch
                m = textgfx.resample(m, min(x1 - x0 - 2, len(m[0]), max(1, round(len(m[0]) * h / len(m)))), h)
                tx = x0 + (x1 - x0 - len(m[0])) // 2; ty = y0 + (y1 - y0 - h) // 2
                for yy in range(h):
                    for xx in range(len(m[0])):
                        if m[yy][xx]: v.put(tx + xx, ty + yy, st["ink"])
                continue
            textgfx.label(v, (x0, y0, x1, y1), text, ink=st["ink"], inkset=st["inkset"], fonts=st["fonts"],
                          align=st["align"], erase=False, ring=st.get("ring"))
        if sheet == 0xDCB78: tune1 = bytes(s.data)
        print("sprite text 0x%X: %d words, %s" % (sheet, len(labels), store(rom, sheet, bytes(s.data), s.clen)))
        if "--png" in sys.argv:
            from gfxinspect import PAL
            from montage import write_rgb
            W, H = 256, 8 * ((s.nt + 31) // 32)
            write_rgb(os.path.join(sys.argv[sys.argv.index("--png") + 1], "obj_%X.png" % sheet), W * 3, H * 3,
                      [[PAL[s.get(x // 3, y // 3) or 0] for x in range(W * 3)] for y in range(H * 3)])
    print(sprite_titles(rom))
    print(move_left(rom))
    open(args[0], "wb").write(rom)

if __name__ == "__main__":
    main()
