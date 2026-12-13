"""lessoncard_gfx.py ROM    the big card pictures of the How to Play lessons (Duel Masters 2)
The lessons show two cards from sheets of their own (8bpp LZ, 248 tiles, the card picture's tiles in another order
plus lesson tiles): 0x706724 = Forest Hornet (card 108, the Main Step lesson) and 0x708EA8 = Terror Pit
(デーモン・ハンド, card 57, the shield trigger in Attack and Block). cardface_gfx.py (run before this step) redraws the
name bars of the table pictures only, so these kept the Japanese names. Every tile of the original table picture
that cardface_gfx.py changed is looked up in the original lesson sheet by its exact pixels; where it occurs exactly
once (allowing the palette indices the lesson copy uses instead, learnt from the closest tiles), the sheet gets the
English pixels. Plain tiles (one or two colours) are left alone: their match could be chance."""
import sys, os, struct
from collections import Counter
T = os.path.dirname(os.path.abspath(__file__)); B = os.path.dirname(T); sys.path.insert(0, T)
from lzscan import lz77
from menu_gfx import store, live_addr

TABLE = 0x6E6290
SHEETS = [(0x706724, 108), (0x708EA8, 57)]

def picture(rom, card):
    a = struct.unpack_from("<I", rom, TABLE + 8 * (card - 1))[0] - 0x08000000
    return lz77(bytes(rom), a)[0]

def main():
    rom = bytearray(open(sys.argv[1], "rb").read())
    jp = open(os.path.join(B, "dm2.gba"), "rb").read()
    for sheet, card in SHEETS:
        old, new = picture(jp, card), picture(rom, card)
        orig = lz77(jp, sheet)[0]
        a = live_addr(rom, sheet)
        data, clen = lz77(bytes(rom), a)[:2]; data = bytearray(data)
        nt = len(orig) // 64
        tile = lambda d, t: d[t * 64:t * 64 + 64]
        changed = [t for t in range(len(old) // 64) if tile(old, t) != tile(new, t) and len(set(tile(old, t))) > 2]
        # the lesson's copy may use other palette indices for some colours (Forest Hornet: the name ink 0x61 is
        # 0x60 there): learn them from each changed tile's closest sheet tile
        pairs = Counter()
        for t in changed:
            o = tile(old, t)
            u = max(range(nt), key=lambda u: sum(x == y for x, y in zip(o, tile(orig, u))))
            pairs.update((x, y) for x, y in zip(o, tile(orig, u)) if x != y)
        M = {x: y for (x, y), k in pairs.items() if k >= 10}
        done = missing = 0
        for t in changed:
            o, n = tile(old, t), tile(new, t)
            hits = [u for u in range(nt) if all(y == M.get(x, x) for x, y in zip(o, tile(orig, u)))]
            if len(hits) != 1: missing += 1; continue
            u = hits[0]
            data[u * 64:u * 64 + 64] = bytes(M.get(y, y) if y != x else z for x, y, z in zip(o, n, tile(orig, u)))
            done += 1
        print("lesson card 0x%X (card %d): %d tiles English, %d not found, colours %s, %s"
              % (sheet, card, done, missing, {"%02X" % x: "%02X" % y for x, y in M.items()},
                 store(rom, a, bytes(data), clen)))
    open(sys.argv[1], "wb").write(rom)

if __name__ == "__main__":
    main()
