// Host C++ runtime intentionally compiled normally (no game allocation flags).
#include <nebula_game_api.h>
#include "../ports/xbox360/arena_memory_x360.hpp"
#include <cassert>
#include <cstdio>
#include <new>
#include <vector>
#ifdef __XSDK__
#include <xsdk/log.h>
#endif
extern "C" bool galaxy_game_owns(void*);
extern "C" void galaxy_game_start(const NebulaHostServices*);
extern "C" void galaxy_game_stop();
extern "C" void* galaxy_game_allocate();
extern "C" bool galaxy_game_release(void*);
namespace {
using namespace galaxy360::arena;
void* reserve_cb(void*,std::uint64_t n){return reserve(n);}
int commit_cb(void*,void* p,std::uint64_t n){return commit(p,n)?1:0;}
void release_cb(void*,void* p,std::uint64_t n){assert(release(p,n));}
}
int main(){
#ifdef GALAXY_UNISOLATED_DEMO
    // Call through volatile function pointer: do not dereference null.
    assert(!galaxy_game_owns(nullptr)); // enforce pulling the game archive member
    void* (*volatile allocation)(std::size_t)=::operator new;
    void* p=allocation(32);assert(p==nullptr);
    std::puts("GALAXY_UNISOLATED_COLLISION OBSERVED: host new resolves to game arena before initialization");
#else
    auto* host_before=new int(123);assert(host_before&&*host_before==123&&!galaxy_game_owns(host_before));
    NebulaHostServices services{};services.memory_reserve=reserve_cb;services.memory_commit=commit_cb;services.memory_release=release_cb;
    galaxy_game_start(&services);
    std::vector<int> host_during(128,42);assert(!galaxy_game_owns(host_during.data()));
    auto* host_pointer=new int(77);assert(!galaxy_game_owns(host_pointer));
    void* game=galaxy_game_allocate();assert(galaxy_game_owns(game));
    // Explicit ownership policy: rejected cross-domain free; never invoke a
    // wrong allocator even as a negative test (that would corrupt the heap).
    assert(!galaxy_game_release(host_pointer));assert(*host_pointer==77);delete host_pointer;
    const auto release_host=[](void* p){if(galaxy_game_owns(p))return false;::operator delete(p);return true;};
    assert(!release_host(game));assert(galaxy_game_release(game));
    galaxy_game_stop();assert(stats().regions==0&&stats().reserved==0&&stats().committed==0);
    assert(*host_before==123&&host_during[0]==42);delete host_before;
#ifdef __XSDK__
    xsdk_log_write("GALAXY_GAME_ALLOC_PPC PASS: separate native CRT before/during/after pinned game arena, correct owner release, cross-free rejected");
#else
    std::puts("GALAXY_GAME_ALLOC_HOST PASS: separate host CRT before/during/after pinned game arena, correct owner release, cross-free rejected");
#endif
#endif
}
