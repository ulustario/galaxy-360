/* SPDX-License-Identifier: GPL-3.0-only */
// Original TexMap::ReplaceImage and RenderTexture::idOf: CPU boundary only,
// no GPU or layout material claim. The actual texture record lives in arena.
#include <Game/Ui/TexMap.hpp>
#include <Game/Render/FrameList.hpp>
#include "picture_frame.hpp"
#include <Game/System/GameFrame.hpp>
#include <Game/Util/DrawUtil.hpp>
#include <Game/Ui/Layout.hpp>
#include <Game/Ui/Picture.hpp>
#include <Game/Ui/DrawInfo.hpp>
#include "nlyt_picture.hpp"
#include "synthetic_picture.hpp"
#include <Game/Ui/Material.hpp>
#include <Game/Ui/UiCommon.hpp>
#include <cstddef>
#include <Game/System/LayoutHolder.hpp>
#include <Game/System/AssetFolder.hpp>
#include "galaxy/asset_store.h"
#include "synthetic_picture_store.hpp"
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
static bool ok=true;static uint8_t actual_bgra[24]{};static unsigned registered=0,freed=0,targeted=0;static unsigned mask=0;static const uint8_t* owned=nullptr;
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
    if(i==0){const auto* rgba=reinterpret_cast<const uint8_t*>(t)+64;for(unsigned n=0;n<6;++n){actual_bgra[n*4]=rgba[n*4+2];actual_bgra[n*4+1]=rgba[n*4+1];actual_bgra[n*4+2]=rgba[n*4];actual_bgra[n*4+3]=rgba[n*4+3];}}
    return i+17;
}
static void texture_free(void*,uint32_t id){++freed;if(id<17||id>19||(mask&(1u<<(id-17))))ok=false;else mask|=1u<<(id-17);}
static galaxy::assets::AssetStore* store=nullptr;
static unsigned reads=0;
static unsigned pipes=0,tables=0,frames=0;
static NebulaPipelineDesc pipeline_descs[2]{};static NebulaLayoutInput layouts[2][4]{};static NebulaFrameTexture tex_table[2]{};
static uint32_t option(void*,uint32_t){return 0;}
static uint32_t setting(void*,uint32_t item){return item==NEBULA_SETTING_WIDESCREEN?1:0;}
static uint32_t pipeline(void*,const NebulaPipelineDesc* d,const NebulaLayoutInput* l){
    if(!d||!l||pipes>=2||d->input_count>4){ok=false;return 0;}pipeline_descs[pipes]=*d;std::memcpy(layouts[pipes],l,d->input_count*sizeof(*l));
    std::printf("PIPE %u vs=%016llx ps=%016llx state=%08x stride=%u inputs=%u\n",pipes+1,(unsigned long long)d->vertex,(unsigned long long)d->pixel,d->state,d->position_stride,d->input_count);
    for(unsigned i=0;i<d->input_count;++i)std::printf(" IN %u semantic=%u stream=%u fmt=%u at=%u stride=%u\n",i,l[i].semantic,l[i].stream,l[i].format,l[i].offset,l[i].stride);
    return ++pipes;
}
static uint32_t texture_table(void*,const NebulaFrameTexture* t,uint32_t n){if(!t||n!=1||tables>=2){ok=false;return 0;}tex_table[tables]=*t;std::printf("TABLE texture=%u wrap=%u,%u linear=%u,%u mip=%u\n",t->texture,t->wrap_s,t->wrap_t,t->min_linear,t->mag_linear,t->mip_filter);return ++tables;}
static galaxy360::picture_draw::Frame decoded{};
using GpuSink=bool(*)(void*,const galaxy360::picture_draw::Frame&,const uint8_t*);
static GpuSink gpu_sink=nullptr;static void* gpu_context=nullptr;
static void frame(void*,NebulaFrameList* list){
    if(!list||++frames!=1||!galaxy360::picture_draw::decode(*list,pipeline_descs,layouts,tex_table,17,decoded)){ok=false;if(list)list->released=1;return;}
    // Independently check exact actual emitted fixture rows and corners.
    const galaxy360::picture_draw::Row want[2]{{0,0,0,0},{1,1,1,1}},uv[2]{{1,0,0,0},{0,1,0,0}};
    for(unsigned i=0;i<2;++i){const auto& d=decoded.draws[i];if(std::memcmp(d.pixel_rows,want,sizeof want)||std::memcmp(d.vertex_rows,uv,sizeof uv)||d.eye[0].w!=(i?120.f:-32.f)||d.eye[1].w!=16.f||d.vertices[0].position.x!=-48.f||d.vertices[0].position.y!=-32.f||d.vertices[2].uv.x!=1.f||d.vertices[2].uv.y!=1.f)ok=false;}
    // Negative actual list mutations: nonzero vertex matrix, extra instance,
    // wrong shader identity and wrong row count are explicitly rejected.
    galaxy360::picture_draw::Frame bad{};auto copy=*list;copy.instance_row_count=1;if(galaxy360::picture_draw::decode(copy,pipeline_descs,layouts,tex_table,17,bad))ok=false;
    auto* v=const_cast<uint8_t*>(static_cast<const uint8_t*>(list->ring_vertices));uint32_t m=1,zero=0;std::memcpy(v+16,&m,4);if(galaxy360::picture_draw::decode(*list,pipeline_descs,layouts,tex_table,17,bad))ok=false;std::memcpy(v+16,&zero,4);
    auto save=pipeline_descs[0].pixel;pipeline_descs[0].pixel^=1;if(galaxy360::picture_draw::decode(*list,pipeline_descs,layouts,tex_table,17,bad))ok=false;pipeline_descs[0].pixel=save;
    if(gpu_sink&&ok&&!gpu_sink(gpu_context,decoded,actual_bgra))ok=false;
    list->released=1;
}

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
int run_picture_draw(GpuSink sink=nullptr,void* context=nullptr){
    gpu_sink=sink;gpu_context=context;
    constexpr size_t n=sizeof synthetic_tpl;alignas(32) uint8_t raw[n];std::memcpy(raw,synthetic_tpl,n);
    galaxy::assets::AssetStore data;store=&data;
    if(!store->load(synthetic_picture_store,sizeof synthetic_picture_store))return 20;
    alignas(32) uint8_t expected[n];
    const uint16_t endian=0x0102;const bool big=*reinterpret_cast<const uint8_t*>(&endian)==1;
#if defined(GALAXY_TPL_TARGET)
    if(!big||sizeof(void*)!=4)return 10;
#endif
    if(galaxy360::tpl::normalize(raw,n,expected,n)!=galaxy360::tpl::Result::Ok||
       std::memcmp(expected,big?synthetic_tpl_be:synthetic_tpl,n))return 11;
    NebulaHostServices services{};services.version=NEBULA_GAME_API_VERSION;services.size=sizeof services;
    services.heap_alloc=allocate;services.heap_realloc=reallocate;services.heap_free=deallocate;services.memory_reserve=reserve;services.memory_commit=commit;services.memory_release=release;
    services.option=option;services.system_setting=setting;services.pipeline_register=pipeline;services.texture_table=texture_table;services.submit_frame=frame;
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
        const void* nlyt=hold->GetResource(0x626c7974,"Picture.brlyt",nullptr);
        if(!nlyt||hold->mLayoutRes.mCount!=1||folder->getResSize(nlyt)!=sizeof synthetic_picture||std::memcmp(nlyt,synthetic_picture,sizeof synthetic_picture))return 26;
        alignas(16) uint8_t expected_layout[sizeof synthetic_picture];
        if(galaxy360::picture::normalize(nlyt,sizeof synthetic_picture,expected_layout,sizeof expected_layout)!=galaxy360::picture::Result::Ok||
            std::memcmp(expected_layout,big?synthetic_picture_be:synthetic_picture,sizeof expected_layout))return 27;
        Ui::Layout first,second,invalid;
        if(invalid.BuildPictureSized(nlyt,sizeof synthetic_picture-1,hold)||invalid.mpRootPane||invalid.mpGroupContainer||
           invalid.BuildPictureSized(nlyt,sizeof synthetic_picture,nullptr))return 28;
        if(info->mResource!=original||!first.BuildPictureSized(nlyt,sizeof synthetic_picture,hold))return 29;
        memory=hold->GetResource(0x74696d67,"COLOR.TPL",nullptr);
        if(!memory||memory!=info->mResource||memory==original||info->mData!=original||std::memcmp(original,synthetic_tpl,n)||
           std::memcmp(memory,expected,n)||!hold->PreparePlainTpl("color.tpl")||hold->GetResource(0x74696d67,"color.tpl",nullptr)!=memory||
           NebulaArena::findFromRoot(memory)!=child||reads!=1)return 25;
        owned=static_cast<const uint8_t*>(memory);
        if(!second.BuildPictureSized(nlyt,sizeof synthetic_picture,hold)||first.BuildPictureSized(nlyt,sizeof synthetic_picture,hold))return 29;
        auto prove=[&](Ui::Layout& l){
            if(!l.mpGroupContainer||l.GetOrder().mNum!=2||l.GetOrder().mPanes[0]!=l.mpRootPane||l.GetOrder().mParent[1]!=0||
               l.mLayoutSize.width!=320||l.mLayoutSize.height!=180||l.mOriginType!=Ui::ORIGINTYPE_CENTER)return false;
            auto* pane=Ui::PaneCast<Ui::Picture>(l.FindPane("picture"));auto* mat=pane?pane->GetMaterial():nullptr;
            if(!pane||!mat||pane->GetParent()!=l.mpRootPane||pane->mSize.width!=96||pane->mSize.height!=64||pane->mTranslate.x!=-32||pane->mTranslate.y!=16||
               pane->mTexCoordAry.GetSize()!=1||std::strcmp(mat->GetName(),"DiagMaterial")||mat->GetTextureNum()!=1||mat->GetTextureCap()!=1||mat->GetTexSRTCap()!=1||mat->GetTexCoordGenCap()!=1||
               !mat->mpFile||mat->mpFile==nlyt||std::memcmp(mat->mpFile,expected_layout,sizeof synthetic_picture)||mat->mCoordCount!=1||mat->mCoordMap[0]!=0||
               mat->GetStageColor(0).r!=0||mat->GetStageColor(1).r!=255||mat->GetTexturePtr(0)->mImage!=owned+160||mat->GetTexturePtr(0)->mWidth!=3||mat->GetTexturePtr(0)->mHeight!=2)return false;
            const auto* uv=pane->mTexCoordAry.GetArray();if(uv[0][0].x!=0||uv[0][0].y!=0||uv[0][3].x!=1||uv[0][3].y!=1)return false;
            const uint64_t vs[]{0x6a6515b720571d3dull,0x1d68dfd5b18dffb7ull},ps[]{0x7230324e0d89e0a6ull,0xf6590e19fef03d5dull};
            for(unsigned i=0;i<4;++i){const auto& f=mat->mNativeForms[i];if(f.mVertex!=vs[i%2]||f.mPixel!=ps[i%2]||f.mRows.mCount!=4||f.mVertexRows!=2||f.mTextures.mCount!=1||f.mInputs.mCount!=1+i%2||f.mFlags)return false;
                const auto* rows=reinterpret_cast<const uint32_t*>(reinterpret_cast<const uint8_t*>(mat->mpFile)+f.mRows.mOffset);if(rows[0]!=196608||rows[1]!=196609||rows[2]!=0||rows[3]!=1)return false;
            }
            Ui::DrawInfo info;l.CalculateMtx(info);if(pane->mWorldMtx.mMtx[0][3]!=-32||pane->mWorldMtx.mMtx[1][3]!=16||pane->mGlbAlpha!=255)return false;
            return RenderTexture::idOf(mat->GetTexturePtr(0)->mImage)==17;
        };
        if(!prove(first)||!prove(second)||first.FindPane("picture")==second.FindPane("picture")||first.FindPane("picture")->GetMaterial()->mpFile==second.FindPane("picture")->GetMaterial()->mpFile||std::memcmp(nlyt,synthetic_picture,sizeof synthetic_picture))return 30;
        Frame::initDefaults();GameFrame::begin();Frame::clearFrame(0x193b75ff,NEBULA_CLEAR_COLOR|NEBULA_CLEAR_ALPHA);
        MR::setupDrawForLayout();Ui::DrawInfo draw;
        first.Draw(draw);
        auto* other=Ui::PaneCast<Ui::Picture>(second.FindPane("picture"));other->mTranslate.x=120;
        for(unsigned i=0;i<4;++i)other->SetVtxColor(i,Color8(0x80ffc080));
        second.CalculateMtx(draw);second.Draw(draw);GameFrame::end();
        if(!ok||frames!=1||pipes!=2||tables!=2)return 31;
    }
    {Ui::TexMap maps[3];for(unsigned i=0;i<3;++i){auto& map=maps[i];map.ReplaceImage(memory,i+3); // original modulo count
        if(map.mImage!=owned+record_at[i]||map.mWidth!=width[i]||map.mHeight!=height[i]||map.GetTexelFormat()!=fmt[i]||NebulaArena::findFromRoot(map.mImage)!=child)return 5;
        if(RenderTexture::idOf(map.mImage)!=i+17||RenderTexture::idOf(map.mImage)!=i+17)return 6;
    }}
    if(!ok||registered!=3||targeted||freed||std::memcmp(raw,synthetic_tpl,n)||
       std::memcmp(original_raw,synthetic_tpl,n)||std::memcmp(broken_raw,synthetic_picture_store+64+n,n))return 7;
    NebulaArena::destroy(child);
    if(!ok||freed!=3||mask!=7||std::memcmp(raw,synthetic_tpl,n))return 8;
    NebulaArena::destroy(root);store=nullptr;if(!ok)return 9;
#if defined(GALAXY_TPL_TARGET)
    xsdk_log_write("GALAXY_NLYT_PICTURE_NATIVE PASS actual AssetStore LayoutHolder Layout Picture Material RenderTexture cooker_forms=4 copies=2 cold_prepare=1 draws=2 vertices=12 matrix0=1 forms0_1=1 negative=3 images=3 registered=3 cached=3 freed=3 targets=0 raw_unchanged=1 reads=1 rejected=3 material=1 be_exact=1");
#else
    std::puts("GALAXY_NLYT_DRAW_ORIGINAL_HOST PASS actual AssetStore LayoutHolder Layout Picture Material RenderTexture cooker_forms=4 copies=2 cold_prepare=1 draws=2 vertices=12 matrix0=1 forms0_1=1 negative=3 images=3 registered=3 cached=3 freed=3 targets=0 raw_unchanged=1 reads=1 rejected=3 material=1 native_exact=1");
#endif
    return 0;
}

#if !defined(GALAXY_NLYT_DRAW_GPU)
int main(){return run_picture_draw();}
#endif
