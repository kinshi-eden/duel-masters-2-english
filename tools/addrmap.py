"""addrmap.py DM3ROM DM2ROM LO HI - map DM3 code addresses to DM2 by unique 12-byte windows (literal-free)"""
import sys
d3=open(sys.argv[1],'rb').read(); d2=open(sys.argv[2],'rb').read()
lo,hi=int(sys.argv[3],16),int(sys.argv[4],16)
W=12; last=None
for a in range(lo,hi,2):
    w=d3[a:a+W]
    i=d2.find(w,0,0x10000)
    if i>=0 and d2.find(w,i+1,0x10000)<0:
        delta=i-a
        if delta!=last: print("DM3 %06X -> DM2 %06X (delta %+X)"%(a,i,delta)); last=delta
