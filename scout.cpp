#include "scout.hpp"
#include <iostream>
#include <sstream>
#include <ctime>

using namespace game;
int main(int argc,char**argv){
    initialize(7,7);
    if(argc!=4)return 2;
    for(int i=1;i<4;i++)if(string(argv[i]).size()!=1)return 2;
    int depth=*argv[1]-'0',mask=*argv[2]-'0',cut=*argv[3]-'0';
    if(depth<1||depth>5||mask<0||mask>3||cut<0||cut>1)return 2;
    string s;
    while(getline(cin,s)){
        if(s.empty()||s.front()=='#')continue;
        stringstream in(s);
        string token;if(!(in>>token)||(token!="1"&&token!="2"))return 2;
        int target=token[0]-'0';
        bool p2=target==2,us=!p2;
        int x=3,y=45,a=10,b=10;
        Geo g;string m;
        while(in>>m){
            int i=parseMove(m,p2);
            if(i<0)return 2;
            if(i>=128){
                int z=i-128;
                if(!(g.moves(us?x:y,us?y:x)&sq(z))||(G[!us]&sq(z)))return 2;
                (us?x:y)=z;
            }else{
                if(!g.free.has(i)||--(us?a:b)<0)return 2;
                g=g.add(i);
                if(g.dist(x,0)==255||g.dist(y,1)==255)return 2;
            }
            us=!us;
        }
        if(us||depth>b)return 2;
        Scout scout;scout.y=y;scout.mask=mask;
        clock_t start=clock();
        auto data=scout.rank(g,x,depth,a,cut);
        vector<pair<int,string>> results;
        for(auto [n,i]:data)results.emplace_back(n,label(i,p2));
        sort(results.rbegin(),results.rend());
        cout<<"from "<<s<<" d="<<g.dist(x,0)<<" probes "<<scout.probes<<" visits "<<scout.visits<<" skipped "<<scout.removed<<" cpu "<<double(clock()-start)/CLOCKS_PER_SEC<<"\n";
        for(auto [n,label]:results)cout<<n/100<<"/"<<n%100<<" "<<label<<"\n";
        cout.flush();
    }
}
