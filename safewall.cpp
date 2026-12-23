// Test the component criterion for placing a wall. Uses both the graph
// of squares and the dual graph of blocked edges. No solver includes.
#include <algorithm>
#include <array>
#include <bit>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <numeric>
#include <random>
#include <vector>
#include <string>
using namespace std;
using U=__uint128_t;
inline U bit(int i){return U(1)<<i;}
inline int nextbit(U& x){
    int i=uint64_t(x)?countr_zero(uint64_t(x)):64+countr_zero(uint64_t(x>>64));
    x&=x-1;return i;
}
struct Union {
    int id[81];
    Union(){iota(id,id+81,0);}
    int find(int x){
        while(id[x]!=x)x=id[x]=id[id[x]];
        return x;
    }
    void join(int x,int y){id[find(x)]=find(y);}
    bool same(int x,int y){return find(x)==find(y);}
};
struct Segment {
    int p,c,q; // three dual junctions
    int a,b,d,e; // blocked pairs of squares
    U conflict;
};
struct Grid {
    int w,h,n,m,required;
    array<Segment,128> wall{};
    U all;
    Grid(int width,int height):w(width),h(height),n(w*h),m((w-1)*(h-1)){
        assert(w>=3&&h>=3&&m<=64&&n<=81);
        int rim=2*(w/2+h/2); // largest possible number of hole/rim incidences
        required=(4*m-rim+11)/12;
        if(w>=5&&h>=5&&w%2&&h%2&&(4*m-rim)%12==0)++required;
        all=0;
        for(int i=0;i<2*m;i++){
            int t=i%m,x=t%(w-1),y=t/(w-1);
            int a=x+w*y;
            auto junction=[&](int u,int v){
                return u<0||v<0||u>=w-1||v>=h-1?m:(w-1)*v+u;
            };
            wall[i]=i<m?Segment{junction(x-1,y),t,junction(x+1,y),a,a+w,a+1,a+w+1,0}:
                        Segment{junction(x,y-1),t,junction(x,y+1),a,a+1,a+w,a+w+1,0};
            all|=bit(i);
        }
        for(int i=0;i<2*m;i++)for(int j=0;j<2*m;j++){
            auto s=wall[i],t=wall[j];
            if(s.c==t.c||((i<m)==(j<m)&&(s.a==t.d||s.d==t.a)))wall[i].conflict|=bit(j);
        }
    }
    Union dual(U placed)const{
        Union u;
        while(placed){
            auto s=wall[nextbit(placed)];
            u.join(s.p,s.c);u.join(s.c,s.q);
        }
        return u;
    }
    Union board(U placed)const{
        U horizontal=0,vertical=0;
        while(placed){
            int i=nextbit(placed);
            auto s=wall[i];
            (i<m?vertical:horizontal)|=bit(s.a)|bit(s.d);
        }
        Union b;
        for(int x=0;x<n;x++){
            if(x%w!=w-1&&!(bit(x)&horizontal))b.join(x,x+1);
            if(x<n-w&&!(bit(x)&vertical))b.join(x,x+w);
        }
        return b;
    }
    bool safe(Union& u,int i)const{
        auto s=wall[i];
        return !u.same(s.p,s.c)&&!u.same(s.c,s.q)&&!u.same(s.p,s.q);
    }
    U legal(U placed)const{
        U available=all;
        while(placed)available&=~wall[nextbit(placed)].conflict;
        return available;
    }
    string name(int i)const{
        return string(1,char('a'+i%m%(w-1)))+to_string(1+i%m/(w-1))+(i<m?"h":"v");
    }
    uint64_t cases=0,compared=0,extended=0;
    int smallest=100,minavail=128;
    void check(U placed,U available,int count,bool extend=false){
        ++cases;
        auto u=dual(placed);
        int total=0;
        while(available){
            int j=nextbit(available);
            auto s=wall[j];
            auto b=board(placed|bit(j));
            // The component partition is preserved exactly when both
            // deleted edges can be replaced by walks in the smaller graph.
            bool intact=b.same(s.a,s.b)&&b.same(s.d,s.e);
            assert(intact==safe(u,j));
            ++compared;total+=intact;
        }
        assert(total>=required-count);
        if(!total)smallest=min(smallest,count);
        if(count==required-1)minavail=min(minavail,total);
        if(!extend)return;
        auto b=board(placed);
        while(count<required){
            auto v=dual(placed);
            U left=legal(placed);int i=-1;
            while(left){
                int j=nextbit(left);
                if(safe(v,j)){i=j;break;}
            }
            assert(i>=0);
            placed|=bit(i);++count;++extended;
        }
        auto end=board(placed);
        for(int x=0;x<n;x++)for(int y=0;y<x;y++)assert(b.same(x,y)==end.same(x,y));
    }
    void enumerate(U placed,U available,U todo,int count){
        check(placed,available,count);
        while(todo){
            int i=nextbit(todo);
            auto next=available&~wall[i].conflict;
            enumerate(placed|bit(i),next,todo&next,count+1);
        }
    }
    void sample(int times,mt19937& gen){
        vector<int> order(2*m);
        iota(order.begin(),order.end(),0);
        for(int rep=0;rep<times;rep++){
            shuffle(order.begin(),order.end(),gen);
            int count=0,target=rep%2?20:rep/2%21;
            U placed=0,available=all;
            for(int i:order)if(count<target&&(available&bit(i))){
                placed|=bit(i);available&=~wall[i].conflict;++count;
            }
            assert(target==count);
            check(placed,available,count,true);
        }
    }
    void report(bool sampled){
        printf("%dx%d %s layouts %lu geometric candidates %lu guaranteed extension to %d",
               w,h,sampled?"sample":"all",cases,compared,required);
        if(!sampled)printf(" smallest with no component-preserving wall %d",smallest);
        else printf(" minimum choices observed at 20 walls %d extension steps %lu",minavail,extended);
        puts("");fflush(stdout);
    }
};
#ifndef SAFEWALL_LIBRARY
int main(int argc,char**argv){
#ifdef NDEBUG
    fprintf(stderr,"Tests need assertions enabled.\n");return 2;
#endif
    mt19937 gen(20261221);
    for(auto [w,h]:vector<pair<int,int>>{{3,3},{3,5},{4,4},{4,5},{4,6},{5,5}}){
        Grid g(w,h);
        g.enumerate(0,g.all,g.all,0);g.report(false);
    }
    Grid g(9,9);
    int trials=argc==2?atoi(argv[1]):10000;
    assert(trials>=1);
    g.sample(trials,gen);g.report(true);
    // A witness outside the 20-wall game. It limits how far the
    // component-preserving placement guarantee can be extended.
    U witness=0;
    for(const char* label:{"a1h","f1h","c2h","a3h","e3h","g3h","c4h","b6h","d6h","h6h","c8h","h8h","c1v","f2v","d3v","h3v","f4v","c5v","a6v","e6v","g6v","c7v","f8v"}){
        auto left=g.legal(witness);
        int before=__builtin_popcountl(uint64_t(witness))+__builtin_popcountl(uint64_t(witness>>64));
        while(left){
            int i=nextbit(left);
            if(g.name(i)==label){witness|=bit(i);break;}
        }
        assert(__builtin_popcountl(uint64_t(witness))+__builtin_popcountl(uint64_t(witness>>64))==before+1);
    }
    auto count=g.compared;
    g.check(witness,g.legal(witness),23);
    assert(g.smallest==23);
    printf("9x9 witness with 23 walls. All %lu geometric candidates disconnect previously joined squares.\n",g.compared-count);
}
#endif
