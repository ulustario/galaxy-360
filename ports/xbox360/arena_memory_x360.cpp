#include "arena_memory_x360.hpp"
#include <array>
#include <cstdio>
#include <cstring>
#include <limits>
#include <mutex>
#if defined(__XSDK__) || defined(GALAXY_ARENA_NT_TEST)
#include <xsdk/kernel.h>
#else
#include <sys/mman.h>
#endif

namespace galaxy360::arena {
namespace {
constexpr unsigned max_regions=16;
constexpr std::size_t page_count=span_bytes/page_bytes;
struct Region {
    std::uintptr_t base=0;std::uint32_t size=0,pages=0;bool poisoned=false;
    std::array<std::uint8_t,page_count/8> bits{};
    bool active(unsigned i)const{return (bits[i/8]&(1u<<(i%8)))!=0;}
    void mark(unsigned i,bool on){const auto mask=std::uint8_t(1u<<(i%8));if(on)bits[i/8]|=mask;else bits[i/8]&=std::uint8_t(~mask);}
};
std::mutex lock;
std::array<Region,max_regions> regions{};
Stats state{};
void failure(){++state.failures;}
bool aligned(std::uint64_t bytes){return bytes&&bytes%page_bytes==0&&bytes<=span_bytes&&bytes<=std::numeric_limits<std::uint32_t>::max();}
#if defined(__XSDK__) || defined(GALAXY_ARENA_NT_TEST)
void* raw_reserve(std::uint32_t size){
    void* base=nullptr;auto bytes=size;
    if(!NT_SUCCESS(NtAllocateVirtualMemory(&base,&bytes,MEM_RESERVE,PAGE_READWRITE,0)))return nullptr;
    if(!base||bytes!=size||reinterpret_cast<std::uintptr_t>(base)%page_bytes){if(base){std::uint32_t zero=0;NtFreeVirtualMemory(&base,&zero,MEM_RELEASE,0);}return nullptr;}
    return base;
}
bool raw_commit(void* address,std::uint32_t size){void* base=address;auto bytes=size;return NT_SUCCESS(NtAllocateVirtualMemory(&base,&bytes,MEM_COMMIT,PAGE_READWRITE,0))&&base==address&&bytes==size;}
bool raw_decommit(void* address,std::uint32_t size){void* base=address;auto bytes=size;return NT_SUCCESS(NtFreeVirtualMemory(&base,&bytes,MEM_DECOMMIT,0))&&base==address&&bytes==size;}
bool raw_release(void* address,std::uint32_t){void* base=address;std::uint32_t zero=0;return NT_SUCCESS(NtFreeVirtualMemory(&base,&zero,MEM_RELEASE,0));}
#else
void* raw_reserve(std::uint32_t bytes){void* p=mmap(nullptr,bytes,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);return p==MAP_FAILED?nullptr:p;}
bool raw_commit(void* p,std::uint32_t bytes){return mprotect(p,bytes,PROT_READ|PROT_WRITE)==0;}
bool raw_decommit(void* p,std::uint32_t bytes){return mprotect(p,bytes,PROT_NONE)==0&&madvise(p,bytes,MADV_DONTNEED)==0;}
bool raw_release(void* p,std::uint32_t bytes){return munmap(p,bytes)==0;}
#endif
Region* range(void* start,std::uint64_t bytes,unsigned& first,unsigned& count){
    const auto at=reinterpret_cast<std::uintptr_t>(start);
    if(!start||at%page_bytes||!aligned(bytes))return nullptr;
    for(auto& r:regions)if(r.base&&!r.poisoned&&at>=r.base&&at-r.base<=r.size&&bytes<=r.size-(at-r.base)){
        first=unsigned((at-r.base)/page_bytes);count=unsigned(bytes/page_bytes);return &r;
    }
    return nullptr;
}
}
void* reserve(std::uint64_t bytes){
    std::lock_guard<std::mutex> g(lock);
    if(!aligned(bytes)){failure();return nullptr;}
    for(auto& r:regions)if(!r.base){
        auto* p=raw_reserve(std::uint32_t(bytes));if(!p){failure();return nullptr;}
        const auto base=reinterpret_cast<std::uintptr_t>(p);
        if(base%page_bytes||bytes>std::numeric_limits<std::uintptr_t>::max()-base){raw_release(p,std::uint32_t(bytes));failure();return nullptr;}
        r={};r.base=base;r.size=std::uint32_t(bytes);state.reserved+=bytes;++state.regions;return p;
    }
    failure();return nullptr;
}
bool commit(void* start,std::uint64_t bytes){
    std::lock_guard<std::mutex> g(lock);unsigned first=0,count=0;auto* r=range(start,bytes,first,count);
    if(!r){failure();return false;}
    // Dopo un errore kernel l'accounting del run puo essere incerto:
    // nessun altro commit finche la regione non viene rilasciata.
    for(const auto& live:regions)if(live.base&&live.poisoned){failure();return false;}
    std::uint64_t missing=0;for(unsigned i=first;i<first+count;i++)if(!r->active(i))missing+=page_bytes;
    if(missing>committed_limit-state.committed){failure();return false;}
    // Commit solo le pagine nuove; non azzerare dati del chiamante gia vivi.
    unsigned at=first;while(at<first+count){if(r->active(at)){++at;continue;}const unsigned lo=at;do{++at;}while(at<first+count&&!r->active(at));
        auto* base=reinterpret_cast<void*>(r->base+std::uintptr_t(lo)*page_bytes);const auto amount=(at-lo)*page_bytes;
        if(!raw_commit(base,amount)){r->poisoned=true;failure();return false;}
        std::memset(base,0,amount);
        for(unsigned i=lo;i<at;i++)r->mark(i,true);
        r->pages+=at-lo;state.committed+=amount;if(state.committed>state.peak_committed)state.peak_committed=state.committed;
    }
    return true;
}
bool decommit(void* start,std::uint64_t bytes){
    std::lock_guard<std::mutex> g(lock);unsigned first=0,count=0;auto* r=range(start,bytes,first,count);
    if(!r){failure();return false;}
    unsigned at=first;while(at<first+count){if(!r->active(at)){++at;continue;}const unsigned lo=at;do{++at;}while(at<first+count&&r->active(at));
        auto* base=reinterpret_cast<void*>(r->base+std::uintptr_t(lo)*page_bytes);const auto amount=(at-lo)*page_bytes;
        if(!raw_decommit(base,amount)){r->poisoned=true;failure();return false;}
        for(unsigned i=lo;i<at;i++)r->mark(i,false);
        r->pages-=at-lo;state.committed-=amount;
    }
    return true;
}
bool release(void* start,std::uint64_t bytes){
    std::lock_guard<std::mutex> g(lock);const auto base=reinterpret_cast<std::uintptr_t>(start);
    if(base)for(auto& r:regions)if(r.base==base&&r.size==bytes){
        if(!raw_release(start,r.size)){failure();return false;}
        state.reserved-=r.size;state.committed-=std::uint64_t(r.pages)*page_bytes;--state.regions;r={};return true;
    }
    failure();return false;
}
Stats stats(){std::lock_guard<std::mutex> g(lock);return state;}
}
