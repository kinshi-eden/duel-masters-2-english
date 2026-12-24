"""update_docs.py    the English ROM's checksums in README.md and release/README.txt.
render(data) returns both files' new text; build.py --release packs release/README.txt from it into the zip first and writes the
loose files only after the zip is in place. Run alone, it updates both files from build/DM2_EN.gba and prints the
checksums (for NOTES.md)."""
import re, zlib, hashlib, os
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = ("README.md", os.path.join("release", "README.txt"))

def sums(d):
    return "%08X" % (zlib.crc32(d) & 0xFFFFFFFF), hashlib.md5(d).hexdigest(), hashlib.sha1(d).hexdigest()

def render(d):
    crc, md5, sha = sums(d)
    pats = {FILES[0]: (r"(English ROM, 16 MB, CRC32 `)[0-9A-F]{8}`", r"\g<1>%s`" % crc),
            FILES[1]: (r"(16,777,216 bytes\n      CRC32   )[0-9A-F]{8}\n      MD5     [0-9a-f]{32}\n      SHA-1   [0-9a-f]{40}",
                       r"\g<1>%s\n      MD5     %s\n      SHA-1   %s" % (crc, md5, sha))}
    out = {}
    for f, (pat, rep) in pats.items():
        s = open(os.path.join(B, f), encoding="utf-8").read(); s2, n = re.subn(pat, rep, s, count=1)
        if not n: raise SystemExit("checksums: pattern not found in %s" % f)
        out[f] = s2
    return out

def newline(p):
    """the line ending the file has now (git may have checked it out with CRLF)"""
    return "\r\n" if b"\r\n" in open(p, "rb").read() else "\n"

def write(texts):
    for f, s in texts.items():
        p = os.path.join(B, f)
        with open(p + ".tmp", "w", encoding="utf-8", newline=newline(p)) as h: h.write(s)
        os.replace(p + ".tmp", p)

if __name__ == "__main__":
    d = open(os.path.join(B, "build", "DM2_EN.gba"), "rb").read()
    write(render(d)); print(*sums(d))
