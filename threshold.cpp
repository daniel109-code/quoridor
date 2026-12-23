#include "attractor.hpp"
vector<vector<Walls>> lists;
void generate(int l,Walls mask,Walls flipped,Walls allowed){
    if(mask<=flipped)lists[l].push_back(mask);
    if(l<L)while(allowed){
        int i=countr_zero(allowed);allowed^=f(i);
        generate(l+1,mask|f(i),flipped|lr[i],allowed&~conflict[i]);
    }
}
int main(int argc,char** argv){
    if(argc<4){fprintf(stderr,"usage: threshold width height walls [threads [--total T]]\n");return 2;}
    W=atoi(argv[1]);H=atoi(argv[2]);K=atoi(argv[3]);
    omp_set_num_threads(argc>4?atoi(argv[4]):4);
    setup();
    bool totals=argc>5;
    int total=2*K;
    if(totals){
        if(argc!=7||string(argv[5])!="--total")return 2;
        total=atoi(argv[6]);
        if(total<0||total>2*K)return 2;
    }
    int last=min(total,M),debit=2*K-total;
    L=last;
    printf("width=%d height=%d walls=%d\n",W,H,K);fflush(stdout);
    double start=omp_get_wtime();
    lists.resize(L+1);
    generate(0,0,0,universe);
    unique_ptr<Layer> next;
    // The attractor uses the total stock consumed as its layer number.
    // Count the initial debit in that coordinate alone.
    L=last+debit;
    for(int l=last;l>=0;l--){
        auto cur=make_unique<Layer>(lists[l]);
        uint64_t its=0;
        const Layer* children[64];fill_n(children,64,next.get());
        // A wide layer can be written sequentially while its successor
        // is alive. Decode it for random access once that successor is gone.
        constexpr size_t block=1u<<16;
        bool spool=l>0 && cur->bytes>(1ul<<30);
        FILE* file=spool?tmpfile():nullptr;
        if(spool&&!file)abort();
        size_t step=spool?block:cur->meta.size();
        if(!spool)cur->values.reset(new Byte[cur->bytes+64]);
        vector<Byte> packed,scratch;
        size_t compressedSize=0;
        auto offset=[&](size_t end){return end<cur->meta.size()?cur->meta[end].off:cur->bytes;};
        for(size_t begin=0;begin<cur->meta.size();begin+=step){
            size_t end=min(cur->meta.size(),begin+step),base=offset(begin),size=offset(end)-base;
            if(spool)scratch.resize(size+64);
            Byte* dest=spool?scratch.data():cur->values.get();
            #pragma omp parallel reduction(+:its)
            {
                Work work;
                #pragma omp for schedule(dynamic,128)
                for(size_t i=begin;i<end;i++){
                    auto& q=cur->meta[i];
                    its+=work.run(q,children,l+debit,dest+(q.off-base));
                }
            }
            if(spool){
                packed.resize(ZSTD_compressBound(size));
                size_t used=ZSTD_compress(packed.data(),packed.size(),scratch.data(),size,1);
                if(ZSTD_isError(used)||fwrite(&used,sizeof used,1,file)!=1||
                   fwrite(packed.data(),1,used,file)!=used)abort();
                compressedSize+=used;
            }
        }
        if(l)next.reset();
        if(spool){
            fprintf(stderr,"spooled %zu bytes, ratio %.3f\n",compressedSize,cur->bytes/double(compressedSize));
            if(fseek(file,0,SEEK_SET)!=0)abort();
            cur->values.reset(new Byte[cur->bytes+64]);
            for(size_t begin=0;begin<cur->meta.size();begin+=step){
                size_t end=min(cur->meta.size(),begin+step),base=offset(begin),size=offset(end)-base;
                size_t used;
                if(fread(&used,sizeof used,1,file)!=1)abort();
                packed.resize(used);
                if(fread(packed.data(),1,used,file)!=used||
                    ZSTD_decompress(cur->values.get()+base,size,packed.data(),used)!=size)abort();
            }
            fclose(file);
        }
        cur->buildIndex();
        if(!l){
            if(totals)reportTotals(*cur,children,total);
            else report(*cur,children);
        }
        fprintf(stderr,"layer %2d layouts %9zu bytes %12zu rounds %12lu elapsed %.3fs\n",l,cur->meta.size(),cur->bytes,its,omp_get_wtime()-start);
        next=move(cur);
    }
}
