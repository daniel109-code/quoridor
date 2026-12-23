// Concatenate independent QP4-7 proofs, pin selected records and add
// parents. This is a formatter only. Pass its output through verify.
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <map>
#include <sstream>
#include <string>
#include <vector>
#include <algorithm>
using namespace std;
using B=uint8_t;
using I=uint32_t;
using U=uint64_t;
struct Builder {
    static constexpr I held=1u<<31;
    ifstream plan;
    int width=0,height=0,stock=0,player=0;
    I high=0;
    U total=0;
    vector<I> freeList;
    map<string,I> pins;
    explicit Builder(const char* manifest):plan(manifest){}
    void need(bool ok)const{
        if(!ok){fprintf(stderr,"Bad assembly script or stream after %llu records\n",(unsigned long long)total);exit(1);}
    }
    template<class T> T get(){T a{};need(bool(plan>>a));return a;}
    int ranged(int low,int high){int i=get<int>();need(low<=i&&i<=high);return i;}
    void pin(const string& key,I slot){need(slot>0&&slot<=high&&pins.emplace(key,slot).second);}
    I lookup(){auto it=pins.find(get<string>());need(it!=pins.end());return it->second;}
    I allocate(){
        if(!freeList.empty()){
            I i=freeList.back();freeList.pop_back();return i;
        }
        need(high<(1u<<26));return ++high;
    }
    void put(U bits,int bytes=4){
        for(int i=0;i<bytes;++i){putchar_unlocked(bits&255);bits>>=8;}
    }
    U readn(int n=4){
        U u=0;
        for(int j=0;j<n;++j){int k=getchar_unlocked();need(k!=EOF);u|=U(k)<<(8*j);}
        return u;
    }
    int mirror(int index,int stride)const{return index+stride-1-2*(index%stride);}
    int point(int x){need(x>=0&&x<width*height);return mirror(x,width);}
    int action(int m){
        if(m==255)return 255;
        if(m>=128)return 128+point(m-128);
        if(m>=0){
            need((m&63)<(width-1)*(height-1));
            return (m&64)+mirror(m&63,width-1);
        }
        if(m==-1||m==-2||m==-100||m==-101)return m;
        if(m<=-128){need(m>=-255);return -128-action(-128-m);}
        return -3-point(-3-m);
    }
    void flipBits(B* data,int bytes,int stride,int bits){
        B dst[11]{};
        for(int i=0;i<bytes*8;++i)if(data[i/8]&(1u<<(i%8))){
            need(i<bits);int j=mirror(i,stride);dst[j/8]|=B(1u<<(j%8));
        }
        memcpy(data,dst,bytes);
    }
    void reflect(B* spec){
        spec[0]=point(spec[0]);spec[1]=point(spec[1]);
        int act=action(int16_t(spec[6]|int(spec[7])<<8));
        spec[6]=B(act);spec[7]=B(unsigned(act)>>8);
        for(int i=0;i<4;i++)flipBits(spec+8+8*i,8,width-1,(width-1)*(height-1));
        flipBits(spec+40,11,width,width*height);
    }
    void input(bool reflected){
        int n=ranged(1,1<<25);
        vector<pair<U,string>> pick;
        for(int j=0;j<n;++j){
            U ordinal=get<U>();string key=get<string>();pick.emplace_back(ordinal,key);
        }
        sort(pick.begin(),pick.end());
        char hdr[4096];
        need(fgets(hdr,sizeof hdr,stdin)&&strchr(hdr,'\n'));
        int v,w,h,k,p,d;
        need(sscanf(hdr,"QP%d %d %d %d %d %d",&v,&w,&h,&k,&p,&d)==6);
        need(v>=4&&v<=7&&w==width&&h==height&&k==stock&&p==player);
        vector<I> table(1);
        size_t cursor=0;
        while(cursor<pick.size()&&!pick[cursor].first)++cursor;
        U count=0;
        for(;;){
            I old=I(readn());if(!old)break;
            need(old<=table.size()&&old<=1u<<26);
            if(old==table.size())table.push_back(0);
            if(!table[old]||(table[old]&held))table[old]=allocate();
            I out=table[old];
            ++count;++total;
            B fixed[52]{};
            int size=v>=6?51:40;
            need(fread(fixed,1,size,stdin)==size_t(size));
            if(reflected)reflect(fixed);
            put(out);need(fwrite(fixed,1,51,stdout)==51);
            int refs=int(readn(1));put(refs,1);
            for(int j=0;j<refs;++j){
                int act=int(readn(1));I from=I(readn());
                need(from&&from<table.size()&&from!=old&&table[from]);
                put(reflected?action(act):act,1);put(table[from]&~held);
            }
            B route[81];int len=int(readn(1));
            need(len<=81&&fread(route,1,len,stdin)==size_t(len));
            if(reflected)for(int j=0;j<len;++j)route[j]=point(route[j]);
            put(len,1);need(fwrite(route,1,len,stdout)==size_t(len));
            while(cursor<pick.size()&&pick[cursor].first==count){
                pin(pick[cursor++].second,out);table[old]|=held;
            }
        }
        I root=I(readn());
        need(cursor==pick.size()&&root<table.size()&&readn(8)==count);
        for(auto& entry:pick){
            if(entry.first)break;
            need(root&&table[root]);pin(entry.second,table[root]&~held);table[root]|=held;
        }
        for(I slot:table)if(slot&&!(slot&held))freeList.push_back(slot);
    }
    void node(){
        string key=get<string>();
        I slot=allocate();
        put(slot);
        for(int j=0;j<6;++j)put(ranged(j==3?-120:0,255),1);
        put(ranged(-255,208),2);
        for(int j=0;j<4;++j)put(get<U>(),8);
        put(0,8);put(0,3);
        int n=ranged(0,255);put(n,1);
        for(int j=0;j<n;++j){
            int act=ranged(0,255);I from=lookup();
            need(from!=slot);put(act,1);put(from);
        }
        put(0,1);pin(key,slot);++total;
    }
    void run(){
        string header;
        need(bool(getline(plan,header))&&header.size()<4095);
        int v,depth;
        need(sscanf(header.c_str(),"QP%d %d %d %d %d %d",&v,&width,&height,&stock,&player,&depth)==6);
        need((v==6||v==7)&&width>=2&&width<=9&&height>=3&&height<=9&&stock>=0&&stock<=15);
        need(printf("%s\n",header.c_str())>0);
        for(;;){
            string op=get<string>();
            if(op=="load"||op=="mirror")input(op=="mirror");
            else if(op=="node")node();
            else if(op=="root"){
                I last=lookup();string more;
                need(!(plan>>more)&&plan.eof()&&getchar()==EOF&&!ferror(stdin));
                put(0);put(last);put(total,8);need(!ferror(stdout)&&!fclose(stdout));
                fprintf(stderr,"Assembled %llu records in %u slots, %zu pins\n",(unsigned long long)total,high,pins.size());return;
            }else need(false);
        }
    }
};
int main(int argc,char** argv){
    if(argc!=2){fprintf(stderr,"usage: assemble plan < concatenated.qb > output.qb\n");return 2;}
    Builder b(argv[1]);b.run();
}
