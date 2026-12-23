"""Promotional still derived from the first shot, with a tighter crop for small screens."""
from design.board import *
def cover():
    surf=sk.Surface(W,H)
    init(surf.getCanvas())
    bg(DEEP)
    glow((1414,524),896,0x538B8D,.24)
    circgrid(1347,536,509,CHALK,3.8,.14)
    b=Board(1347,539,125,tilt=28,rot=-13,dark=True)
    b.draw(hist=PUZZLE,colmap={'d4':(PEACH,1.)},pieces=False)
    b.wall('d6h',AMBER,ghost=True)
    b.route('d5 d4',RED,1,1,sw=.142)
    b.pawns('d3','d5')
    for j in [0,1]:
        a,z=b.at('d4') if not j else b.pair('d6h')
        xx=a+218+(14 if j else 9);yy=z-36
        if j:xx+=59
        ln((a+(147 if j else 46),z-(28 if j else 5)),(xx,yy),INK,19)
        ln((a+(147 if j else 46),z-(28 if j else 5)),(xx,yy),GOLD if j else ORANGE,10)
        circle(xx,yy,54,INK)
        marker('AB'[j],xx,yy,ORANGE if not j else GOLD,46,INK)
    text('QUORIDOR',93,197,72,MINT,'mono',spacing=7)
    headline('Which|move|*wins?',76,433,215,CHALK,ORANGE,851,gap=.982)
    highlight(100,921,500,GOLD,1,sw=13)
    pic=surf.makeImageSnapshot()
    pic.save('../Quoridor-thumbnail.jpg',sk.kJPEG,95)
    pic.resize(788,443,sk.SamplingOptions(sk.FilterMode.kLinear)).save('preview/cover.png',sk.kPNG)
if __name__=='__main__':cover()
