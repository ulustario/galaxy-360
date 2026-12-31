// Test delle funzioni reali NebulaArena con servizi memory veri del port;
// soltanto le notifiche esterne di cleanup renderer/assets sono sentinelle.
#include "Game/System/NebulaArena.hpp"
#include <nebula_game_api.h>
#include "../ports/xbox360/arena_memory_x360.hpp"
#include <cassert>
#include <cstdio>
#include <cstring>
#include <new>
namespace {
using namespace galaxy360::arena;
unsigned forgotten=0,unloaded=0,owned_destroyed=0;
NebulaHostServices services{};
void* reserve_cb(void*,std::uint64_t n){return n==game_span_bytes?reserve_game_span():reserve(n);}
int commit_cb(void*,void* p,std::uint64_t n){return commit(p,n)?1:0;}
void release_cb(void*,void* p,std::uint64_t n){assert(release(p,n));}
struct Owned: ArenaOwned{~Owned() override{++owned_destroyed;}};
}
extern "C" const NebulaHostServices* nebula_host(){return &services;}
namespace RenderTexture { void forget(uintptr_t start,uintptr_t end){assert(start<=end);++forgotten;} }
namespace GameAssets { void unloadArena(const NebulaArena* p){assert(p);++unloaded;} }
int main(){
    using namespace galaxy360::arena;
    services.memory_reserve=reserve_cb;services.memory_commit=commit_cb;services.memory_release=release_cb;
    const auto base=stats();
    auto* root=NebulaArena::create(nullptr);auto* permanent=NebulaArena::create(root);auto* game=NebulaArena::create(root);
    auto* files=NebulaArena::create(game);auto* scene=NebulaArena::create(game);
    auto* speaker=NebulaArena::create(permanent);auto* sound=NebulaArena::create(permanent);
    assert(root&&permanent&&game&&files&&scene&&speaker&&sound&&stats().regions==base.regions+7);
    assert(stats().reserved==base.reserved+7*game_span_bytes&&stats().committed==base.committed);
    assert(NebulaArena::current()==root&&NebulaArena::findFromRoot(scene->getStartAddr())==scene);
    auto* p=static_cast<u8*>(scene->alloc(222,128));assert(p&&!(reinterpret_cast<uintptr_t>(p)&127));
    for(unsigned i=0;i<222;i++) assert(!p[i]);
    std::memset(p,0x6a,222);scene->free(p);auto* q=static_cast<u8*>(scene->alloc(222,128));assert(q==p);
    for(unsigned i=0;i<222;i++)assert(!q[i]);
    assert(NebulaArena::findFromRoot(q)==scene);
    {NebulaArena::CurrentScope scope(permanent);assert(NebulaArena::current()==permanent);}
    assert(NebulaArena::current()==root);
    void* place=scene->alloc(sizeof(Owned),16);new(place) Owned();
    auto* b=static_cast<u8*>(files->alloc(2*1024*1024,16));assert(b[0]==0&&b[2*1024*1024-1]==0);b[0]=1;
    NebulaArena::destroy(scene);assert(owned_destroyed==1&&forgotten==1&&unloaded==1&&stats().regions==base.regions+6);
    NebulaArena::destroy(root);assert(!NebulaArena::root()&&!NebulaArena::current()&&forgotten==7&&unloaded==7);
    assert(stats().regions==base.regions&&stats().reserved==base.reserved&&stats().committed==base.committed);
    std::puts("GALAXY_NEBULA_ARENA PASS: pinned arena classes, seven arenas, alignment/reuse, ownership and recursive teardown");
}
