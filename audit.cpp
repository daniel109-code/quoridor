#define AUDIT
#include "zone.cpp"
#include "seek.cpp"
#include <random>
#include <iostream>
struct Test{
    int x,y,a,b,t;
    Walls layout;
    int turns;
};
int main(int argc,char**argv){
    initialize(atoi(argv[1]),atoi(argv[2]));
    const int k=atoi(argv[3]);
    vector<Test> tests;
    Test u;
    while(cin>>u.x>>u.y>>u.a>>u.b>>u.t>>u.layout.h>>u.layout.v>>u.turns)
        tests.push_back(u);
    mt19937 gen(1);
    shuffle(tests.begin(),tests.end(),gen);
    Options op;
    op.bits=16;op.sub=true;op.order=true;
    Search one(op);
    Option q;q.bits=16;q.order=true;
    q.slots=18;q.local=true;q.defend=true;q.trim=true;q.loop=true;q.shift=true;q.cap=true;q.exclude=true;q.sibling=true;
    q.refuge=15;q.fuse=3;q.colors=7;q.rebut=15;
    q.bounce=3;q.forward=true;q.bridge=7;q.trimRoutes=true;q.escape=1000;
#ifdef SPREAD
    q.trimSteps=true;
#endif
#if defined(VECTOR_BANK) && !defined(PORTABLE_BANK)
    q.bulk=1;
#endif
    Cache two(q,k);
    int checked=0;
    for(auto&test:tests){
        auto [x,y,a,b,t,w,turns]=test;
        Geo g;while(w)g=g.add(w.take());
        auto check=[&](int d,bool truth){
            if(!d)return;
            auto p=t?one.go<false>(g,x,y,a,b,d):one.go<true>(g,x,y,a,b,d);
            auto r=t?two.go<false>(g,x,y,a,b,d):two.go<true>(g,x,y,a,b,d);
            if(bool(p)!=truth||r.yes()!=truth||(truth&&(p.n<turns||r.t<turns))||
               (!truth&&turns&&-r.t>=turns)){
                cerr<<"mismatch at x "<<x<<" y "<<y<<" a "<<a<<" b "<<b<<" t "<<t
                    <<" H "<<g.placed.h<<" V "<<g.placed.v<<" query "<<d
                    <<" correct "<<turns<<" seek "<<p.n<<" zone "<<r.t<<endl;exit(1);
            }
            checked++;
        };
        if(turns){check(turns,true);check(turns-1,false);}
        else check(12,false);
    }
    cout<<"  checked "<<checked<<" queries on "<<tests.size()<<" nonterminal positions, zone hits "<<two.general<<endl;
}
