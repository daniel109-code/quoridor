#pragma once
struct Record;
using Link=std::shared_ptr<Record>;
using Edges=std::vector<std::pair<int,Link>>;
struct Record{
    int x,y,turn,t,r,c;
    Walls on,off;
    int move;
    Edges next;
    std::vector<int> route;
    unsigned id=0;
    void dump(FILE*f,unsigned& counter){
        if(id)return;
        for(auto& q:next)q.second->dump(f,counter);
        id=++counter;
        fprintf(f,"%d %d %d %d %d %d %lx %lx %lx %lx %d %zu",x,y,turn,t,r,c,on.h,on.v,off.h,off.v,move,next.size());
        for(auto& [m,s]:next)fprintf(f," %d %u",m,s->id);
        fprintf(f," %zu",route.size());
        for(int p:route)fprintf(f," %d",p);
        fputc('\n',f);
    }
};
static std::string proofFile;
static void publish(Link record,bool target2,int k,int d){
    FILE*f=fopen(proofFile.c_str(),"w");if(!f)abort();
    fprintf(f,"QP3 %d %d %d %d %d\n",W,H,k,1+target2,d);
    unsigned count=0;record->dump(f,count);
    fprintf(f,"end %u\n",count);
    if(ferror(f)||fclose(f))abort();
    fprintf(stderr,"certificate %s claims %u\n",proofFile.c_str(),count);
}
static Link saveRecord(Record record){return make_shared<Record>(move(record));}
