// Validate a Quoridor policy from the initial position. Only policy decisions
// are in the file. The other player's moves and all references are implicit.
// This program does not use either solver or a saved table.
#include <algorithm>
#include <bit>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <stdexcept>
#include <string>
#include <deque>
#include <vector>
namespace checkplan {
using Bits=uint64_t;
constexpr Bits bit(int i){return Bits{1}<<i;}
static void require(bool test,const char*reason){
    if(!test)throw std::runtime_error(reason);
}
static int readByte(){
    int v=std::getchar();
    require(v!=EOF,"truncated policy");
    return v;
}
struct Position{
    Bits walls;
    int a,b,spent;
    bool operator==(const Position &v)const{
        return walls==v.walls&&a==v.a&&b==v.b&&spent==v.spent;
    }
};
struct Hash{
    size_t operator()(const Position&p)const{
        auto x=p.walls*0x9e3779b97f4a7c15ull+(p.spent*16384+p.a*128+p.b);
        x=(x^(x>>30))*0xbf58476d1ce4e5b9ull;
        return size_t(x^(x>>27));
    }
};
// Assign a serial to each decision in order of its first request.
// Up to 48 wall bits and three 5-bit fields suffice on boards
// allowed by the header. Check full equality after every hash.
struct Pending {
    std::deque<Bits> states;
    std::deque<int8_t> ranks;
    std::vector<uint32_t> index;
    static Bits encode(Position p){
        require(p.walls<bit(48)&&unsigned(p.a)<32&&unsigned(p.b)<32&&unsigned(p.spent)<32,
                "position encoding");
        return ((p.walls*32+p.a)*32+p.b)*32+p.spent;
    }
    Position at(size_t i)const{
        auto p=states[i];
        return {p>>15,int((p>>10)&31),int((p>>5)&31),int(p&31)};
    }
    size_t slot(Position p,Bits code)const{
        size_t mask=index.size()-1;
        auto at=Hash{}(p)&mask;
        while(index[at]&&states[index[at]-1]!=code)at=(at+1)&mask;
        return at;
    }
    int8_t& record(Position p){
        if((states.size()+1)*3>=index.size()*2){
            index.assign(std::max<size_t>(128,2*index.size()),0);
            for(size_t i=0;i<states.size();i++)
                index[slot(at(i),states[i])]=i+1;
        }
        auto code=encode(p);
        auto& id=index[slot(p,code)];
        if(!id){
            require(states.size()<UINT32_MAX,"too many records in a layer");
            states.push_back(code);ranks.push_back(0);
            id=states.size();
        }
        return ranks[id-1];
    }
};
struct Lanes{
    Bits up,right;
};
struct Checker{
    int w,h,n,m,k,k2,target,sign,bound,side;
    bool stocks=false;
    Bits seam[48]{},reverse[48]{},finish[3]{};
    Lanes empty{};
    std::vector<Pending> layer;
    long long count=0,pawns=0,walls=0,closes=0,shortcuts=0;
    FILE*dump=nullptr;
    int peak=0,lead=0;
    void header(){
        char line[128];int used=0;
        require(std::fgets(line,sizeof line,stdin),"header required");
        if(!std::strncmp(line,"QPC2 ",5)){
            stocks=true;
            require(std::sscanf(line,"QPC2 %d %d %d %d %d %d %d%n",&w,&h,&k,&k2,&target,&sign,&bound,&used)==7&&
                    !std::strcmp(line+used,"\n"),"bad header");
        }else{
            require(std::sscanf(line,"QPC1 %d %d %d %d %d %d%n",&w,&h,&k,&target,&sign,&bound,&used)==6&&
                    !std::strcmp(line+used,"\n"),"bad header");
            k2=k;
        }
        require(w>=2&&w<=32&&h>=3&&h<=32&&w*h<=32&&(w-1)*(h-1)<=24,"dimensions");
        require(k>=0&&k<=30&&k2>=0&&k2<=30&&(target==1||target==2)&&(sign==1||sign==-1),"player or stock");
        require(bound>=int(sign>0)&&bound<127,"invalid time limit");
        side=sign==1?target:3-target;
        m=(w-1)*(h-1);n=w*h;
        layer.resize(std::min(m,k+k2)+1);
        for(int p=0;p<n;p++){
            if(p+w<n)empty.up|=bit(p);else finish[1]|=bit(p);
            if(p<w)finish[2]|=bit(p);
            if(p%w+1<w)empty.right|=bit(p);
        }
        for(int r=0;r<h-1;r++)for(int x=0;x<w-1;x++){
            int i=r*(w-1)+x,mirror=r*(w-1)+w-2-x,z=r*w+x;
            seam[i]=bit(z)|bit(z+1);seam[i+m]=bit(z)|bit(z+w);
            reverse[i]=bit(mirror);reverse[i+m]=bit(mirror+m);
        }
    }
    Position canonical(Position p)const{
        Bits r=0;
        for(Bits t=p.walls;t;t&=t-1)r|=reverse[std::countr_zero(t)];
        auto lr=[&](int x){return x+w-1-2*(x%w);};
        if(r<p.walls||(r==p.walls&&(lr(p.a)<p.a||(lr(p.a)==p.a&&lr(p.b)<p.b))))
            return {r,lr(p.a),lr(p.b),p.spent};
        return p;
    }
    Lanes open(Bits placed)const{
        auto g=empty;
        while(placed){
            int i=std::countr_zero(placed);
            (i<m?g.up:g.right)&=~seam[i];
            placed&=placed-1;
        }
        return g;
    }
    Bits expand(Lanes g,Bits p)const{
        return ((p&g.up)<<w)|((p>>w)&g.up)|((p&g.right)<<1)|((p>>1)&g.right);
    }
    int distance(Lanes g,int v,int to)const{
        Bits seen=0,front=bit(v);
        for(int steps=0;front;steps++){
            if(front&finish[to])return steps;
            seen|=front;front=expand(g,front)&~seen;
        }
        return -1;
    }
    bool done(const Position&p,int player)const{
        return finish[player]&bit(player==1?p.a:p.b);
    }
    template<class F>
    void enumerate(Position p,int player,int find,F next){
        int a=player==1?p.a:p.b,b=player==2?p.a:p.b;
        Lanes g=open(p.walls);
        Bits moves=expand(g,bit(a));
        if(moves&bit(b)){
            moves&=~bit(b);
            Bits through=expand(g,bit(b))&~bit(a);
            int straight=b+(b/w-a/w)*w+(b%w-a%w);
            if(straight>=0&&straight<n&&(through&bit(straight)))moves|=bit(straight);
            else moves|=through;
        }
        require(moves,"no legal pawn move");
        if(find<0||find>=64)for(;moves;moves&=moves-1){
            auto z=std::countr_zero(moves);
            if(find>=0&&find!=64+z)continue;
            Position q=p;
            (player==1?q.a:q.b)=z;
            next(q,64+z);
            if(find>=0)return;
        }
        int spent=player==1?p.spent:std::popcount(p.walls)-p.spent;
        if(spent<(player==1?k:k2))for(int i=0;i<2*m;i++){
            if(find>=0&&find!=i)continue;
            if(p.walls&bit(i<m?i+m:i-m))continue;
            auto cut=g;
            Bits& edges=i<m?cut.up:cut.right;
            if((edges&seam[i])!=seam[i])continue;
            edges&=~seam[i];
            if(distance(cut,p.a,1)<0||distance(cut,p.b,2)<0)continue;
            Position q=p;
            q.walls|=bit(i);
            q.spent+=int(player==1);
            next(q,i);
            if(find>=0)return;
        }
        require(find<0,"illegal policy action");
    }
    // A positive requirement is pending. A negative value is the negation
    // of an already checked rank, not a game evaluation.
    void requireDecision(Position p,int d){
        if(!d&&sign<0)return;
        require(d>0,"win requires a further turn");
        auto &q=layer.at(std::popcount(p.walls));
        p=canonical(p);
        require(d<127,"request out of range");
        auto& mark=q.record(p);
        if(!mark)mark=d;
        else if(mark<0)require(sign*(-mark-d)<=0,"inconsistent earlier rank");
        else if(sign*(mark-d)>0)mark=d;
    }
    void allReplies(Position p,int d){
        if(!d&&sign<0)return;
        require(d>0,"time exhausted after decision");
        enumerate(p,3-side,-1,[&](Position q,int act){
            if(act<64)++walls;else ++pawns;
            require(!done(q,3-side),"opponent wins immediately");
            requireDecision(q,d-int(sign<0));
        });
    }
    void run(){
        header();
        Position start{0,w/2,n-w+w/2,0};
        if(side==1)requireDecision(start,bound);else allReplies(start,bound);
        for(auto& q:layer){
            for(size_t i=0;i<q.states.size();i++){
                auto p=q.at(i);
                auto& demand=q.ranks[i];
                int t=readByte(),action=readByte();
                ++count;
                require(demand>0&&t>=1&&t<127&&sign*(t-demand)<=0,"invalid policy rank");
                demand=-t;
                if(dump)std::fprintf(dump,"%llx %d %d %d %d %d\n",
                        (unsigned long long)p.walls,p.a,p.b,p.spent,t,action);
                if(action==255){
                    // The defender can prevent more than one net jump saving.
                    int dist=distance(open(p.walls),target==1?p.a:p.b,target);
                    require(sign==-1&&dist>t+1,"invalid distance shortcut");
                    ++shortcuts;continue;
                }
                enumerate(p,side,action,[&](Position child,int){
                    int placed=std::popcount(child.walls);
                    int own=side==1?child.spent:placed-child.spent;
                    peak=std::max(peak,own);lead=std::max(lead,2*own-placed);
                    if(done(child,side))++closes;
                    else allReplies(child,t-int(sign>0));
                });
            }
            q=Pending{};
        }
        require(std::getchar()==EOF&&!std::ferror(stdin),"trailing records or input error");
        if(stocks)std::printf("ACCEPT_POLICY %dx%d stocks=%d,%d",w,h,k,k2);
        else std::printf("ACCEPT_POLICY %dx%d stock=%d",w,h,k);
        std::printf(" target=P%d turns=%d %s records=%lld pawn_replies=%lld wall_replies=%lld finishes=%lld distances=%lld max_walls=%d max_lead=%d\n",
                target,bound,sign==1?"WIN":"NO_WIN_WITHIN_BOUND",count,pawns,walls,closes,shortcuts,peak,lead);
    }
};
}
int main(int argc,char **argv){
    checkplan::Checker c;
    try{
        if(argc==3&&!std::strcmp(argv[1],"--dump")){
            c.dump=std::fopen(argv[2],"wx");checkplan::require(c.dump,"cannot create dump file");
        }else checkplan::require(argc==1,"usage: checkplan [--dump newfile] < strategy.qpc");
        c.run();
        if(c.dump&&std::fclose(c.dump))return 2;
    }catch(const std::exception&e){
        std::fprintf(stderr,"REJECT policy at record %lld: %s\n",c.count,e.what());return 2;
    }
}
