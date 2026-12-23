// Validate the fixed 7x7 compact mask storage with and without SIMD.
#define AUDIT
#include "zone.cpp"
#include <random>
#include <cstdio>
static void require(bool b){if(!b)throw std::runtime_error("incorrect compact bank");}
int main(){
    initialize(7,7);
    Option q;q.bits=12;q.slots=48;
    Cache c(q,5);
    using Batch=Cache::Batch;
    struct alignas(64) Previous {
       U onH[8],offH[8],onV[8],offV[8];
       int16_t depth[8];
       uint8_t stock[8],action[8];
       unsigned next;
       uint8_t keep[8],ceiling[8];
#ifdef SPREAD
       Cells rivals[8];
#endif
#ifdef JOURNAL
       Link ref[8];
#endif
    };
    constexpr size_t before=sizeof(Previous);
    static_assert(sizeof(Batch)<before);
    printf("Eight entries in %zu bytes, reference %zu. Allocated %zu groups (%zu bytes).\n",sizeof(Batch),before,c.bank.size(),c.bank.size()*sizeof(Batch));
    std::mt19937_64 rng(445432);
    constexpr U mask=(U(1)<<36)-1;
    auto randomMask=[&](){return Walls{rng()&mask,rng()&mask};};
    Batch* bucket=c.bucket(9,12,true,true,3,true);
    auto same=[](Walls a,Walls b){return a.h==b.h&&a.v==b.v;};
    U hits=0,probes=0;
    for(int round=0;round<1000;++round){
        Proof truth[48];
        for(int i=0;i<48;++i){
            Proof p;
            p.t=1+rng()%48;p.move=i;p.ceiling=3;p.spend=rng()%5;
            if(round<72){
                int j=round<36?round:round+28;
                if(i%2)p.off=one(j);else p.on=one(j);
            }else{
                p.on=randomMask();p.off=randomMask();
                if(round%3){p.on=p.on&randomMask()&randomMask();p.off=p.off&randomMask()&randomMask();}
                p.off=p.off-p.on;
            }
            truth[i]=p;bucket[i/8].set(i&7,p);
            auto copy=bucket[i/8].get(i&7);
            require(same(copy.on,p.on)&&same(copy.off,p.off)&&copy.t==p.t&&copy.spend==p.spend&&copy.move==i);
        }
        for(int k=0;k<256;++k){
            int d=1+rng()%48,a=rng()%6;
            Walls s=randomMask();
            if(k%2){const auto& test=truth[k%48];s=(s|test.on)-test.off;}
            Proof got=c.tryBank(bucket,s,d,a);int expect=-1;
            for(int i=0;i<48;++i){
                auto& p=truth[i];
                if(p.fits(s)&&p.spend<=a&&p.bound(d)){expect=i;break;}
            }
            require(got.move==expect);++probes;hits+=expect>=0;
        }
    }
    printf("All 72 single-wall bits, 48000 entries and %lu lookups checked. Matches %lu.\n",probes,hits);
}
