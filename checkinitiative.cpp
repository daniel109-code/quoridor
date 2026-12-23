// Verify a strategy from e1 vs e9 when P2 has a bounded number
// of extra wall replies, with or without the right to save replies.
// Independent of the search and of the other proof-file formats.
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <algorithm>
#include <map>
#include <tuple>
#include <string>
using namespace std;
using U=unsigned long;
static_assert(sizeof(U)==8);
using Key=tuple<U,U,int,int,int,int,int>;
using Rule=pair<int,int>;
map<Key,Rule> policy,used;
map<Key,int> success;
[[noreturn]] void reject(const char* msg){fprintf(stderr,"REJECT %s\n",msg);exit(1);}
void require(bool ok,const char* msg){if(!ok)reject(msg);}
bool bank;
U replies=0,wallReplies=0,races=0,ends=0,checked=0,raceSteps=0;
struct List{
    int elem[6],n=0;
    void add(int v){require(n<6,"moves");elem[n++]=v;}
    bool has(int v)const{return find(elem,elem+n,v)!=elem+n;}
};
struct Position{
    // Edge unless -1. Prefer the two straight-ahead moves when available.
    int to[81][4];
    U h=0,v=0;
    Position(){
        for(int p=0;p<81;p++){
            to[p][0]=p<72?p+9:-1;
            to[p][1]=p>=9?p-9:-1;
            to[p][2]=(p%9<8)?p+1:-1;
            to[p][3]=(p%9)?p-1:-1;
        }
    }
    bool path(int p,int side)const{
        bool seen[81]={};
        int q[81],sz=1;
        q[0]=p;seen[p]=true;
        for(int i=0;i<sz;i++){
            int u=q[i];
            if(u/9==(side?0:8))return true;
            for(int t:to[u])if(t>=0&&!seen[t]){seen[t]=true;q[sz++]=t;}
        }
        return false;
    }
    bool put(int i,int x,int y){
        require(0<=i&&i<128,"wall index");
        U mark=U(1)<<(i%64);
        if((h|v)&mark)return false;
        int cell=i%8+9*((i%64)/8);
        if(i<64){
            if(to[cell][0]<0||to[cell+1][0]<0)return false;
            for(int z: {cell,cell+1})to[z][0]=to[z+9][1]=-1;
            h|=mark;
        }else{
            if(to[cell][2]<0||to[cell+9][2]<0)return false;
            for(int z: {cell,cell+9})to[z][2]=to[z+1][3]=-1;
            v|=mark;
        }
        return path(x,0)&&path(y,1);
    }
    List moves(int p,int q,int turn)const{
        List z;
        for(int d:{turn,1-turn,2,3}){
            int t=to[p][d];
            if(t<0)continue;
            if(t!=q)z.add(t);
            else if(to[q][d]>=0)z.add(to[q][d]);
            else for(int k=0;k<4;k++)if((k>>1)!=(d>>1)&&to[q][k]>=0)z.add(to[q][k]);
        }
        require(z.n>0,"empty move set");
        return z;
    }
};
struct Pawns{
    const Position& g;
    struct Limits{uint8_t up=255,down=0;};
    Limits path[81][81];
    explicit Pawns(const Position& b):g(b){}
    bool win(int x,int y,int d){
        if(!d)return false;
        auto& m=path[x][y];
        if(m.up<=d)return true;
        if(m.down>=d)return false;
        ++raceSteps;
        auto a=g.moves(x,y,0);
        for(int j=0;j<a.n;j++){
            int u=a.elem[j];
            if(u>=72){m.up=1;return true;}
            if(d==1)continue;
            auto b=g.moves(y,u,1);
            bool ok=true;
            for(int k=0;k<b.n;k++){
                int v=b.elem[k];
                if(v<9||!win(u,v,d-1)){ok=false;break;}
            }
            if(ok){m.up=d;return true;}
        }
        m.down=d;return false;
    }
};
// The policy never needs more than a further m P1 walls. Thus even a
// full supply of P2 walls is equivalent to min(supply,m+free) if at most
// 'free' may follow a pawn. Every other P2 wall consumes a P1 wall too.
void verify(const Position&g,int x,int y,int m,int b,int free,int d){
    require(x>=0&&x<72&&y>=9&&y<81&&x!=y,"bad pawn pair");
    require(d>0,"out of turns");
    free=min(free,b);b=min(b,free+m);
    Key key{g.h,g.v,x,y,m,b,free};
    auto it=success.find(key);
    if(it!=success.end()&&it->second<=d)return;
    ++checked;
    auto rule=policy.find(key);
    if(rule==policy.end()||rule->second.second==255){
        require(!free,"missing rule with possible P2 wall");
        // By committing to no further walls we ensure that P2 may
        // only move its pawn. Verify a win in the exact pawn game.
        require(Pawns(g).win(x,y,d),"P1 cannot win this pawn race in time");
        ++races;
        success[key]=d;
        return;
    }
    auto [t,act]=rule->second;
    require(t<=d&&t>0,"rule exceeds remaining time");
    require(act>=0&&act<209,"action");
    used[key]={t,act};
    Position h=g;
    bool wall=act<128;
    if(wall){
        require(m>0&&h.put(act,x,y),"illegal P1 wall");
        --m;
    }else{
        require(g.moves(x,y,0).has(act-128),"illegal P1 pawn move");
        x=act-128;
        if(x>=72){++ends;success[key]=1;return;}
    }
    auto moves=h.moves(y,x,1);
    for(int j=0;j<moves.n;j++){
        int next=moves.elem[j];
        require(next>=9,"immediate win for P2");
        ++replies;
        verify(h,x,next,m,b,free+(bank&&wall),t-1);
    }
    if(b&&(wall||free))for(int j=0;j<128;j++){
        Position next=h;
        if(next.put(j,x,y)){
            ++wallReplies;
            verify(next,x,y,m,b-1,free-!wall,t-1);
        }
    }
    success[key]=t;
}
int main(int argc,char**argv){
    int m,r,d;
    char kind[6]{};
    require(scanf("%5s %d %d %d",kind,&m,&r,&d)==4,"header");
    bank=!strcmp(kind,"BANK1");
    require(bank||!strcmp(kind,"INIT1"),"reply version");
    require(m>=0&&m<=10&&r>=0&&r<=10&&d>=1&&d<=120,"bounds");
    U h,v;
    int x,y,a,b,f,t,i;
    for(;;){
        int n=scanf("%lx%lx%d%d%d%d%d%d%d",&h,&v,&x,&y,&a,&b,&f,&t,&i);
        if(n==EOF)break;
        require(n==9,"truncated row");
        require(policy.emplace(Key{h,v,x,y,a,b,f},Rule{t,i}).second,"duplicate key");
    }
    verify(Position{},4,76,m,10,r,d);
    if(bank)printf("ACCEPT_RESTRICTED 9x9 P1 uses at most %d walls. P2 may spend at most %d more walls than P1 has already spent. P1 wins by ply %d.\n",m,r,2*d-1);
    else printf("ACCEPT_RESTRICTED 9x9 P1 uses at most %d walls. P2 has %d wall replies to pawn moves available. P1 wins by ply %d.\n",m,r,2*d-1);
    printf("Rules %zu, P2 pawn replies %lu, P2 wall replies %lu, pawn races %lu, race tests %lu, explicit goals %lu.\n",used.size(),replies,wallReplies,races,raceSteps,ends);
    if(argc>1){
        FILE* file=fopen(argv[1],"w");
        require(file!=nullptr,"file");
        fprintf(file,"%s %d %d %d\n",kind,m,r,d);
        for(auto &[key,rule]:used){
            auto[hh,vv,xx,yy,aa,bb,rr]=key;
            fprintf(file,"%lx %lx %d %d %d %d %d %d %d\n",hh,vv,xx,yy,aa,bb,rr,rule.first,rule.second);
        }
        require(!ferror(file)&&fclose(file)==0,"file");
    }
}
