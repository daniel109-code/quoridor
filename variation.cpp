// Read two *previously verified* QP4/5/6/7/9/10/11 streams in ascending ply order.
// Play the upper strategy against the matching lower strategy. This is a
// demonstration of a critical line. It is not a substitute for verify.cpp.
#include "board.hpp"
#include <deque>
#include <vector>
#include <stdexcept>
using namespace game;
using Id=uint32_t;
using Byte=unsigned char;

static int stepNo;
static int responseMode,leadLimit=100;
static bool playingSecond;
static void check(bool ok,const char* why){
    if(!ok)throw runtime_error(why);
}
struct Position{
    Geo g;
    int x,y,a,b,d;
    bool us;
    void play(int action){
        bool was=us;
        if(action<128){
            check(action>=0&&g.free.has(action),"wall unavailable");
            check(!us||b-a<leadLimit,"target overspent");
            check(--(us?a:b)>=0,"stock exhausted");
            g=g.add(action);
            check(g.dist(x,0)<255&&g.dist(y,1)<255,"blocked path");
        }else{
            int z=action-128;
            check(z<N&&((us?g.moves(x,y):g.moves(y,x))&sq(z)),"illegal pawn move");
            (us?x:y)=z;
        }
        if(responseMode){
            auto& replies=playingSecond?a:b;
            if(was!=playingSecond){
                if(action<128)++replies;
            }else if(responseMode==2)replies&=~1;
        }
        us=!us;d-=was;
    }
    bool done()const{return (sq(x)&G[0])||(sq(y)&G[1]);}
    int freeMove()const{
        int u=us?x:y,v=us?y:x;
        int choice=-1,cost=256;
        for(auto steps=g.moves(u,v);steps;steps&=steps-1){
            auto z=first(steps);
            int k=g.dist(z,!us);
            if(k<cost){choice=128+z;cost=k;}
        }
        check(choice>=128,"no free step");
        return choice;
    }
};
static int reflectMove(int move){
    if(move<0)return move;
    return move>=128?128+mx[move-128]:wallM[move];
}
static Walls reflectBoard(Walls v){
    Walls f;
    while(v)f|=one(wallM[v.take()]);
    return f;
}
struct Record{
    Walls on,off;
    Cells rivals;
    uint32_t base,path;
    int16_t choice;
    Byte x,y,turn,r,c,links;
    int8_t t;
    Byte len;
    bool matches(const Position& s,bool mirror,bool pos)const{
        if(s.us!=bool(turn)||pos!=(t>0)||t>(pos?s.d:1-s.d))return false;
        int sx=mirror?mx[s.x]:s.x,sy=mirror?mx[s.y]:s.y;
        if(pos){
            if(sx!=x||!(rivals&sq(sy))||s.a<r||s.b>c)return false;
        }else if(sy!=y||!(rivals&sq(sx))||s.b<r||s.a>c)return false;
        auto w=mirror?reflectBoard(s.g.placed):s.g.placed;
        return !(on-w)&&!(off&w);
    }
};
static U rd(int bytes){
    U a=0;
    for(int i=0;i<bytes;i++){
        int b=getchar_unlocked();
        check(b>=0,"truncated input");
        a|=U(b)<<(8*i);
    }
    return a;
}
struct Edge{Id id;Byte key;};
struct Tape{
    int w,h,k,target,d,k1,k2,mode=0,lead=100;
    Id root;
    deque<Record> records;
    deque<Edge> edges;
    vector<Byte> paths;
    vector<int> prefix;
    explicit Tape(bool pos){
        int version;
        check(scanf("QP%d %d %d %d %d %d",&version,&w,&h,&k,&target,&d)==6,"missing stream header");
        check((version>=4&&version<=7)||version==9||version==10||version==11,"unsupported format for line extraction");
        k1=k2=k;
        if(version==5||version==7){
            int count;
            check(scanf("%d",&count)==1&&count>0&&count<=255,"invalid prefix length");
            for(int j=0;j<count;j++){
                int a;
                check(scanf("%d",&a)==1&&a>=0&&a<128+w*h&&
                      (a>=128||a%64<(w-1)*(h-1)),"invalid prefix action");
                prefix.push_back(a);
            }
        }
        if(version==11)check(scanf("%d",&lead)==1&&lead>=0&&lead<=k,"lead limit");
        if(version==10){
            check(scanf("%d %d %d",&mode,&k1,&k2)==3&&(mode==1||mode==2),"missing reply limits");
            k2*=mode;
        }
        if(version==9){
            int length;
            check(scanf("%d %d %d",&k1,&k2,&length)==3&&length==0&&min(k1,k2)>=0
                  &&k1!=k2&&max(k1,k2)==k,"expected unequal starting stocks and no prefix");
        }
        check(getchar()=='\n',"header end");
        vector<Id> slot{0};
        records.push_back(Record{});
        while(true){
            auto id=rd(4);
            if(id==0){
                auto r=rd(4);
                check(r>0&&r<slot.size()&&rd(8)==records.size()-1,"trailer mismatch");
                root=slot[r];
                check((records[root].t>0)==pos,"use the lower bound first and the upper bound second");
                return;
            }
            check(id<=slot.size(),"bad slot");
            Record v{};
            v.x=rd(1);v.y=rd(1);v.turn=rd(1);v.t=int8_t(rd(1));
            v.r=rd(1);v.c=rd(1);v.choice=int16_t(rd(2));
            v.on.h=rd(8);v.on.v=rd(8);v.off.h=rd(8);v.off.v=rd(8);
            check(v.x<w*h&&v.y<w*h&&w*h<=81,"non-square index");
            if(version==6||version==7||version==9||version==10||version==11){v.rivals=rd(8);v.rivals|=Cells(rd(3))<<64;}
            v.rivals|=sq(v.t>0?v.y:v.x);
            v.links=rd(1);
            check(edges.size()<UINT32_MAX-256&&paths.size()<UINT32_MAX-256&&records.size()<UINT32_MAX,"tape too large");
            v.base=edges.size();
            for(int j=0;j<v.links;j++){
                Byte key=rd(1);
                auto source=rd(4);
                check(source>0&&source<slot.size()&&source!=id,"bad link");
                edges.push_back({slot[source],key});
            }
            v.len=rd(1);v.path=paths.size();
            for(int j=0;j<v.len;j++)paths.push_back(rd(1));
            if(id==slot.size())slot.push_back(0);
            slot[id]=records.size();records.push_back(v);
        }
    }
};
struct Policy{
    const Tape& tape;
    bool positive,mirror=false;
    Id current;
    // Modes other than the ordinary claim-by-claim walk.
    bool delay=false,color=false;
    int u=-1,v=-1,approach=-1;
    int route=-1,returnTo=-1;
    struct Deferred{
        int stage=0,wall=-1,response=-1;
        Position saved{};
    } pending;
    int shifts=0,flips=0,runs=0,stalls=0;
    Policy(const Tape& t,bool pos):tape(t),positive(pos),current(t.root){}
    int mapMove(int action)const{return mirror?reflectMove(action):action;}
    const Record& node()const{return tape.records[current];}
    int path(int index)const{
        check(index>=0&&index<node().len,"incorrect route index");
        return mapMove(128+tape.paths[node().path+index])-128;
    }
    void normalize(const Position& p){
        while(node().choice==-2){
            check(node().links==1,"missing reflection");
            current=tape.edges[node().base].id;
            mirror=!mirror;flips++;
        }
        check(node().matches(p,mirror,positive),"claim does not cover current position");
    }
    void startDelay(const Position& p){
        check(!positive,"missing positive continuation");
        delay=true;stalls++;
        if(p.d<=1)return;
        int distance=p.g.dist(p.x,0);
        if(distance>=p.d+1)return;
        if(node().choice==-100&&distance==p.d){color=true;return;}
        if(node().choice==-101&&distance==p.d){
            auto clear=[&](int z){
                if(z==p.x)return false;
                if(G[0]&sq(z))return true;
                Cells near=sq(p.x);
                int reach=p.d-p.g.dist(z,0);
                for(int i=0;i<reach;++i)near|=p.g.near(near);
                return !(near&sq(z));
            };
            for(auto ns=p.g.near(sq(p.y));ns;ns&=ns-1){
                int z=first(ns);
                if(!clear(z))continue;
                for(auto ts=p.g.near(sq(z));ts;ts&=ts-1){
                    int a=first(ts);
                    if(clear(a)){u=z;v=a;approach=z;return;}
                }
            }
            check(false,"no protected shuttle found");
        }
        check(distance==p.d&&(G[0]&sq(p.y)),"no delay witness");
        auto choices=p.g.near(sq(p.y))&G[0];
        check(bool(choices),"missing home shuttle");
        u=p.y;v=first(choices);
    }
    int alongRoute(const Position& p){
        int me=p.us?p.x:p.y,rival=p.us?p.y:p.x;
        Cells possible=p.g.moves(me,rival);
        if(returnTo!=-1)return returnTo+128;
        check(path(route)==me,"lost route");
        int z=path(route+1);
        if(z!=rival)return z+128;
        if(route+2==node().len){
            auto win=possible&G[!p.us];check(bool(win),"no final landing");
            return first(win)+128;
        }
        if(possible&sq(path(route+2)))return path(route+2)+128;
        return 2*rival-me+128;
    }
    int choose(const Position& p){
        check(p.us==positive,"policy turn mismatch");
        if(!positive&&p.d<=1)return p.freeMove();
        if(pending.stage){
            check(pending.stage==1,"deferred turn mismatch");
            return pending.response;
        }
        if(!delay&&route<0){
            normalize(p);
            if(node().len){route=0;runs++;}
            else if(node().choice>=0)return mapMove(node().choice);
            else startDelay(p);
        }
        if(route>=0)return alongRoute(p);
        if(color){
            int backup=-1;
            for(auto moves=p.g.near(sq(p.y))&~sq(p.x);moves;moves&=moves-1){
                auto to=first(moves);
                if((sq(to)&G[1])||(p.g.near(sq(to))&~sq(p.y)))return to+128;
                backup=to;
            }
            check(backup>=0,"missing ordinary defense");
            return backup+128;
        }
        if(approach>=0)return 128+approach;
        if(u>=0)return 128+(p.y==u?v:u);
        return p.freeMove();
    }
    void consume(const Position& p,int act,int force=-1){
        if(!positive&&(p.d<=1||(p.d==2&&p.us)))return;
        bool chosen=p.us==positive;
        Position q=p;q.play(act);
        if(q.done())return;
        if(pending.stage==1){
            check(chosen&&act==pending.response,"wrong common response");
            pending.stage=2;return;
        }
        if(pending.stage==2){
            check(!chosen&&act>=128,"no pawn step after last wall");
            auto saved=pending;pending={};
            auto virtualState=saved.saved;
            consume(virtualState,act,saved.response);virtualState.play(act);
            consume(virtualState,saved.response);virtualState.play(saved.response);
            consume(virtualState,saved.wall);virtualState.play(saved.wall);
            check(virtualState.x==q.x&&virtualState.y==q.y&&virtualState.g.placed==q.g.placed&&
                virtualState.a==q.a&&virtualState.b==q.b&&virtualState.us==q.us&&virtualState.d==q.d,"bad move interchange");
            return;
        }
        if(!delay&&route<0){
            normalize(p);
            if(node().len){route=0;runs++;}
            if(!positive&&route<0&&node().links==0&&node().choice<0)startDelay(p);
        }
        if(delay){
            if(p.us){
                if(color&&(act<128||q.g.dist(q.x,0)>q.d))color=false;
                if(act<128||q.x==u||q.x==v)approach=u=v=-1;
                else if(!(stepMask[p.x]&sq(q.x))){approach=-1;u=p.y;v=p.x;}
            }else approach=-1;
            return;
        }
        if(route>=0){
            if(!chosen){check(act>=128,"wall against a fixed route");return;}
            check(alongRoute(p)==act,"wrong route action");
            if(returnTo!=-1){returnTo=-1;++route;}
            else if(path(route+1)==act-128)++route;
            else if(route+2<node().len&&path(route+2)==act-128)route+=2;
            else returnTo=path(route+1);
            return;
        }
        const auto& r=node();
        int a=mapMove(act);
        if(chosen)check(r.choice==a,"wrong chosen action");
        // When the shifted wall did not cut the common move, interpret
        // i,m,n via n,m,i after the next opposing pawn move is observed.
        if(!chosen&&r.choice<=-3&&r.choice>-128&&a<128){
            int z=-3-r.choice;
            check(z<N,"bad deferred action");
            int t=p.us?r.y:r.x;
            if(!across[t][z].has(a)){
                ++shifts;pending={1,act,mapMove(128+z),p};
                return;
            }
        }
        // Any verified linked claim applying to this actual successor
        // suffices. Prefer the link explicitly labeled with this move.
        for(int pass=0;pass<2;pass++)for(int i=0;i<r.links;i++){
            const Edge& e=tape.edges[r.base+i];
            if((e.key==a)!=(pass==0))continue;
            if(!tape.records[e.id].matches(q,mirror,positive))continue;
            if(force>=0){
                Id j=e.id;
                bool reversed=mirror;
                while(tape.records[j].choice==-2){
                    reversed=!reversed;j=tape.edges[tape.records[j].base].id;
                }
                check(j>0,"invalid common response");
                if(tape.records[j].choice!=(reversed?reflectMove(force):force))continue;
            }
            current=e.id;
            return;
        }
        if(!chosen&&r.choice<=-128&&a<128){
            int wall=-128-r.choice;
            check(wall<128,"bad common wall");
            ++shifts;pending={1,act,mapMove(wall),p};
            return;
        }
        startDelay(q);
    }
};
int main(){
    try{
        Tape neg(false),pos(true);
        check(pos.w==neg.w&&pos.h==neg.h&&pos.k1==neg.k1&&pos.k2==neg.k2
              &&pos.target==neg.target&&pos.d==neg.d+1,"bounds do not meet");
        check(pos.prefix==neg.prefix,"different prefixes");
        initialize(pos.w,pos.h);
        check(pos.mode==neg.mode,"mismatched reply limits");
        check(neg.lead>=pos.lead,"lower bound assumes tighter lead");
        leadLimit=pos.lead;
        responseMode=pos.mode;
        bool p2=pos.target==2;
        playingSecond=p2;
        Position p{Geo{},W/2,N-W+W/2,p2?pos.k2:pos.k1,p2?pos.k1:pos.k2,pos.d,!p2};
        Policy low(neg,false),high(pos,true);
        int count=int(pos.prefix.size());
        p.d+=(count+!p2)/2;
        const int plies=2*p.d-!p2;
        if(responseMode)printf("%dx%d replies=%d P1-walls=%d allowance=%d P%d in %d plies\n",
                  W,H,pos.mode,pos.k1,pos.k2/pos.mode,pos.target,plies);
        else if(pos.lead<100)printf("%dx%d stock=%d lead=%d P%d in %d plies\n",
                       W,H,pos.k,pos.lead,pos.target,plies);
        else if(pos.k1==pos.k2)printf("%dx%d stock=%d P%d in %d plies\n",W,H,pos.k,pos.target,plies);
        else printf("%dx%d stocks=%d,%d P%d in %d plies\n",W,H,pos.k1,pos.k2,pos.target,plies);
        for(stepNo=1;stepNo<=plies;stepNo++){
            bool traced=stepNo<=count;
            int action=traced?pos.prefix[stepNo-1]:(p.us?high:low).choose(p);
            if(stepNo%2==1)printf("%2d. ",stepNo/2+1);
            printf("%-4s%c",label(action,p2).c_str(),(stepNo%2==0||stepNo==plies)?'\n':' ');
            if(!traced){
                high.consume(p,action);
                low.consume(p,action);
            }
            p.play(action);
            check(p.done()==(stepNo==plies),"finished at unexpected ply");
        }
        check((G[0]&sq(p.x))&&p.d==0,"wrong winner");
        if(count)fprintf(stderr,"Conditional on the first %d plies. ",count);
        fprintf(stderr,"Both strategies meet at ply %d. Reflections %d, shifts %d, routes %d, distance arguments %d.\n",
            plies,low.flips+high.flips,low.shifts+high.shifts,low.runs+high.runs,low.stalls);
    }catch(const exception& e){
        fprintf(stderr,"Line failed at ply %d, %s.\n",stepNo,e.what());return 2;
    }
}
