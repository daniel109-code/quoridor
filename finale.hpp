#pragma once
#include "board.hpp"
// Exact distance (capped after 120 target turns) for every nonterminal pawn
// pair on a given wall layout. Use for heavily revisited small endings.
namespace game {
struct EndTable {
    static constexpr int limit=120, inf=limit+1;
    using Dist=unsigned char;
    Dist a[81][81],b[81][81];
    Cells X,Y;
    static Cells reach(const Geo& g,Cells p){
        for(;;){
            auto next=p|g.near(p);
            if(next==p)return p;
            p=next;
        }
    }
    struct Adj{
        int u,first,second;
        Cells jumps;
    };
    struct Events{
        Cells arrive[inf+1][81],release[inf+1][81];
    };
    void solve(const Geo&g,int aLeft,int bLeft){
        X=reach(g,G[0])&~G[0];
        Y=reach(g,G[1])&~G[1];
        if(!X||!Y)return;
        // First accumulate wall exits, in the coordinates of the child.
        bool walls=aLeft||bLeft;
        memset(a,inf,sizeof a);
        memset(b,walls?0:inf,sizeof b);
        if(walls)for(auto options=g.free;options;){
            auto child=g.add(options.take());
            for(int us=0;us<2;us++){
                if(!(us?aLeft:bLeft))continue;
                EndTable next;
                next.solve(child,aLeft-us,bLeft-!us);
                if(!next.Y||!next.X)continue;
                for(auto xs=next.X;xs;xs&=xs-1){
                    int x=first(xs);
                    for(auto ys=next.Y&~sq(x);ys;ys&=ys-1){
                        int y=first(ys);
                        if(us)a[x][y]=min(a[x][y],next.b[x][y]);
                        else b[x][y]=max(b[x][y],next.a[x][y]);
                    }
                }
            }
        }
        // An A wall takes one of A's turns. A B wall does not. Schedule
        // changes to the two wall conditions at precisely those horizons.
        static thread_local Events events;
        Cells canA[81]{},canB[81]{};
        int last=1;
        if(walls){
            memset(&events,0,sizeof events);
            for(auto xs=X;xs;xs&=xs-1){
                int x=first(xs);
                for(auto ys=Y&~sq(x);ys;ys&=ys-1){
                    int y=first(ys);
                    int whenA=a[x][y]+1,whenB=max(1,int(b[x][y]));
                    if(whenA<=limit){
                        events.arrive[whenA][x]|=sq(y);last=max(last,whenA);
                    }
                    if(whenB<=limit){
                        events.release[whenB][x]|=sq(y);last=max(last,whenB);
                    }
                }
            }
            memset(a,inf,sizeof a);
            memset(b,inf,sizeof b);
        }
        // A row indexed by x holds one bit per y. The diagonal is always
        // clear, suppressing the ordinary move onto an occupied square.
        Cells A[81]{},B[82]{},step[81];
        int degree[81];
        Adj adj[81][4];
        for(int p=0;p<N;p++){
            step[p]=g.near(sq(p));
            if(G[0]&sq(p))B[p]=Y&~sq(p);
        }
        auto jump=[&](int from,int over){
            int z=2*over-from;
            if(unsigned(z)<unsigned(N)&&(step[over]&sq(z)))return sq(z);
            return step[over]&~sq(from);
        };
        for(auto xs=X;xs;xs&=xs-1){
            int x=first(xs),n=0;
            for(auto ns=step[x];ns;ns&=ns-1){
                int u=first(ns);
                auto j=jump(x,u);
                int p=j?first(j):81;
                if(j)j&=j-1;
                adj[x][n++]={u,p,j?first(j):81,jump(u,x)};
            }
            degree[x]=n;
            if(!walls)canB[x]=Y&~sq(x);
        }
        for(int t=1;t<=limit;t++){
            Cells changed=0;
            for(auto xs=X;xs;xs&=xs-1){
                int x=first(xs);
                if(walls&&t<=last){
                    canA[x]|=events.arrive[t][x];
                    canB[x]|=events.release[t][x];
                }
                Cells v=canA[x];
                for(int j=0;j<degree[x];++j){
                    auto& edge=adj[x][j];
                    v|=B[edge.u]|((B[edge.first]|B[edge.second])&sq(edge.u));
                }
                v&=Y&~sq(x);
                for(auto add=v&~A[x];add;add&=add-1)a[x][first(add)]=t;
                A[x]=v;
            }
            for(auto xs=X;xs;xs&=xs-1){
                int x=first(xs);
                // B refutes the bound by stepping to any losing y,
                // or by reaching the low goal, or by jumping over x.
                Cells bad=(sq(N)-1)&~(A[x]|sq(x));
                Cells fail=g.near(bad);
                for(int j=0;j<degree[x];++j){
                    auto& edge=adj[x][j];
                    if(edge.jumps&bad)fail|=sq(edge.u);
                }
                Cells v=canB[x]&~fail;
                changed|=v^B[x];
                for(auto add=v&~B[x];add;add&=add-1)b[x][first(add)]=t;
                B[x]=v;
            }
            if(!changed&&t>=last)break;
        }
    }
    int get(int x,int y,bool us)const{
        if(!(X&sq(x))||!(Y&sq(y))||x==y)abort();
        return us?a[x][y]:b[x][y];
    }
};
}
