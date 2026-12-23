// Extract the subgraph reachable from a QP4 through QP13 root, or from
// selected records reported by a coverage monitor. No logical checks
// here. As with the original certificate, pass the output through verify.
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <array>
#include <algorithm>
#include <charconv>
#include <fstream>
#include <string>
using namespace std;
using U=uint64_t;
using I=uint32_t;
using B=uint8_t;
[[noreturn]] void error(){fprintf(stderr,"Bad tape, index or I/O error\n");exit(1);}
void check(bool a){if(!a)error();}
void put(U v,int n=4){for(int i=0;i<n;++i){putchar_unlocked(v&255);v>>=8;}}
I read4(B *p){return I(p[0])|(I(p[1])<<8)|(I(p[2])<<16)|(I(p[3])<<24);}
U readn(int n=4){U a=0;for(int i=0;i<n;++i){int b=getchar_unlocked();check(b>=0);a|=U(b)<<(8*i);}return a;}
// Backward-readable variable-length sequence of distances to preceding nodes.
struct Stack{
    static constexpr I chunk=1<<22;
    vector<vector<B>> pages;
    size_t top=chunk;
    void append(B b){
        if(top==chunk){pages.emplace_back(chunk);top=0;}
        pages.back()[top++]=b;
    }
    void push(I value){
        append(value&127);
        while((value>>=7))append((value&127)|128);
    }
    B last(){
        if(!top){pages.pop_back();top=chunk;}
        check(!pages.empty());return pages.back()[--top];
    }
    I pop(){
        I v=0;
        for(;;){B b=last();v=(v<<7)|(b&127);if(b<128)return v;}
    }
} links;
struct Index {
    U count=0;
    vector<U> base;
    void init(U n){count=n;base.resize(n/64+1);}
    void mark(U i){base[i>>6]|=U(1)<<(i&63);}
    bool live(U i){return (base[i>>6]>>(i&63))&1;}
    void write(const char* path){
        auto f=fopen(path,"wb");check(f);
        check(fwrite(&count,8,1,f)==1&&fwrite(base.data(),8,base.size(),f)==base.size()&&!fclose(f));
    }
    void read(const char* path){
        auto f=fopen(path,"rb");check(f);
        check(fread(&count,8,1,f)==1&&count<=UINT32_MAX);
        init(count);
        check(fread(base.data(),8,base.size(),f)==base.size()&&fgetc(f)==EOF&&!fclose(f));
    }
} indexTable;
void readSelection(const char *file,U count){
    ifstream input(file);
    check(input.is_open());
    bool any=false;
    for(string token;input>>token;){
        U number=0;
        const char* end=token.data()+token.size();
        auto [p,ec]=from_chars(token.data(),end,number);
        check(p==end&&ec==errc{}&&number>=1&&number<=count);
        indexTable.mark(number);any=true;
    }
    check(any&&input.eof()&&!input.bad());
}
int main(int argc,char**argv){
    bool selection=(argc==4&&!strcmp(argv[1],"mark-set"))||(argc==3&&!strcmp(argv[1],"copy-set"));
    if(!selection&&(argc!=3||(strcmp(argv[1],"mark")&&strcmp(argv[1],"copy")))){
        fprintf(stderr,"usage: reduce mark index < full.qb && reduce copy index < full.qb > live.qb\n"
             "   or: reduce mark-set index ids < input.qb && reduce copy-set index < input.qb > subset.qb\n");return 2;
    }
    bool copy=argv[1][0]=='c';
    char head[4096];
    check(fgets(head,sizeof head,stdin)&&!strncmp(head,"QP",2)&&((head[2]>='4'&&head[2]<='9'&&head[3]==' ')||!strncmp(head,"QP10 ",5)||!strncmp(head,"QP11 ",5)||!strncmp(head,"QP12 ",5)||!strncmp(head,"QP13 ",5))&&strchr(head,'\n'));
    const size_t width=head[2]=='6'||head[2]=='7'||head[2]=='9'||head[2]=='1'?52:41;
    if(copy){indexTable.read(argv[2]);check(fputs(head,stdout)>=0);}
    vector<I> table(1);
    U count=0,used=0;
    I lastSlot=0;
    for(;;){
        I slot=readn();
        if(!slot)break;
        check(slot<=table.size()&&slot<=(1<<26));
        if(slot==table.size())table.push_back(0);
        ++count;check(count<=UINT32_MAX);
        B fixed[52],refs[255*5],route[82];
        check(fread(fixed,1,width,stdin)==width);
        B num=fixed[width-1];
        check(fread(refs,5,num,stdin)==num);
        B size=readn(1);
        check(size<=81&&fread(route,1,size,stdin)==size);
        if(!copy){
            for(unsigned j=0;j<num;++j){
                I src=read4(refs+5*j+1);
                check(src<table.size()&&src!=slot&&table[src]);
                links.push(count-table[src]);
            }
            links.append(num);
            table[slot]=count;
        }else{
            check(count<=indexTable.count);
            if(!indexTable.live(count))continue;
            ++used;
            if(!table[slot])table[slot]=++lastSlot;
            put(table[slot]);
            check(fwrite(fixed,1,width,stdout)==width);
            for(unsigned j=0;j<num;++j){
                I src=read4(refs+5*j+1);
                check(src<table.size()&&src!=slot&&table[src]);
                putchar_unlocked(refs[5*j]);put(table[src]);
            }
            putchar_unlocked(size);check(fwrite(route,1,size,stdout)==size);
        }
    }
    I root=readn();
    check(readn(8)==count&&root<table.size()&&(table[root]||(selection&&(copy||root==0)))&&getchar()==EOF&&!ferror(stdin));
    if(copy){
        check(count==indexTable.count&&used>0&&(selection||table[root]));
        // A set of claims deliberately has no universal root. An ordinary
        // verification attempt must reject it even if the input was complete.
        put(0);put(selection?0:table[root]);put(used,8);
        check(!ferror(stdout)&&!fclose(stdout));
    }else{
        indexTable.init(count);
        if(selection)readSelection(argv[3],count);
        else indexTable.mark(table[root]);
        for(U i=count;i;--i){
            unsigned n=links.last();
            bool keep=indexTable.live(i);
            used+=keep;
            for(unsigned j=0;j<n;++j){
                I d=links.pop();check(d>0&&d<i);
                if(keep)indexTable.mark(i-d);
            }
        }
        indexTable.write(argv[2]);
    }
    fprintf(stderr,"%s: %llu of %llu records kept (%.2f%%)\n",argv[1],(unsigned long long)used,(unsigned long long)count,used*100.0/count);
}
