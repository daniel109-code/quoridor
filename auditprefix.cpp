// Enumerate the first two plies from the bit-board rules. test_split.py
// compares them with the branch driver's separate coordinate graph.
#include "board.hpp"
#include <vector>
using namespace game;
struct Action { int id; Geo g; int x; };
static vector<Action> all(const Geo& g,int x,int y,bool pawnOne,int stock){
    vector<Action> out;
    for(Cells moves=g.moves(x,y);moves;moves&=moves-1){
        int z=first(moves);
        out.push_back({128+z,g,z});
    }
    if(stock)for(Walls w=g.free;w;){
        int i=w.take();
        auto h=g.add(i);
        if(h.dist(x,!pawnOne)!=255&&h.dist(y,pawnOne)!=255)out.push_back({i,h,x});
    }
    return out;
}
static string describe(int action){
    auto code=action>=128?128+(H-1-(action-128)/W)*W+(action-128)%W:wallV[action];
    return label(action,false)+","+to_string(action)+","+to_string(code);
}
int main(int argc,char**argv){
    if(argc!=4)return 2;
    initialize(atoi(argv[1]),atoi(argv[2]));
    int k=atoi(argv[3]);
    if(W<3||H<4||W>9||H>9||k<0||k>10)return 2;
    int x=W/2,y=N-W+W/2;
    for(auto& a:all(Geo{},x,y,true,k)){
        auto head=describe(a.id);
        for(auto& r:all(a.g,y,a.x,false,k))printf("%s %s\n",head.c_str(),describe(r.id).c_str());
    }
}
