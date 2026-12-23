#pragma once
struct RaceOrder {
    int dx[64]={},dy[64]={},x[64],y[64];
    int cols,rows;
    static int distances(const Geometry&g,Mask squares,Mask goal,int* d,int* order){
        int n=0,steps=0;
        Mask reach=goal;
        while(squares){
            ++steps;
            reach|=((reach&g.e[0])<<W)|((reach&g.e[1])<<1)|((reach&g.e[2])>>W)|((reach&g.e[3])>>1);
            if(steps>63)abort();
            EACH(i,squares&reach){d[i]=steps;order[n++]=i;}
            squares&=~reach;
        }
        return n;
    }
    void prepare(const Board&q){
        Geometry g(q.key);
        rows=distances(g,q.x,top,dx,x);
        cols=distances(g,q.y,bot,dy,y);
    }
    // Code the duration as a residue relative to the transparent distance.
    // Code an upset against the wall-free distance comparison separately.
    // Within a color, durations belong to [1,126]. Reserve 254 for draws.
    static int score(int t,int a,int b,bool t2,bool decode,int mode){
        if(!mode)return t;
        bool pred=t2?a<b:a<=b;
        if(mode&2)pred=true;
        if(!decode){
            if(t==128)return 254;
            bool win=t>128;
            int k=win?255-t:t;
            if(k<1||k>126)abort();
            int base=win?a:b;
            return (pred==win?0:127)+(k-base+127)%127;
        }
        if(t==254)return 128;
        if(t>254)abort();
        bool win=t<127?pred:!pred;
        int k=(t%127+(win?a:b)-1)%127+1;
        return win?255-k:k;
    }
    // The row width is at most 31. Calculate the same residues for
    // all columns of a pawn row at once, with an optional distance sort.
    void fast(const Board&q,Byte* ptr,int count,bool decode,int mode){
        int n=rows*cols;
        alignas(32) Byte tmp[1024], raw[32]={},index[32]={},inverse[32]={};
        bool sorted=!(mode&16);
        int rx[64],who[64];
        for(int j=0;j<cols;j++){
            int old=popcount(q.y&(b(y[j])-1));
            int dest=sorted?j:old;
            raw[old]=dy[y[j]];
            index[dest]=old;
            inverse[old]=dest;
        }
        for(int i=0;i<rows;i++){
            int old=popcount(q.x&(b(x[i])-1));
            int dest=sorted?i:old;
            rx[dest]=old*cols;
            who[dest]=x[i];
        }
        auto load=[](const Byte* at){return _mm256_load_si256((const __m256i*)at);};
        auto bc=[](int t){return _mm256_set1_epi8(t);};
        __m256i by=load(raw);
        auto shift=load(index),undo=load(inverse);
        unsigned valid=(1u<<cols)-1;
        for(int slot=0;slot<count*2;slot++){
            for(int i=0;i<rows;i++){
                int old=rx[i],at=i*cols,u=who[i];
                auto ax=bc(dx[u]);
                unsigned equal=(q.y&b(u))?(1u<<popcount(q.y&(b(u)-1))):0;
                unsigned pred=(slot&1)?_mm256_cmpgt_epu8_mask(by,ax):_mm256_cmpge_epu8_mask(by,ax);
                if(mode&2)pred=~0u;
                auto v=_mm256_maskz_loadu_epi8(valid,ptr+(decode?at:old));
                __m256i result;
                if(decode){
                    if(sorted)v=_mm256_permutexvar_epi8(undo,v);
                    auto upset=_mm256_cmpge_epu8_mask(v,bc(127));
                    unsigned win=pred^upset;
                    auto residue=_mm256_mask_sub_epi8(v,upset,v,bc(127));
                    auto turn=_mm256_add_epi8(_mm256_mask_blend_epi8(win,by,ax),residue);
                    turn=_mm256_mask_sub_epi8(turn,_mm256_movepi8_mask(turn),turn,bc(127));
                    result=_mm256_mask_blend_epi8(win,turn,turn^bc(255));
                    result=_mm256_mask_mov_epi8(result,equal|_mm256_cmpeq_epi8_mask(v,bc(254)),bc(128));
                }else{
                    auto win=_mm256_cmpgt_epu8_mask(v,bc(128));
                    auto turn=_mm256_mask_blend_epi8(win,v,v^bc(255));
                    auto r=_mm256_sub_epi8(turn,_mm256_mask_blend_epi8(win,by,ax));
                    r=_mm256_mask_add_epi8(r,_mm256_movepi8_mask(r),r,bc(127));
                    r=_mm256_mask_add_epi8(r,win^pred,r,bc(127));
                    r=_mm256_mask_mov_epi8(r,_mm256_cmpeq_epi8_mask(v,bc(128)),bc(254));
                    result=_mm256_mask_mov_epi8(r,equal,bc(0));
                    if(sorted)result=_mm256_permutexvar_epi8(shift,result);
                }
                _mm256_mask_storeu_epi8(tmp+(decode?old:at),valid,result);
            }
            memcpy(ptr,tmp,n);ptr+=n;
        }
    }
    void recode(const Board&q,Byte* ptr,int count,bool decode,int mode){
        if(!q.x||!q.y)return;
        prepare(q);
        if(mode&8)return fast(q,ptr,count,decode,mode);
        int n=rows*cols;
        Byte tmp[1024];
        int rx[64],ry[64];
        for(int i=0;i<rows;i++)rx[i]=popcount(q.x&(b(x[i])-1))*cols;
        for(int j=0;j<cols;j++)ry[j]=popcount(q.y&(b(y[j])-1));
        for(int slot=0;slot<count*2;slot++){
            int z=0;
            for(int i=0;i<rows;i++){
                for(int k=0;k<cols;k++){
                    int j=(mode&4)&&(i&1)?cols-1-k:k;
                    int at=rx[i]+ry[j];
                    if(decode){
                        tmp[at]=x[i]==y[j]?128:score(ptr[z],dx[x[i]],dy[y[j]],slot&1,true,mode);
                    }else{
                        if(x[i]==y[j]&&ptr[at]!=128)abort();
                        tmp[z]=x[i]==y[j]?0:score(ptr[at],dx[x[i]],dy[y[j]],slot&1,false,mode);
                    }
                    ++z;
                }
            }
            memcpy(ptr,tmp,n);ptr+=n;
        }
    }
};
static void recode(const Layer&a,int l,bool restore,int mode){
    if(mode<0)return;
    #pragma omp parallel for schedule(static) if(a.meta.size()>4096)
    for(size_t j=0;j<a.meta.size();j++){
        auto&q=a.meta[j];
        RaceOrder r;
        r.recode(q,a.values.get()+q.off,numStocks(l),restore,mode);
    }
}
