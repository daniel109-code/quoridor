#pragma once
#ifdef __linux__
#include <sys/mman.h>
#endif
#include <charconv>
#include <stdexcept>
#include <cstdlib>
#include <memory>
#include <array>
#include <algorithm>
#include <cstdint>
#include <utility>
#include <cstring>

// Single allocating thread, work buffers shared by the worker threads.
// Keep the free-list separate from data still owned by solver layers.
namespace workbuf {
struct Region {
    uint8_t *data{};
    size_t size{};
    uint64_t stamp{};
};
struct FreeList {
    static constexpr size_t quantum=2ul<<20;
    std::array<Region,128> free{};
    size_t kept{},limit{};
    uint64_t stamp{};
    bool large{};
    size_t claimed{},reused{};
    FreeList(){
        if(const auto *v=getenv("Q_REUSE_MIB")){
            const auto end=v+strlen(v);
            auto result=std::from_chars(v,end,limit);
            if(result.ec!=std::errc{}||result.ptr!=end||limit>SIZE_MAX>>20)
                throw std::invalid_argument("Q_REUSE_MIB must be a nonnegative MiB count");
            limit<<=20;
        }
        if(const auto *v=getenv("Q_HUGE"))large=std::strcmp(v,"1")==0;
    }
    ~FreeList(){
        for(auto r:free)std::free(r.data);
        if(getenv("Q_REUSE_STATS"))fprintf(stderr,"buffers claimed %.3f GB reused %.3f GB\n",claimed*1e-9,reused*1e-9);
    }
    Region get(size_t n){
        claimed+=n;
        if((!limit&&!large)||n<131072)return {new uint8_t[n],0};
        size_t align=n>=quantum?quantum:131072;
        size_t size=(n+align-1)&~(align-1);
        Region *best=nullptr;
        if(kept>=size)for(auto &r:free)
            if(r.size>=size&&r.size<=size+size/2&&(!best||r.size<best->size))best=&r;
        if(best){
            kept-=best->size;
            reused+=n;
            return std::exchange(*best,{});
        }
        auto p=static_cast<uint8_t*>(std::aligned_alloc(align,size));
        if(!p)throw std::bad_alloc();
#ifdef MADV_HUGEPAGE
        if(align==quantum&&large)madvise(p,size,MADV_HUGEPAGE);
#endif
        return {p,size};
    }
    void discard(Region &r){
        std::free(r.data);kept-=r.size;r={};
    }
    void release(uint8_t* data,size_t size){
        if(!size){delete[] data;return;}
        if(size>limit){std::free(data);return;}
        Region *first;
        do{
            first=&*std::min_element(free.begin(),free.end(),[](auto&a,auto&b){return a.stamp<b.stamp;});
            if(kept+size<=limit)break;
            if(!first->size){
                first=nullptr;
                for(auto& r:free)if(r.size&&(!first||r.stamp<first->stamp))first=&r;
            }
            discard(*first);
        }while(true);
        if(first->size)discard(*first);
        *first={data,size,++stamp};
        kept+=size;
    }
};
inline thread_local FreeList pages;
struct ReturnToPool {
    size_t size{};
    void operator()(uint8_t* p)const noexcept {pages.release(p,size);}
};
using Buffer=std::unique_ptr<uint8_t[],ReturnToPool>;
inline Buffer get(size_t n){
    auto r=pages.get(n);
    return Buffer(r.data,ReturnToPool{r.size});
}
}
