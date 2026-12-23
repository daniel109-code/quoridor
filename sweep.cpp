// External-memory layer sweep. Divide wall slots into a reflection-invariant
// prefix and suffix. Resolve one prefix at a time in increasing prefix size.
// Each next-layer prefix is dead once we have processed that same prefix.
#define SWEEP_REUSE
#include "dual.hpp"
#include "runs.hpp"
#include <filesystem>
#include <thread>
#include <mutex>
#include <condition_variable>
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
int level=2,peakLevel=2,stopAfter=0,plainInput=-1;
size_t cacheBudget=0;
int sortedRows=0;
unsigned parallelChunks=0;
size_t poolMin=0;int poolCount=2;
bool fold=false,paired=false,audit=false;
thread_local size_t bytesRead=0,bytesWritten=0;
bool runFilter=false;
constexpr uint64_t RUN_FLAG=uint64_t(1)<<60;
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
    return make_unique<Layer>(keys);
}
uint64_t get64(FILE*fp){
    uint64_t value;
    check(fread(&value,sizeof value,1,fp)==1,"read chunk header");
    return value;
}
void put64(FILE*fp,uint64_t value){check(fwrite(&value,sizeof value,1,fp)==1,"write chunk header");}
constexpr size_t BLOCK=4ul<<20;
// An optional byte permutation only. Within each pawn table order both
// coordinates by shortest distance to the corresponding goal. The set
// and order are determined entirely by the layout. No distances need
// to be saved. Both nibbles of a table entry move together.
constexpr uint64_t SORT_FLAG=uint64_t(1)<<63;
// Mode 3 or 4 reverses the order of the first pawn and alternates
// the direction of the second pawn from row to row. This is a byte
// permutation only. An explicit header bit makes checkpoints independent
// of the particular mode used to produce them.
constexpr uint64_t SNAKE_FLAG=uint64_t(1)<<62;
void permuteRows(const Layer& a,bool restore,size_t limit=SIZE_MAX,bool snake=false){
    #pragma omp parallel for schedule(static) if(a.meta.size()>4096 && limit==SIZE_MAX)
    for(size_t j=0;j<a.meta.size();++j){
        auto&q=a.meta[j];
        if(q.off>=limit||!q.x||!q.y)continue;
        Geometry geo(q.key);
        int nx=popcount(q.x),ny=popcount(q.y);
        auto order=[&](Mask goal,Mask active,Byte* idx){
            int count=0;
            Mask reached=goal;
            while(active&~reached){
                Mask more=((reached&geo.e[0])<<W)|((reached&geo.e[1])<<1)|
                          ((reached&geo.e[2])>>W)|((reached&geo.e[3])>>1);
                more&=~reached;
                if(!more)abort();
                EACH(x,more&active)idx[count++]=popcount(active&(b(x)-1));
                reached|=more;
            }
            if(count!=popcount(active))abort();
        };
        Byte xs[64],ys[64],data[64*64];
        order(top,q.x,xs);order(bot,q.y,ys);
        if(snake)reverse(xs,xs+nx);
        Byte* ptr=a.values.get()+q.off;
        if(ny<=32){
            // Permute a full opponent row in one masked vector. All
            // reads from adjacent layouts are masked to avoid races.
            auto mask=uint32_t((uint64_t(1)<<ny)-1);
            Byte inverse[32];
            if(restore)for(int y=0;y<ny;y++)inverse[ys[y]]=y;
            auto col=_mm256_maskz_loadu_epi8(mask,restore?inverse:ys);
            auto back=col;
            if(snake){
                auto end=_mm256_set1_epi8(ny-1);
                if(restore)back=_mm256_sub_epi8(end,col);
                else{
                    auto index=_mm256_set_epi64x(0x1f1e1d1c1b1a1918,0x1716151413121110,0x0f0e0d0c0b0a0908,0x0706050403020100);
                    back=_mm256_permutexvar_epi8(_mm256_sub_epi8(end,index),col);
                }
            }
            for(int x=0;x<nx;x++){
                int a=restore?x:xs[x],b=restore?xs[x]:x;
                auto row=_mm256_maskz_loadu_epi8(mask,ptr+ny*a);
                auto permuted=_mm256_permutexvar_epi8((x&1)?back:col,row);
                _mm256_mask_storeu_epi8(data+ny*b,mask,permuted);
            }
        }else if(!restore){
            for(int x=0;x<nx;x++)for(int y=0;y<ny;y++)
                data[x*ny+y]=ptr[xs[x]*ny+ys[snake&&(x&1)?ny-1-y:y]];
        }else{
            for(int x=0;x<nx;x++)for(int y=0;y<ny;y++)
                data[xs[x]*ny+ys[snake&&(x&1)?ny-1-y:y]]=ptr[x*ny+y];
        }
        memcpy(ptr,data,nx*ny);
    }
}
Walls mate(Walls p);
bool preferSorted(const Layer& a,Walls p){
    if(!sortedRows||p>mate(p)||a.bytes<65536)return false;
    if(sortedRows==2||sortedRows==4)return true;
    // Test a short prefix. Include whole matrices in the trial so it can
    // be inverted byte for byte before the file is written.
    size_t size=min(a.bytes,size_t(131072));
    Bin trial(ZSTD_compressBound(size));
    auto measure=[&](){
        auto n=ZSTD_compress(trial.data(),trial.size(),a.values.get(),size,2);
        check(!ZSTD_isError(n),"codec selection");
        return n;
    };
    auto plain=measure();
    permuteRows(a,false,size,sortedRows>=3);
    auto sorted=measure();
    permuteRows(a,true,size,sortedRows>=3);
    return 100*sorted<97*plain;
}
// Every 4 MiB slice is already a separate Zstandard frame. The file
// order is fixed, so existing sequential checkpoints remain readable.
static size_t width(size_t bytes){
    return min<size_t>({(bytes+BLOCK-1)/BLOCK,parallelChunks,size_t(omp_get_max_threads())});
}
static void parallelCode(FILE* fp,const Layer& u,int l,bool encode,bool filter=false){
    const size_t lanes=width(u.bytes),size=filter?runs::bound(BLOCK):BLOCK,bound=ZSTD_compressBound(size);
    static thread_local vector<Bin> localStaging;
    auto& staging=localStaging;
    if(filter){
        if(staging.size()<lanes)staging.resize(lanes);
        for(auto&v:staging)if(v.size()<runs::space(BLOCK))v.resize(runs::space(BLOCK));
    }
    static thread_local vector<Bin> localBuffer;
    auto& buffer=localBuffer;
    if(buffer.size()<lanes)buffer.resize(lanes);
    for(auto&v:buffer)if(v.size()<bound)v.resize(bound);
    vector<size_t> used(lanes);
    vector<ZSTD_CCtx*> enc(lanes);
    vector<ZSTD_DCtx*> dec(lanes);
    for(size_t j=0;j<lanes;j++){
        if(encode){
            auto ctx=enc[j]=ZSTD_createCCtx();
            check(ctx,"allocating encoder");
            check(!ZSTD_isError(ZSTD_CCtx_setParameter(ctx,ZSTD_c_compressionLevel,
                (l>=10&&l<=13)?peakLevel:level)),"compression level");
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
            if(filter){
                auto tmp=staging[j].data();
                if(encode){
                    auto len=runs::encode(data,n,tmp);
                    used[j]=ZSTD_compress2(enc[j],buffer[j].data(),bound,tmp,len);
                }else{
                    auto len=ZSTD_decompressDCtx(dec[j],tmp,runs::bound(n),buffer[j].data(),used[j]);
                    if(ZSTD_isError(len)||!runs::decode(tmp,len,data,n))used[j]=0;
                }
            }else if(encode)used[j]=ZSTD_compress2(enc[j],buffer[j].data(),bound,data,n);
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
    bool sorted=preferSorted(u,p),snake=sorted&&sortedRows>=3;
    if(sorted){
        if(audit){
            Bin saved(u.values.get(),u.values.get()+u.bytes);
            permuteRows(u,false,SIZE_MAX,snake);permuteRows(u,true,SIZE_MAX,snake);
            check(!memcmp(saved.data(),u.values.get(),u.bytes),"permutation round trip");
        }
        permuteRows(u,false,SIZE_MAX,snake);
    }
    bool filter=runFilter&&p<=mate(p)&&u.bytes>=1024;
    put64(fp,l|(sorted?SORT_FLAG:0)|(snake?SNAKE_FLAG:0)|(filter?RUN_FLAG:0));put64(fp,p);put64(fp,u.meta.size());put64(fp,u.bytes);
    if(filter||width(u.bytes)>1)parallelCode(fp,u,l,true,filter);
    else{
        auto ctx=ZSTD_createCCtx();
        ZSTD_CCtx_setParameter(ctx,ZSTD_c_compressionLevel,(l>=10&&l<=13)?peakLevel:level);
        ZSTD_CCtx_setParameter(ctx,ZSTD_c_checksumFlag,1);
        static thread_local Bin compressed;compressed.resize(ZSTD_compressBound(min(u.bytes,BLOCK)));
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
    u->values=workbuf::get(u->bytes+64);
    memset(u->values.get()+u->bytes,0,64);
    if(index)u->buildIndex();
    if(!u->bytes)return;
    auto name=path(l,p);
    FILE*fp=fopen(name.c_str(),"rb");
    check(fp,"open "+name);
    auto header=get64(fp);
    check(!(header&SNAKE_FLAG)||(header&SORT_FLAG),"unordered snake header");
    check((header&~(SORT_FLAG|SNAKE_FLAG|RUN_FLAG))==unsigned(l)&&get64(fp)==p&&get64(fp)==u->meta.size()&&get64(fp)==u->bytes,"wrong header "+name);
    bool filter=header&RUN_FLAG;
    check(!filter||(p<=mate(p)&&u->bytes>=1024),"unexpected run filter");
    if(filter||width(u->bytes)>1)parallelCode(fp,*u,l,false,filter);
    else{
        static thread_local Bin compressed;compressed.resize(ZSTD_compressBound(min(u->bytes,BLOCK)));
        auto ctx=ZSTD_createDCtx();
        for(size_t i=0;i<u->bytes;i+=BLOCK){
            size_t used=get64(fp),size=min(u->bytes-i,BLOCK);
            check(used<=compressed.size()&&fread(compressed.data(),1,used,fp)==used,"read "+name);
            check(ZSTD_decompressDCtx(ctx,u->values.get()+i,size,compressed.data(),used)==size,"invalid checksum or short read "+name);
            bytesRead+=used;
        }
        ZSTD_freeDCtx(ctx);
    }
    check(fgetc(fp)==EOF&&!ferror(fp),"trailing block data "+name);
    if(header&SORT_FLAG){
        check(p<=mate(p),"unexpected permutation in a residual file");
        permuteRows(*u,true,SIZE_MAX,header&SNAKE_FLAG);
    }
    check(fclose(fp)==0,"close "+name);
}
struct Count{
    uint64_t boards=0,states=0,rounds=0,raw=0,stored=0;
};
thread_local Count stats;
double start;
Walls vertical(Walls p){
    Walls ans=0;EACH(i,p)ans|=tb[i];return ans;
}
Walls mate(Walls p){
    if(!fold)return p;
    Walls q=vertical(p);return min(q,reverseKey(q));
}
// For vertically reflected positions roles exchange. If no stock allocation is a
// draw, winning thresholds are exactly complementary. Otherwise the difference
// from that prediction is the size of the interval of draws. Store this residual
// too, so no assumption on absence of draws is necessary.
unique_ptr<Layer> opposite(const Layer& a){
    auto b=make_unique<Layer>();
    b->meta.resize(a.meta.size());b->bytes=a.bytes;
    #pragma omp parallel for schedule(static) if(a.meta.size()>4096)
    for(size_t j=0;j<a.meta.size();j++){
        auto&q=a.meta[j];
        Walls w=vertical(q.key),r=reverseKey(w);
        if(beforeKey(r,w))w=r;
        Geometry g(w);
        auto x=g.can(top),y=g.can(bot);
        if(popcount(x)!=popcount(q.y)||popcount(y)!=popcount(q.x))abort();
        b->meta[j]={w,q.off,x,y};
    }
    return b;
}
void transform(Layer&a,Layer&dual,int l,bool encodeDelta,bool independent=false,bool oneWay=false){
    bool same=&a==&dual;
    if(paired&&!encodeDelta){
        a.lower=workbuf::get(a.bytes+64);
        memset(a.lower.get()+a.bytes,0,64);
        if(!same&&!oneWay){
            dual.lower=workbuf::get(dual.bytes+64);
            memset(dual.lower.get()+dual.bytes,0,64);
        }
    }
    int inf=stockWidth(l);
    Byte invert[256];
    for(int i=0;i<256;i++)invert[i]=17*inf-((i&15)*16+(i>>4));
    #pragma omp parallel for schedule(static) if(a.meta.size()>4096)
    for(size_t j=0;j<a.meta.size();j++){
        auto&u=a.meta[j];
        if(!u.x||!u.y)continue;
        auto oppositeKey=vertical(u.key);
        bool originalOrientation=true;
        if(same||independent){
            auto r=reverseKey(oppositeKey);
            if(beforeKey(r,oppositeKey)){oppositeKey=r;originalOrientation=false;}
        }
        auto&v=(same||independent)?dual.get(oppositeKey):dual.meta[j];
        int n=popcount(u.x),m=popcount(u.y);
        bool rotated=!originalOrientation||oppositeKey!=v.key;
        auto map=[&](int i){return rotated?N-1-i:(H-1-i/W)*W+i%W;};
        int order[64],row[64];
        int i=0;
        EACH(x,u.x)order[i++]=popcount(v.y&(b(map(x))-1));
        i=0;
        EACH(y,u.y)row[i++]=n*popcount(v.x&(b(map(y))-1));
        auto from=a.values.get()+u.off,to=dual.values.get()+v.off;
        if(paired){
            auto low=a.lower.get()+u.off;
            if(encodeDelta){
                for(int x=0;x<n;x++)for(int y=0;y<m;y++){
                    unsigned first=*from++,second=*low++;
                    if((first&15)<(second&15)||(first>>4)<(second>>4))abort();
                    unsigned delta=first-second;
                    to[row[y]+order[x]]=(delta<<4)|(delta>>4);
                }
            }else if(same||independent){
                auto lowDual=oneWay?nullptr:dual.lower.get()+v.off;
                for(int x=0;x<n;x++)for(int y=0;y<m;y++){
                    auto a=invert[to[row[y]+order[x]]];
                    if((a&15)>(*from&15)||(a>>4)>(*from>>4))abort();
                    if(!same&&!oneWay)lowDual[row[y]+order[x]]=invert[*from];
                    *low++=a;++from;
                }
            }else{
                auto lowDual=dual.lower.get()+v.off;
                for(int x=0;x<n;x++)for(int y=0;y<m;y++){
                    auto off=row[y]+order[x];
                    Byte estimate=invert[*from];
                    lowDual[off]=estimate;
                    to[off]+=estimate;
                    *low++=invert[to[off]];++from;
                }
            }
            continue;
        }
        for(int x=0;x<n;x++)for(int y=0;y<m;y++){
            auto prediction=invert[*from++];
            auto& out=to[row[y]+order[x]];
            if(encodeDelta){
                if((out&15)<(prediction&15)||(out>>4)<(prediction>>4))abort();
                out-=prediction;
            }else out+=prediction;
        }
    }
}
// A pair of pawns cannot coincide. These alignment entries always have
// thresholds (0,inf) and are ignored by legal moves. Replace them by a
// neighbouring byte before compression, then restore them on decode.
void diagonal(Layer& a,int l,bool restore){
    int inf=stockWidth(l);
    for(const auto&u:a.meta){
        auto base=a.values.get()+u.off;
        int n=popcount(u.y);
        EACH(z,u.x&u.y){
            int pos=popcount(u.x&(b(z)-1))*n+popcount(u.y&(b(z)-1));
            if(!restore&&base[pos]!=inf)abort();
            base[pos]=restore?inf:(pos?base[pos-1]:0);
        }
    }
}
// Both orientations store layouts in the same order within a pair
// of files. The secondary file contains only draw residuals. Most boards
// contain no draws, so a canonical lookup usually needs no transpose.
unique_ptr<Layer> residualShape(const Layer& a){
    auto out=make_unique<Layer>();
    out->bytes=a.bytes;out->meta.resize(a.meta.size());
    return out;
}
void residual(Layer& a,Layer& delta,bool pack,bool sparse=false){
    if(!a.bytes)return;
    alignas(64) static const Byte empty[64*64]={};
    if(pack)memset(delta.values.get(),0,delta.bytes);
    else if(sparse&&a.bytes<UINT32_MAX){
        // A sparse lower threshold is stored only for layouts with draws.
        a.lowOfs.resize(a.meta.size(),UINT32_MAX);
        size_t used=0;
        for(size_t j=0;j<a.meta.size();++j){
            auto& q=a.meta[j];
            int len=popcount(q.x)*popcount(q.y);
            if(!memcmp(empty,delta.values.get()+q.off,len))continue;
            a.lowOfs[j]=used;
            used+=len;
        }
        a.lower=workbuf::get(used+64);
        memset(a.lower.get()+used,0,64);
        if(!used)return;
    }else{
        a.lower=workbuf::get(a.bytes+64);
        memcpy(a.lower.get(),a.values.get(),a.bytes);
    }
    alignas(64) static const Byte zeros[64*64]={};
    #pragma omp parallel for schedule(static) if(a.meta.size()>4096)
    for(size_t j=0;j<a.meta.size();j++){
        auto&q=a.meta[j];
        int n=popcount(q.x),m=popcount(q.y);
        if(!n||!m)continue;
        Byte* high=a.values.get()+q.off;
        size_t off=q.off;
        if(!a.lowOfs.empty()){
            off=a.lowOfs[j];
            if(off==UINT32_MAX)continue;
        }
        Byte* low=a.lower.get()+off;
        Byte* d=delta.values.get()+q.off;
        if(a.lowOfs.empty()&&(pack?!memcmp(high,low,n*m):!memcmp(zeros,d,n*m)))continue;
        auto w=vertical(q.key);
        bool rotated=beforeKey(reverseKey(w),w);
        auto rank=[&](Mask mask,int size,int x,int i){
            if(rotated)return size-1-i;
            int first=x/W*W;
            return size-popcount(mask&(b(first+W)-1))
                       +popcount(mask&(b(x)-b(first)));
        };
        int order[64],row[64];
        int i=0;
        EACH(x,q.x){order[i]=rank(q.x,n,x,i);++i;}
        i=0;
        EACH(y,q.y){row[i]=n*rank(q.y,m,y,i);++i;}
        for(int x=0;x<n;x++)for(int y=0;y<m;y++){
            auto& byte=d[row[y]+order[x]];
            auto& lo=low[x*m+y];
            auto hi=high[x*m+y];
            if(pack){
                if((hi&15)<(lo&15)||(hi>>4)<(lo>>4))abort();
                unsigned e=hi-lo;
                byte=(e<<4)|(e>>4);
            }else lo=hi-Byte((byte<<4)|(byte>>4));
        }
    }
}
// Blocks with no draw have identical upper and lower threshold matrices.
// Store only the changed matrices, in the primary orientation. The shorter
// frames are still checksummed and are indexed by the layout order of the
// primary block. Both orientations can share the same list of offsets.
constexpr uint64_t COMPACT_FLAG=uint64_t(1)<<61;
bool compact=false;
static void sparseWrite(const string&name,const Layer&u,int l,Walls p){
    if(!u.bytes)return;
    FILE*fp=fopen((name+".temp").c_str(),"wb");
    check(fp,"open "+name);
    vector<uint32_t> changed;
    size_t body=0;
    for(size_t j=0;j<u.meta.size();++j){
        auto &q=u.meta[j];int n=popcount(q.x)*popcount(q.y);
        if(!memcmp(u.values.get()+q.off,u.lower.get()+q.off,n))continue;
        changed.push_back(j);body+=n;
    }
    Layer diff;
    size_t off=4+changed.size()*4;
    diff.bytes=off+body;diff.values=workbuf::get(diff.bytes+64);
    uint32_t count=changed.size();
    memcpy(diff.values.get(),&count,4);
    if(count)memcpy(diff.values.get()+4,changed.data(),count*4);
    for(auto j:changed){
        auto &q=u.meta[j];int n=popcount(q.x)*popcount(q.y);
        auto dst=diff.values.get()+off;
        auto src=u.values.get()+q.off,low=u.lower.get()+q.off;
        for(int i=0;i<n;++i)dst[i]=src[i]-low[i];
        off+=n;
    }
    check(off==diff.bytes,"draw block size");
    put64(fp,l|COMPACT_FLAG);put64(fp,p);put64(fp,u.meta.size());
    put64(fp,u.bytes);put64(fp,diff.bytes);
    parallelCode(fp,diff,l,true);
    check(fclose(fp)==0,"close "+name);
    fs::rename(name+".temp",name);
}
static bool sparseRead(Layer &u,int l,Walls p){
    if(!u.bytes)return false;
    auto name=path(l,p);
    FILE*fp=fopen(name.c_str(),"rb");
    check(fp,"open "+name);
    auto header=get64(fp);
    if(!(header&COMPACT_FLAG)){check(!fclose(fp),"close "+name);return false;}
    check(header==(unsigned(l)|COMPACT_FLAG)&&get64(fp)==p&&get64(fp)==u.meta.size()&&get64(fp)==u.bytes,
          "wrong draw header "+name);
    Layer diff;
    diff.bytes=get64(fp);
    check(diff.bytes>=4&&diff.bytes<=u.bytes+4+4*u.meta.size()&&u.bytes<UINT32_MAX,"draw file length");
    diff.values=workbuf::get(diff.bytes+64);
    memset(diff.values.get()+diff.bytes,0,64);
    parallelCode(fp,diff,l,false);
    check(fgetc(fp)==EOF&&!ferror(fp)&&fclose(fp)==0,"trailing draw data "+name);
    uint32_t count;
    memcpy(&count,diff.values.get(),4);
    size_t off=4+size_t(count)*4;
    check(off<=diff.bytes&&count<=u.meta.size(),"draw record count");
    u.lowOfs.assign(u.meta.size(),UINT32_MAX);
    // Keep only the matrices that differ, at offsets in the decoded block.
    // The original indices in the first few bytes are no longer needed.
    for(unsigned i=0;i<count;++i){
        uint32_t j;memcpy(&j,diff.values.get()+4+size_t(i)*4,4);
        check(j<u.meta.size()&&u.lowOfs[j]==UINT32_MAX,"duplicate or out-of-range board");
        auto &q=u.meta[j];int n=popcount(q.x)*popcount(q.y);
        check(n>0&&off+n<=diff.bytes&&off<UINT32_MAX,"draw record length");
        u.lowOfs[j]=off;
        auto dst=diff.values.get()+off,src=u.values.get()+q.off;
        for(int k=0;k<n;++k)dst[k]=src[k]-dst[k];
        off+=n;
    }
    check(off==diff.bytes,"unused draw bytes");
    u.lower=move(diff.values);
    return true;
}
static unique_ptr<Layer> sparseOther(const Layer& a,int l){
    auto v=make_unique<Layer>();
    v->bytes=a.bytes;
    v->meta.resize(a.meta.size());
    v->values=workbuf::get(v->bytes+64);
    memset(v->values.get()+v->bytes,0,64);
    v->lowOfs=a.lowOfs;
    size_t total=0;
    for(size_t j=0;j<a.meta.size();++j)if(a.lowOfs[j]!=UINT32_MAX){
        auto &q=a.meta[j];
        total=max(total,size_t(a.lowOfs[j])+popcount(q.x)*popcount(q.y));
    }
    v->lower=workbuf::get(total+64);
    memset(v->lower.get()+total,0,64);
    int inf=stockWidth(l);
    Byte invert[256];
    for(int i=0;i<256;i++)invert[i]=17*inf-((i&15)*16+(i>>4));
    #pragma omp parallel for schedule(static) if(a.meta.size()>4096)
    for(size_t j=0;j<a.meta.size();++j){
        auto&q=a.meta[j];
        auto w=vertical(q.key),r=reverseKey(w);
        bool rotated=beforeKey(r,w);
        if(rotated)w=r;
        int n=popcount(q.x),m=popcount(q.y);
        int order[64],row[64];
        auto map=[&](int i){return rotated?N-1-i:(H-1-i/W)*W+i%W;};
        Mask X=0,Y=0;
        EACH(x,q.x)Y|=b(map(x));
        EACH(y,q.y)X|=b(map(y));
        v->meta[j]={w,q.off,X,Y};
        if(!n||!m)continue;
        int i=0;
        EACH(x,q.x)order[i++]=popcount(Y&(b(map(x))-1));
        i=0;
        EACH(y,q.y)row[i++]=n*popcount(X&(b(map(y))-1));
        auto src=a.values.get()+q.off;
        auto dst=v->values.get()+q.off;
        auto offset=a.lowOfs[j];
        if(offset==UINT32_MAX){
            for(int x=0;x<n;x++){
                auto p=dst+order[x];
                for(int y=0;y<m;y++)p[row[y]]=invert[*src++];
            }
        }else{
            auto low=a.lower.get()+offset,base=v->lower.get()+offset;
            for(int x=0;x<n;x++)for(int y=0;y<m;y++){
                auto k=row[y]+order[x];
                dst[k]=invert[*low++];base[k]=invert[*src++];
            }
        }
    }
    v->buildIndex();
    return v;
}
using Parts=map<Walls,unique_ptr<Layer>>;
thread_local Parts memo;
thread_local map<Walls,uint64_t> lastSeen;
thread_local uint64_t clockTick=0;
void prune(Walls p){
    for(auto q:{p,mate(p)}){memo.erase(q);lastSeen.erase(q);}
    if(!cacheBudget){memo.clear();lastSeen.clear();return;}
    size_t used=0;
    for(auto&[key,ptr]:memo)
        used+=ptr->bytes*(paired?2:1)+sizeof(Board)*ptr->meta.capacity()+4*ptr->index.capacity();
    while(used>cacheBudget&&!lastSeen.empty()){
        Walls oldest=min_element(lastSeen.begin(),lastSeen.end(),[](auto& a,auto& b){return a.second<b.second;})->first;
        Walls q=mate(oldest);
        auto evict=[&](Walls w){
            auto& ptr=memo.at(w);
            used-=ptr->bytes*(paired?2:1)+sizeof(Board)*ptr->meta.capacity()+4*ptr->index.capacity();
            memo.erase(w);lastSeen.erase(w);
        };
        evict(oldest);
        if(q!=oldest)evict(q);
    }
}
Layer* fetch(Parts&inputs,int l,Walls key,bool singleSide=false){
    lastSeen[key]=lastSeen[mate(key)]=++clockTick;
    auto&slot=inputs[key];
    if(!slot){
        Walls other=mate(key);
        Walls a=min(key,other),b=max(key,other);
        if(singleSide&&plainInput==l&&key!=other){a=key;b=other;}
        auto u=outline(l,a);
        decode(l,a,u.get(),!singleSide||a==key);
        bool independent=plainInput==l;
        if(fold&&!independent)diagonal(*u,l,true);
        if(b!=a){
            if(paired&&!independent&&sparseRead(*u,l,b)){
                if(!singleSide||b==key)inputs[b]=sparseOther(*u,l);
            }else if(!independent&&singleSide&&a==key){
                auto v=residualShape(*u);
                decode(l,b,v.get(),false);residual(*u,*v,false,true);
            }else{
                auto v=independent?outline(l,b):opposite(*u);
                decode(l,b,v.get());
                transform(*u,*v,l,false,independent,independent&&singleSide);
                if(!singleSide||b==key)inputs[b]=move(v);
            }
        }else if(paired)transform(*u,*u,l,false);
        inputs[a]=move(u);
    }
    return slot.get();
}
bool stockSplit=false;
void compute(Layer&cur,Parts&inputs,int l,Walls p,bool forceSingle=false){
    bool twin=paired&&!forceSingle&&mate(p)!=p;
    stats.boards+=cur.meta.size()*(1+twin);
    stats.raw+=cur.bytes*(1+twin);
    // Count with both orientations and no coincident pawns.
    for(const auto&q:cur.meta){
        auto area=popcount(q.x)*popcount(q.y)-popcount(q.x&q.y);
        stats.states+=uint64_t(area)*(1+twin)*(q.key==reverseKey(q.key)?1:2)*2*(stockWidth(l));
    }
    if(!cur.bytes)return;
    cur.values=workbuf::get(cur.bytes+64);
    if(twin)cur.lower=workbuf::get(cur.bytes+64);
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
            bool singleSide=paired&&!audit&&!cacheBudget&&!wanted.count(mate(key));
            children[i]=fetch(inputs,l+1,key,singleSide);
            if(paired&&!audit&&!cacheBudget){
                // Only one orientation of each pair may be needed by
                // the entire current prefix. Both are recoverable from disk.
                auto partner=mate(key);
                if(!wanted.count(partner)){
                    inputs.erase(partner);lastSeen.erase(partner);
                }
                if(!twin)inputs.at(key)->lower.reset();
            }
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
                    Work work;DualWork dual;
                    #pragma omp for schedule(static)
                    for(size_t j=0;j<cur.meta.size();j++){
                        auto&q=cur.meta[j];
                        auto out=cur.values.get()+q.off;
                        if(twin)dual.partial(q,children,l,out,cur.lower.get()+q.off,group,consumed!=0);
                        else work.partial(q,children,l,out,nullptr,group,consumed!=0);
                    }
                }
                consumed|=group;
                inputs.clear();lastSeen.clear();
                EACH(i,group)children[i]=nullptr;
            }
        }
        EACH(i,avail&~consumed)attach(i);
    }
    uint64_t rounds=0;
    #pragma omp parallel reduction(+:rounds) if(cur.meta.size()>1024)
    {
        Work work;
        DualWork dual;
        #pragma omp for schedule(dynamic,128)
        for(size_t j=0;j<cur.meta.size();j++){
            auto&q=cur.meta[j];
            if(twin)rounds+=dual.run(q,children,l,cur.values.get()+q.off,cur.lower.get()+q.off,consumed);
            else rounds+=work.run(q,children,l,cur.values.get()+q.off,consumed);
        }
    }
    stats.rounds+=rounds;
    if(l==0){
        cur.buildIndex();
        // A small independently readable boundary for reconstructing
        // every opening move. Include the root so all pawn pairs can be compared.
        if(const auto filename=getenv("Q_OPENING_TABLE")){
            check(L>0&&W>=3,"boundary export needs at least one wall and three columns");
            FILE *out=fopen(filename,"wb");
            check(out!=nullptr,"open boundary");
            if(stockSplit)fprintf(out,"OP2 %d %d %d %d\n",W,H,K,2*K-stockDebit);
            else fprintf(out,"OP1 %d %d %d\n",W,H,K);
            for(int j=0;j<=2*M;j++){
                auto &child=j==2*M?cur:*children[j];
                Walls wall=j==2*M?0:f(j);
                for(int x=0;x<N-W;x++)for(int y=W;y<N;y++){
                    if(x==y)continue;
                    int first=child.read(wall,x,y,true);
                    int second=child.read(wall,x,y,false);
                    int bound=stockWidth(j==2*M?0:1);
                    check(0<=first&&first<=bound&&0<=second&&second<=bound,"boundary data");
                    fputc(first*16+second,out);
                }
            }
            check(!ferror(out)&&!fclose(out),"boundary write");
        }
        if(stockSplit)reportTotals(cur,children,2*K-stockDebit);
        else report(cur,children);
        fflush(stdout);
    }
}
void solve(int l,Walls p){
    auto a=outline(l,p);
    Parts& inputs=memo;
    compute(*a,inputs,l,p);
    if(l==0)return;
    Walls q=mate(p);
    size_t prior=bytesWritten;
    if(q!=p&&compact&&paired&&!audit&&a->bytes+4+a->meta.size()*4<UINT32_MAX){
        prune(p);
        sparseWrite(path(l,q),*a,l,q);
    }else if(q!=p){
        auto v=paired&&!audit?residualShape(*a):opposite(*a);
        if(paired)v->values=workbuf::get(v->bytes+64);
        else compute(*v,inputs,l,q);
        if(audit){
            Count backup=stats;
            auto normal=outline(l,p),other=opposite(*normal);
            compute(*normal,inputs,l,p,true);compute(*other,inputs,l,q,true);
            transform(*a,*v,l,true);
            transform(*a,*v,l,false);
            if(a->bytes){
                check(!memcmp(a->values.get(),normal->values.get(),a->bytes),"first player mismatch");
                check(!memcmp(v->values.get(),other->values.get(),v->bytes),"second player mismatch");
            }
            stats=backup;
        }
        prune(p);
        if(audit){
            auto sparse=residualShape(*a);
            sparse->values=workbuf::get(a->bytes+64);
            residual(*a,*sparse,true);
            transform(*a,*v,l,true);
            if(a->bytes){
                check(!memcmp(v->values.get(),sparse->values.get(),a->bytes),"sparse draw packing mismatch");
                auto previous=move(a->lower);
                residual(*a,*sparse,false);
                check(!memcmp(a->lower.get(),previous.get(),a->bytes),"sparse draw expansion mismatch");
                residual(*a,*sparse,false,true);
                for(size_t j=0;j<a->meta.size();++j){
                    auto &u=a->meta[j];
                    auto lower=a->lower.get();
                    if(!a->lowOfs.empty()){
                        auto offset=a->lowOfs[j];
                        lower=offset==UINT32_MAX?a->values.get()+u.off:a->lower.get()+offset;
                    }
                    else lower+=u.off;
                    check(!memcmp(lower,previous.get()+u.off,popcount(u.x)*popcount(u.y)),"sparse lookup mismatch");
                }
            }
        }else if(paired)residual(*a,*v,true);
        else transform(*a,*v,l,true);
        encode(path(l,q),*v,l,q);
    }
    prune(p);
    if(fold)diagonal(*a,l,false);
    encode(path(l,p),*a,l,p);
    stats.stored+=bytesWritten-prior;
}
// Save every two-wall position before retiring any layer-two blocks.
// Each pawn pair is stored even if unreachable. Only 255 denotes that
// one of the pawns has no legal path to its goal in this geometry.
void savePairs(const char* file){
    check(L>=2&&W>=3&&stockWidth(2)<15,"pair export needs two layers, three columns and width below 15");
    FILE *out=fopen(file,"wb");
    check(out,"open pair file");
    fprintf(out,"PAIR1 %d %d %d %d\n",W,H,K,2*K-stockDebit);
    Parts inputs;
    for(int i=0;i<2*M;i++)for(int j=i+1;j<2*M;j++){
        if(conflict[i]&f(j))continue;
        Walls key=f(i)|f(j),other=reverseKey(key);
        auto block=fetch(inputs,2,(beforeKey(other,key)?other:key)&prefixMask);
        fputc(i,out);fputc(j,out);
        for(int x=0;x<N-W;x++)for(int y=W;y<N;y++){
            if(x==y)continue;
            int a=block->read(key,x,y,true),b=block->read(key,x,y,false);
            if(a<0||b<0){
                check(a==-1&&b==-1,"inconsistent reachability");
                fputc(255,out);
            }else{
                check(a<=stockWidth(2)&&b<=stockWidth(2)&&a*16+b!=255,"invalid pair scores");
                fputc(a*16+b,out);
            }
        }
    }
    check(!ferror(out)&&!fclose(out),"pair file write");
    lastSeen.clear();
}
int main(int argc,char**argv){
    if(argc<6){
        fprintf(stderr,"usage: [Q_TOTAL=T] sweep W H K threads cache_dir [prefix_columns | -prefix_rows] [zstd_level] [fold|plain|dual|audit] [cache_MiB] [peak_zstd] [stop_after_layer] [adopt_plain_layer] [reorder_0_to_4] [pool_from_MiB] [pool_width] [codec_workers]\n");return 2;
    }
    W=atoi(argv[1]);H=atoi(argv[2]);K=atoi(argv[3]);
    omp_set_num_threads(atoi(argv[4]));
    directory=argv[5];
    int mode=argc>6?atoi(argv[6]):1;
    level=argc>7?atoi(argv[7]):2;
    audit=argc>8&&string(argv[8])=="audit";
    paired=audit||(argc>8&&string(argv[8])=="dual");
    fold=paired||(argc>8&&string(argv[8])=="fold");
    cacheBudget=argc>9?(size_t(atoi(argv[9]))<<20):0;
    peakLevel=argc>10?atoi(argv[10]):level;
    stopAfter=argc>11?atoi(argv[11]):0;
    plainInput=argc>12?atoi(argv[12]):-1;
    sortedRows=argc>13?atoi(argv[13]):0;
    if(argc>14){
        int n=atoi(argv[14]);
        poolMin=n<0?1:size_t(n)<<20;
        if(argc>15)poolCount=atoi(argv[15]);
        check(poolCount>=1&&poolCount<=64,"bad pooling width");
    }
    if(argc>16)parallelChunks=atoi(argv[16]);
    check(parallelChunks<=64,"bad codec width");
    check(sortedRows>=0&&sortedRows<=4,"bad reorder mode");
    check(plainInput<0||(plainInput>0&&paired),"adopting plain layout requires dual or audit mode");
    if(auto code=getenv("Q_RUNS")){
        check(!strcmp(code,"0")||!strcmp(code,"1"),"Q_RUNS needs 0 or 1");
        runFilter=atoi(code);
    }
    if(auto code=getenv("Q_SPARSE")){
        check(!strcmp(code,"0")||!strcmp(code,"1"),"Q_SPARSE needs 0 or 1");
        compact=atoi(code);
    }
    if(auto code=getenv("Q_SEQUENTIAL")){
        check(!strcmp(code,"0")||!strcmp(code,"1")||!strcmp(code,"2"),"Q_SEQUENTIAL needs 0, 1 or 2");
        sweepOrder=atoi(code);
    }
    int teams=1,teamFrom=1;
    if(auto code=getenv("Q_TEAMS"))teams=atoi(code);
    if(auto code=getenv("Q_TEAM_FROM"))teamFrom=atoi(code);
    check(teams>=1&&teams<=64&&teamFrom>=0,"bad block teams");
    int inner=omp_get_max_threads();
    parallelChunks=max(parallelChunks,1u);
    setup();
    if(const auto t=getenv("Q_TOTAL")){
        char *end=nullptr;
        long total=strtol(t,&end,10);
        check(*t&&!*end&&total>=0&&total<=2*K,"invalid Q_TOTAL");
        stockSplit=true;
        stockDebit=2*K-int(total);
        L=min(int(total),M);
    }
    check(!paired||N-W<=31,"dual mode needs at most 31 non-goal squares");
    start=omp_get_wtime();
    printf("width=%d height=%d walls=%d\n",W,H,K);fflush(stdout);
    for(int i=0;i<2*M;i++){
        int y=i%M/(W-1),x=i%(W-1);
        if(mode<0?y< -mode:min(x,W-2-x)<mode)prefixMask|=f(i);
    }
    check(prefixMask==reverseKey(prefixMask),"asymmetric partition");
    if(fold)check(prefixMask==vertical(prefixMask),"pairing requires both symmetries");
    suffixes.resize(L+1);
    enumerate(true,0,0,0,prefixMask);
    enumerate(false,0,0,0,universe^prefixMask);
    erase_if(prefixes,[](Walls v){return mate(v)<v;});
    sort(prefixes.begin(),prefixes.end(),[](Walls a,Walls b){
        return popcount(a)==popcount(b)?a<b:popcount(a)<popcount(b);
    });
    fprintf(stderr,"prefixes %zu mask %lx\n",prefixes.size(),prefixMask);
    const char* pairs=getenv("Q_PAIR_TABLE");
    if(auto code=getenv("Q_PAIRS_ONLY")){
        check(pairs&&*pairs&&!strcmp(code,"1"),"pair re-export needs Q_PAIRS_ONLY=1 and Q_PAIR_TABLE");
        savePairs(pairs);
        return 0;
    }
    fs::create_directories(directory);
    const auto cp=directory+"/position";
    string id=string(fold?"f2_":"q1_")+to_string(W)+"_"+to_string(H)+"_"+to_string(K)+"_"+to_string(prefixMask);
    if(stockDebit){
        id+="_total"+to_string(2*K-stockDebit);
        check(plainInput<0,"cannot adopt plain layer with other stock split");
    }
    string oldId="q1_"+id.substr(3);
    if(plainInput>=0)id+="_from"+to_string(plainInput);
    int levelStart=L;size_t first=0;
    if(fs::exists(cp)){
        ifstream stream(cp);
        string previous;
        stream>>previous>>levelStart>>first>>stats.boards>>stats.states>>stats.rounds>>stats.raw>>stats.stored;
        bool adopt=plainInput>0&&previous==oldId&&first==0&&levelStart+1==plainInput;
        check(stream.good()&&(previous==id||adopt),"bad or incompatible checkpoint");
        if(adopt)fprintf(stderr,"adopting unpaired input layer %d\n",plainInput);
        fprintf(stderr,"resuming layer %d block %zu\n",levelStart,first);
    }else check(plainInput<0&&fs::is_empty(directory),"use empty cache directory or a compatible checkpoint");
    auto save=[&](int l,size_t idx){
        ofstream s(cp+".temp");
        s<<id<<' '<<l<<' '<<idx<<' '<<stats.boards<<' '<<stats.states<<' '<<stats.rounds<<' '<<stats.raw<<' '<<stats.stored<<'\n';
        s.close();check(!s.fail(),"checkpoint write");
        fs::rename(cp+".temp",cp);
    };
    if(!fs::exists(cp))save(L,0);
    double last=0;
    for(int l=levelStart;l>=0;l--){
        auto commit=[&](size_t begin,size_t end){
            if(l){
                // Save the consecutive completed range before removing its
                // inputs. A crash can leave extra files, never missing ones.
                save(l,end);
                if(l<L)for(size_t i=begin;i<end;i++){
                    auto p=prefixes[i];
                    fs::remove(path(l+1,p));
                    if(mate(p)!=p)fs::remove(path(l+1,mate(p)));
                }
            }
        };
        auto progress=[&](size_t end,const Count& sofar){
            double now=omp_get_wtime()-start;
            if(now-last>60){
                last=now;
                fprintf(stderr,"layer %d block %zu/%zu boards %lu disk %.3f GB elapsed %.2fs\n",l,end,prefixes.size(),sofar.boards,sofar.stored*1e-9,now);
            }
        };
        auto merge=[](Count& t,const Count& r){
            t.boards+=r.boards;t.states+=r.states;t.rounds+=r.rounds;
            t.raw+=r.raw;t.stored+=r.stored;
        };
        // Same-size prefixes need different input blocks at that size.
        // All other reads are strictly larger prefixes. The two reflections
        // of a block are assigned to a single worker by the original fold.
        for(size_t lo=first;lo<prefixes.size();){
            int weight=popcount(prefixes[lo]);
            if(weight>l+1)break;
            size_t hi=lo+1;
            while(hi<prefixes.size()&&popcount(prefixes[hi])==weight)++hi;
            if(weight>l){
                if(l)commit(lo,hi);
            }else if(!l||teams==1||weight<teamFrom||hi==lo+1){
                for(size_t i=lo;i<hi;i++){
                    solve(l,prefixes[i]);
                    commit(i,i+1);
                    progress(i+1,stats);
                }
            }else{
                memo.clear();lastSeen.clear();
                struct Completed {Count data;size_t read=0;bool ready=false;};
                vector<Completed> blocks(hi-lo);
                mutex guard;
                condition_variable cv;
                size_t assign=lo,retire=lo;
                bool failed=false;
                exception_ptr error;
                int jobs=min<size_t>(teams,hi-lo);
                auto worker=[&]{
                    try{
                        omp_set_num_threads(inner);
                        // TLS pool must outlive the maps that own its buffers.
                        (void)workbuf::pages.claimed;
                        for(;;){
                            size_t index;
                            {
                                unique_lock lock(guard);
                                cv.wait(lock,[&]{return failed||assign==hi||assign-retire<size_t(2*jobs);});
                                if(failed||assign==hi)break;
                                index=assign++;
                            }
                            stats={};bytesRead=bytesWritten=0;
                            solve(l,prefixes[index]);
                            {
                                lock_guard lock(guard);
                                blocks[index-lo]={stats,bytesRead,true};
                            }
                            cv.notify_all();
                        }
                    }catch(...){
                        lock_guard lock(guard);
                        if(!failed)error=current_exception();
                        failed=true;cv.notify_all();
                    }
                    memo.clear();lastSeen.clear();
                };
                vector<thread> workers;
                try{
                    for(int i=0;i<jobs;i++)workers.emplace_back(worker);
                    for(;;){
                        unique_lock lock(guard);
                        cv.wait(lock,[&]{return failed||retire==hi||blocks[retire-lo].ready;});
                        if(failed||retire==hi)break;
                        size_t next=retire;
                        while(next<hi&&blocks[next-lo].ready){
                            auto &b=blocks[next-lo];
                            merge(stats,b.data);
                            bytesWritten+=b.data.stored;bytesRead+=b.read;
                            ++next;
                        }
                        // Only the coordinator writes the checkpoint. Its
                        // counters include exactly this prefix of the layer.
                        commit(retire,next);progress(next,stats);
                        retire=next;
                        lock.unlock();cv.notify_all();
                    }
                }catch(...){
                    lock_guard lock(guard);
                    if(!failed)error=current_exception();
                    failed=true;cv.notify_all();
                }
                for(auto& t:workers)t.join();
                if(error)rethrow_exception(error);
                check(retire==hi,"unfinished block group");
            }
            lo=hi;
        }
        fprintf(stderr,"done %2d layouts %10lu positions %15lu rounds %11lu raw %7.3f GB stored %7.3f GB read %7.3f GB time %.2fs\n",
            l,stats.boards,stats.states,stats.rounds,stats.raw*1e-9,stats.stored*1e-9,bytesRead*1e-9,omp_get_wtime()-start);
        memo.clear();lastSeen.clear();
        stats={};first=0;
        if(l==2&&pairs)savePairs(pairs);
        if(l)save(l-1,0);
        if(l&&l==stopAfter){fprintf(stderr,"checkpoint after layer %d\n",l);break;}
    }
    return 0;
}
