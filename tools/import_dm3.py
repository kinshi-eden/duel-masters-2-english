"""import_dm3.py DM3DIR  -> translation/zz_dm3_import.txt (+ analysis/import_report.txt)
One-time import of the Duel Masters 3 English translation (patch sources in DM3DIR/translation, with their {@}/{^N}
layout tags, so merge.py lays them out again with DM2's font widths).
 - Card banks (index = card id in both games) are paired with the DM3 bank pair whose Japanese matches best at the
   same index, and take that entry's English by index. Entries whose Japanese differs from DM3's (DM2 wording)
   are listed in the report for review.
 - Every other entry takes the English of an identical Japanese string anywhere in DM3 (as DM3's own merge.py
   translation memory does).
The output is an ordinary patch file. merge.py reads it FIRST and the DM2 patch files after it, so a DM2 patch for
the same bank:idx always wins. Card text whose Japanese differs only in encoding (DM3 draws マナゾーン with other
glyph codes) is reported as "WORDING DIFFERS" too."""
import sys, os, re
sys.stdout.reconfigure(encoding="utf-8")
T = os.path.dirname(os.path.abspath(__file__)); B = os.path.dirname(T)
D3 = sys.argv[1]
HDR = re.compile(r"^#### ([0-9A-F]{6}):(\d{3})(?: .*)?$", re.M)
def entries(text):
    ms = list(HDR.finditer(text)); out = []
    for i, m in enumerate(ms):
        end = ms[i + 1].start() if i + 1 < len(ms) else len(text)
        out.append((m.group(1), int(m.group(2)), text[m.end() + 1:end].rstrip("\n")))
    return out
def banks(d):
    r = {}
    for f in os.listdir(d):
        if f.startswith("bank_") and f.endswith(".txt"):
            r[f[5:11]] = {i: b for _, i, b in entries(open(os.path.join(d, f), encoding="utf-8").read())}
    return r
jp3 = banks(os.path.join(D3, "script_jp")); jp2 = banks(os.path.join(B, "script_jp"))
offs2 = {}
for f in os.listdir(os.path.join(B, "script_jp")):
    if f.startswith("bank_") and f.endswith(".txt"):
        for m in re.finditer(r"^#### ([0-9A-F]{6}):(\d{3}) @([0-9A-F]{6})", open(os.path.join(B, "script_jp", f), encoding="utf-8").read(), re.M):
            offs2.setdefault(m.group(1), {})[int(m.group(2))] = int(m.group(3), 16)
# DM3 patches exactly as DM3's merge.py collects them (later files override earlier ones)
# 品 is DM3's triple breaker icon (a code DM2 cannot print); DM2's own icon is glyph 27A
TR = os.path.join(D3, "translation"); pat = {}
for f in sorted(os.listdir(TR)):
    if f.endswith(".txt"):
        for b, i, body in entries(open(os.path.join(TR, f), encoding="utf-8").read()):
            pat.setdefault(b, {})[i] = body.replace("品", "{K27A}")
memory = {}
for b, items in pat.items():
    for i, en in items.items():
        jp = jp3.get(b, {}).get(i)
        if jp and len(jp) > 3: memory.setdefault(jp, en)
for b, items in jp3.items():          # DM3's memory also fills untranslated DM3 entries; same result for lookups
    pass
def seq(bs, d):
    out = []
    for b in bs: out += [(b, i, d[b][i]) for i in sorted(d[b])]
    return out
# DM2 card bank groups (index = card id) and the DM3 candidates
DM2_CARD = [("128A40", "12908C"), ("130B20", "131128"), ("135838", "136984"), ("1376BC", "1383E8"),
            ("13C2BC", "14047C"), ("12CBF8", "12DD90")]          # kanji text before kana text (fallback)
DM3_CARD = [("1A8134", "1A8780"), ("1B0214", "1B081C"), ("1B5BC4", "1B6D10"), ("1B7A48", "1B8774"),
            ("1AC2EC", "1AD484"), ("1BC648", "1C0808"), ("1D7BFC", "1D8980", "1D9408"),
            ("1D4E84", "1D6070", "1D6EC4"), ("1DD300", "1E1728", "1E5234")]
out = {}; report = []; card_banks = set()
for g2 in DM2_CARD:
    s2 = seq(g2, jp2); card_banks |= set(g2)
    best = max(DM3_CARD, key=lambda g3: sum(1 for k, (x, y) in enumerate(zip(s2, seq(g3, jp3))) if x[2] == y[2] and x[2].strip()))
    s3 = seq(best, jp3); same = diff = miss = 0
    for k, (b2, i2, t2) in enumerate(s2):
        if not t2.strip(" 　\n") or k >= len(s3): continue
        b3, i3, t3 = s3[k]; en = pat.get(b3, {}).get(i3)
        if en is None: en = memory.get(t3)
        if en is None and g2 == ("12CBF8", "12DD90"):        # kana card text: the kanji text of the same card
            kb = ("13C2BC", "14047C")[k // 256]; en = out.get(kb, {}).get(k % 256)
            if en is not None: report.append("KANA TEXT FROM KANJI TEXT %s:%03d (card %d)" % (b2, i2, k))
        if en is None: miss += 1; report.append("NO ENGLISH %s:%03d (DM3 %s:%03d) %s" % (b2, i2, b3, i3, t2.replace("\n", "⏎")[:60])); continue
        out.setdefault(b2, {})[i2] = en
        if t2 == t3: same += 1
        else:
            diff += 1
            report.append("WORDING DIFFERS %s:%03d (card %d, DM3 %s:%03d)\n  DM2 %s\n  DM3 %s\n  EN  %s" % (
                b2, i2, k, b3, i3, t2.replace("\n", "⏎"), t3.replace("\n", "⏎"), en.replace("\n", "⏎")))
    print("%s <- %s: %d same, %d other wording, %d without English" % ("+".join(g2), "+".join(best), same, diff, miss))
DATA = {"154788", "1547CC", "1554D8"}     # master table, table of tables, debug menu
hit = miss = 0
for b, items in sorted(jp2.items()):
    if b in card_banks or b in DATA: continue
    for i, t in sorted(items.items()):
        if not re.sub(r"<[^>]*>|\s|　", "", t): continue
        if re.search(r"(\[[0-9A-F]{2}\].*){3}", t): continue     # pointer-table bytes read as text
        if offs2[b][i] >= int(b, 16) - 2: continue                 # unused entry pointing at its own table
        en = memory.get(t)
        if en is None: miss += 1; report.append("NEW %s:%03d %s" % (b, i, t.replace("\n", "⏎")[:80])); continue
        out.setdefault(b, {})[i] = en; hit += 1
print("other banks: %d entries from DM3, %d need a new translation" % (hit, miss))
with open(os.path.join(B, "translation", "zz_dm3_import.txt"), "w", encoding="utf-8") as f:
    f.write("# Imported from the Duel Masters 3 translation by tools/import_dm3.py (do not edit; override in other files)\n")
    for b in sorted(out):
        for i in sorted(out[b]): f.write("#### %s:%03d\n%s\n" % (b, i, out[b][i]))
os.makedirs(os.path.join(B, "analysis"), exist_ok=True)
open(os.path.join(B, "analysis", "import_report.txt"), "w", encoding="utf-8").write("\n".join(report) + "\n")
