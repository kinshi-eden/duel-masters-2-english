"""String table helpers for Duel Masters 2. Master table at 0x154788 (14 tables; resolver 0x3F10, text id >> 8 = slot)."""
import struct,os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
MASTER=0x154788; NTABLES=14
TERMS=(0xFC,0xFF,0xF8,0xFD)
def u32(d,o): return struct.unpack('<I',d[o:o+4])[0]
def tables(d):
    tabs=[u32(d,MASTER+4*k)-0x08000000 for k in range(NTABLES)]
    starts=sorted(set(tabs)); out=[]
    for t in tabs:
        nxt=min([s for s in starts if s>t]+[len(d)]); n=0; j=t
        while j<nxt and 0x08000000<=u32(d,j)<0x08800000 and u32(d,j)-0x08000000<t: n+=1; j+=4
        out.append((t,[u32(d,t+4*q)-0x08000000 for q in range(n)]))
    return out
from codec import cmd_len
def raw_string(d,p):
    e=p
    while True:
        v=d[e]
        if v==0xE0: e+=cmd_len(d[e+1]); continue
        if v in (0xF0,0xF1,0xF2,0xF3): e+=2; continue
        if v in TERMS: return d[p:e], v
        e+=1
