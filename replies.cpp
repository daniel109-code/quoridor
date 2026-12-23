// Bounded search in games with restrictions on wall timing.
// The binary format has its own marker so an unrestricted result can
// never be inferred by treating a saved reply as an ordinary stock.
#define REPLY_GAME
#define SPREAD
#define TAPE
#define JOURNAL
#define AUDIT
#include "zone.cpp"

static int number(const char* x,int a,int b){
    char* end=nullptr;
    long v=strtol(x,&end,10);
    if(!*x||*end||v<a||v>b)throw runtime_error("invalid numeric argument");
    return int(v);
}

static int search(int argc,char** argv){
    if(argc<8){
        fprintf(stderr,"usage: replies saved|immediate W H P1-walls extra target turns [options]\n"
                       "       replies lead W H walls-each lead-limit target turns [options]\n"
                       "       options include --positive, --bits n, --slots n, --limit n\n");
        return 2;
    }
    const string rule=argv[1];
    bool lead=rule=="lead";
    if(!lead&&rule!="saved"&&rule!="immediate")return 2;
    inventory::mode=lead?0:(rule=="saved"?1:2);
    int w=number(argv[2],2,27),h=number(argv[3],3,40);
    if(w*h>81||(w-1)*(h-1)>64)return 2;
    initialize(w,h);
    int m=number(argv[4],0,10),extra=number(argv[5],0,lead?m:10-m);
    int target=number(argv[6],1,2),d=number(argv[7],1,120);
    bool second=target==2;
    inventory::second=second;
    int a=m,b=inventory::mode*extra;
    int k=inventory::mode==2?max(m,b+1):m+extra;
    if(lead){inventory::maxLead=extra;k=b=m;}
    if(second)swap(a,b);
    Option q;
    q.trimSteps=q.trimRoutes=q.order=q.local=q.trim=q.sibling=q.exclude=q.forward=true;
    q.escape=25000;q.bounce=3;q.rebut=15;q.colors=7;q.bits=18;q.slots=32;
    q.bulk=1;q.refuge=15;q.shift=inventory::mode==1||lead;
    if(lead)q.fuse=3;
    q.price=1000;
    for(int i=8;i<argc;i++){
        string tag=argv[i];
        if(tag=="--positive"){tape::positive=true;q.loop=true;continue;}
        if(tag=="--stats"){q.log=true;continue;}
        if(++i==argc)return 2;
        if(tag=="--bits")q.bits=number(argv[i],1,28);
        else if(tag=="--slots")q.slots=number(argv[i],0,16384);
        else if(tag=="--limit")q.limit=number(argv[i],1,2147483647);
        else if(tag=="--hints")q.hints=argv[i];
        else if(tag=="--write-hints")q.book=argv[i];
        else if(tag=="--hint-cost")q.price=number(argv[i],1,2147483647);
        else return 2;
    }
    tape::output=stdout;
    if(lead)tape::check(fprintf(stdout,"QP11 %d %d %d %d %d %d\n",W,H,k,target,d,extra)>0);
    else tape::check(fprintf(stdout,"QP10 %d %d %d %d %d %d %d %d\n",W,H,k,target,d,inventory::mode,m,extra)>0);
    Cache c(q,k);
    auto t=clock();
    int x=W/2,y=N-W+W/2;
    Proof p;
    try{
        p=second?c.go<false>(Geo{},x,y,a,b,d):c.go<true>(Geo{},x,y,a,b,d);
    }catch(Stop&){}
    fprintf(stderr,"%s %dx%d P1=%d extra=%d P%d turns=%d result=%d required=%d action=%s nodes=%lu cpu=%.3f\n",
            rule.c_str(),W,H,m,extra,target,d,p.t,p.spend,label(p.move,second).c_str(),
            c.nodes,double(clock()-t)/CLOCKS_PER_SEC);
    if(!p.t||p.yes()!=tape::positive)return 3;
    publish(p.link,second,k,d);
    return 0;
}
int main(int argc,char**argv){
    try{return search(argc,argv);}
    catch(const exception& e){fprintf(stderr,"replies: %s\n",e.what());return 2;}
}
