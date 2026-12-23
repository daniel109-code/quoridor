#pragma once
#include "board.hpp"
// Prove a runner wins against a pawn which can change position freely
// subject to a distance lower bound. Keep the jumps of each color explicit.
namespace game {
template<int colors=2>
struct RaceByDistance {
    // At index k every rival on color c at ordinary distance at least k
    // is covered. At a runner turn the guarantee is k+b runner moves.
    // At a rival turn it is k+b-1. The runner never spends a wall.
    static_assert(colors==1||colors==2);
    Cells step[82][colors]{},reply[82][colors]{},place[82][colors]{};
    Cells line[4]{};
    Cells open=0;
    static int group(int y){return (y%W+y/W)&(colors-1);}
    static int opposite(int c){return c^(colors-1);}
    Cells get(int k,int y,int us)const{
        return us?step[k][group(y)]:reply[k][group(y)];
    }
    Cells from(int d,Cells q)const{
        return line[d]&(d<2?q>>delta[d]:q<<(-delta[d]));
    }
    Cells jump(int d,Cells q)const{
        return from(d,q)|(~line[d]&(from((d+1)&3,q)|from((d+3)&3,q)));
    }
    void solve(const Geo&g,int b,int limit){
        if(limit<1||limit>N||b<0)abort();
        line[0]=g.d;line[1]=g.r;line[2]=g.d<<W;line[3]=g.r<<1;
        open=G[0];
        while(true){auto q=open|g.near(open);if(q==open)break;open=q;}
        // The rival can add any wall that leaves the runner a path.
        // Checking even the walls that strand the rival is conservative.
        for(int i=1;i<=limit;i++)fill_n(place[i],colors,open);
        if(b)for(auto w=g.free;w;){
            auto next=g.add(w.take());
            RaceByDistance child;
            child.solve(next,b-1,limit);
            for(int i=1;i<=limit;i++)for(int c=0;c<colors;c++)
                place[i][c]&=child.step[i][c]|~child.open;
        }
        Cells level[82]{},seen=G[1];
        level[0]=G[1];
        for(int i=1;i<N;i++){
            level[i]=g.near(level[i-1])&~seen;
            seen|=level[i];
            if(!level[i])break;
        }
        for(int c=0;c<colors;c++)step[0][c]=reply[0][c]=G[0];
        Cells groups[colors]{};
        for(int i=0;i<N;i++)groups[group(i)]|=sq(i);
        auto occupy=seen&~G[1];
        for(int k=1;k<=limit;k++){
            for(int c=0;c<colors;c++){
                auto sources=occupy&groups[c];
                // A step changes square color. A jump leaves it alone.
                Cells threat=0;
                if(k>=2){
                    for(int d=0;d<4;d++)threat|=from(d^2,level[k]&sources)&jump(d,level[k-2]);
                    threat&=~step[k-2][c];
                }
                if(colors>1)threat|=g.near(sources)&~step[k-1][c];
                Cells end=G[0]|(place[k][c]&step[k-1][opposite(c)]&~threat);
                reply[k][c]=end|reply[k-1][c];
                end=reply[k][c];
                Cells options=0,win=0;
                for(int d=0;d<4;d++){
                    Cells dest=from(d,end);
                    Cells ok=jump(d,end)|~sources;
                    // Retreat, then retry if a wall is spent. The proof
                    // for a trapped rival on the goal needs height >= 4.
                    if(H>=4&&k>=2)ok|=G[0];
                    win|=(dest&options)|from(d,end&ok);
                    options|=dest;
                }
                step[k][c]=G[0]|win|step[k-1][c];
            }
            occupy&=~level[k];
        }
    }
};
}
