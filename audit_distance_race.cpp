#include "distance_race.hpp"
#include "obstacles.hpp"
#include "finale.hpp"
#include <random>
#include <stdexcept>
using namespace game;
struct Counts {
    U grey=0,colour=0,missing=0,both=0,cases=0,shorter=0,old=0,wins=0,exact=0,proved=0,extra=0,retired=0;
    U slower=0,adjacent=0,oldAdj=0,addedAdj=0;
};
// Rebuild the top layout with scalar moves and a direct loop over
// every occupied-neighbor case. The exact race solver below includes
// legal opposing walls, compulsory jumps, and possible draws.
template<int C>
void checkTable(const Geo&g,const RaceByDistance<C>& board,int limit){
    auto require=[](bool x){if(!x)throw runtime_error("scalar race recurrence");};
    int distance[81];Cells cells[2]{};
    auto bit=[](Cells set,int x){return bool(set&sq(x));};
    for(int y=0;y<N;y++){
        distance[y]=g.dist(y,1);
        if(distance[y]>0&&distance[y]!=255)cells[board.group(y)]|=sq(y);
    }
    for(int k=1;k<=limit;k++)for(int c=0;c<C;c++){
        Cells enemies=cells[c];
        for(auto q=enemies;q;q&=q-1)if(distance[first(q)]<k)enemies&=~sq(first(q));
        auto next=board.reply[k][c];
        for(int x=0;x<N-W;x++){
            bool can=bit(board.place[k][c],x)&&bit(board.step[k-1][board.opposite(c)],x);
            auto near=g.near(sq(x));
            for(auto q=near&enemies;q;q&=q-1){
                int y=first(q);
                if(C>1&&!bit(board.step[k-1][c],x))can=false;
                if(distance[y]!=k||k<2)continue;
                auto land=g.moves(y,x)&~g.near(sq(y));
                for(auto p=land;p;p&=p-1)if(distance[first(p)]==k-2&&!bit(board.step[k-2][c],x))can=false;
            }
            can|=bit(board.reply[k-1][c],x);
            require(can==bit(next,x));
            bool advance=bit(board.step[k-1][c],x);
            for(auto q=near&next;q;q&=q-1){
                int y=first(q);
                if(!bit(enemies,y)||(g.moves(x,y)&next)||(H>=4&&k>=2&&bit(G[0],y)))advance=true;
            }
            require(advance==bit(board.step[k][c],x));
        }
    }
}
void examine(const Geo&g,int stock,Counts&c,int id){
    EndTable t;t.solve(g,0,stock);
    Obstruction::Score dist[81];Obstruction::distance(g,G[1],dist);
    int top=1;
    for(auto y=t.Y;y;y&=y-1)top=max<int>(top,dist[first(y)]);
    RaceByDistance<> d;d.solve(g,stock,top);
    RaceByDistance<1> mono;mono.solve(g,stock,top);
    checkTable(g,d,top);
    checkTable(g,mono,top);
    for(auto Y=t.Y;Y;Y&=Y-1){
        int y=first(Y),own=dist[y];
        Obstruction board;
        board.avoid(g,y,own);
        Obstruction::Values safe;
        if(stock<=2)board.solve(g,stock,safe,true);
        for(auto X=t.X&~sq(y);X;X&=X-1){
            int x=first(X);
            bool near=(g.near(sq(x))&sq(y));
            for(int us=0;us<2;us++){
                ++c.cases;
                int actual=t.get(x,y,us);
                c.wins+=actual!=EndTable::inf;
                bool old=stock<=2&&safe.get(x,us)+!us<=own;
                c.old+=old;c.oldAdj+=old&&near;
                int k=0;
                for(int i=1;i<=own;i++)if(d.get(i,y,us)&sq(x)){k=i;break;}
                int grey=0;
                for(int i=1;i<=own;i++)if(mono.get(i,y,us)&sq(x)){grey=i;break;}
                if(grey&&actual>grey+stock-!us)abort();
                c.grey+=grey>0;c.colour+=k&&!grey;c.missing+=grey&&!k;
                c.both+=grey||k||old;
                if(k){
                    if(actual>k+stock-!us){
                        fprintf(stderr,"violation n%d b%d example %d %lx %lx x%d y%d us%d actual%d k%d o%d\n",W,stock,id,g.placed.h,g.placed.v,x,y,us,actual,k,own);
                        abort();
                    }
                    c.proved++;c.extra+=!old;c.exact+=(actual==k+stock-!us);
                    c.adjacent+=near;c.addedAdj+=near&&!old;
                    if(old&&k-!us<safe.get(x,us))++c.shorter;
                    if(old&&k-!us>safe.get(x,us))++c.slower;
                }else if(old)++c.retired;
            }
        }
    }
}
int main(int argc,char**argv){
    if(argc!=5)return 2;
    int n=atoi(argv[1]),supply=atoi(argv[2]),stock=atoi(argv[3]),samples=atoi(argv[4]);
    initialize(n,n);
    if(n<3||n>9||supply-stock>(n-1)*(n-1)||stock<0||stock>3||samples<=0||supply<stock||supply>20)return 2;
    mt19937 rng(816933+10000*n+100*supply+stock);
    Counts c;
    int layouts=0;
    long long attempts=0;
    while(layouts<samples){
        if(++attempts>samples*10000LL)return 2;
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
    if(n==7&&stock==1&&supply==10){
        Geo g;Walls layout{0x52240208,0x80020};
        while(layout){int i=layout.take();if(!g.free.has(i))abort();g=g.add(i);}
        EndTable exact;exact.solve(g,0,1);
        RaceByDistance<> table;table.solve(g,1,10);
        if(g.dist(28,1)!=10||exact.get(29,28,0)!=7)abort();
        if(!(table.get(7,28,0)&sq(29))||(table.get(6,28,0)&sq(29)))abort();
        Obstruction earlier;Obstruction::Values safe;
        earlier.avoid(g,28,10);earlier.solve(g,1,safe,true);
        if(safe.block[29]+1<=10)abort();
        puts("7x7 example b5 a5, P2 to play. P1 needs exactly 7 more turns.");
    }
    printf("n%d stock %d placed %d layouts %d. %lu cases %lu wins old %lu new %lu extra %lu lost %lu exact %lu shorter %lu slower %lu old_adj %lu adj %lu added_adj %lu grey %lu plus %lu minus %lu all %lu PASS\n",
           n,stock,supply-stock,layouts,c.cases,c.wins,c.old,c.proved,c.extra,c.retired,c.exact,c.shorter,c.slower,c.oldAdj,c.adjacent,c.addedAdj,c.grey,c.colour,c.missing,c.both);
}
