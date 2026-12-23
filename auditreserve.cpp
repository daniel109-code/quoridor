// Validate the spare-wall delay lemma against ordinary minimax on
// complete wall subgames. The runner has no stock, the defender 1 or 2.
#include "finale.hpp"
#include <random>
#include <stdexcept>
using namespace game;
struct Counts {
    U cases=0,eligible=0,needed=0,exempt=0,exceptions=0,skips=0;
};
void examine(const Geo&g,int reserve,int total,int limit,Counts&c){
    EndTable t;
    t.solve(g,0,reserve);
    int d[81];
    for(int i=0;i<N;++i)d[i]=g.dist(i,0);
    for(auto X=t.X;X;X&=X-1){
        int x=first(X);
        for(auto Y=t.Y&~sq(x);Y;Y&=Y-1){
            int y=first(Y);
            int sep=abs(x/W-y/W)+abs(x%W-y%W);
            auto edges=g.near(sq(y));
            bool two=edges&(edges-1);
            bool jump=false;
            for(auto z=g.moves(x,y)&~g.near(sq(x));z;z&=z-1)
                jump|=d[first(z)]<=d[x]-2;
            for(int us=0;us<2;us++){
                ++c.cases;
                int actual=t.get(x,y,us);
                if(actual<d[x]-1)throw runtime_error("general distance");
                bool aligned=(sep+us)%2;
                bool base=aligned&&(sep>1+us||two);
                if(base&&actual<d[x])throw runtime_error("basic checkerboard");
                bool condition=reserve>=2||aligned||sep>2+us||
                    (two&&total<limit)||bool(sq(y)&G[0]);
                if(condition&&(!us||!jump)){
                    ++c.eligible;
                    if(!base)++c.needed;
                    if(actual<d[x]){
                        fprintf(stderr,"failure %dx%d %lx %lx x %d y %d us %d stock %d distance %d actual %d\n",
                                W,H,g.placed.h,g.placed.v,x,y,us,reserve,d[x],actual);
                        throw runtime_error("new reserve rule");
                    }
                }else if(actual<d[x]){
                    if(us&&jump)++c.exempt;
                    else ++c.exceptions;
                }else ++c.skips;
            }
        }
    }
}
int main(int argc,char**argv){
    if(argc!=5)return 2;
    int n=atoi(argv[1]),supply=atoi(argv[2]),b=atoi(argv[3]),samples=atoi(argv[4]);
    initialize(n,n);
    int limit=n==6?8:n==7?12:n==8?15:n==9?21:0;
    if(limit<supply||b<1||b>2||samples<=0||supply<b)return 2;
    mt19937 rng(2081785+10000*n+100*supply+b);
    Counts c;
    int layouts=0;
    while(layouts<samples){
        Geo g;
        auto move=[&](int i){
            if(!g.free.has(i))throw runtime_error("overlap");
            g=g.add(i);
        };
        if(!layouts&&n==9&&supply==20){
            for(string m:{"d4v","e4h","e5v","c6h","f6h","d7v","e7v","c8h","f8h",
                          "a1h","a2h","a3h","a4h","a5h","a6h","a7h","a8h","h1h","h2h"}){
                if(g.placed.size()>=supply-b)break;
                move(m[0]-'a'+(m[1]-'1')*(n-1)+64*(m[2]=='v'));
            }
        }else{
            int wanted=supply-b;
            while(wanted--&&g.free){
                auto next=g.free;
                int j=rng()%next.size();
                while(j-->0)next.take();
                move(next.take());
            }
        }
        if(g.placed.size()!=supply-b)continue;
        if(g.dist(n/2,0)==255||g.dist(n*n-n+n/2,1)==255)continue;
        examine(g,b,supply,limit,c);++layouts;
    }
    printf("%dx%d %d placed, %d reserve, %d layouts. %lu pairs and turns, %lu eligible, %lu beyond checkerboard. "
           "%lu savings with immediate jump, %lu without. %lu inconclusive. PASS\n",
           n,n,supply-b,b,layouts,c.cases,c.eligible,c.needed,c.exempt,c.exceptions,c.skips);
}
