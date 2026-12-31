/* SPDX-License-Identifier: GPL-3.0-only */
// Original TexMap::ReplaceImage and RenderTexture::idOf: CPU boundary only,
// no GPU or layout material claim. The actual texture record lives in arena.
#include <Game/Ui/TexMap.hpp>
#include <Game/Render/RenderTexture.hpp>
#include <Game/System/NebulaArena.hpp>
#include <nebula_module.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#if defined(GALAXY_TPL_TARGET)
#include "arena_memory_x360.hpp"
#include <xsdk/log.h>
#else
#include <sys/mman.h>
#endif
#include "tpl_plain.hpp"
#include "synthetic_tpl.hpp"
static void* allocate(void*,size_t n){return std::malloc(n);}
static void* reallocate(void*,void* p,size_t n){return std::realloc(p,n);}
static void deallocate(void*,void* p){std::free(p);}
static void* reserve(void*,uint64_t n){
#if defined(GALAXY_TPL_TARGET)
    return n==galaxy360::arena::span_bytes?galaxy360::arena::reserve_game_span():galaxy360::arena::reserve(n);
#else
    auto p=mmap(nullptr,size_t(n),PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);return p==MAP_FAILED?nullptr:p;
#endif
}
static int commit(void*,void* p,uint64_t n){
#if defined(GALAXY_TPL_TARGET)
    return galaxy360::arena::commit(p,n);
#else
    return mprotect(p,size_t(n),PROT_READ|PROT_WRITE)==0;
#endif
}
static bool ok=true;static unsigned registered=0,freed=0,targeted=0;static unsigned mask=0;static const uint8_t* owned=nullptr;
static void release(void*,void* p,uint64_t n){
#if defined(GALAXY_TPL_TARGET)
    ok=galaxy360::arena::release(p,n)&&ok;
#else
    ok=(munmap(p,size_t(n))==0)&&ok;
#endif
}
static uint32_t texture_target(void*){++targeted;return 0;}
static unsigned width[]={3,2,4},height[]={2,5,3},fmt[]={6,1,3},layout[]={0,1,2},record_at[]={160,256,352},sizes[]={88,74,88};
static uint32_t texture_register(void*,const NebulaTextureImage* img){
    const auto i=registered++;
    if(!img||i>=3||img->bytes!=owned+record_at[i]||img->width!=width[i]||img->height!=height[i]||img->size!=sizes[i]||img->format!=NEBULA_TEXTURE_IMAGE||img->levels!=1){ok=false;return 0;}
    auto t=static_cast<const NebulaTexture*>(img->bytes);
    if(std::memcmp(t->magic,"NbTextur",8)||t->version!=3||t->source_format!=fmt[i]||t->layout!=layout[i]||t->image_id!=0x1122334455667788ull+i||t->name_hash!=0x8877665544332211ull+i||std::memcmp(reinterpret_cast<const uint8_t*>(t)+64,synthetic_tpl+record_at[i]+64,sizes[i]-64)){ok=false;return 0;}
    return i+17;
}
static void texture_free(void*,uint32_t id){++freed;if(id<17||id>19||(mask&(1u<<(id-17))))ok=false;else mask|=1u<<(id-17);}
int main(){
    constexpr size_t n=sizeof synthetic_tpl;alignas(32) uint8_t raw[n];std::memcpy(raw,synthetic_tpl,n);
    alignas(32) uint8_t expected[n];
    const uint16_t endian=0x0102;const bool big=*reinterpret_cast<const uint8_t*>(&endian)==1;
#if defined(GALAXY_TPL_TARGET)
    if(!big||sizeof(void*)!=4)return 10;
#endif
    if(galaxy360::tpl::normalize(raw,n,expected,n)!=galaxy360::tpl::Result::Ok||
       std::memcmp(expected,big?synthetic_tpl_be:synthetic_tpl,n))return 11;
    NebulaHostServices services{};services.version=NEBULA_GAME_API_VERSION;services.size=sizeof services;
    services.heap_alloc=allocate;services.heap_realloc=reallocate;services.heap_free=deallocate;services.memory_reserve=reserve;services.memory_commit=commit;services.memory_release=release;
    services.texture_register=texture_register;services.texture_free=texture_free;services.texture_target=texture_target;
    if(nebula_game_attach(&services)!=NEBULA_GAME_API_VERSION)return 1;
    auto* root=NebulaArena::create(nullptr);if(!root)return 2;
    auto* child=NebulaArena::create(root);if(!child)return 3;
    void* memory=child->alloc(n,32);owned=static_cast<const uint8_t*>(memory);
    if(!memory||galaxy360::tpl::normalize(raw,n,memory,n)!=galaxy360::tpl::Result::Ok)return 4;
    {Ui::TexMap maps[3];for(unsigned i=0;i<3;++i){auto& map=maps[i];map.ReplaceImage(memory,i+3); // original modulo count
        if(map.mImage!=owned+record_at[i]||map.mWidth!=width[i]||map.mHeight!=height[i]||map.GetTexelFormat()!=fmt[i]||NebulaArena::findFromRoot(map.mImage)!=child)return 5;
        if(RenderTexture::idOf(map.mImage)!=i+17||RenderTexture::idOf(map.mImage)!=i+17)return 6;
    }}
    if(!ok||registered!=3||targeted||freed||std::memcmp(raw,synthetic_tpl,n))return 7;
    NebulaArena::destroy(child);
    if(!ok||freed!=3||mask!=7||std::memcmp(raw,synthetic_tpl,n))return 8;
    NebulaArena::destroy(root);if(!ok)return 9;
#if defined(GALAXY_TPL_TARGET)
    xsdk_log_write("GALAXY_TPL_NATIVE PASS original TexMap and RenderTexture images=3 registered=3 cached=3 freed=3 targets=0 raw_unchanged=1 be_exact=1");
#else
    std::puts("GALAXY_TPL_ORIGINAL_HOST PASS original TexMap and RenderTexture images=3 registered=3 cached=3 freed=3 targets=0 raw_unchanged=1 native_exact=1");
#endif
    return 0;
}
