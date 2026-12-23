#pragma once
#include <bit>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <immintrin.h>
// Byte run filter for the disk-backed threshold solver. For each whole
// group of 64, one bit per byte marks a change from the preceding byte.
// First store the masks in order, then the new values in order. A run
// can continue across group boundaries. A short tail stays unfiltered.
namespace runs {
using Byte=std::uint8_t;
using Bits=std::uint64_t;
using Vec=__m512i;
constexpr std::size_t bound(std::size_t n){return 5+n+8*(n/64);}
constexpr std::size_t space(std::size_t n){return bound(n)+64;}
// dst must have space(n) bytes. Each store may write into the next
// unused part of the scratch buffer, never past the end of that buffer.
inline std::size_t encode(const Byte* src,std::size_t n,Byte* dst){
    std::memcpy(dst,"RLE1",4);
    auto mask=dst+4,out=mask+8*(n/64);
    for(std::size_t i=0;i<n/64;i++){
        auto p=src+64*i;
        Vec current=_mm512_loadu_si512(p);
        Vec previous=i?_mm512_loadu_si512(p-1):_mm512_permutexvar_epi8(
            _mm512_set_epi64(0x3e3d3c3b3a393837,0x363534333231302f,0x2e2d2c2b2a292827,0x262524232221201f,
                             0x1e1d1c1b1a191817,0x161514131211100f,0x0e0d0c0b0a090807,0x0605040302010000),current);
        Bits changes=_mm512_cmpneq_epi8_mask(current,previous)|Bits(i==0);
        std::memcpy(mask+8*i,&changes,8);
        _mm512_storeu_si512(out,_mm512_maskz_compress_epi8(changes,current));
        out+=std::popcount(changes);
    }
    std::memcpy(out,src+64*(n/64),n%64);
    out+=n%64;
    // Keep the frame length distinct from unfiltered data even when a
    // run flag in the outer header gets toggled during storage.
    if(out==dst+n)*out++=0;
    return out-dst;
}
// Convert a mask to the inclusive rank of each of its 64 lanes. A lane
// with rank zero continues the most recent run in the preceding group.
inline Vec ranks(Bits mask){
    auto v=_mm512_movm_epi8(mask);
    v=_mm512_add_epi8(v,_mm512_bslli_epi128(v,1));
    v=_mm512_add_epi8(v,_mm512_bslli_epi128(v,2));
    v=_mm512_add_epi8(v,_mm512_bslli_epi128(v,4));
    v=_mm512_add_epi8(v,_mm512_bslli_epi128(v,8));
    auto x=_mm512_maskz_permutexvar_epi8(~Bits(0)<<16,_mm512_set1_epi8(15),v);
    auto y=_mm512_maskz_permutexvar_epi8(~Bits(0)<<32,_mm512_set1_epi8(31),v);
    auto z=_mm512_maskz_permutexvar_epi8(~Bits(0)<<48,_mm512_set1_epi8(47),v);
    return _mm512_sub_epi8(_mm512_setzero_si512(),_mm512_add_epi8(_mm512_add_epi8(v,x),_mm512_add_epi8(y,z)));
}
// src must have space(n) bytes allocated, with len bytes decoded by
// Zstandard. The extra bytes can be read but cannot contribute to output.
inline bool decode(const Byte* src,std::size_t len,Byte* dst,std::size_t n){
    auto groups=n/64,tail=n%64;
    if(len>bound(n)||len==n||len<4+8*groups+tail||std::memcmp(src,"RLE1",4))return false;
    auto mask=src+4,in=mask+8*groups,end=src+len-tail;
    if(groups&&!(mask[0]&1))return false;
    for(std::size_t i=0;i<groups;i++){
        Bits bits;
        std::memcpy(&bits,mask+i*8,8);
        int k=std::popcount(bits);
        if(k>end-in)return false;
        Vec data=bits==~Bits(0)?_mm512_loadu_si512(in):
            _mm512_permutexvar_epi8(ranks(bits),_mm512_loadu_si512(in-1));
        _mm512_storeu_si512(dst+64*i,data);
        in+=k;
    }
    if(in+tail==src+n){
        if(in+1!=end||src[len-1]!=0)return false;
    }else if(in!=end)return false;
    std::memcpy(dst+64*groups,in,tail);
    return true;
}
}
