"""rewrap_panels.py -> translation/dm2_panels_rewrap.txt
Deck description panels (bank 14F060, title line with ☹ + body) are 216 px wide (18 Japanese glyphs). The English
imported from Duel Masters 3 was wrapped with DM3's font; DM2's capitals are up to 2 px wider, so some lines are
1-11 px too wide. This rewraps the body of every such panel greedily at 216 px with DM2's widths (build/en_widths.json)
and refuses to use more lines than the Japanese panel. Run after build_font.py; the output is a normal patch file."""
import os, re, json, glob, sys
sys.stdout.reconfigure(encoding="utf-8")
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = {int(k, 16): v for k, v in json.load(open(os.path.join(B, "build", "en_widths.json"))).items()}
MAXW = 216
def width(l):
    l = re.sub(r"<[^>]*>", "", l); l = re.sub(r"\{K[0-9A-F]{3}\}|\{F0[0-9A-F]{2}\}", "　", l)
    return sum(12 if ord(c) > 0x2000 else W.get(ord(c), 12) for c in l)
HDR = re.compile(r"^#### ([0-9A-F]{6}):(\d{3})(?: .*)?$", re.M)
def entries(text):
    ms = list(HDR.finditer(text)); out = []
    for i, m in enumerate(ms):
        end = ms[i + 1].start() if i + 1 < len(ms) else len(text)
        out.append(((m.group(1), int(m.group(2))), text[m.end() + 1:end].rstrip("\n")))
    return out
src = {}
for f in sorted(glob.glob(os.path.join(B, "translation", "*.txt")), key=lambda p: (os.path.basename(p) != "zz_dm3_import.txt", p)):
    if os.path.basename(f) == "dm2_panels_rewrap.txt": continue
    for k, t in entries(open(f, encoding="utf-8").read()): src[k] = t
jp = dict(entries(open(os.path.join(B, "script_jp", "bank_14F060.txt"), encoding="utf-8").read()))
out = []; bad = 0
for k, t in sorted(src.items()):
    if k[0] != "14F060" or "☹" not in t: continue
    lines = t.split("\n")
    if all(width(l) <= MAXW for l in lines[1:]): continue
    head, body = lines[:2], " ".join(lines[2:]).split()
    new = []; cur = ""
    for w in body:
        c = (cur + " " + w) if cur else w
        if width(c) <= MAXW: cur = c
        else: new.append(cur); cur = w
    if cur: new.append(cur)
    res = head + new
    if len(res) > len(jp[k].split("\n")) or width(head[1]) > MAXW:
        print("CANNOT FIT %s:%03d (%d lines, Japanese %d)" % (k[0], k[1], len(res), len(jp[k].split("\n")))); bad += 1; continue
    out.append("#### %s:%03d\n%s\n" % (k[0], k[1], "\n".join(res)))
open(os.path.join(B, "translation", "dm2_panels_rewrap.txt"), "w", encoding="utf-8").write(
    "# made by tools/rewrap_panels.py (deck panels rewrapped at 216 px with DM2's font widths); do not edit\n" + "".join(out))
print(len(out), "panels rewrapped,", bad, "do not fit")
