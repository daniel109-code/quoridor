// Complete two-player Quoridor, by wall layers. C++20 with OpenMP.
// Coordinates start at a1 on Player 1's home row. Player 1 advances toward rank H.
// The key has low (W-1)*(H-1) bits horizontal, then vertical. No hash-only hits.
#include <algorithm>
#include <array>
#include <bit>
#include <cassert>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
#ifdef EXACT_PACK
#include <zstd.h>
#include <filesystem>
#endif
#ifdef _OPENMP
#include <omp.h>
#else
[[maybe_unused]] static void omp_set_num_threads(int){}
[[maybe_unused]] static double omp_get_wtime(){
    using namespace std::chrono;
    return duration<double>(steady_clock::now().time_since_epoch()).count();
}
#endif
using namespace std;
using U = uint64_t;
#ifdef WIDE_EXACT
using B = uint64_t;
#else
using B = uint32_t;
#endif
using V = uint8_t;
using Key = uint64_t;
int w,h,n,m,k,lim,low,high,nextLow,nextHigh;
// Starting with T walls between the players is equivalent to debiting
// 2k-T units without putting additional barriers on the board.
int startingDebit=0;
bool totals=false;
constexpr int MAXN=sizeof(B)*8, MAXP=MAXN*MAXN;
constexpr V Draw=128;
U all,ban[64],reflect[64];
B down[64],rightward[64],downAll,rightAll,first,last,sqFlip[MAXN];
int delta[4],flip[MAXN];
template<class T> constexpr T bit(int i){return T(1)<<i;}
struct Bits {
    U x;
    struct Iter{
        U b;
        int operator*() const{return countr_zero(b);}
        void operator++(){b&=b-1;}
        bool operator!=(const Iter& other)const{return b!=other.b;}
    };
    Iter begin()const{return {x};} Iter end()const{return {0};}
};
struct Layer {
    struct Entry {U key;size_t off;B a,b;};
    vector<Entry> boards;
    vector<uint32_t> slots;
    V *data=nullptr;
    size_t sz=0;
    size_t hash(U a) const {
        return (a*0x9e3779b97f4a7c15ull)>>(64-countr_zero(slots.size()));
    }
    void index(){
        slots.assign(bit_ceil(2*boards.size()+1),0);
        for(unsigned i=0;i<boards.size();i++){
            size_t j=hash(boards[i].key);
            while(slots[j])j=(j+1)&(slots.size()-1);
            slots[j]=i+1;
        }
    }
    const Entry& get(U key)const{
        size_t j=hash(key);
        for(;;){
            uint32_t i=slots[j];
            if(!i)abort();
            if(boards[i-1].key==key)return boards[i-1];
            j=(j+1)&(slots.size()-1);
        }
    }
    ~Layer(){free(data);}
};
struct Edges{
    B d,r;
    Edges(U key):d(downAll),r(rightAll){
        for(int i:Bits{key}){d&=~down[i];r&=~rightward[i];}
    }
    B reach(B v)const{
        B old;
        do{old=v;v|=((v&d)<<w)|((v>>w)&d)|((v&r)<<1)|((v>>1)&r);}while(old!=v);
        return v;
    }
};
U mirror(U key){U f=0;for(int i:Bits{key})f|=reflect[i];return f;}
B mirrorCells(B x){B b=0;for(int i:Bits{x})b|=sqFlip[i];return b;}
void enumerate(vector<vector<U>>&v,U a,U key,U rev,int l){
    if(key<=rev)v[l].push_back(key);
    if(l==lim)return;
    while(a){
        int i=countr_zero(a);a&=a-1;
        enumerate(v,a&~ban[i],key|bit<U>(i),rev|reflect[i],l+1);
    }
}
U available(U key){
    U a=all;
    for(int i:Bits{key})a&=~ban[i];
    return a;
}
string name(int p){return string(1,'a'+p%w)+to_string(p/w+1);}
string wallName(int i){
    return name(i%m/(w-1)*w+i%(m)%(w-1))+(i<m?"h":"v");
}
void init(){
    n=w*h;m=(w-1)*(h-1);lim=min(m,2*k-startingDebit);
    if(w<2||h<3||n>MAXN||2*m>=64||k<0||k>30)abort();
    all=bit<U>(2*m)-1;
    first=bit<B>(w)-1;last=first<<(n-w);
    delta[0]=1;delta[1]=-1;delta[2]=w;delta[3]=-w;
    for(int i=0;i<n;i++){flip[i]=i/w*w+(w-1-i%w);sqFlip[i]=bit<B>(flip[i]);}
    for(int i=0;i<m;i++){
        int y=i/(w-1),x=i%(w-1),j=y*w+x;
        downAll|=down[i]=B(3)<<j;
        rightAll|=rightward[i+m]=(bit<B>(w)|1)<<j;
        int s=y*(w-1)+w-2-x;
        reflect[i]=bit<U>(s);reflect[i+m]=bit<U>(s+m);
    }
    for(int i=0;i<2*m;i++)for(int j=0;j<2*m;j++)
        if(i%m==j%m||(down[i]&down[j])||(rightward[i]&rightward[j]))ban[i]|=bit<U>(j);
}
struct Moves{
    uint16_t to[5];int8_t count;
};
// P1 win with t of P1's own moves left has value 255-t.
// P2 win with t of P2's own moves left has value t. 128 means unresolved/drawn.
int plies(int v,int turn){
    if(v==Draw)return -1;
    return v>Draw?2*(255-v)-(turn==1):2*v-(turn==2);
}
void show(string label,int value,int turn){
    printf("%s %s %d\n",label.c_str(),value==Draw?"D":value>Draw?"P1":"P2",plies(value,turn));
}
inline V betterA(int v){if(v==Draw+1)abort();return v-(v>Draw);}
inline V betterB(int v){if(v==Draw-1)abort();return v+(v<Draw);}
struct Local {
    int nr,nc,len,at[MAXN][MAXN],col[MAXN];
    Moves ma[MAXP],mb[MAXP];
    B adj[MAXN],jump[MAXN][MAXN];
    V ca[MAXP+1],cb[MAXP+1];
    V wa[32][MAXP],wb[32][MAXP];
    int pa[MAXP],pb[MAXP];
    int iters=0;
    void prep(U mask,B a,B b){
        Edges e(mask);
        B dirs[]={e.r,e.r<<1,e.d,e.d<<w};
        for(int i=0;i<n;i++){
            adj[i]=0;
            for(int j=0;j<4;j++)if(dirs[j]&bit<B>(i))adj[i]|=bit<B>(i+delta[j]);
        }
        for(int i=0;i<n;i++)for(int j:Bits{adj[i]}){
            int z=j+(j-i);
            jump[i][j]=(z>=0&&z<n&&(adj[j]&bit<B>(z)))?bit<B>(z):adj[j]^bit<B>(i);
        }
        nr=popcount(a);nc=popcount(b);len=nr*nc;
        int l=0;
        for(int y:Bits{b})col[y]=l++;
        l=0;
        for(int x:Bits{a})for(int y:Bits{b}){
            at[x][y]=l;pa[l]=x;pb[l]=y;l++;
        }
        for(int i=0;i<len;i++){
            int x=pa[i],y=pb[i];
            B p=adj[x],q=adj[y];
            if(p&bit<B>(y)){
                p=(p^bit<B>(y))|jump[x][y];
                q=(q^bit<B>(x))|jump[y][x];
            }
            int u=0,v=0;
            for(int j:Bits{p})ma[i].to[u++]=last&bit<B>(j)?len:at[j][y];
            for(int j:Bits{q})mb[i].to[v++]=first&bit<B>(j)?len:at[x][j];
            if(u>5||v>5||!u||!v)abort();
            ma[i].count=u;mb[i].count=v;
        }
    }
    void walls(const Layer& child,U mask,B a,B b,int l){
        int r=high-low+1;
        for(int t=0;t<r;t++){memset(wa[t],0,len);memset(wb[t],255,len);}
        U rev=mirror(mask);
        for(int i:Bits{available(mask)}){
            U c=mask|bit<U>(i),d=rev|reflect[i];
            bool mir=d<c;
            const auto &s=child.get(min(c,d));
            B x=mir?mirrorCells(s.a):s.a,y=mir?mirrorCells(s.b):s.b;
            if(!x||!y)continue;
            int width=popcount(y),span=width*popcount(x);
            int order[MAXN],offset[MAXN],cnt=0;
            for(int j:Bits{y}){
                order[cnt]=col[j];
                offset[cnt]=mir?popcount(s.b&(sqFlip[j]-1)):cnt; ++cnt;
            }
            int z=0;
            for(int j:Bits{x}){
                int base=at[j][countr_zero(b)];
                int row=mir?popcount(s.a&(sqFlip[j]-1)):z;
                ++z;
                auto p=child.data+s.off+row*width*2;
                for(int t=0;t<r;t++){
                    int spent=low+t;
                    if(spent<k){
                        auto q=p+2*span*(spent+1-nextLow)+width;
                        for(int f=0;f<cnt;f++)wa[t][base+order[f]]=max(wa[t][base+order[f]],q[offset[f]]);
                    }
                    if(l+startingDebit-spent<k){
                        auto q=p+2*span*(spent-nextLow);
                        for(int f=0;f<cnt;f++)wb[t][base+order[f]]=min(wb[t][base+order[f]],q[offset[f]]);
                    }
                }
            }
        }
    }
    void solve(int t,V* out){
        memset(ca,Draw,len);memset(cb,Draw,len);
        ca[len]=0;cb[len]=255;
        int rounds=0;
        while(true){
            bool ch=false;
            for(int i=0;i<len;i++){
                const auto& mv=ma[i];
                int v=max(wa[t][i],cb[mv.to[0]]);
                for(int j=1;j<mv.count;j++)v=max(v,(int)cb[mv.to[j]]);
                v=betterA(v);
                ch|=ca[i]!=v;ca[i]=v;
            }
            for(int i=0;i<len;i++){
                const auto& mv=mb[i];
                int v=min(wb[t][i],ca[mv.to[0]]);
                for(int j=1;j<mv.count;j++)v=min(v,(int)ca[mv.to[j]]);
                v=betterB(v);
                ch|=cb[i]!=v;cb[i]=v;
            }
            rounds++;
            if(!ch)break;
            if(rounds>1000)abort();
        }
        iters+=rounds;
        for(int i=0;i<len;i+=nc){
            memcpy(out+2*i,ca+i,nc);memcpy(out+2*i+nc,cb+i,nc);
        }
    }
    void root(const Layer* child,int spent){
        if(totals)printf("stocks %d %d\n",k-spent,k-startingDebit+spent);
        int x=w/2,y=n-w+x,u=at[x][y];
        show("root",ca[u],1);
        for(int j=0;j<ma[u].count;j++){
            int v=ma[u].to[j];show(name(pa[v]),betterA(cb[v]),1);
        }
        if(spent==k)return;
        for(int i=0;i<2*m;i++){
            auto z=bit<U>(i);bool mir=reflect[i]<z;
            const auto&s=child->get(min(z,reflect[i]));
            B a=mir?sqFlip[x]:bit<B>(x),b=mir?sqFlip[y]:bit<B>(y);
            if(!(s.a&a)||!(s.b&b))continue;
            int off=((popcount(s.a)*2*(spent+1-nextLow)+2*popcount(s.a&(a-1))+1)*popcount(s.b)+popcount(s.b&(b-1)));
            show(wallName(i),betterA(child->data[s.off+off]),1);
        }
    }
};
#ifndef EXACT_NO_MAIN
int main(int argc,char**argv){
    if(argc<4){fprintf(stderr,"usage: exact width height stock [threads [--total T]]\n");return 2;}
    w=atoi(argv[1]);h=atoi(argv[2]);k=atoi(argv[3]);
    omp_set_num_threads(argc>4?atoi(argv[4]):4);
    if(argc>5){
        if(argc!=7||string(argv[5])!="--total"||k<0||k>30)return 2;
        totals=true;
        int n=atoi(argv[6]);
        if(n<0||n>2*k)return 2;
        startingDebit=2*k-n;
    }
    init();
#ifdef EXACT_PACK
    const auto target=getenv("Q_KEEP");
    if(target&&!std::filesystem::create_directory(target)){
        fprintf(stderr,"Q_KEEP requires a new directory\n");
        return 2;
    }
#endif
    double start=omp_get_wtime();
    printf("width=%d height=%d walls=%d\n",w,h,k);fflush(stdout);
    vector<vector<U>> layouts(lim+1);
    enumerate(layouts,all,0,0,0);
    Layer* child=nullptr;
    for(int l=lim;l>=0;l--){
        auto cur=new Layer;
        low=max(0,l+startingDebit-k);high=min(k,l+startingDebit);int r=high-low+1;
        auto& keys=layouts[l];
        cur->boards.resize(keys.size());
        #pragma omp parallel for schedule(static)
        for(size_t i=0;i<keys.size();i++){
            U key=keys[i];
            Edges e(key);
            cur->boards[i]={key,0,e.reach(last)^last,e.reach(first)^first};
        }
        for(auto& s:cur->boards){s.off=cur->sz;cur->sz+=popcount(s.a)*popcount(s.b)*r*2;}
        vector<U>().swap(keys);
        long long iter=0;
        auto compute=[&](size_t begin,size_t end,V* dest,size_t base){
            #pragma omp parallel reduction(+:iter)
            {
                Local g;
                #pragma omp for schedule(dynamic,64)
                for(size_t i=begin;i<end;i++){
                    auto& s=cur->boards[i];
                    if(!s.a||!s.b)continue;
                    g.prep(s.key,s.a,s.b);
                    if(l<lim)g.walls(*child,s.key,s.a,s.b,l);
                    else for(int t=0;t<r;t++){memset(g.wa[t],0,g.len);memset(g.wb[t],255,g.len);}
                    for(int t=0;t<r;t++){
                        g.solve(t,dest+(s.off-base)+2*t*g.len);
                        if(!l)g.root(child,low+t);
                    }
                }
                iter+=g.iters;
            }
        };
        auto allocate=[&](){
            cur->data=(V*)malloc(cur->sz+32);
            if(!cur->data)abort();
        };
#ifdef EXACT_PACK
        // Chunk only the output. The previously solved child layer stays
        // available for random access during every block of this layer.
        if((cur->sz>EXACT_PACK&&child)||(target&&cur->sz)){
            FILE* fp=nullptr;
            if(target){
                auto label=string(target)+"/"+to_string(l)+".zst";
                fp=fopen(label.c_str(),"wbx");
                if(!fp)abort();
            }
            struct Block{size_t base,bytes;vector<V> data;};
            vector<Block> saved;
            size_t total=0;
            auto context=ZSTD_createCCtx();
            if(!context||ZSTD_isError(ZSTD_CCtx_setParameter(context,ZSTD_c_compressionLevel,1))||
               ZSTD_isError(ZSTD_CCtx_setParameter(context,ZSTD_c_checksumFlag,1)))abort();
            auto offset=[&](size_t end){
                return end<cur->boards.size()?cur->boards[end].off:cur->sz;
            };
            for(size_t begin=0;begin<cur->boards.size();){
                size_t base=offset(begin),end=begin+1;
                while(end<cur->boards.size()&&offset(end)-base<(16ul<<20))++end;
                size_t count=offset(end)-base;
                if(count){
                    vector<V> plain(count+32),packed(ZSTD_compressBound(count));
                    compute(begin,end,plain.data(),base);
                    size_t used=ZSTD_compress2(context,packed.data(),packed.size(),plain.data(),count);
                    if(ZSTD_isError(used))abort();
                    if(fp&&fwrite(packed.data(),1,used,fp)!=used)abort();
                    saved.push_back({base,count,{packed.begin(),packed.begin()+used}});
                    total+=used;
                }
                begin=end;
            }
            if(fp&&fclose(fp))abort();
            ZSTD_freeCCtx(context);
            delete child;
            allocate();
            while(!saved.empty()){
                auto& z=saved.back();
                if(ZSTD_decompress(cur->data+z.base,z.bytes,z.data.data(),z.data.size())!=z.bytes)abort();
                saved.pop_back();
            }
            fprintf(stderr,"compressed output %zu bytes from %zu\n",total,cur->sz);
        }else
#endif
        {
            allocate();
            compute(0,cur->boards.size(),cur->data,0);
            delete child;
        }
        child=cur;
        nextLow=low;nextHigh=high;
        if(l)cur->index();
        fprintf(stderr,"layer %2d layouts %8zu stocks %2d bytes %11zu rounds %12lld elapsed %.3fs\n",l,cur->boards.size(),r,cur->sz,iter,omp_get_wtime()-start);
    }
    delete child;
}
#endif
