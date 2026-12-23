"""Count wall layouts by cardinality via an independent transfer matrix."""
import sys
def count(w,h,k=20):
    w,h=min(w,h)-1,max(w,h)-1
    mask=(1<<w)-1
    c=[[0]*(k+1) for i in range(mask+1)]
    c[0][0]=1
    for _ in range(h):
        for i in range(w):
            for m in range(1<<w):
                if m>>i&1:
                    c[m]=[x+y for x,y in zip(c[m],c[m^(1<<i)])]
        d=[[0]*(k+1) for i in range(mask+1)]
        for a in range(1<<w):
            if a&(a<<1):continue
            b=mask^a
            while True:
                s=(a|b).bit_count()
                for j in range(k-s+1):d[b][s+j]+=c[mask^b][j]
                if not b:break
                b=(b-1)&~a&mask
        c=d
    return list(map(sum,zip(*c)))
if __name__=="__main__":
    for size in sys.argv[1:]:
        w,h=map(int,size.split("x"))
        c=count(w,h)
        print(size,sum(c),max(c),c)
