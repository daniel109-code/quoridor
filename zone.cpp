// Two-sided local proofs. A lemma survives any legal layout containing "on" and
// avoiding "off". The loser can have fewer walls. The winner needs only "spend".
#include "board.hpp"
#include "scout.hpp"
#if defined(__BMI2__) || (defined(VECTOR_BANK) && !defined(PORTABLE_BANK))
#include <immintrin.h>
#endif
#include <chrono>
#ifdef TAPE
#include <sstream>
#include <deque>
#endif
#include <unordered_map>
#include <memory>
#include <vector>
#include <stdexcept>
using namespace game;
using Clock=chrono::steady_clock;
#ifdef JOURNAL
#ifdef TAPE
#include "tape.hpp"
#else
#include "journal.hpp"
#endif
#endif
struct Proof{
    Walls on,off;
    // Signed horizon: t>0 proves A reaches within t. t<0 refutes through -t.
    int t=0,spend=0,move=-1;
    // During a cyclic negative argument this is the earliest ancestor
    // assumed non-winning. Only cache once all assumptions are discharged.
    uint16_t need=65535;
    uint8_t ceiling=255;
#ifdef SPREAD
    // The same proof also applies at these squares of the opposing pawn.
    Cells rivals=0;
#endif
#ifdef JOURNAL
    Link link={};
#endif
    bool yes()const{return t>0;}
    void include(const Proof& p){
        on|=p.on;off|=p.off;
        spend=max(spend,p.spend);
        t=max(t,p.t);
        need=min(need,p.need);
        ceiling=min(ceiling,p.ceiling);
    }
    bool fits(Walls s)const{
        return !((on-s)|(off&s));
    }
    bool bound(int d)const{return t>0?t<=d:-t>=d;}
};
struct ZoneEntry{
    Walls key;
    uint32_t state;
    uint32_t cost;
    Proof proof;
};
// The ordinary game has two independent stocks. The optional proof
// generator in replies.cpp uses a separate credit account for P2.
// In that build, an A turn is a real P1 turn exactly when us != second.
namespace inventory {
#ifdef REPLY_GAME
static int mode;
// QP11 limits how many more walls the target has used than the
// opponent. Both stocks start equal. Values above 15 disable it.
static int maxLead=100;
static bool second;
#else
static constexpr int mode=0,maxLead=100;
static constexpr bool second=false;
#endif
// Mode 1 carries every reply forward. Mode 2 has two units per paid
// reply and one single-use unit after the other player placed a wall.
static inline int credits(bool first,int b,bool wall){
    if(first)return b+int(wall);
    int rest=b-int(wall);
    return mode==2?rest&~1:rest;
}
static inline int newA(bool us,int a,bool wall){
    return mode&&second?credits(!us,a,wall):a-int(us&&wall);
}
static inline int newB(bool us,int b,bool wall){
    return mode&&!second?credits(us,b,wall):b-int(!us&&wall);
}
// The opposing wall just supplied the strategy with one more unit.
static inline int costBeforeWall(bool us,int need){
    return mode&&us!=second?max(0,need-1):need;
}
static inline int phase(int a,int b){
    return !mode?a+b:second?3*b+a:3*a+b;
}
}
struct Option{
    int bits=22,slots=6,narrow=-1;
    // Optional cache sharing between a restricted defense and its
    // ordinary counter-races. Bits 1/2 register returned results and
    // share the full-key table. Bits 4/8 read/write the parent bank
    // only for its original defending pawn square. Bit 16 widens the
    // secondary bank. No failed attempt becomes a proof.
    int pool=0;
    int scout=0,burst=65000,scoutPly=2,scoutFirst=0,top=3,spreadLimit=20,scoutStart=4;
    bool invert=false;
    int march=0,marchFirst=2,marchLast=9,marchGap=-1;
    int fence=0,fenceStock=2,fenceLift=4,fenceDist=7,fenceLead=0;
    int sprint=0,slack=0,pace=500,raceMin=1,raceMax=9,margin=0;
    int colors=0,reuseWall=0,allPrior=0;
    int similar=0,rememberCost=15,similarAfter=12,similarStock=2,similarShare=25;
    int pivot=0,pivotLast=0,pivotFirst=0,pivotBudget=1;
    int setup=0,setupFirst=2,setupLast=7,setupLimit=1;
    int rebut=0,miss=0,advance=0;
    int plan=0,threshold=8,select=5,inspect=2,mix=140;
    int quick=0,display=0;
    int relay=15;
    int refuge=0,fuse=0;
    int preempt=0,preemptMin=3,preemptMax=9,preemptLimit=1;
    int bounce=0;
    int bulk=0,bridge=0;
    bool trimRoutes=false,trimSteps=false;
    int escape=0;
    string hints={},book={},avoid={},keepHints={};
    U price=25000;
    bool forward=false;
    bool sibling=false,exclude=false,cap=false,pair=false,shift=false,loop=false,trim=false,local=false,order=false,defend=false,remove=true,lower=true,log=false,sub=true,reflect=true;
    U limit=0;
};
struct Stop{};
#ifdef TAPE
#include "questions.hpp"
#endif
struct Cache{
#ifdef TAPE
    Questions* questions=nullptr;
#endif
    // Advice is only a move ordering hint. No evaluation or subtree can
    // be adopted from the file. Each selected action must succeed in search.
    U fenceTries=0,fenceFound=0;
    struct Advice{ Walls key;uint32_t state;int move; };
    unordered_map<U,Advice> advice;
    // Exclusions can only prevent finding a proof. They have no
    // certificate links and can never supply an accepted conclusion.
    unordered_map<U,Advice> exclusions;
    U avoidHits=0;
    bool indexed[2][32][32]{};
    FILE* book=nullptr;
    FILE* usedHints=nullptr;
    // Keep a replay recipe without copying the entire collection of
    // opening suggestions. The high bit above all legal moves records
    // that a suggestion has already been saved. It is never a proof.
    int rememberHint(Advice& v){
        int m=v.move&255;
        if(usedHints&&!(v.move&256)){
            if(fprintf(usedHints,"%lx %lx %u %d\n",v.key.h,v.key.v,v.state,m)<0)
                throw runtime_error("cannot keep replay hints");
            v.move|=256;
        }
        return m;
    }
    U moreRoutes=0,landed=0;
    U savedColor=0,savedOpen=0;
    // The currently placed attack walls that had a paid, unspecified alternative.
    Walls virtuals[256]{};
    U triedSteps=0,wonSteps=0,triedSetups=0,wonSetups=0;
    int setups=0,pivots=0;
    U extraProbes=0,extraSuccess=0,extraAdvice=0;
    U inherited=0,probed=0,repeated=0,succeeded=0;
    Cells aligned[2][81]{},separated[2][81]{};
    struct Failure{Walls key;unsigned state=0;uint8_t d=0,dev=0;};
    vector<Failure> failures;
    U avoided=0;
    int scouting=-1;
    U quickTrials=0,deepTrials=0,scoutMoves=0,scoutWins=0,callVisits=0,callProbes=0;
    U marchTried=0,marchFound=0;
    int marching=0;
    int critical[256]{},intercepts=0;
    U testedBlocks=0,usefulBlocks=0;
    U probes=0,extraLook=0;
    U preloaded=0,loaded=0,cheap=0,paid=0,sure=0;
    U refugeTry=0,refugeGood=0;
    U commonWalls=0,wallTrials=0,usedCommon=0;
    U reduced=0,simpler=0;
    U raceSearch=0,raceHit=0,raceNodes=0;
    unique_ptr<Cache> runner;
    Cache* parentCache=nullptr;
    // Advice from the last 96 costly decisions with the same two
    // pawns and side to move. This influences the order of attempts
    // only. Even a unanimous choice still needs a complete search.
    struct Memory {
      Walls w;
      unsigned char a,b,act,pad;
    };
    struct Similar {
        Memory e[96];
        int n=0,idx=0;
        void add(Walls w,int a,int b,int act){
            e[idx++]={w,(unsigned char)a,(unsigned char)b,(unsigned char)act,0};
            n=max(n,idx);if(idx==96)idx=0;
        }
    };
    vector<Similar> model;
    U samples=0,called=0,tried=0,goodHint=0,moreWalls=0,goodWalls=0;
    int classify(const Geo&g,int x,int y,int a,int b,int us,Walls paths,Cells moves,Walls slots){
        auto& m=model[(x*N+y)*2+us];
        if(!m.n)return -1;
        ++called;
        double score[209]{},sum=0;
        int choice=-1,near=99;
        slots=slots&g.free;
        for(int i=0;i<m.n;i++){
            auto& e=m.e[i];int k=e.act;
            if(k>=128?!(moves&sq(k-128)):!slots.has(k))continue;
            int s1=abs(e.a-a)+abs(e.b-b);
            Walls delta{e.w.h^g.placed.h,e.w.v^g.placed.v};
            int diff=delta.size(),bars=(delta&paths).size();
            int d=2*diff+s1+2*bars;
            if(d>near+15||d>50)continue;
            near=min(d,near);
            double f=double(1ull<<(50-d));sum+=f;score[k]+=f;
            if(choice<0||score[k]>score[choice])choice=k;
        }
        if(choice<0||100*score[choice]<opt.similarShare*sum)return -1;
        return choice;
    }
    U replay=0,recovered=0;
    struct Frame{int x,y,a,b,d,us;U first;Walls key;};
    Frame stack[256]{};
    Option opt;
    unique_ptr<ZoneEntry[]> table;
#ifdef VECTOR_BANK
    struct alignas(64) Batch {
#ifdef FIXED_SEVEN
        // Each orientation has 36 possible walls. Pack the first 28
        // vertical bits alongside the horizontal mask. Only lanes passing
        // that test need to check the last eight vertical bits.
        U onH[8],offH[8];
        uint8_t onV[8],offV[8];
        static constexpr U horizontal=(U(1)<<36)-1;
        static inline U pack(Walls p){return p.h|(p.v<<36);}
        static inline uint8_t more(Walls p){return p.v>>28;}
        Walls on(int i)const{return {onH[i]&horizontal,(onH[i]>>36)|(U(onV[i])<<28)};}
        Walls off(int i)const{return {offH[i]&horizontal,(offH[i]>>36)|(U(offV[i])<<28)};}
#else
        U onH[8],offH[8],onV[8],offV[8];
#endif
        int16_t depth[8];
        uint8_t stock[8],action[8];
        unsigned next;
        uint8_t keep[8],ceiling[8];
#ifdef SPREAD
        Cells rivals[8];
#endif
#ifdef JOURNAL
        Link ref[8];
#endif
        Proof get(int i)const{
#ifdef FIXED_SEVEN
            Proof p{on(i),off(i),depth[i],stock[i],action[i]==255?-1:action[i]};
#else
            Proof p{{onH[i],onV[i]},{offH[i],offV[i]},depth[i],stock[i],action[i]==255?-1:action[i]};
#endif
#ifdef JOURNAL
            p.link=ref[i];
#endif
            p.ceiling=ceiling[i];
#ifdef SPREAD
            p.rivals=rivals[i];
#endif
            return p;
        }
        void set(int i,Proof p){
#ifdef FIXED_SEVEN
            onH[i]=pack(p.on);onV[i]=more(p.on);offH[i]=pack(p.off);offV[i]=more(p.off);
#else
            onH[i]=p.on.h;onV[i]=p.on.v;offH[i]=p.off.h;offV[i]=p.off.v;
#endif
            ceiling[i]=p.ceiling;depth[i]=p.t;stock[i]=p.spend;action[i]=p.move<0?255:p.move;
#ifdef SPREAD
            rivals[i]=p.rivals;
#endif
#ifdef JOURNAL
            ref[i]=p.link;
#endif
        }
    };
    vector<Batch> bank;
#else
    vector<Proof> bank;
#endif
    U gains=0,changed=0,tested=0;
    U covered=0,collect=0,passes=0;
    U siblings=0,shifts=0,attempts=0,doubles=0,badPair=0;
#ifdef SPREAD
    U skips=0;
#endif
    U nodes=0,hits=0,general=0,skip=0,races=0,passed=0,noPass=0,wallCount=0,old=0;
    Clock::time_point start=Clock::now();
    U stride;
    int maxStock;
    struct Phase{int stock=-1,ply=-1;};
    Phase seen[81*81*2];
    struct Mark{
        Phase& entry;
        Phase saved;
        Mark(Phase& e,int stock,int ply):entry(e),saved(e){entry={stock,ply};}
        ~Mark(){entry=saved;}
    };
    Cache(Option op,int k):opt(op),stride((U)op.slots*(k+1)),maxStock(k){
#ifndef SPREAD
        if(opt.trimSteps)abort();
#endif
        if(opt.colors){
            for(int y=0;y<N;y++)for(int x=0;x<N;x++){
                int dist=abs(x/W-y/W)+abs(x%W-y%W);
                int active=1-(dist&1);
                aligned[active][y]|=sq(x);
                if(dist>1+active)separated[active][y]|=sq(x);
            }
        }
        if(opt.similar)model.resize(N*N*2);
        if(!op.hints.empty()){
            FILE* src=fopen(op.hints.c_str(),"r");if(!src)throw runtime_error("cannot read hints");
            int m;
            uint32_t code;
            Walls key;
            while((m=fgetc(src))!=EOF){
                ungetc(m,src);
                if(fscanf(src,"%lx %lx %u %d ",&key.h,&key.v,&code,&m)!=4||m<0||m>=128+N)
                    throw runtime_error("invalid hints");
                advice[hash(key,code)]={key,code,m};
            }
            fclose(src);
        }
#ifdef TAPE
        if(!op.avoid.empty()){
            FILE* src=fopen(op.avoid.c_str(),"r");if(!src)throw runtime_error("cannot read exclusions");
            int m;
            uint32_t code;
            Walls key;
            while((m=fgetc(src))!=EOF){
                ungetc(m,src);
                if(fscanf(src,"%lx %lx %u %d ",&key.h,&key.v,&code,&m)!=4||m==0||(m< -200||m>120)||
                    (m>0)==tape::positive||!code||((code-1)>>25))throw runtime_error("bad exclusions");
                int a=((code-1)>>14)&31,b=((code-1)>>19)&31,us=(code-1)>>24;
                indexed[us][a][b]=true;
                exclusions[hash(key,code)]={key,code,m};
            }
            fprintf(stderr,"exclude %zu candidate subgames\n",exclusions.size());
            fclose(src);
        }
#endif
        if(!op.keepHints.empty()){
            usedHints=fopen(op.keepHints.c_str(),"wx");
            if(!usedHints)throw runtime_error("replay hint destination is not a new file");
        }
        if(!op.book.empty()){
            book=fopen(op.book.c_str(),"w");if(!book)throw runtime_error("cannot store hints");
        }
        if(opt.miss)failures.resize(bit(opt.miss));
        table.reset(new ZoneEntry[bit(op.bits)]{});
#ifdef VECTOR_BANK
        opt.slots=(op.slots+7)/8;
        stride=opt.slots*(k+1);
#endif
        // Normally the restricted delay search only needs one value
        // of y. With pawn replies enabled, bucket() allocates more banks.
        bank.resize((opt.narrow>=0?N:N*N)*4*stride);
    }
    ~Cache(){
        if(opt.march)fprintf(stderr,"forward defense %lu/%lu\n",marchFound,marchTried);
        if(opt.fence)fprintf(stderr,"protected %lu/%lu\n",fenceFound,fenceTries);
        if(opt.sprint)fprintf(stderr,"counter-races %lu/%lu cost %lu\n",raceHit,raceSearch,raceNodes);
#ifdef TAPE
        if(!library.empty())fprintf(stderr,"reused %lu prior claims\n",borrowed);
#endif
        if(usedHints&&fclose(usedHints)!=0)abort();
        if(book)fclose(book);
    }
    int home=-1;
    // The defender usually stays home during a restricted search.
    // Once the pawn moves, allocate just the buckets that receive a
    // proof. An absent bucket behaves as an empty one on every read.
    using BankItem=typename decltype(bank)::value_type;
    vector<unique_ptr<BankItem[]>> alternate[81];
    int address(int x,int y){
        if(opt.narrow<0)return x*N+y;
        if(home<0)home=y;
        if(y!=home&&!opt.pivot)abort();
        return x;
    }
    BankItem* bucket(int x,int y,bool us,bool win,int count,bool write=false){
        int pos=address(x,y);
        int start=((pos*2+int(us))*2+int(win))*stride+opt.slots*count;
        if(!opt.pivot||home<0||y==home)return bank.data()+start;
        auto& row=alternate[y];
        if(row.empty()){
            if(!write)return nullptr;
            row.resize(bank.size()/opt.slots);
        }
        auto& part=row[start/opt.slots];
        if(write&&!part)part=make_unique<BankItem[]>(opt.slots);
        return part.get();
    }
    double elapsed()const{return chrono::duration<double>(Clock::now()-start).count();}
#ifdef VECTOR_BANK
    Proof tryBank(Batch* q,Walls s,int d,int left){
        if(!q)return {};
#ifndef PORTABLE_BANK
#ifdef FIXED_SEVEN
        auto h=_mm512_set1_epi64(Batch::pack(s));
#else
        auto h=_mm512_set1_epi64(s.h),v=_mm512_set1_epi64(s.v);
#endif
#endif
        for(int i=0;i<opt.slots;i++){
            const Batch& r=q[i];
            if(!r.depth[0])break;
#ifdef PORTABLE_BANK
            unsigned matches=0;
            for(int j=0;j<8;j++){
#ifdef FIXED_SEVEN
                U e=(Batch::pack(s)&r.offH[j])|(~Batch::pack(s)&r.onH[j]);
#else
                U e=(s.h&r.offH[j])|(~s.h&r.onH[j])|(s.v&r.offV[j])|(~s.v&r.onV[j]);
#endif
                matches|=unsigned(!e)<<j;
            }
#else
            auto failH=_mm512_ternarylogic_epi64(h,_mm512_load_si512(r.offH),_mm512_load_si512(r.onH),0xca);
#ifdef FIXED_SEVEN
            auto fail=failH;
#else
            auto failV=_mm512_ternarylogic_epi64(v,_mm512_load_si512(r.offV),_mm512_load_si512(r.onV),0xca);
            auto fail=_mm512_or_si512(failH,failV);
#endif
            unsigned matches=_mm512_cmpeq_epi64_mask(fail,_mm512_setzero_si512());
#endif
            while(matches){
                int j=countr_zero(matches);
                matches&=matches-1;
#ifdef FIXED_SEVEN
                if((Batch::more(s)&r.offV[j])|(~Batch::more(s)&r.onV[j]))continue;
#endif
                if(r.depth[j]&&r.stock[j]<=left&&r.depth[j]<=(r.depth[j]>0?d:-d)){
                    Proof p=r.get(j);
                    if(!p.fits(s))abort();
                    q[i].keep[j]=1;
                    return p;
                }
            }
        }
        return {};
    }
    void insert(Batch* q,Proof p){
        unsigned index;
        do{
            index=q[0].next;
            if(++q[0].next==unsigned(8*opt.slots))q[0].next=0;
            if(!q[index>>3].keep[index&7])break;
            q[index>>3].keep[index&7]=0;
        }while(true);
        q[index>>3].set(index&7,p);
    }
#else
    Proof tryBank(Proof* q,Walls s,int d,int left){
        if(!q)return {};
        for(int i=0;i<opt.slots;i++){
            auto&p=q[i];
            if(p.t&&p.spend<=left&&p.bound(d)&&p.fits(s)){
                if(i>1)swap(q[i-1],p);
                return q[i>1?i-1:i];
            }
        }
        return {};
    }
    void insert(Proof* q,Proof p){
        if(!opt.slots)return;
#ifdef JOURNAL
        move_backward(q,q+opt.slots-1,q+opt.slots);
#else
        memmove(q+1,q,(opt.slots-1)*sizeof(Proof));
#endif
        q[0]=p;
    }
#endif
    static U hash(Walls a,uint32_t state){
        U q=(a.h*0x9e3779b97f4a7c15ull)^(a.v*0xbf58476d1ce4e5b9ull)^((U)state*0x94d049bb133111ebull);
        return (q^(q>>27))*0x2545f4914f6cdd1dull;
    }
    static Walls step(int x,int y){
        Walls need;
        for(auto v=stepMask[x];v;v&=v-1)need|=across[x][first(v)];
        if(stepMask[x]&sq(y))for(auto v=stepMask[y];v;v&=v-1)need|=across[y][first(v)];
        return need;
    }
    static Walls behind(const Geo&g,int s,int t){
        if(!(g.near(sq(s))&sq(t)))return {};
        int z=2*t-s;
        if(unsigned(z)<unsigned(N)&&(g.near(sq(t))&sq(z)))return across[t][z];
        return {};
    }
    static Proof tookPawn(const Geo&g,Proof p,int s,int t,int z){
        p.move=128+z;
        if(stepMask[s]&sq(z)){
            p.off|=across[s][z];
#ifdef SPREAD
            if(sq(z)&G[!p.yes()])p.rivals=sq(N)-1;
            p.rivals&=~(sq(z)|sq(s)|G[p.yes()]);
#endif
        }else{
#ifdef SPREAD
            p.rivals=0;
#endif
            p.off|=across[s][t]|across[t][z];
            int a=2*t-s;
            if(z!=a&&unsigned(a)<unsigned(N))p.on|=g.placed&across[t][a];
        }
        return p;
    }
    // A detour at the new wall can be cheaper to protect than two
    // complete paths to the goal. Restoring both deleted edges by paths
    // guarantees that the two pre-existing walks can still be followed.
    static Walls certificate(const Geo& h,int i,int x,int y,Proof& proof,bool us,const Path* a=nullptr,const Path* b=nullptr){
        auto have=proof.off;
        Path save1,save2;
        if(!a){save1.set(h,x,0);a=&save1;}
        if(!b){save2.set(h,y,1);b=&save2;}
        const Path& u=*a;
        const Path& v=*b;
        auto best=u.walls|v.walls;
        [[maybe_unused]] bool detour=false;
        for(int orient=0;orient<2;orient++){
            int length=i<64?1:W,acrossStep=i<64?W:1;
            int a=first(cut[i]),b=a+length;
            if(orient){swap(a,b);length=-length;}
            int c=b+length;
            if(unsigned(c)>=unsigned(N)||unsigned(c+acrossStep)>=unsigned(N))continue;
            int q=a+acrossStep,r=b+acrossStep,t=c+acrossStep;
            if(!(h.near(sq(a))&sq(b))||!(h.near(sq(b))&sq(c))||
               !(h.near(sq(c))&sq(t))||!(h.near(sq(t))&sq(r))||!(h.near(sq(r))&sq(q)))continue;
            auto alt=across[a][b]|across[b][c]|across[c][t]|across[t][r]|across[r][q];
            if((alt-have).size()<(best-have).size()){best=alt;detour=true;}
        }
#ifdef SPREAD
        if(!detour){
            const auto& route=us?v:u;
            Cells reach=0;
            for(int j=0;j<route.len;j++)reach|=sq(route.cells[j]);
            proof.rivals&=reach;
        }
#endif
        return best;
    }
    static Cells unpack(U slots){
#if defined(__BMI2__)
        U low=U(edge[1]);
#ifdef FIXED_SEVEN
        return _pdep_u64(slots,low);
#else
        auto h=U(edge[1]>>64);
        return Cells(_pdep_u64(slots,low))|(Cells(_pdep_u64(slots>>popcount(low),h))<<64);
#endif
#else
        Cells out=0;
        U mask=bit(W-1)-1;
        for(int row=0;row<H-1;row++){
            out|=Cells(slots&mask)<<(W*row);
            slots>>=W-1;
        }
        return out;
#endif
    }
    static bool shortest(const Geo& h,int x,Cells target,int budget,Walls& have,bool weighted=true){
        if(!budget)return false;
        // Count newly exposed wall slots along a path. Edges have cost
        // zero, one or two. Resolve all zero-cost steps at each distance.
        auto w=full-have;
        auto a=unpack(w.h),c=unpack(w.v);
        Geo zero,one,two;
        zero.d=h.d&~(a|(a<<1));zero.r=h.r&~(c|(c<<W));
        two.d=weighted?h.d&a&(a<<1):0;two.r=weighted?h.r&c&(c<<W):0;
        one.d=h.d&~(zero.d|two.d);one.r=h.r&~(zero.r|two.r);
        Cells reach[256],prev=0,older=0;
        int offset[170],n=0;
        Cells goal=sq(x);
        for(int cost=0;cost<budget;cost++){
            Cells seq=cost?prev|one.near(prev)|two.near(older):target;
            offset[cost]=n;
            for(;;){
                reach[n++]=seq;
                if(seq&goal){
                    int j=n-1;
                    while(!(goal&target)){
                        int u=first(goal);
                        while(j>offset[cost]&&(reach[j-1]&goal))--j;
                        Cells other;
                        if(j>offset[cost])other=zero.near(goal)&reach[--j];
                        else{
                            if(!cost)abort();
                            other=one.near(goal)&reach[j-1];
                            if(other)--j;
                            else{
                                if(cost<=1)abort();
                                --cost;
                                j=offset[cost]-1;
                                other=two.near(goal)&reach[j];
                            }
                            --cost;
                        }
                        if(!other)abort();
                        int v=first(other);
                        have|=across[u][v];goal=sq(v);
                    }
                    return true;
                }
                auto more=seq|zero.near(seq);
                if(seq==more)break;
                seq=more;
            }
            if(seq==prev&&seq==older)return false;
            older=prev;prev=seq;
        }
        return false;
    }
    // Prefer paths reusing edges that the child already protects. Either
    // both goal paths or a detour for each deleted edge is sufficient.
    Walls strong(const Geo& h,int i,int x,int y,Proof& proof,bool us,const Path* a=nullptr,const Path* b=nullptr){
        auto base=proof.off;
        if(opt.exclude)base|=excluded(proof.on);
        proof.off=base;
        Walls result=certificate(h,i,x,y,proof,us,a,b);
        int score=(result-base).size(),initial=score;
        if(score<2)return result;
        ++tested;
        int d=i<64?1:W,v=i<64?W:1;
        int u=first(cut[i]);
        auto same=[&](int a,int b){return bool(h.near(sq(a))&sq(b));};
        auto bend=[&](int c,int d,Walls& keep){
            int z=c+d;
            if(unsigned(z)>=unsigned(N)||unsigned(z+v)>=unsigned(N))return false;
            if(!same(c,z)||!same(z,z+v)||!same(z+v,c+v))return false;
            keep|=across[c][z]|across[z][z+v]|across[z+v][c+v];
            return true;
        };
        auto offer=[&](Walls w,bool direct){
            int cost=(w-base).size();
            if(cost<score){
                result=w;score=cost;
#ifdef SPREAD
                if(direct)proof.rivals=0;
#endif
            }
        };
        if(opt.bridge&1){
            Walls w;
            if(bend(u,-d,w)&&bend(u+d,d,w))offer(w,false);
        }
        if((opt.bridge&2)&&score>=2){
            Walls w=base;
            if(shortest(h,x,G[0],score,w)&&shortest(h,y,G[1],score-(w-base).size(),w))offer(w,true);
        }
        if((opt.bridge&4)&&score>=2){
            Walls w=base;
            if(shortest(h,u,sq(u+v),score,w)&&shortest(h,u+d,sq(u+d+v),score-(w-base).size(),w))offer(w,false);
        }
        if((opt.bridge&8)&&score>=2){
            Walls w=base;
            if(shortest(h,y,G[1],score,w,false)&&shortest(h,x,G[0],score-(w-base).size(),w,false))offer(w,true);
        }
        changed+=score<initial;gains+=initial-score;
        return result;
    }
    struct Candidate{int i,score;};
    void orderDelays(const Geo&g,int x,int y,int b,const Path&q,Candidate* candidates,int count){
        // Optional shallow lookahead estimates the best second wall
        // after a first obstruction. It changes only the search order.
        if(opt.advance&&b>=opt.advance&&count>1){
            // Compute up to two further obstructions, discounting the
            // projected effect. No estimate here can close a node.
            int inspect=min(count,opt.select);
            for(int i=0;i<inspect;i++)
                for(int j=i+1;j<count;j++)if(candidates[j].score>candidates[i].score)swap(candidates[i],candidates[j]);
            int best=candidates[0].score/128;
            auto future=[&](const Geo& v,int pos,int base){
                Path p;p.set(v,pos,0);
                ++probes;
                auto cand=p.walls&v.free;
                int high=p.len,other=p.len;
                Candidate second[128];int n=0;
                while(cand){
                    int i=cand.take();
                    auto more=v.add(i);
                    int far=more.dist(pos,0);
                    if(far==255||(far<p.len+1&&!(opt.plan&32))||more.dist(y,1)==255)continue;
                    second[n++]={i,far};
                    if(far>high)other=high,high=far;else if(far>other)other=far;
                }
                int score=220*(high-base);
                if(opt.plan&16)score-=100*(high-other);
                if(b<opt.threshold||!n||!(opt.plan&3))return score;
                Candidate top[4]{};int used=0;
                for(int j=0;j<min(n,opt.inspect);j++){
                    for(int k=j+1;k<n;k++)if(second[k].score>second[j].score)swap(second[k],second[j]);
                    if(second[j].score<high&&!(opt.plan&2))break;
                    top[used++]=second[j];
                }
                int best=0;
                for(int j=0;j<used;j++){
                    ++extraLook;
                    auto h=v.add(top[j].i);
                    Path path;path.set(h,pos,0);
                    auto closes=h.free&path.walls;
                    while(closes){
                        auto r=h.add(closes.take());
                        int far=r.dist(pos,0);
                        if(far==255||far-high<=best||r.dist(y,1)==255)continue;
                        best=far-high;
                    }
                }
                if(opt.plan&128)best=min(3,best);
                return score+best*opt.mix;
            };
            for(int j=0;j<count;j++){
                int i=candidates[j].i,score=candidates[j].score;
                int delay=(score+96)/128;
                if(j>=inspect||(!(opt.plan&8)&&delay<best)){
                    candidates[j].score=score*16;
                    continue;
                }
                auto v=g.add(i);
                int len=q.len+delay;
                int val=0;
                if((opt.plan&4)&&b>=opt.threshold){
                    val=100000;
                    for(auto z=v.near(sq(x));z;z&=z-1){
                        auto t=first(z);
                        if(v.dist(t,0)<=len-1)val=min(val,future(v,t,len-1));
                    }
                    if(val==100000)val=0;
                }else val=future(v,x,len);
                candidates[j].score=score*16+val*((opt.plan&64)?4:1);
            }
        }
    }
    static Cells route(const Geo&g,const Path&p,int side,bool land=false,int* allowance=nullptr){
        if(allowance)*allowance=0;
        Cells after=G[1-side],after2=G[1-side];
        for(int i=p.len-1;i>=0;--i){
            int x=p.cells[i],u=p.cells[i+1];
            Cells bad=after&~sq(u);
            if(i+2>p.len){
                if(!land)bad|=sq(u);
            }else if(after2&sq(u))bad|=sq(u);
            else{
                int v=p.cells[i+2];
                int straight=2*u-x;
                if(v!=straight&&unsigned(straight)<unsigned(N)&&(g.near(sq(u))&sq(straight))){
                    // A jump may force the runner past the desired bend.
                    // The other pawn must leave the bend on its next move.
                    // Step back onto it and resume the prescribed path.
                    if(!allowance)bad|=sq(u);
                    else if(!(G[side]&sq(straight))){
                        auto reply=g.near(sq(u))&~sq(straight);
                        reply|=g.near(sq(straight))&~sq(u);
                        if(after&reply)bad|=sq(u);
                        else ++*allowance;
                    }
                }
            }
            if(!i)return ~bad;
            after2=after;
            auto near=g.near(sq(x));
            after=G[1-side]|g.near(bad&~sq(x))|((near&bad)?near:0);
        }
        return false;
    }
    // Distances only decrease as walls are removed. A threshold witnessed
    // by a smaller set of obstacles can be re-used on unrelated boards.
    static Walls support(Geo g,int x,int side,int threshold,int* strength=nullptr){
        Walls ans=g.placed;
        while(g.placed){
            int i=g.placed.take();
            auto& line=i<64?g.d:g.r;
            line|=cut[i];
            int d=g.dist(x,side);
            if(d>=threshold){
                ans=ans-one(i);
                if(strength)*strength=d;
            }else line&=~cut[i];
        }
        return ans;
    }
    static Walls excluded(Walls placed){
        Walls impossible{},w=placed;
        while(w)impossible|=conflict[w.take()];
        return impossible-placed;
    }
    static Walls flip(Walls v){
        Walls m;
        while(v)m|=one(wallM[v.take()]);
        return m;
    }
    static Proof flip(Proof p){
        p.on=flip(p.on);p.off=flip(p.off);
#ifdef SPREAD
        p.rivals=0;
#endif
        if(p.move>=0)p.move=p.move>=128?128+mx[p.move-128]:wallM[p.move];
        return p;
    }
#ifdef TAPE
    // A prior proof is a sequence of ordinary claims, never an axiom.
    // Copy every record to the new proof with fresh, live reference slots.
    // The usual checker verifies all imports and all further inferences.
    struct PriorRow{ vector<Proof> lemmas; int most=0; };
    vector<PriorRow> library;
    U retained=0,borrowed=0;
    void includeProof(const string& file,bool p2,unsigned weight,bool more=false){
        auto require=[](bool ok){
            if(!ok){fprintf(stderr,"invalid input to --include-proof\n");exit(2);}
        };
        FILE* input=file=="-"?stdin:fopen(file.c_str(),"rb");
        require(input!=nullptr);
        char header[2048];
        require(fgets(header,sizeof header,input)&&strchr(header,'\n'));
        istringstream head(header);
        string version,extra;
        int w,h,k,side,d,length=0;
#ifdef SPREAD
        string bare="QP6",line="QP7";
#else
        string bare="QP4",line="QP5";
#endif
        require((head>>version>>w>>h>>k>>side>>d)&&(version==bare||version==line)
            &&w==W&&h==H&&k>=0&&k<=maxStock&&side==1+p2&&d>0&&d<=120);
        if(version==line)require((head>>length)&&length>=1&&length<=240);
        auto action=[](int i){
            return i>=0&&i<128+N&&(i>=128||i%64<M);
        };
        for(int i=0,m;i<length;i++)require((head>>m)&&action(m));
        require(!(head>>extra));
        auto get=[&](int count){
            U value=0;
            for(int j=0;j<count;j++){
                int v=getc_unlocked(input);
                require(v!=EOF);
                value|=U(v)<<(8*j);
            }
            return value;
        };
        if(library.empty())library.resize(2*N*N);
        struct Saved{Proof p;unsigned volume;int x,y,u;};
        deque<Saved> slots(1);
        auto store=[&](int x,int y,int u,Proof p,bool root){
            auto& row=library[2*(x*N+y)+u];
            if(row.lemmas.size()>=256&&!root)return;
            row.most=max(row.most,int(p.ceiling));
            row.lemmas.push_back(move(p));
            ++retained;
        };
        auto keep=[&](const Saved& s,bool root){
            store(s.x,s.y,s.u,s.p,root);
            auto v=flip(s.p);
            if(s.x==mx[s.x]&&s.y==mx[s.y]&&v.on==s.p.on&&v.off==s.p.off)return;
            Edges refs;
            refs.emplace_back(255,move(v.link));
            v.link=saveRecord(Record{mx[s.x],mx[s.y],s.u,v.t,v.spend,v.ceiling,
                                     v.on,v.off,-2,move(refs),{}});
            store(mx[s.x],mx[s.y],s.u,move(v),root);
        };
        U count=0,previous=retained;
        for(;;){
            uint32_t slot=get(4);
            if(!slot){
                uint32_t last=get(4);
                require(last>0&&last<slots.size()&&get(8)==count);
                if(!more)require(fgetc(input)==EOF&&!ferror(input));
                keep(slots[last],true);
                break;
            }
            require(slot<=slots.size()&&slot<=tape::limit);
            Record q{};
            q.x=get(1);q.y=get(1);q.turn=get(1);q.t=int8_t(get(1));
            q.r=get(1);q.c=get(1);q.move=int16_t(get(2));
            q.on={get(8),get(8)};q.off={get(8),get(8)};
            require(q.x<N&&q.y<N&&q.x!=q.y&&q.turn<=1&&q.t&&abs(q.t)<=120
                  &&(q.t>0)==tape::positive&&max(q.r,q.c)<=k
                  &&(q.move<0||action(q.move))&&!((q.on|q.off)-full)&&!(q.on&q.off));
            Proof p{q.on,q.off,q.t,q.r,q.move};
            p.ceiling=q.c;
#ifdef SPREAD
            U low=get(8),high=get(3);
#ifdef FIXED_SEVEN
            require(!high);
            q.rivals=low;
#else
            q.rivals=Cells(low)|(Cells(high)<<64);
#endif
            require(!(q.rivals>>N));
            p.rivals=q.rivals;
#endif
            int n=get(1);
            q.next.reserve(n);
            U volume=1;
            for(int j=0;j<n;++j){
                int m=get(1);
                uint32_t ref=get(4);
                require(ref&&ref<slots.size()&&slot!=ref);
                q.next.emplace_back(m,slots[ref].p.link);
                volume+=slots[ref].volume;
            }
            int len=get(1);
            require(len<=81);
            q.route.resize(len);
            for(auto& step:q.route){step=get(1);require(step<N);}
            Saved s{move(p),unsigned(min<U>(UINT32_MAX,volume)),q.x,q.y,q.turn};
            s.p.link=saveRecord(move(q));
            if(slot==slots.size())slots.push_back(move(s));else slots[slot]=move(s);
            if(weight&&volume>=weight)keep(slots[slot],false);
            ++count;
        }
        // Release these references in a fixed order. The order our deque
        // destroys its elements in depends on the ABI, the standard library
        // and the size of Cells. That changes which slot gets reused next.
        // Match the numbering of existing 7x7 tapes with explicit blocks.
#ifdef SPREAD
        constexpr size_t block=6;
#else
        constexpr size_t block=7;
#endif
        size_t first=min(slots.size(),block);
        size_t end=max(first,slots.size()/block*block);
        for(size_t j=first;j<end;++j)slots[j].p.link=Link{};
        for(size_t j=0;j<first;++j)slots[j].p.link=Link{};
        for(size_t j=end;j<slots.size();++j)slots[j].p.link=Link{};
        if(input!=stdin)require(fclose(input)==0);
        fprintf(stderr,"included %lu records retaining %lu claims\n",count,retained-previous);
    }
#endif
    template<bool us>
    Proof go(const Geo&g,int x,int y,int a,int b,int d,int ply=0,int last=-1,int deviations=-1,int suggestion=-1,const Path* own=nullptr,const Path* enemy=nullptr,int earlier=-1){
        using namespace inventory;
        if(deviations<0)deviations=opt.narrow;
        if(opt.limit&&nodes>=opt.limit)throw Stop{};
        auto startNode=++nodes;
        if((nodes&((1ULL<<27)-1))==0)fprintf(stderr,"nodes %lu hits %lu general %lu time %.2fs\n",nodes,hits,general,elapsed());
        if(opt.log){
            if(ply>=256)abort();
            stack[ply]={x,y,a,b,d,int(us),startNode,g.placed};
            if(!(nodes&((1ULL<<27)-1))){
                for(int j=0;j<=ply;++j){
                    auto &[x,y,a,b,d,u,from,key]=stack[j];
                    if(j<7||nodes-from>=(1u<<24))
                        fprintf(stderr,"branch %d %d %d %d %d %d %d %lu %lx %lx\n",j,x,y,a,b,d,u,nodes-from,key.h,key.v);
                }
            }
        }
        int s=us?x:y,t=us?y:x;
        if(opt.preempt){
            if(ply>=255)abort();
            if(us)critical[ply]=-1;
        }
        auto ceiling=[&](const Proof& p){
            if(opt.cap&&p.ceiling>=maxStock)return maxStock;
            return p.yes()?b:a;
        };
#ifdef JOURNAL
        Edges links;
        vector<int> path;
        auto record=[&](Proof p){
            if(p.link){links.clear();links.emplace_back(p.move,move(p.link));}
            else if(p.yes()==us)links.clear();
            Record r{x,y,int(us),max(-120,p.t),p.spend,ceiling(p),p.on,p.off,p.move,move(links),move(path)};
#ifdef SPREAD
            r.rivals=p.rivals;
#endif
#ifdef TAPE
            bool report=questions&&p.need==65535&&questions->observe(r);
#endif
            p.link=saveRecord(move(r));
#ifdef TAPE
            if(report)tape::commit(p.link.id);
#endif
            return p;
        };
#else
        auto record=[](const Proof& p){return p;};
#endif
        Cells moves=g.moves(s,t);
        if(moves&G[!us]){
            int z=first(moves&G[!us]);
            return record(tookPawn(g,{{},{},us?1:-200},s,t,z));
        }
        if(us&&d==1)return record({g.placed&step(s,t),behind(g,s,t),-1});
        uint32_t state=1+x+(y<<7)+(a<<14)+(b<<19)+(us<<24);
        auto lookup=[&](Walls w,uint32_t code){
            if(parentCache&&(opt.pool&2))
                return &parentCache->table[hash(w,code)>>(64-parentCache->opt.bits)];
            return &table[hash(w,code)>>(64-opt.bits)];
        };
        auto* tt=lookup(g.placed,state);
        int hint=-1;
        if(tt->state==state&&tt->key==g.placed){
            if(tt->proof.bound(d)){hits++;return tt->proof;}
            hint=tt->proof.move;
        }
        if(parentCache&&(opt.pool&4)&&parentCache->opt.slots&&parentCache->home==y){
            auto p=parentCache->tryBank(parentCache->bucket(x,y,us,false,a),g.placed,d,b);
            if(p.t){general++;return p;}
        }
        if(opt.slots){
            auto findProof=[&](bool win){
                int c=win?b:a,r=win?a:b;
                if(opt.cap&&c<maxStock&&opt.narrow>=0){
                    auto p=tryBank(bucket(x,y,us,win,maxStock),g.placed,d,r);
                    if(p.t)return p;
                }
                auto p=tryBank(bucket(x,y,us,win,c),g.placed,d,r);
                if(!p.t&&opt.cap&&c<maxStock&&opt.narrow<0)
                    p=tryBank(bucket(x,y,us,win,maxStock),g.placed,d,r);
                return p;
            };
            auto p=findProof(us);
            if(!p.t)p=findProof(!us);
            if(p.t){general++;return p;}
        }
#ifdef TAPE
        if(!library.empty()){
            const auto& row=library[(x*N+y)*2+us];
            int loser=tape::positive?b:a,winner=tape::positive?a:b;
            if(row.most>=loser)for(const auto& p:row.lemmas){
                if(p.ceiling>=loser&&p.spend<=winner&&p.bound(d)&&p.fits(g.placed)){
                    ++borrowed;
                    if(opt.log&&ply<5)fprintf(stderr,"imported ply %d at %d %d %d %d %d %lx %lx t %d\n",
                        ply,x,y,a,b,d,g.placed.h,g.placed.v,p.t);
                    return p;
                }
            }
        }
        // This is a one-sided proof search. A listed position may be
        // abandoned when trying to establish the requested sign. It
        // cannot be used in a proof and has no tape slot. An incorrect
        // exclusion could prevent proof discovery, never certify a root.
        if(indexed[us][a][b]){
            auto it=exclusions.find(hash(g.placed,state));
            if(it!=exclusions.end()&&it->second.state==state&&it->second.key==g.placed){
                int bound=it->second.move;
                if((bound>0&&bound<=d)||(bound<0&&-bound>=d)){
                    if(opt.log&&ply<=3)fprintf(stderr,"excluded ply %d at %d %d %d %d %d %lx %lx t %d\n",ply,x,y,a,b,d,g.placed.h,g.placed.v,bound);
                    ++avoidHits;
                    Proof omitted{g.placed,full-g.placed,bound,bound>0?a:b};
                    omitted.ceiling=bound>0?b:a;
#ifdef SPREAD
                    omitted.rivals=sq(bound>0?y:x);
#endif
                    return omitted;
                }
            }
        }
#endif
        if(opt.sub&&last>=0){
            auto prev=g.placed-one(last);
            auto* prior=lookup(prev,state);
            if(prior->state==state&&prior->key==prev){
                auto p=prior->proof;
                if(p.bound(d)&&!p.off.has(last)){old++;return p;}
                if(hint<0)hint=p.move;
            }
        }
        // At an earlier attack turn, we first tried charging a wall
        // without placing it. Revisit that prior line after further
        // moves by deleting just this wall in the table key. Time,
        // inventories and turn still have to match. A previous proof
        // that excludes the extra wall can suggest a move only.
        if(earlier>=0&&earlier!=last){
            if(!g.placed.has(earlier))abort();
            ++probed;
            auto prev=g.placed-one(earlier);
            auto* prior=lookup(prev,state);
            if(prior->state==state&&prior->key==prev&&prior->proof.bound(d)){
                auto& p=prior->proof;
                if(p.fits(g.placed)){++inherited;return p;}
                if(hint<0&&p.yes()==us)hint=p.move;
            }
        }
        if(opt.allPrior){
            if(ply>=255)abort();
            // Probe the earlier branches with selected pending walls
            // removed. Reuse an answer only under the full proof guard.
            Walls all=virtuals[ply];
            virtuals[ply+1]=all;
            auto check=[&](Walls drop)->Proof {
                ++extraProbes;
                auto prev=g.placed-drop;
                auto* prior=lookup(prev,state);
                if(prior->state==state&&prior->key==prev&&prior->proof.bound(d)){
                    auto& p=prior->proof;
                    if(p.fits(g.placed)){++extraSuccess;return p;}
                    if(p.yes()==us&&hint<0){hint=p.move;++extraAdvice;}
                }
                return {};
            };
            if((opt.allPrior&1)&&all.size()>1){
                auto p=check(all);if(p.t)return p;
            }
            if(opt.allPrior&2){
                for(auto w=all;w;){
                    int j=w.take();if(j==earlier||j==last)continue;
                    auto p=check(one(j));if(p.t)return p;
                }
            }
            if((opt.allPrior&4)&&all.size()>2){
                for(auto w=all;w;){
                    int j=w.take();
                    auto p=check(all-one(j));if(p.t)return p;
                }
            }
            if((opt.allPrior&8)&&earlier>=0&&all.size()>3){
                for(auto w=all;w;){
                    int j=w.take();if(j==earlier)continue;
                    auto p=check(one(earlier)|one(j));if(p.t)return p;
                }
            }
        }
        if(opt.reflect&&a+b>=maxStock&&ply<8){
            auto other=flip(g.placed);
            auto code=state+mx[x]-x+128*(mx[y]-y);
            auto *p=lookup(other,code);
            if(p->state==code&&p->key==other&&p->proof.bound(d)){
                hits++;
                auto v=flip(p->proof);
#ifdef JOURNAL
                Edges prior;
                prior.emplace_back(255,move(v.link));
                v.link=saveRecord(Record{x,y,int(us),max(-120,v.t),v.spend,ceiling(v),v.on,v.off,-2,move(prior),{}});
#endif
                return v;
            }
        }
        Mark trace(seen[(x*N+y)*2+us],phase(a,b),ply);
        // An unsuccessful restricted defense is only an ordering signal.
        // On a cache hit abandon the attempt without recording a claim.
        if(!us&&deviations>=0&&opt.miss){
            auto& e=failures[hash(g.placed,state)>>(64-opt.miss)];
            if(e.state==state&&e.key==g.placed&&e.d<=d&&e.dev>=deviations){
                ++avoided;return {};
            }
        }
        if(opt.loop&&trace.saved.stock==phase(a,b)){
            Proof repeat{{},{},-200};
#if defined(INDEFINITE) || defined(CYCLE_BOUND)
            // A repetition is a hypothesis, never a proven leaf. The
            // checker must find an actual game step closing this debt.
            repeat.on=g.placed;repeat.off=full-g.placed;
            repeat.spend=b;
            repeat.link=saveRecord(Record{x,y,int(us),-120,b,a,g.placed,full-g.placed,-110,{},{}});
#endif
            repeat.need=trace.saved.ply;
            repeat.ceiling=a;
            return repeat;
        }
        auto finish=[&](Proof p){
            // P2 cannot have a leftover single-use credit before P1 acts.
            if(mode==2&&us!=second&&p.yes()==second)p.spend=(p.spend+1)&~1;
            if(!p.fits(g.placed)||!p.bound(d)||p.spend>(p.yes()?a:b))abort();
            if(p.need!=65535){
#ifdef SPREAD
                p.rivals=0;
#endif
                if(p.yes()||p.need>ply)abort();
                if(p.need<ply){
                    // When a large cyclic query is still conditional, retry
                    // without loop cutoffs so its result is reusable.
                    if(opt.escape&&opt.loop&&nodes-startNode>=U(opt.escape)){
                        ++recovered;opt.loop=false;
                        Proof r=go<us>(g,x,y,a,b,d,ply,last,deviations);
                        opt.loop=true;return r;
                    }
#if defined(INDEFINITE) || defined(CYCLE_BOUND)
                    // Conditional premises still need complete evidence.
                    // They will not be cached until the cycle closes.
                    return record(p);
#else
                    return p;
#endif
                }
                // The proof may lead back to this same position, using
                // only pawn moves. A strictly shorter win would then be
                // necessary, closing the induction on remaining turns.
                p.need=65535;
            }
            auto cost=nodes-startNode;
            if(opt.log&&(cost>=2000000||ply<=3))
                fprintf(stderr,"closed %d %d %d %d %d %d %d %lu %lx %lx %d %d %d %lx %lx %lx %lx\n",
                  ply,x,y,a,b,d,int(us),cost,g.placed.h,g.placed.v,p.t,p.move,p.spend,p.on.h,p.on.v,p.off.h,p.off.v);
            if(book&&cost>=opt.price&&p.move>=0&&p.yes()==us)
                fprintf(book,"%lx %lx %u %d\n",g.placed.h,g.placed.v,state,p.move);
            if(opt.cap&&p.ceiling<(p.yes()?b:a))abort();
            if(mode)p.ceiling=ceiling(p);
            if(!opt.remove)p.on=g.placed;
            if(opt.exclude)p.off=p.off-excluded(p.on);
#ifdef SPREAD
            p.rivals&=(sq(N)-1)&~G[p.yes()]&~sq(p.yes()?x:y);
            p.rivals|=sq(p.yes()?y:x);
#endif
            if(opt.similar&&cost>=U(opt.rememberCost)&&p.yes()==us&&p.move>=0&&min(a,b)>=opt.similarStock){
               model[(x*N+y)*2+us].add(g.placed,a,b,p.move);++samples;
            }
            p=record(p);
            if(parentCache&&(opt.pool&8)&&parentCache->opt.slots&&parentCache->home==y&&p.t<0){
                parentCache->insert(parentCache->bucket(x,y,us,false,ceiling(p),true),p);
            }
            if(opt.slots)insert(bucket(x,y,us,p.yes(),ceiling(p),true),p);
            if(cost<tt->cost/4&&(tt->state!=state||tt->key!=g.placed))tt->cost-=tt->cost/16+1;
            else{
                if(tt->state==state&&tt->key==g.placed){
                    if(tt->proof.yes()!=p.yes()&&tt->proof.t+p.t<=0)abort();
                    cost=max(cost,U(tt->cost));
                }
                *tt={g.placed,state,(uint32_t)min<U>(cost+1,UINT32_MAX),p};
            }
            return p;
        };
        // Deleting edges cannot improve a shortest route. Our fixed tie
        // rule picks one preferred sequence of edges. If that sequence
        // survives a wall, its length and endpoints are still valid.
        Path myPath,enemyPath;
        if(!own){myPath.set(g,s,!us);own=&myPath;loaded++;}
        else ++preloaded;
        const Path& p=*own;
        if(p.len==255)abort();
        auto other=[&]()->const Path&{
            if(!enemy){enemyPath.set(g,t,us);enemy=&enemyPath;}
            return *enemy;
        };
        auto delayed=[&](int length,int bonus,Walls protect=Walls{},Cells colors=0){
            auto on=g.placed;
            if(opt.trim)on=support(g,x,0,d+bonus,&length);
            Proof r{on,protect,bonus-length,0,colors?-100:-1};
#ifdef SPREAD
            Geo test;
            if(on==g.placed)test=g;
            else{auto w=on;while(w)test=test.add(w.take());}
            Cells reach=G[0];
            for(int j=1;j<length;j++)reach|=test.near(reach);
            r.rivals=~reach;
            if(colors)r.rivals&=colors;
#endif
            return finish(r);
        };
        if(us&&opt.lower&&p.len>d+1)return delayed(p.len,2);
        if(opt.defend&&(sq(y)&G[0])&&(g.near(sq(y))&G[0])){
            int dist=us?p.len:((opt.relay&8)?other().len:g.dist(x,0));
            if(dist>d){
                auto edge=across[y][first(g.near(sq(y))&G[0])];
                if(opt.trim&&dist>d+1)return delayed(dist,2);
                return delayed(dist,1,edge);
            }
        }
        if((opt.colors&(us?1:2))&&(sq(x)&aligned[us][y])){
            int dist=us?p.len:((opt.relay&8)?other().len:g.dist(x,0));
            if(dist>d+1)return delayed(dist,2);
            if(dist>d){
                auto safe=separated[us][y];
                if(safe&sq(x)){
                    ++savedColor;
                    return delayed(dist,1,{},safe);
                }
                auto v=g.near(sq(y));
                if((opt.colors&4)&&v&&(v&(v-1))){
                    ++savedOpen;
                    auto guard=across[y][first(v)]|across[y][first(v&(v-1))];
                    return delayed(dist,1,guard,aligned[us][y]);
                }
            }
        }
        // A wall-free defender can avoid every through-jump on
        // a shortest route by shuttling clear of all such routes.
        if((opt.refuge&(us?1:2))&&d>=2&&(us?p.len:other().len)==d+1){
            ++refugeTry;
            auto on=g.placed;
            if(opt.refuge&8)on=support(g,x,0,d+1);
            Geo lite;
            for(auto w=on;w;)lite=lite.add(w.take());
            auto avoid=[&](int v){
                if(G[0]&sq(v))return (sq(N)-1)&~sq(v);
                int budget=d+1-lite.dist(v,0);
                Cells region=sq(v);
                for(int j=0;j<budget;j++)region|=lite.near(region);
                return ~region;
            };
            auto avoidHome=avoid(y);
            auto initial=avoidHome;
            if(opt.refuge&4)initial|=us?~stepMask[y]:~Cells(0);
            if(initial&sq(x))for(auto near=g.near(sq(y));near;near&=near-1){
                int z=first(near);
                Cells clear=avoid(z)&initial;
                if(!(clear&sq(x)))continue;
                int v=-1;
                if(avoidHome&sq(x)){v=y;clear&=avoidHome;}
                else if(opt.refuge&4){
                    for(auto more=g.near(sq(z))&~sq(y);more;more&=more-1){
                        int t=first(more);
                        auto safe=avoid(t);
                        if(safe&sq(x)){v=t;clear&=safe;break;}
                    }
                }
                if(v<0)continue;
                ++refugeGood;
                Proof r{on,across[y][z]|across[z][v],-d,0,-101};
#ifdef SPREAD
                Cells reach=G[0];
                for(int j=0;j<d;j++)reach|=lite.near(reach);
                r.rivals=clear&~reach;
#endif
                return finish(r);
            }
        }
        if((us?(!b&&p.len<=d):!a)){
            auto possible=route(Geo{},p,!us);
            bool easy=bool(possible&sq(t));
            if(!easy)possible=route(g,p,!us);
            bool extended=false;
            Walls protect;
            int extra=0;
            if(opt.bounce&&!(possible&sq(t))){
                auto u=p.cells[p.len];
                auto edges=g.near(sq(u))&G[!us];
                if((opt.bounce&1)&&edges)protect=across[u][first(edges)];
                auto relaxed=[&](const Geo& board){
                    auto safe=route(board,p,!us,bool(protect),(opt.bounce&2)?&extra:nullptr);
                    if(us&&p.len+extra>d)return Cells(0);
                    return safe;
                };
                possible=relaxed(Geo{});
                easy=bool(possible&sq(t));
                if(!easy)possible=relaxed(g);
                if(possible&sq(t)){++moreRoutes;landed+=bool(protect);extended=true;}
            }
            if(possible&sq(t)){
                int z=p.cells[1]==t?p.cells[2]:p.cells[1];
#ifdef JOURNAL
                path.assign(p.cells,p.cells+p.len+1);
#endif
                races++;
                Proof fast{easy?Walls{}:g.placed,p.walls|protect,us?p.len+extra:-200,0,z+128};
                // Keep only blockers needed for the opposing race. The
                // fixed route itself stays open in every permitted layout.
                if(opt.trimRoutes&&!easy){
                    Geo h=g;
                    auto remove=fast.on;
                    while(remove){
                        int i=remove.take();
                        auto& line=i<64?h.d:h.r;
                        line|=cut[i];
                        int cost=0;
                        auto relaxed=route(h,p,!us,bool(protect),extended&&(opt.bounce&2)?&cost:nullptr);
                        if((!us||p.len+cost<=d)&&(relaxed&sq(t))){
                            fast.on=fast.on-one(i);possible=relaxed;++reduced;if(us)fast.t=p.len+cost;
                        }
                        else line&=~cut[i];
                    }
                }
                fast.ceiling=0;
#ifdef SPREAD
                fast.rivals=possible;
#endif
                return finish(fast);
            }
        }
        Walls keepStep=g.placed&step(s,t);
#ifdef SPREAD
        Cells original=moves;
#endif
        Proof all{opt.trimSteps?Walls{}:keepStep,behind(g,s,t),us?-200:0};
        if(!(us?a:b))all.ceiling=0;
        int common=-1,plan=-1;
        bool fuse=(opt.fuse&(us?1:2))&&(us?a:b)==1&&(us?b:a)>0&&d>=3&&deviations<0&&
                  !(stepMask[s]&sq(t));
#ifdef SPREAD
        // An adversary on a different square may use some of the same
        // replies. Track the union of covered pawn landings and intersection
        // of squares at which all the wall replies have been proved.
        Cells coverage=0,wallSet=sq(N)-1;
#endif
        // Carry over a wall that answered another option at this node.
        // The child's complete proof is still required.
        int follow=-1,fromStep=-1,principal=-1;
        bool passedHere=false;
        auto good=[](int m){return m>=0&&m<128;};
        auto pawn=[&](int z){
            Proof r=go<!us>(g,us?z:x,us?y:z,newA(us,a,false),newB(us,b,false),d-us,ply+1,last,deviations,(opt.rebut&8)?fromStep:-1,(opt.relay&4)?enemy:nullptr,nullptr,earlier);
            if(!r.t)return r;
            if(us)r.t+=r.yes()?1:-1;
            if(r.yes()==us)return tookPawn(g,r,s,t,z);
            if(fuse){
                if(!good(r.move)||(plan!=-1&&plan!=r.move))plan=-2;
                else plan=r.move;
            }
            if(good(r.move)){
                fromStep=r.move;
                if(opt.rebut&4)follow=r.move;
            }
#ifdef SPREAD
            coverage|=r.rivals|sq(z);
            skips+=popcount(U(moves&coverage))+popcount(highCells(moves&coverage));
            moves&=~coverage;
#endif
            if(opt.shift){
                if(r.move<128||!(stepMask[t]&sq(r.move-128))||
                    (stepMask[s]&sq(r.move-128))||s==r.move-128||
                    (common!=-1&&common!=r.move))common=-2;
                else common=r.move;
            }
#ifdef JOURNAL
            links.emplace_back(128+z,r.link);
#endif
            all.include(r);return r;
        };
        // A proof for an actual opposing wall that does not require that
        // wall on the board also covers each still untested placement
        // outside its forbidden set. Intersect all such sets as we go.
        Walls pending=full;
        int countWalls=0;
        auto wall=[&](int i,int penalty=0,bool prechecked=false){
            Geo h=g.add(i);++wallCount;
            if((opt.relay&16)&&!enemy&&++countWalls>=2)other();
            auto m=(opt.relay&1)&&!p.walls.has(i)?own:nullptr;
            auto n=(opt.relay&1)&&enemy&&!enemy->walls.has(i)?enemy:nullptr;
            auto u=us?m:n,v=us?n:m;
            cheap+=(u!=nullptr)+(v!=nullptr);
            sure+=prechecked;
            bool ax=!prechecked&&!u&&h.dist(x,0)==255;
            if(ax||(!prechecked&&!v&&h.dist(y,1)==255)){
#ifdef SPREAD
                if(ax==us)wallSet=sq(s);
#endif
                if(opt.trim)all.on|=support(h,ax?x:y,!ax,255)-one(i);
                else all.on=g.placed;
                return Proof{{},{},us?-200:1};
            }
            int marker=earlier;
            if((opt.reuseWall&2)&&passedHere&&(!(opt.reuseWall&4)||earlier<0))marker=i;
            int adviceWall=(opt.reuseWall&16)&&principal>=0?principal:follow;
            if(opt.allPrior&&passedHere)virtuals[ply+1]|=one(i);
            auto r=go<!us>(h,x,y,newA(us,a,true),newB(us,b,true),d-us,ply+1,i,deviations-penalty,adviceWall,
                           (opt.relay&2)?n:nullptr,(opt.relay&2)?m:nullptr,marker);
            // The caller can try to make this unresolved wall unavailable.
            // No value or disproof follows from failure of a limited search.
            if(!r.t&&us&&opt.preempt)critical[ply]=i;
            if(opt.allPrior&&passedHere)virtuals[ply+1]=virtuals[ply];
            if(r.t&&r.yes()!=us&&(opt.rebut&2)&&good(r.move))follow=r.move;
            if(!r.t)return r;
            if(us)r.t+=r.yes()?1:-1;
            if(opt.sibling&&r.yes()!=us&&!r.on.has(i))pending=pending&r.off;
            r.on=r.on-one(i);
            if(r.yes()==us){
                r.off|=conflict[i];
                if(opt.local&&opt.bridge)r.off|=strong(h,i,x,y,r,us,u,v);
                else if(opt.local)r.off|=certificate(h,i,x,y,r,us,u,v);
                else{
#ifdef SPREAD
                    r.rivals=0;
#endif
                    Path u,v;u.set(h,x,0);v.set(h,y,1);
                    r.off|=u.walls|v.walls;
                }
                r.move=i;r.spend++;
                // Before A places a wall, b-a must be below its lead
                // limit. Preserve that inequality under reuse.
                if(us&&maxLead<100)r.spend=max(r.spend,b-maxLead+1);
            }else{
#ifdef JOURNAL
                links.emplace_back(i,r.link);
#endif
                r.spend=costBeforeWall(us,r.spend);
                if(r.ceiling<255)++r.ceiling;
#ifdef SPREAD
                wallSet&=r.rivals|sq(s);
#endif
                all.include(r);
            }
            return r;
        };
        // Before A moves, b-a is the lead in walls already placed.
        // If A must wait, the denial must retain enough opposing
        // stock to keep that restriction active.
        const bool wait=us&&a>0&&b-a>=maxLead;
        Walls choices=(us?a:b)&&!wait?full:Walls{};
        if(wait)all.spend=max(all.spend,a+maxLead);
        if(us&&a&&opt.lower&&d<p.len){
#ifdef SPREAD
            wallSet=sq(s);
#endif
            choices={};
            if(opt.trim)all.on|=support(g,x,0,d+1);
            else all.on=g.placed;
            all.t=max(all.t,1-p.len);
        }
        if(!us&&deviations>=0){
            // Try the usual defense first. If it gets expensive, rank
            // alternatives by a separate short wall race, with a larger
            // allowance for every round. All trials use the real rules.
            // Scout::rank checks the geometry and both players' paths, so
            // these walls can use the prechecked path in wall().
            // Do not re-enter the trial for the same position. Descendants
            // may use it and the caller's remaining budget still applies.
            if(opt.scout&&ply>=opt.scoutFirst&&ply<=opt.scoutPly&&b>=opt.scoutStart&&scouting!=ply){
                struct Back {int &s;int old;~Back(){s=old;}} back{scouting,scouting};
                scouting=ply;
                auto limited=[&](int i,U cap)->Proof{
                    struct Restore {U& limit;U old;~Restore(){limit=old;}} restore{opt.limit,opt.limit};
                    if(!opt.limit||opt.limit-nodes>cap)opt.limit=nodes+cap;
                    try{
                        if(i<0)return go<false>(g,x,y,a,b,d,ply,last,deviations,suggestion,own,enemy,earlier);
                        return wall(i,0,true);
                    }catch(const Stop&){
                        if(restore.old&&nodes>=restore.old)throw;
                        return {};
                    }
                };
                ++quickTrials;
                if(auto fast=limited(-1,opt.burst);fast.t)return fast;
                U cap=opt.burst;
                for(int k=opt.scoutStart;k<=min(b,opt.scout);++k){
                    if(opt.limit&&nodes+cap>=opt.limit&&k>opt.scoutStart)break;
                    Scout sc;sc.y=y;sc.mask=1;
                    ++deepTrials;
                    auto ranks=sc.rank(g,x,k,a,true);
                    callVisits+=sc.visits;callProbes+=sc.probes;
                    sort(ranks.begin(),ranks.end(),[&](const auto&u,const auto&v){
                        if(u.first!=v.first)return u.first>v.first;
                        return label(u.second,opt.invert)>label(v.second,opt.invert);
                    });
                    cap*=opt.spreadLimit;
                    for(int j=0;j<min<int>(ranks.size(),opt.top);++j){
                        auto [value,i]=ranks[j];
                        ++scoutMoves;
                        if(opt.log&&ply<=opt.display)fprintf(stderr,"scout %d k=%d i=%d rank=%d score=%d nodes=%lu cap=%lu\n",ply,k,i,j,value,nodes,cap);
                        if(auto r=limited(i,cap);r.t<0){
                            ++scoutWins;return finish(r);
                        }
                    }
                }
            }
            // Incomplete search for *negative* certificates only. An
            // unresolved child can never contribute to a claimed result.
            const Path& q=other();
            if(q.len>d+1)return delayed(q.len,2);
            // The attacker may be so short of time that a counter-race is
            // cheaper than another blockade. Try the ordinary solver on
            // the same layout, clocks and inventories, using a small cache
            // shared by later attempts. It has its own search stack but
            // writes to the same tape. Only a complete denial can be used.
            auto tryRace=[&](int phase)->Proof{
                if(!(opt.sprint&phase)||q.len+opt.slack<d||p.len+opt.margin>d||
                   b<opt.raceMin||b>opt.raceMax)return {};
                if(!runner){
                    auto o=opt;
                    o.slots=8;o.bits=16;o.narrow=-1;o.miss=0;
                    o.preempt=0;o.pivot=0;o.pivotLast=0;o.setup=0;o.sprint=0;o.march=0;
                    o.hints.clear();o.book.clear();o.avoid.clear();o.keepHints.clear();
                    o.log=false;o.order=true;o.forward=true;o.shift=true;o.loop=false;
                    o.allPrior=0;o.reuseWall=0;o.fuse=3;o.rebut=15;
                    o.trimRoutes=true;o.bounce=3;o.defend=false;
                    if(opt.pool&16)o.slots=24;
                    runner=make_unique<Cache>(o,maxStock);
                    runner->parentCache=this;
                }
                ++raceSearch;
                U prior=runner->nodes;
                U budget=opt.pace;
                if(opt.limit)budget=nodes<opt.limit?min(budget,opt.limit-nodes):0;
                if(!budget)throw Stop{};
                runner->opt.limit=prior+budget;
                Proof r;
                try{r=runner->go<false>(g,x,y,a,b,d);}
                catch(Stop&){}
                nodes+=runner->nodes-prior;raceNodes+=runner->nodes-prior;
                if(r.t>=0)return {};
                if(!r.bound(d)||r.need!=65535||!r.fits(g.placed)||r.spend>b)abort();
                ++raceHit;
                if((opt.pool&1)&&opt.slots)insert(bucket(x,y,us,false,ceiling(r),true),r);
                if(opt.log&&ply<=opt.display+3)
                  fprintf(stderr,"race %d %d %d %lx %lx dev %d nodes %lu cost %lu\n",ply,x,r.move,g.placed.h,g.placed.v,deviations,nodes,runner->nodes-prior);
                return r;
            };
            if(opt.sprint&2){auto z=tryRace(2);if(z.t)return z;}
            if(!b&&!opt.pivot)return tryRace(1);
            int suggested=(opt.reuseWall&1)?hint:-1;
            if((opt.reuseWall&8)&&(!good(suggested)||!g.free.has(suggested)))suggested=suggestion;
            if(!advice.empty()){
                auto pos=advice.find(hash(g.placed,state));
                if(pos!=advice.end()&&pos->second.key==g.placed&&pos->second.state==state)suggested=rememberHint(pos->second);
            }
            if(opt.pivot&&suggested>=128&&suggested<128+N&&(moves&sq(suggested-128))){
                if(opt.log&&ply<=opt.display)fprintf(stderr,"pivot %d %d %d %lx %lx dev %d nodes %lu\n",ply,x,suggested,g.placed.h,g.placed.v,deviations,nodes);
                ++replay;
                auto r=pawn(suggested-128);
                if(r.t<0)return finish(r);
            }
            if(!b)return tryRace(1);
            // Track replies to the direct blocks. Prioritize a crossing
            // or overlapping wall that heads off several such replies.
            int threats[128]{},observed=0;
            Walls preventive;
            bool consider=opt.preempt&&b>=opt.preemptMin&&b<=opt.preemptMax&&intercepts<opt.preemptLimit;
            auto gather=[&]{
                if(!consider)return;
                int j=critical[ply+1];
                if(j<0||j>=128)return;
                ++observed;
                auto prevent=conflict[j]-one(j);
                preventive|=prevent;
                while(prevent){
                    int k=prevent.take();
                    int price=observed==1?11:observed<=3?6:3;
                    threats[k]+=price+int((j&63)==(k&63));
                }
            };
            if(good(suggested)&&g.free.has(suggested)){
                if(opt.log&&opt.display&&ply<=opt.display)fprintf(stderr,"suggest %d %d %d %lx %lx dev %d nodes %lu\n",ply,x,suggested,g.placed.h,g.placed.v,deviations,nodes);
                ++replay;
                ++repeated;
                auto r=wall(suggested,0);if(r.t<0){++succeeded;return finish(r);}
                if(!r.t)gather();
            }
            Candidate candidates[128];int count=0;
            Walls unused=g.free;
            for(int j=0;j<q.len;j++){
                auto hot=across[q.cells[j]][q.cells[j+1]]&unused;
                unused=unused-hot;
                while(hot){
                    int i=hot.take();
                    auto h=g.add(i);
                    int cost=h.dist(x,0);
                    if(cost==255||((!(opt.relay&1)||p.walls.has(i))&&h.dist(y,1)==255))continue;
                    int value=(cost-q.len)*128-j;
                    candidates[count++]={i,value};
                }
            }
            orderDelays(g,x,y,b,q,candidates,count);
            int top=min(count,1+deviations);
            for(int i=0;i<top;i++){
                for(int j=i+1;j<count;j++)if(candidates[j].score>candidates[i].score)swap(candidates[i],candidates[j]);
                if(candidates[i].i==suggested)continue;
                int penalty=i;
                if((opt.quick&1)&&candidates[i].score==candidates[0].score)penalty=0;
                if((opt.quick&2)&&penalty>1)--penalty;
                if((opt.quick&4)&&penalty>1)penalty=1;
                if(opt.log&&opt.display&&ply<=opt.display)fprintf(stderr,"attempt %d %d %d %lx %lx dev %d score %d nodes %lu\n",ply,x,candidates[i].i,g.placed.h,g.placed.v,deviations,candidates[i].score,nodes);
                auto r=wall(candidates[i].i,penalty,opt.relay&32);
                if(r.t<0)return finish(r);
                if(!r.t)gather();
            }
            if(opt.sprint&4){auto z=tryRace(4);if(z.t)return z;}
            if(consider&&observed){
                auto w=preventive&unused;
                for(int trial=0;w&&trial<opt.preempt;trial++){
                    int best=-1,score=-1;
                    auto u=w;
                    while(u){
                        int i=u.take();
                        if(threats[i]>score&&i!=suggested){best=i;score=threats[i];}
                    }
                    if(best<0)break;
                    w=w-one(best);
                    unused=unused-one(best);
                    ++testedBlocks;
                    struct Restore{int& value;~Restore(){--value;}} restore{intercepts};
                    ++intercepts;
                    if(opt.log&&ply<=opt.display)fprintf(stderr,"preempt %d %d %d %lx %lx dev %d score %d nodes %lu\n",ply,x,best,g.placed.h,g.placed.v,deviations,score,nodes);
                    auto r=wall(best,0,false);
                    if(r.t<0){++usefulBlocks;return finish(r);}
                }
            }
            // Try a preparatory wall only after every direct cut failed.
            // Rank off-path walls by the delays possible on the next turn.
            if(opt.setup&&b>=opt.setupFirst&&b<=opt.setupLast&&setups<opt.setupLimit){
                Candidate out[128];int n=0;
                for(auto choices=unused;choices;){
                    int i=choices.take();
                    if(i==suggested)continue;
                    auto k=g.add(i);
                    if(p.walls.has(i)&&k.dist(y,1)==255)continue;
                    int score=100000;
                    auto possible=k.near(sq(x))&~sq(y);
                    while(possible){
                        int z=first(possible);
                        possible&=possible-1;
                        int d0=k.dist(z,0);
                        if(d0!=q.len-1)continue;
                        int best=0,second=0,index=0;
                        Path alt;alt.set(k,z,0);
                        auto use=k.free&alt.walls;
                        while(use){
                            int j=use.take();
                            auto v=k.add(j);
                            int d2=v.dist(z,0);
                            if(d2==255||d2<=d0||v.dist(y,1)==255)continue;
                            if(d2>best)second=best,best=d2,index=j;
                            else if(d2>second)second=d2;
                        }
                        int value=best*128+second*4-(index>=64);
                        score=min(score,value);
                    }
                    if(score==100000)score=0;
                    if(b==2&&score<128*d)continue;
                    out[n++]={i,score};
                }
                for(int j=0;j<min(opt.setup,n);j++){
                    for(int t=j+1;t<n;t++)if(out[t].score>out[j].score)swap(out[t],out[j]);
                    ++triedSetups;
                    // Limits are ordering only. Restore them on exception
                    // so another opening in the same batch starts fresh.
                    struct Restore{int& value;~Restore(){--value;}} restore{setups};
                    ++setups;
                    auto z=wall(out[j].i,0,true);
                    if(z.t<0){++wonSetups;return finish(z);}
                }
            }
            if(opt.pivotLast&&b>=opt.pivotFirst&&b<=opt.pivotLast&&pivots<opt.pivotBudget){
                for(auto near=moves&G[0];near;near&=near-1){
                    int z=first(near);
                    if(128+z==suggested)continue;
                    ++triedSteps;
                    struct Restore{int& value;~Restore(){--value;}} restore{pivots};
                    ++pivots;
                    auto r=pawn(z);
                    if(r.t<0){++wonSteps;return finish(r);}
                }
            }
            if(opt.sprint&1){auto z=tryRace(1);if(z.t)return z;}
            // A legal step toward B's goal can force A to interrupt
            // the attack and play a wall. Keep the regular wall search
            // available on B's next turn. Distances only order moves.
            if(marching<opt.march&&b>=opt.marchFirst&&b<=opt.marchLast&&
               p.len>0&&p.len<=d&&(opt.marchGap<0?p.len<=q.len:q.len+opt.marchGap>=d)){
                int z=p.cells[1];
                if(moves&sq(z)){
                    struct Restore{int& value;~Restore(){--value;}} restore{marching};
                    ++marching;++marchTried;
                    auto r=pawn(z);
                    if(r.t<0){++marchFound;return finish(r);}
                }
            }
            if(opt.log&&opt.display&&ply<=opt.display+2)fprintf(stderr,"blocked %d %d %lx %lx dev %d nodes %lu\n",ply,x,g.placed.h,g.placed.v,deviations,nodes);
            if(opt.miss)failures[hash(g.placed,state)>>(64-opt.miss)]={g.placed,state,uint8_t(d),uint8_t(deviations)};
            return Proof{};
        }
        if(hint<0&&good(suggestion)&&(us?a:b)>0)hint=suggestion;
        if(opt.forward&&hint>=128&&p.cells[1]!=hint-128)hint=-1;
        if(!advice.empty()){
            auto i=advice.find(hash(g.placed,state));
            if(i!=advice.end()&&i->second.key==g.placed&&i->second.state==state){
                hint=rememberHint(i->second);++replay;
            }
        }
        if(hint>=128&&(moves&sq(hint-128))){
            moves^=sq(hint-128);
            auto r=pawn(hint-128);if(!r.t)return r;if(r.yes()==us)return finish(r);
        }else if(hint>=0&&hint<128&&choices.has(hint)&&g.free.has(hint)){
            choices=choices-one(hint);
            auto r=wall(hint);if(!r.t)return r;if(r.yes()==us)return finish(r);
        }
        if(!us&&opt.defend&&choices){
            const Path& q=other();
            if(opt.lower&&q.len>d+1)return delayed(q.len,2);
            int pick=-1,score=-100;
            for(int j=0;j<q.len;j++){
                auto hot=across[q.cells[j]][q.cells[j+1]]&choices&g.free;
                while(hot){
                    int i=hot.take();
                    auto h=g.add(i);
                    int cost=h.dist(x,0);
                    if(cost==255||cost<=q.len)continue;
                    int value=(cost-q.len)*64-j;
                    if(value>score&&(((opt.relay&1)&&!p.walls.has(i))||h.dist(y,1)!=255)){pick=i;score=value;}
                }
            }
            if(pick>=0){
                choices=choices-one(pick);
                auto r=wall(pick,0,opt.relay&32);if(!r.t)return r;if(r.yes()==us)return finish(r);
            }
        }
        int best=p.cells[1];
        if(!(moves&sq(best))&&moves){
            int z=256;
            for(auto v=moves;v;v&=v-1){
                int j=first(v),f=g.dist(j,!us);
                if(f<z){z=f;best=j;}
            }
        }
        // Enemy can close an entire wing by adding one wall. If we
        // can't walk past the cut this turn, try to occupy its crossing.
        if(deviations<0&&(opt.fence&(us?1:2))&&min(a,b)>=opt.fenceStock&&(us?a:b)>=(us?b:a)+opt.fenceLead&&
                choices&&p.len>1&&p.len<=opt.fenceDist&&p.len+opt.fenceLift<=N){
            auto threat=p.walls&g.free;
            int biggest=opt.fenceLift-1,j=-1;
            while(threat){
                int i=threat.take();
                Geo h=g.add(i);
                int reach=h.dist(s,!us);
                if(reach==255||reach-p.len<=biggest)continue;
                if((opt.fence&4)&&across[s][best].has(i))continue;
                if((opt.fence&8)&&(moves&sq(best))&&h.dist(best,!us)<p.len-1+opt.fenceLift)continue;
                if(h.dist(t,us)==255)continue;
                j=i;biggest=reach-p.len;
            }
            if(j>=0){
                int pick=-1,optimum=10000;
                auto prevent=(conflict[j]-one(j))&choices&g.free;
                while(prevent){
                    int i=prevent.take();
                    Geo h=g.add(i);
                    int reach=h.dist(s,!us),otherLen=h.dist(t,us);
                    if(otherLen==255||reach>=p.len+biggest)continue;
                    int danger=reach;
                    if(opt.fence&16){
                        Path route;
                        route.set(h,s,!us);
                        for(auto cuts=route.walls&h.free;cuts;){
                            auto k=h.add(cuts.take());
                            int length=k.dist(s,!us);
                            if(length<=danger||length==255||k.dist(t,us)==255)continue;
                            danger=length;
                        }
                    }
                    int score=10*reach+12*danger-6*otherLen-((i&63)==(j&63));
                    if((opt.fence&32)&&danger>=p.len+biggest-1)continue;
                    if((opt.fence&64)&&reach>p.len)continue;
                    if(score<optimum)pick=i,optimum=score;
                }
                if(pick>=0){
                   choices=choices-one(pick);
                   ++fenceTries;
                   auto r=wall(pick,0,true);if(!r.t)return r;if(r.yes()==us){++fenceFound;return finish(r);}
                }
            }
        }
        if(moves&sq(best)){
            moves^=sq(best);
            auto r=pawn(best);if(!r.t)return r;if(r.yes()==us)return finish(r);
        }
        if((opt.similar&(us?1:2))&&min(a,b)>=opt.similarStock&&nodes-startNode>=U(opt.similarAfter)){
           int choice=classify(g,x,y,a,b,us,p.walls|other().walls,moves,choices);
           if(choice>=0){
              ++tried;moreWalls+=choice<128;
              Proof r;
              if(choice>=128){moves^=sq(choice-128);r=pawn(choice-128);}
              else{choices=choices-one(choice);r=wall(choice);}
              if(!r.t)return r;
              if(r.yes()==us){++goodHint;goodWalls+=choice<128;return finish(r);}
           }
        }
        // Delaying the last wall. Suppose all pawn moves n are met
        // by the same non-contact step m. After wall i then m the
        // opponent has to move a pawn. Such a move n was available
        // initially. The already solved sequence n,m,i reaches exactly
        // i,m,n. Only walls across the edge of m require separate tests.
        bool deferred=false;
        int left=us?a:b;
        if(opt.shift&&choices&&(left==1||opt.pair)&&!(stepMask[s]&sq(t))&&common>=128&&deviations<0){
            attempts++;
            while(moves&&common>=128){
                int z=first(moves);moves&=moves-1;
                auto r=pawn(z);if(!r.t)return r;if(r.yes()==us)return finish(r);
            }
            if(common>=128){
                int z=common-128;
                Walls cut=across[t][z];
                bool terminal=bool(G[us]&sq(z));
                if(left==1||terminal||(us&&d<=2)){
                    if(us&&d<=2&&left>1&&!terminal)all.t=max(all.t,-2);
                    deferred=true;
                }
#ifndef JOURNAL
                else if(opt.pair){
                    // Two opposing walls can occur either side of the
                    // common step. Examine their unordered union once,
                    // allowing even placements that were legal only later.
                    int X=us?x:z,Y=us?z:y;
                    Proof extra=all;
                    Walls problems;
                    auto consider=[&](const Geo& board,int i,Walls placed){
                        Proof r=go<!us>(board,X,Y,a-(us?2:0),b-(us?0:2),
                                            d-(us?2:1),ply+3,i);
                        if(r.yes()==us)return Proof{};
                        r.t+=us?-2:1;
                        r.on=r.on-placed;
                        extra.include(r);
                        return r;
                    };
                    auto cover=[&]{
                        Proof both=consider(g,last,{});
                        if(!both.t)return false;
                        Walls hot=both.off,done;
                        while(hot){
                            int i=hot.take();
                            done|=one(i);
                            if(!g.free.has(i)){extra.on|=g.placed&conflict[i];continue;}
                            Geo h=g.add(i);
                            if(h.dist(X,0)==255||h.dist(Y,1)==255){
                                extra.on=g.placed;continue;
                            }
                            Proof single=consider(h,i,one(i));
                            if(!single.t)return false;
                            auto other=single.off-done;
                            while(other){
                                int j=other.take();
                                if(!h.free.has(j)){extra.on|=g.placed&conflict[j];continue;}
                                Geo k=h.add(j);
                                if(k.dist(X,0)==255||k.dist(Y,1)==255){
                                    extra.on=g.placed;continue;
                                }
                                auto p=consider(k,j,one(i)|one(j));
                                if(!p.t){
                                    problems|=one(i)|one(j);
                                    if(problems.size()>14)return false;
                                }
                            }
                        }
                        return true;
                    };
                    if(cover()){
                        all=extra;cut|=problems;deferred=true;doubles++;
                    }else badPair++;
                }
#endif
                if(deferred){
                    all.off|=across[t][z];
                    choices=choices&cut;
#ifdef SPREAD
                    wallSet&=~(stepMask[z]|sq(z));
#endif
                    all.ceiling=left;
                    shifts++;
#ifdef JOURNAL
                    all.move=-3-z;
#endif
                }
            }
        }
        // The same interchange works with a common wall M. A new
        // pawn reply cannot appear because the pawns are nonadjacent.
        // Leave every wall that could interfere with M for normal play.
        if(choices&&!deferred&&fuse&&plan>=0){
            ++wallTrials;
            while(moves&&plan>=0){
                int z=first(moves);moves&=moves-1;
                auto r=pawn(z);if(!r.t)return r;if(r.yes()==us)return finish(r);
            }
            if(plan>=0&&g.free.has(plan)){
                auto h=g.add(plan);
                if(h.dist(x,0)!=255&&h.dist(y,1)!=255){
                    ++commonWalls;
                    Proof tmp{};
                    Walls exceptions=conflict[plan]|certificate(h,plan,x,y,tmp,us);
                    usedCommon+=(choices-exceptions).size();
                    choices=choices&exceptions;
                    all.ceiling=1;
                    all.off|=exceptions;
                    all.on|=keepStep;
#ifdef SPREAD
                    wallSet=sq(s);
#endif
#ifdef JOURNAL
                    all.move=-128-plan;
#endif
                    deferred=true;
                }
            }
        }
        if(choices&&!deferred){
            siblings+=(choices-pending).size();
            choices=choices&pending;
        }
        if(choices&&!deferred){
            auto r=go<!us>(g,x,y,newA(us,a,true),newB(us,b,true),d-us,ply+1,last,deviations,-1,(opt.relay&2)?enemy:nullptr,(opt.relay&2)?own:nullptr,earlier);
            if(!r.t&&deviations>=0)return r;
            if(r.yes()!=us){
                if(us)r.t-=1;
                passedHere=true;
                if(good(r.move)){
                    if(opt.rebut&1)follow=r.move;
                    principal=r.move;
                }
                passed++;skip+=(choices-r.off).size();
#ifdef JOURNAL
                links.emplace_back(255,r.link);
#endif
                choices=choices&r.off;
                r.spend=costBeforeWall(us,r.spend);
                if(r.ceiling<255)++r.ceiling;
#ifdef SPREAD
                wallSet&=r.rivals|sq(s);
#endif
                all.include(r);
            }else noPass++;
        }
        if(choices){
            auto illegal=choices-g.free;
            while(illegal){
                auto blockers=g.placed&conflict[illegal.take()];
                if(opt.exclude){
                    if(!(all.on&blockers))all.on|=one(blockers.take());
                }else all.on|=blockers;
            }
            choices=choices&g.free;
        }
#ifdef VECTOR_BANK
        // At a universal wall node, one earlier claim may cover many
        // placements. Check eight possible claims against the whole set.
        if(choices&&opt.bulk&&opt.slots&&choices.size()>=4){
            ++passes;
            const int c=us?newA(us,a,true):newB(us,b,true),left=us?newB(us,b,true):newA(us,a,true);
            Batch* q=bucket(x,y,!us,!us,c);
            auto add=[&](Proof p,Walls coveredBy){
                auto gain=coveredBy&choices;
                if(!gain)return;
                ++collect;covered+=gain.size();
                choices=choices-gain;
                p.on=p.on&g.placed;
                if(us)--p.t;
#ifdef JOURNAL
                links.emplace_back(gain.take(),p.link);
#endif
                p.spend=costBeforeWall(us,p.spend);
                if(p.ceiling<255)++p.ceiling;
#ifdef SPREAD
                wallSet&=p.rivals|sq(s);
#endif
                all.include(p);
            };
#ifndef PORTABLE_BANK
#ifdef FIXED_SEVEN
            const auto gh=_mm512_set1_epi64(Batch::pack(g.placed));
            const auto ch=_mm512_set1_epi64(Batch::pack(g.placed|choices));
#else
            const auto gh=_mm512_set1_epi64(g.placed.h);
            const auto gv=_mm512_set1_epi64(g.placed.v);
            const auto ch=_mm512_set1_epi64(g.placed.h|choices.h);
            const auto cv=_mm512_set1_epi64(g.placed.v|choices.v);
#endif
#endif
            const int target=us?1-d:d;
            for(int j=0;q&&choices&&j<opt.slots;++j){
                auto& r=q[j];
                if(!r.depth[0])break;
#ifdef PORTABLE_BANK
                unsigned mask=0;
                for(int l=0;l<8;++l){
#ifdef FIXED_SEVEN
                    U fail=(Batch::pack(g.placed)&r.offH[l])|(r.onH[l]&~Batch::pack(g.placed|choices));
#else
                    U fail=(g.placed.h&r.offH[l])|(g.placed.v&r.offV[l])
                           |(r.onH[l]&~(g.placed.h|choices.h))|(r.onV[l]&~(g.placed.v|choices.v));
#endif
                    mask|=unsigned(!fail)<<l;
                }
#else
                auto failH=_mm512_or_si512(gh&_mm512_load_si512(r.offH),_mm512_andnot_si512(ch,_mm512_load_si512(r.onH)));
#ifdef FIXED_SEVEN
                auto mask=_mm512_cmpeq_epi64_mask(failH,_mm512_setzero_si512());
#else
                auto failV=_mm512_or_si512(gv&_mm512_load_si512(r.offV),_mm512_andnot_si512(cv,_mm512_load_si512(r.onV)));
                auto mask=_mm512_cmpeq_epi64_mask(failH|failV,_mm512_setzero_si512());
#endif
#endif
                while(mask&&choices){
                    int k=countr_zero(unsigned(mask));mask&=mask-1;
                    if(!r.depth[k]||r.depth[k]>target||r.stock[k]>left)continue;
#ifdef FIXED_SEVEN
                    if((Batch::more(g.placed)&r.offV[k])|(~Batch::more(g.placed|choices)&r.onV[k]))continue;
                    Walls miss=r.on(k)-g.placed;
                    Walls gain=miss?(miss&choices):(choices-r.off(k));
#else
                    Walls miss=Walls{r.onH[k],r.onV[k]}-g.placed;
                    Walls gain=miss?(miss&choices):(choices-Walls{r.offH[k],r.offV[k]});
#endif
                    if(!gain||(miss&&miss.size()!=1)||gain.size()<opt.bulk)continue;
                    r.keep[k]=1;
                    add(r.get(k),gain);
                }
            }
        }
#endif
        if(choices){
            const Path& target=other();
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
                    auto r=wall(pick);if(!r.t)return r;if(r.yes()==us)return finish(r);
                }
            }
            while(hot){
                siblings+=(hot-pending).size();hot=hot&pending;
                if(!hot)break;
                int i=hot.take();auto r=wall(i);if(!r.t)return r;if(r.yes()==us)return finish(r);
            }
        }
        while(moves){
            int z=first(moves);moves&=moves-1;
            if(us&&opt.lower&&p.len>=d&&g.dist(z,0)>d){
                if(opt.trim)all.on|=support(g,z,0,d+1);
                else all.on=g.placed;
                all.t=max(all.t,-d);continue;
            }
            auto r=pawn(z);if(!r.t)return r;if(r.yes()==us)return finish(r);
        }
        while(choices){
            siblings+=(choices-pending).size();choices=choices&pending;
            if(!choices)break;
            int i=choices.take();auto r=wall(i);if(!r.t)return r;if(r.yes()==us)return finish(r);
        }
        if(!all.t)abort();
#ifdef SPREAD
        // Some closed edges only prevent moves already covered by one
        // of the other children. Consider every jump that could be enabled
        // when an edge is reopened, including diagonals behind an obstacle.
        if(opt.trimSteps){
            auto need=keepStep-all.on;
            Walls protect=need;
            while(need){
                int omit=need.take();
                Geo h;auto w=(all.on|protect)-one(omit);
                while(w)h=h.add(w.take());
                Cells possible=h.near(sq(s));
                if(possible&sq(t)){
                    possible^=sq(t);
                    auto near=h.near(sq(t))&~sq(s);
                    int straight=2*t-s;
                    auto direct=(unsigned(straight)<unsigned(N))?near&sq(straight):0;
                    possible|=direct;
                    if(!direct||(across[t][straight]-all.off))possible|=near;
                }
                if(!(possible&~(coverage|original))){
                    protect=protect-one(omit);++simpler;
                }
            }
            all.on|=protect;
        }
#endif
#ifdef SPREAD
        if(wallSet!=sq(s)){
            auto blocked=(sq(N)-1)&~coverage;
            auto danger=(all.on==g.placed?g:Geo{}).near(blocked);
            all.rivals=wallSet&~(danger|stepMask[t]);
        }
#endif
        return finish(all);
    }
};
#ifndef AUDIT
int main(int argc,char**argv){
    if(argc<7){
        fprintf(stderr,"usage: zone W H K target(1|2) firstDepth lastDepth [--bits n] [--limit N] [--slots n] [--line moves...]\nDepth is in target turns.\n");return 2;
    }
    initialize(atoi(argv[1]),atoi(argv[2]));
    int k=atoi(argv[3]),lo=atoi(argv[5]),hi=atoi(argv[6]);
    bool p2=atoi(argv[4])==2;
    int a=k,b=k,x=W/2,y=N-W+W/2;
    if(lo<1||lo>hi||hi>120||k<0||k>15||(string(argv[4])!="1"&&string(argv[4])!="2"))abort();
    bool us=!p2;
#ifdef TAPE
    string firstFile,positions;int queueSize=0;
    bool scatter=false;
    int prime=0;
    vector<string> imports;
    int weight=0;
    bool batch=false;int preferred=-1,untilLast=-1;
    int warm=0;bool fold=false;
    vector<int> group;
#endif
    Option opt;Geo g;
    for(int i=7;i<argc;i++){
        string tok=argv[i];
        if((tok=="--scout"||tok=="--burst"||tok=="--scout-ply"||tok=="--scout-start"||
            tok=="--top"||tok=="--spread-limit"||tok=="--scout-first")&&i+1>=argc)return 2;
#if !defined(JOURNAL) || (defined(SPREAD) && defined(TAPE))
        if(tok=="--opponent-stock" || tok=="--target-stock"){
            if(i+1==argc)abort();
            int stock=atoi(argv[++i]);
            if(stock<0||stock>k)abort();
            (tok=="--opponent-stock"?b:a)=stock;
#ifdef TAPE
            tape::stocks[p2^(tok=="--opponent-stock")]=stock;
#endif
        }else
#endif
        if(tok=="--bits")opt.bits=atoi(argv[++i]);
        else if(tok=="--limit")opt.limit=strtoull(argv[++i],0,10);
        else if(tok=="--slots")opt.slots=atoi(argv[++i]);
        else if(tok=="--narrow"){opt.narrow=atoi(argv[++i]);opt.defend=true;opt.local=true;}
        else if(tok=="--delay")opt.defend=true;
        else if(tok=="--local")opt.local=true;
        else if(tok=="--shift")opt.shift=true;
        else if(tok=="--cap")opt.cap=true;
        else if(tok=="--sibling")opt.sibling=true;
        else if(tok=="--exclude")opt.exclude=true;
        else if(tok=="--trim")opt.trim=true;
        else if(tok=="--bulk")opt.bulk=atoi(argv[++i]);
        else if(tok=="--bridge")opt.bridge=atoi(argv[++i]);
        else if(tok=="--forward-hints")opt.forward=true;
        else if(tok=="--stats")opt.log=true;
        else if(tok=="--hints")opt.hints=argv[++i];
        else if(tok=="--write-hints")opt.book=argv[++i];
        else if(tok=="--keep-hints")opt.keepHints=argv[++i];
        else if(tok=="--hint-cost")opt.price=strtoull(argv[++i],0,10);
        else if(tok=="--escape")opt.escape=atoi(argv[++i]);
        else if(tok=="--trim-routes")opt.trimRoutes=true;
#ifdef SPREAD
        else if(tok=="--trim-steps")opt.trimSteps=true;
#endif
        else if(tok=="--bounce")opt.bounce=atoi(argv[++i]);
        else if(tok=="--colors")opt.colors=atoi(argv[++i]);
        else if(tok=="--all-prior")opt.allPrior=atoi(argv[++i]);
        else if(tok=="--pivot")opt.pivot=1;
        else if(tok=="--setup")opt.setup=atoi(argv[++i]);
        else if(tok=="--setup-first")opt.setupFirst=atoi(argv[++i]);
        else if(tok=="--setup-last")opt.setupLast=atoi(argv[++i]);
        else if(tok=="--setup-limit")opt.setupLimit=atoi(argv[++i]);
        else if(tok=="--pivot-first")opt.pivotFirst=atoi(argv[++i]);
        else if(tok=="--pivot-last"){opt.pivotLast=atoi(argv[++i]);opt.pivot=1;}
        else if(tok=="--pivot-budget")opt.pivotBudget=atoi(argv[++i]);
        else if(tok=="--reuse-wall")opt.reuseWall=atoi(argv[++i]);
        else if(tok=="--rebut")opt.rebut=atoi(argv[++i]);
        else if(tok=="--miss")opt.miss=atoi(argv[++i]);
        else if(tok=="--ahead")opt.advance=atoi(argv[++i]);
        else if(tok=="--plan")opt.plan=atoi(argv[++i]);
        else if(tok=="--threshold")opt.threshold=atoi(argv[++i]);
        else if(tok=="--select")opt.select=atoi(argv[++i]);
        else if(tok=="--inspect")opt.inspect=atoi(argv[++i]);
        else if(tok=="--mix")opt.mix=atoi(argv[++i]);
        else if(tok=="--quick")opt.quick=atoi(argv[++i]);
        else if(tok=="--display")opt.display=atoi(argv[++i]);
#ifdef TAPE
        else if(tok=="--batch")batch=true;
        else if(tok=="--include-proof"&&i+1<argc)imports.emplace_back(argv[++i]);
        else if(tok=="--include-weight"&&i+1<argc)weight=atoi(argv[++i]);
        else if(tok=="--fold")fold=true;
        else if(tok=="--member")group.push_back(parseMove(argv[++i],p2));
        else if(tok=="--warm")warm=atoi(argv[++i]);
        else if(tok=="--first-out")firstFile=argv[++i];
        else if(tok=="--prefer")preferred=parseMove(argv[++i],p2);
        else if(tok=="--postpone")untilLast=parseMove(argv[++i],p2);
#endif
        else if(tok=="--relay")opt.relay=atoi(argv[++i]);
        else if(tok=="--refuge")opt.refuge=atoi(argv[++i]);
        else if(tok=="--fuse")opt.fuse=atoi(argv[++i]);
        else if(tok=="--preempt")opt.preempt=atoi(argv[++i]);
        else if(tok=="--preempt-min")opt.preemptMin=atoi(argv[++i]);
        else if(tok=="--preempt-max")opt.preemptMax=atoi(argv[++i]);
        else if(tok=="--preempt-limit")opt.preemptLimit=atoi(argv[++i]);
        else if(tok=="--similar")opt.similar=atoi(argv[++i]);
        else if(tok=="--remember-cost")opt.rememberCost=atoi(argv[++i]);
        else if(tok=="--similar-after")opt.similarAfter=atoi(argv[++i]);
        else if(tok=="--similar-stock")opt.similarStock=atoi(argv[++i]);
        else if(tok=="--similar-share")opt.similarShare=atoi(argv[++i]);
#ifdef TAPE
        else if(tok=="--avoid")opt.avoid=argv[++i];
#endif
        // Try a counter-race after the narrow options (1), before
        // them (2), or just after direct cuts (4).
        else if(tok=="--pool"){
            if(i+1==argc)return 2;
            opt.pool=atoi(argv[++i]);
        }
        else if(tok=="--march"||tok=="--march-first"||tok=="--march-last"||tok=="--march-gap"){
            if(i+1==argc)return 2;
            auto &dst=tok=="--march"?opt.march:tok=="--march-first"?opt.marchFirst:
                      tok=="--march-last"?opt.marchLast:opt.marchGap;
            string v=argv[++i];
            if(v.empty()||v.size()>3||v.find_first_not_of("0123456789")!=string::npos)return 2;
            dst=atoi(v.c_str());
        }
        else if(tok=="--sprint")opt.sprint=atoi(argv[++i]);
        else if(tok=="--slack")opt.slack=atoi(argv[++i]);
        else if(tok=="--pace")opt.pace=atoi(argv[++i]);
        else if(tok=="--race-min")opt.raceMin=atoi(argv[++i]);
        else if(tok=="--race-max")opt.raceMax=atoi(argv[++i]);
        else if(tok=="--margin")opt.margin=atoi(argv[++i]);
        else if(tok=="--fence"||tok=="--fence-stock"||tok=="--fence-lift"||tok=="--fence-dist"||tok=="--fence-lead"){
            if(i+1==argc)return 2;
            auto n=atoi(argv[++i]);
            (tok=="--fence"?opt.fence:tok=="--fence-stock"?opt.fenceStock:tok=="--fence-lift"?opt.fenceLift:tok=="--fence-dist"?opt.fenceDist:opt.fenceLead)=n;
        }
        else if(tok=="--scout"){opt.scout=atoi(argv[++i]);if(!opt.scout)return 2;}
        else if(tok=="--burst")opt.burst=atoi(argv[++i]);
        else if(tok=="--scout-ply")opt.scoutPly=atoi(argv[++i]);
        else if(tok=="--scout-first")opt.scoutFirst=atoi(argv[++i]);
        else if(tok=="--scout-start")opt.scoutStart=atoi(argv[++i]);
        else if(tok=="--top")opt.top=atoi(argv[++i]);
        else if(tok=="--spread-limit")opt.spreadLimit=atoi(argv[++i]);
        else if(tok=="--order")opt.order=true;
        else if(tok=="--no-remove")opt.remove=false;
        else if(tok=="--no-sub")opt.sub=false;
        else if(tok=="--no-reflect")opt.reflect=false;
        else if(tok=="--no-lower")opt.lower=false;
#ifdef JOURNAL
        else if(tok=="--proof")proofFile=argv[++i];
#ifdef TAPE
        else if(tok=="--defer-mib"){
            if(i+1==argc||queueSize)return 2;
            auto size=string(argv[++i]);
            if(size.size()>4||size.find_first_not_of("0123456789")!=string::npos)return 2;
            queueSize=atoi(size.c_str());
            if(queueSize<1||queueSize>1024)return 2;
        }
        else if(tok=="--positions"){
            if(i+1==argc||!positions.empty())return 2;
            positions=argv[++i];
        }
        else if(tok=="--scatter")scatter=true;
        else if(tok=="--prime"){
            if(i+1==argc||(prime=atoi(argv[++i]))<2)return 2;
        }
        else if(tok=="--positive")tape::positive=true;
        else if(tok=="--loop")opt.loop=true;
#endif
#else
        else if(tok=="--pair")opt.pair=opt.shift=true;
        else if(tok=="--loop")opt.loop=true;
#endif
#if !defined(JOURNAL) || defined(TAPE)
        else if(tok=="--line"){
            for(++i;i<argc;i++){
                int m=parseMove(argv[i],p2);
#ifdef TAPE
                tape::prefix.push_back(m);
#endif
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
        }
#endif
        else abort();
    }
    opt.invert=p2;
    if(opt.scout&&(opt.scout<2||opt.scout>5||W!=7||H!=7||opt.narrow<0||opt.loop||
      opt.burst<1||opt.burst>100000000||opt.top<1||opt.top>8||opt.spreadLimit<1||opt.spreadLimit>40||
      opt.scoutStart<2||opt.scoutStart>opt.scout||opt.scoutPly<opt.scoutFirst||opt.scoutFirst<0||opt.scoutPly>16))return 2;
    if(opt.relay<0||opt.relay>63||opt.quick<0||opt.quick>7||opt.plan<0||opt.plan>255||
       opt.threshold<0||opt.threshold>16||opt.select<1||opt.select>128||opt.inspect<1||
       opt.inspect>4||opt.mix<0||opt.mix>10000||opt.display<0||opt.display>250)abort();
    if((opt.pivot||opt.setup||opt.preempt||opt.sprint)&&opt.narrow<0)abort();
    if(opt.fence<0||opt.fence>127||opt.fenceStock<1||opt.fenceStock>31||opt.fenceLift<1||opt.fenceLift>81||
       opt.fenceDist<1||opt.fenceDist>81||opt.fenceLead< -31||opt.fenceLead>31||(opt.narrow>=0&&opt.fence))return 2;
    if(opt.march>30||opt.marchFirst<1||opt.marchLast<opt.marchFirst||opt.marchLast>31||
       opt.marchGap>120||(opt.march&&opt.narrow<0))return 2;
    if(opt.pool<0||opt.pool>31||(opt.pool&&!opt.sprint))abort();
    if(opt.sprint<0||opt.sprint>7||opt.pace<1||opt.pace>100000000||
       opt.slack<0||opt.slack>120||opt.raceMin<0||opt.raceMax<opt.raceMin||
       opt.raceMax>31||opt.margin<0||opt.margin>120)abort();
    if(opt.preempt<0||opt.preempt>128||opt.preemptMin<1||opt.preemptMax<opt.preemptMin||
       opt.preemptMax>31||opt.preemptLimit<0||opt.preemptLimit>31)abort();
    if(opt.pivotFirst<0||opt.pivotLast<opt.pivotFirst||opt.pivotLast>31||
       opt.pivotBudget<0||opt.pivotBudget>30||opt.setup<0||opt.setup>128||
       opt.setupFirst<1||opt.setupLast<opt.setupFirst||opt.setupLast>31||
       opt.setupLimit<0||opt.setupLimit>31)abort();
    if(opt.allPrior<0||opt.allPrior>15||(opt.allPrior&&(!(opt.reuseWall&2)||opt.narrow<0)))abort();
    if(opt.reuseWall<0||opt.reuseWall>31||(opt.reuseWall&&opt.narrow<0))abort();
    if(opt.colors<0||opt.colors>7||opt.rebut<0||opt.rebut>15||opt.miss<0||opt.miss>26||
       opt.narrow>128||opt.advance<0||opt.advance>15)abort();
    if(opt.similar<0||opt.similar>3||opt.rememberCost<1||opt.similarAfter<0||
       opt.similarStock<0||opt.similarStock>31||opt.similarShare<0||opt.similarShare>100||
       (opt.similar&&opt.narrow>=0))abort();
    if(opt.bridge<0||opt.bridge>15||opt.bulk<0||opt.bulk>128)abort();
    if(opt.bits<1||opt.bits>28||opt.slots<0||opt.slots>16384)abort();
#ifdef JOURNAL
    if(proofFile.empty())abort();
#endif
    FILE* log=stdout;
#ifdef TAPE
    if(!firstFile.empty()&&(!batch||firstFile=="-"||firstFile==proofFile))abort();
    if(!batch&&(fold||!group.empty()))abort();
    if(warm<0||warm>15||(warm&&(!batch||!firstFile.empty()||!(us?a:b))))abort();
#ifdef INDEFINITE
    if(lo!=hi||!opt.loop||tape::positive||batch||!positions.empty()||!imports.empty()||
       !opt.avoid.empty()||opt.escape||tape::stocks[0]!=tape::stocks[1])return 2;
    opt.reflect=false;
#elif defined(CYCLE_BOUND)
    if(lo!=hi||!opt.loop||tape::positive||!firstFile.empty()||tape::stocks[0]!=tape::stocks[1])return 2;
#else
    if(lo!=hi||(opt.loop&&!tape::positive))abort();
#endif
    if(proofFile=="-")log=stderr;
    for(auto& q:tape::stocks)if(q<0)q=k;
    if(max(tape::stocks[0],tape::stocks[1])!=k)abort();
    if(weight<0||(weight&&imports.empty())||(!imports.empty()&&(!firstFile.empty()||opt.cap)))abort();
    for(auto& f:imports)if(f==proofFile&&f!="-")abort();
    if(queueSize){
        tape::ring.resize(size_t(queueSize)<<20);
    }
    openTape(p2,k,hi);
#endif
    Cache sol(opt,k);
#ifdef SPREAD
    if(opt.pair)abort();
#endif
    fprintf(log,"width=%d height=%d walls=%d target=P%d\n",W,H,k,p2+1);
#ifdef TAPE
    if(positions.empty()&&(scatter||prime))return 2;
    // One stdin proof per explicit "-" flag. An individual trailer
    // must close each proof. Only the last one may reach end of input.
    int supplied=std::count(imports.begin(),imports.end(),string("-"));
    for(auto& file:imports)sol.includeProof(file,p2,weight,file=="-"&&--supplied>0);
    if(!positions.empty()){
        if(batch||!tape::prefix.empty()||a!=k||b!=k)return 2;
        // A shared restricted search can encounter different defender squares.
        // Pivot mode allocates distinct banks for those squares. It yields only
        // certified defenses. A missed probe is always inconclusive.
        if(opt.narrow>=0&&(!opt.pivot||tape::positive||opt.loop))return 2;
        Questions q;
        if(!q.read(positions,k,p2,hi))return 2;
        return q.solve(sol,scatter,prime);
    }
    // All legal opponent responses share the same search cache. Failure on one
    // opening does not prevent independent work on the rest of the response set.
    if(batch){
        if(us==tape::positive||lo<=us||opt.cap||(opt.narrow>=0&&!us))abort();
        vector<int> actions;
        auto cells=g.moves(us?x:y,us?y:x);
        while(cells){
            int z=first(cells);
            cells&=cells-1;
            if(sq(z)&G[!us])abort();
            actions.push_back(128+z);
        }
        auto walls=(us?a:b)?g.free:Walls{};
        while(walls){
            int i=walls.take();
            Geo h=g.add(i);
            if(h.dist(x,0)!=255&&h.dist(y,1)!=255)actions.push_back(i);
        }
        auto rating=[&](int i){
            int r=i>=128?0:1;
            if(warm&1)r=i>=128?256:1;
            if((warm&2)&&i<128)r+=min(i,wallM[i]);
            if(i==preferred)r=-2;
            if(i==untilLast)r=512;
            return r;
        };
        stable_sort(actions.begin(),actions.end(),[&](int i,int j){return rating(i)<rating(j);});
        // Before the first reply there is no shared history. The same
        // verified records can form an independent branch certificate.
        if(!firstFile.empty()){
            if(actions.empty())abort();
            auto output=tape::output;
            tape::prefix.push_back(actions.front());
            swap(proofFile,firstFile);
            openTape(p2,k,hi-us);
            swap(proofFile,firstFile);
            tape::prefix.pop_back();
            tape::branch=tape::output;
            tape::output=output;
        }
        Edges links;
        const auto budget=opt.limit;
        auto conjugate=[&](int i){return i<128?wallM[i]:mx[i-128]+128;};
        // Reflection is valid only for a symmetric position. Each
        // reflected branch receives an explicit checked reflection record.
        if(fold&&(x!=mx[x]||y!=mx[y]||Cache::flip(g.placed)!=g.placed||!firstFile.empty()))abort();
        vector<int> todo;
        bool done[210]{};
        if(!group.empty()){
            if(!firstFile.empty())abort();
            for(auto act:group){
                if(find(actions.begin(),actions.end(),act)==actions.end())abort();
                if(done[act])abort();
                todo.push_back(act);
                done[act]=true;
                if(fold)done[conjugate(act)]=true;
            }
        }else for(auto act:actions)if(!done[act]){
            todo.push_back(act); done[act]=true;
            if(fold)done[conjugate(act)]=true;
        }
        int missed=0;
        if(warm&4){
            // Search the position after a wall has been paid for, with
            // the location omitted. This only populates the cache. Every
            // real placement will be checked against the actual board.
            Proof base;
            try{
                base=us?sol.go<false>(g,x,y,a-1,b,hi-1):sol.go<true>(g,x,y,a,b-1,hi);
            }catch(Stop&){sol.opt.loop=opt.loop;}
            fprintf(stderr,"WARM t=%d nodes=%lu\n",base.t,sol.nodes);
        }
        for(int act:todo){
            Geo h=g;
            int xx=x,yy=y,aa=a,bb=b;
            if(act<128){h=g.add(act);--(us?aa:bb);}
            else (us?xx:yy)=act-128;
            U start=sol.nodes;
            if(budget)sol.opt.limit=start+budget;
            Proof r;
            fprintf(stderr,"TRY %s id=%d nodes=%lu\n",label(act,p2).c_str(),act,start);
            try{
                int prior=act<128&&(warm&8)?act:-1;
                r=us?sol.go<false>(h,xx,yy,aa,bb,hi-1,0,prior,-1,-1,nullptr,nullptr,prior)
                    :sol.go<true>(h,xx,yy,aa,bb,hi,0,prior,-1,-1,nullptr,nullptr,prior);
            }catch(Stop&){sol.opt.loop=opt.loop;}
            bool complete=r.t&&r.yes()==tape::positive&&r.link;
            uint32_t accepted=complete?tape::commit(r.link.id):0;
            if(tape::branch){
                tape::Buffer trailer;
                trailer.put(0,4);trailer.put(accepted,4);trailer.put(tape::count,8);
                tape::check(fwrite(trailer.bytes,1,trailer.len,tape::branch)==trailer.len);
                tape::check(fclose(tape::branch)==0);
                tape::branch=nullptr;
                fprintf(stderr,"FIRST id=%d records=%lu result=%s\n",act,tape::count,complete?"closed":"unknown");
            }
            if(!complete){
                ++missed;
                fprintf(stderr,"OPEN %s id=%d cost=%lu\n",label(act,p2).c_str(),act,sol.nodes-start);
            }else{
                links.emplace_back(act,r.link);
                if(fold&&act!=conjugate(act)){
                    auto reflected=Cache::flip(r);
                    Edges mirror;
                    mirror.emplace_back(255,r.link);
                    auto other=saveRecord(Record{mx[xx],mx[yy],int(!us),max(-120,reflected.t),reflected.spend,
                        us?aa:bb,reflected.on,reflected.off,-2,move(mirror),{}});
                    tape::commit(other.id);
                    links.emplace_back(conjugate(act),move(other));
                }
                fprintf(stderr,"DONE %s id=%d cost=%lu progress=%zu/%zu\n",
                        label(act,p2).c_str(),act,sol.nodes-start,links.size(),actions.size());
            }
            fflush(tape::output);
            if(sol.book)fflush(sol.book);
        }
        if(opt.scout)fprintf(stderr,"adaptive %lu normal %lu deep %lu visited %lu tested %lu tried %lu wins\n",sol.quickTrials,sol.deepTrials,sol.callVisits,sol.callProbes,sol.scoutMoves,sol.scoutWins);
        if(missed||links.size()!=actions.size()){
            fprintf(stderr,"INCOMPLETE %zu/%zu solved in %lu nodes\n",links.size(),actions.size(),sol.nodes);
            tape::Buffer w;
            w.put(0,4);w.put(0,4);w.put(tape::count,8);w.write();
            if(fclose(tape::output))abort();
            return 3;
        }
        auto whole=saveRecord(Record{x,y,int(us),tape::positive?hi:-hi,us?b:a,us?a:b,g.placed,full-g.placed,-1,move(links),{}});
        fprintf(stderr,"ALL %zu in %lu nodes\n",actions.size(),sol.nodes);
        publish(whole,p2,k,hi);
        return 0;
    }
    
#endif
    try{
        for(int d=lo;d<=hi;d++){
            auto r=us?sol.go<true>(g,x,y,a,b,d):sol.go<false>(g,x,y,a,b,d);
#ifdef TAPE
            if(!opt.avoid.empty()){
                fprintf(stderr,"avoided %lu subgames\n",sol.avoidHits);
                if(r.t&&r.yes()!=tape::positive)r={};
            }
#endif
            fprintf(stderr,"look ahead %lu/%lu\n",sol.extraLook,sol.probes);
            if(!r.t){fprintf(log,"plies=%d UNKNOWN nodes=%lu time=%.3f\n",2*d-us,sol.nodes,sol.elapsed());return 3;}
            fprintf(log,"plies=%d %s move=%s t=%d spend=%d nodes=%lu hits=%lu reuse=%lu simplified=%lu race=%lu walls=%lu skipped=%lu pass=%lu/%lu time=%.3f\n",
               2*d-us,r.yes()?"PROVEN":"refuted",label(r.move,p2).c_str(),r.t,r.spend,sol.nodes,sol.hits,sol.general,sol.old,sol.races,sol.wallCount,sol.skip,sol.passed,sol.passed+sol.noPass,sol.elapsed());
            if(opt.similar)fprintf(stderr,"similar %lu records %lu requests %lu attempts %lu successful\n",
                  sol.samples,sol.called,sol.tried,sol.goodHint);
            if(opt.shift)fprintf(stderr,"shift %lu/%lu pairs %lu failed %lu\n",sol.shifts,sol.attempts,sol.doubles,sol.badPair);
            if(opt.sibling)fprintf(stderr,"shared wall replies %lu\n",sol.siblings);
            if(opt.bulk)fprintf(stderr,"shared wall covers %lu/%lu in %lu\n",sol.covered,sol.collect,sol.passes);
            if(opt.bridge)fprintf(stderr,"witness %lu slots in %lu/%lu\n",sol.gains,sol.changed,sol.tested);
            if(opt.log||!opt.hints.empty())fprintf(stderr,"advice %lu retried %lu\n",sol.replay,sol.recovered);
            if(opt.trimRoutes||opt.trimSteps)fprintf(stderr,"removed route blockers %lu redundant step blockers %lu\n",sol.reduced,sol.simpler);
            if(opt.bounce)fprintf(stderr,"new routes %lu terminal bypass %lu\n",sol.moreRoutes,sol.landed);
            if(opt.colors)fprintf(stderr,"color delays %lu plus %lu guarded\n",sol.savedColor,sol.savedOpen);
            if(opt.allPrior)fprintf(stderr,"extra %lu probes %lu success %lu hints\n",
                                    sol.extraProbes,sol.extraSuccess,sol.extraAdvice);
            if(opt.reuseWall)fprintf(stderr,"previous walls %lu probes %lu reused proofs %lu attempts %lu successful\n",
                                    sol.probed,sol.inherited,sol.repeated,sol.succeeded);
            if(opt.miss)fprintf(stderr,"skipped restricted attempts %lu\n",sol.avoided);
            fprintf(stderr,"shared routes %lu computed %lu bypass %lu prechecked %lu cpu %.4f\n",sol.preloaded,sol.loaded,sol.cheap,sol.sure,double(clock())/CLOCKS_PER_SEC);
            if(opt.pivot||opt.setup)fprintf(stderr,"side steps %lu/%lu setup walls %lu/%lu\n",
                  sol.wonSteps,sol.triedSteps,sol.wonSetups,sol.triedSetups);
            if(opt.refuge||opt.fuse)fprintf(stderr,"shuttles %lu/%lu common walls %lu/%lu covered %lu\n",sol.refugeGood,sol.refugeTry,sol.commonWalls,sol.wallTrials,sol.usedCommon);
            if(opt.preempt)fprintf(stderr,"prevention %lu/%lu\n",sol.usefulBlocks,sol.testedBlocks);
            fflush(log);
#ifdef SPREAD
            fprintf(stderr,"shared pawn replies %lu\n",sol.skips);
#endif
#ifdef JOURNAL
            if(r.yes()||d==hi)publish(r.link,p2,k,d);
#endif
            if(r.yes())return 0;
        }
    }catch(Stop&){
        fprintf(log,"UNKNOWN node_limit=%lu time=%.3f\n",opt.limit,sol.elapsed());return 3;
    }
}

#endif
