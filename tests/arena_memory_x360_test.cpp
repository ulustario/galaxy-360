#include "../ports/xbox360/arena_memory_x360.hpp"
#include <cassert>
#include <cstdio>
#include <cstdint>
using namespace galaxy360::arena;
#ifdef GALAXY_ARENA_NT_TEST
extern "C" void GalaxyArenaNtFailCommit();
extern "C" void GalaxyArenaNtVerify();
#endif
int main(){
    const auto base=stats();assert(!reserve(1ull<<32)&&!reserve(0)&&!reserve(3));
    auto* a=static_cast<std::uint8_t*>(reserve(span_bytes));auto* b=static_cast<std::uint8_t*>(reserve(span_bytes));
    assert(a&&b&&a!=b&&stats().reserved==base.reserved+2*span_bytes&&stats().committed==base.committed);
    assert(!commit(a+1,page_bytes)&&!commit(a+span_bytes,page_bytes)&&!release(a,span_bytes-1));
    assert(commit(a,2*page_bytes));for(unsigned i=0;i<2*page_bytes;i++)assert(!a[i]);
    a[0]=0x9a;a[page_bytes]=0xbb;
    assert(commit(a+page_bytes,2*page_bytes)&&a[page_bytes]==0xbb&&a[2*page_bytes]==0);
    assert(stats().committed==base.committed+3*page_bytes);
    assert(decommit(a+page_bytes,2*page_bytes)&&stats().committed==base.committed+page_bytes);
    assert(commit(a+page_bytes,page_bytes)&&a[page_bytes]==0&&a[0]==0x9a);
    assert(!commit(b,committed_limit));
#ifdef GALAXY_ARENA_NT_TEST
    GalaxyArenaNtFailCommit();assert(!commit(b,page_bytes));assert(!commit(a+2*page_bytes,page_bytes));
#endif
    assert(release(b,span_bytes));assert(release(a,span_bytes));assert(!release(a,span_bytes));
    assert(stats().reserved==base.reserved&&stats().committed==base.committed&&stats().regions==base.regions);
#ifdef GALAXY_ARENA_NT_TEST
    GalaxyArenaNtVerify();
#endif
    std::puts("GALAXY_ARENA_VM PASS: bounded reservation, commit/decommit zero, overlap, cap, exact release");
}
