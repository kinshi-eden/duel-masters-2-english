"""draft_from_dm3.py DM3DIR -> analysis/draft_review.txt, analysis/draft.txt
Translation aid for the entries import_dm3.py could not fill (no identical Japanese in DM3): finds the closest DM3
line (same index in the aligned DM3 bank first, else the best fuzzy match anywhere) and drafts its English source
(DM3 patch files, with {@} tags). The drafts are reviewed and corrected by hand into translation/dm2_*.txt; this
tool is not part of the build."""
import sys, os, re, glob, difflib
sys.stdout.reconfigure(encoding="utf-8")
T = os.path.dirname(os.path.abspath(__file__)); B = os.path.dirname(T); D3 = sys.argv[1]
ALIGN = {"144F7C": "1C53C0", "134680": "1B4A0C", "14B858": "1CB870", "154388": "1D3CCC", "14290C": "1C2CEC",
         "148B94": "1C8FDC", "14F060": "1CF078", "1339DC": "1B30D0", "12FCBC": "1AF3B0", "150338": "1D0350"}
HDR = re.compile(r"^#### ([0-9A-F]{6}):(\d{3})(?: .*)?$", re.M)
def entries(text):
    ms = list(HDR.finditer(text)); out = []
    for i, m in enumerate(ms):
        end = ms[i + 1].start() if i + 1 < len(ms) else len(text)
        out.append((m.group(1), int(m.group(2)), text[m.end() + 1:end].rstrip("\n")))
    return out
def load(d):
    r = {}
    for f in glob.glob(os.path.join(d, "bank_*.txt")):
        for b, i, t in entries(open(f, encoding="utf-8").read()): r[(b, i)] = t
    return r
jp3 = load(os.path.join(D3, "script_jp")); jp2 = load(os.path.join(B, "script_jp"))
pat = {}
for f in sorted(glob.glob(os.path.join(D3, "translation", "*.txt"))):
    for b, i, t in entries(open(f, encoding="utf-8").read()): pat[(b, i)] = t
mem = {}
for k, en in pat.items():
    if k in jp3: mem.setdefault(jp3[k], en)
def en3(k): return pat.get(k) or mem.get(jp3.get(k))
def norm(s): return re.sub(r"<wait>|\s|　|<F6>|<F7>", "", s)
cands = [(k, norm(v)) for k, v in jp3.items() if en3(k) and len(v) > 4]
rep = open(os.path.join(B, "analysis", "import_report.txt"), encoding="utf-8").read()
new = [(b, int(i)) for b, i in re.findall(r"^NEW ([0-9A-F]{6}):(\d{3})", rep, re.M)]
draft = []; review = []
for b, i in new:
    t = jp2[(b, i)]; n = norm(t); best = None; br = 0
    a = ALIGN.get(b)
    if a and (a, i) in jp3 and en3((a, i)):
        br = difflib.SequenceMatcher(None, n, norm(jp3[(a, i)]), autojunk=False).ratio(); best = (a, i)
    if br < 0.75:
        for k, v in cands:
            if abs(len(v) - len(n)) > len(n) * 0.5: continue
            sm = difflib.SequenceMatcher(None, n, v, autojunk=False)
            if sm.real_quick_ratio() <= br or sm.quick_ratio() <= br: continue
            r = sm.ratio()
            if r > br: br, best = r, k
    e = en3(best) if best and br >= 0.6 else None
    review.append("#### %s:%03d  %s\nJP2 %s\n%s" % (b, i, ("ratio %.2f DM3 %s:%03d" % (br, best[0], best[1])) if e else "NO MATCH",
                  t.replace("\n", "⏎"), ("JP3 %s\nEN3 %s\n" % (jp3[best].replace("\n", "⏎"), e.replace("\n", "⏎"))) if e else ""))
    draft.append("#### %s:%03d\n%s\n" % (b, i, e if e else "TODO " + t))
open(os.path.join(B, "analysis", "draft_review.txt"), "w", encoding="utf-8").write("".join(review))
open(os.path.join(B, "analysis", "draft.txt"), "w", encoding="utf-8").write("".join(draft))
print(len(new), "entries,", sum(1 for d in draft if "\nTODO " not in d), "drafted")
