#include "board.hpp"
#include <iostream>
using namespace game;
struct Tally{
    U n=0,legal=0,pairs=0,absent[2]{};
};
Tally hist[40];
int cap;
Cells live(const Geo&g,int target){
    Cells cover=G[target];
    for(;;){
        auto larger=cover|g.near(cover);
        if(cover==larger)return cover&~G[target];
        cover=larger;
    }
}
void visit(const Geo&g,Walls todo,int k){
    auto& t=hist[k];++t.n;
    auto north=live(g,0),south=live(g,1);
    t.legal+=!!(north&sq(W/2))&&!!(south&sq(N-W+W/2));
    int n=popcount(U(north)),m=popcount(U(south));
    t.pairs+=n*m-popcount(U(north&south));
    if(k<=10){
        Cells none=0,one=0;
        for(auto q=south;q;q&=q-1){
            auto s=first(q);
            auto clear=g.near(sq(s))&~G[1];
            if(!clear)none|=sq(s);
            else if(!(clear&(clear-1))&&(clear&north))one|=sq(s);
        }
        if(none||one){
            for(auto q=north;q;q&=q-1){
                int fixed=first(q);
                Cells maybe=(none|one)&~sq(fixed);
                for(auto u=south&~sq(fixed);u&&maybe;u&=u-1)
                    maybe&=~g.moves(first(u),fixed);
                t.absent[0]+=popcount(U(maybe&none));
                t.absent[1]+=popcount(U(maybe&one));
            }
        }
    }
    if(k<cap)while(todo){
        int i=todo.take();
        visit(g.add(i),todo-conflict[i],k+1);
    }
}
int main(int argc,char**argv){
    if(argc!=4||atoi(argv[1])<3||atoi(argv[1])>7||atoi(argv[1])!=atoi(argv[2])||atoi(argv[3])<0||atoi(argv[3])>20)return 2;
    initialize(atoi(argv[1]),atoi(argv[2]));
    if(N>=64)abort();
    cap=atoi(argv[3]);
    visit({},full,0);
    for(int k=0;k<=cap;++k){
        auto x=hist[k];
        printf("%d %d %d %lu %lu %lu %lu %lu\n",W,H,k,x.n,x.legal,x.pairs,x.absent[0],x.absent[1]);
    }
}
