"""gfxcore.py - helpers shared by the Duel Masters 2 graphics steps (copied from the Duel Masters 3 project:
compress() and find_free() from panel_gfx.py, the 3x7 capitals G from cardlist_gfx.py).
Free space for moved graphics: 0xC00000-0xEFFFFF of the 16 MB ROM (text is at 0x800000-0xBFFFFF, the VWF code and
fonts at 0xF00000)."""
def compress(data):
    """GBA LZ77 (type 0x10), greedy, displacement >= 2 so it is safe for VRAM decompression"""
    out = bytearray([0x10, len(data) & 255, len(data) >> 8 & 255, len(data) >> 16 & 255])
    i = 0; n = len(data); pos = {}
    def add(j):
        if j + 3 <= n: pos.setdefault(data[j:j + 3], []).append(j)
    nxt = 0
    while i < n:
        flagpos = len(out); out.append(0); flags = 0
        for k in range(8):
            if i >= n: break
            while nxt < i: add(nxt); nxt += 1
            best_len, best_d = 0, 0
            for j in reversed(pos.get(data[i:i + 3], [])):
                d = i - j
                if d > 4096: break
                if d < 2: continue
                l = 0
                while l < 18 and i + l < n and data[i + l - d] == data[i + l]: l += 1
                if l > best_len: best_len, best_d = l, d
                if l == 18: break
            if best_len >= 3:
                flags |= 0x80 >> k
                v = (best_len - 3) << 12 | (best_d - 1)
                out += bytes([v >> 8, v & 255]); i += best_len
            else:
                out.append(data[i]); i += 1
        out[flagpos] = flags
    while len(out) % 4: out.append(0)
    return bytes(out)


FREE_END = 0xF00000
def find_free(d, n, start=0xC00000, end=FREE_END, quiet=False):
    """first run of n free (0xFF) bytes in [start, end), 4-aligned, with 16 bytes of margin. The fixed areas above
    FREE_END belong to other build steps and are never handed out. No room: SystemExit (None with quiet=True)."""
    run = 0; i = start
    while i < min(len(d), end):
        if d[i] == 0xFF:
            run += 1
            if run >= n + 32:
                p = (i - run + 1 + 16 + 3) & ~3
                if p + n <= i + 1: return p
        else: run = 0
        i += 1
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
