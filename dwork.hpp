#pragma once
#include "dual.hpp"
// Relative stocks run in ascending order of P1's remaining walls.
// For each stock allocation, store first the P1-turn matrix, then
// the P2-turn matrix. A row is indexed by the P1 pawn square.
inline int lowStock(int l){return max(0,K-l);}
inline int numStocks(int l){return min(K,2*K-l)-lowStock(l)+1;}
inline int breadth(const Board&q){return popcount(q.x)*popcount(q.y);}
inline int entry(const Board&q,int j,int x,int y,bool turnB){
    return (2*j+turnB)*breadth(q)+popcount(q.x&(b(x)-1))*popcount(q.y)+popcount(q.y&(b(y)-1));
}
struct DistWork: DualWork {
    static constexpr int half=8;
    Row pa[half][64],pz[half][64];
    // Load both stock slots at a fixed pawn row. Invalid wall exits take
    // the neutral value. Only the columns of this row can be read during a partial merge.
    template<bool turnB>
    static Vec load(const Byte* src,int offset,int width,int j,int count,unsigned mask=~0u){
        auto one=[&](int t)->__m256i{
            if(t<0||t>=count)return _mm256_set1_epi8(turnB?0:-1);
            return _mm256_maskz_loadu_epi8(mask,src+offset+(2*t+turnB)*width);
        };
        return _mm512_inserti64x4(_mm512_castsi256_si512(one(j)),one(j+1),1);
    }
    void merge(const Board&q,const Layer*const* children,const Geometry&g,int l,
               Byte* out,Walls group,bool ready){
        int count=numStocks(l);
        int ww=breadth(q);
        Mask cols=q.y>>W,active=both(cols);
        Vec scatter=second(_mm512_maskz_expand_epi8(cols,iotaBytes()));
        int jrow=0;
        EACH(x,q.x){
            for(int j=0;j<count;j+=2){
                int k=j>>1;
                if(ready){
                    auto r=load<false>(out,jrow,ww,j,count,(1u<<popcount(cols))-1);
                    auto s=load<true>(out,jrow,ww,j,count,(1u<<popcount(cols))-1);
                    pa[k][x].v=_mm512_maskz_permutexvar_epi8(active,scatter,r);
                    pz[k][x].v=_mm512_mask_permutexvar_epi8(bc(255),active,scatter,s);
                }else{pa[k][x].v=bc(0);pz[k][x].v=bc(255);}
            }
            jrow+=popcount(cols);
        }
        if(l>=L)return;
        auto rev=reverseKey(q.key);
        int childCount=numStocks(l+1);
        int inc=lowStock(l)-lowStock(l+1);
        EACH(i,g.avail&group){
            auto c=q.key|f(i),d=rev|lr[i];
            bool reflected=beforeKey(d,c);
            auto& next=*children[i];
            auto& s=next.get(reflected?d:c);
            auto stride=breadth(s);if(!stride)continue;
            auto off=next.values.get()+s.off;
            Mask y=s.y>>W,valid=both(y);
            Vec scatter=second(_mm512_maskz_expand_epi8(y,iotaBytes()));
            if(reflected){
                scatter=perm(scatter,flip.v);
                valid=_mm512_movepi8_mask(perm(_mm512_movm_epi8(valid),flip.v));
            }
            int offset=0;
            EACH(source,s.x){
                int x=reflected?mirror[source]:source;
                for(int j=0;j<count;j+=2){
                    auto k=j>>1;
                    // Spending a wall by A leads to a B turn with one
                    // fewer A wall. A B placement leaves A's stock alone.
                    auto a=load<true>(off,offset,stride,j+inc-1,childCount);
                    auto z=load<false>(off,offset,stride,j+inc,childCount);
                    Vec ax=_mm512_maskz_permutexvar_epi8(valid,scatter,a);
                    Vec zx=_mm512_mask_permutexvar_epi8(bc(255),valid,scatter,z);
                    pa[k][x].v=vmax(pa[k][x].v,ax);
                    pz[k][x].v=vmin(pz[k][x].v,zx);
                }
                offset+=popcount(y);
            }
        }
    }
    void store(const Board&q,Byte* out,int j,int count,Row* va,Row* vz,bool final){
        Mask cols=q.y>>W;
        int n=popcount(cols),size=breadth(q);
        auto gather=second(_mm512_maskz_compress_epi8(cols,iotaBytes()));
        unsigned bytemask=(1U<<n)-1;
        auto ptr=out+2*j*size;
        EACH(x,q.x){
            Vec a=va[x].v,z=vz[x].v;
            if(final&&x>=W){
                a=_mm512_mask_mov_epi8(a,both(b(x-W)),bc(128));
                z=_mm512_mask_mov_epi8(z,both(b(x-W)),bc(128));
            }
            Vec v=perm(a,gather),u=perm(z,gather);
            _mm256_mask_storeu_epi8(ptr,bytemask,_mm512_castsi512_si256(v));
            _mm256_mask_storeu_epi8(ptr+size,bytemask,_mm512_castsi512_si256(u));
            if(j+1<count){
                _mm256_mask_storeu_epi8(ptr+2*size,bytemask,_mm512_extracti64x4_epi64(v,1));
                _mm256_mask_storeu_epi8(ptr+3*size,bytemask,_mm512_extracti64x4_epi64(u,1));
            }
            ptr+=n;
        }
    }
    void partial(const Board&q,const Layer*const* children,int l,Byte* out,Walls group,bool ready){
        if(!q.x||!q.y)return;
        Geometry g(q.key);
        merge(q,children,g,l,out,group,ready);
        int count=numStocks(l);
        for(int j=0;j<count;j+=2)store(q,out,j,count,pa[j/2],pz[j/2],false);
    }
    int solve(const Board&q,const Layer*const* children,int l,Byte* out,Walls consumed){
        Mask X=q.x,Y=q.y;
        if(!X||!Y)return 0;
        int count=numStocks(l);
        Geometry g(q.key);
        if(l<L){
            auto rev=reverseKey(q.key);
            EACH(i,g.avail&~consumed){
                auto c=q.key|f(i),d=rev|lr[i];
                auto key=beforeKey(d,c)?d:c;
                auto& child=*children[i];
                __builtin_prefetch(&child.index[child.hash(key)]);
            }
        }
        prepare(g,X,Y);
        merge(q,children,g,l,out,~consumed,bool(consumed));
        EACH(x,top)z[x].v=_mm512_mask_mov_epi8(bc(255),both(b(x-W)),bc(0));
        z[64].v=bc(0);
        int total=0;
        for(int slot=0;slot<count;slot+=2){
            int k=slot>>1,rounds=0;
            Mask active=Y>>W;
            if(slot+1<count)active=both(active);
            EACH(x,X)z[x].v=_mm512_maskz_mov_epi8(active&~both(b(lane(x))),bc(128));
            for(;;){
                Mask overflow=0,changed=0;
                EACH(x,X){
                    Vec v=pa[k][x].v;
                    for(int j=0;j<4;j++)v=vmax(v,z[dest[x][j]].v);
                    for(int j=0;j<nj[x];j++){
                        auto [mask,t]=jumps[x][j];
                        v=_mm512_mask_max_epu8(v,mask,v,z[t].v);
                    }
                    Mask legal=active&~both(b(lane(x)));
                    overflow|=legal&_mm512_cmpeq_epu8_mask(v,bc(129));
                    auto won=_mm512_cmpgt_epu8_mask(v,bc(128));
                    a[x].v=_mm512_maskz_mov_epi8(legal,_mm512_mask_sub_epi8(v,won,v,bc(1)));
                }
                EACH(x,X){
                    Vec v=pz[k][x].v;
                    for(int j=0;j<5;j++)v=vmin(v,_mm512_mask_permutexvar_epi8(bc(255),valid[x][j],ix[x][j].v,a[x].v));
                    Mask legal=active&~both(b(lane(x)));
                    // A 127-turn P2 win would collide with draw after swapping sides.
                    overflow|=legal&_mm512_cmpeq_epu8_mask(v,bc(126));
                    auto won=_mm512_cmplt_epu8_mask(v,bc(128));
                    v=_mm512_maskz_mov_epi8(legal,_mm512_mask_add_epi8(v,won,v,bc(1)));
                    changed|=_mm512_cmpneq_epu8_mask(v,z[x].v);
                    z[x].v=v;
                }
                if(overflow||++rounds>2000)abort();
                if(!changed)break;
            }
            total+=rounds;
            store(q,out,slot,count,a,z,true);
        }
        return total;
    }
};
