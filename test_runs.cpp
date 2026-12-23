#include "runs.hpp"
#include <cassert>
#include <cstdio>
#include <random>
#include <vector>
#include <algorithm>
using namespace std;
using B=uint8_t;
static vector<B> reference(const B* p,size_t n){
    vector<B> r(4+n/64*8);
    memcpy(r.data(),"RLE1",4);
    for(size_t i=0;i<n/64*64;i++){
        if(!i||p[i-1]!=p[i]){
            r[4+i/8]|=1<<(i%8);
            r.push_back(p[i]);
        }
    }
    r.insert(r.end(),p+n/64*64,p+n);
    if(r.size()==n)r.push_back(0);
    return r;
}
int main(){
    mt19937 gen(827);
    size_t count=0,total=0,padded=0,bad=0;
    for(size_t n=0;n<4096||n<=4*1024*1024;n=n<4096?n+1:2*n){
        for(int mode=0;mode<9;mode++){
            vector<B> src(n+1),staged(runs::space(n)+2,0xa7),result(n+2,0x4c);
            for(size_t i=0;i<n;i++){
                B prev=i?src[i-1]:0;
                switch(mode){
                case 0:src[i]=0;break;
                case 1:src[i]=0xa6;break;
                case 2:src[i]=i%256;break;
                case 3:src[i]=gen();break;
                case 4:src[i]=gen()%3;break;
                case 5:src[i]=gen()%9?prev:gen();break;
                case 6:src[i]=i%64<2?prev:gen();break;
                case 7:src[i]=(i+8*(n/64)+4<n-n%64)?1+i%254:prev;break;
                default:src[i]=i%511?prev:gen();
                }
            }
            auto q=staged.data()+1,r=result.data()+1;
            auto size=runs::encode(src.data(),n,q);
            assert(size<=runs::bound(n)&&size!=n&&staged.front()==0xa7&&staged.back()==0xa7);
            auto compare=reference(src.data(),n);
            assert(compare.size()==size&&equal(compare.begin(),compare.end(),q));
            assert(runs::decode(q,size,r,n));
            assert(result.front()==0x4c&&result.back()==0x4c);
            assert(equal(src.begin(),src.begin()+n,r));
            assert(!runs::decode(q,size-1,r,n));
            assert(!runs::decode(q,size+1,r,n));
            assert(!runs::decode(q,n,r,n));
            assert(!runs::decode(q,runs::bound(n)+1,r,n));
            q[0]^=1;assert(!runs::decode(q,size,r,n));q[0]^=1;bad+=5;
            if(n>=64){
                q[4]^=1;assert(!runs::decode(q,size,r,n));q[4]^=1;bad++;
                if(mode==7){
                    assert(size==n+1);
                    q[n]=1;assert(!runs::decode(q,size,r,n));bad++;padded++;
                }
            }
            total+=n;count++;
        }
    }
    printf("PASS %zu cases and %zu bytes vs scalar encoder, %zu padded, %zu malformed frames rejected\n",count,total,padded,bad);
}
