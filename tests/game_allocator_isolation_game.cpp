// Separate game object in the archive; native NebulaArena supplies operator new/delete.
#include "Game/System/NebulaArena.hpp"
#include <nebula_game_api.h>
#include <cassert>
#include <cstdint>
#include <new>
namespace {const NebulaHostServices* services=nullptr;unsigned cleanups=0;}
extern "C" const NebulaHostServices* nebula_host(){return services;}
namespace GameAssets {void unloadArena(const NebulaArena* p){assert(p);++cleanups;}}
namespace RenderTexture {void forget(uintptr_t lo,uintptr_t hi){assert(lo<=hi);}}
extern "C" bool galaxy_game_owns(void* p){return NebulaArena::findFromRoot(p)!=nullptr;}
extern "C" void galaxy_game_start(const NebulaHostServices* host){services=host;NebulaArena::create(nullptr);}
extern "C" void galaxy_game_stop(){NebulaArena::destroy(NebulaArena::root());assert(cleanups==1);}
extern "C" void* galaxy_game_allocate(){
    auto* a=new std::uint32_t(0x12345678);assert(a&&galaxy_game_owns(a)&&*a==0x12345678);delete a;
    auto* b=new std::uint32_t[4];assert(b&&galaxy_game_owns(b));delete[] b;
    auto* c=new(128) std::uint32_t(7);assert(c&&galaxy_game_owns(c)&&!(reinterpret_cast<uintptr_t>(c)&127));delete c;
    auto* d=new(NebulaArena::root()) std::uint32_t(9);assert(d&&galaxy_game_owns(d));delete d;
    auto* p=::operator new(64);assert(p&&galaxy_game_owns(p));return p;
}
extern "C" bool galaxy_game_release(void* p){if(!galaxy_game_owns(p))return false;::operator delete(p);return true;}
