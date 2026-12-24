"""insert.py ROM SCRIPTDIR OUT.gba [OUT.bps]   (Duel Masters 2 version of the Duel Masters 3 tool)
Reads bank_*.txt script files (format written by extract.py), encodes every entry and, for each entry whose
bytes differ from the original, writes the new string into free space and repoints it:
 - the bank's pointer-table entry, and
 - every other 4-byte-aligned word before the text area (0x127BE8, code literal pools) equal to the old pointer.
Identical new strings share space. The ROM is always expanded to 16 MB; text goes to 0x800000-0xBFFFFF (the 8 MB
ROM has only ~190 KB of padding, used for the VWF code and fonts at 0x7D0000). Writes OUT.gba and, if given, a BPS
patch."""
import sys, os, re, struct, zlib
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from codec import encode, CANON
from strtables import raw_string
HDR = re.compile(r"^#### ([0-9A-F]{6}):(\d{3}) @([0-9A-F]{6}) term=([0-9A-F]{2})$", re.M)
TEXT_START, TEXT_END = 0x800000, 0xC00000
TEXT_LO = 0x127BE8                 # start of the original text area (extract.py)  # 0xC00000-0xFFFFFF: room for moved graphics
MAX_LINE = 226         # pixels per text-box line: text starts at x 8, the border column at x 232; the last 2 px of
                       # an English line are spacing, which vwf.asm fill12 does not map (DM3: 228)
# card-detail text scroll limit: 8-byte records per card id 0-499 at 0x161634 (u16 (lines - 3) * 16 of the kanji
# card text, u16 flags, u32 pointer); found by matching the Japanese line counts. Only the low u16 is rewritten.
SCROLL_TABLE = 0x161634
SCROLL_STRIDE = 8
SCROLL_ENTRIES = 500
SCROLL_TEXT = (0x13C2BC, 0x14047C)            # kanji card text, index = card id (256 + 242 entries)
SCROLL_BANKS = {0x13C2BC, 0x14047C, 0x12CBF8, 0x12DD90}
NUMBER_PX = 10        # assumed width of <CMD 07> / <CMD 08> (a number of one digit)
NAME_PX = 6 * 12      # assumed width of <CMD 0A> / <CMD 0B> (player name, up to 6 wide capitals) ...
CARD_PX = 123         # ... in the duel messages the widest short card name (Bolmeteus Steel D.)
CARD_BANKS = {0x134680, 0x144F7C}
DUEL_BLOCKS = 18      # tile blocks (24 px of a line) in the duel's text box; the 19th overwrites the first letters of the page
NAME_KIND = {(0x144F7C, i): NAME_PX for i in (24, 25, 26, 191)}                    # players: who goes first, who wins
NAME_KIND[(0x144F7C, 16)] = 121                                                    # widest card with a shield trigger
NAME_KIND.update({k: CARD_PX for k in ((0x1339DC, 2), (0x1339DC, 68), (0x14290C, 226), (0x14B858, 120))})
NAME_KIND.update({(0x12FCBC, i): CARD_PX for i in (122, 126, *range(247, 252))})      # how many copies: deck, trade
NAME_KIND.update({(0x1321A4, i): CARD_PX for i in range(92, 97)})
import json as _json
_WPATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build", "en_widths.json")
EN_W = {int(k, 16): v for k, v in _json.load(open(_WPATH)).items()} if os.path.exists(_WPATH) else {}

def line_widths(text, name=NAME_PX, number=NUMBER_PX):
    """pixel width per line with the VWF: ASCII from the English font, other glyphs 12 px, tags 0, inserted names
    (<CMD 0A>, <CMD 0B>) `name` px"""
    out = []
    for line in re.split(r"<wait>\n?|\n|<F7>", text):
        w = 0
        for m in re.finditer(r"<CMD 0[78AB]>|<[^>]*>|\[[0-9A-F]{2}\]|\{F0[0-9A-F]{2}\}|\{K[0-9A-F]{3}\}|(.)", line):
            t = m.group(0)
            if t in ("<CMD 0A>", "<CMD 0B>"): w += name
            elif t in ("<CMD 07>", "<CMD 08>"): w += number
            elif m.group(1) is None: w += 0 if t.startswith("<") else 12
            else:
                b = encode(t)
                w += EN_W.get(b[0], 12) if len(b) == 1 and 0x20 <= b[0] <= 0x7F and not ('぀' <= t <= 'ヿ') else 12
        out.append(w)
    return out

def parse(path):
    t = open(path, encoding="utf-8").read()
    ms = list(HDR.finditer(t)); out = []
    for i, m in enumerate(ms):
        end = ms[i + 1].start() if i + 1 < len(ms) else len(t)
        body = t[m.end() + 1:end]
        if body.endswith("\n"): body = body[:-1]
        out.append((int(m.group(1), 16), int(m.group(2)), int(m.group(3), 16), int(m.group(4), 16), body))
    return out

def bps(src, dst):
    def num(n):
        o = bytearray()
        while True:
            x = n & 0x7F; n >>= 7
            if n == 0: o.append(0x80 | x); return bytes(o)
            o.append(x); n -= 1
    out = bytearray(b"BPS1") + num(len(src)) + num(len(dst)) + num(0)
    i = 0; n = len(dst); trel = 0                  # trel: BPS targetRelativeOffset
    def same(k): return k < len(src) and src[k] == dst[k]
    def emit_literal(a, b):
        """dst[a:b] as TargetRead, with runs of one repeated byte (16+) as TargetCopy of the byte before"""
        nonlocal out, trel
        k = a
        while k < b:
            r = k
            while r < b and dst[r] == dst[k]: r += 1
            if r - k >= 16:
                out += num((0 << 2) | 1) + dst[k:k + 1]                       # the byte once
                off = k - trel; trel = k + (r - k - 1)
                out += num(((r - k - 2) << 2) | 3) + num((abs(off) << 1) | (1 if off < 0 else 0))
                k = r
            else:
                e = k
                while e < b:                      # literal stretch up to the next long run
                    r2 = e
                    while r2 < b and dst[r2] == dst[e]: r2 += 1
                    if r2 - e >= 16: break
                    e = r2
                out += num(((e - k - 1) << 2) | 1) + dst[k:e]; k = e
    while i < n:
        j = i
        while j < n and same(j): j += 1
        if j > i:                                  # SourceRead run
            out += num(((j - i - 1) << 2) | 0); i = j; continue
        j = i
        while j < n and not (same(j) and j + 1 < n and same(j + 1)): j += 1
        emit_literal(i, j); i = j
    out += struct.pack("<III", zlib.crc32(src) & 0xffffffff, zlib.crc32(dst) & 0xffffffff, 0)
    out[-4:] = struct.pack("<I", zlib.crc32(bytes(out[:-4])) & 0xffffffff)
    return bytes(out)

def main():
    rom, sdir, outp = sys.argv[1], sys.argv[2], sys.argv[3]
    src = open(rom, "rb").read(); d = bytearray(src)
    assert len(d) == 0x800000, "expects the 8 MB Japanese ROM"
    d += bytes([0xFF]) * (0x1000000 - len(d))
    words = None
    cur, limit = TEXT_START, TEXT_END
    placed = {}; moved = 0; extra_refs = 0; unchanged = 0
    for f in sorted(os.listdir(sdir)):
        if not (f.startswith("bank_") and f.endswith(".txt")): continue
        for table, idx, off, term, text in parse(os.path.join(sdir, f)):
            bad = [c for c in text if CANON.get(c, ('', 0))[1] >= 0x300]
            if bad: raise SystemExit("%06X:%03d: DM2 cannot print %s (its text reader knows no F3 codes)" % (table, idx, "".join(bad)))
            new = encode(text) + bytes([term])
            old, oterm = raw_string(src, off)
            if new == old + bytes([oterm]): unchanged += 1; continue
            # card rules text is shown in a scrolling box (any number of lines, 216 px wide)
            for page in ([] if table in SCROLL_BANKS else re.split(r"<wait>\n?", text)):
                if len([l for l in page.split("\n") if re.sub(r"<[^>]*>", "", l)]) > 2:
                    print("WARNING %06X:%03d has a page with more than 2 lines: %r" % (table, idx, page[:60]))
            name = NAME_KIND.get((table, idx), CARD_PX if table in CARD_BANKS else NAME_PX)
            for page in (re.split(r"<wait>\n?|<F7>", text) if table in CARD_BANKS else []):
                blocks = sum(-(-w // 24) for w in line_widths(page, name, 2 * NUMBER_PX + 2))      # (a number can have two digits)
                if blocks > DUEL_BLOCKS: print("WARNING %06X:%03d needs %d tile blocks, the duel box has %d: %r" % (table, idx, blocks, DUEL_BLOCKS, page[:60]))
            widths = line_widths(text, name)
            if any(w > MAX_LINE for w in widths):
                print("WARNING %06X:%03d has a line wider than %d px: %s" % (table, idx, MAX_LINE, max(widths)))
            if new not in placed:
                if cur + len(new) > limit: raise SystemExit("out of space")
                d[cur:cur + len(new)] = new; placed[new] = cur; cur += len(new)
            newptr = 0x08000000 + placed[new]; oldptr = 0x08000000 + off
            d[table + 4 * idx:table + 4 * idx + 4] = struct.pack("<I", newptr); moved += 1
            if words is None:
                # other direct references to text strings (code literals, tables). Compressed graphics are
                # skipped: their bytes can look like a text pointer by chance (7 card pictures contain such
                # words, and rewriting them broke the pictures)
                import json
                lz = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lzblocks.json")))
                inlz = bytearray(len(src) // 4 + 1)
                for a, _, c in lz:
                    for k in range(a // 4, (a + c + 3) // 4): inlz[k] = 1
                words = {}
                # only the code area before the text (literal pools): every aligned word after it that equals a
                # text pointer is data by chance (47 in DM2: raw tile maps 0x6B8FE8 / 0x6FED5C / 0x702DC0 with
                # 0x0813 0x0813 = 0x08130813, byte tables at 0x183BE4.. / 0x1D1FA8), and rewriting broke them
                for i in range(0, min(len(src), TEXT_LO) - 3, 4):
                    if inlz[i // 4]: continue
                    w = struct.unpack_from("<I", src, i)[0]
                    if 0x08127BE8 <= w < 0x08156000: words.setdefault(w, []).append(i)
            for i in words.get(oldptr, []):
                if i != table + 4 * idx and struct.unpack_from("<I", d, i)[0] == oldptr:
                    d[i:i + 4] = struct.pack("<I", newptr); extra_refs += 1
    # the card-detail box scrolls up to a per-card limit read from a table (see SCROLL_TABLE); recompute it from
    # the (translated) kanji card text
    texts = {}
    for f in sorted(os.listdir(sdir)):
        if f.startswith("bank_") and f.endswith(".txt"):
            for table, idx, off, term, text in parse(os.path.join(sdir, f)): texts[(table, idx)] = text
    fixed = 0
    for n, bank in enumerate(SCROLL_TEXT):
        for idx in range(256):
            if (bank, idx) not in texts: continue
            t = texts[(bank, idx)]
            lines = len(t.split(chr(10))) if t.strip("　 " + chr(10)) else 0
            if n * 256 + idx >= SCROLL_ENTRIES: continue
            a = SCROLL_TABLE + SCROLL_STRIDE * (n * 256 + idx)
            old = struct.unpack_from("<I", d, a)[0]
            new = (old & 0xFFFF0000) | max(0, lines - 3) * 16
            if new != old: struct.pack_into("<I", d, a, new); fixed += 1
    print("card text scroll limits updated:", fixed)
    open(outp, "wb").write(d)
    print("unchanged %d, repointed %d table entries, %d extra direct references; free space used up to 0x%X; ROM size %d MB"
          % (unchanged, moved, extra_refs, cur, len(d) >> 20))
    if len(sys.argv) > 4:
        open(sys.argv[4], "wb").write(bps(src, bytes(d))); print("BPS patch written:", sys.argv[4])

if __name__ == "__main__":
    main()
