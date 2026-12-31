/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include <Game/Render/FrameList.hpp>
#include <Game/Render/GameTexture.hpp>
#include <Game/System/GameFrame.hpp>
#include <Game/System/NebulaArena.hpp>
#include <nebula_module.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#ifdef GALAXY_PASS_TARGET
#include "../../arena_memory_x360.hpp"
#else
#include <sys/mman.h>
#endif

namespace galaxy::x360::material {
// Il sink consuma esclusivamente la lista originale prodotta da GameFrame.
// I colori sintetici sono richieste Frame::clear reali, non un'immagine attesa
// costruita dal provider.
struct PassInput {
    static constexpr unsigned side=64;
    static constexpr uint32_t first_colour=0x193b75a5, final_colour=0xd44129c9;
    using Sink=bool(*)(void*,const NebulaFrameList&);
    NebulaHostServices services{};
    unsigned registered=0,freed=0,freed_mask=0,submissions=0;
    bool error=false,finished=false;
    Sink sink=nullptr;
    void* user=nullptr;
    static PassInput& self(void* p){return *static_cast<PassInput*>(p);}
    static void* allocate(void*,size_t n){return std::malloc(n);}
    static void* reallocate(void*,void* p,size_t n){return std::realloc(p,n);}
    static void deallocate(void*,void* p){std::free(p);}
    static uint32_t option(void*,uint32_t){return 0;}
    static uint32_t setting(void*,uint32_t item){return item==NEBULA_SETTING_WIDESCREEN?1:0;}
    static void* reserve(void*,uint64_t n){
#ifdef GALAXY_PASS_TARGET
        return n==galaxy360::arena::span_bytes?galaxy360::arena::reserve_game_span():galaxy360::arena::reserve(n);
#else
        auto p=mmap(nullptr,size_t(n),PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);return p==MAP_FAILED?nullptr:p;
#endif
    }
    static int commit(void*,void* p,uint64_t n){
#ifdef GALAXY_PASS_TARGET
        return galaxy360::arena::commit(p,n);
#else
        return mprotect(p,size_t(n),PROT_READ|PROT_WRITE)==0;
#endif
    }
    static void release(void* u,void* p,uint64_t n){
#ifdef GALAXY_PASS_TARGET
        self(u).error|=!galaxy360::arena::release(p,n);
#else
        self(u).error|=munmap(p,size_t(n))!=0;
#endif
    }
    static uint32_t target(void* p){
        auto& f=self(p);
        if(f.registered==2){f.error=true;return 0;}
        return ++f.registered;
    }
    static uint32_t texture(void* p,const NebulaTextureImage*){self(p).error=true;return 0;}
    static void free_texture(void* p,uint32_t id){
        auto& f=self(p);
        if(!f.finished||id<1||id>2||(f.freed_mask&(1u<<id)))f.error=true;
        else {++f.freed;f.freed_mask|=1u<<id;}
    }
    static bool valid(const NebulaFrameList& l){
        if(l.released||!l.passes||l.pass_count!=6||l.item_count)return false;
        const uint8_t kinds[]{NEBULA_PASS_CLEAR,NEBULA_PASS_COPY_FRAME,NEBULA_PASS_CLEAR,
            NEBULA_PASS_COPY_FRAME,NEBULA_PASS_CLEAR,NEBULA_PASS_SHOW};
        const uint32_t ids[]{0,1,0,2,0,0};
        const uint32_t cols[]{0,0,first_colour,0,final_colour,0};
        const uint32_t channels[]{NEBULA_CLEAR_COLOR|NEBULA_CLEAR_DEPTH,0,
            NEBULA_CLEAR_COLOR|NEBULA_CLEAR_ALPHA,0,NEBULA_CLEAR_COLOR|NEBULA_CLEAR_ALPHA,0};
        for(unsigned n=0;n<6;++n){
            const auto& p=l.passes[n];
            if(p.kind!=kinds[n]||p.target!=ids[n]||p.clear_rgba!=cols[n]||
               p.clear_channels!=channels[n]||p.layer!=NEBULA_LAYER_SCREEN||
               p.item_count||p.first_item||p.channels||p.load)return false;
        }
        return true;
    }
    static void frame(void* p,NebulaFrameList* list){
        auto& f=self(p);
        if(!list||++f.submissions!=1||f.error||f.registered!=2||!valid(*list)||!f.sink||!f.sink(f.user,*list)){
            f.error=true;
        }else f.finished=true;
        if(list)list->released=1;
    }
    static bool defaults(){
        float terms[7]{},view[6]{},scissor[4]{};
        Frame::initDefaults();
        Frame::getProjectionv(terms);
        Frame::getViewportv(view);
        Frame::getScissor(&scissor[0],&scissor[1],&scissor[2],&scissor[3]);
        constexpr float want_terms[]{1,0,1,0,-1,-2,0},want_view[]{0,0,1,1,0,1},want_scissor[]{0,0,1,1};
        return std::memcmp(terms,want_terms,sizeof terms)==0&&std::memcmp(view,want_view,sizeof view)==0&&
            std::memcmp(scissor,want_scissor,sizeof scissor)==0;
    }
    static bool target_ok(GameTexture* p){
        if(!p||!p->info()||!p->image()||p->getWidth()!=side||p->getHeight()!=side||
           p->info()->mWidth!=side||p->info()->mHeight!=side||
           p->info()->mFormat!=NEBULA_TEXTURE_LINEAR_L8||p->info()->mWrapS!=NEBULA_WRAP_CLAMP||
           p->info()->mWrapT!=NEBULA_WRAP_CLAMP)return false;
        for(unsigned i=0;i<16;++i)if(p->image()[i])return false;
        return true;
    }
    __attribute__((noinline)) bool run(Sink fn,void* context){
        if(!fn||submissions)return false;
        sink=fn;user=context;
        services.version=NEBULA_GAME_API_VERSION;services.size=sizeof services;services.user=this;
        services.heap_alloc=allocate;services.heap_realloc=reallocate;services.heap_free=deallocate;
        services.memory_reserve=reserve;services.memory_commit=commit;services.memory_release=release;
        services.option=option;services.system_setting=setting;services.texture_target=target;services.texture_register=texture;
        services.texture_free=free_texture;services.submit_frame=frame;
        if(nebula_game_attach(&services)!=NEBULA_GAME_API_VERSION||nebula_host()!=&services)return false;
        auto* root=NebulaArena::create(nullptr);if(!root)return false;
        bool good=defaults();
        auto* initial=GameTexture::createPixelTarget(side,side);
        auto* snapshot=GameTexture::createPixelTarget(side,side);
        if(!target_ok(initial)||!target_ok(snapshot)||initial->image()==snapshot->image())good=false;
        if(good){
            const auto number=Frame::number();
            GameFrame::begin();
            initial->copyFrame();
            Frame::clearFrame(first_colour,NEBULA_CLEAR_COLOR|NEBULA_CLEAR_ALPHA);
            snapshot->copyFrame();
            Frame::clearFrame(final_colour,NEBULA_CLEAR_COLOR|NEBULA_CLEAR_ALPHA);
            GameFrame::end();
            good=Frame::number()==number+1;
        }
        if(snapshot){snapshot->~GameTexture();root->free(snapshot);}
        if(initial){initial->~GameTexture();root->free(initial);}
        NebulaArena::destroy(root);
        return good&&!error&&finished&&registered==2&&freed==2&&freed_mask==6&&submissions==1;
    }
};
}
