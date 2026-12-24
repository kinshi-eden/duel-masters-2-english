"""gfxcore.py - helpers shared by the Duel Masters 2 graphics steps (copied from the Duel Masters 3 project:
compress() and find_free() from panel_gfx.py, the 3x7 capitals G from cardlist_gfx.py).
Free space for moved graphics: 0xC00000-0xEFFFFF of the 16 MB ROM (text is at 0x800000-0xBFFFFF, the VWF code and
fonts at 0xF00000)."""
import os, zlib
def jp_rom():
    """the Japanese ROM in the project folder, under either name (as build.py finds it)"""
    B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for name in ("Duel Masters 2 - Kirifuda Shoubu Ver. (Japan).gba", "dm2.gba"):
        p = os.path.join(B, name)
        d = open(p, "rb").read() if os.path.exists(p) else b""
        if zlib.crc32(d) & 0xFFFFFFFF == 0x4D6A5E1D: return d
    raise SystemExit("no Japanese ROM in %s" % B)

def compress(data):
    """GBA LZ77 (type 0x10), greedy, displacement >= 2 so it is safe for VRAM decompression. Takes the longest match
    in the last 4096 bytes, the nearest one if several are equally long (rfind, so that the search runs in C)."""
    data = bytes(data); n = len(data); i = 0
    out = bytearray([0x10, n & 255, n >> 8 & 255, n >> 16 & 255])
    while i < n:
        flagpos = len(out); out.append(0); flags = 0
        for k in range(8):
            if i >= n: break
            best = 0; j = i - 1; lo = max(0, i - 4096); top = min(18, n - i)
            while best < top:                       # the nearest longer match lies at or before the current one
                want = max(3, best + 1)
                if want > top: break
                p = data.rfind(data[i:i + want], lo, j - (best == 0) + want)
                if p < 0: break
                j = p; best = want
                while best < top and data[p + best] == data[i + best]: best += 1
            if best:
                flags |= 0x80 >> k
                v = (best - 3) << 12 | (i - j - 1)
                out += bytes([v >> 8, v & 255]); i += best
            else:
                out.append(data[i]); i += 1
        out[flagpos] = flags
    while len(out) % 4: out.append(0)
    return bytes(out)

FREE_END = 0xF00000
def find_free(d, n, start=0xC00000, end=FREE_END, quiet=False):
    """first run of n free (0xFF) bytes in [start, end), 4-aligned, with 16 bytes of margin. The fixed areas above
    FREE_END belong to other build steps and are never handed out. No room: SystemExit (None with quiet=True)."""
    # (the search for the run itself is one find() over the file, so that it runs in C)
    i = d.find(b"\xFF" * (n + 32), start, min(len(d), end))
    if i >= 0: return (i + 16 + 3) & ~3
    if quiet: return None
    raise SystemExit("no free space for %d bytes between 0x%X and 0x%X" % (n, start, end))


G = {
 'A': [".#.", "#.#", "#.#", "###", "#.#", "#.#", "#.#"], 'B': ["##.", "#.#", "#.#", "##.", "#.#", "#.#", "##."],
 'C': [".##", "#..", "#..", "#..", "#..", "#..", ".##"], 'D': ["##.", "#.#", "#.#", "#.#", "#.#", "#.#", "##."],
 'E': ["###", "#..", "#..", "##.", "#..", "#..", "###"], 'F': ["###", "#..", "#..", "##.", "#..", "#..", "#.."],
 'G': [".##", "#..", "#..", "#.#", "#.#", "#.#", ".##"], 'H': ["#.#", "#.#", "#.#", "###", "#.#", "#.#", "#.#"],
 'I': ["###", ".#.", ".#.", ".#.", ".#.", ".#.", "###"], 'J': ["..#", "..#", "..#", "..#", "..#", "#.#", ".#."],
 'K': ["#.#", "#.#", "##.", "#..", "##.", "#.#", "#.#"], 'L': ["#..", "#..", "#..", "#..", "#..", "#..", "###"],
 'M': ["#.#", "###", "###", "#.#", "#.#", "#.#", "#.#"], 'N': ["##.", "#.#", "#.#", "#.#", "#.#", "#.#", "#.#"],
 'O': [".#.", "#.#", "#.#", "#.#", "#.#", "#.#", ".#."], 'P': ["##.", "#.#", "#.#", "##.", "#..", "#..", "#.."],
 'Q': [".#.", "#.#", "#.#", "#.#", "#.#", "##.", ".##"], 'R': ["##.", "#.#", "#.#", "##.", "#.#", "#.#", "#.#"],
 'S': [".##", "#..", "#..", ".#.", "..#", "..#", "##."], 'T': ["###", ".#.", ".#.", ".#.", ".#.", ".#.", ".#."],
 'U': ["#.#", "#.#", "#.#", "#.#", "#.#", "#.#", "###"], 'V': ["#.#", "#.#", "#.#", "#.#", "#.#", ".#.", ".#."],
 'W': ["#.#", "#.#", "#.#", "#.#", "###", "###", "#.#"], 'X': ["#.#", "#.#", ".#.", ".#.", ".#.", "#.#", "#.#"],
 'Y': ["#.#", "#.#", "#.#", ".#.", ".#.", ".#.", ".#."], 'Z': ["###", "..#", "..#", ".#.", "#..", "#..", "###"],
 "'": [".#.", ".#.", "...", "...", "...", "...", "..."], '-': ["...", "...", "...", "###", "...", "...", "..."],
 '.': ["...", "...", "...", "...", "...", "...", ".#."], ' ': ["..."] * 7,
 '0': ["###", "#.#", "#.#", "#.#", "#.#", "#.#", "###"], '1': [".#.", "##.", ".#.", ".#.", ".#.", ".#.", "###"],
 '2': ["##.", "..#", "..#", ".#.", "#..", "#..", "###"], '3': ["##.", "..#", "..#", ".#.", "..#", "..#", "##."],
 '4': ["#.#", "#.#", "#.#", "###", "..#", "..#", "..#"], '5': ["###", "#..", "#..", "##.", "..#", "..#", "##."],
 '6': [".##", "#..", "#..", "##.", "#.#", "#.#", ".#."], '7': ["###", "..#", "..#", ".#.", ".#.", ".#.", ".#."],
 '8': [".#.", "#.#", "#.#", ".#.", "#.#", "#.#", ".#."], '9': [".#.", "#.#", "#.#", ".##", "..#", "..#", "##."],
 '!': [".#.", ".#.", ".#.", ".#.", ".#.", "...", ".#."], '?': ["##.", "..#", "..#", ".#.", ".#.", "...", ".#."],
 ':': ["...", ".#.", "...", "...", "...", ".#.", "..."], '/': ["..#", "..#", ".#.", ".#.", ".#.", "#..", "#.."],
}
