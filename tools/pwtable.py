"""pwtable.py ROM OUT.asm | pwtable.py ROM --readme    English passwords (Duel Masters 2)
The password check (DM Center > Password, 0x0803687E) compares the 8-byte input 0x02019DF6 with the 79 entries of
8 character codes at 0x6EA398 (index in r12, loop bound `cmp r0, #0x4E` at 0x080368E4; short ones end in spaces
0x20). Everything after the loop takes the reward and the used flag from that index (r7 = index << 16 at
0x080368F4: rewards 0-9 cards with a bit mask at save + 0x15F8, 10 DP, 11-16 sets, 17 ending, 18-78 deck recipes
with a byte at save + 0x19D7 + index). As in Duel Masters 3 every password gets an English one typed on the ABC tab
(A-Z = 0x41-0x5A, 0-9 = 0x30-0x39): the table becomes the 79 originals + these 79 (entries 79-157), the loop bound
157, and vwf.asm pw_map maps a match 79-157 back to 0-78, so both words give the same reward and share one used flag.
OUT.asm (included by vwf.asm) = label pw_table, 158 x 8 bytes. --readme rewrites the password list in
release/README.txt (English word first, the Japanese one as the alternative)."""
import sys, os, re
T = os.path.dirname(os.path.abspath(__file__)); B = os.path.dirname(T); sys.path.insert(0, T)

TABLE, N = 0x6EA398, 79
# the English password of each original (named after its reward)
EN = ["AQUAHUNT", "STONEMAN", "GALBERUS", "PARTHIA", "PEARL", "KAZAMIRA", "EMPEROR", "TWILIGHT", "GANZO", "VERDANT",
      "WANTDP",
      "ALLSET1", "ALLSET2", "ALLSET3", "ALLSET4", "ALLSET5", "ALLSET6",
      "THEEND",
      "SHOBEAT", "BEATSINK", "SPLASH", "PWDRAGON", "NITRO", "DREADRED", "KNIGHT", "DIAMOND", "MELON", "AQUADIAS",
      "PWMELON", "TAPSTORM", "BLKFIRE", "MONOBLK", "DKCYCLE", "DARKONE", "SINEATER", "SPECTER", "LVTURBO", "LOVETRIG",
      "PRETTY", "LOVEREEF", "LOVESOUL", "AQUAGYU", "GYUJIROX", "THEGYU", "GYUSPARK", "FURINKAZ", "FLASH", "THUNDER",
      "SURLING", "HEATUP", "GUILTY", "HANDJAM", "DECKJAM", "HYDROJAM", "DECKJAM2", "JAMILAND", "NOBLOCK", "CRYSTAL",
      "LEVIATHN", "RAZOR", "HANDHOSE", "REAPER", "BUGARMY", "BUGCORPS", "MINIONS", "LEGION", "BUGHORDE", "BUGSWARM",
      "REKUHORN", "TRICO", "REKULAND", "KEEPER", "KINGFAT", "MIXEDEVO", "DRAGRUSH", "BLUSPARK", "GAIMAN", "AQUASOUL",
      "LOSTTURB"]

def entries(rom):
    jp = [bytes(rom[TABLE + 8 * i:TABLE + 8 * i + 8]) for i in range(N)]
    assert len(EN) == N, len(EN)
    en = []
    for w in EN:
        assert 1 <= len(w) <= 8 and re.fullmatch(r"[A-Z0-9]+", w), w
        en.append(w.encode("ascii").ljust(8, b" "))
    assert len(set(jp + en)) == 2 * N, "an English password equals another password"
    return jp, en

def main():
    rom = open(sys.argv[1], "rb").read()
    jp, en = entries(rom)
    if sys.argv[2] == "--readme": return readme(jp)
    with open(sys.argv[2], "w", encoding="ascii", newline="\n") as f:
        f.write("; Passwords: entries 0-78 = the originals (0x6EA398), 79-157 = the English ones (tools/pwtable.py)\n")
        f.write(".align 4\npw_table:\n")
        for i, e in enumerate(jp + en):
            f.write("    .byte %s   ; %d%s\n" % (", ".join("0x%02X" % b for b in e), i, " " + EN[i - N] if i >= N else ""))

def readme(jp):
    """the README's list: No., English, Japanese, reward (the reward column of the current list is kept)"""
    p = os.path.join(B, "release", "README.txt")
    s = open(p, encoding="utf-8").read()
    start = s.index("  No. "); end = s.index("\n\n", start)
    gives_re = re.compile(r"(card: .+|5000 DP|all Set \d cards|shows the ending|deck recipe: .+)$")
    rows = []
    for line in s[start:end].split("\n")[1:]:
        m = re.match(r" +(\d+)  (.*)$", line); g = gives_re.search(line)
        mid = line[m.start(2):g.start()].strip()
        if mid.startswith(EN[int(m.group(1)) - 1] + " "): mid = mid[len(EN[int(m.group(1)) - 1]):].strip()   # rerun
        rows.append((int(m.group(1)), mid.split("  ")[0], g.group(1)))
    if len(rows) != N: raise SystemExit("README: %d password rows found" % len(rows))
    lines = ["  No. English    Japanese          Gives"]
    lines += ["  %2d  %-9s  %s%s%s" % (no, EN[no - 1], pw, " " * max(2, 18 - width(pw)), gives) for no, pw, gives in rows]
    open(p, "w", encoding="utf-8", newline="\n").write(s[:start] + "\n".join(lines) + s[end:])

def width(t):                                  # display width: kana and full-width signs count 2
    import unicodedata
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in t)

if __name__ == "__main__":
    main()
