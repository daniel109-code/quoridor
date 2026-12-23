#pragma once
#include "board.hpp"
#include <vector>

namespace game {
// Small look-ahead only. This scores delaying walls for a separate search.
struct Scout {
    enum Mode { noGuard, protectTrue, protectFalse };
    U visits=0,probes=0,removed=0;
    int mask=3;
    int y;
    struct Answer {bool ok;Walls guard;};
    struct Pair {int move,d;};
    static Walls viable(const Geo&g,int x,int y,int i){
        Path a,b;a.set(g,x,0);b.set(g,y,1);
        assert(a.len!=255&&b.len!=255);
        return conflict[i]|a.walls|b.walls;
    }
    template<Mode need> Answer race(const Geo&g,int x,int k,int a,int value,int d){
        // The runner picks a pawn move or spends a wall. It costs one
        // point. The defending pawn stays put in this ranking exercise.
        ++visits;
        if(value<=1)return {true,{}};
        Walls guard;
        auto moves=g.moves(x,y);
        if constexpr(need==protectTrue){
            int z=y+(y-x);
            if((g.near(sq(x))&sq(y))&&unsigned(z)<unsigned(N)&&(g.near(sq(y))&sq(z)))guard=across[y][z];
        }
        Pair work[8];int n=0;
        for(auto v=moves;v;v&=v-1){
            int z=first(v);
            int next=g.dist(z,0);
            if(next>=value-1)continue;
            work[n++]={z,next};
        }
        for(int i=0;i<n;++i){
            for(int j=i+1;j<n;++j)if(work[j].d<work[i].d)swap(work[i],work[j]);
            int z=work[i].move;
            auto p=work[i].d?defend<need>(g,z,k,a,value-1):Answer{false,{}};
            if(!p.ok){
                if constexpr(need==protectFalse)
                    p.guard|=(stepMask[x]&sq(z))?across[x][z]:across[x][y]|across[y][z];
                return p;
            }
            if constexpr(need==protectTrue)guard|=p.guard;
        }
        // Removing more edges cannot shorten the ordinary distance.
        if(!a||d>=value-1)return {true,guard};
        Walls choices=g.free;
        if constexpr(need!=protectTrue)if(mask&1){
            auto p=defend<protectTrue>(g,x,k,a-1,value-1);
            if(p.ok){
                removed+=(choices-p.guard).size();
                choices=choices&p.guard;
            }
        }
        while(choices){
            int i=choices.take();
            auto h=g.add(i);++probes;
            if(h.dist(x,0)>=value-1||h.dist(y,1)==255)continue;
            auto p=defend<need>(h,x,k,a-1,value-1);
            if(!p.ok){
                if constexpr(need==protectFalse)p.guard|=viable(h,x,y,i);
                return p;
            }
            if constexpr(need==protectTrue)guard|=p.guard;
        }
        return {true,guard};
    }
    template<Mode need> Answer defend(const Geo&g,int x,int k,int a,int value){
        ++visits;
        Path p;p.set(g,x,0);
        if(p.len>=value)return {true,{}};
        Walls guard;
        if constexpr(need==protectFalse)guard=p.walls;
        if(k<=0||!p.len)return {false,guard};
        if(k==1){
            for(Walls u=g.free&p.walls;u;){
                int i=u.take();auto h=g.add(i);++probes;
                int delay=h.dist(x,0);
                if(delay==255)continue;
                if(delay<value){
                    if constexpr(need==protectFalse){
                        Path q;q.set(h,x,0);guard|=q.walls;
                    }
                    continue;
                }
                if(h.dist(y,1)==255)continue;
                if constexpr(need==protectTrue)return {true,viable(h,x,y,i)};
                return {true,{}};
            }
            return {false,guard};
        }
        Walls choices=g.free;
        if constexpr(need!=protectFalse)if((mask&2)&&k==2){
            auto trial=race<protectFalse>(g,x,k-1,a,value,p.len);
            if(!trial.ok){
                removed+=(choices-trial.guard).size();
                choices=choices&trial.guard;
            }
        }
        // Direct cuts first. Then try preparations away from the path.
        auto onPath=choices&p.walls;
        Pair work[128];int n=0;
        for(Walls v=onPath;v;){
            int i=v.take();++probes;
            auto h=g.add(i);
            int d=h.dist(x,0);
            if(d!=255)work[n++]={i,d};
        }
        for(int j=0;j<n;++j){
            for(int q=j+1;q<n;++q)if(work[q].d>work[j].d)swap(work[j],work[q]);
            int i=work[j].move;auto h=g.add(i);
            if(h.dist(y,1)==255)continue;
            auto r=race<need>(h,x,k-1,a,value,work[j].d);
            if(r.ok){
                if constexpr(need==protectTrue)r.guard|=viable(h,x,y,i);
                return r;
            }
            if constexpr(need==protectFalse)guard|=r.guard;
        }
        for(auto v=choices-onPath;v;){
            int i=v.take();auto h=g.add(i);++probes;
            if(h.dist(y,1)==255)continue;
            auto r=race<need>(h,x,k-1,a,value,p.len);
            if(r.ok){
                if constexpr(need==protectTrue)r.guard|=viable(h,x,y,i);
                return r;
            }
            if constexpr(need==protectFalse)guard|=r.guard;
        }
        return {false,guard};
    }
    vector<pair<int,int>> rank(const Geo&g,int x,int k,int a,bool bestOnly){
        vector<pair<int,int>> rows,answer;
        for(auto u=g.free;u;){
            int i=u.take();Geo h=g.add(i);
            int d=h.dist(x,0);
            if(d!=255&&h.dist(y,1)!=255)rows.push_back({d,i});
        }
        sort(rows.rbegin(),rows.rend());
        int best=0;
        for(auto [d,i]:rows){
            Geo h=g.add(i);int t=max(d-1,bestOnly?best:0);
            if(k==1)t=d;
            else{
                if(t>d-1&&!race<noGuard>(h,x,k-1,a,t,d).ok)continue;
                while(race<noGuard>(h,x,k-1,a,t+1,d).ok)++t;
            }
            if(bestOnly&&t<best)continue;
            if(bestOnly&&t>best)answer.clear();
            best=max(best,t);
            answer.push_back({100*t+d,i});
        }
        return answer;
    }
};
} // namespace game
