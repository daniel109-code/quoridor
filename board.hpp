#pragma once
#include <algorithm>
#include <array>
#include <bit>
#include <cassert>
#include <cstdint>
#include <cstring>
#include <cstdlib>
#include <cstdio>
#include <string>
using namespace std;
namespace game {
using U = unsigned long;
static_assert(sizeof(U)==8,"Use a 64-bit Linux or macOS target");
#ifdef FIXED_SEVEN
// A 7x7 search needs only 49 cell bits. Wall sets still have two
// independent 64-bit masks, one per orientation. The proof is unchanged.
using Cells = U;
inline int first(Cells x){return __builtin_ctzll(x);}
inline U highCells(Cells){return 0;}
#else
using Cells = __uint128_t;
inline int first(Cells x){return U(x)?__builtin_ctzll(U(x)):64+__builtin_ctzll(U(x>>64));}
inline U highCells(Cells x){return U(x>>64);}
#endif
inline Cells sq(int i){return Cells(1)<<i;}
inline U bit(int i){return U(1)<<i;}
struct Walls{
    U h=0,v=0;
    bool operator==(const Walls&)const=default;
    Walls operator|(Walls s)const{return {h|s.h,v|s.v};}
    Walls operator&(Walls s)const{return {h&s.h,v&s.v};}
    Walls operator-(Walls s)const{return {h&~s.h,v&~s.v};}
    void operator|=(Walls s){h|=s.h;v|=s.v;}
    explicit operator bool()const{return h||v;}
    bool has(int i)const{return ((i>=64?v:h)>>(i&63))&1;}
    int size()const{return popcount(h)+popcount(v);}
    int take(){
        if(h){int i=countr_zero(h);h&=h-1;return i;}
        int i=countr_zero(v);v&=v-1;return 64+i;
    }
};
inline Walls one(int i){return i>=64?Walls{0,bit(i-64)}:Walls{bit(i),0};}
#ifdef FIXED_SEVEN
constexpr int W=7,H=7,N=49,M=36;
#else
int W,H,N,M;
#endif
int delta[4],tx[81][4],mx[81];
Cells G[2],edge[4],cut[128],stepMask[81];
Walls full,conflict[128],across[81][81];
int wallM[128],wallV[128];
void initialize(int w,int h){
#ifdef FIXED_SEVEN
    if(w!=W||h!=H)abort();
#else
    W=w;H=h;N=W*H;M=(W-1)*(H-1);
#endif
    if(W<2||H<3||N>81||M>64)abort();
    delta[0]=W;delta[1]=1;delta[2]=-W;delta[3]=-1;
    G[1]=sq(W)-1;G[0]=G[1]<<(N-W);
    full.h=full.v=U(sq(M)-1);
    for(int s=0;s<N;s++){
        int x=s%W,y=s/W;mx[s]=y*W+W-1-x;
        bool ok[]={y<H-1,x<W-1,y>0,x>0};
        for(int d=0;d<4;d++)if(ok[d]){
            edge[d]|=sq(s);stepMask[s]|=sq(s+delta[d]);
            tx[s][d]=s+delta[d];
        }
    }
    for(int j=0;j<M;j++){
        int x=j%(W-1),y=j/(W-1),s=x+y*W;
        for(int o:{0,1}){
            int i=o*64+j;
            wallM[i]=i+W-2-2*x;wallV[i]=i+(H-2-2*y)*(W-1);
            conflict[i]={bit(j),bit(j)};
            if(o==0){
                if(x)conflict[i].h|=bit(j-1);
                if(x<W-2)conflict[i].h|=bit(j+1);
            }else{
                if(y)conflict[i].v|=bit(j-(W-1));
                if(y<H-2)conflict[i].v|=bit(j+(W-1));
            }
            for(int t=0;t<2;t++){
                int a=s+t*(o?W:1),b=a+(o?1:W);
                cut[i]|=sq(a);
                across[a][b]|=one(i);across[b][a]|=one(i);
            }
        }
    }
}
struct Geo{
    Walls placed={}, free=full;
    Cells d=edge[0],r=edge[1];
    inline Geo add(int i)const{
        Geo t=*this;
        if(i<64){t.placed.h|=bit(i);t.d&=~cut[i];}
        else {t.placed.v|=bit(i-64);t.r&=~cut[i];}
        t.free=t.free-conflict[i];return t;
    }
    inline Cells near(Cells a)const{
        return ((a&d)<<W)|((a&r)<<1)|((a>>W)&d)|((a>>1)&r);
    }
    inline Cells moves(int x,int y)const{
        Cells a=near(sq(x));
        if(a&sq(y)){
            Cells c=near(sq(y));
            int z=y+(y-x);
            Cells landing=(unsigned(z)<unsigned(N))?sq(z)&c:0;
            a=(a^sq(y))|(landing?landing:c^sq(x));
        }
        return a;
    }
    inline int dist(int x,int side)const{
        Cells p=sq(x),q;
        int n=0;
        while(!(p&G[side])){
            q=p;p|=near(p);
            if(q==p)return 255;
            ++n;
        }
        return n;
    }
};
struct Path{
    int len;
#ifdef FIXED_SEVEN
    uint8_t cells[56];
#else
    int cells[82];
#endif
    Walls walls;
    void set(const Geo& g,int x,int side){
        Cells layer[sizeof(cells)/sizeof(cells[0])];
        layer[0]=G[side];
        int i=0;
        while(!(layer[i]&sq(x))){
            auto t=layer[i]|g.near(layer[i]);
            if(t==layer[i]){len=255;return;}
            layer[++i]=t;
        }
        len=i;walls={};cells[0]=x;
        while(i){
            auto a=g.near(sq(x))&layer[--i];
            auto straight=a&(sq(x+W)|(x>=W?sq(x-W):0));
            int z=first(straight?straight:a);
            walls|=across[x][z];x=z;cells[len-i]=x;
        }
    }
};
string label(int move,bool p2){
    if(move<0)return "-";
    if(move<128){
        int i=(p2?wallV[move]:move)%64;
        return string(1,'a'+i%(W-1))+to_string(1+i/(W-1))+(move<64?"h":"v");
    }
    int t=move-128;
    return string(1,'a'+t%W)+to_string(p2?H-t/W:1+t/W);
}
int parseMove(const string& s,bool p2){
    for(int j=0;j<128+N;j++)if((j>=128||j%64<M)&&label(j,p2)==s)return j;
    fprintf(stderr,"bad move %s\n",s.c_str());exit(2);
}
}
