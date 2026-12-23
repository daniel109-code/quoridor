// Test the separated route bound against full race minimax, and compare
// the timing recurrence with a separate relaxation at each top layout.
#include "obstacles.hpp"
#include "finale.hpp"
#include <random>
#include <stdexcept>
using namespace game;
struct Counts {
    U cases=0, basic=0,guarded=0,wins=0,exact=0,anyWall=0;
    U upper=0,compared=0,ordinary=0,naive=0;
    int worst=0;
};
void check(bool q){if(!q)throw runtime_error("obstruction check");}
void compare(const Geo& g,int reserve,Obstruction &route,const Obstruction::Values& values){
    using V=Obstruction::Values;
    V slow;
    int floor[81];
    copy_n(route.barrier,N,floor);
    for(auto w=g.free;w&&reserve;){
        V alt;
        auto next=g.add(w.take());
        route.solve(next,reserve-1,alt,true);
        for(int x=0;x<N-W;x++)
            if(next.dist(x,0)!=255)floor[x]=max(floor[x],alt.step[x]-route.credit);
    }
    for(int x=0;x<N;x++)slow.step[x]=slow.block[x]=x>=N-W?floor[x]:Obstruction::unreachable;
    for(int i=0;i<N;i++){
        bool changed=false;
        for(int x=0;x<N-W;x++){
            int candidate=Obstruction::unreachable;
            for(auto t=g.near(sq(x));t;t&=t-1)candidate=min(candidate,1+slow.block[first(t)]);
            if(candidate<slow.step[x]){
                changed=true;slow.step[x]=candidate;
                slow.block[x]=max(candidate,floor[x]);
            }
        }
        if(!changed)break;
    }
    for(int x=0;x<N;x++)check(values.step[x]==slow.step[x]&&values.block[x]==slow.block[x]);
}
void examine(const Geo& g,int stock,Counts& c,int id){
    EndTable t;
    t.solve(g,0,stock);
    Obstruction unguarded;
    Obstruction::Values simple;
    unguarded.solve(g,stock,simple);
    compare(g,stock,unguarded,simple);
    for(auto Y=t.Y;Y;Y&=Y-1){
        int y=first(Y),own=g.dist(y,1),rival=g.dist(y,0);
        Obstruction board;
        board.avoid(g,y,own);
        Obstruction::Values safe;
        board.solve(g,stock,safe,true);
        if(y==first(t.Y))compare(g,stock,board,safe);
        for(auto X=t.X&~sq(y);X;X&=X-1){
            int x=first(X);
            int dist=g.dist(x,0);
            for(int us=0;us<2;us++){
                ++c.cases;
                int s=!us,actual=t.get(x,y,us);
                c.wins+=actual!=EndTable::inf;
                int v=simple.get(x,us),z=safe.get(x,us);
                check(dist<=v&&v<=z&&z!=Obstruction::unreachable);
                c.worst=max(c.worst,v-dist);
                bool basic=own>=v+s&&rival>v+s;
                bool guarded=own>=z+s;
                // The simple theorem controls actual time whenever it
                // applies. Guarded may have a larger numerical value.
                int bound=(basic?v:z)+stock;
                if(basic||guarded){
                    if(actual>bound){
                        fprintf(stderr,"false %lx %lx x%d y%d us%d actual%d v%d z%d own%d rival%d\n",
                                g.placed.h,g.placed.v,x,y,us,actual,v,z,own,rival);abort();
                    }
                    c.basic+=basic;c.guarded+=guarded;
                    c.anyWall+=!basic&&guarded;
                    c.exact+=actual==bound;c.upper++;
                }
                if(own>=v+s){
                    ++c.ordinary;
                    if(actual>v+stock){
                        if(!c.naive)fprintf(stderr,"unprotected n%d b%d example %d %lx %lx x%d y%d us%d actual%d v%d z%d own%d rival%d\n",
                                W,stock,id,g.placed.h,g.placed.v,x,y,us,actual,v,z,own,rival);
                        ++c.naive;
                    }
                }
            }
        }
        ++c.compared;
    }
}
int main(int argc,char**argv){
    if(argc!=5)return 2;
    int n=atoi(argv[1]),supply=atoi(argv[2]),stock=atoi(argv[3]),samples=atoi(argv[4]);
    initialize(n,n);
    if(stock<0||stock>2||samples<=0||supply<stock||supply>20)return 2;
    mt19937 rng(816933+10000*n+100*supply+stock);
    Counts c;
    int layouts=0;
    while(layouts<samples){
        Geo g;
        int wanted=supply-stock;
        while(wanted--&&g.free){
            auto next=g.free;
            int k=rng()%next.size();
            while(k-->0)next.take();
            g=g.add(next.take());
        }
        if(g.placed.size()!=supply-stock||g.dist(n/2,0)==255||g.dist(n*n-n+n/2,1)==255)continue;
        examine(g,stock,c,layouts++);
    }
    if(n==9&&supply==20&&stock==2){
        Geo g;
        for(int i=0;i<6;i++)g=g.add(i*8).add(i*8+7);
        for(int i=0;i<3;i++)g=g.add(65+16*i).add(70+16*i);
        const int x=49,y=39;
        Obstruction board;
        Obstruction::Values plain,protectedRoute;
        board.solve(g,2,plain);
        board.avoid(g,y,g.dist(y,1));
        board.solve(g,2,protectedRoute,true);
        EndTable t;t.solve(g,0,2);
        check(g.dist(x,0)==3&&g.dist(y,1)==4&&g.dist(y,0)==4);
        check(plain.step[x]==4&&protectedRoute.step[x]==4&&t.get(x,y,true)==6);
        puts("9x9 example e6 d5. Simple cost 4, deadline cost 4, rival distances 4 and 4. Runner wins in exactly 6 turns.");
    }
    printf("%dx%d stock %d placed %d layouts %d. %lu pairs and turns %lu runner wins. Simple %lu deadline %lu union %lu extra %lu exact %lu. Unprotected %lu of which %lu incorrect timing or outcome. Max extra cost %d. PASS\n",
           n,n,stock,supply-stock,layouts,c.cases,c.wins,c.basic,c.guarded,c.upper,c.anyWall,c.exact,c.ordinary,c.naive,c.worst);
}
