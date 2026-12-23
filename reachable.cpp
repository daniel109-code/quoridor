// Row transfer counts of legal and reachable Quoridor positions.
// See REACHABILITY.md. Requires a C++20 compiler and a 64-bit target.
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <map>
#include <memory>
#include <stdexcept>
#include <unordered_map>
#include <vector>
namespace symgame {
using namespace std;
using Count=uint64_t;
using Code=uint64_t;
struct Strip {
    static constexpr int SiteA=16,Base=32;
    int w,h,a,b;
    Strip(int w,int h,int a=-1,int b=-1):w(w),h(h),a(a<0?w/2:a),b(b<0?w/2:b){
        if(w<2||h<2||w>9||h>9||this->a<0||this->a>=w||this->b<0||this->b>=w)throw invalid_argument("start");
    }
    struct State{
        uint16_t barriers=0;
        uint8_t c[9]{};
    };
    Code pack(const State& s)const{
        Code t=s.barriers;
        for(int i=w-1;i>=0;i--)t=(t<<6)|s.c[i];
        return t;
    }
    State unpack(Code t)const{
        State s;
        for(int i=0;i<w;i++){s.c[i]=t&63;t>>=6;}
        s.barriers=t;
        return s;
    }
    State start()const{
        State s;
        for(int i=0;i<w;++i)s.c[i]=i|Base|(i==a?SiteA:0);
        return s;
    }
    void merge(State& s,int j)const{
        int u=s.c[j],v=s.c[j+1];
        if(u==v)return;
        int code=min(u&15,v&15)|((u|v)&48);
        for(int i=0;i<w;i++)if(s.c[i]==u||s.c[i]==v)s.c[i]=code;
    }
    bool replace(State& s,int j)const{
        int p=s.c[j];s.c[j]=j;
        if((p&15)==j){
            int sub=-1;
            for(int i=0;i<w;++i)if(i!=j&&s.c[i]==p){
                if(sub<0)sub=i|(p&48);
                s.c[i]=sub;
            }
            if(sub<0&&(p&SiteA))return false;
        }
        return true;
    }
    // Process wall slots in the order of the bottom-left cell, row by row.
    // The top bit records a horizontal piece from the preceding slot.
    // Bit j records a vertical piece from the preceding row at column j.
    bool step(State& s,int col,int action)const{
        int flag=1<<col,carry=1<<(w-1);
        bool prevH=s.barriers&carry,prevV=s.barriers&flag;
        if((action==1&&prevH)||(action==2&&prevV))return false;
        if(action!=2&&!prevV)merge(s,col);
        if((action==1||prevH)&&!replace(s,col))return false;
        s.barriers&=~(flag|carry);
        if(action==2)s.barriers|=flag;
        if(action==1){
            if(col<w-2)s.barriers|=carry;
            else if(!replace(s,w-1))return false;
        }
        return true;
    }
    bool finish(State s)const{
        // A's component touched this frontier or step() would have rejected.
        // On the top row only the last set of vertical pieces can separate cells.
        for(int x=0;x<w-1;x++)if(!(s.barriers&(1<<x)))merge(s,x);
        return s.c[b]&Base;
    }
    struct Hash{
        size_t operator()(Code t)const{
            t^=t>>30;t*=0xbf58476d1ce4e5b9ull;t^=t>>27;t*=0x94d049bb133111ebull;
            return t^(t>>31);
        }
    };
    using Terms=array<Count,21>;
    Terms count(int maxWalls,size_t maxEntries,size_t& peak,bool verbose=false)const{
        unordered_map<Code,Terms,Hash> current,next;
        current[pack(start())][0]=1;
        for(int j=0;j<(w-1)*(h-1);j++){
            next.clear();
            for(auto& [key,poly]:current){
                auto s=unpack(key);
                for(int d=0;d<3;d++){
                    auto q=s;
                    if(!step(q,j%(w-1),d))continue;
                    int cost=d!=0;Terms* dest=nullptr;
                    for(int i=0;i<=min(j,maxWalls-cost);i++)if(poly[i]){
                        if(!dest)dest=&next[pack(q)];
                        (*dest)[i+cost]+=poly[i];
                    }
                }
            }
            if(next.size()>maxEntries)throw overflow_error("peak limit");
            current.swap(next);
            peak=max(peak,current.size());
            if(verbose)fprintf(stderr,"row %d col %d states %zu cpu %.3f\n",j/(w-1),j%(w-1),current.size(),double(clock())/CLOCKS_PER_SEC);
        }
        Terms result{};
        for(auto& [key,poly]:current)if(finish(unpack(key)))for(int i=0;i<=maxWalls;++i)result[i]+=poly[i];
        return result;
    }
};

struct Barrier{
    using Code=uint64_t;
    static constexpr int AL=8,AR=16,BL=32,BR=64;
    static constexpr int tags[8]={0,AL,AR,BL,BR,AL|BL,AL|BR,AR|BL};
    int w,h,a,b;
    Barrier(int n,int m,int a=-1,int b=-1):w(n-1),h(m-1),a(a<0?n/2:a),b(b<0?n/2:b){
        if(w<1||h<1||w>8||h>8||this->a<0||this->a>w||this->b<0||this->b>w)throw invalid_argument("start");
    }
    struct State{
        uint16_t carry=0;
        uint8_t c[8]{};
    };
    static int encode(int p){
        int j=p&7;
        switch(p&~7){
            case 0:return j;
            case AL:return j+8;
            case AR:return j+16;
            case BL:return j+24;
            case BR:return j+32;
            case AL|BL:return 40;
            case AL|BR:return 41;
            case AR|BL:return 42;
            case AR|BR:return 43;
            default:abort();
        }
    }
    static int decode(int t){
        if(t>=40)return (t<42?AL:AR)|(t%2?BR:BL);
        return (t&7)|tags[t>>3];
    }
    Code pack(const State& s)const{
        Code t=s.carry;
        for(int i=w-1;i>=0;i--)t=(t<<6)|encode(s.c[i]);
        return t;
    }
    State unpack(Code t)const{
        State s;
        for(int i=0;i<w;i++){s.c[i]=decode(t&63);t>>=6;}
        s.carry=t;return s;
    }
    State start()const{
        State s;for(int i=0;i<w;++i)s.c[i]=i;return s;
    }
    static bool both(int mask){return (mask&(AL|AR))&&(mask&(BL|BR));}
    bool step(State& s,int j,int k)const{
        int x=j%w,y=j/w;
        int flag=1<<x,hflag=1<<w;
        bool prevH=s.carry&hflag,prevV=s.carry&flag;
        if((k==1&&prevH)||(k==2&&prevV))return false;
        int ends=0;
        if(k==1&&x==0)ends|=AL|BL;
        if(k==1&&x==w-1)ends|=AR|BR;
        if(k==2&&y==0)ends|=x<a?AL:AR;
        if(k==2&&y==h-1)ends|=x<b?BL:BR;
        if(k!=2&&!prevV){
            int p=s.c[x];
            if((p&7)==x&&!both(p)){
               int sub=-1;
               for(int i=x+1;i<w;i++)if(s.c[i]==p){
                    if(sub<0)sub=i|(p&~7);
                    s.c[i]=sub;
               }
            }
            s.c[x]=x;
        }
        int u=s.c[x],v=(x&&(k==1||prevH))?s.c[x-1]:u;
        int tag=ends|((u|v)&~7);
        if((tag&(AL|AR))==(AL|AR)||(tag&(BL|BR))==(BL|BR))return false;
        if(u!=v||ends){
            int code=tag|(both(tag)?0:min(u&7,v&7));
            for(int i=0;i<w;i++)if(s.c[i]==u||s.c[i]==v)s.c[i]=code;
        }
        s.carry&=~(flag|hflag);
        if(k==2&&y<h-1)s.carry|=flag;
        if(k==1&&x<w-1)s.carry|=hflag;
        return true;
    }
    struct Hash{
        size_t operator()(Code t)const{
            t^=t>>30;t*=0xbf58476d1ce4e5b9ull;t^=t>>27;t*=0x94d049bb133111ebull;
            return t^(t>>31);
        }
    };
    template<class T>
    array<T,21> count(int maxWalls,size_t maxEntries,size_t& peak,bool verbose=false)const{
        using Terms=array<T,21>;
        unordered_map<Code,Terms,Hash> current,next;
        current[pack(start())][0]=1;
        for(int j=0;j<w*h;j++){
            next.clear();
            for(auto& [key,poly]:current){
                auto s=unpack(key);
                for(int d=0;d<3;d++){
                    auto q=s;
                    if(!step(q,j,d))continue;
                    int cost=d!=0;Terms* dest=nullptr;
                    for(int i=0;i<=min(j,maxWalls-cost);i++)if(poly[i]){
                        if(!dest)dest=&next[pack(q)];
                        (*dest)[i+cost]+=poly[i];
                    }
                }
            }
            if(next.size()>maxEntries)throw overflow_error("peak limit");
            current.swap(next);
            peak=max(peak,current.size());
            if(verbose)fprintf(stderr,"row %d col %d states %zu cpu %.3f\n",j/w,j%w,current.size(),double(clock())/CLOCKS_PER_SEC);
        }
        Terms result{};
        for(auto& [key,poly]:current)for(int i=0;i<=maxWalls;++i)result[i]+=poly[i];
        return result;
    }
};

using U=uint64_t;
struct Summary: Strip{
    using Strip::Strip;
    struct Record{
        int lo=30,hi=-1;
        U* values=nullptr;
        uint8_t width=2,column[9]{};
        int index(int p)const{return p<2?p:column[p-2];}
        void init(Code key,int w){
            for(int z=0;z<w;z++,key>>=6)
                if((key&(63^SiteA))==U(z))column[z]=width++;
        }
    };
    struct Layer {
        using Bucket=unordered_map<Code,Record,Hash>;
        Bucket pairs;
        vector<unique_ptr<U[]>> blocks;
        int used=0;
        size_t bytes=0;
        void space(){
            constexpr int cap=1<<18;
            for(auto& [key,r]:pairs){
                int len=(r.hi-r.lo+1)*r.width;
                assert(len>0&&len<=cap);
                if(blocks.empty()||used+len>cap){
                    blocks.emplace_back(make_unique<U[]>(cap));
                    used=0;
                }
                r.values=&blocks.back()[used];used+=len;
                bytes+=sizeof(U)*len;
            }
        }
        void clear(){pairs.clear();blocks.clear();bytes=used=0;}
    };
    // Process exactly one vertex at a time. Returning 0 rejects a partial layout.
    // The map says where each component's unresolved southbound count went.
    bool transfer(const State& now,int col,int action,bool mark,State& s,int* map)const{
        int flag=1<<col,carry=1<<(w-1);
        bool hasRight=col+1<w;
        bool prevH=now.barriers&carry,prevV=hasRight&&(now.barriers&flag);
        if((action==1&&prevH)||(action==2&&prevV))return false;
        s=now;
        if(mark){
            int m=s.c[col];for(int i=0;i<w;i++)if(s.c[i]==m)s.c[i]|=SiteA;
        }
        if(hasRight&&action!=2&&!prevV)merge(s,col);
        bool cut=action==1||prevH;
        auto before=s;
        if(cut&&!replace(s,col))return false;
        s.barriers&=~(flag|carry);
        if(action==2)s.barriers|=flag;
        if(action==1)s.barriers|=carry;
        if(map){
            for(int i=0;i<w;i++)map[i]=-1;
            for(int i=0;i<w;i++){
                if(i==col&&cut)continue;
                int dest=s.c[i]&Base?1:2+(s.c[i]&15);
                map[now.c[i]&15]=dest;
                if(before.c[i]==before.c[col])map[now.c[col]&15]=dest;
            }
            if(now.c[col]&Base)map[now.c[col]&15]=1;
        }
        return true;
    }
    template<class Action>
    void successors(Code code,int col,bool marking,Action act)const{
        auto now=unpack(code);
        bool has=false;for(int i=0;i<w;i++)has|=(now.c[i]&SiteA)!=0;
        for(int choice=0;choice<(col+1<w?3:1);++choice){
            for(int mark=0;mark<=int(marking&&!has);++mark){
                State s;
                if(!transfer(now,col,choice,mark,s,nullptr))continue;
                act(pack(s),choice!=0);
            }
        }
    }
    // Count ordered pairs of distinct nonterminal pawn locations, each with a path.
    // For the southbound pawn retain only first moments per live component.
    auto calculate(int maxWalls,int verbose,size_t maxBytes)const{
        using Result=array<U,21>;
        if(w>7||h>7||maxWalls>20||maxWalls<0)throw invalid_argument("bounds");
        Layer l[2];auto s0=start();s0.c[a]^=SiteA;
        auto& root=l[0].pairs[pack(s0)];
        root.lo=root.hi=0;root.init(pack(s0),w);l[0].space();root.values[0]=1;
        int ix=0;size_t peak=0;
        for(int y=0;y<h-1;y++)for(int x=0;x<w;x++){
            Layer& cur=l[ix];Layer& next=l[1-ix];
            for(auto& [code,r]:cur.pairs){
                successors(code,x,true,[&](Code out,int inc){
                    if(r.lo+inc>maxWalls)return;
                    auto& q=next.pairs[out];q.lo=min(q.lo,r.lo+inc);q.hi=max(q.hi,min(maxWalls,r.hi+inc));
                });
            }
            size_t needed=0;
            for(auto& [code,s]:next.pairs){
                s.init(code,w);
                needed+=sizeof(U)*(s.hi-s.lo+1)*s.width;
            }
            peak=max(peak,cur.bytes+needed);
            if(peak>maxBytes)throw overflow_error("memory limit");
            next.space();
            if(verbose)fprintf(stderr,"row %d col %d states %zu memory %.2f peak %.2f cpu %.2f\n",y,x,next.pairs.size(),needed*1e-6,peak*1e-6,double(clock())/CLOCKS_PER_SEC);
            for(auto& [code,r]:cur.pairs){
                auto now=unpack(code);
                bool has=false;for(int i=0;i<w;i++)has|=(now.c[i]&SiteA)!=0;
                for(int choice=0;choice<(x+1<w?3:1);++choice){
                    int inc=choice!=0;if(r.lo+inc>maxWalls)continue;
                    for(int mark=0;mark<=int(!has);++mark){
                        State s;int dst[9]{};
                        if(!transfer(now,x,choice,mark,s,dst))continue;
                        auto& q=next.pairs.at(pack(s));
                        auto* in=r.values;
                        auto* out=q.values+(r.lo+inc-q.lo)*q.width;
                        int pos=q.index(dst[now.c[x]&15]);if(!pos)abort();
                        int last=min(r.hi,maxWalls-inc);
                        // Slot zero counts layouts. Slot one counts candidates
                        // already connected to the bottom row.
                        for(int i=r.lo;i<=last;i++,out+=q.width,in+=r.width){
                            out[0]+=in[0];out[1]+=in[1];
                            if(y&&!mark&&pos>=0)out[pos]+=in[0];
                        }
                        for(int z=0;z<w;z++)if(dst[z]>=0&&(now.c[z]&~SiteA)==z){
                            auto field=q.index(dst[z]);if(!field||!r.column[z])abort();
                            out=q.values+(r.lo+inc-q.lo)*q.width+field;in=r.values+r.column[z];
                            for(int i=0;i<=last-r.lo;i++)out[i*q.width]+=in[i*r.width];
                        }
                    }
                }
            }
            cur.clear();ix=1-ix;
        }
        Result sum{};
        for(auto& [key,e]:l[ix].pairs){
            auto s=unpack(key);auto old=s;
            bool marked=false;for(int x=0;x<w;x++)marked|=!!(s.c[x]&SiteA);
            if(!marked)continue;
            for(int x=0;x<w-1;x++)if(!(s.barriers&(1<<x)))merge(s,x);
            int top=0;
            for(int x=0;x<w;x++)top+=!!(s.c[x]&Base);
            auto* q=e.values;
            for(int i=e.lo;i<=e.hi;i++,q+=e.width){
                U total=q[1]+q[0]*top;
                for(int x=0;x<w;x++)if(old.c[x]==x||old.c[x]==(x|SiteA)){
                    if(s.c[x]&Base)total+=q[e.column[x]];
                }
                sum[i]+=total;
            }
        }
        return sum;
    }
};
struct Incoming:Summary{
    using Summary::Summary;
    struct Test {
        uint8_t want=0,mask=0;
        bool mark=false;
        int next=0;
        auto operator<=>(const Test&)const=default;
    };
    struct Tag{int idx,coef;};
    struct Edge{int dst,bit;};
    vector<vector<Tag>> begin;
    vector<vector<Test>> test;
    bool noNeighbor;
    using Pattern=array<Test,49>;
    vector<map<Test,int>> dict;
    void add(Pattern p,int mult){
        int next=1;
        int start=-1;
        for(int i=w*h-1;i>=0;i--){
            auto r=p[i];
            if(r.mask||r.mark)start=i;
            if(start<0)continue;
            r.next=next;
            auto [it,ok]=dict[i].try_emplace(r,test[i].size());
            if(ok)test[i].push_back(r);
            next=it->second;
        }
        // Recreate the suffix after the first actual interest.
        if(start<0)abort();
        for(int i=0;i<start;i++)next=test[i][next].next;
        begin[start].push_back({next,mult});
    }
    int to(int v,int d)const{
        int x=v%w,y=v/w;
        if(d==0)return y+1==h?-1:v+w;
        if(d==1)return x+1==w?-1:v+1;
        if(d==2)return y==0?-1:v-w;
        if(d==3)return x==0?-1:v-1;
        abort();
    }
    void require(Pattern& p,int v,int d,bool open)const{
        int z=to(v,d);
        if(z<0){if(open)abort();return;}
        int at=min(v,z),bit=1<<(d&1);
        auto& e=p[at];
        if((e.mask&bit)&&bool(e.want&bit)!=open)abort();
        if(open)e.want|=bit;
        e.mask|=bit;
    }
    void patterns(bool empty){
        noNeighbor=empty;
        begin.clear();test.clear();dict.clear();
        begin.resize(w*h);test.resize(w*h);dict.resize(w*h);
        for(auto& d:test)d.resize(2);
        // B is the last player and aims at row zero. A aims at the high row.
        if(empty){
            for(int col=0;col<=(w-1)/2;col++){
                Pattern p{};
                int pos=w+col;
                p[pos].mark=true; // forbid choosing A on this square
                for(int d=0;d<4;d++)require(p,pos,d,d==2);
                add(p,2*col==w-1?1:2);
            }
            return;
        }
        for(int fixed=w;fixed<(h-1)*w;fixed++){
            int col=fixed%w;
            if(col>(w-1)/2)continue;
            for(int d=0;d<4;d++){
                int dest=to(fixed,d);
                if(dest<w)continue;
                int z=to(fixed,d^2);
                for(int sides=0;sides<4;sides++){
                    Pattern p{};p[fixed].mark=true;
                    for(int i=0;i<4;i++)if(to(dest,i)>=w)require(p,dest,i,i==(d^2));
                    if(z>=w)require(p,fixed,d^2,false);
                    bool can=true;
                    for(int k=0;k<2;k++){
                        int j=(d+1+2*k)%4;
                        int pos=to(fixed,j);
                        bool open=(sides>>k)&1;
                        // A diagonal jump from this side to dest needs the
                        // opposite edge to be shut or off the board.
                        if(open&&(pos<0||(pos>=w&&sides!=3))){can=false;break;}
                        require(p,fixed,j,open);
                    }
                    if(can)add(p,2*col==w-1?1:2);
                }
            }
        }
    }
    using Terms=array<U,11>;
    Terms countMissing(int maxWalls,size_t limit,int verbose){
        int length=w*h;
        using Values=unordered_map<Code,Terms,Hash>;
        Values past,future;
        auto root=start();root.c[a]^=SiteA;
        past[pack(root)][0]=1;
        constexpr Code mask=(1ull<<49)-1;
        size_t peak=0;
        for(int j=0;j<length;j++){
            int x=j%w,y=j/w;
            future.clear();
            bool top=y==h-1;
            for(auto& [key,weights]:past){
                int id=key>>49;
                auto state=unpack(key&mask);
                bool has=false;
                if(noNeighbor)for(int i=0;i<w;i++)has|=(state.c[i]&SiteA)!=0;
                for(int act=0;act<(x+1==w||top?1:3);act++){
                    int cost=act!=0;
                    bool up=!top&&act!=1&&!(state.barriers&(1<<(w-1)));
                    bool right=x+1<w&&act!=2&&!(state.barriers&(1<<x));
                    int bits=up+right*2;
                    Code base[2]{};int valid[2]{-1,-1};
                    auto store=[&](int mark,int label,int mult){
                        if(valid[mark]<0){
                            State s;
                            if(!top)valid[mark]=transfer(state,x,act,mark,s,nullptr);
                            else{
                                if(mark)abort();
                                valid[mark]=1;s=state;
                                if(right)merge(s,x);
                                s.barriers&=~(1<<x);
                            }
                            if(valid[mark])base[mark]=pack(s);
                        }
                        if(!valid[mark])return;
                        if(base[mark]>mask||label>32767)abort();
                        auto combined=base[mark]|(Code(label)<<49);
                        Terms* out=nullptr;
                        for(int i=0;i<=min(maxWalls-cost,j);i++)if(weights[i]){
                            if(!out)out=&future[combined];
                            (*out)[i+cost]+=weights[i]*mult;
                        }
                    };
                    auto accept=[&](int tag,int mult){
                        auto check=test[j][tag];
                        if(((bits^check.want)&check.mask)!=0)return;
                        int dest=tag<2?tag:check.next;
                        if(noNeighbor){
                            store(0,dest,mult);
                            if(!has&&!top&&!check.mark)store(1,dest,mult);
                        }else store(check.mark,dest,mult);
                    };
                    accept(id,1);
                    if(!id)for(auto e:begin[j])accept(e.idx,e.coef);
                }
            }
            peak=max(peak,future.size()+past.size());
            if(verbose)fprintf(stderr,"row %d col %d states %zu peak %zu variants %zu cpu %.3f\n",y,x,future.size(),peak,test[j].size(),double(clock())/CLOCKS_PER_SEC);
            if(peak>limit)throw overflow_error("memory limit");
            future.swap(past);
        }
        Terms result{};
        for(auto& [key,weights]:past){
            if((key>>49)!=1)continue;
            auto q=unpack(key&mask);bool valid=false;
            for(int x=0;x<w;x++)if((q.c[x]&SiteA)&&(noNeighbor||(q.c[x]&Base)))valid=true;
            if(valid)for(int i=0;i<=maxWalls;i++)result[i]+=weights[i];
        }
        return result;
    }
};
}
using namespace symgame;
int main(int argc,char**argv){
    if(argc!=2){
        fprintf(stderr,"usage: reachable N, where 3 <= N <= 7\n");
        return 2;
    }
    int n=atoi(argv[1]);
    if(n<3||n>7)return 2;
    auto print=[&](const char* name,const auto& v){
        printf("%s %d %d",name,n,n);
        for(auto x:v)printf(" %llu",static_cast<unsigned long long>(x));
        puts("");fflush(stdout);
    };
    size_t peak=0;
    auto primal=Strip(n,n).count(20,800000,peak);
    auto dual=Barrier(n,n).count<Count>(20,800000,peak);
    if(primal!=dual)throw runtime_error("disagreement on home positions");
    print("home",primal);
    print("pairs",Summary(n,n).calculate(20,false,1200000000));
    for(int t=0;t<2;t++){
        Incoming s(n,n);
        s.patterns(t==0);
        print(t?"missing1":"missing0",s.countMissing(10,4600000,false));
    }
}
