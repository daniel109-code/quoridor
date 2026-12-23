"""Preserve an optional caption track in MP4 without switching it on by default."""
import struct
from pathlib import Path
def optional_subtitles(path):
    # In a file with only one text track the MOV muxer may set its
    # track_enabled bit by default. Keep the track_in_movie flag and
    # its complete sample table, clearing only this initial selection.
    with open(path,'r+b') as f:
        def boxes(start,stop):
            n=start
            while n<stop:
                f.seek(n)
                l,k=struct.unpack('>I4s',f.read(8))
                assert 8<=l<=stop-n
                yield n+8,n+l,k
                n+=l
        def content(start,end,kind):
            return [(a,b)for a,b,k in boxes(start,end) if k==kind]
        moov,=content(0,Path(path).stat().st_size,b'moov')
        matched=0
        for trak in content(*moov,b'trak'):
            mdia,=content(*trak,b'mdia')
            hdlr,=content(*mdia,b'hdlr')
            f.seek(hdlr[0]+8)
            if f.read(4)!=b'sbtl':continue
            tkhd,=content(*trak,b'tkhd')
            f.seek(tkhd[0]+3)
            flag=f.read(1)[0]
            assert flag&2
            f.seek(tkhd[0]+3)
            f.write(bytes([flag&~1]))
            matched+=1
        assert matched==1
