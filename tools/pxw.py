"""pxw.py TEXT... - pixel width of English text in the 12 px mode (build/en_widths.json; other glyphs 12 px)"""
import sys, json, os
sys.stdout.reconfigure(encoding="utf-8")
W = {int(k, 16): v for k, v in json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build", "en_widths.json"))).items()}
for t in sys.argv[1:]: print(sum(12 if c == "　" else W.get(ord(c), 12) for c in t), t)
