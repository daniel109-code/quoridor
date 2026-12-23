#pragma once
// QP4: postorder records with numbered storage slots. A claim can be
// overwritten once the search holds no live handle to it. Only the desired
// sign is stored. The independent consumer checks each claim before storing.
namespace tape {
static FILE* output;
static FILE* branch;
static bool positive;
[[maybe_unused]] static int stocks[2]={-1,-1};
static std::vector<int> prefix;
static std::vector<uint32_t> refs{0},available;
static U count;
static constexpr unsigned limit=1u<<26;
static void check(bool valid){
    if(!valid){std::fprintf(stderr,"tape output failure\n");std::abort();}
}
static void release(uint32_t);
struct Handle{
    uint32_t id=0;
    Handle()=default;
    explicit Handle(uint32_t q):id(q){}
    Handle(const Handle& p):id(p.id){if(id)++refs[id];}
    Handle(Handle&& p):id(p.id){p.id=0;}
    Handle& operator=(Handle other){std::swap(id,other.id);return *this;}
    explicit operator bool()const{return id!=0;}
    ~Handle(){if(id)release(id);}
};
static Handle acquire(){
    if(available.empty()){
        check(refs.size()<=limit);
        refs.push_back(1);
        return Handle(refs.size()-1);
    }
    auto q=available.back();
    available.pop_back();
    refs[q]=1;
    return Handle(q);
}
struct Buffer{
    unsigned char bytes[1536];
    size_t len=0;
    void put(U a,unsigned n){
        check(len+n<=sizeof bytes);
        for(unsigned i=0;i<n;++i)bytes[len++]=a>>(8*i);
    }
    void write(){
        check(fwrite(bytes,1,len,output)==len);
        if(branch)check(fwrite(bytes,1,len,branch)==len);
    }
};
}
using Link=tape::Handle;
using Edges=std::vector<std::pair<int,Link>>;
struct Record{
    int x,y,turn,t,r,c;
    Walls on,off;
    int move;
    Edges next;
    std::vector<int> route;
#ifdef SPREAD
    Cells rivals=0;
#endif
};
namespace tape {
// Keep uncommitted claims in a bounded ring. The generator's Handle number
// is private. Assign a dense external slot only when a record is written.
struct Location { U at=0;uint32_t slot=0; };
static std::vector<Location> locations;
static std::vector<unsigned char> ring;
static std::vector<uint32_t> reusable;
static uint32_t high=0;
static U head=0,tail=0,dropped=0;
#ifdef SPREAD
static constexpr unsigned fanout=55;
#else
static constexpr unsigned fanout=44;
#endif
static uint32_t word(const unsigned char* b){
    uint32_t x=0;
    for(unsigned i=0;i<4;i++)x|=uint32_t(b[i])<<(8*i);
    return x;
}
static void setWord(unsigned char* b,uint32_t x){
    for(unsigned i=0;i<4;i++)b[i]=x>>(8*i);
}
static unsigned recordSpan(const unsigned char* b){return b[0]+256u*b[1];}
static void drop(uint32_t);
static void release(uint32_t id){
    if(!--refs[id]){
        if(!ring.empty())drop(id);
        available.push_back(id);
    }
}
static void drop(uint32_t id){
    auto &entry=locations[id];
    if(entry.slot){
        reusable.push_back(entry.slot);entry.slot=0;
    }else{
        check(entry.at!=0);
        auto b=ring.data()+(entry.at-1)%ring.size()+2;
        entry.at=0;
        ++dropped;
        for(unsigned j=0;j<b[fanout];++j)release(word(b+fanout+2+5*j));
    }
}
static uint32_t commit(uint32_t id){
    if(ring.empty())return id;
    check(id&&id<locations.size());
    auto &entry=locations[id];
    if(entry.slot)return entry.slot;
    check(entry.at);
    auto h=ring.data()+(entry.at-1)%ring.size();
    unsigned length=recordSpan(h)-2;
    auto b=h+2;
    check(word(b)==id);
    entry.at=0;
    unsigned n=b[fanout];
    uint32_t children[256];
    for(unsigned j=0;j<n;++j){
        auto k=b+fanout+2+5*j;
        children[j]=word(k);
        setWord(k,commit(children[j]));
    }
    if(reusable.empty()){
        check(high<limit);
        entry.slot=++high;
    }else{
        entry.slot=reusable.back();
        reusable.pop_back();
    }
    setWord(b,entry.slot);
    check(fwrite(b,1,length,output)==length);
    if(branch)check(fwrite(b,1,length,branch)==length);
    ++tape::count;
    for(unsigned j=0;j<n;++j)release(children[j]);
    return entry.slot;
}
static void queue(Buffer& w,Record& node,uint32_t id){
    if(locations.size()<=id)locations.resize(id+1);
    auto &entry=locations[id];
    check(!entry.at&&!entry.slot);
    unsigned total=w.len+2;
    size_t pos=head%ring.size();
    size_t padding=ring.size();
    if(pos+total>ring.size()){
        padding=pos;
        head+=ring.size()-pos;
        pos=0;
    }
    while(head+total-tail>ring.size()){
        size_t k=tail%ring.size();
        if(k+1==ring.size()||recordSpan(ring.data()+k)==0){
            tail+=ring.size()-k;
            continue;
        }
        auto p=ring.data()+k;
        unsigned n=recordSpan(p);
        auto q=word(p+2);
        // A live entry here must still have its internal handle number.
        // On output the slot may have changed, but its offset is cleared.
        if(q<locations.size()&&locations[q].at==tail+1)commit(q);
        tail+=n;
    }
    if(padding+1<ring.size()){ring[padding]=ring[padding+1]=0;}
    entry.at=head+1;
    auto b=ring.data()+pos;
    b[0]=total&255;b[1]=total>>8;
    std::copy(w.bytes,w.bytes+w.len,b+2);
    head+=total;
    // Transfer the child references to this pending record.
    for(auto &e:node.next)e.second.id=0;
}
} // namespace tape

static std::string proofFile;
[[maybe_unused]] static void openTape(bool side2,int k,int depth){
    using namespace tape;
    output=proofFile=="-"?stdout:fopen(proofFile.c_str(),"wb");
    check(output!=nullptr);
#ifdef CYCLE_BOUND
    // A real deadline. A repeat is a premise that needs an enclosing
    // game step. Only a closed result can answer a query.
    check(!positive&&prefix.size()<=240);
    check(fprintf(output,"QP13 %d %d %d %d %d %zu",W,H,k,1+side2,depth,prefix.size())>0);
    for(int i:prefix)check(fprintf(output," %d",i)>0);
    check(fputc('\n',output)!=EOF);
#elif defined(INDEFINITE)
    // QP12 uses -120 as the unbounded tag. The checker rejects every
    // conclusion relying on a finite clock, including an exhausted one.
    check(!positive&&prefix.size()<=240);
    check(fprintf(output,"QP12 %d %d %d %d 120 %zu",W,H,k,1+side2,prefix.size())>0);
    for(int i:prefix)check(fprintf(output," %d",i)>0);
    check(fputc('\n',output)!=EOF);
#else
#ifdef QP_DELAY
    check(prefix.empty()&&!positive);
    constexpr int version=8;
#elif defined(SPREAD)
    constexpr int version=6;
#else
    constexpr int version=4;
#endif
#if defined(SPREAD) && !defined(QP_DELAY)
    if(stocks[0]!=stocks[1]){
        check(prefix.size()<=240);
        check(fprintf(output,"QP9 %d %d %d %d %d %d %d %zu",W,H,k,1+side2,depth,
                      stocks[0],stocks[1],prefix.size())>0);
        for(int i:prefix)check(fprintf(output," %d",i)>0);
        check(fputc('\n',output)!=EOF);
        return;
    }
#endif
    if(prefix.empty())check(fprintf(output,"QP%d %d %d %d %d %d\n",version,W,H,k,1+side2,depth)>0);
    else{
        check(prefix.size()<=240);
        check(fprintf(output,"QP%d %d %d %d %d %d %zu",version+1,W,H,k,1+side2,depth,prefix.size())>0);
        for(int i:prefix)check(fprintf(output," %d",i)>0);
        check(fputc('\n',output)!=EOF);
    }
#endif
}
static Link saveRecord(Record node){
    using namespace tape;
    if((node.t>0)!=positive)return {};
    auto slot=acquire();
    Buffer w;
    check(node.next.size()<=255&&node.route.size()<=81);
    w.put(slot.id,4);
    w.put(node.x,1);w.put(node.y,1);w.put(node.turn,1);w.put(node.t,1);
    w.put(node.r,1);w.put(node.c,1);w.put(node.move,2);
    w.put(node.on.h,8);w.put(node.on.v,8);
    w.put(node.off.h,8);w.put(node.off.v,8);
#ifdef SPREAD
    w.put(node.rivals,8);w.put(highCells(node.rivals),3);
#endif
    w.put(node.next.size(),1);
    for(auto& [m,q]:node.next){
        check(q.id&&m>=0&&m<256);
        w.put(m,1);w.put(q.id,4);
    }
    w.put(node.route.size(),1);
    for(int p:node.route)w.put(p,1);
    if(!ring.empty())queue(w,node,slot.id);else {w.write();++tape::count;}
    return slot;
}
static void publish(Link record,bool,int,int){
    using namespace tape;
    if(!record){
        fprintf(stderr,"the search did not establish the requested sign\n");
        exit(3);
    }
    Buffer w;
    w.put(0,4);w.put(commit(record.id),4);w.put(tape::count,8);w.write();
    check(!ferror(output)&&fclose(output)==0);
    if(!ring.empty())fprintf(stderr,"released before publication %lu peak published slots %u\n",dropped,high);
    fprintf(stderr,"tape claims %lu live slots %zu\n",tape::count,refs.size()-1);
}
