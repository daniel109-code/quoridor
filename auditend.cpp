#include "finale.hpp"
#include <iostream>
#include <map>
#include <tuple>
using namespace game;
int main(int argc,char**argv){
    initialize(atoi(argv[1]),atoi(argv[2]));
    using Key=tuple<U,U,int,int>;
    map<Key,EndTable> tables;
    int x,y,a,b,t,d;
    Walls layout;
    int checked=0;
    while(cin>>x>>y>>a>>b>>t>>layout.h>>layout.v>>d){
        if(a+b>2)continue;
        auto [p,init]=tables.try_emplace(Key{layout.h,layout.v,a,b});
        if(init){
            Geo g;
            while(layout)g=g.add(layout.take());
            p->second.solve(g,a,b);
        }
        auto value=p->second.get(x,y,!t);
        if(value!=(d?d:EndTable::inf)){
            cerr<<"endgame mismatch "<<W<<" "<<H<<" pos "<<x<<" "<<y<<" "<<a<<" "<<b<<" "<<t<<" "
                <<get<0>(p->first)<<" "<<get<1>(p->first)<<" expected "<<d<<" found "<<value<<endl;
            return 1;
        }
        ++checked;
    }
    cout<<"  checked "<<checked<<" endgame distances on "<<tables.size()<<" distinct layouts and stock splits"<<endl;
}
