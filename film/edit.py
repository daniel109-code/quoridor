"""Final editorial pacing. Keep the densest explanatory shots close to natural speed."""
from timeline import *
def cut():
    tl=timeline()
    def pace(s,base):
        if s.key in ['puzzle','credits','jump','proof','reason']:return 1
        rate=sum(len(r['text'].split()) for r in s.rows)*60/s.dur
        return min(1.102,max(1.02,base+.00145*(155-rate)))
    goal=17940  # 9 minutes 58 seconds, 30 fps
    lo=1.;hi=1.2
    for _ in range(35):
        b=(lo+hi)*.5
        if sum(s.frames/pace(s,b) for s in tl.values())>goal:lo=b
        else:hi=b
    frac=0;fr=0
    for k,s in tl.items():
        s.first=fr
        frac+=s.frames/pace(s,hi)
        fr=round(frac)
        s.count=fr-s.first
        s.offset=s.first/FPS
        s.warp=s.count/s.frames
        s.length=s.count/FPS
        s.picture=lambda seconds,s=s: s.offset+s.warp*seconds
    assert fr==goal
    return tl
if __name__=='__main__':
    tl=cut()
    for k,s in tl.items():
        print(f'{s.index:2} {k:11} {stamp(s.offset):>5}  {s.length:6.2f} {s.first:6d} {s.count:3d} {1/s.warp:.3f}')
