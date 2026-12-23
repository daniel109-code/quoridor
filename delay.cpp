// QP8. A single-sided search for defensive certificates. An omitted reply
// by the defender only loses a chance to find a proof. Every attack is
// covered. Each attack wall costs a turn but its location can stay hidden.
#define QP_DELAY
#define AUDIT
#define JOURNAL
#define TAPE
#include "zone.cpp"

int gates=3;
int coveredFirst=0,localCert=0;
U bypassed=0;

U present=0;

int spare=0;
U usedSpare=0;
U parity=0,intercept=0;
int absorb=3;
bool remember=true;
struct Defense : Cache {
    struct Miss {Walls walls;unsigned state=0;uint8_t dev=0,d=0;};
    vector<Miss> miss;Miss dummy;
    U avoid=0,crossed=0,probes=0;
    Proof tryUp(int x,bool us,int a,int b,int d,int h,Walls w){
        if(!opt.slots)return {};
        // A claim allowing z extra walls still applies with h unknown
        // walls if at most z-h *visible* walls break its forbidden mask.
        // Transfer these exceptions to the unknown set in the child.
        int maxh=min(maxStock-a,h+absorb);
        for(int z=h+1;z<=maxh;z++){
            auto q=row(x,z,us,a);
#if defined(__AVX512VPOPCNTDQ__) && !defined(PORTABLE_BANK)
            auto vh=_mm512_set1_epi64(w.h),vv=_mm512_set1_epi64(w.v);
            auto bound=_mm512_set1_epi64(z-h);
#endif
            for(int i=0;i<opt.slots;i++){
                auto&r=q[i];if(!r.depth[0])break;
#if defined(__AVX512VPOPCNTDQ__) && !defined(PORTABLE_BANK)
                auto failH=_mm512_andnot_si512(vh,_mm512_load_si512(r.onH));
                auto failV=_mm512_andnot_si512(vv,_mm512_load_si512(r.onV));
                unsigned mask=_mm512_cmpeq_epi64_mask(_mm512_or_si512(failH,failV),_mm512_setzero_si512());
                if(!mask)continue;
                auto moreH=_mm512_popcnt_epi64(_mm512_and_si512(vh,_mm512_load_si512(r.offH)));
                auto moreV=_mm512_popcnt_epi64(_mm512_and_si512(vv,_mm512_load_si512(r.offV)));
                mask&=_mm512_cmple_epi64_mask(_mm512_add_epi64(moreH,moreV),bound);
#else
                unsigned mask=0;
                for(int j=0;j<8;j++){
                    if((r.onH[j]&~w.h)||(r.onV[j]&~w.v))continue;
                    if(popcount(r.offH[j]&w.h)+popcount(r.offV[j]&w.v)<=z-h)mask|=1u<<j;
                }
#endif
                while(mask){
                    int j=countr_zero(mask);mask&=mask-1;
                    if(r.depth[j]<=-d&&r.stock[j]<=b){
                        auto p=r.get(j);
                        if((p.off&w).size()>z-h||bool(p.on-w))abort();
                        p.off=p.off-w;
                        r.keep[j]=1;
                        return p;
                    }
                }
            }
        }
        return {};
    }
    int disclose;
    U cases=0, splits=0, alternatives=0, shared=0;
    Defense(Option o,int k,int mode):Cache(o,k),disclose(mode){
        // Compress to (attacker square, hidden count, turn, attack stock).
        // Each entry in the bank is a negative claim.
        bank.resize(N*(k+1)*2*stride);
        if(remember)miss.resize(bit(opt.bits));
    }
    Batch* row(int x,int h,bool us,int a){
        return bank.data()+((x+N*h)*2+int(us))*stride+opt.slots*a;
    }
    // A goes up, B down. Until the final race or shuttle B stays on y.
    // h describes at most h extra walls, legally placed in addition to g.
    // No penalty is charged for a revelation. deviations limits the sum
    // of ranks of candidate B walls, independently on each play line.
    Proof visit(const Geo&g,int x,int a,int b,int d,bool us,int h,int deviations,
                int ply=0,int last=-1){
        if(opt.limit&&nodes>=opt.limit)throw Stop{};
        U startNode=++nodes;
        if(!(nodes&((1ull<<25)-1)))
            fprintf(stderr,"nodes %lu hits %lu general %lu time %.2fs\n",nodes,hits,general,elapsed());
        const int y=N-W+W/2;
        if(us&&(g.near(sq(x))&G[0]))return {};
        uint32_t state=1+x+(y<<7)+(a<<14)+(b<<19)+(us<<24)+(h<<25);
        auto lookup=[&](Walls w,uint32_t code){return &table[hash(w,code)>>(64-opt.bits)];};
        auto *tt=lookup(g.placed,state);
        if(tt->state==state&&tt->key==g.placed&&tt->proof.bound(d)){
            ++hits;return tt->proof;
        }
        if(opt.slots){
            auto p=tryBank(row(x,h,us,a),g.placed,d,b);
            if(p.t){++general;return p;}
        }
        if(last>=0){
            auto prev=g.placed-one(last);
            auto* prior=lookup(prev,state);
            if(prior->state==state&&prior->key==prev&&prior->proof.bound(d)&&!prior->proof.off.has(last)){
                ++old;return prior->proof;
            }
        }
        if(a+b>=maxStock&&ply<8){
            auto other=flip(g.placed);
            auto code=state+mx[x]-x;
            auto *p=lookup(other,code);
            if(p->state==code&&p->key==other&&p->proof.bound(d)){
                hits++;
                auto v=flip(p->proof);
                v.link=saveRecord(Record{x,h,int(us),v.t,v.spend,a,v.on,v.off,-2,{{255,v.link}},{}});
                return v;
            }
        }
        // Failed attempts are ordering information only. They are never
        // used to produce a claim of either sign.
        auto& m=(remember)?miss[hash(g.placed,state)>>(64-opt.bits)]:dummy;
        if(remember){
            if(m.state==state&&m.walls==g.placed&&m.d<=d&&m.dev>=deviations){++avoid;return {};}
        }
        auto failed=[&]()->Proof{
            if(remember)m={g.placed,state,(uint8_t)deviations,(uint8_t)d};
            return {};
        };
        if(absorb){
            ++probes;
            auto p=tryUp(x,us,a,b,d,h,g.placed);
            if(p.t){++crossed;return p;}
        }
        Edges links;
        vector<int> path;
        auto finish=[&](Proof p){
            if(!p.fits(g.placed)||p.t>-d||p.spend>b||p.link)abort();
            p.off=p.off-excluded(p.on);
            p.t=max(-120,p.t);
            p.link=saveRecord(Record{x,h,int(us),p.t,p.spend,a,p.on,p.off,p.move,move(links),move(path)});
            if(opt.slots)insert(row(x,h,us,a),p);
            U cost=nodes-startNode;
            if(opt.log&&(cost>=2000000||ply<=2))
                fprintf(stderr,"closed %d %d %d %d %d %d %d %lu %lx %lx %d %d %d hidden %d\n",
                        ply,x,y,a,b,d,us,cost,g.placed.h,g.placed.v,p.t,p.move,p.spend,h);
            if(cost<tt->cost/4&&(tt->state!=state||tt->key!=g.placed))tt->cost-=tt->cost/16+1;
            else{
                if(tt->state==state&&tt->key==g.placed)cost=max(cost,U(tt->cost));
                *tt={g.placed,state,uint32_t(min<U>(cost+1,UINT32_MAX)),p};
            }
            return p;
        };
        Path q;q.set(g,x,0);
        if(q.len==255)abort();
        // Distance alone suffices when a jump saving one turn cannot
        // change the answer. A safe edge on B's home rank saves that turn.
        int length=q.len;
        if(length>d+1){
            auto on=support(g,x,0,d+2,&length);
            return finish({on,{},2-length});
        }
        if(length>d){
            if(spare&&W==9&&H==9&&maxStock<=10&&b){
                ++usedSpare;
                auto on=support(g,x,0,d+1,&length);
                return finish({on,{},1-length,1,-102});
            }
            // Deny the one-turn saving by alternating between the top
            // two rows if y has no lateral exit. A winning jump on an
            // initial shortest route must finish at y, with B below y.
            if((gates&1)&&((length&1)!=int(us)||
                (((x/W+x%W)^(y/W+y%W))&1)!=int(us))){
                ++parity;
                auto on=support(g,x,0,d+1,&length);
                return finish({on,{},-d,0,-4});
            }
            if(gates&2){
                auto reached=[&](Geo v){
                    Cells mask=sq(y);
                    for(int i=1;i<=d+1;i++)mask|=v.near(mask);
                    return bool(mask&sq(x));
                };
                if(!reached(g)){
                    ++intercept;
                    auto on=support(g,x,0,d+1);
                    Geo v=g;
                    auto rest=g.placed-on;
                    while(rest){
                        int i=rest.take();
                        auto& m=i<64?v.d:v.r;
                        m|=cut[i];
                        if(reached(v)){m&=~cut[i];on|=one(i);}
                    }
                    return finish({on,{},-d,0,-4});
                }
            }
            auto ends=g.near(sq(y))&G[0];
            if(ends&&(!h||(h==1&&(ends&(ends-1))))){
                auto on=support(g,x,0,d+1,&length);
                Walls protect=across[y][first(ends)];
                if(h)protect|=across[y][first(ends&(ends-1))];
                return finish({on,protect,1-length});
            }
            for(auto v=ends;v;v&=v-1){
                int j=first(v);
                Walls open=across[y][j];
                if(open&g.free)continue;
                Walls need;
                while(open)need|=conflict[open.take()]&g.placed;
                auto on=support(g,x,0,d+1,&length)|need;
                return finish({on,across[y][j],1-length});
            }
        }
        if(us){
            // Treat the goal square as open even if the defender is
            // standing there. Any contact already gives an ordinary goal
            // opportunity in this more permissive attack game.
            Walls stepOn{};
            for(auto v=stepMask[x];v;v&=v-1)stepOn|=g.placed&across[x][first(v)];
            if(d==1)return finish({stepOn,{},-1});
            Proof all{stepOn,{},-120};
            auto child=[&](int z,bool wall){
                auto r=visit(g,z,a-wall,b,d-1,false,h+wall,deviations,ply+1,last);
                if(!r.t)return false;
                --r.t;all.include(r);
                links.emplace_back(wall?255:128+z,move(r.link));
                return true;
            };
            if(!child(q.cells[1],false))return failed();
            if(a){
                if(q.len<=d){
                    if(!child(x,true))return failed();
                }else{
                    all.on|=support(g,x,0,d+1);all.t=max(all.t,1-int(q.len));
                }
            }
            for(auto v=g.near(sq(x))&~sq(q.cells[1]);v;v&=v-1)
                if(!child(first(v),false))return failed();
            return finish(all);
        }
        if(!h&&!a){
            Path p;p.set(g,y,1);
            if(p.len==255)abort();
            bool easy=route(Geo{},p,1)&sq(x);
            if(easy||(route(g,p,1)&sq(x))){
                ++races;
                path.assign(p.cells,p.cells+p.len+1);
                return finish({easy?Walls{}:g.placed,p.walls,-120,0,128+p.cells[1]});
            }
        }
        if(!b)return failed();
        Candidate candidates[128];int count=0;
        Walls unused=g.free;
        for(int j=0;j<q.len;j++){
            Walls hot=across[q.cells[j]][q.cells[j+1]]&unused;
            unused=unused-hot;
            while(hot){
                int i=hot.take();
                auto more=g.add(i);
                int cost=more.dist(x,0);
                if(cost==255||more.dist(y,1)==255)continue;
                candidates[count++]={i,(cost-q.len)*128-j};
            }
        }
        orderDelays(g,x,y,b,q,candidates,count);
        // If a wall could spoil our choice, move it from the unknown
        // subset to the known position and prove B's turn again.
        auto reveal=[&](int j,Proof &out,int placed,Walls* remaining=nullptr){
            if(!g.free.has(j)){out.on|=g.placed&conflict[j];return true;}
            auto more=g.add(j);
            if(more.dist(x,0)==255||more.dist(y,1)==255){
                out.on|=g.placed;return true;
            }
            if(h==1&&placed>=0&&!conflict[placed].has(j)){
                auto after=more.add(placed);
                if(after.dist(x,0)!=255&&after.dist(y,1)!=255){
                    auto bypass=certificate(after,placed,x,y,out,false);
                    out.off|=bypass;
                    // The detour found for j also answers any other single
                    // unknown that leaves this detour and the wall clear.
                    if((localCert&1)&&remaining){
                        auto next=*remaining&(conflict[placed]|bypass);
                        bypassed+=(*remaining-next).size();
                        *remaining=next;
                    }
                    ++shared;return true;
                }
            }
            ++alternatives;
            auto alt=visit(more,x,a,b,d,false,h-1,deviations,ply+1,j);
            if(!alt.t)return false;
            links.emplace_back(j,move(alt.link));
            alt.on=alt.on-one(j);
            out.include(alt);
            return true;
        };
        auto choose=[&](int i,int rank)->Proof {
            ++wallCount;
            auto more=g.add(i);
            auto r=visit(more,x,a,b-1,d,true,h,deviations-rank,ply+1,i);
            if(!r.t)return {};
            links.clear();links.emplace_back(255,move(r.link));
            r.move=i;++r.spend;r.on=r.on-one(i);
            r.off|=conflict[i];
            auto firstPath=strong(more,i,x,y,r,false);
            r.off|=firstPath;
            if(h){
                Proof local{};
                local.off=conflict[i]|excluded(r.on);
                // A single unknown must spoil every alternative witness.
                // Keep slots intersecting both certificates, plus conflicts.
                auto witness=(h==1&&(localCert&4))?firstPath:strong(more,i,x,y,local,false);
                r.off|=witness;
                auto pending=conflict[i]|((h==1&&(localCert&2))?(firstPath&witness):witness);
                if((coveredFirst&1)&&W==9&&H==9&&maxStock<=10){
                    // If the desired wall was already among the h hidden
                    // placements, reveal it and use any legal spare wall.
                    // The new wall takes its place among the h unknowns.
                    pending=pending-one(i);++present;
                }
                while(pending)if(!reveal(pending.take(),r,i,&pending))return {};
            }
            return r;
        };
        // Prove the base case for up to h-1 hidden walls. In a set of
        // h hidden walls, turning any one into a visible wall suffices.
        // Fewer than h uncovered slots therefore leave no uncovered set.
        auto split=[&]()->Proof{
            ++cases;
            auto out=visit(g,x,a,b,d,false,h-1,deviations,ply+1,last);
            if(!out.t)return {};
            links.clear();links.emplace_back(255,move(out.link));
            out.move=-3;
            auto remaining=out.off;
            int allowance=h-1;
            while(remaining.size()>allowance)
                if(!reveal(remaining.take(),out,-1)&&--allowance<0)return {};
            ++splits;
            return out;
        };
        int top=min(count,1+deviations);
        for(int rank=0;rank<=top;rank++){
            if(h&&disclose>=0&&rank==min(top,disclose)){
                auto r=split();
                if(r.t)return finish(r);
            }
            if(rank==top)break;
            for(int j=rank+1;j<count;j++)
                if(candidates[j].score>candidates[rank].score)swap(candidates[rank],candidates[j]);
            auto r=choose(candidates[rank].i,rank);
            if(r.t)return finish(r);
        }
        return failed();
    }
};

int main(int argc,char**argv){
    if(argc<6||argc%2!=0){
        fprintf(stderr,"usage: delay W H K target turns [--proof file|-] [--bits n] [--slots n] [--narrow n] [--limit nodes] [--split rank|-1] [--absorb 0..10] [--memo 0|1] [--gates 0..3] [--ahead n] [--plan n] [--mix n] [--covered 0|1] [--bypass 0..7] [--spare 0|1]\n");
        return 2;
    }
    initialize(atoi(argv[1]),atoi(argv[2]));
    int k=atoi(argv[3]),target=atoi(argv[4]),d=atoi(argv[5]),split=1;
    if(!(W&1)||H<4||k<1||k>10||d<1||d>120||target<1||target>2)return 2;
    Option opt;opt.narrow=6;opt.defend=true;opt.local=true;opt.trim=true;
    opt.exclude=true;opt.bridge=7;opt.bits=20;opt.slots=256;
    proofFile="-";
    for(int i=6;i<argc;i+=2){
        string key=argv[i],value=argv[i+1];
        if(key=="--bypass")localCert=stoi(value);
        else if(key=="--covered")coveredFirst=stoi(value);
        else if(key=="--ahead")opt.advance=stoi(value);
        else if(key=="--spare")spare=stoi(value);
        else if(key=="--plan")opt.plan=stoi(value);
        else if(key=="--mix")opt.mix=stoi(value);
        else if(key=="--gates")gates=stoi(value);
        else if(key=="--proof")proofFile=value;
        else if(key=="--bits")opt.bits=stoi(value);
        else if(key=="--slots")opt.slots=stoi(value);
        else if(key=="--narrow")opt.narrow=stoi(value);
        else if(key=="--limit")opt.limit=stoull(value);
        else if(key=="--absorb")absorb=stoi(value);
        else if(key=="--memo")remember=stoi(value);
        else if(key=="--stats")opt.log=stoi(value);
        else if(key=="--split")split=stoi(value);
        else return 2;
    }
    if(opt.advance<0||opt.advance>10||opt.plan<0||opt.plan>255||abs((long)opt.mix)>10000||
       coveredFirst<0||coveredFirst>1||localCert<0||localCert>7||spare<0||spare>1)return 2;
    if(gates<0||gates>3||absorb<0||absorb>10||opt.narrow<0||opt.narrow>128||opt.bits<1||opt.bits>26||opt.slots<0||opt.slots>16384||split< -1)return 2;
    Defense sol(opt,k,split);
    openTape(target==2,k,d);
    try{
        Proof p=sol.visit(Geo{},W/2,k,k,d,target==1,0,opt.narrow);
        fprintf(stderr,"plies=%d %s move=%s t=%d spend=%d nodes=%lu hits=%lu reuse=%lu simplified=%lu race=%lu walls=%lu time=%.3f\n",
            2*d-(target==1),p.t?"refuted":"UNKNOWN",label(p.move,target==2).c_str(),p.t,p.spend,
            sol.nodes,sol.hits,sol.general,sol.old,sol.races,sol.wallCount,sol.elapsed());
        fprintf(stderr,"splits %lu/%lu alternatives %lu retained %lu\n",sol.splits,sol.cases,sol.alternatives,sol.shared);
        fprintf(stderr,"avoided %lu recovered %lu/%lu\n",sol.avoid,sol.crossed,sol.probes);
        fprintf(stderr,"parity %lu intercept %lu\n",parity,intercept);
        fprintf(stderr,"spare used %lu\n",usedSpare);
        fprintf(stderr,"saved occupied %lu\n",present);
        fprintf(stderr,"shared bypass %lu\n",bypassed);
        if(!p.t)return 3;
        publish(p.link,target==2,k,d);
    }catch(Stop&){
        fprintf(stderr,"UNKNOWN node_limit=%lu time=%.3f\n",opt.limit,sol.elapsed());return 3;
    }
}
