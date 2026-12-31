/* SPDX-License-Identifier: GPL-3.0-only */
#include <Game/System/ResourceHolder.hpp>
#include <Game/System/AssetFolder.hpp>
#include <Game/Render/GameTexture.hpp>
#include <Game/Render/RenderTexture.hpp>
#include <Game/System/NebulaArena.hpp>
#include "galaxy/asset_store.h"
#include <nebula_module.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#if defined(GALAXY_NBTI_TARGET)
#include "arena_memory_x360.hpp"
#include <xsdk/log.h>
#else
#include <sys/mman.h>
#endif
#include "nbti_plain.hpp"
#include "synthetic_nbti.hpp"
#include "synthetic_nbti_store.hpp"
static void* allocate(void*,size_t n){return std::malloc(n);}
static void* reallocate(void*,void* p,size_t n){return std::realloc(p,n);}
static void deallocate(void*,void* p){std::free(p);}
static void* reserve(void*,uint64_t n){
#if defined(GALAXY_NBTI_TARGET)
    return n==galaxy360::arena::span_bytes?galaxy360::arena::reserve_game_span():galaxy360::arena::reserve(n);
#else
    auto p=mmap(nullptr,size_t(n),PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);return p==MAP_FAILED?nullptr:p;
#endif
}
static int commit(void*,void* p,uint64_t n){
#if defined(GALAXY_NBTI_TARGET)
    return galaxy360::arena::commit(p,n);
#else
    return mprotect(p,size_t(n),PROT_READ|PROT_WRITE)==0;
#endif
}
static bool ok=true;static unsigned registered=0,freed=0,targeted=0;static unsigned mask=0;static const uint8_t* owned=nullptr;
static void release(void*,void* p,uint64_t n){
#if defined(GALAXY_NBTI_TARGET)
    ok=galaxy360::arena::release(p,n)&&ok;
#else
    ok=(munmap(p,size_t(n))==0)&&ok;
#endif
}
static uint32_t texture_target(void*){++targeted;return 0;}
static uint32_t texture_register(void*,const NebulaTextureImage* img){
    ++registered;
    if(registered!=1||!img||img->bytes!=owned||img->width!=4||img->height!=4||img->size!=80||img->format!=NEBULA_TEXTURE_IMAGE||img->levels!=1){ok=false;return 0;}
    auto t=static_cast<const NebulaTexture*>(img->bytes);
    if(std::memcmp(t->magic,"NbTextur",8)||t->version!=3||t->source_format!=1||t->layout!=1||t->image_id!=1504549461976415297ull||t->name_hash!=14252973198384398136ull||std::memcmp(reinterpret_cast<const uint8_t*>(t)+64,synthetic_nbti+128,16)){ok=false;return 0;}
    return 17;
}
static void texture_free(void*,uint32_t id){++freed;if(id!=17||mask)ok=false;else mask=1;}
static galaxy::assets::AssetStore* store=nullptr;
static unsigned reads=0;
static int output(const std::optional<galaxy::assets::Entry>& entry,NebulaAssetEntry* out){
    if(!entry||entry->length>UINT32_MAX)return 0;
    *out={};out->index=entry->index;out->length=uint32_t(entry->length);out->position=entry->position;out->children=entry->children;
    out->folder=entry->folder;out->kind=entry->kind;out->name=entry->name;return 1;
}
static int find(void*,const char* path,NebulaAssetEntry* out){return output(store->find(path),out);}
static int entry(void*,int32_t index,NebulaAssetEntry* out){return output(store->entry(index),out);}
static int child_entry(void*,int32_t index,uint32_t child,NebulaAssetEntry* out){return output(store->child(index,child),out);}
static int32_t read(void*,int32_t index,uint64_t at,uint32_t size,void* dest){
    auto e=store->entry(index);if(!e||at>e->length||size>e->length-at||!store->read(e->position+at,size,dest))return -1;
    ++reads;return size;
}
int main(){
    constexpr size_t n=sizeof synthetic_nbti;alignas(32) uint8_t raw[n];std::memcpy(raw,synthetic_nbti,n);
    galaxy::assets::AssetStore data;store=&data;if(!store->load(synthetic_nbti_store,sizeof synthetic_nbti_store))return 20;
    alignas(32) uint8_t expected[n];const uint16_t endian=0x0102;const bool big=*reinterpret_cast<const uint8_t*>(&endian)==1;
#if defined(GALAXY_NBTI_TARGET)
    if(!big||sizeof(void*)!=4)return 10;
#endif
    if(galaxy360::nbti::normalize(raw,n,expected,n)!=galaxy360::nbti::Result::Ok||std::memcmp(expected,big?synthetic_nbti_be:synthetic_nbti,n))return 11;
    NebulaHostServices services{};services.version=NEBULA_GAME_API_VERSION;services.size=sizeof services;
    services.heap_alloc=allocate;services.heap_realloc=reallocate;services.heap_free=deallocate;services.memory_reserve=reserve;services.memory_commit=commit;services.memory_release=release;
    services.asset_find=find;services.asset_entry=entry;services.asset_child=child_entry;services.asset_read=read;
    services.texture_register=texture_register;services.texture_free=texture_free;services.texture_target=texture_target;
    if(nebula_game_attach(&services)!=NEBULA_GAME_API_VERSION)return 1;
    auto* root=NebulaArena::create(nullptr);if(!root)return 2;auto* child=NebulaArena::create(root);if(!child)return 3;
    {
        NebulaArena::CurrentScope scope(child);
        auto* folder=AssetFolder::mount("/ObjectData/StarPointerBlur",child);if(!folder||reads!=1)return 21;
        auto* hold=new ResourceHolder(*folder);
        auto* info=hold->mFileInfoTable->findFileInfo("Blur.bti");
        if(!info||hold->mFileInfoTable->mCount!=1||info->mData!=folder->getResource("Blur.bti")||info->mSize!=n||folder->getResSize(info->mData)!=n||std::memcmp(info->mData,synthetic_nbti,n)||info->mResource==info->mData)return 22;
        auto* image=static_cast<const ResTIMG*>(hold->findFile("Blur.bti"));
        if(!image||image!=info->mResource||image->mWidth!=4||image->mHeight!=4||image->mFormat!=1||image->mImageNum!=1||image->mMinType!=1||image->mMagType!=1||image->mImage==static_cast<const uint8_t*>(info->mData)+64||NebulaArena::findFromRoot(const_cast<ResTIMG*>(image))!=child)return 23;
        owned=image->mImage;if(!owned||NebulaArena::findFromRoot(const_cast<uint8_t*>(owned))!=child||std::memcmp(owned-64,expected,n))return 24;
        GameTexture actual(image);if(actual.info()!=image||actual.image()!=owned||actual.getWidth()!=4||actual.getHeight()!=4||actual.site().mMinFilter!=1||actual.site().mMagFilter!=1||actual.site().mWrapS||actual.site().mWrapT)return 25;
        if(RenderTexture::idOf(actual.image())!=17||RenderTexture::idOf(actual.image())!=17||registered!=1||freed||targeted||reads!=1||std::memcmp(info->mData,synthetic_nbti,n)||std::memcmp(raw,synthetic_nbti,n))return 26;
    }
    NebulaArena::destroy(child);if(!ok||freed!=1||mask!=1||std::memcmp(raw,synthetic_nbti,n))return 8;NebulaArena::destroy(root);store=nullptr;if(!ok)return 9;
#if defined(GALAXY_NBTI_TARGET)
    xsdk_log_write("GALAXY_NBTI_NATIVE PASS actual AssetStore AssetFolder ResourceHolder GameTexture RenderTexture image=1 registered=1 cached=1 freed=1 targets=0 raw_unchanged=1 reads=1 be_exact=1");
#else
    std::puts("GALAXY_NBTI_HOST PASS actual AssetStore AssetFolder ResourceHolder GameTexture RenderTexture image=1 registered=1 cached=1 freed=1 targets=0 raw_unchanged=1 reads=1 native_exact=1");
#endif
    return 0;
}
