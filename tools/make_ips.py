"""make_ips.py SOURCE TARGET OUT.ips    IPS patch (for any IPS patcher: Lunar IPS, Floating IPS, Rom Patcher JS, ...)
The English ROM is 16 MB (16,777,216 bytes), the Japanese one 8 MB. IPS offsets have 3 bytes, so the last byte the
format can address is 0xFFFFFF = the last byte of the 16 MB ROM. Every byte of the target that differs from the
source, and every byte past the source's end, is covered by a record (runs of one value as RLE records), so the patched
file is exactly the target: also its size (the record for byte 0xFFFFFF makes the file 16 MB) and the free space
(0xFF) of the expansion. A record must not start at 0x454F46 (its offset bytes would read "EOF"): such a record starts
one byte earlier. IPS has no checksums: the README gives the CRC32 of the right Japanese ROM and of the result."""
import sys, struct, zlib

EOF_OFF = 0x454F46
MAXLEN = 0xFFFF

def make(src, dst):
    if len(dst) > 0x1000000: raise SystemExit("IPS: target larger than 16 MB")
    out = bytearray(b"PATCH")
    i = 0; n = len(dst)
    def diff(k): return k >= len(src) or src[k] != dst[k]
    while i < n:
        if not diff(i): i += 1; continue
        j = i
        while j < n and diff(j) and j - i < MAXLEN: j += 1
        # stretches of unchanged bytes shorter than a record header are taken along
        while j < n and j - i < MAXLEN:
            k = j
            while k < n and not diff(k) and k - j < 6: k += 1
            if k < n and diff(k) and k - j < 6:
                j = k
                while j < n and diff(j) and j - i < MAXLEN: j += 1
            else: break
        start = i
        if start == EOF_OFF: start -= 1
        chunk = dst[start:j]
        # long runs of one value: RLE records
        p = 0
        while p < len(chunk):
            q = p
            while q < len(chunk) and chunk[q] == chunk[p] and q - p < MAXLEN: q += 1
            off = start + p
            if q - p >= 16 and off != EOF_OFF:
                out += struct.pack(">I", off)[1:] + b"\0\0" + struct.pack(">H", q - p) + bytes([chunk[p]])
                p = q; continue
            # a literal stretch up to the next long run
            r = p
            lim = MAXLEN - (1 if off == EOF_OFF else 0)   # a record moved back from 0x454F46 takes one byte more
            while r < len(chunk) and r - p < lim:
                s = r
                while s < len(chunk) and chunk[s] == chunk[r] and s - r < 16: s += 1
                if s - r >= 16: break
                r = min(s, p + lim)        # a run of up to 15 equal bytes must not carry the record past 65535
            if r == p: r = min(len(chunk), p + 1)
            if off == EOF_OFF: off -= 1; data = dst[off:start + r]
            else: data = chunk[p:r]
            assert 0 < len(data) <= MAXLEN
            out += struct.pack(">I", off)[1:] + struct.pack(">H", len(data)) + bytes(data)
            p = r
        i = j
    out += b"EOF"
    return bytes(out)

def apply(src, ips):
    """reference applier (as patchers do it: grows the file as records reach past its end)"""
    assert ips[:5] == b"PATCH"
    out = bytearray(src); p = 5
    while True:
        if ips[p:p + 3] == b"EOF": break
        off = int.from_bytes(ips[p:p + 3], "big"); size = int.from_bytes(ips[p + 3:p + 5], "big"); p += 5
        if size == 0:
            rl = int.from_bytes(ips[p:p + 2], "big"); val = ips[p + 2]; p += 3; data = bytes([val]) * rl
        else: data = ips[p:p + size]; p += size
        if off + len(data) > len(out): out += bytes(off + len(data) - len(out))
        out[off:off + len(data)] = data
    return bytes(out)

if __name__ == "__main__":
    src = open(sys.argv[1], "rb").read(); dst = open(sys.argv[2], "rb").read()
    ips = make(src, dst)
    if apply(src, ips) != dst: raise SystemExit("IPS: the patch does not reproduce the target")
    open(sys.argv[3], "wb").write(ips)
    print("IPS: %d bytes, checked (result CRC32 %08X)" % (len(ips), zlib.crc32(dst) & 0xFFFFFFFF))
