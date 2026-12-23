"""Read the duration predictions that Kokoro uses to map sounds to samples.
Build an in-memory copy of the public ONNX graph with its duration output."""
import os, time
from narrate import *
import onnxruntime as rt
def vi(n):
    return bytes([n]) if n<128 else bytes([128+(n&127)])+vi(n>>7)
def field(n,s):
    return vi(8*n+2)+vi(len(s))+s
def getint(d,i):
    v=0
    j=0
    while d[i]&128:
        v+=(d[i]&127)<<j;i+=1;j+=7
    return v+(d[i]<<j),i+1
def alignmodel():
    raw=(base/'kokoro.onnx').read_bytes()
    # The model's first three fields are version, producer and producer version.
    q=raw.index(b'\x3a',0,50)
    n,i=getint(raw,q+1)
    oracle=b'/encoder/Gather_output_0'
    vi_info=field(1,oracle)+field(2,field(1,b'\x08\x07'+field(2,field(1,b''))))
    add=field(12,vi_info)
    body=raw[:q+1]+vi(n+len(add))+raw[i:i+n]+add+raw[i+n:]
    del raw
    so=rt.SessionOptions()
    so.intra_op_num_threads=2
    so.log_severity_level=3
    return rt.InferenceSession(body,so,providers=['CPUExecutionProvider'])
def getdurs(sess,ph,voices=V,speed=1.):
    seq=[vocab[i] for i in ph if i in vocab]
    style=np.zeros((1,256),'f')
    for v,w in voices.items():
        if v not in profiles:profiles[v]=np.fromfile(base/(v+'.bin'),dtype='f').reshape(-1,1,256)
        style+=w*profiles[v][len(seq)-1]
    opts=rt.RunOptions()
    opts.only_execute_path_to_fetches=True
    d=sess.run(['/encoder/Gather_output_0'],{'input_ids':np.array([[0]+seq+[0]],np.int64),'style':style,'speed':np.array([speed],np.float32)},opts)[0]
    return np.array(d).reshape(-1)
def align(sess,part,lines):
    rows=[]
    for s in lines:
        ph=trans(s)
        d=getdurs(sess,ph)
        assert len(d)==len(ph)+2
        # Times measured from the first phoneme. The generated track has
        # short margins before and after the content, trimmed in narrate.py.
        ranges=[]
        cumsum=np.cumsum(d)
        for word in re.finditer(r'\S+',ph):
            b,e=word.span()
            clean=word.group().rstrip('.,?!')
            ranges.append([int(cumsum[b]-d[0]),int(cumsum[b+len(clean)]-d[0])])
        if len(ranges)!=len(s.split()):print("review",part,s,ph,len(s.split()),len(ranges),flush=True)
        rows.append(dict(text=s,ticks=[int(d[0]),int(d[1:-1].sum()),int(d[-1])],words=ranges))
    return rows
if __name__=='__main__':
    sess=alignmodel()
    out={}
    for part,lines in story().items():
        if len(sys.argv)>1 and part not in sys.argv[1:]:continue
        out[part]=align(sess,part,lines)
    Path('align.json').write_text(json.dumps(out,indent=1))
    print(sum(len(v)for v in out.values()),'cues')
    for part in ('puzzle','title','scale'):
        if part in out:
            for a,b in zip(json.load(open('voices/'+part+'.json')),out[part]):
                print(a['dt'],b['ticks'],sum(b['ticks'])*.025,b['ticks'][1]*.025,a['text'][:16])
