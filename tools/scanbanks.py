"""scanbanks.py ROM - find runs of >= 4 ROM pointers anywhere whose targets lie just before the table (string banks)"""
import sys,struct
d=open(sys.argv[1],'rb').read()
W=struct.unpack('<%dI'%(len(d)//4),d)
i=0; res=[]
while i<len(W):
    w=W[i]
    if 0x08000000<=w<0x08800000:
        j=i
        while j<len(W) and 0x08000000<=W[j]<0x08800000: j+=1
        n=j-i
        if n>=4:
            tg=[W[k]-0x08000000 for k in range(i,j)]
            before=sum(1 for t in tg if i*4-0x20000<t<i*4)
            if before>=n*0.9:
                # text-likeness: targets end in FF/FC within 300 bytes
                res.append((i*4,n,min(tg),max(tg)))
        i=j
    else: i+=1
for a,n,lo,hi in res: print("%06X n=%4d targets %06X-%06X"%(a,n,lo,hi))
