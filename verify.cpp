// Standalone verifier for QP1 to QP13. No search code, solver tables or dependencies.
// Reads text or binary records in postorder. Storage slots start at 1.
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <algorithm>
#include <cstring>
#include <array>
using namespace std;
using Set=__uint128_t;
using U=unsigned long;
static_assert(sizeof(U)==8);
struct Claim{
    int x,y,turn,t,r,c,selected=-1,hidden=0;
    Set on,off,rivals=0;
};
int version,w,h,k,n,m;
int maxLead=100;
int responseMode=0,allowance=0,firstSupply=0,requested=0;
static int responses(int credits,int turn,int wall){
    if(turn)return credits+wall;
    if(responseMode==1)return credits-wall;
    // One credit after a wall and two per uncommitted response.
    // The single credit expires on a pawn reply as well.
    return (credits-wall)&~1;
}
int supplied[2];
U id;
[[noreturn]] void reject(const char* why){
    fprintf(stderr,"REJECT claim %lu: %s\n",id,why);exit(1);
}
void require(bool ok,const char* why){if(!ok)reject(why);}
Set bit(int i){return Set(1)<<i;}
Set blocked[81][81],conflicts[128],valid;
int nb[81][4];
int pairX[128][2],pairY[128][2];
// Blocked edge masks indexed by byte of the barrier set. These are
// constructed from the verifier's edge pairs, independent of the search.
Set closed[16][256],openFile=0,openRank=0,finishRow[2];
void construct(){
    for(int p=0;p<n;p++){
        int i=p%w,j=p/w;
        nb[p][0]=i?p-1:-1;nb[p][1]=j?p-w:-1;
        nb[p][2]=i+1<w?p+1:-1;nb[p][3]=j+1<h?p+w:-1;
    }
    for(int s=0;s<m;s++)for(int o=0;o<2;o++){
        int i=s+64*o;
        valid|=bit(i);
        for(int z=0;z<2;z++){
            int u=s/(w-1)*w+s%(w-1)+z*(o?w:1),v=u+(o?1:w);
            pairX[i][z]=u;pairY[i][z]=v;
            blocked[u][v]|=bit(i);blocked[v][u]|=bit(i);
        }
    }
    for(int p=0;p<n;p++){
        if(nb[p][2]!=-1)openFile|=bit(p);
        if(nb[p][3]!=-1)openRank|=bit(p);
    }
    finishRow[0]=bit(w)-1;
    finishRow[1]=finishRow[0]<<(n-w);
    for(int j=0;j<16;j++)for(int b=1;b<256;b++){
        int id=j*8+__builtin_ctz(b);
        closed[j][b]=closed[j][b&(b-1)];
        if(valid&bit(id))closed[j][b]|=bit(pairX[id][0])|bit(pairX[id][1]);
    }
    for(int i=0;i<128;i++)if(valid&bit(i)){
        conflicts[i]=bit(i^64);
        for(int z=0;z<2;z++)conflicts[i]|=blocked[pairX[i][z]][pairY[i][z]];
    }
}
bool goal(int p,int us){return us?p>=n-w:p<w;}
bool open(int i,int j,Set barriers){return j!=-1&&!(barriers&blocked[i][j]);}
bool impossible(int i,int j,Set always){return !open(i,j,always);}
// For the mover's selected action require both edges definitely clear. For
// universal quantification over moves use every edge that might be clear.
template<bool must,class Visitor>
void moves(int p,int q,const Claim& v,Visitor visit){
    Set barriers=must?~v.off:v.on;
    for(int d=0;d<4;d++){
        int u=nb[p][d];if(!open(p,u,barriers))continue;
        if(u!=q){visit(u);continue;}
        int f=nb[q][d];
        if(open(q,f,barriers))visit(f);
        if(impossible(q,f,must?v.on:~v.off)){
            for(int j:{1,3}){
                int s=nb[q][(d+j)%4];
                if(open(q,s,barriers))visit(s);
            }
        }
    }
}
bool certain(int p,int q,int z,const Claim& v){
    bool yes=false;
    moves<true>(p,q,v,[&](int t){yes|=t==z;});return yes;
}
// Breadth-first distance, or connectivity to a specified vertex.
[[maybe_unused]] static int queueDistance(int p,bool us,Set barriers,int target=-1){
    int q[81],d[81];
    unsigned count=1;q[0]=p;d[p]=0;
    Set seen=bit(p);
    for(unsigned a=0;a<count;a++){
        int i=q[a];if(target<0?goal(i,us):target==i)return d[i];
        for(int j:nb[i])if(j>=0&&!(seen&bit(j))&&!(barriers&blocked[i][j])){
            d[j]=d[i]+1;q[count++]=j;seen|=bit(j);
        }
    }
    return 1000;
}
[[maybe_unused]] static int parallelDistance(int p,bool us,Set barriers,int target=-1){
    Set rank=openRank,file=openFile;
    U h=U(barriers),v=U(barriers>>64);
    for(int i=0;i<8;i++){
        rank&=~closed[i][h&255];h>>=8;
        file&=~closed[i+8][v&255];v>>=8;
    }
    Set reached=bit(p),dest=target<0?finishRow[us]:bit(target);
    int d=0;
    while(!(dest&reached)){
        Set next=reached|((reached>>1)&file)|((reached&file)<<1)|
            ((reached>>w)&rank)|((reached&rank)<<w);
        if(next==reached)return 1000;
        reached=next;++d;
    }
    return d;
}
int dist(int p,bool us,Set barriers,int target=-1){
#ifdef SLOW_CHECK
    return queueDistance(p,us,barriers,target);
#else
    auto result=parallelDistance(p,us,barriers,target);
#ifdef CHECK_BOTH
    require(result==queueDistance(p,us,barriers,target),"distance implementations disagree");
#endif
    return result;
#endif
}
// A pair of explicit paths cuts down the number of cases in which
// a single hidden blocker can matter. Every wall outside the computed
// support leaves these paths and the defensive wall's clearance intact.
bool tracePath(int start,bool up,Set barriers,int end,Set& need){
    int prev[81]={},queue[81]={start};
    Set seen=bit(start);
    int size=1;
    for(int k=0;k<size;k++){
        int i=queue[k];
        if(end<0?goal(i,up):i==end){
            for(int j=i;j!=start;j=prev[j])need|=blocked[prev[j]][j];
            return true;
        }
        for(int j:nb[i])if(j>=0&&!(seen&bit(j))&&!(barriers&blocked[i][j])){
            prev[j]=i;queue[size++]=j;seen|=bit(j);
        }
    }
    return false;
}
Set singleSupport(int f,const Claim& v){
    Set barriers=(~v.off)|bit(f);
    Set need=conflicts[f];
    if(tracePath(v.x,true,barriers,-1,need)&&tracePath(v.y,false,barriers,-1,need))return need;
    need=conflicts[f];
    for(int j=0;j<2;j++)
        require(tracePath(pairX[f][j],false,barriers,pairY[f][j],need),"missing detour");
    return need;
}
bool guaranteedLegal(int f,const Claim&v){
    if(conflicts[f]&~v.off)return false;
    Set barriers=(~v.off)|bit(f);
    if(dist(v.x,1,barriers)<1000&&dist(v.y,0,barriers)<1000)return true;
    // A guaranteed detour around each removed edge also suffices.
    for(int j=0;j<2;j++)if(dist(pairX[f][j],0,barriers,pairY[f][j])==1000)return false;
    return true;
}
void verifyRun(const Claim&v,const vector<int>& path){
    require(v.c==0&&path.size()>1,"fixed route needs a wall-free opponent");
    int u=v.turn;
    require(path[0]==(u?v.x:v.y)&&goal(path.back(),u),"route endpoints");
    require(u==0||int(path.size()-1)<=v.t,"route too long");
    // Track the greatest number of runner turns on reaching each pair.
    // 0 means unreachable, so a start has counter 1. Every transition
    // strictly increases the index, including a forced overshoot.
    unsigned char at[82][81]={};
    at[0][u?v.y:v.x]=1;
    for(int p=0;p<n;++p)if(v.rivals&bit(p))at[0][p]=1;
    for(unsigned i=0;i+1<path.size();i++)for(int opp=0;opp<n;opp++)if(at[i][opp]){
        int x=path[i],next=path[i+1];
        auto elapsed=at[i][opp];
        auto budget=[&](int turns){require(!u||turns<=v.t,"route budget");};
        auto arrive=[&](unsigned j,int other,int turns){
            budget(turns);
            if(goal(path[j],u))return;
            moves<false>(other,path[j],v,[&](int a){
                require(!goal(a,!u),"opponent wins race");
                at[j][a]=max<int>(at[j][a],turns+1);
            });
        };
        unsigned j=i+1+(next==opp);
        if(j<path.size()&&certain(x,opp,path[j],v)){
            arrive(j,opp,elapsed);
            continue;
        }
        // The last vertex may itself be occupied. Any guaranteed
        // alternative landing on the goal row also finishes this turn.
        require(next==opp,"unavailable route step");
        if(j==path.size()){
            bool found=false;
            moves<true>(x,opp,v,[&](int a){found|=goal(a,u);});
            require(found,"occupied route exit");budget(elapsed);
            continue;
        }
        // At a bend, the straight jump might be compulsory. In that case
        // it proves its own return edge open. The rival must move away
        // before the runner returns, since the rival has no walls.
        int straight=-1;
        for(int dir=0;dir<4;dir++)if(nb[x][dir]==next)straight=nb[next][dir];
        int turn=path[j];
        require(straight>=0&&turn!=x&&turn!=straight&&
                find(nb[next],nb[next]+4,turn)!=nb[next]+4&&
                open(x,next,~v.off)&&open(next,turn,~v.off),"unavailable route step");
        // A blocked straight edge permits a diagonal jump to the turn.
        if(!open(next,straight,~v.off))arrive(j,opp,elapsed);
        if(open(next,straight,v.on)){
            budget(elapsed);
            if(goal(straight,u))continue;
            moves<false>(opp,straight,v,[&](int reply){
                require(!goal(reply,!u),"overshoot loses race");
                arrive(i+1,reply,elapsed+1);
            });
        }
    }
}
vector<Claim> proof(1);
int refTo[256];
int wallRefs[129],numWallRefs;
int extract(Set& v){
    int i=U(v)?__builtin_ctzl(U(v)):64+__builtin_ctzl(U(v>>64));
    v&=v-1;return i;
}
int sgn(int n){return (n>0)-(n<0);}
// QP10. For either sign, identify who owns the strategy in actual
// player order. At a first player's turn, a wall earns a P2 reply.
// With expiring replies a P2 pawn move also forfeits the odd credit.
bool budget(const Claim& p,const Claim& q,int cost){
    bool p1=(requested==1)==bool(p.turn);
    bool wins=(requested==1)==(p.t>0);
    int left=(wins?p.r:p.c)-p1*cost;
    int credits=responses(wins?p.c:p.r,p1,cost);
    return q.r<=(wins?left:credits)&&q.c>=(wins?credits:left);
}
bool implies(const Claim&p,int ref,int x,int y,int wall){
    if(!ref)return false;
    auto& q=proof[ref];
    if(q.turn==p.turn||sgn(q.t)!=sgn(p.t))return false;
    if(q.t>0){
        if(q.x!=x||(q.y!=y&&!(q.rivals&bit(y))))return false;
    }else if(q.y!=y||(q.x!=x&&!(q.rivals&bit(x))))return false;
    if(q.t>p.t-p.turn*sgn(p.t))return false;
    bool chosen=(p.t>0)==bool(p.turn);
    int cost=wall>=0;
    if(responseMode){
        if(!budget(p,q,cost))return false;
    }else if(q.r>p.r-(chosen?cost:0)||q.c<p.c-(chosen?0:cost))return false;
    Set add=cost?bit(wall):0;
    Set absent=p.off|(cost?conflicts[wall]:Set(0));
    return !(q.on&~(p.on|add))&&!(q.off&~absent)&&!(q.off&add);
}
// Compute all placements for which a wall successor is applicable.
// The mover at this node is the one whose moves must all be covered.
Set answers(const Claim& p,const Claim& q){
    if(q.turn==p.turn||sgn(q.t)!=sgn(p.t)||q.t>p.t-p.turn*sgn(p.t)||
       (responseMode?!budget(p,q,1):(q.r>p.r||q.c<p.c-1)))return 0;
    if(q.t>0){
        if(q.x!=p.x||(q.y!=p.y&&!(q.rivals&bit(p.y))))return 0;
    }else if(q.y!=p.y||(q.x!=p.x&&!(q.rivals&bit(p.x))))return 0;
    Set need=q.on&~p.on;
    if(need&(need-1))return 0;
    Set allowed=(need?need:valid)&~q.off;
    // A formerly unspecified wall may be guaranteed absent because it
    // conflicts with the placement. Conflict is a symmetric relation.
    Set forbid=q.off&~p.off;
    while(forbid&&allowed)allowed&=conflicts[extract(forbid)];
    return allowed;
}
Set reflected(Set a){
    Set r=0;
    for(int i=0;i<128;i++)if(a&bit(i))r|=bit(i+w-2-2*((i%64)%(w-1)));
    return r;
}
// QP8. The opponent of the attacking pawn waits on its starting square.
// The masks describe the visible walls. There may be up to v.hidden
// additional actual walls, disjoint from the visible ones. Such walls may
// occupy slots in v.off. Occupancy still has to be legal in the full board.
void verifyDelay(const Claim&v,int action,const vector<int>&path,Set available){
    require(v.t<0&&v.hidden>=0&&v.hidden<=k,"delay horizon or hidden count");
    int d=-v.t;
    int distance=dist(v.x,1,v.on);
    if(action==-102){
        require(w==9&&h==9&&k<=10&&v.r>=1&&distance>d,"spare wall");
        return;
    }
    if(action==-4){
        require(distance>d&&(((d+1)&1)!=v.turn||dist(v.x,1,v.on,v.y)>d+1),
                "back-row jump possible");
        return;
    }
    if(distance>d+1)return;
    if(distance>d){
        int count=0;
        for(int z:nb[v.y])if(z>=0&&goal(z,true)&&open(v.y,z,~v.off)){
            // Distinct lateral edges in this row have distinct blockers.
            if(!(blocked[v.y][z]&available))return;
            ++count;
        }
        if(count>v.hidden)return;
    }
    // A reference can supply a newly visible wall. The move, time and
    // stock tests differ between placing a wall and merely revealing one.
    auto uses=[&](int link,int next,int turn,int time,int r,int c,int hidden,int i=-1){
        if(!link)return false;
        const auto&q=proof[link];
        if(q.x!=next||q.y!=v.y||q.turn!=turn||q.t>-time||
           q.r>r||q.c<c||q.hidden<hidden)return false;
        Set give=i<0?0:bit(i);
        Set forbid=i<0?0:conflicts[i];
        // A child allowing more unknowns can absorb visible walls that
        // would otherwise violate its mask. Count every possible one.
        Set extra=q.off&(give|~(v.off|forbid));
        int count=__builtin_popcountl(U(extra))+__builtin_popcountl(U(extra>>64));
        return !(q.on&~(v.on|give))&&count+hidden<=q.hidden;
    };
    if(v.turn){
        // While the defender is on the goal row no attack jump can
        // precede the attacker's first ordinary opportunity to finish.
        for(int z:nb[v.x])if(open(v.x,z,v.on)){
            require(!goal(z,true),"attacker has an exit");
            if(d==1||uses(refTo[128+z],z,0,d-1,v.r,v.c,v.hidden))continue;
            require(dist(z,1,v.on)>=d+1,"attacker step");
        }
        if(v.c&&d>1&&distance<=d)
            require(uses(refTo[255],v.x,0,d-1,v.r,v.c-1,v.hidden+1),"unknown wall");
        return;
    }
    if(!path.empty()){
        require(v.hidden==0,"hidden wall on a route");
        verifyRun(v,path);return;
    }
    if(action==-3){
        require(v.hidden>=1&&uses(refTo[255],v.x,0,d,v.r,v.c,v.hidden-1),"disclosure base");
        const auto& base=proof[refTo[255]];
        // A slot already counted as a possible visible exception in the
        // base needs no second charge if we reveal it now.
        Set unresolved=base.off&available&v.off;
        int omitted=0;
        while(unresolved){
            int i=extract(unresolved);
            if(uses(refTo[i],v.x,0,d,v.r,v.c,v.hidden-1,i))continue;
            Set extra=v.on|bit(i);
            if(dist(v.x,1,extra)<1000&&dist(v.y,0,extra)<1000)++omitted;
        }
        // Fewer than h outstanding slots cannot occupy all h extra walls.
        require(omitted<v.hidden,"insufficient disclosure cases");
        return;
    }
    require(action>=0&&action<128&&(valid&bit(action))&&v.r>0,"defensive wall");
    require(uses(refTo[255],v.x,1,d,v.r-1,v.c,v.hidden,action),"defensive successor");
    require(guaranteedLegal(action,v),"visible move legality");
    if(!v.hidden)return;
    // If any exception is present, disclose it and follow the linked
    // claim at the *same* turn and with the same stocks. No pass occurs.
    Set certain=v.off&~available;
    // On a standard board with a wall still to spend, a legal spare
    // always exists (SAFEWALL.md). If a hidden wall is already at the
    // requested slot, expose it and spend that spare instead. The
    // successor sees the same visible wall and at most v.hidden extras.
    if(w==9&&h==9&&k<=10)certain|=bit(action);
    for(Set rest=v.off&available;rest;){
        int i=extract(rest);
        if(uses(refTo[i],v.x,0,d,v.r,v.c,v.hidden-1,i))certain|=bit(i);
    }
    auto excluded=[&](int i){
        Set s=v.on|bit(i);
        return dist(v.x,1,s)==1000||dist(v.y,0,s)==1000;
    };
    for(Set rest=conflicts[action]&~certain;rest;){
        int i=extract(rest);
        require(excluded(i),"unanswered wall conflict");
        certain|=bit(i);
    }
    // If all needed slots are certified already, every hidden set works.
    Claim test=v;
    test.off=certain;
    if(guaranteedLegal(action,test))return;
    // With just one unknown wall, test every remaining possible blocker.
    // Outside v.off that slot was already assumed blocked.
    if(v.hidden==1){
        Set todo=v.off&~certain;
#if !defined(SLOW_CHECK) || defined(CHECK_BOTH)
        Set relevant=singleSupport(action,v);
        require(!(relevant&~v.off),"faulty path support");
#ifndef CHECK_BOTH
        todo&=relevant;
#endif
#endif
        while(todo){
            int i=extract(todo);
            test.off=(v.off|conflicts[i])&~bit(i);
            require(guaranteedLegal(action,test)||excluded(i),"unknown single blocker");
        }
        return;
    }
    for(Set rest=v.off&~certain;rest;){
        int i=extract(rest);
        if(excluded(i))certain|=bit(i);
    }
    test.off=certain;
    require(guaranteedLegal(action,test),"unknown blockers");
}
void verify(Claim&v,int action,const vector<int>&path){
    require(0<=v.x&&v.x<n&&0<=v.y&&v.y<n&&v.x!=v.y&&!goal(v.x,1)&&!goal(v.y,0),"pawn positions");
    require((v.turn==0||v.turn==1)&&v.t&&v.t>=-120&&v.t<=120,"turn or horizon");
    require(v.r>=0&&v.c>=0&&v.r<=k&&v.c<=k,"stock");
    if(responseMode){
        bool p1=(requested==1)==bool(v.turn),wins=(requested==1)==(v.t>0);
        require(responseMode!=2||!p1||!((wins?v.c:v.r)&1),"expired reply on first player turn");
    }
    require(!(v.on&v.off)&&!((v.on|v.off)&~valid),"bad wall masks");
    Set required=v.on,available=valid;
    while(required){
        int i=U(required)?__builtin_ctzl(U(required)):64+__builtin_ctzl(U(required>>64));
        v.off|=conflicts[i]&~v.on;
        available&=~conflicts[i];
        required&=required-1;
    }
    if(version>=2&&action==-2){
        require(refTo[255],"missing reflection source");
        const auto&q=proof[refTo[255]];
        auto flip=[](int i){return i+w-1-2*(i%w);};
        require(flip(v.x)==q.x&&flip(v.y)==q.y&&v.turn==q.turn&&v.r==q.r&&
            v.c==q.c&&v.t==q.t&&v.hidden==q.hidden&&reflected(v.on)==q.on&&reflected(v.off)==q.off,
            "invalid reflection");
        if(q.selected>=128){
            Set a=reflected(bit(q.selected-128));
            v.selected=128+extract(a);
        }else if(q.selected>=0)v.selected=flip(q.selected);
        return;
    }
    if(version==8){verifyDelay(v,action,path,available);return;}
    int us=v.turn,s=us?v.x:v.y,t=us?v.y:v.x;
    bool chosen=us==(v.t>0);
    int d=abs(v.t);
    if(action==-101){
        require(version>=3&&v.t<0&&path.empty(),"shuttle action");
        require(dist(v.x,1,v.on)>d,"shuttle distance");
        // Test the two distances in the graph with just mandatory
        // walls. Goal vertices cannot be intermediate on a shortest path.
        auto safe=[&](int z){
            if(z==v.x)return false;
            if(goal(z,true))return true;
            return dist(v.x,1,v.on,z)+dist(z,1,v.on)>d+1;
        };
        bool start=safe(v.y)||!us||!open(v.x,v.y,v.on)||!blocked[v.x][v.y];
        require(start,"immediate jump onto shortest route");
        for(int z:nb[v.y])if(z>=0&&open(v.y,z,~v.off)&&safe(z))
            for(int t:nb[z])if(t>=0&&open(z,t,~v.off)&&safe(t))return;
        reject("unprotected shuttle edge");
    }
    if(action==-100){
        require(version>=3&&v.t<0&&path.empty(),"color action");
        require(dist(v.x,1,v.on)>d,"color distance");
        int separation=abs(v.x/w-v.y/w)+abs(v.x%w-v.y%w);
        require((separation+us)%2==1,"color parity");
        int exits=0;
        for(int z:nb[v.y])if(z>=0&&open(v.y,z,~v.off))++exits;
        require(separation>1+us||exits>=2,"color first step");
        return;
    }
    // One-jump lower bound. See the accompanying proof of the bounce strategy.
    bool certifyAction=version>=3&&chosen&&action>=0&&v.c==1;
    if(!certifyAction&&v.t<0&&dist(v.x,1,v.on)>=d+2)return;
    if(!certifyAction&&v.t<0&&goal(v.y,true)&&dist(v.x,1,v.on)>d){
        for(int z:nb[v.y])if(z>=0&&goal(z,true)&&open(v.y,z,~v.off))return;
    }
    if(chosen){
        if(!path.empty()){verifyRun(v,path);return;}
        require(action>=0&&action<128+n,"chosen action");
        if(action<128){
            require((valid&bit(action))&&v.r>0&&guaranteedLegal(action,v),"unjustified wall");
            // Prove the spend is permitted even at the largest possible
            // gap. The real target stock is at least r and the other
            // stock is at most c in a positive claim.
            require(v.t<0||v.c-v.r<maxLead,"target must reserve wall");
            require(implies(v,refTo[action],v.x,v.y,action),"wall successor");
            v.selected=128+action;
        }else{
            int z=action-128;
            require(certain(s,t,z,v),"unjustified pawn move");
            if(!goal(z,us))require(implies(v,refTo[action],us?z:v.x,us?v.y:z,-1),"pawn successor");
            v.selected=z;
        }
        return;
    }
    require(path.empty(),"unexpected route");
    int step=-1,replyWall=-1;
    if(responseMode)require(action>=-1||(action>-128&&responseMode==1),"unsupported deferred move");
    if(version>=3&&action<=-128){
        require(action>=-255&&v.c==1&&v.r>0,"common wall bounds");
        require(v.t<0||v.c-1-v.r<maxLead,"target must reserve common wall");
        replyWall=-128-action;
        require((bit(replyWall)&valid)&&guaranteedLegal(replyWall,v),"unjustified common wall");
        require(!blocked[s][t],"common wall requires nonadjacent pawns");
    }else if(version>=3&&action<=-3){
        step=-3-action;
        require(v.c==1&&step<n&&step!=s,"deferred wall");
        auto adjacent=[](int a,int b){return abs(a/w-b/w)+abs(a%w-b%w)==1;};
        require(!adjacent(s,t)&&!adjacent(s,step)&&adjacent(t,step)&&
                open(t,step,~v.off),"unjustified common step");
    }
    moves<false>(s,t,v,[&](int z){
        require(!goal(z,us),"immediate counterwin");
        auto answered=[&](int link){
            return implies(v,link,us?z:v.x,us?v.y:z,-1)&&
                   (step<0||proof[link].selected==step)&&
                   (replyWall<0||proof[link].selected==128+replyWall);
        };
        if(answered(refTo[z+128]))return;
        if(version>=6){
            // A claim for a set of opposing squares can cover several moves.
            for(int j=128;j<128+n;++j)if(refTo[j]&&answered(refTo[j]))return;
        }
        require(step<0&&replyWall<0,"missing common reply");
        if(us&&(d==1||dist(z,1,v.on)>=d+1))return;
        reject("unanswered pawn move");
    });
    if(!v.c||(us&&(d==1||dist(v.x,1,v.on)>=d+1)))return;
    // On a universal target turn the target stock is at most c
    // and opposing stock at least r. A wall would exceed the cap.
    if(us&&v.r-v.c>=maxLead)return;
    // For i,M,n to be interchangeable with n,M,i the wall M
    // must remain legal after i everywhere under the parent's masks.
    auto exchanged=[&](int i){
        if(replyWall<0)return false;
        Claim after=v;
        after.on|=bit(i);
        after.off=(v.off|conflicts[i])&~bit(i);
        return guaranteedLegal(replyWall,after);
    };
#if !defined(SLOW_CHECK) || defined(CHECK_BOTH)
    Set todo=available;
    if(step>=0)todo&=blocked[t][step];
    for(int j=numWallRefs-1;j>=0&&todo;--j)todo&=~answers(v,proof[wallRefs[j]]);
    while(todo){
        int i=extract(todo);
        if(exchanged(i))continue;
        Set walls=v.on|bit(i);
        if(dist(v.x,1,walls)==1000||dist(v.y,0,walls)==1000)continue;
        reject("unanswered wall");
    }
#endif
#if defined(SLOW_CHECK) || defined(CHECK_BOTH)
    for(int i=0;i<128;i++){
        if(!(valid&bit(i))||(v.on&conflicts[i]))continue;
        if(step>=0&&!(blocked[t][step]&bit(i)))continue;
        if(implies(v,refTo[i],v.x,v.y,i)||implies(v,refTo[255],v.x,v.y,i))continue;
        bool covered=false;
        for(int j=0;j<128&&!covered;++j)
            if(refTo[j])covered=implies(v,refTo[j],v.x,v.y,i);
        if(covered)continue;
        if(exchanged(i))continue;
        Set walls=v.on|bit(i);
        if(dist(v.x,1,walls)==1000||dist(v.y,0,walls)==1000)continue;
        reject("unanswered wall");
    }
#endif
}
// QP6/7 base coordinates are mandatory. The additional opponent squares
// are universally quantified. Recheck each one independently. Route checks
// propagate the union of possible starts instead, with no merging of choices.
void checkGroup(Claim& v,int action,const vector<int>& path){
    require(!(v.rivals>>n),"out-of-board opponent");
    verify(v,action,path);
    if(!v.rivals)return;
    int fixed=v.t>0?v.x:v.y;
    int other=v.t>0?v.y:v.x;
    require(!(v.rivals&bit(fixed)),"overlapping pawns");
    Set rest=v.rivals&~bit(other);
    require(!rest||action!=-2,"expanded reflection");
    const bool run=!path.empty()&&(v.turn==(v.t>0));
    if(rest&&run)verifyRun(v,path);
    while(rest){
        int p=U(rest)?__builtin_ctzl(U(rest)):64+__builtin_ctzl(U(rest>>64));
        rest&=rest-1;
        require(!goal(p,v.t<0),"terminal opponent");
        if(run)continue;
        Claim alt=v;
        if(v.t>0)alt.y=p;else alt.x=p;
        alt.selected=-1;
        verify(alt,action,path);
        if(alt.selected!=v.selected)v.selected=-1;
    }
}
vector<int> opening;
void root(const Claim&r,int target,int depth,U records){
    int x=w/2,y=n-w+w/2,turn=target==1;
    Set walls=0;
    int a=supplied[target-1],b=supplied[2-target];
    for(int act:opening){
        if(act<128){
            require((valid&bit(act))&&!(walls&conflicts[act]),"opening wall conflict");
            require((turn?a--:b--)>0,"opening wall stock");
            walls|=bit(act);
            require(dist(x,1,walls)<1000&&dist(y,0,walls)<1000,"opening wall path");
        }else{
            Claim v{};v.on=walls;v.off=valid&~walls;
            require(certain(turn?x:y,turn?y:x,act-128,v),"opening pawn");
            (turn?x:y)=act-128;
            require(!goal(x,1)&&!goal(y,0),"terminal opening");
        }
        turn^=1;
    }
    require(!(r.on&~walls)&&!(r.off&walls)&&r.x==x&&r.y==y&&r.turn==turn&&
        r.c>=(r.t>0?b:a)&&r.r<=(r.t>0?a:b)&&r.t<=(r.t>0?depth:-depth),"root");
    if(version==12){
        require(r.t==-120,"invalid unbounded conclusion");
        printf("ACCEPT_DEFENSE %dx%d stock=%d target=P%d NEVER_FORCED records=%lu line=",w,h,k,target,records);
        for(unsigned j=0;j<opening.size();j++)printf("%s%d",j?",":"",opening[j]);
        putchar('\n');
        return;
    }
    if(version==11){
        printf("ACCEPT_LEAD %dx%d stock=%d target=P%d lead=%d plies=%d %s records=%lu\n",
               w,h,k,target,maxLead,2*depth-r.turn,r.t>0?"WIN":"NO_WIN_WITHIN_BOUND",records);
        return;
    }
    if(responseMode){
        printf("ACCEPT_REPLIES %dx%d mode=%d target=P%d walls=%d allowance=%d plies=%d %s records=%lu\n",
             w,h,responseMode,target,firstSupply,allowance,2*depth-r.turn,r.t>0?"WIN":"NO_WIN_WITHIN_BOUND",records);
        return;
    }
    if(version==9){
        if(!opening.empty()){
            printf("ACCEPT_ODDS_BRANCH %dx%d stocks=%d,%d target=P%d turns_left=%d %s records=%lu line=",w,h,supplied[0],supplied[1],target,depth,r.t>0?"WIN":"NO_WIN_WITHIN_BOUND",records);
            for(unsigned j=0;j<opening.size();j++)printf("%s%d",j?",":"",opening[j]);
            putchar('\n');
        }else printf("ACCEPT_ODDS %dx%d stocks=%d,%d target=P%d plies=%d %s records=%lu\n",w,h,supplied[0],supplied[1],target,2*depth-r.turn,r.t>0?"WIN":"NO_WIN_WITHIN_BOUND",records);
        return;
    }
    if(!opening.empty()){
        printf("ACCEPT_BRANCH %dx%d stock=%d target=P%d turns_left=%d %s records=%lu line=",w,h,k,target,depth,r.t>0?"WIN":"NO_WIN_WITHIN_BOUND",records);
        for(unsigned j=0;j<opening.size();j++)printf("%s%d",j?",":"",opening[j]);
        putchar('\n');
        return;
    }
    printf("ACCEPT %dx%d stock=%d target=P%d plies=%d %s records=%lu\n",w,h,k,target,2*depth-r.turn,r.t>0?"WIN":"NO_WIN_WITHIN_BOUND",records);
}

// A report on every immediate reply already covered by any fully verified
// record. Only active in the opening audit. A partial set proves no root.
struct Coverage {
    struct Branch { int x,y,a,b,act; Set walls; };
    vector<Branch> pending;
    int start=0,threshold=0,sign=0,turn=0,a0=0,b0=0,target=0;
    Set base=0;
    void prepare(int player,int d,int orientation){
        if(!orientation)return;
        require((version>=4&&version<=7)||version==13,"unsupported coverage format");
        int x=w/2,y=n-w+w/2,a=k,b=k,t=player==1;
        for(int act:opening){
            if(act<128){
                require((valid&bit(act))&&!(base&conflicts[act]),"prefix wall conflict");
                require((t?a--:b--)>0,"prefix stock");
                base|=bit(act);
                require(dist(x,1,base)<1000&&dist(y,0,base)<1000,"prefix blocked path");
            }else{
                Claim v{};v.on=base;v.off=valid&~base;
                require(certain(t?x:y,t?y:x,act-128,v),"prefix step");
                (t?x:y)=act-128;
                require(!goal(x,1)&&!goal(y,0),"prefix terminal");
            }
            t^=1;
        }
        target=player;sign=orientation;turn=!t;
        require((sign==1)==bool(turn),"not a universal node");
        require(d>t,"insufficient depth");
        threshold=sign*(d-t);
        a0=a;b0=b;
        for(int i=0;i<128;i++)if((t?a:b)&&(valid&bit(i))&&!(base&conflicts[i])){
            Set u=base|bit(i);
            if(dist(x,1,u)<1000&&dist(y,0,u)<1000)pending.push_back({x,y,a-t,b-!t,i,u});
        }
        Claim v{};v.on=base;v.off=valid&~base;
        for(int z=0;z<n;z++)if(certain(t?x:y,t?y:x,z,v)){
            require(!goal(z,t),"terminal opponent reply");
            pending.push_back({t?z:x,t?y:z,a,b,128+z,base});
        }
        start=pending.size();
        require(start>0,"empty reply set");
        fprintf(stderr,"AUDIT %dx%d stock=%d target=P%d turns=%d sign=%d total=%d prefix=",w,h,k,player,d,sign,start);
        for(int i:opening)fprintf(stderr,"%d,",i);
        fprintf(stderr,"\n");fflush(stderr);
    }
    void examine(const Claim&v){
        if(v.turn!=turn||v.t>threshold||sgn(v.t)!=sign||v.c<(turn?b0:a0)-1||
           v.r>(turn?a0:b0)||pending.empty())return;
        Set additional=v.on&~base;
        if((additional&(additional-1))||(base&v.off))return;
        for(int j=int(pending.size())-1;j>=0;--j){
            auto& p=pending[j];
            if((v.on&~p.walls)||(p.walls&v.off)||v.c<(turn?p.b:p.a)||v.r>(turn?p.a:p.b))continue;
            if(v.x!=p.x&&(turn||!(v.rivals&bit(p.x))))continue;
            if(v.y!=p.y&&(!turn||!(v.rivals&bit(p.y))))continue;
            // Return the chosen reply in the same encoding as opening
            // actions. A claim discharging the branch without a unique
            // certified action reports -1, even if the solver gave a hint.
            int reply=v.selected<0?-1:v.selected^128;
            fprintf(stderr,"COVER %d records=%lu remaining=%zu reply=%d\n",
                    p.act,id,pending.size()-1,reply);
            fflush(stderr);
            p=pending.back();pending.pop_back();
        }
    }
    void report(){
        fprintf(stderr,"COVERED %zu/%d missing=",start-pending.size(),start);
        for(auto& p:pending)fprintf(stderr,"%d,",p.act);
        fprintf(stderr,"\n");
    }
} watcher;
int monitor=0;
// Index verified premises across multiple concrete positions. These
// lookups never participate in verification. Each one has its own legal
// prefix, inventories, remaining target turns, and side to move.
struct Requests {
    struct Test {
        int idx,other,want,supply,cap;
        Set walls;
    };
    struct Bucket {
        vector<Test> tests;
        int cheapest=99;
        int latest=-121;
        Set possible=0;
    } bucket[2][81];
    int sign=0,total=0,found=0;
    void read(const char *file,int player){
        require((version>=4&&version<=7)||version==13,"unsupported lookup format");
        FILE* f=fopen(file,"r");require(f!=nullptr,"no requests");
        int tw,th,amount,side;
        require(fscanf(f,"QL1 %d %d %d %d %d %d",&tw,&th,&amount,&side,&sign,&total)==6&&
                tw==w&&th==h&&amount==k&&side==player&&(sign==1||sign==-1)&&
                total>0&&total<=1000000,"requests header");
        for(int i=0;i<total;i++){
            int d,length;
            require(fscanf(f,"%d %d",&d,&length)==2&&d>0&&d<=120&&length>=((version==9||version>=12)?0:1)&&length<=240,"request dimensions");
            int x=w/2,y=n-w+w/2,a=k,b=k,t=player==1;
            Set walls=0;
            for(int j=0;j<length;j++){
                int act;
                require(fscanf(f,"%d",&act)==1&&act>=0&&act<128+n,"request action");
                if(act<128){
                    require((valid&bit(act))&&!(walls&conflicts[act]),"request wall conflict");
                    require((t?a--:b--)>0,"request stock");
                    walls|=bit(act);
                    require(dist(x,1,walls)<1000&&dist(y,0,walls)<1000,"request blocked path");
                }else{
                    Claim v{};v.on=walls;v.off=valid&~walls;
                    require(certain(t?x:y,t?y:x,act-128,v),"request pawn move");
                    (t?x:y)=act-128;
                    require(!goal(x,1)&&!goal(y,0),"request terminal");
                }
                t^=1;
            }
            if(sign<0){swap(a,b);swap(x,y);}
            auto& bin=bucket[t][x];
            bin.tests.push_back(Test{i,y,d*sign,a,b,walls});
            bin.cheapest=min(bin.cheapest,b);
            bin.latest=max(bin.latest,d*sign);
            bin.possible|=walls;
        }
        char extra;
        require(fscanf(f," %c",&extra)==EOF&&!ferror(f),"requests trailer");
        fclose(f);
        fprintf(stderr,"REQUESTS %dx%d stock=%d target=P%d sign=%d total=%d\n",w,h,k,player,sign,total);
    }
    void examine(const Claim&v){
        if(sgn(v.t)!=sign||total==found)return;
        auto& bin=bucket[v.turn][sign>0?v.x:v.y];
        if(v.c<bin.cheapest||v.t>bin.latest||(v.on&~bin.possible))return;
        int other=sign>0?v.y:v.x;
        for(int j=int(bin.tests.size())-1;j>=0;--j){
            auto& q=bin.tests[j];
            if(v.t>q.want||v.r>q.supply||v.c<q.cap||(v.on&~q.walls)||(q.walls&v.off))continue;
            if(other!=q.other&&!(v.rivals&bit(q.other)))continue;
            int reply=v.selected<0?-1:v.selected^128;
            fprintf(stderr,"FOUND %d records=%lu bound=%d reply=%d\n",q.idx,id,v.t,reply);
            ++found;
            q=bin.tests.back();
            bin.tests.pop_back();
        }
    }
    void report(){
        fprintf(stderr,"MATCHED %d/%d\n",found,total);fflush(stderr);
    }
} requests;
const char* requestFile=nullptr;


U number(int bytes){
    U value=0;
    for(int k=0;k<bytes;k++){
        int next=getchar_unlocked();
        require(next!=EOF,"truncated binary record");
        value|=U(next)<<(k*8);
    }
    return value;
}
// A slot contains a fully verified claim. Read only preexisting slots
// and replace the destination only after verification of the new claim.
// QP12 and QP13. An assumption is a debt for an exact layout and pawn pair.
// Its stock bounds hold for any extra defending walls and any fewer
// attacking walls. No unresolved debt may reach an accepted conclusion.
struct Debts{
    bool timed=false;
    vector<Claim> pending;
};
vector<Debts> owed(1);
static U opened=0,discharged=0,maxPending=0;
bool covers(const Claim&v,const Claim&hyp){
    return (version==13||v.t==-120)&&v.x==hyp.x&&v.y==hyp.y&&v.turn==hyp.turn&&
           v.r<=hyp.r&&v.c>=hyp.c&&!(v.on&~hyp.on)&&!(v.off&hyp.on);
}
void induction(uint32_t slot, Claim& v,int action,const vector<int>&path,int refs,const unsigned *uses){
    require(v.t<0&&v.t>=-120,"defensive proof required");
    Debts block;
    if(action==-110){
        require(v.t==-120&&v.turn<=1&&v.x<n&&v.y<n&&v.x!=v.y&&!goal(v.x,1)&&!goal(v.y,0),"bad hypothesis");
        require(!v.rivals&&!refs&&path.empty()&&v.r<=k&&v.c<=k,"hypothesis payload");
        require(!(v.on&~valid)&&v.off==(valid&~v.on),"nonexact layout");
        for(Set rest=v.on;rest;){
            int i=extract(rest);
            require(!(conflicts[i]&rest),"overlapping hypothesis");
        }
        require(dist(v.x,1,v.on)<1000&&dist(v.y,0,v.on)<1000,"disconnected hypothesis");
        block.pending.push_back(v);
        ++opened;
    }else{
        checkGroup(v,action,path);
        // Keep the dependencies of every premise, including unused ones.
        // Only a checked game step can discharge a repetition. Reflection
        // does not move a pawn or play a wall.
        block.timed=v.t!=-120||action==-100||action==-101;
        for(int i=0;i<refs;i++){
            const Debts& child=owed[uses[i]];
            if(child.timed)block.timed=true;
            for(const auto& hyp:child.pending){
                if(action!=-2&&covers(v,hyp)){++discharged;continue;}
                bool listed=false;
                for(const auto& prior:block.pending)
                    if(covers(prior,hyp)){listed=true;break;}
                if(!listed)block.pending.push_back(hyp);
            }
        }
        maxPending=max(maxPending,U(block.pending.size()));
    }
    if(owed.size()==slot)owed.emplace_back();
    owed[slot]=move(block);
}
void finishInduction(uint32_t last){
    const auto& d=owed[last];
    fprintf(stderr,"Induction assumptions=%lu discharged=%lu max_debts=%lu left=%zu finite=%d\n",
            opened,discharged,maxPending,d.pending.size(),int(d.timed));
    require((version==13||!d.timed)&&d.pending.empty(),"open dependency or finite premise");
}

void binary(int target,int depth){
    require(getchar()=='\n',"binary header terminator");
    for(id=1;;++id){
        uint32_t slot=number(4);
        if(!slot){
            uint32_t last=number(4);
            U count=number(8);
            if(monitor||requestFile){
                if(monitor)watcher.report();
                if(requestFile)requests.report();
                if(!last){
                    require(count==id-1&&getchar()==EOF&&!ferror(stdin),"partial trailer");
                    printf("INCOMPLETE records=%lu\n",count);
                    exit(3);
                }
            }
            require(count==id-1&&last>0&&last<proof.size()&&getchar()==EOF&&!ferror(stdin),"binary trailer");
            if(version>=12)finishInduction(last);
            root(proof[last],target,depth,count);
            return;
        }
        require(slot<=proof.size()&&slot<=(1u<<26),"invalid target slot");
        Claim v{};
        v.x=number(1);v.y=number(1);v.turn=number(1);v.t=int8_t(number(1));
        v.r=number(1);v.c=number(1);
        int action=int16_t(number(2));
        v.on=number(8);v.on|=Set(number(8))<<64;
        v.off=number(8);v.off|=Set(number(8))<<64;
        if(version==8){v.hidden=v.y;v.y=n-w+w/2;}
        else if(version>=6){
            v.rivals=number(8);v.rivals|=Set(number(3))<<64;
        }
        memset(refTo,0,sizeof refTo);
        numWallRefs=0;
        int refs=number(1);unsigned uses[256];
        for(int j=0;j<refs;j++){
            unsigned a=number(1),r=number(4);
            require(r>0&&r<proof.size()&&r!=slot&&!refTo[a],"invalid binary backreference");
            if(version>=12)uses[j]=r;
            refTo[a]=r;
            if(a<128||a==255)wallRefs[numWallRefs++]=r;
        }
        int length=number(1);
        require(length<=81,"invalid binary route length");
        vector<int> path(length);
        for(auto& step:path){step=number(1);require(step<n,"binary route vertex");}
        bool closed=true;
        if(version>=12){
            induction(slot,v,action,path,refs,uses);
            closed=owed[slot].pending.empty();
        }else checkGroup(v,action,path);
        if(monitor&&closed)watcher.examine(v);
        if(requestFile&&closed)requests.examine(v);
        if(slot==proof.size())proof.push_back(v);else proof[slot]=v;
    }
}
int main(int argc,char**argv){
    if(argc==3&&!strcmp(argv[1],"--lookup"))requestFile=argv[2];
    else if(argc==2){
        if(!strcmp(argv[1],"--watch-deny"))monitor=-1;
        else if(!strcmp(argv[1],"--watch-win"))monitor=1;
        else return 2;
    }else if(argc>2)return 2;
    int target,depth;
    require(scanf("QP%d %d %d %d %d %d",&version,&w,&h,&k,&target,&depth)==6&&(version>=1&&version<=13),"header");
    require(w>=2&&w<=27&&h>=3&&h<=40&&w*h<=81&&(w-1)*(h-1)<=64&&k>=0&&k<=(version==10?21:15),"dimensions");
    require((target==1||target==2)&&depth>=1&&depth<=120,"target/depth");
    n=w*h;m=(w-1)*(h-1);construct();
    supplied[0]=supplied[1]=k;
    if(version==11){
        require(!monitor&&k<=10&&scanf("%d",&maxLead)==1&&maxLead>=0&&maxLead<=k,"target wall lead");
    }
    if(version==10){
        require(scanf("%d %d %d",&responseMode,&firstSupply,&allowance)==3&&
                (responseMode==1||responseMode==2)&&firstSupply>=0&&firstSupply<=10&&
                allowance>=0&&allowance<=10&&allowance+firstSupply<=10,"reply constraints");
        int budget=responseMode==1?firstSupply+allowance:max(firstSupply,2*allowance+1);
        require(k==budget,"credit capacity");
        requested=target;
        supplied[0]=firstSupply;
        supplied[1]=responseMode*allowance;
    }
    if(version==9){
        require(scanf("%d %d",&supplied[0],&supplied[1])==2&&min(supplied[0],supplied[1])>=0
                &&max(supplied[0],supplied[1])==k&&supplied[0]!=supplied[1],"unequal stocks");
    }
    if(version==12)require(!monitor&&!requestFile&&depth==120,"indefinite proof header");
    if(version==5||version==7||version==9||version>=12){
        int length;
        require(scanf("%d",&length)==1&&length>=((version==9||version>=12)?0:1)&&length<=240,"opening length");
        for(int j=0;j<length;j++){
            int act;
            require(scanf("%d",&act)==1&&act>=0&&act<128+n,"opening action");
            opening.push_back(act);
        }
    }
    if(monitor)watcher.prepare(target,depth,monitor);
    if(requestFile)requests.read(requestFile,target);
    if(version>=4){binary(target,depth);return 0;}
    for(id=1;;++id){
        Claim v{};
        int move,cnt;U a,b,c,d;
        int nread=scanf(" %d %d %d %d %d %d %lx %lx %lx %lx %d %d",&v.x,&v.y,&v.turn,&v.t,&v.r,&v.c,&a,&b,&c,&d,&move,&cnt);
        if(nread==0)break;
        require(nread==12&&cnt>=0&&cnt<=256,"record");
        v.on=(Set(b)<<64)|a;v.off=(Set(d)<<64)|c;
        memset(refTo,0,sizeof refTo);
        numWallRefs=0;
        for(int j=0;j<cnt;j++){
            int m,u;
            require(scanf("%d%d",&m,&u)==2&&m>=0&&m<256&&u>=1&&U(u)<id&&!refTo[m],"backreference");
            refTo[m]=u;
            if(m<128||m==255)wallRefs[numWallRefs++]=u;
        }
        require(scanf("%d",&cnt)==1&&cnt>=0&&cnt<=81,"route size");
        vector<int> path(cnt);
        for(auto&z:path)require(scanf("%d",&z)==1&&z>=0&&z<n,"route cell");
        verify(v,move,path);proof.push_back(v);
    }
    int records;char trailing;
    require(scanf(" end %d",&records)==1&&U(records)==id-1&&records>0&&scanf(" %c",&trailing)==EOF,"trailer");
    root(proof.back(),target,depth,records);
}
