#pragma once
#include "board.hpp"
// A runner steps without using walls. The other player can wait or
// spend a wall, but the other pawn is absent. A wall must preserve the
// runner's route only. Minimize runner turns minus walls used against it.
// Optional deadlines protect a route from contact with a real pawn.
namespace game {
struct Obstruction {
    static constexpr int unreachable=32000;
    using Score=short;
    struct Values {
        Score step[81],block[81];
        int get(int x,bool us)const{return us?step[x]:block[x];}
    };
    Score barrier[81]{};
    int credit=1;
    static Cells open(const Geo&g){
        Cells r=G[0];
        while(true){auto q=r|g.near(r);if(q==r)return q;r=q;}
    }
    static void distance(const Geo& g,Cells start,Score* out){
        fill_n(out,N,unreachable);
        Cells seen=start;
        for(int i=0;start;++i){
            for(auto q=start;q;q&=q-1)out[first(q)]=i;
            start=g.near(start)&~seen;
            seen|=start;
        }
    }
    // 'pace' is the initial ordinary distance to the rival's own goal.
    // Impose a deadline on each arrival. When the rival acts first its
    // extra turn is accounted for by the final comparison with pace.
    void avoid(const Geo& g,int rival,int pace){
        Score from[81];
        distance(g,sq(rival),from);
        for(int x=0;x<N;x++)
            barrier[x]=max(0,pace+int(!(G[0]&sq(x)))-from[x]);
    }
    void solve(const Geo&g,int stock,Values& v,bool guarded=false)const{
        if(stock==0&&!guarded){
            distance(g,G[0],v.step);
            copy_n(v.step,N,v.block);
            return;
        }
        Score release[81];
        copy_n(barrier,N,release);
        if(stock>0){
            for(auto slots=g.free;slots;){
                Values child;
                solve(g.add(slots.take()),stock-1,child,guarded);
                for(int x=0;x<N-W;x++)
                    if(child.step[x]!=unreachable)
                        release[x]=max<int>(release[x],child.step[x]-credit);
            }
        }
        finish(g,release,v);
    }
    static void finish(const Geo&g,const Score*release,Values&v){
        // A vertex joins 'step' one unit after any neighbor joins 'block'.
        // It joins 'block' only after spending a wall cannot delay it any
        // further. An open path of length <N always exists on the subset
        // reachable from the goal, so the largest release plus N suffices.
        int last=*max_element(release,release+N);
        if(last<0||last>1800)abort();
        Cells schedule[1801];
        fill_n(schedule,last+1,Cells(0));
        fill_n(v.step,N,Score(unreachable));
        fill_n(v.block,N,Score(unreachable));
        for(int x=0;x<N;x++)schedule[release[x]]|=sq(x);
        Cells eligible=0,steps=0,blocks=0;
        for(int d=0;d<=last+N;d++){
            if(d<=last)eligible|=schedule[d];
            auto earlier=blocks;
            auto next=(eligible&G[0])|(g.near(blocks)&~G[0]);
            for(auto xs=next&~steps;xs;xs&=xs-1)v.step[first(xs)]=d;
            steps|=next;
            blocks=steps&eligible;
            for(auto xs=blocks&~earlier;xs;xs&=xs-1)v.block[first(xs)]=d;
            if(d>=last&&blocks==earlier)return;
        }
        abort();
    }
};
}
