#pragma once
#include "attractor.hpp"
// Use both halves of a 64-lane SIMD vector. The low half is the least
// winning region for P1. The high half is the largest region in which
// P1 can avoid losing. Both use the same local update, with different
// initial conditions. P2's winning region is the complement of the latter.
inline int sweepOrder=0;
struct DualWork {
    Row a[64],z[65],wallA[64],wallB[64],ix[64][5];
    Mask valid[64][5];
    int dest[64][4];
    struct Diagonal {Mask mask; int landing;};
    Diagonal jumps[64][8];
    int nj[64];
    Row flip{};
    static Mask both(Mask q){return q|(q<<32);}
    static int lane(int s){return s<W?31:s-W;}
    static void set(Row& r,int k,int t){
        r[k]=t;r[k+32]=t+32;
    }
    // A direction's ordinary destination depends only on board size.
    // Blocked edges are removed by the layout-specific lane masks.
    Row normal[5]{};
    DualWork(){
        if(N-W>31)return;
        for(int s=W;s<N;s++){
            set(flip,s-W,mirror[s]-W);
            for(int j=0;j<4;j++)if(emptyEdge[j]&b(s))
                set(normal[j],s-W,lane(go[s][j]));
        }
    }
    void prepare(const Geometry& g,Mask X,Mask Y){
        Mask dirs[5]{};
        for(int j=0;j<4;j++)dirs[j]=both(g.e[j]>>W);
        EACH(x,X){
            memcpy(ix[x],normal,sizeof normal);memcpy(valid[x],dirs,sizeof dirs);
            int n=0;
            for(int d=0;d<4;d++){
                if(!(g.e[d]&b(x))){dest[x][d]=64;continue;}
                int y=go[x][d];dest[x][d]=y;
                if(!(Y&b(y)))continue;
                int k=y-W;
                Mask m=both(b(k));
                // A at x would normally step onto y. Its sentinel diagonal
                // suppresses that step. Supply all jumps via masked minima.
                if(g.e[d]&b(y))jumps[x][n++]={m,go[y][d]};
                else for(int t:{1,3}){
                    int j=(d+t)%4;
                    if(g.e[j]&b(y))jumps[x][n++]={m,go[y][j]};
                }
                // B at y can no longer step to x. Replace that direction
                // by one permitted jump. The fifth lane is a second diagonal.
                int j=d^2;
                if(g.e[j]&b(x))set(ix[x][j],k,lane(go[x][j]));
                else{
                    int h=(j+1)&3,f=(j+3)&3;
                    if(g.e[h]&b(x)){
                        set(ix[x][j],k,lane(go[x][h]));
                        if(g.e[f]&b(x)){
                            set(ix[x][4],k,lane(go[x][f]));valid[x][4]|=m;
                        }
                    }else if(g.e[f]&b(x))set(ix[x][j],k,lane(go[x][f]));
                    else valid[x][j]&=~m;
                }
            }
            nj[x]=n;
        }
    }
    static Vec iotaBytes(){
        return _mm512_set_epi64(0x3f3e3d3c3b3a3938,0x3736353433323130,0x2f2e2d2c2b2a2928,0x2726252423222120,0x1f1e1d1c1b1a1918,0x1716151413121110,0x0f0e0d0c0b0a0908,0x0706050403020100);
    }
    static Vec second(Vec v){
        v=_mm512_shuffle_i64x2(v,v,0x44);
        return _mm512_mask_add_epi8(v,~0ull<<32,v,bc(32));
    }
    void exits(const Layer*const* children,const Board& q,const Geometry& g,int l,int inf,const Byte* prior=nullptr,const Byte* priorLow=nullptr){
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
                int width=popcount(s.y);
                if(!width)continue;
                auto ptr=merge?prior:child->values.get()+s.off;
                auto low=ptr;
                if(merge)low=priorLow;
                else if(child->lowOfs.empty())low=child->lower.get()+s.off;
                else{
                    auto offset=child->lowOfs[&s-child->meta.data()];
                    if(offset!=UINT32_MAX)low=child->lower.get()+offset;
                }
                Mask m=s.y>>W;
                Vec scatter=second(_mm512_maskz_expand_epi8(m,iotaBytes()));
                if(reflected)scatter=perm(scatter,flip.v);
                Mask bothM=both(m);
                if(reflected)bothM=_mm512_movepi8_mask(perm(_mm512_movm_epi8(bothM),flip.v));
                EACH(j,s.x){
                    // Partial blocks are updated in place by different workers.
                    // Never read into the next row while merging one of them.
                    unsigned keep=merge?(1u<<width)-1:~0u;
                    Vec input=_mm512_inserti64x4(_mm512_castsi256_si512(_mm256_maskz_loadu_epi8(keep,ptr)),_mm256_maskz_loadu_epi8(keep,low),1);
                    Vec packed=_mm512_maskz_permutexvar_epi8(bothM,scatter,input);
                    ptr+=width;low+=width;
                    int x=reflected?mirror[j]:j;
                    Vec bv=packed&bc(15);
                    Vec av=_mm512_srli_epi16(packed,4)&bc(15);
                    bv=_mm512_mask_mov_epi8(bc(15),bothM,bv);
                    wallA[x].v=vmin(wallA[x].v,bv);
                    wallB[x].v=vmax(wallB[x].v,av);
                }
            }
        }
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
        Mask cols=q.y>>W;
        auto gather=second(_mm512_maskz_compress_epi8(cols,iotaBytes()));
        unsigned bytemask=(1U<<popcount(cols))-1;
        EACH(x,q.x){
            auto v=perm(_mm512_slli_epi16(wallB[x].v,4)|wallA[x].v,gather);
            _mm256_mask_storeu_epi8(out,bytemask,_mm512_castsi512_si256(v));
            _mm256_mask_storeu_epi8(nonloss,bytemask,_mm512_extracti64x4_epi64(v,1));
            out+=popcount(cols);nonloss+=popcount(cols);
        }
    }
    int run(const Board& q,const Layer*const* children,int l,Byte* out,Byte* nonloss,Walls consumed=0){
        Mask X=q.x,Y=q.y;
        if(!X||!Y)return 0;
        Mask cols=Y>>W,active=both(cols);
        int inf=stockWidth(l);
        Geometry g(q.key);g.avail&=~consumed;
        // Each candidate wall incurs a hash-table read in a different
        // child block. Start those reads before building the jump masks.
        if(l<L){
            auto rev=reverseKey(q.key);
            EACH(i,g.avail){
                auto c=q.key|f(i),d=rev|lr[i];
                auto key=beforeKey(d,c)?d:c;
                const auto* child=children[i];
                __builtin_prefetch(&child->index[child->hash(key)]);
            }
        }
        prepare(g,X,Y);
        exits(children,q,g,l,inf,consumed?out:nullptr,consumed?nonloss:nullptr);
        EACH(x,top)z[x].v=_mm512_maskz_mov_epi8(both(b(x-W)),bc(inf));
        EACH(x,X)z[x].v=_mm512_mask_mov_epi8(bc(inf),(cols&~b(lane(x)))<<32,bc(0));
        z[64].v=bc(inf);
        // A[x,*] uses the Z rows of reachable landing squares.
        // Z[x,*] uses only A[x,*]. An immediate update of Z after
        // computing that row is monotone in both halves. Every row
        // is revisited until a full pass leaves Z unchanged.
        auto first=[&](int x){
            Vec v=wallA[x].v;
            for(int j=0;j<4;j++)v=vmin(v,z[dest[x][j]].v);
            for(int j=0;j<nj[x];j++){
                auto [mask,t]=jumps[x][j];
                v=_mm512_mask_min_epu8(v,mask,v,z[t].v);
            }
            a[x].v=_mm512_mask_mov_epi8(bc(inf),active,v);
            if(x>=W)a[x].v=_mm512_mask_mov_epi8(a[x].v,both(b(x-W)),bc(0));
        };
        auto next=[&](int x){
            Vec v=wallB[x].v;
            for(int j=0;j<5;j++)v=vmax(v,_mm512_maskz_permutexvar_epi8(valid[x][j],ix[x][j].v,a[x].v));
            v=_mm512_mask_mov_epi8(bc(inf),active&~both(b(lane(x))),v);
            Mask change=_mm512_cmpneq_epu8_mask(z[x].v,v);
            z[x].v=v;
            return change;
        };
        int rounds=0;
        for(;;){
            Mask changed=0;
            if(!sweepOrder){
                EACH(x,X)first(x);
                EACH(x,X)changed|=next(x);
            }else if(sweepOrder==1){
                for(Mask rest=X;rest;){
                    int x=63-countl_zero(rest);
                    rest^=b(x);
                    first(x);changed|=next(x);
                }
            }else{
                EACH(x,X){first(x);changed|=next(x);}
            }
            if(++rounds>2000)abort();
            if(!changed)break;
        }
        auto gather=second(_mm512_maskz_compress_epi8(cols,iotaBytes()));
        unsigned bytemask=(1U<<popcount(cols))-1;
        EACH(x,X){
            auto v=perm(_mm512_slli_epi16(a[x].v,4)|z[x].v,gather);
            _mm256_mask_storeu_epi8(out,bytemask,_mm512_castsi512_si256(v));
            _mm256_mask_storeu_epi8(nonloss,bytemask,_mm512_extracti64x4_epi64(v,1));
            out+=popcount(cols);nonloss+=popcount(cols);
        }
        return rounds;
    }
};
