#include <climits>
// Convert the distance tables to a stream of decisions. Only the standalone
// checker decides if the resulting policy actually proves its claim.
#define EXACT_NO_MAIN
#define EXACT_PACK 1
#include "exact.cpp"
#include <memory>
#include <deque>
#include <tuple>
#include <stdexcept>
#include <cassert>
#include <filesystem>
#if defined(__unix__) || defined(__APPLE__)
#include <sys/mman.h>
#include <unistd.h>
#endif
#include <algorithm>

using namespace std;
string folder;
int stock1,stock2;
vector<vector<U>> layouts;
void demand(bool good,const char*what){if(!good)throw runtime_error(what);}
// Optional folded storage for large distance tables. Swapping the
// players and reversing ranks preserves the game and exchanges the
// two goal distances. Write the index of the earlier partner board
// in the offset field of any omitted layout. The normal mode reads
// the entire table and provides an independent comparison.
constexpr size_t indirect=size_t(1)<<(sizeof(size_t)*8-1);
constexpr size_t across=indirect>>1;
int halfMode=0;
long long beforeFold=0,afterFold=0;
U partner(U g){
    U r=0;
    for(int i:Bits{g}){
        int j=i+(h-2-2*(i%m/(w-1)))*(w-1);
        r|=bit<U>(j);
    }
    return r;
}
int flippedSquare(int x,bool horizontal){
    return horizontal?n-1-x:n-w-2*(x/w)*w+x;
}
int complementScore(int v){return v==Draw?Draw:255-v;}
int field(const Layer&layer,const Layer::Entry&s,int player,int slot,int x,int y){
    auto u=bit<B>(x),v=bit<B>(y);
    demand((s.a&u)&&(s.b&v)&&x!=y,"inaccessible square");
    size_t pos=s.off+((2*slot*popcount(s.a)+2*popcount(s.a&(u-1))+player-1)*popcount(s.b)+popcount(s.b&(v-1)));
    demand(pos<layer.sz,"out of range");
    return layer.data[pos];
}
int foldedField(const Layer&layer,const Layer::Entry&s,int player,int slot,int x,int y,int r){
    bool horizontal=s.off&across;
    const auto& original=layer.boards[s.off&(across-1)];
    return complementScore(field(layer,original,3-player,r-1-slot,
        flippedSquare(y,horizontal),flippedSquare(x,horizontal)));
}
// On hosts with limited RAM let the kernel reclaim cold scores.
struct Stored : Layer {
    bool mapped=false;
    void reserve(){
        if(mapped)throw runtime_error("already allocated");
        auto mode=getenv("Q_MAP");
        if(mode&&strcmp(mode,"0")){
            demand(!strcmp(mode,"1"),"invalid Q_MAP");
#if defined(__unix__) || defined(__APPLE__)
            FILE *fp=tmpfile();
            demand(fp!=nullptr,"temporary file");
            if(ftruncate(fileno(fp),sz+32)){fclose(fp);throw runtime_error("temporary file size");}
            auto p=mmap(nullptr,sz+32,PROT_READ|PROT_WRITE,MAP_SHARED,fileno(fp),0);
            fclose(fp);
            demand(p!=MAP_FAILED,"cannot map scores");
            data=static_cast<V*>(p);mapped=true;return;
#else
            throw runtime_error("Q_MAP needs POSIX file mapping");
#endif
        }
        data=(V*)malloc(sz+32);demand(data,"array too large");
    }
    ~Stored(){
#if defined(__unix__) || defined(__APPLE__)
        if(mapped){munmap(data,sz+32);data=nullptr;}
#endif
    }
};
unique_ptr<Stored> load(int l){
    if(l>lim)return {};
    int r=min(l+startingDebit,k)-max(0,l+startingDebit-k)+1;
    auto u=make_unique<Stored>();
    for(auto g:layouts[l]){
        Edges e(g);auto x=e.reach(last)^last, y=e.reach(first)^first;
        u->boards.push_back({g,u->sz,x,y});u->sz+=popcount(x)*popcount(y)*r*2;
    }
    u->index();
    auto label=folder+"/"+to_string(l)+".zst";
    if(!u->sz)return u;
    FILE*fp=fopen(label.c_str(),"rb");demand(fp,"phase file missing");
    size_t bytes=u->sz;
    beforeFold+=bytes;
    if(halfMode){
        u->sz=0;
        for(auto& q:u->boards){
            U v=partner(q.key),f=mirror(v);
            const auto& other=u->get(min(v,f));
            if(&other<&q)q.off=indirect|(f<v?across:0)|size_t(&other-u->boards.data());
            else{
                q.off=u->sz;
                u->sz+=popcount(q.a)*popcount(q.b)*2*r;
                demand(u->sz<across,"phase too large for folded offsets");
            }
        }
    }
    afterFold+=u->sz;
    u->reserve();
    const auto count=filesystem::file_size(label);
    vector<V> z(count);
    demand(fread(z.data(),1,z.size(),fp)==z.size()&&!ferror(fp)&&!fclose(fp),"phase file read");
    if(!halfMode)demand(ZSTD_decompress(u->data,u->sz,z.data(),z.size())==u->sz,"phase checksum or size");
    else{
        // Each independent compressed frame contains whole layouts.
        size_t used=0,got=0,index=0;
        vector<V> plain;
        while(used<z.size()){
            const auto in=z.data()+used;
            auto size=ZSTD_findFrameCompressedSize(in,z.size()-used);
            demand(!ZSTD_isError(size)&&size&&size<=z.size()-used,"phase frame bounds");
            auto len=ZSTD_getFrameContentSize(in,size);
            demand(len>0&&len<=bytes-got&&len<=(17ul<<20),"phase frame size");
            plain.resize(len);
            demand(ZSTD_decompress(plain.data(),len,in,size)==len,"phase checksum or size");
            auto start=plain.data();
            size_t taken=0;
            while(taken<len){
                demand(index<u->boards.size(),"phase layout count");
                const auto& q=u->boards[index++];
                size_t length=popcount(q.a)*popcount(q.b)*r*2;
                demand(taken+length<=len,"frame splits layout");
                if(!(q.off&indirect)){
                    demand(q.off+length<=u->sz,"storage bounds");
                    memcpy(u->data+q.off,start,length);
                }else if(halfMode>1){
                    size_t j=0;
                    for(int t=0;t<r;t++)for(int x:Bits{q.a})for(int p:{1,2})for(int y:Bits{q.b}){
                        if(x!=y)demand(start[j]==foldedField(*u,q,p,t,x,y,r),"incorrect rank reversal");
                        ++j;
                    }
                    demand(j==length,"layout size");
                }
                start+=length;taken+=length;
            }
            used+=size;got+=len;
        }
        demand(got==bytes,"incomplete phase");
    }
    return u;
}
int champion,policy,sign,goal,preference;
struct Node {
    U key;
    int x,y,spent;
    Node flipB()const{return {mirror(key),flip[x],flip[y],spent};}
    Node canon()const{
        auto f=flipB();
        return tie(f.key,f.x,f.y)<tie(key,x,y)?f:*this;
    }
    U packed()const{return key|(U(x)<<48)|(U(y)<<53)|(U(spent)<<58);}
    static Node read(U code){
        return {code&0xffffffffffffULL,int(code>>48)&31,int(code>>53)&31,int(code>>58)};
    }
    bool done()const{return (last&bit<B>(x))||(first&bit<B>(y));}
    int value(const Layer&layer,int player)const{
        if(last&bit<B>(x))return 255;
        if(first&bit<B>(y))return 0;
        auto q=canon();
        auto &s=layer.get(q.key);

        // The table indexes initial missing walls as already spent, while
        // all strategy records count actual placements only.
        int slot=spent+(k-stock1)-max(0,popcount(key)+startingDebit-k);
        demand(slot>=0&&spent<=stock1&&popcount(key)-spent<=stock2,"stock range");
        if(s.off&indirect){
            int debit=popcount(key)+startingDebit;
            int r=min(debit,k)-max(0,debit-k)+1;
            return foldedField(layer,s,player,slot,q.x,q.y,r);
        }
        return field(layer,s,player,slot,q.x,q.y);
    }
    // A turn moves at most two edges, or pays for one wall. Either
    // starting file is possible in the reflected coordinates of an even
    // width. These caps only reduce the time required of a delay policy.
    int earliest()const{
        auto across=[](int z){return min(abs(z%w-w/2),abs(z%w-(w-1)/2));};
        int u=spent+(across(x)+x/w+1)/2;
        int v=popcount(key)-spent+(across(y)+h-1-y/w+1)/2;
        return policy==1?max(u,v):max(u,v+1);
    }
    int dist(int player)const{
        Edges e(key);
        B reached=bit<B>(player==1?x:y),end=player==1?last:first;
        for(int i=0;i<n;++i){
            if(reached&end)return i;
            reached|=((reached&e.d)<<w)|((reached>>w)&e.d)|((reached&e.r)<<1)|((reached>>1)&e.r);
        }
        throw runtime_error("disconnected");
    }
    template<class F> void actions(int turn,F f,const int* found=nullptr)const{
        Edges e(key);
        auto adj=[&](int p){
            B v=bit<B>(p);
            return ((v&e.d)<<w)|((v>>w)&e.d)|((v&e.r)<<1)|((v>>1)&e.r);
        };
        int p=turn==1?x:y,q=turn==1?y:x;
        B moves=adj(p);
        if(moves&bit<B>(q)){
            moves^=bit<B>(q);
            int u=2*q-p;B more=adj(q);
            moves|=u>=0&&u<n&&(more&bit<B>(u))?bit<B>(u):more&~bit<B>(p);
        }
        demand(moves,"no movement");
        for(int z:Bits{moves})f(64+z,Node{key,turn==1?z:x,turn==2?z:y,spent});
        // The default tie rule gives all pawn moves priority over
        // all walls. After a successful pawn no walls need evaluating.
        if(found&&*found>=0)return;
        if(turn==1?spent>=stock1:popcount(key)-spent>=stock2)return;
        for(int i:Bits{available(key)}){
            auto next=key|bit<U>(i);
            Edges h(next);
            if((h.reach(first)&bit<B>(y))&&(h.reach(last)&bit<B>(x)))
                f(i,Node{next,x,y,spent+(turn==1)});
            if(found&&*found>=0)return;
        }
    }
};
// Keep each position once. A chain contains queue indices, so
// rehashing does not duplicate the states or change their order.
struct Work {
    struct Entry {U key;int rank;uint32_t next;};
    deque<Entry> queue;
    vector<uint32_t> heads;
    size_t index(U x)const{
        x=(x^(x>>31))*0xbf58476d1ce4e5b9ULL;
        x=(x^(x>>27))*0x94d049bb133111ebULL;
        return (x^(x>>33))&(heads.size()-1);
    }
    void grow(){
        heads.assign(max<size_t>(64,2*heads.size()),0);
        for(uint32_t i=0;i<queue.size();i++){
            auto& e=queue[i];
            auto& head=heads[index(e.key)];
            e.next=head;head=i+1;
        }
    }
    pair<int*,bool> put(U key,int value){
        if(queue.size()>=heads.size())grow();
        auto& head=heads[index(key)];
        for(auto id=head;id;id=queue[id-1].next)
            if(queue[id-1].key==key)return {&queue[id-1].rank,false};
        demand(queue.size()<UINT32_MAX-1,"too many decisions in a layer");
        queue.push_back({key,value,head});head=queue.size();
        return {&queue.back().rank,true};
    }
};
int limit;
long long visits=0,replies=0,prunes=0,lookups=0,finished=0,placements=0;
vector<Work> parts;
void offer(const Node&s,int d){
    if(d==0&&sign<0)return;
    demand(d>0&&!s.done(),"exhausted or terminal");
    ++lookups;
    auto &list=parts[popcount(s.key)];
    auto code=s.canon().packed();
    auto [it,fresh]=list.put(code,d);
    int &v=*it;
    if(fresh){
        ++visits;
        if(limit&&visits>limit)throw runtime_error("record limit");

    }else if(v<0){
        demand(sign>0?-v<=d:-v>=d,"inconsistent earlier rank");
    }else v=sign>0?min(v,d):max(v,d);
}
void reply(const Node&p,int d){
    if(d==0&&sign<0)return;
    demand(d>0,"time exhausted after move");
    p.actions(3-policy,[&](int m,const Node&t){
        demand(!t.done(),"opponent goal");++replies;
        offer(t,d-int(sign<0));
    });
}
int uscore(int score){
    return champion==1&&score>128?255-score:champion==2&&score<128?score:254;
}
int main(int argc,char**argv){
    try{
        if(argc!=8&&(argc!=11||string(argv[8])!="--stocks"))
            throw runtime_error("policy width height stock directory sign preference limit [--stocks P1 P2]");
        w=atoi(argv[1]);h=atoi(argv[2]);k=atoi(argv[3]);folder=argv[4];sign=atoi(argv[5]);preference=atoi(argv[6]);limit=atoi(argv[7]);
        demand(sign==1||sign==-1,"sign");
        demand(w>=2&&w<=32&&h>=3&&h<=32&&w*h<=32&&k>=0&&k<=30&&limit>=0&&preference>=0&&preference<16,"parameters");
        stock1=stock2=k;
        if(argc==11){
            stock1=atoi(argv[9]);stock2=atoi(argv[10]);
            demand(stock1>=0&&stock1<=k&&stock2>=0&&stock2<=k,"starting stocks");
            startingDebit=2*k-stock1-stock2;
            totals=true;
        }
        if(const auto mode=getenv("Q_HALF")){
            demand(!strcmp(mode,"0")||!strcmp(mode,"1")||!strcmp(mode,"2"),"invalid Q_HALF");
            halfMode=atoi(mode);
        }
        init();demand(m<=24&&n<=32,"size");
        layouts.resize(lim+1);enumerate(layouts,all,0,0,0);
        parts.resize(lim+1);
        auto now=load(0);
        Node start{0,w/2,n-w+w/2,0};
        int root=start.value(*now,1);
        demand(root!=128,"no decisive winner");
        champion=root>128?1:2;
        policy=sign>0?champion:3-champion;
        goal=uscore(root)-int(sign<0);
        if(totals)printf("QPC2 %d %d %d %d %d %d %d\n",w,h,stock1,stock2,champion,sign,goal);
        else printf("QPC1 %d %d %d %d %d %d\n",w,h,k,champion,sign,goal);
        if(policy==1)offer(start,goal);else reply(start,goal);
        Node example=start;int mover=1,ply=0;
        bool active=true;
        const auto exampleName=getenv("Q_LINE");
        FILE *exampleFile=exampleName?fopen(exampleName,"wx"):nullptr;
        demand(!exampleName||exampleFile,"Q_LINE requires a new file");
        if(exampleFile&&totals)fprintf(exampleFile,"%dx%d stocks=%d,%d P%d in %d plies\n",w,h,stock1,stock2,champion,plies(root,1));
        else if(exampleFile)fprintf(exampleFile,"%dx%d stock=%d P%d in %d plies\n",w,h,k,champion,plies(root,1));
        for(int l=0;l<=lim;++l){
            auto next=load(l+1);
            // The main line is read from the exact tables, independently
            // of how the policy chooses among equally fast wins.
            if(exampleFile)while(active&&popcount(example.key)==l){
                const int before=example.value(*now,mover);
                int act=-1,rating=INT_MIN;
                Node chosen{};
                example.actions(mover,[&](int m,const Node&s){
                    int v=s.value(*(m<64?next:now),3-mover);
                    if((mover==1?betterA(v):betterB(v))!=before)return;
                    int r=0;
                    if(preference&1)r+=m<64?100:0;
                    if(preference&2)r-=s.dist(mover);
                    if(preference&4)r+=s.dist(3-mover);
                    if(preference&8)r+=(m>=64&&(mover==1?s.x>example.x:s.y<example.y))?10:0;
                    if(r>rating){act=m;chosen=s;rating=r;}
                },(preference&7)?nullptr:&act);
                demand(act>=0&&ply++<plies(root,1),"cannot trace exact line");
                if(mover==1)fprintf(exampleFile,"%2d. ",(ply+1)/2);
                string text=act>=64?name(act-64):wallName(act);
                fprintf(exampleFile,"%-4s%s",text.c_str(),mover==2||chosen.done()?"\n":" ");
                mover=3-mover;example=chosen;active=!chosen.done();
            }
            auto &jobs=parts[l];
            for(size_t j=0;j<jobs.queue.size();++j){
                auto key=jobs.queue[j].key;
                auto p=Node::read(key);
                int demandT=jobs.queue[j].rank;
                int score=p.value(*now,policy);
                int rank=sign>0?uscore(score):min(uscore(score)-1,goal-p.earliest());
                demand(demandT>0&&rank>0&&rank<254&&(sign>0?rank<=demandT:rank>=demandT),"bad requested rank");
                jobs.queue[j].rank=-rank;
                putchar_unlocked(rank);
                if(sign<0&&p.dist(champion)>rank+1){
                    putchar_unlocked(255);++prunes;continue;
                }
                Node chosen{};int move=-1,rating=INT_MIN;
                p.actions(policy,[&](int m,const Node&s){
                    int nscore=s.value(*(m<64?next:now),3-policy);
                    int v=policy==1?betterA(nscore):betterB(nscore);
                    if(v!=score)return;
                    int r=0;
                    if(preference&1)r+=m<64?100:0;
                    if(preference&2)r-=s.dist(policy);
                    if(preference&4)r+=s.dist(3-policy);
                    if(preference&8)r+=(m>=64&&(policy==1?s.x>p.x:s.y<p.y))?10:0;
                    if(r>rating){move=m;chosen=s;rating=r;}
                },(preference&7)?nullptr:&move);
                demand(move>=0,"missing optimal successor");
                putchar_unlocked(move);placements+=move<64;
                if(chosen.done()){++finished;continue;}
                reply(chosen,rank-int(sign>0));
            }
            fprintf(stderr,"layer %d processed %zu states %lld replies %lld immediate %lld shortcuts %lld walls %lld reused %lld\n",
                    l,jobs.queue.size(),visits,replies,finished,prunes,placements,lookups-visits);
            jobs=Work{};
            if(halfMode)fprintf(stderr,"tables %lld of %lld bytes retained cumulatively\n",afterFold,beforeFold);
            now=move(next);
        }
        if(exampleFile)demand(!active&&ply==plies(root,1)&&!ferror(exampleFile)&&!fclose(exampleFile),"bad line");
        demand(!fflush(stdout)&&!ferror(stdout),"write");
        fprintf(stderr,"COMPLETE %lld decisions or terminals\n",visits);
    }catch(const exception&e){fprintf(stderr,"error %s\n",e.what());return 2;}
}
