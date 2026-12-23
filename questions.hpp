#pragma once
#include <map>
#include <tuple>
// A QL1 query describes a legal position by an actual history. The data
// below only schedules searches. It never gives rise to a proof premise.
// In particular an independent --lookup pass has the last word on coverage.
struct Questions {
    struct Row {
        Walls walls;
        int x,y,a,b,d,us,last;
        int answer=0;
    };
    struct Bucket {
        vector<int> left;
        int minWall=100,bound=-121;
        Walls possible;
    } bucket[2][81];
    vector<Row> inputs;
    bool sign;
    int visited=0,probes=0,discharged=0;
    bool read(const string& path,int k,bool second,int depth){
        FILE* f=fopen(path.c_str(),"r");
        if(!f)return false;
        struct Close{FILE* file;~Close(){fclose(file);}} closer{f};
        int w,h,stock,target,which,total;
        if(fscanf(f,"QL1 %d %d %d %d %d %d",&w,&h,&stock,&target,&which,&total)!=6||
           W!=w||H!=h||stock!=k||target!=1+second||which!=(tape::positive?1:-1)||
           total<1||total>1000000)return false;
        sign=which>0;
        for(int i=0;i<total;++i){
            int d,n;
            if(fscanf(f,"%d%d",&d,&n)!=2||d<=0||d>depth||n<0||n>240)return false;
            Geo board;
            int x=W/2,y=N-W+W/2,a=k,b=k;
            bool us=!second;
            int last=-1;
            for(int j=0;j<n;++j){
                int m;
                if(fscanf(f,"%d",&m)!=1||m<0||m>=128+N)return false;
                if(m>=128){
                    if(!(board.moves(us?x:y,us?y:x)&sq(m-128)))return false;
                    (us?x:y)=m-128;
                }else{
                    if(!board.free.has(m)||--(us?a:b)<0)return false;
                    board=board.add(m);
                    if(us!=sign)last=m;
                }
                if(board.dist(x,0)==255||board.dist(y,1)==255||(sq(x)&G[0])||(sq(y)&G[1]))return false;
                us=!us;
            }
            inputs.push_back({board.placed,x,y,a,b,d,us,last});
            auto &q=bucket[us][sign?x:y];
            q.left.push_back(i);
            q.minWall=min(q.minWall,sign?b:a);
            q.bound=max(q.bound,which*d);
            q.possible|=board.placed;
        }
        char extra;
        return fscanf(f," %c",&extra)==EOF&&!ferror(f);
    }
    bool observe(const Record& v){
        if((v.t>0)!=sign)return false;
        auto& q=bucket[v.turn][sign?v.x:v.y];
        if(v.c<q.minWall||v.t>q.bound||(v.on-q.possible)||q.left.empty())return false;
        bool answered=false;
        Cells others=sq(sign?v.y:v.x);
#ifdef SPREAD
        others|=v.rivals;
#endif
        for(int i=int(q.left.size())-1;i>=0;--i){
            Row& r=inputs[q.left[i]];
            if(!r.answer){
                if(!(others&sq(sign?r.y:r.x))||v.t>(sign?r.d:-r.d)||
                   v.r>(sign?r.a:r.b)||v.c<(sign?r.b:r.a)||(v.on-r.walls)||(r.walls&v.off))continue;
                r.answer=v.t;answered=true;
            }
            q.left[i]=q.left.back();
            q.left.pop_back();
        }
        return answered;
    }
    template<class Solver>
    int solve(Solver& sol,bool scatter,int prime){
        U budget=sol.opt.limit;
        bool cycles=sol.opt.loop;
        if(scatter||prime)sol.questions=this;
        // Solving the intersection gives a strategy after the same stock
        // has been spent, with some placements still undisclosed. It can
        // be used only where its required and excluded walls both fit.
        auto attempt=[&](Row& t,Walls placed,int last){
            Geo board;
            while(placed)board=board.add(placed.take());
            if(budget)sol.opt.limit=sol.nodes+budget;
            Proof p;
            try{
                p=t.us?sol.template go<true>(board,t.x,t.y,t.a,t.b,t.d,0,last,-1,-1,nullptr,nullptr,last)
                      :sol.template go<false>(board,t.x,t.y,t.a,t.b,t.d,0,last,-1,-1,nullptr,nullptr,last);
            }catch(Stop&){sol.opt.loop=cycles;}
            return p;
        };
        if(prime){
            map<tuple<int,int,int,int,int,int>,vector<int>> groups;
            for(int i=0;i<int(inputs.size());++i){
                Row& t=inputs[i];
                groups[{t.x,t.y,t.a,t.b,t.d,t.us}].push_back(i);
            }
            auto prepare=[&](auto&& self,const vector<int>& group,Walls previous,bool initial)->void {
                if(group.size()<size_t(prime))return;
                Walls common=full;
                int first=-1,count=0;
                for(int i:group)if(!inputs[i].answer){
                    first=i;
                    common=common&inputs[i].walls;
                    ++count;
                }
                if(count<prime)return;
                Walls test=full;
                if(initial||common!=previous){
                    ++probes;
                    auto p=attempt(inputs[first],common,-1);
                    if(p.t&&p.yes()==sign&&p.link)test=p.off;
                }
                int freq[128]{},best=0,pivot=-1;
                count=0;
                for(int i:group)if(!inputs[i].answer){
                    ++count;
                    auto cand=(inputs[i].walls-common)&test;
                    while(cand){
                        int j=cand.take();
                        if(++freq[j]>best){best=freq[j];pivot=j;}
                    }
                }
                if(best<prime||count==best)return;
                vector<int> yes,no;
                for(int i:group)if(!inputs[i].answer)(inputs[i].walls.has(pivot)?yes:no).push_back(i);
                self(self,yes,common,false);
                self(self,no,common,false);
            };
            for(auto& it:groups)prepare(prepare,it.second,{},true);
            fprintf(stderr,"GROUPS %zu preliminary searches %d nodes=%lu records=%lu\n",groups.size(),probes,sol.nodes,tape::count);
        }
        for(int i=0;i<int(inputs.size());++i){
            auto& t=inputs[i];
            U start=sol.nodes;
            int status=t.answer;
            if(t.answer)++discharged;
            else{
                ++visited;
                auto p=attempt(t,t.walls,t.last);
                if(p.t&&p.yes()==sign&&p.link){
                    if(!t.answer)tape::commit(p.link.id);
                    t.answer=p.t;
                }
                status=p.t;
            }
            fprintf(stderr,"QUESTION %d %s t=%d cost=%lu nodes=%lu records=%lu\n",
                  i,t.answer?"solved":"open",status,sol.nodes-start,sol.nodes,tape::count);
            if(sol.book)fflush(sol.book);
            fflush(tape::output);
        }
        sol.questions=nullptr;
        int answered=0;
        for(auto& t:inputs)answered+=bool(t.answer);
        fprintf(stderr,"POSITIONS %d/%zu solved in %lu nodes, %d searched, %d reused\n",answered,inputs.size(),sol.nodes,visited,discharged);
        // No root is asserted by an independent list of subgames.
        tape::Buffer trailer;
        trailer.put(0,4);trailer.put(0,4);trailer.put(tape::count,8);trailer.write();
        if(fclose(tape::output))abort();
        return 3;
    }
};
