/* SPDX-License-Identifier: GPL-3.0-only */
// Original TexMap::ReplaceImage and RenderTexture::idOf: CPU boundary only,
// no GPU or layout material claim. The actual texture record lives in arena.
#include <Game/Ui/TexMap.hpp>
#include <Game/Ui/Material.hpp>
#include <Game/Ui/UiCommon.hpp>
#include <cstddef>
#include <Game/System/LayoutHolder.hpp>
#include <Game/System/AssetFolder.hpp>
#include "galaxy/asset_store.h"
#include "synthetic_store.hpp"
#include <new>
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
    constexpr size_t n=sizeof synthetic_tpl;alignas(32) uint8_t raw[n];std::memcpy(raw,synthetic_tpl,n);
    galaxy::assets::AssetStore data;store=&data;
    if(!store->load(synthetic_store,sizeof synthetic_store))return 20;
    alignas(32) uint8_t expected[n];
    const uint16_t endian=0x0102;const bool big=*reinterpret_cast<const uint8_t*>(&endian)==1;
#if defined(GALAXY_TPL_TARGET)
    if(!big||sizeof(void*)!=4)return 10;
#endif
    if(galaxy360::tpl::normalize(raw,n,expected,n)!=galaxy360::tpl::Result::Ok||
       std::memcmp(expected,big?synthetic_tpl_be:synthetic_tpl,n))return 11;
    NebulaHostServices services{};services.version=NEBULA_GAME_API_VERSION;services.size=sizeof services;
    services.heap_alloc=allocate;services.heap_realloc=reallocate;services.heap_free=deallocate;services.memory_reserve=reserve;services.memory_commit=commit;services.memory_release=release;
    services.asset_find=find;services.asset_entry=entry;services.asset_child=child_entry;services.asset_read=read;
    services.texture_register=texture_register;services.texture_free=texture_free;services.texture_target=texture_target;
    if(nebula_game_attach(&services)!=NEBULA_GAME_API_VERSION)return 1;
    auto* root=NebulaArena::create(nullptr);if(!root)return 2;
    auto* child=NebulaArena::create(root);if(!child)return 3;
    void* memory=nullptr;const void* original_raw=nullptr;const void* broken_raw=nullptr;
    {
        NebulaArena::CurrentScope scope(child);
        auto* folder=AssetFolder::mount("/SyntheticLayout",child);if(!folder||reads!=1)return 21;
        auto* hold=new (child->alloc(sizeof(LayoutHolder),alignof(LayoutHolder))) LayoutHolder(*folder);
        auto* info=hold->mResOther.findFileInfo("color.tpl");auto* bad=hold->mResOther.findFileInfo("broken.tpl");
        if(!info||!bad||hold->mResOther.mCount!=3||info->mData!=folder->getResource("Color.tpl")||info->mResource!=info->mData||info->mSize!=n||folder->getResSize(info->mData)!=n||std::memcmp(info->mData,synthetic_tpl,n))return 22;
        if(hold->PreparePlainTpl("missing.tpl")||hold->PreparePlainTpl("broken.tpl")||hold->PreparePlainTpl("Marker.bin")||bad->mResource!=bad->mData)return 23;
        const auto* original=info->mData;original_raw=original;broken_raw=bad->mData;
        if(!hold->PreparePlainTpl("Color.tpl"))return 24;
        memory=hold->GetResource(0x74696d67,"COLOR.TPL",nullptr);
        if(!memory||memory!=info->mResource||memory==original||info->mData!=original||std::memcmp(original,synthetic_tpl,n)||
           std::memcmp(memory,expected,n)||!hold->PreparePlainTpl("color.tpl")||hold->GetResource(0x74696d67,"color.tpl",nullptr)!=memory||
           NebulaArena::findFromRoot(memory)!=child||reads!=1)return 25;
        owned=static_cast<const uint8_t*>(memory);
        // Solo costruttore Material originale su record nativo strutturale,
        // non una prova del cooker shader né di Material::Setup/Draw.
        struct Record {
            UiLayoutHeader header{};
            UiMaterialData material{};
            UiMapData map{};
            UiSrtData srt{};
            UiGeneratorData generator{};
            uint8_t coord{};
            uint32_t texture_name{};
            char strings[24]{};
        } record;
        record.header.mMaterialCount=1;record.header.mMaterials=offsetof(Record,material);
        record.header.mTextureCount=1;record.header.mTextures=offsetof(Record,texture_name);
        record.header.mStrings=offsetof(Record,strings);record.header.mStringBytes=sizeof record.strings;
        std::memcpy(record.strings,"DiagMaterial\0Color.tpl",23);record.texture_name=13;
        record.material.mName=0;record.material.mNextSameName=cUiNone16;
        record.material.mMaps={1,offsetof(Record,map)};
        record.material.mSrts={1,offsetof(Record,srt)};
        record.material.mGenerators={1,offsetof(Record,generator)};
        record.material.mCoordMap={1,offsetof(Record,coord)};
        record.map={0,1,2,4,1};record.srt={{-0.25f,0.5f},30.f,{2.f,1.f}};
        record.generator={0,0,60};
        record.material.mRegisters[0][0]=-32;record.material.mRegisters[1][0]=200;
        Ui::ResBlockSet set{&record.header,hold,nullptr};
        Ui::Material material(&record.material,set);
        const auto* map=material.GetTexturePtr(0);const auto* srt=material.GetTexSRTAry();
        if(std::strcmp(material.GetName(),"DiagMaterial")||material.GetTextureNum()!=1||material.GetTextureCap()!=1||
           material.GetTexSRTCap()!=1||material.GetTexCoordGenCap()!=1||material.mNum.texCoordGen!=1||
           !map||map->mImage!=owned+160||map->mWidth!=3||map->mHeight!=2||map->GetTexelFormat()!=6||
           map->GetWrapModeS()!=1||map->GetWrapModeT()!=2||map->GetMinFilter()!=4||map->GetMagFilter()!=1||
           srt->translate.x!=-0.25f||srt->translate.y!=0.5f||srt->rotate!=30.f||srt->scale.x!=2.f||srt->scale.y!=1.f||
           material.GetStageColor(0).r!=-32||material.GetStageColor(1).r!=200||
           material.mpFile!=&record.header||material.mNativeForms!=record.material.mForms||material.mCoordMap!=&record.coord||material.mCoordCount!=1)return 26;
        // Original material's map registers the same true owned texture as subsequent direct TexMap calls.
        if(RenderTexture::idOf(map->mImage)!=17)return 27;
    }
    {Ui::TexMap maps[3];for(unsigned i=0;i<3;++i){auto& map=maps[i];map.ReplaceImage(memory,i+3); // original modulo count
        if(map.mImage!=owned+record_at[i]||map.mWidth!=width[i]||map.mHeight!=height[i]||map.GetTexelFormat()!=fmt[i]||NebulaArena::findFromRoot(map.mImage)!=child)return 5;
        if(RenderTexture::idOf(map.mImage)!=i+17||RenderTexture::idOf(map.mImage)!=i+17)return 6;
    }}
    if(!ok||registered!=3||targeted||freed||std::memcmp(raw,synthetic_tpl,n)||
       std::memcmp(original_raw,synthetic_tpl,n)||std::memcmp(broken_raw,synthetic_store+64+n,n))return 7;
    NebulaArena::destroy(child);
    if(!ok||freed!=3||mask!=7||std::memcmp(raw,synthetic_tpl,n))return 8;
    NebulaArena::destroy(root);store=nullptr;if(!ok)return 9;
#if defined(GALAXY_TPL_TARGET)
    xsdk_log_write("GALAXY_TPL_HOLDER_NATIVE PASS actual AssetStore AssetFolder LayoutHolder Material TexMap and RenderTexture images=3 registered=3 cached=3 freed=3 targets=0 raw_unchanged=1 reads=1 rejected=3 material=1 be_exact=1");
#else
    std::puts("GALAXY_TPL_HOLDER_HOST PASS actual AssetStore AssetFolder LayoutHolder Material TexMap and RenderTexture images=3 registered=3 cached=3 freed=3 targets=0 raw_unchanged=1 reads=1 rejected=3 material=1 native_exact=1");
#endif
    return 0;
}
