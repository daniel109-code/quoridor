"""Cross-check every explicit opening and the default symmetry split."""
import subprocess
import sys
import split


def reflect(w, name):
    return chr(97+w-(1 if len(name)==2 else 2)-(ord(name[0])-97))+name[1:]


def verify(bin_path, w, h, k):
    graph={}
    output=subprocess.check_output([bin_path,str(w),str(h),str(k)],text=True)
    for line in output.splitlines():
        p,r=line.split()
        name,code,flip=p.split(',')
        key,one,two=r.split(',')
        record=graph.setdefault(name,((int(code),int(flip)),{}))[1]
        assert key not in record
        record[key]=(int(one),int(two))
    for target in (1,2):
        explicit=target==1
        for name,(opening,expected) in graph.items():
            lines=split.branches(w,h,k,target,explicit,name)
            assert all(a==(name,opening[target-1]) for a,b in lines)
            assert len(lines)==len(expected)
            assert dict(b for a,b in lines)=={m:c[target-1] for m,c in expected.items()},(w,h,k,target,name)
        for win in (True,False):
            lines=split.branches(w,h,k,target,win)
            heads=[line[-1][0] for line in lines]
            assert len(set(heads))==len(heads)
            start=chr(97+w//2)+'2'
            pool=graph[start][1] if win==explicit else {m:c[0] for m,c in graph.items()}
            seen=set()
            for line in lines:
                if win==explicit:
                    assert len(line)==2 and line[0]==(start,graph[start][0][target-1])
                else:
                    assert len(line)==1
                name,code=line[-1]
                assert code==pool[name][target-1]
                assert name not in seen
                seen.add(name)
                if w%2:
                    seen.add(reflect(w,name))
            assert seen==set(pool)
    return len(graph),len(output.splitlines())


if __name__=='__main__':
    bin_path=sys.argv[1] if len(sys.argv)>1 else 'build/auditprefix'
    tests=[verify(bin_path,w,h,k) for w in range(3,10) for h in range(4,10) for k in (0,10)]
    print(f'{len(tests)} starts, {sum(x for x,y in tests)} first moves and {sum(y for x,y in tests)} two-ply lines agree for both targets.')
