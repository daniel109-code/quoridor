// Find a P1 strategy under a bound on how many P1 pawn moves
// P2 may answer by placing a wall. Check every positive result
// independently with checkinitiative.cpp. A failure is inconclusive.
#include "board.hpp"
#include <iostream>
#include <vector>
#include <map>
#include <tuple>
#include <algorithm>
#include <ctime>
#include <string>
using namespace game;
using State=tuple<U,U,int,int,int,int,int>;
using Win=pair<int,int>;
struct Entry {
    Walls g;
    uint32_t key=0;
    int16_t lo=0,hi=200,m=-1;
};
struct Solver{
    U nodes=0,hits=0,wallcount=0,legal=0;
    int maxBits,force=-1;
    U limit=0;
    vector<Entry> cache;
    map<State,Win> moves;
    int lastB[64]{},killer[2][81][81];
    Solver(int bits):maxBits(bits),cache(U(1)<<bits){
        memset(killer,-1,sizeof killer);
        memset(lastB,-1,sizeof lastB);
    }
    static U hash(Walls g,U state){
        U z=(g.h*0xb6dfde9d6a6499ebUL)^(g.v*0x9e3779b97f4a7c15UL)^(state*0x724d324569b36eafUL);
        z=(z^(z>>28))*0x469019bff24f1b29UL;
        return z^(z>>31);
    }
    struct Limit{};
    int a(const Geo&g,int x,int y,int m,int b,int r,int d,int step=0){
        if(!d)return 0;
        if(++nodes==limit)throw Limit{};
        r=min(r,b);b=min(b,r+m);
        const uint32_t k=1+x+(y<<7)+(m<<14)+(b<<18)+(r<<22);
        auto &slot=cache[hash(g.placed,k)>>(64-maxBits)];
        bool same=slot.key==k&&slot.g==g.placed;
        if(same&&(slot.lo>=d||slot.hi<=d)){++hits;return slot.hi<=d?slot.hi:0;}
        auto finish=[&](int result,int action)->int{
            if(slot.key!=k||!(slot.g==g.placed))slot=Entry{g.placed,k};
            if(result){
                if(result<slot.hi){slot.hi=result;slot.m=action;}
                if(m||r){
                    auto &p=moves[{g.placed.h,g.placed.v,x,y,m,b,r}];
                    if(!p.first||p.first>result)p={result,action};
                }
            }else slot.lo=max<int>(slot.lo,d);
            if(slot.lo>=slot.hi)abort();
            return result;
        };
        auto pawns=g.moves(x,y);
        if(pawns&G[0])return finish(1,128+first(pawns&G[0]));
        if(d<=1||g.dist(x,0)>d+1)return finish(0,-1);
        // When P1 can finish with just pawn moves, a separate pawn-race
        // verifier can check the continuation directly.
        if(m&&!r&&(step||force<0)){
            int v=a(g,x,y,0,0,0,d,step+1);
            if(v)return finish(v,255);
        }
        auto turns=[&](const Geo&h,int u,int n,bool placed){
            auto opts=h.moves(y,u);
            if(opts&G[1])return 0;
            int length=1;
            auto run=[&](int q){
                int v=a(h,u,q,n,b,r,d-1,step+1);
                if(!v)return false;
                length=max(length,v+1);
                return true;
            };
            auto front=opts;
            int best=100,choice=-1;
            for(;front;front&=front-1){
                int q=first(front);
                int price=h.dist(q,1);
                if(price<best)best=price,choice=q;
            }
            if(choice<0)abort();
            if(!run(choice))return 0;
            opts^=sq(choice);
            if(b&&(placed||r)){
                auto reply=[&](int id){
                    ++wallcount;
                    auto f=h.add(id);
                    if(f.dist(u,0)==255||f.dist(y,1)==255)return true;
                    ++legal;
                    int v=a(f,u,y,n,b-1,r-!placed,d-1,step+1);
                    if(!v){killer[1][u][y]=id;lastB[d%64]=id;return false;}
                    length=max(length,v+1);
                    return true;
                };
                Walls remaining=h.free;
                auto test=[&](int i){
                    if(i>=0&&remaining.has(i)){remaining=remaining-one(i);return reply(i);}
                    return true;
                };
                if(!test(killer[1][u][y])||!test(lastB[d%64]))return 0;
                Path route;
                route.set(h,u,0);
                if(route.len==255)abort();
                for(int j=0;j<route.len;++j){
                    auto mask=remaining&across[route.cells[j]][route.cells[j+1]];
                    while(mask){int i=mask.take();if(!test(i))return 0;}
                }
                while(remaining)if(!reply(remaining.take()))return 0;
            }
            while(opts){
                int next=first(opts);opts&=opts-1;
                if(!run(next))return 0;
            }
            return length;
        };
        auto Astep=[&](int z){
            auto t=turns(g,z,m,false);
            if(t)return finish(t,z+128);
            return 0;
        };
        auto Awall=[&](int i){
            auto f=g.add(i);
            if(f.dist(x,0)==255||f.dist(y,1)==255)return 0;
            int t=turns(f,x,m-1,true);
            if(t){
                killer[0][x][y]=i;
                return finish(t,i);
            }
            return 0;
        };
        if(!step&&force>=0){
            if(force>=128)return Astep(force-128);
            return Awall(force);
        }
        int closest=255,t=-1;
        for(auto f=pawns;f;f&=f-1){
            auto z=first(f);
            int price=g.dist(z,0)*2+(z!=x+9);
            if(price<closest){closest=price;t=z;}
        }
        if(t<0)abort();
        int val=Astep(t);
        if(val)return val;
        pawns^=sq(t);
        Walls remaining=m?g.free:Walls{};
        if(m){
            auto trywall=[&](int i){
                if(i>=0&&remaining.has(i)){
                    remaining=remaining-one(i);
                    return Awall(i);
                }
                return 0;
            };
            if(int v=trywall(killer[0][x][y]))return v;
            Path p;p.set(g,y,1);
            for(int j=0;j<p.len;++j){
                auto mask=across[p.cells[j]][p.cells[j+1]]&remaining;
                while(mask){
                    int v=trywall(mask.take());
                    if(v)return v;
                }
            }
        }
        while(pawns){
            int z=first(pawns);pawns&=pawns-1;
            int v=Astep(z);if(v)return v;
        }
        while(remaining){
            int v=Awall(remaining.take());if(v)return v;
        }
        return finish(0,-1);
    }
};
int main(int argc,char**argv){
    if(argc<4||argc>6){
        fprintf(stderr,"usage: initiative P1_walls P2_after_pawn_limit P1_turns [node_limit] [opening]\n");
        return 2;
    }
    initialize(9,9);
    int m=atoi(argv[1]),r=atoi(argv[2]),d=atoi(argv[3]);
    if(m<0||m>10||r<0||r>10||d<1||d>120)return 2;
    Solver q(20);
    q.limit=argc>4?strtoul(argv[4],0,10):0;
    if(argc>5&&string(argv[5])!="-"){
        q.force=parseMove(argv[5],false);
        if(q.force<128?!m:!(Geo{}.moves(4,76)&sq(q.force-128)))return 2;
    }
    int result=0;
    auto start=clock();
    try {result=q.a(Geo{},4,76,m,10,r,d);}
    catch(Solver::Limit&){result=-1;}
    fprintf(stderr,"m %d r %d d %d result %d in nodes %lu hits %lu tested %lu legal %lu actions %zu cpu %.4f\n",m,r,d,result,q.nodes,q.hits,q.wallcount,q.legal,q.moves.size(),(clock()-start)*1./CLOCKS_PER_SEC);
    if(result>0){
        printf("INIT1 %d %d %d\n",m,r,result);
        for(auto &ent:q.moves){
            auto [h,v,x,y,a,b,r]=ent.first;
            auto [t,j]=ent.second;
            printf("%lx %lx %d %d %d %d %d %d %d\n",h,v,x,y,a,b,r,t,j);
        }
        return 0;
    }
    return 3;
}
