"""listtype.py ROM OUT.bin    English text for the 'type' card lists (vwf.asm list_row, table C; Duel Masters 2)
Table C (0x66C466, 27 cells = 0x36 bytes per card, by card id) is the one-row card line of the deck-tune hover bar:
its name cells 4-15 hold the creature's race, or for a spell the spell's own (sometimes abbreviated) name, in list-font
kana. A creature gets the English race of its card database record (0x15CBCC, byte 1 = race id 1-48 = bank 1339DC
entries 112-159; reading the kana back missed the abbreviated Armored Dragon / Wyvern rows and Gel Fish). For a
spell (race 0) the kana are read back through list B (0x6587C0, card names in the same font) and matched against the
race list; anything else gets the card's English short name (banks 1376BC / 1383E8).
OUT: u16 offsets (from the start of OUT) for card ids 0-500, then the strings in the game's encoding, each ending FF.
Second output (OUT with "_a" before the extension): list A (0x666E6E, deck-tune left list, 0x2C per row) is NOT in
card-id order (sorted by set / civilization): 500 u16 card ids, one per row, found by reading the row's kana back
(exact name first, else the names it is a prefix of: the row holds 10 cells; of several, the id nearest the row
number, for same-name reprints); rows without a name or with no readable cell get id 0 (blank),
unreadable ones keep k + 1.
ROM must be the original (Japanese tiles in the list tables)."""
import sys, os, re, struct
T = os.path.dirname(os.path.abspath(__file__)); B = os.path.dirname(T); sys.path.insert(0, T)
from codec import encode

LIST_B, TABLE_C, LIST_A, CARDS = 0x6587C0, 0x66C466, 0x666E6E, 500
DB = 0x15CBCC                     # card database, 28 bytes per card id
RACES = range(112, 160)

def ents(path):
    s = open(path, encoding="utf-8").read()
    return {int(m.group(2)): m.group(3).rstrip("\n").strip("　 ")
            for m in re.finditer(r"^#### ([0-9A-F]{6}):(\d{3}) [^\n]*\n((?:(?!#### ).*\n?)*)", s, re.M)}

def bank(d, name):
    a = ents(os.path.join(B, d, "bank_%s.txt" % name)); return [a[i] for i in sorted(a)]

def main():
    rom = open(sys.argv[1], "rb").read()
    jp = bank("script_jp", "1376BC") + bank("script_jp", "1383E8")
    en = bank("script_en", "1376BC") + bank("script_en", "1383E8")
    sj, se = ents(os.path.join(B, "script_jp", "bank_1339DC.txt")), ents(os.path.join(B, "script_en", "bank_1339DC.txt"))
    races = [(sj[i], se[i]) for i in RACES]
    tmap = {}
    for cid in range(1, 481):
        cells = [c for c in struct.unpack_from("<12H", rom, LIST_B + 0x40 * (cid - 1) + 6) if c != 0xCE]
        for t, ch in zip(cells, jp[cid]): tmap.setdefault(t, ch)
    ids = []; guessed = 0
    for k in range(CARDS):
        cells = [c for c in struct.unpack_from("<10H", rom, LIST_A + 0x2C * k) if c != 0xCE]
        s = "".join(tmap.get(c, "\0") for c in cells)
        cid = k + 1 if cells else 0       # a row without name cells stays blank (id 0 has no name)
        if cells:
            pat = re.compile("^" + "".join("." if ch == "\0" else re.escape(ch) for ch in s))
            exact = [i for i in range(1, len(jp)) if pat.match(jp[i]) and len(jp[i]) == len(s)]
            pref = [i for i in range(1, len(jp)) if pat.match(jp[i])]
            if all(ch == "\0" for ch in s): cid = 0           # no readable cell (rows past the list: tile 0)
            elif exact or pref:
                # several cards fit (reprints with the same name: Spiral Gate 48 / 408, Death Smoke 71 / 432,
                # Dimension Gate 120 / 479): the rows follow the sets, so the id nearest the row number wins
                cid = min(exact or pref, key=lambda i: abs(i - (k + 1)))
            else: guessed += 1
        ids.append(cid)
    base, ext = os.path.splitext(sys.argv[2])
    open(base + "_a" + ext, "wb").write(struct.pack("<%dH" % CARDS, *ids))
    out = []; nrace = 0
    races_en = bank("script_en", "1339DC")
    for cid in range(CARDS + 1):
        text = en[cid] if cid < len(en) else ""
        race = rom[DB + 28 * cid + 1] if 1 <= cid <= 497 else 0   # 498-500 are not cards
        if race:                      # a creature: its race from the card database (byte 1 = race id, 1-48 =
            text = races_en[RACES.start + race - 1]; nrace += 1      # entries 112-159; spells have 0)
        elif 1 <= cid <= CARDS:
            cells = struct.unpack_from("<12H", rom, TABLE_C + 0x36 * (cid - 1) + 8)
            s = "".join(tmap.get(c, "?") for c in cells if c != 0xCE).rstrip("?")
            pat = re.compile("^" + re.escape(s).replace(r"\?", ".") + "$")
            hit = [e for j, e in races if pat.match(j)]
            m = re.match(r"^[A-Z]・(.+)$", s)
            if not hit and m: hit = [e for j, e in races if j.endswith("・" + m.group(1))]
            if len(hit) == 1: text = hit[0]; nrace += 1
        out.append(encode(text) + b"\xFF")
    tab = bytearray(); pos = 2 * len(out)
    for b in out: tab += struct.pack("<H", pos); pos += len(b)
    data = bytes(tab) + b"".join(out)
    assert len(data) < 0x10000
    open(sys.argv[2], "wb").write(data)
    print("list types: %d races, %d names, %d bytes; list A: %d rows out of id order, %d unread" %
          (nrace, CARDS - nrace, len(data), sum(1 for k in range(CARDS) if ids[k] != k + 1), guessed))

if __name__ == "__main__":
    main()
