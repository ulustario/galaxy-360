/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include "glyph_bridge.hpp"
#include <Game/Ui/ResFont.hpp>
#include <Game/Ui/CharWriter.hpp>
#include <Game/Ui/UiCommon.hpp>
#include <Game/System/NebulaArena.hpp>
#include <Game/Render/FrameList.hpp>
#include <nebula_module.h>
#include <cstdlib>
#include <new>
#include <cstdio>
#ifdef GALAXY_GLYPH_TARGET
#include "../../arena_memory_x360.hpp"
#else
#include <sys/mman.h>
#endif
namespace galaxy::x360::material {
struct GlyphInput {
    using Sink=bool(*)(void*,const GlyphInput&);
    NebulaHostServices services{};NebulaPipelineDesc pipe{};NebulaFrameTexture table{};
    VkPhysicalDeviceFeatures features{};VkPhysicalDeviceLimits limits{};
    GlyphDraw draw{};Vertex vertices[12]{};uint8_t sheet[16*8*4]{};
    unsigned pipelines=0,tables=0,registered=0,freed=0,submissions=0;
    bool error=false,finished=false;Sink sink=nullptr;void* user=nullptr;
    static GlyphInput& self(void* p){return *static_cast<GlyphInput*>(p);}
    static void* allocate(void*,size_t n){return std::malloc(n);}
    static void* reallocate(void*,void* p,size_t n){return std::realloc(p,n);}
    static void deallocate(void*,void* p){std::free(p);}
    static uint32_t option(void*,uint32_t){return 0;}
    static void* reserve(void*,uint64_t n){
#ifdef GALAXY_GLYPH_TARGET
        return n==galaxy360::arena::span_bytes?galaxy360::arena::reserve_game_span():galaxy360::arena::reserve(n);
#else
        auto p=mmap(nullptr,size_t(n),PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);return p==MAP_FAILED?nullptr:p;
#endif
    }
    static int commit(void*,void* p,uint64_t n){
#ifdef GALAXY_GLYPH_TARGET
        return galaxy360::arena::commit(p,n);
#else
        return mprotect(p,size_t(n),PROT_READ|PROT_WRITE)==0;
#endif
    }
    static void release(void* u,void* p,uint64_t n){
#ifdef GALAXY_GLYPH_TARGET
        self(u).error|=!galaxy360::arena::release(p,n);
#else
        self(u).error|=munmap(p,size_t(n))!=0;
#endif
    }
    static uint32_t pipeline(void* p,const NebulaPipelineDesc* desc,const NebulaLayoutInput* layout){
        auto& f=self(p);if(!desc||layout||f.pipelines||!glyph_pipeline(*desc)){f.error=true;return 0;}f.pipe=*desc;return ++f.pipelines;
    }
    static uint32_t texture(void* p,const NebulaTextureImage* image){
        auto& f=self(p);if(!image||image->width!=16||image->height!=8||f.registered||!glyph_sheet(*image,f.sheet,sizeof f.sheet)){f.error=true;return 0;}return ++f.registered;
    }
    static void free_texture(void* p,uint32_t id){auto& f=self(p);if(id!=1||!f.finished||f.freed)f.error=true;else ++f.freed;}
    static uint32_t texture_table(void* p,const NebulaFrameTexture* t,uint32_t n){
        auto& f=self(p);if(!t||n!=1||t->texture!=1||f.tables||f.registered!=1){f.error=true;return 0;}f.table=*t;return ++f.tables;
    }
    static void frame(void* p,NebulaFrameList* list){
        auto& f=self(p);if(!list||++f.submissions!=1||f.error||list->item_count!=1||!list->items||list->items[0].pipeline!=1||list->items[0].textures!=1){f.error=true;return;}
        auto r=glyph_draw(*list,f.pipe,f.table,f.features,f.limits,f.vertices,12,f.draw);
        if(r!=Result::Ok||f.draw.count!=12||!f.sink||!f.sink(f.user,f)){std::printf("GALAXY_GLYPH_INPUT FAIL bridge=%u count=%u\n",unsigned(r),f.draw.count);f.error=true;list->released=1;return;}
        list->released=1;f.finished=true;
    }
    bool run(const void* bytes,uint32_t size,Sink fn,void* context,const VkPhysicalDeviceFeatures& device_features,const VkPhysicalDeviceLimits& device_limits){
        if(!bytes||!size||!fn||submissions)return false;
        sink=fn;user=context;features=device_features;limits=device_limits;
        services.version=NEBULA_GAME_API_VERSION;services.size=sizeof services;services.user=this;
        services.heap_alloc=allocate;services.heap_realloc=reallocate;services.heap_free=deallocate;
        services.memory_reserve=reserve;services.memory_commit=commit;services.memory_release=release;
        services.option=option;services.pipeline_register=pipeline;services.texture_register=texture;services.texture_free=free_texture;services.texture_table=texture_table;services.submit_frame=frame;
        if(nebula_game_attach(&services)!=NEBULA_GAME_API_VERSION||nebula_host()!=&services)return false;
        auto* root=NebulaArena::create(nullptr);if(!root)return false;
        void* place=root->alloc(sizeof(Ui::ResFont),alignof(Ui::ResFont));
        if(!place){NebulaArena::destroy(root);return false;}
        auto* font=new(place) Ui::ResFont;
        if(!font->SetResourceSized(bytes,size)){font->~ResFont();NebulaArena::destroy(root);return false;}
        Frame::begin();Frame::initDefaults();const float terms[7]{1,1,0,1,0,-1,0};Frame::setProjectionv(terms);
        const float matrix[3][4]{{2.f/64,0,0,-1},{0,-2.f/64,0,1},{0,0,1,.6f}};Ui::detail::SetDrawMtx(matrix);
        {Ui::CharWriter writer;writer.SetFont(*font);writer.SetTextColor(0xFFFFFFFFu,0xFFFFFFFFu);writer.EnableLinearFilter(false,false);writer.SetScale(4,4);writer.SetCursor(8,8,0);writer.Setup();
        const float a=writer.Print(0x3f),b=writer.Print(0x41);
        if(a!=24||b!=20)error=true;
        writer.EndRun();}
        Frame::end();font->~ResFont();root->free(place);NebulaArena::destroy(root);
        return !error&&finished&&pipelines==1&&tables==1&&registered==1&&freed==1&&submissions==1;
    }
};
}
