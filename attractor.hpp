#pragma once
// Stock threshold attractor for two-player Quoridor. Independent of exact.cpp.
// AVX512VBMI2: one unsigned byte per opponent square (at most 63).
#include <algorithm>
#include <bit>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <string>
#include <vector>
#include <immintrin.h>
#include <omp.h>
#include <zstd.h>
using namespace std;
using Mask=uint64_t;
using Walls=uint64_t;
using Byte=unsigned char;
using Vec=__m512i;
#define EACH(i,z) for(auto _##i=(z);_##i;_##i&=_##i-1) if(int i=countr_zero(_##i);true)
inline Mask b(int i){return Mask(1)<<i;}
inline Walls f(int i){return Walls(1)<<i;}
inline Vec bc(int x){return _mm512_set1_epi8(x);}
inline Vec vmin(Vec p,Vec q){return _mm512_min_epu8(p,q);}
inline Vec vmax(Vec p,Vec q){return _mm512_max_epu8(p,q);}
inline Vec perm(Vec v,Vec ix){return _mm512_permutexvar_epi8(ix,v);}
struct alignas(64) Row {
    Vec v;
    Byte& operator[](int i){return ((Byte*)&v)[i];}
};
int W,H,K,N,M,L;
// A sweep may have fewer than 2K walls in all. This debit affects
// stock coordinates but never the count of physical walls on disk.
inline int stockDebit=0;
inline int stockWidth(int l){
    int remaining=2*K-l-stockDebit;
    return min(K,remaining)-max(0,remaining-K)+1;
}
Mask bot,top,allCells;
Walls universe,conflict[64],lr[64],tb[64];
Mask wallEdges[64][4],emptyEdge[4];
int go[64][4],mirror[64];
Row rev;
Walls reverseKey(Walls key){
    Walls ans=0;EACH(i,key)ans|=lr[i];return ans;
}
void setup(){
    N=W*H;M=(W-1)*(H-1);L=min(2*K,M);
    if(W<2||H<3||N>63||M>=32||K>14||K<0)abort();
    universe=f(2*M)-1;
    bot=b(W)-1;top=bot<<(N-W);allCells=f(N)-1;
    for(int s=0;s<N;s++){
        int y=s/W,x=s%W;
        rev[s]=mirror[s]=W*y+W-1-x;
        int nxt[]={s+W,s+1,s-W,s-1};
        bool valid[]={y+1<H,x+1<W,y>0,x>0};
        for(int d=0;d<4;d++)if(valid[d]){
            emptyEdge[d]|=b(s);go[s][d]=nxt[d];
        }
    }
    for(int i=0;i<2*M;i++){
        int x=i%(W-1),y=i%M/(W-1),a=y*W+x;
        lr[i]=f(i+W-2-2*x);tb[i]=f(i+(H-2-2*y)*(W-1));
        if(i<M){
            wallEdges[i][0]=b(a)|b(a+1);
            wallEdges[i][2]=b(a+W)|b(a+W+1);
        }else{
            wallEdges[i][1]=b(a)|b(a+W);
            wallEdges[i][3]=b(a+1)|b(a+W+1);
        }
        for(int j=0;j<2*M;j++){
            int u=j%(W-1),v=j%M/(W-1);
            if((x==u&&y==v)||(i<M&&j<M&&y==v&&abs(x-u)==1)
                 ||(i>=M&&j>=M&&x==u&&abs(y-v)==1))conflict[i]|=f(j);
        }
    }
}
struct Geometry{
    Mask e[4];
    Walls avail;
    Geometry(Walls key){
        memcpy(e,emptyEdge,sizeof e);avail=universe;
        EACH(i,key){
            for(int d=0;d<4;d++)e[d]&=~wallEdges[i][d];
            avail&=~conflict[i];
        }
    }
    Mask can(Mask goal)const{
        Mask p=goal,q;
        do{
            q=p;
            p|=((p&e[0])<<W)|((p&e[1])<<1)|((p&e[2])>>W)|((p&e[3])>>1);
        }while(p!=q);
        return p&~goal;
    }
    Mask step(int x,int y)const{
        Mask out=0;
        for(int d=0;d<4;d++)if(e[d]&b(x)){
            int a=go[x][d];
            if(a!=y)out|=b(a);
            else if(e[d]&b(y))out|=b(go[y][d]);
            else for(int t:{1,3}){
                int j=(d+t)%4;
                if(e[j]&b(y))out|=b(go[y][j]);
            }
        }
        return out;
    }
};
struct Board{
    Walls key;
    size_t off;
    Mask x,y;
};
Walls prefixMask=0;
inline bool beforeKey(Walls a,Walls b){
    Walls x=a&prefixMask,y=b&prefixMask;
    return x==y?a<b:x<y;
}
#ifdef SWEEP_REUSE
#include "workbuf.hpp"
#endif
struct Layer{
    vector<Board> meta;
    vector<unsigned> index;
#ifdef SWEEP_REUSE
    workbuf::Buffer values,lower;
#else
    unique_ptr<Byte[]> values,lower;
#endif
    vector<uint32_t> lowOfs;
    size_t bytes=0;
    int shift;
    Layer()=default;
    explicit Layer(vector<Walls>& keys){
        meta.resize(keys.size());
        #pragma omp parallel for schedule(static)
        for(size_t j=0;j<keys.size();j++){
            Geometry g(keys[j]);
            meta[j]={keys[j],0,g.can(top),g.can(bot)};
        }
        vector<Walls>().swap(keys);
        for(auto& q:meta){
            q.off=bytes;
            bytes+=popcount(q.x)*popcount(q.y);
        }

    }
    size_t hash(Walls key)const{
        return (key*0xd6e8feb86659fd93ULL)>>shift;
    }
    void buildIndex(){
        index.resize(bit_ceil(2*meta.size()+1));
        shift=64-countr_zero(index.size());
        for(unsigned j=0;j<meta.size();j++){
            size_t i=hash(meta[j].key);
            while(index[i])i=(i+1)&(index.size()-1);
            index[i]=j+1;
        }
    }
    const Board& get(Walls key)const{
        for(auto i=hash(key);;i=(i+1)&(index.size()-1)){
            unsigned j=index[i];
            if(!j)abort();
            if(meta[j-1].key==key)return meta[j-1];
        }
    }
    int read(Walls key,int x,int y,bool mine)const{
        auto other=reverseKey(key);
        if(beforeKey(other,key)){key=other;x=mirror[x];y=mirror[y];}
        const auto& q=get(key);
        if(!(q.x&b(x))||!(q.y&b(y)))return -1;
        auto at=q.off+popcount(q.x&(b(x)-1))*popcount(q.y)+popcount(q.y&(b(y)-1));
        return mine?values[at]>>4:values[at]&15;
    }
};
struct SideJump{
    int from,over,to;
};
struct Work{
    Row a[64],z[65],wallA[64],wallB[64],ix[64][5];
    Mask valid[64][5];
    int dest[64][4];
    SideJump jumps[512];
    int nj;
    // a[x][y] is the least relative P1 stock forcing a P1 win on turn 1.
    // z[x][y] is the same on turn 2. Unwinnable = maximum + one.
    void prepare(const Geometry& g,Mask X,Mask Y){
        nj=0;
        Row normal[5]{};
        Mask dirs[5]{};
        for(int s=0;s<N;s++){
            for(int j=0;j<4;j++)if(g.e[j]&b(s)){
                normal[j][s]=go[s][j];dirs[j]|=b(s);
            }
        }
        EACH(x,X){
            memcpy(ix[x],normal,sizeof normal);memcpy(valid[x],dirs,sizeof dirs);
            for(int d=0;d<4;d++){
                if(!(g.e[d]&b(x))){dest[x][d]=64;continue;}
                int y=go[x][d];dest[x][d]=y;
                if(!(Y&b(y)))continue;
                // The ordinary step onto an occupied square is suppressed by the
                // sentinel diagonal. Add precisely the permitted jump(s).
                if(g.e[d]&b(y))jumps[nj++]={x,y,go[y][d]};
                else for(int t:{1,3}){
                    int j=(d+t)%4;
                    if(g.e[j]&b(y))jumps[nj++]={x,y,go[y][j]};
                }
                // Encode P2's entire move list from y as a permutation per move.
                int j=0;
                EACH(t,g.step(y,x)){
                    ix[x][j][y]=t;valid[x][j++]|=b(y);
                }
                for(;j<5;j++)valid[x][j]&=~b(y);
            }
        }
    }
    void exits(const Layer*const* children,const Board& q,const Geometry& g,int l,int inf,const Byte* prior=nullptr,const Byte* priorLow=nullptr){
        (void)priorLow;
        EACH(x,q.x){wallA[x].v=bc(15);wallB[x].v=bc(0);}
        if(l<L){
            Walls other=reverseKey(q.key);
            auto available=g.avail;
            bool seed=prior;
            while(available||seed){
                bool merge=seed;seed=false;
                int i=merge?0:countr_zero(available);
                if(!merge)available&=available-1;
                Walls c=q.key|f(i),d=other|lr[i];
                const Layer* child=merge?nullptr:children[i];
                bool reflected=!merge&&beforeKey(d,c);
                auto& s=merge?q:child->get(reflected?d:c);
                auto ptr=merge?prior:child->values.get()+s.off;
                int width=popcount(s.y);
                if(!width)continue;
                EACH(j,s.x){
                    Vec packed=_mm512_maskz_expandloadu_epi8(s.y,ptr);
                    ptr+=width;
                    int x=reflected?mirror[j]:j;
                    Vec bv=packed&bc(15);
                    Vec av=_mm512_srli_epi16(packed,4)&bc(15);
                    bv=_mm512_mask_mov_epi8(bc(15),s.y,bv);
                    if(reflected){av=perm(av,rev.v);bv=perm(bv,rev.v);}
                    wallA[x].v=vmin(wallA[x].v,bv);
                    wallB[x].v=vmax(wallB[x].v,av);
                }
            }
        }
        // Relative stock is a - max(0,K-l-debit). At l+debit<K P1 keeps
        // this coordinate unchanged, one by P2 raises it by one.
        if(!inf)return;
        EACH(x,q.x){
            Vec r=wallA[x].v,s=wallB[x].v;
            if(l+stockDebit<K)s=_mm512_subs_epu8(s,bc(1));
            else r=_mm512_add_epi8(r,bc(1));
            wallA[x].v=vmin(r,bc(inf));wallB[x].v=s;
        }
    }
    // Merge any disjoint group of wall choices into the output buffer.
    // The low nibble is a minimum, the high nibble a maximum. Shift the
    // stock coordinates only once, after the last group has been read.
    void partial(const Board& q,const Layer*const* children,int l,Byte* out,Byte* nonloss,Walls group,bool ready){
        if(!q.x||!q.y)return;
        Geometry g(q.key);
        g.avail&=group;
        exits(children,q,g,l,0,ready?out:nullptr,ready?nonloss:nullptr);
        EACH(x,q.x){
            auto v=_mm512_slli_epi16(wallB[x].v,4)|wallA[x].v;
            _mm512_mask_compressstoreu_epi8(out,q.y,v);
            out+=popcount(q.y);
        }
    }
    int run(const Board& q,const Layer*const* children,int l,Byte* out,Walls consumed=0){
        Mask X=q.x,Y=q.y;
        if(!X||!Y)return 0;
        int inf=stockWidth(l);
        Geometry g(q.key);g.avail&=~consumed;
        prepare(g,X,Y);
        exits(children,q,g,l,inf,consumed?out:nullptr);
        EACH(x,top)z[x].v=_mm512_maskz_mov_epi8(b(x),bc(inf));
        EACH(x,X)z[x].v=bc(inf);
        z[64].v=bc(inf);
        int rounds=0;
        for(;;){
            EACH(x,X){
                Vec v=wallA[x].v;
                for(int j=0;j<4;j++)v=vmin(v,z[dest[x][j]].v);
                a[x].v=_mm512_mask_mov_epi8(bc(inf),Y,v);
                a[x][x]=0;
            }
            for(int i=0;i<nj;i++){
                auto [x,y,t]=jumps[i];
                a[x][y]=min(a[x][y],z[t][y]);
            }
            Mask changed=0;
            EACH(x,X){
                Vec v=wallB[x].v;
                for(int j=0;j<5;j++)v=vmax(v,_mm512_maskz_permutexvar_epi8(valid[x][j],ix[x][j].v,a[x].v));
                v=_mm512_mask_mov_epi8(bc(inf),Y&~b(x),v);
                changed|=_mm512_cmpneq_epu8_mask(z[x].v,v);
                z[x].v=v;
            }
            if(++rounds>2000)abort();
            if(!changed)break;
        }
        EACH(x,X){
            auto v=_mm512_slli_epi16(a[x].v,4)|z[x].v;
            _mm512_mask_compressstoreu_epi8(out,Y,v);
            out+=popcount(Y);
        }
        return rounds;
    }
};
string sq(int s){return string(1,'a'+s%W)+to_string(s/W+1);}
void report(const Layer& root,const Layer*const* next){
    int a=W/2,z=N-W+a;
    auto print=[](string name,int p,int q){
        if(p<0||q<0||p+q>1)abort();
        printf("%s %s\n",name.c_str(),p?"P1":q?"P2":"D");
    };
    print("root",!root.read(0,a,z,true),!root.read(0,a,z,false));
    EACH(t,Geometry(0).step(a,z)){
        int reverse=(H-1-t/W)*W+t%W;
        print(sq(t),!root.read(0,t,z,false),!root.read(0,a,reverse,true));
    }
    if(K)for(int j=0;j<2*M;j++){
        int r=next[j]->read(f(j),a,z,false),s=next[countr_zero(tb[j])]->read(tb[j],a,z,true);
        if(r<0||s<0)continue;
        int c=j%M;
        print(sq(c/(W-1)*W+c%(W-1))+(j<M?"h":"v"),r==0,s<=1);
    }
}

// Decode all feasible allocations of the specified total, one at a time.
// The high nibble is a win threshold on P1's turn and the low on P2's.
// Reflecting ranks swaps the players and therefore their inventories.
void reportTotals(const Layer& root,const Layer*const* next,int total){
    int a=W/2,z=N-W+a;
    auto print=[](string name,bool p,bool q){
        if(p&&q)abort();
        printf("%s %s\n",name.c_str(),p?"P1":q?"P2":"D");
    };
    int base=max(0,total-K),child=max(0,total-1-K);
    for(int u=min(total,K);u>=base;--u){
        int v=total-u;
        printf("stocks %d %d\n",u,v);
        print("root",root.read(0,a,z,true)<=u-base,root.read(0,a,z,false)<=v-base);
        EACH(t,Geometry(0).step(a,z)){
            int reverse=(H-1-t/W)*W+t%W;
            print(sq(t),root.read(0,t,z,false)<=u-base,root.read(0,a,reverse,true)<=v-base);
        }
        if(u)for(int j=0;j<2*M;j++){
            int r=next[j]->read(f(j),a,z,false),s=next[countr_zero(tb[j])]->read(tb[j],a,z,true);
            if(r<0||s<0)continue;
            int c=j%M;
            print(sq(c/(W-1)*W+c%(W-1))+(j<M?"h":"v"),r<=u-1-child,s<=v-child);
        }
    }
}
