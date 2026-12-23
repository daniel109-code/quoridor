#!/usr/bin/env python3
"""Wrap a first-player choice and its complete QP5 or QP7 continuation.

The output needs a new, ordinary run through verify. It is never enough to
wrap a single reply when the second player must be ready for every opening.
"""
import argparse
import struct
import sys


def wrap(src, dest, first):
    header = src.readline(256).split()
    if len(header)!=8 or header[0] not in (b'QP5',b'QP7') or header[6]!=b'1':
        raise ValueError('expected QP5 or QP7 after exactly one chosen opening')
    version=int(header[0][-1:])-1
    w,h,k,p,d,_,move=map(int,header[1:])
    if p not in (1,2) or not (2 <= w and 3 <= h and w*h <= 81 and (w-1)*(h-1)<=64):
        raise ValueError('invalid player or board')
    if not (0<=move<128+w*h) or (move<128 and move%64>=(w-1)*(h-1)):
        raise ValueError('invalid opening coordinates')
    if move<128:
        j=move%64
        col,row=j%(w-1),j//(w-1)
        if p==2:row=h-2-row
        label=chr(97+col)+str(1+row)+('h' if move<64 else 'v')
    else:
        z=move-128
        label=chr(97+z%w)+str(1+z//w if p==1 else h-z//w)
    if first!=label:raise ValueError(f'expected {first}, got {label}')
    turns=d+(p==1)
    if not (1<=turns<=120 and 0<=k<=15):
        raise ValueError('invalid depth or stock')
    dest.write(f'QP{version} {w} {h} {k} {p} {turns}\n'.encode())
    tail=b''
    while chunk:=src.read(1<<20):
        data=tail+chunk
        dest.write(data[:-16])
        tail=data[-16:]
    if len(tail)!=16:raise ValueError('truncated input')
    zero,link,count=struct.unpack('<IIQ',tail)
    if zero or not link or not count:raise ValueError('missing continuation root')
    # Slot 1 is initialized. If it is the live child, use slot 2 instead.
    slot=2 if link==1 else 1
    x=w//2
    y=w*(h-1)+x
    bound=turns if p==1 else -turns
    off=(1<<((w-1)*(h-1)))-1
    dest.write(struct.pack('<IBBBbBBhQQQQ',slot,x,y,int(p==1),bound,k,k,move,0,0,off,off))
    if version==6:dest.write(bytes(11))
    dest.write(struct.pack('<BBIBIIQ',1,move,link,0,0,slot,count+1))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('opening',help='chosen opening, e.g. d8h')
    args=parser.parse_args()
    wrap(sys.stdin.buffer,sys.stdout.buffer,args.opening)
