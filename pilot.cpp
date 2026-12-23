// Rank defensive moves by successively extending short tests of the replies.
// No record here is evidence. The proof-producing solver starts afresh.
#define AUDIT
#include "zone.cpp"
#include <iostream>
#include <sstream>
using namespace game;

namespace {
void require(bool ok, const char* reason) {
    if(!ok) throw invalid_argument(reason);
}
struct Position {
    Geo g;
    int x=3, y=45, a, b;
    bool attack;
    Position(int k,bool first):a(k),b(k),attack(first) {}
    int me() const { return attack?x:y; }
    int rival() const { return attack?y:x; }
    bool goal(int i) const { return i>=128 && (G[!attack]&sq(i-128)); }
    Position after(int i) const {
        Position p=*this;
        if(i>=128)(attack?p.x:p.y)=i-128;
        else {
            p.g=g.add(i);
            --(attack?p.a:p.b);
        }
        p.attack=!attack;
        return p;
    }
    vector<int> moves() const {
        vector<int> out;
        for(auto c=g.moves(me(),rival());c;c&=c-1)out.push_back(128+first(c));
        if(attack?a:b)for(auto w=g.free;w;) {
            int i=w.take();
            auto h=g.add(i);
            if(h.dist(x,0)!=255 && h.dist(y,1)!=255)out.push_back(i);
        }
        return out;
    }
    bool legal(int m) const {
        auto v=moves();
        return find(v.begin(),v.end(),m)!=v.end();
    }
};
struct Reply {
    int m;
    int answer=-1;
    // Open replies retain the largest cap tried, so we never repeat the
    // same test. A successful one is carried through the later rounds.
    bool solved=false;
    U visits=0;
};
struct Trial {
    int m;
    Position after;
    vector<Reply> actions;
    int tried=0,solved=0;
    bool loses=false;
    double score=0;
    Trial(int action,const Position& s,int stride):m(action),after(s.after(m)) {
        auto rank=[&](int i){return i>=128?i-256:(i*stride)%131;};
        for(int i:after.moves())actions.push_back({i});
        stable_sort(actions.begin(),actions.end(),[&](Reply a,Reply b){return rank(a.m)<rank(b.m);});
        require(!actions.empty(),"no replies");
    }
    void sample(Cache& cache,int d,int n,U cap) {
        tried=solved=0;
        U cost=0;
        for(auto& r:actions) {
            if(tried==n)break;
            if(after.goal(r.m)) {
                loses=true;
                ++tried;
                break;
            }
            if(!r.solved && r.visits<cap) {
                auto p=after.after(r.m);
                U before=cache.nodes;
                cache.opt.limit=before+cap;
                int last=r.m<128?r.m:-1;
                Proof q;
                try {
                    q=cache.go<false>(p.g,p.x,p.y,p.a,p.b,d-1,0,last,-1,-1,nullptr,nullptr,last);
                } catch(Stop&) {}
                r.visits=cache.nodes-before;
                require(r.visits<=cap,"probe exceeded allowance");
                if(q.t>0)loses=true;
                if(q.t<0) {
                    r.solved=true;
                    if(q.move>=0 && p.legal(q.move))r.answer=q.move;
                }
            }
            ++tried;solved+=r.solved;cost+=r.visits;
            if(loses)break;
        }
        // Prefer coverage over low cost. A direct loss always ranks last.
        score=(loses?-10:0)+(solved-0.16*cost/cap)/tried;
    }
};
struct Settings {
    int first=8, second=17, keep=13, finalists=4, limit=2350, pace=165, stride=13;
    void read(int argc,char** argv) {
        if(argc==1)return;
        require(argc==8,"supply all seven options or none");
        int j=1;
        for(auto v:{&first,&second,&keep,&finalists,&limit,&pace,&stride}) {
            istringstream arg(argv[j++]);
            require(bool(arg>>*v)&&arg.eof()&&*v>=1,"bad numeric parameter");
        }
        require(first<=second&&second<=80&&finalists<=keep&&keep<=80&&limit>=600&&
                limit<=1000000&&pace<=100000&&stride<131,"invalid settings");
    }
};
void run(const string& line,const Settings& settings) {
    // Runner (1 or 2), total ply deadline, stock per player, legal prefix.
    istringstream in(line);
    int target,deadline,k;
    require(bool(in>>target>>deadline>>k),"expected runner, deadline and stock");
    require((target==1||target==2)&&k>=0&&k<=10,"runner or stock out of range");
    require(deadline>=3&&deadline<=239&&deadline%2==target%2,"deadline or parity");
    bool p2=target==2;
    Position s(k,!p2);
    string tok;
    int ply=0;
    while(in>>tok) {
        int i=parseMove(tok,p2);
        require(s.legal(i)&&!s.goal(i),"illegal or terminal prefix");
        s=s.after(i);
        ++ply;
    }
    int d=(deadline-ply)/2;
    require(!s.attack&&d>=2,"defender must move with two or more runner turns left");
    auto start=clock();
    vector<Trial> list;
    for(int m:s.moves()) {
        if(s.goal(m)) {
            cout<<"goal "<<label(m,p2)<<'\n';
            return;
        }
        list.emplace_back(m,s,settings.stride);
    }
    Option q;
    q.bits=17;q.slots=64;q.trim=q.sibling=q.local=q.exclude=true;q.invert=p2;
    q.bulk=1;q.colors=7;q.refuge=15;q.order=true;
    q.defend=true;q.narrow=16;q.miss=16;q.bridge=7;q.plan=1;q.mix=40;q.reuseWall=7;q.relay=15;q.allPrior=15;
    q.pivot=1;q.advance=8;q.threshold=9;q.quick=7;q.setup=2;q.setupLast=8;q.pivotLast=9;
    q.preempt=3;q.sprint=4;q.pool=15;q.slack=2;q.pace=settings.pace;
    q.march=3;q.marchFirst=1;q.marchGap=3;
    Cache cache(q,k);
    vector<int> order;
    for(int j=0;j<int(list.size());j++)order.push_back(j);
    cout<<"root "<<line<<" candidates "<<list.size()<<'\n';
    for(int round=0;round<3;round++) {
        const int n=round==0?settings.first:round==1?settings.second:80;
        const int cap=round==0?settings.limit/10:round==1?settings.limit/3:settings.limit;
        const int keep=round==0?settings.keep:settings.finalists;
        for(int i:order)list[i].sample(cache,d,n,cap);
        stable_sort(order.begin(),order.end(),[&](int x,int y){return list[x].score>list[y].score;});
        if(int(order.size())>keep)order.resize(keep);
        cout<<"round "<<round<<" visits "<<cache.nodes<<" cpu "<<(double(clock()-start)/CLOCKS_PER_SEC);
        for(int i:order) {
            auto&t=list[i];
            cout<<" "<<label(t.m,p2)<<"="<<t.solved<<"/"<<t.tried<<(t.loses?"!":"");
        }
        cout<<'\n';
    }
    for(int i:order) {
        auto&t=list[i];
        cout<<"candidate "<<label(t.m,p2)<<" "<<t.solved<<" "<<t.tried<<" "<<t.loses<<" missing";
        for(auto& r:t.actions)if(!r.solved)cout<<" "<<label(r.m,p2);
        cout<<" suggested";
        for(auto& r:t.actions)if(r.solved&&r.answer>=0)
            cout<<" "<<label(r.m,p2)<<":"<<label(r.answer,p2);
        cout<<'\n';
    }
}
}
int main(int argc,char** argv) {
    try {
        initialize(7,7);
        Settings settings;
        settings.read(argc,argv);
        string line;
        while(getline(cin,line)){run(line,settings);cout<<flush;}
    } catch(const exception& e) {
        cerr<<"pilot: "<<e.what()<<'\n';
        return 2;
    }
}
