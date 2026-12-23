// External-memory layer sweep. Divide wall slots into a reflection-invariant
// prefix and suffix. Resolve one prefix at a time in increasing prefix size.
// Each next-layer prefix is dead once we have processed that same prefix.
#include "dwork.hpp"
#include "dscore.hpp"
#include <filesystem>
#include <fstream>
#include <map>
#include <set>
#include <stdexcept>
#include <unistd.h>
namespace fs=std::filesystem;
using Bin=vector<Byte>;
string directory;
vector<Walls> prefixes;
vector<vector<Walls>> suffixes;
int level=2,stopAfter=0;
int sortedRows=0;
unsigned parallelChunks=0;
size_t poolMin=0;int poolCount=2;
bool audit=false;
size_t bytesRead=0,bytesWritten=0;
void check(bool yes,const string&what){if(!yes)throw runtime_error(what);}
void enumerate(bool prefix,int placed,Walls key,Walls reflected,Walls candidates){
    if(prefix){
        if(key<=reflected)prefixes.push_back(key);
    }else suffixes[placed].push_back(key);
    if(placed==L)return;
    while(candidates){
        int i=countr_zero(candidates);
        candidates^=f(i);
        enumerate(prefix,placed+1,key|f(i),reflected|lr[i],candidates&~conflict[i]);
    }
}
string path(int l,Walls p){
    return directory+"/"+to_string(l)+"_"+to_string(p)+".zst";
}
unique_ptr<Layer> outline(int l,Walls p){
    int u=l-popcount(p);
    vector<Walls> keys;
    if(u>=0&&u<=L){
        auto& candidates=suffixes[u];
        keys.reserve(candidates.size());
        Walls blocked=~Geometry(p).avail;
        bool symmetric=(p==reverseKey(p));
        for(auto w:candidates)if(!(blocked&w)&&(!symmetric||w<=reverseKey(w)))keys.push_back(w|p);
    }
    auto ptr=make_unique<Layer>(keys);
    for(auto&q:ptr->meta)q.off*=2*numStocks(l);
    ptr->bytes*=2*numStocks(l);
    return ptr;
}
uint64_t get64(FILE*fp){
    uint64_t value;
    check(fread(&value,sizeof value,1,fp)==1,"read chunk header");
    return value;
}
void put64(FILE*fp,uint64_t value){check(fwrite(&value,sizeof value,1,fp)==1,"write chunk header");}
constexpr size_t BLOCK=4ul<<20;
static size_t width(size_t bytes){
    return min<size_t>({(bytes+BLOCK-1)/BLOCK,parallelChunks,size_t(omp_get_max_threads())});
}
static void parallelCode(FILE* fp,const Layer& u,int l,bool encode){
    const size_t lanes=width(u.bytes),bound=ZSTD_compressBound(BLOCK);
    vector<Bin> buffer(lanes,Bin(bound));
    vector<size_t> used(lanes);
    vector<ZSTD_CCtx*> enc(lanes);
    vector<ZSTD_DCtx*> dec(lanes);
    for(size_t j=0;j<lanes;j++){
        if(encode){
            auto ctx=enc[j]=ZSTD_createCCtx();
            check(ctx,"allocating encoder");
            check(!ZSTD_isError(ZSTD_CCtx_setParameter(ctx,ZSTD_c_compressionLevel,
                level)),"compression level");
            check(!ZSTD_isError(ZSTD_CCtx_setParameter(ctx,ZSTD_c_checksumFlag,1)),"frame checksum");
        }else{
            dec[j]=ZSTD_createDCtx();
            check(dec[j],"allocating decoder");
        }
    }
    for(size_t i=0;i<u.bytes;i+=BLOCK*lanes){
        const auto count=min(lanes,(u.bytes-i+BLOCK-1)/BLOCK);
        if(!encode)for(size_t j=0;j<count;j++){
            used[j]=get64(fp);
            check(used[j]<=bound&&fread(buffer[j].data(),1,used[j],fp)==used[j],"chunk data");
            bytesRead+=used[j];
        }
        #pragma omp parallel for schedule(static) if(count>1)
        for(size_t j=0;j<count;j++){
            size_t base=i+j*BLOCK;
            auto data=u.values.get()+base;
            size_t n=min(BLOCK,u.bytes-base);
            if(encode)used[j]=ZSTD_compress2(enc[j],buffer[j].data(),bound,data,n);
            else if(ZSTD_decompressDCtx(dec[j],data,n,buffer[j].data(),used[j])!=n)
                used[j]=0;
        }
        for(size_t j=0;j<count;j++){
            check(used[j]&&!ZSTD_isError(used[j]),"frame checksum or compression error");
            if(encode){
                put64(fp,used[j]);
                check(fwrite(buffer[j].data(),1,used[j],fp)==used[j],"chunk data");
                bytesWritten+=used[j];
            }
        }
    }
    for(size_t j=0;j<lanes;j++){
        if(encode)ZSTD_freeCCtx(enc[j]);else ZSTD_freeDCtx(dec[j]);
    }
}
void encode(const string&name,const Layer&u,int l,Walls p){
    if(!u.bytes)return;
    FILE*fp=fopen((name+".temp").c_str(),"wb");
    check(fp,"open "+name);
    if(audit){
        Bin copy(u.values.get(),u.values.get()+u.bytes);
        recode(u,l,false,sortedRows);
        recode(u,l,true,sortedRows);
        check(!memcmp(copy.data(),u.values.get(),u.bytes),"duration encoding mismatch");
    }
    recode(u,l,false,sortedRows);
    put64(fp,l);put64(fp,p);put64(fp,u.meta.size());put64(fp,u.bytes);put64(fp,sortedRows+1);
    if(width(u.bytes)>1)parallelCode(fp,u,l,true);
    else{
        auto ctx=ZSTD_createCCtx();
        ZSTD_CCtx_setParameter(ctx,ZSTD_c_compressionLevel,level);
        ZSTD_CCtx_setParameter(ctx,ZSTD_c_checksumFlag,1);
        Bin compressed(ZSTD_compressBound(min(u.bytes,BLOCK)));
        for(size_t i=0;i<u.bytes;i+=BLOCK){
            size_t used=ZSTD_compress2(ctx,compressed.data(),compressed.size(),u.values.get()+i,min(u.bytes-i,BLOCK));
            check(!ZSTD_isError(used),"compression");
            put64(fp,used);
            check(fwrite(compressed.data(),1,used,fp)==used,"write "+name);
            bytesWritten+=used;
        }
        ZSTD_freeCCtx(ctx);
    }
    check(fclose(fp)==0,"close "+name);
    fs::rename(name+".temp",name);
}
void decode(int l,Walls p,Layer* u,bool index=true){
    u->values.reset(new Byte[u->bytes+64]);
    memset(u->values.get()+u->bytes,0,64);
    if(index)u->buildIndex();
    if(!u->bytes)return;
    auto name=path(l,p);
    FILE*fp=fopen(name.c_str(),"rb");
    check(fp,"open "+name);
    check(get64(fp)==unsigned(l)&&get64(fp)==p&&get64(fp)==u->meta.size()&&get64(fp)==u->bytes,"wrong header "+name);
    auto codec=get64(fp);
    check(codec<=32,"unknown encoding");
    if(width(u->bytes)>1)parallelCode(fp,*u,l,false);
    else{
        Bin compressed(ZSTD_compressBound(min(u->bytes,BLOCK)));
        auto ctx=ZSTD_createDCtx();
        for(size_t i=0;i<u->bytes;i+=BLOCK){
            size_t used=get64(fp),size=min(u->bytes-i,BLOCK);
            check(used<=compressed.size()&&fread(compressed.data(),1,used,fp)==used,"read "+name);
            check(ZSTD_decompressDCtx(ctx,u->values.get()+i,size,compressed.data(),used)==size,"invalid checksum or short read "+name);
            bytesRead+=used;
        }
        ZSTD_freeDCtx(ctx);
    }
    recode(*u,l,true,int(codec)-1);
    check(fclose(fp)==0,"close "+name);
}
struct Count{
    uint64_t boards=0,states=0,rounds=0,raw=0,stored=0;
};
Count stats;
double start;
Walls vertical(Walls p){
    Walls ans=0;EACH(i,p)ans|=tb[i];return ans;
}
Walls mate(Walls p){
    Walls q=vertical(p);return min(q,reverseKey(q));
}
unique_ptr<Layer> expand(const Layer&a,int l){
    auto d=make_unique<Layer>();
    d->meta.resize(a.meta.size());d->bytes=a.bytes;
    d->values.reset(new Byte[d->bytes+64]);
    memset(d->values.get()+d->bytes,0,64);
    #pragma omp parallel for schedule(static) if(a.meta.size()>4096)
    for(size_t j=0;j<a.meta.size();j++){
        auto&u=a.meta[j];
        auto w=vertical(u.key),r=reverseKey(w);
        bool rotated=beforeKey(r,w);
        if(rotated)w=r;
        Geometry g(w);
        auto&v=d->meta[j];
        v={w,u.off,g.can(top),g.can(bot)};
        int n=popcount(u.x),m=popcount(u.y);
        if(popcount(v.x)!=m||popcount(v.y)!=n)abort();
        if(!n||!m)continue;
        int order[64],row[64];
        auto reflect=[&](int i){return rotated?N-1-i:(H-1-i/W)*W+i%W;};
        int i=0;
        EACH(x,u.x)order[i++]=popcount(v.y&(b(reflect(x))-1));
        i=0;
        EACH(y,u.y)row[i++]=n*popcount(v.x&(b(reflect(y))-1));
        int planes=2*numStocks(l);
        auto in=a.values.get()+u.off;
        for(int t=0;t<planes;t++){
            auto out=d->values.get()+v.off+(planes-1-t)*n*m;
            for(int x=0;x<n;x++)for(int y=0;y<m;y++){
                Byte z=*in++;
                if(z==127)abort();
                out[row[y]+order[x]]=z==128?128:255-z;
            }
        }
    }
    d->buildIndex();return d;
}
using Parts=map<Walls,unique_ptr<Layer>>;
Layer* fetch(Parts&inputs,int l,Walls key,bool singleSide=false){
    auto&slot=inputs[key];
    if(!slot){
        Walls other=mate(key);
        Walls a=min(key,other);
        auto u=outline(l,a);
        decode(l,a,u.get(),a==key||!singleSide);
        if(key!=a||(!singleSide&&a!=other))inputs[mate(a)]=expand(*u,l);
        if(a==key||!singleSide)inputs[a]=move(u);
    }
    return slot.get();
}
void finalScore(const Layer&root,const Layer*const* children){
    int x0=W/2,y0=N-W+x0;
    auto read=[&](const Layer&lay,Walls key,int stock,int x,int y,bool turnB){
        auto r=reverseKey(key);
        if(beforeKey(r,key)){key=r;x=mirror[x];y=mirror[y];}
        auto &q=lay.get(key);
        if(!(q.x&b(x))||!(q.y&b(y))||x==y)return -1;
        return int(lay.values[q.off+entry(q,stock,x,y,turnB)]);
    };
    auto print=[](string name,int raw,bool opening){
        if(raw<0)return;
        int v=raw-(opening&&raw>128);
        int length=v==128?-1:v>128?2*(255-v)-1:2*v;
        printf("%s %s %d\n",name.c_str(),v==128?"D":v>128?"P1":"P2",length);
    };
    auto pos=[](int t){return string(1,'a'+t%W)+to_string(t/W+1);};
    print("root",read(root,0,0,x0,y0,false),false);
    EACH(t,Geometry(0).step(x0,y0))print(pos(t),top&b(t)?255:read(root,0,0,t,y0,true),true);
    if(K)for(int j=0;j<2*M;j++){
        int c=j%M;
        print(pos(c/(W-1)*W+c%(W-1))+(j<M?"h":"v"),read(*children[j],f(j),0,x0,y0,true),true);
    }
}
void compute(Layer&cur,Parts&inputs,int l,Walls p){
    bool twin=mate(p)!=p;
    stats.boards+=cur.meta.size()*(1+twin);
    stats.raw+=cur.bytes*(1+twin);
    // Count with both orientations and no coincident pawns.
    for(const auto&q:cur.meta){
        auto area=popcount(q.x)*popcount(q.y)-popcount(q.x&q.y);
        stats.states+=uint64_t(area)*(1+twin)*(q.key==reverseKey(q.key)?1:2)*2*(min(K,2*K-l)-max(0,K-l)+1);
    }
    if(!cur.bytes)return;
    cur.values.reset(new Byte[cur.bytes+64]);
    memset(cur.values.get()+cur.bytes,0,64);
    Walls consumed=0;
    const Layer* children[64]={};
    if(l<L){
        auto avail=Geometry(p).avail;
        Walls keys[64]={};
        set<Walls> wanted;
        EACH(i,avail){
            Walls other=p|(f(i)&prefixMask);
            keys[i]=min(other,reverseKey(other));
            wanted.insert(keys[i]);
        }
        auto attach=[&](int i){
            auto key=keys[i];
            bool singleSide=!wanted.count(mate(key));
            children[i]=fetch(inputs,l+1,key,singleSide);
        };
        // For a large block, consolidate the min/max over walls in the
        // prefix before solving pawn moves. Free each partial group of
        // children after merging. Suffix moves access only a single block.
        if(l&&poolMin&&cur.bytes>=poolMin){
            auto pending=avail&prefixMask;
            while(pending){
                Walls group=0;
                for(int batch=0;batch<poolCount&&pending;batch++){
                    int i=countr_zero(pending);
                    auto key=keys[i],other=mate(key);
                    EACH(k,pending)if(keys[k]==key||keys[k]==other){
                        group|=f(k);pending&=~f(k);attach(k);
                    }
                }
                #pragma omp parallel if(cur.meta.size()>1024)
                {
                    DistWork work;
                    #pragma omp for schedule(static)
                    for(size_t j=0;j<cur.meta.size();j++){
                        auto&q=cur.meta[j];
                        auto out=cur.values.get()+q.off;
                        work.partial(q,children,l,out,group,consumed!=0);
                    }
                }
                consumed|=group;
                inputs.clear();
                EACH(i,group)children[i]=nullptr;
            }
        }
        EACH(i,avail&~consumed)attach(i);
    }
    uint64_t rounds=0;
    #pragma omp parallel reduction(+:rounds) if(cur.meta.size()>1024)
    {
        DistWork work;
        #pragma omp for schedule(dynamic,128)
        for(size_t j=0;j<cur.meta.size();j++){
            auto&q=cur.meta[j];
            rounds+=work.solve(q,children,l,cur.values.get()+q.off,consumed);
        }
    }
    stats.rounds+=rounds;
    if(l==0){
        cur.buildIndex();
        finalScore(cur,children);
        fflush(stdout);
    }
}
void solve(int l,Walls p){
    auto a=outline(l,p);
    Parts inputs;
    compute(*a,inputs,l,p);
    if(l==0)return;
    auto prior=bytesWritten;
    inputs.clear();
    encode(path(l,p),*a,l,p);
    stats.stored+=bytesWritten-prior;
}
int main(int argc,char**argv){
    if(argc<6){
        fprintf(stderr,"usage: dsweep W H K threads cache_dir [prefix_columns] [zstd_level] [codec] [stop_after_layer] [pool_from_MiB] [pool_width] [audit]\n");return 2;
    }
    W=atoi(argv[1]);H=atoi(argv[2]);K=atoi(argv[3]);
    omp_set_num_threads(atoi(argv[4]));
    directory=argv[5];
    int mode=argc>6?atoi(argv[6]):1;
    check(mode>=0&&mode<W,"bad prefix width");
    level=argc>7?atoi(argv[7]):3;
    sortedRows=argc>8?atoi(argv[8]):25;
    stopAfter=argc>9?atoi(argv[9]):0;
    audit=argc>12&&atoi(argv[12]);
    if(argc>10){
        int n=atoi(argv[10]);
        poolMin=n<0?1:size_t(n)<<20;
        if(argc>11)poolCount=atoi(argv[11]);
        check(poolCount>=1&&poolCount<=64,"bad pooling width");
    }
    parallelChunks=omp_get_max_threads();
    check(sortedRows>=-1&&sortedRows<=31,"bad codec");
    setup();
    check(N-W<=31,"distance mode needs at most 31 non-goal squares");
    start=omp_get_wtime();
    printf("width=%d height=%d walls=%d\n",W,H,K);fflush(stdout);
    for(int i=0;i<2*M;i++){
        int x=i%(W-1);
        if(min(x,W-2-x)<mode)prefixMask|=f(i);
    }
    check(prefixMask==reverseKey(prefixMask),"asymmetric partition");
    check(prefixMask==vertical(prefixMask),"pairing requires both symmetries");
    suffixes.resize(L+1);
    enumerate(true,0,0,0,prefixMask);
    enumerate(false,0,0,0,universe^prefixMask);
    erase_if(prefixes,[](Walls v){return mate(v)<v;});
    sort(prefixes.begin(),prefixes.end(),[](Walls a,Walls b){
        return popcount(a)==popcount(b)?a<b:popcount(a)<popcount(b);
    });
    fprintf(stderr,"prefixes %zu mask %lx\n",prefixes.size(),prefixMask);
    fs::create_directories(directory);
    const auto cp=directory+"/position";
    string id="d1_"+to_string(W)+"_"+to_string(H)+"_"+to_string(K)+"_"+to_string(prefixMask);
    int levelStart=L;size_t first=0;
    if(fs::exists(cp)){
        ifstream stream(cp);
        string previous;
        stream>>previous>>levelStart>>first>>stats.boards>>stats.states>>stats.rounds>>stats.raw>>stats.stored;
        check(stream.good()&&previous==id,"bad or incompatible checkpoint");
        fprintf(stderr,"resuming layer %d block %zu\n",levelStart,first);
    }else check(fs::is_empty(directory),"use empty cache directory or a compatible checkpoint");
    auto save=[&](int l,size_t idx){
        ofstream s(cp+".temp");
        s<<id<<' '<<l<<' '<<idx<<' '<<stats.boards<<' '<<stats.states<<' '<<stats.rounds<<' '<<stats.raw<<' '<<stats.stored<<'\n';
        s.close();check(!s.fail(),"checkpoint write");
        fs::rename(cp+".temp",cp);
    };
    if(!fs::exists(cp))save(L,0);
    double last=0;
    for(int l=levelStart;l>=0;l--){
        for(size_t i=first;i<prefixes.size();i++){
            auto p=prefixes[i];
            if(popcount(p)>l+1)break;
            if(popcount(p)<=l)solve(l,p);
            if(l){
                // All future reads of this child would have to come from a
                // strict subset of its prefix, already done, or this prefix.
                save(l,i+1);
                if(l<L){fs::remove(path(l+1,p));}
            }
            double now=omp_get_wtime()-start;
            if(now-last>60){
                last=now;
                fprintf(stderr,"layer %d block %zu/%zu boards %lu disk %.3f GB elapsed %.2fs\n",l,i+1,prefixes.size(),stats.boards,stats.stored*1e-9,now);
            }
        }
        fprintf(stderr,"done %2d layouts %10lu positions %15lu rounds %11lu raw %7.3f GB stored %7.3f GB read %7.3f GB time %.2fs\n",
            l,stats.boards,stats.states,stats.rounds,stats.raw*1e-9,stats.stored*1e-9,bytesRead*1e-9,omp_get_wtime()-start);
        stats={};first=0;
        if(l)save(l-1,0);
        if(l&&l==stopAfter){fprintf(stderr,"checkpoint after layer %d\n",l);break;}
    }
    return 0;
}
