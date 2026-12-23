// Depth-bounded AND/OR proof search with wall support sets.
// A (x) races toward the top, B (y) toward the bottom.
// The requested winner is always A. To target P2, exchange the players vertically.
#include "board.hpp"
#include <chrono>
#include <vector>
#include <memory>
#include <stdexcept>
using namespace game;
using Clock=chrono::steady_clock;
struct Answer {
    Walls need{};
    int n=0; // 0 = cannot force; otherwise actual upper bound on A moves
    int move=-1;
    explicit operator bool()const{return n!=0;}
};
struct Entry{
    Walls key,need,resist;
    uint32_t state;
    uint32_t cost;
    uint8_t lower,upper,choice,refute;
};
struct Options{
    int bits=22;
    bool sub=false,order=false,log=false,dual=true,pass=true,fast=true,lower=true,tt=true,verbose=false;
    U limit=0;
};
struct GameOver{};
struct Search{
    Options opt;
    unique_ptr<Entry[]> table;
    U nodes=0,hits=0,skip=0,races=0,failedpass=0,donepass=0,walls=0;
    U subsets=0;
    struct Stats{
        U calls=0,trueCount=0,falseCount=0,skip=0,count=0,spent=0,support=0;
    } stats[2][16][16];
    void report(){
        if(!opt.log)return;
        for(int t=0;t<2;t++)for(int x=0;x<16;x++)for(int y=0;y<16;y++){
            auto&r=stats[t][x][y];if(!r.calls)continue;
            fprintf(stderr,"%d %2d %2d calls %lu positive %lu negative %lu skip %lu count %lu support %.1f cost %.1f\n",
                t,x,y,r.calls,r.trueCount,r.falseCount,r.skip,r.count,double(r.support)/max(1UL,r.trueCount+r.falseCount),double(r.spent)/max(1UL,r.trueCount+r.falseCount));
        }
    }
    Clock::time_point start=Clock::now();
    explicit Search(Options op):opt(op){
        if(op.tt)table.reset(new Entry[bit(op.bits)]{});
    }
    double elapsed()const{return chrono::duration<double>(Clock::now()-start).count();}
    // Prove a pawn race even if more walls are present outside this fixed route.
    // Backward sets of bad defender squares. The defender can even choose any
    // sidestep when jumping. Every possible extra-wall jump is therefore covered.
    bool route(const Geo&g,const Path&p,int y,int side){
        Cells after=G[1-side],after2=G[1-side];
        for(int i=p.len-1;i>=0;--i){
            int x=p.cells[i],u=p.cells[i+1];
            Cells bad=after&~sq(u);
            if(i+2>p.len||(after2&sq(u)))bad|=sq(u);
            else{
                int v=p.cells[i+2];
                int straight=2*u-x;
                if(v!=straight&&unsigned(straight)<unsigned(N)&&(g.near(sq(u))&sq(straight)))bad|=sq(u);
            }
            if(!i)return !(bad&sq(y));
            after2=after;
            auto near=g.near(sq(x));
            after=G[1-side]|g.near(bad&~sq(x))|((near&bad)?near:0);
        }
        return false;
    }
    static U hash(Walls a,uint32_t state){
        U q=(a.h*0x9e3779b97f4a7c15ull)^(a.v*0xbf58476d1ce4e5b9ull)^((U)state*0x94d049bb133111ebull);
        return (q^(q>>27))*0x2545f4914f6cdd1dull;
    }
    template<bool us>
    Answer go(const Geo&g,int x,int y,int a,int b,int d,int ply=0,int last=-1){
        if(opt.limit&&nodes>=opt.limit)throw GameOver{};
        auto startNode=++nodes;
        if((nodes&((1ULL<<28)-1))==0)fprintf(stderr,"nodes %lu hits %lu subset %lu time %.2fs\n",nodes,hits,subsets,elapsed());
        auto& st=stats[us][a][b];
        if(opt.log)st.calls++;
        if(!d)return {};
        int s=us?x:y,t=us?y:x;
        Cells moves=g.moves(s,t);
        if(moves&G[!us]){
            int z=first(moves&G[!us]);
            return {moveNeed(s,t,z)&g.free,int(us),128+z};
        }
        Walls behind{};
        if(g.near(sq(s))&sq(t)){
            int z=2*t-s;
            if(unsigned(z)<unsigned(N)&&(g.near(sq(t))&sq(z)))behind=across[t][z]&g.free;
        }
        if(us&&d==1)return {behind,0,-1};
        uint32_t state=1+x+(y<<7)+(a<<14)+(b<<19)+(us<<24);
        Entry* tt=nullptr;
        int hint=-1;
        if(opt.tt){
            tt=&table[hash(g.placed,state)>>(64-opt.bits)];
            if(tt->state==state&&tt->key==g.placed){
                if(tt->upper<=d){hits++;return {tt->need,tt->upper,tt->choice};}
                if(tt->lower>=d){hits++;return {tt->resist,0,tt->refute};}
                hint=us?tt->choice:tt->refute;
                if(hint==255)hint=-1;
            }
        }
        if(opt.sub&&opt.tt&&last>=0){
            auto prev=g.placed-one(last);
            auto& base=table[hash(prev,state)>>(64-opt.bits)];
            if(base.state==state&&base.key==prev){
                if(base.upper<=d&&!base.need.has(last)){subsets++;return {base.need&g.free,base.upper,base.choice};}
                if(base.lower>=d&&!base.resist.has(last)){subsets++;return {base.resist&g.free,0,base.refute};}
                if(hint<0){
                    hint=us?base.choice:base.refute;
                    if(hint==255)hint=-1;
                }
            }
        }
        auto finish=[&](Answer res){
            auto cost=nodes-startNode;
            if(opt.log){
                if(res)st.trueCount++;else st.falseCount++;
                st.spent+=cost;st.support+=res.need.size();
            }
            if(tt){
                if(tt->state!=state||tt->key!=g.placed){
                    if(cost<tt->cost/4){tt->cost-=tt->cost/16+1;return res;}
                    *tt={g.placed,{},{},state,0,0,255,255,255};
                }
                tt->cost=max(tt->cost,(uint32_t)min<U>(cost+1,UINT32_MAX));
                if(res){
                    if(tt->lower>=res.n)abort();
                    if(res.n<tt->upper){tt->upper=res.n;tt->need=res.need;tt->choice=res.move<0?255:res.move;}
                }else{
                    if(tt->upper<=d)abort();
                    if(d>tt->lower){tt->lower=d;tt->resist=res.need;}
                    if(res.move>=0)tt->refute=res.move;
                }
            }
            return res;
        };
        Path p;
        p.set(g,s,!us);
        if(p.len==255)abort();
        if(us&&opt.lower&&p.len>d+1)return finish({});
        if(opt.fast&&(us?(!b&&p.len<=d):!a)&&route(g,p,t,!us)){
            int z=p.cells[1]==t?p.cells[2]:p.cells[1];
            races++;return finish({p.walls&g.free,us?p.len:0,z+128});
        }
        Answer total{behind,0,-1};
        auto pawn=[&](int z){
            auto ans=go<!us>(g,us?z:x,us?y:z,a,b,d-us,ply+1,last);
            if(bool(ans)==us){
                ans.need|=moveNeed(s,t,z)&g.free;
                ans.n+=us;
            }
            if(bool(ans)!=us){total.need|=ans.need;total.n=max(total.n,ans.n);}
            ans.move=128+z;
            return ans;
        };
        auto wall=[&](int i){
            auto h=g.add(i);
            ++walls;
            if(h.dist(x,0)==255||h.dist(y,1)==255)return Answer{{},us?0:1,-1};
            auto ans=go<!us>(h,x,y,a-us,b-!us,d-us,ply+1,i);
            if(bool(ans)==us){
                Path u,v;
                u.set(h,x,0);v.set(h,y,1);
                ans.need|=(u.walls|v.walls|conflict[i])&g.free;
                ans.n+=us;
            }
            if(bool(ans)!=us){total.need|=ans.need;total.n=max(total.n,ans.n);}
            ans.move=i;
            return ans;
        };
        Walls choices=(us?a&&(!opt.lower||d>=p.len):b)?g.free:Walls{};
        if(hint>=128&&(moves&sq(hint-128))){
            moves^=sq(hint-128);
            auto ans=pawn(hint-128);if(bool(ans)==us)return finish(ans);
        }else if(hint>=0&&hint<128&&choices.has(hint)){
            choices=choices-one(hint);
            auto ans=wall(hint);if(bool(ans)==us)return finish(ans);
        }
        int best=p.cells[1];
        if(!(moves&sq(best))&&moves){
            int z=256;
            for(auto v=moves;v;v&=v-1){
                int j=first(v),f=g.dist(j,!us);
                if(f<z){z=f;best=j;}
            }
        }
        if(moves&sq(best)){
            moves^=sq(best);
            auto ans=pawn(best);if(bool(ans)==us)return finish(ans);
        }
        if(opt.log)st.count+=choices.size();
        if(choices&&opt.pass&&(!us||opt.dual)){
            // A proof after B spends a turn and one wall for no effect
            // also works after any legal wall disjoint from its support.
            auto ans=go<!us>(g,x,y,a-us,b-!us,d-us,ply+1,last);
            if(bool(ans)!=us){
                donepass++;
                skip+=(choices-ans.need).size();
                if(opt.log)st.skip+=(choices-ans.need).size();
                choices=choices&ans.need;
                total.need|=ans.need;total.n=max(total.n,ans.n);
            }else failedpass++;
        }
        if(choices){
            Path target;target.set(g,t,us);
            auto hot=choices&target.walls;
            choices=choices-hot;
            if(opt.order&&hot){
                int pick=-1,score=-999;
                for(auto v=hot;v;){
                    int i=v.take();
                    auto h=g.add(i);
                    int them=h.dist(t,us);
                    if(them==255)continue;
                    int own=p.walls.has(i)?h.dist(s,!us):p.len;
                    int value=them-own;
                    if(value>score){pick=i;score=value;}
                }
                if(pick>=0){
                    hot=hot-one(pick);
                    auto ans=wall(pick);if(bool(ans)==us)return finish(ans);
                }
            }
            while(hot){
                int i=hot.take();
                auto ans=wall(i);if(bool(ans)==us)return finish(ans);
            }
        }
        while(moves){
            int z=first(moves);moves&=moves-1;
            if(us&&opt.lower&&p.len>=d&&g.dist(z,0)>d)continue;
            auto ans=pawn(z);if(bool(ans)==us)return finish(ans);
        }
        while(choices){
            int i=choices.take();
            auto ans=wall(i);if(bool(ans)==us)return finish(ans);
        }
        if(!us&&!total)abort();
        return finish(total);
    }
    static Walls moveNeed(int x,int y,int z){
        if(stepMask[x]&sq(z))return across[x][z];
        return across[x][y]|across[y][z];
    }
};
#ifndef AUDIT
int main(int argc,char**argv){
    if(argc<7){
        fprintf(stderr,"usage: seek W H K target(1|2) firstDepth lastDepth [--bits n] [--limit N] [--line moves...]\nDepth is in target turns.\n");return 2;
    }
    initialize(atoi(argv[1]),atoi(argv[2]));
    int k=atoi(argv[3]),lo=atoi(argv[5]),hi=atoi(argv[6]);
    bool p2=atoi(argv[4])==2;
    int a=k,b=k,x=W/2,y=N-W+W/2;
    if(lo<1||hi>120||k<0||k>15)abort();
    bool us=!p2;
    Options opt;Geo g;
    for(int i=7;i<argc;i++){
        string tok=argv[i];
        if(tok=="--bits")opt.bits=atoi(argv[++i]);
        else if(tok=="--limit")opt.limit=strtoull(argv[++i],0,10);
        else if(tok=="--sub")opt.sub=true;
        else if(tok=="--order")opt.order=true;
        else if(tok=="--log")opt.log=true;
        else if(tok=="--no-dual")opt.dual=false;
        else if(tok=="--no-pass")opt.pass=false;
        else if(tok=="--no-fast")opt.fast=false;
        else if(tok=="--no-lower")opt.lower=false;
        else if(tok=="--no-tt")opt.tt=false;
        else if(tok=="--line"){
            for(++i;i<argc;i++){
                int m=parseMove(argv[i],p2);
                if(m>=128){
                    if(!(g.moves(us?x:y,us?y:x)&sq(m-128)))abort();
                    (us?x:y)=m-128;
                }else{
                    if(!g.free.has(m)||--(us?a:b)<0)abort();
                    g=g.add(m);
                }
                if(g.dist(x,0)==255||g.dist(y,1)==255||(sq(x)&G[0])||(sq(y)&G[1]))abort();
                us=!us;
            }
        }else abort();
    }
    if(opt.bits<1||opt.bits>28)abort();
    Search sol(opt);
    printf("width=%d height=%d walls=%d target=P%d\n",W,H,k,p2+1);
    try{
        for(int d=lo;d<=hi;d++){
            auto r=us?sol.go<true>(g,x,y,a,b,d):sol.go<false>(g,x,y,a,b,d);
            printf("plies=%d %s move=%s nodes=%lu hits=%lu race=%lu walls=%lu skipped=%lu pass=%lu/%lu time=%.3f\n",
               2*d-us,r?"PROVEN":"refuted",label(r.move,p2).c_str(),sol.nodes,sol.hits,sol.races,sol.walls,sol.skip,sol.donepass,sol.donepass+sol.failedpass,sol.elapsed());
            fflush(stdout);
            if(r){sol.report();return 0;}
        }
        sol.report();
    }catch(GameOver&){
        sol.report();printf("UNKNOWN node_limit=%lu time=%.3f\n",opt.limit,sol.elapsed());return 3;
    }
}

#endif
