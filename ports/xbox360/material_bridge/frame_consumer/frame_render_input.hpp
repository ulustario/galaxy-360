/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include "frame_consumer.hpp"
#include <Game/Render/TypedDraw.hpp>
#include <Game/Render/RenderTexture.hpp>
#include <nebula_cooked_texture.h>
#include <nebula_module.h>
#include <cstdlib>
namespace galaxy::x360::material {
struct RealFrameInput {
    struct Draw { SiteDraw site{}; SiteState state{}; Vertex vertices[6]{}; };
    using Sink=bool(*)(void*,const RealFrameInput&);
    FrameSiteRegistry registry{};
    Draw draws[4]{};
    uint8_t texels[64]{};
    NebulaHostServices services{};
    VkPhysicalDeviceFeatures features{};
    VkPhysicalDeviceLimits limits{};
    uint32_t texture=0,registrations=0,submissions=0,draw_count=0,freed=0;
    bool complete=false,error=false;
    Sink sink=nullptr;
    void* sink_user=nullptr;
    static RealFrameInput& self(void* p){return *static_cast<RealFrameInput*>(p);}
    static void* heap_alloc(void*,size_t n){return std::malloc(n);}
    static void* heap_realloc(void*,void* p,size_t n){return std::realloc(p,n);}
    static void heap_free(void*,void* p){std::free(p);}
    static uint32_t option(void*,uint32_t){return 0;}
    static uint32_t register_pipeline(void* p,const NebulaPipelineDesc* desc,const NebulaLayoutInput* layout) {
        auto& f=self(p);uint32_t id=f.registry.register_pipeline(desc,layout);
        f.error|=!id;return id;
    }
    static uint32_t texture_register(void* p,const NebulaTextureImage* image) {
        auto& f=self(p);
        if(!image||!image->bytes||image->size!=sizeof f.texels||image->width!=4||image->height!=4||
           image->levels!=1||image->format!=NEBULA_TEXTURE_LINEAR_RGBA8||f.texture){
            f.error=true;return 0;
        }
        // Original runtime texture bytes are RGBA; this fixture's real
        // sampled VkImage uses BGRA8, so copy explicit channel bytes.
        const auto* src=static_cast<const uint8_t*>(image->bytes);
        for(unsigned n=0;n<16;++n) {
            f.texels[n*4]=src[n*4+2];f.texels[n*4+1]=src[n*4+1];
            f.texels[n*4+2]=src[n*4];f.texels[n*4+3]=src[n*4+3];
        }
        ++f.registrations;return f.texture=1;
    }
    static void texture_free(void* p,uint32_t id) {
        auto& f=self(p);
        if(!f.complete||id!=f.texture||!id)f.error=true;
        else {f.texture=0;++f.freed;}
    }
    static uint32_t texture_table(void* p,const NebulaFrameTexture* t,uint32_t count) {
        auto& f=self(p);
        if(!t||count!=1||!f.texture||t->texture!=f.texture){f.error=true;return 0;}
        auto id=f.registry.register_table(t,count);f.error|=!id;return id;
    }
    static void submit_frame(void* p,NebulaFrameList* list) {
        auto& f=self(p);
        if(f.error||++f.submissions!=1||!list||list->released||list->item_count!=4){f.error=true;return;}
        StateContext ctx{};
        ctx.colour_format=VK_FORMAT_B8G8R8A8_UNORM;ctx.depth_format=VK_FORMAT_D24_UNORM_S8_UINT;
        for(uint32_t n=0;n<4;++n) {
            auto& d=f.draws[n];
            if(prepare_frame_site(*list,n,f.registry,f.features,f.limits,ctx,d.site,d.state)!=Result::Ok||
               d.site.geometry.draw_count!=6||!expand_site(d.site,d.vertices,6)){
                f.error=true;return;
            }
            // Ring bytes are borrowed. Remove pointers before sink; copied
            // vertices and UBOs are sufficient, descriptor IDs remain valid.
            d.site.geometry.vertices=nullptr;d.site.geometry.indices=nullptr;
            ++f.draw_count;
        }
        if(!f.sink||!f.sink(f.sink_user,f)){f.error=true;return;}
        // Sink has completed all GPU work (or an explicitly CPU-only host
        // validation). Frame storage can now be reused by original engine.
        list->released=1;f.complete=true;
    }
    bool run(Sink fn,void* user,const VkPhysicalDeviceFeatures& device_features,const VkPhysicalDeviceLimits& device_limits) {
        if(submissions||texture||!fn)return false;
        sink=fn;sink_user=user;features=device_features;limits=device_limits;
        services.version=NEBULA_GAME_API_VERSION;services.size=sizeof services;services.user=this;
        services.heap_alloc=heap_alloc;services.heap_realloc=heap_realloc;services.heap_free=heap_free;
        services.option=option;services.pipeline_register=register_pipeline;
        services.texture_register=texture_register;services.texture_free=texture_free;
        services.texture_table=texture_table;services.submit_frame=submit_frame;
        if(nebula_game_attach(&services)!=NEBULA_GAME_API_VERSION||nebula_host()!=&services)return false;
        uint8_t rgba[64]{};
        for(unsigned y=0;y<4;++y)for(unsigned x=0;x<4;++x) {
            auto* p=rgba+4*(y*4+x);
            p[0]=x<2||y>=2?255:0;p[1]=y<2||x>=2?255:0;
            p[2]=x<2&&y<2?255:0;p[3]=x>=2&&y<2?0:255;
        }
        // Real original texture registration path, then idOf through
        // SiteTextures::toFrame. No synthetic ABI record masquerades as game output.
        const uint32_t registered=RenderTexture::linear(rgba,NEBULA_TEXTURE_LINEAR_RGBA8,4,4,1);
        if(registered!=texture||texture!=1||error)return false;
        SiteTexture tex{};SiteTextures::init(&tex,rgba,4,4,0,0);
        SiteTextures::setFilter(&tex,NEBULA_FILTER_NEAREST,NEBULA_FILTER_NEAREST,0,0,0,false,1);
        Frame::begin();Frame::initDefaults();
        const float terms[7]{1,1,0,1,0,-1,0};Frame::setProjectionv(terms);
        struct Rect {unsigned x,y,w,h;float z;};
        constexpr Rect rects[]{{8,8,16,16,.8f},{8,8,16,16,.3f},{32,8,24,24,.6f},{32,40,24,16,.6f}};
        for(unsigned n=0;n<4;++n) {
            const auto& r=rects[n];
            // Use an unscaled eye matrix, with rectangle size in the native
            // original ring coordinates (not an invented synthetic UBO).
            const float eye[3][4]{{1,0,0,(2.f*r.x+r.w)/64-1},{0,1,0,1-(2.f*r.y+r.h)/64},{0,0,1,r.z}};
            const float w=float(r.w)/64,h=float(r.h)/64;
            SiteMaterial m(n<2?NEBULA_SHADER_FLAT_COLOR:NEBULA_SHADER_TEX_MODULATE,
                n==3?SiteMaterial::BLEND_ALPHA:SiteMaterial::BLEND_OPAQUE,NEBULA_COMPARE_LEQUAL,n!=3,NEBULA_CULL_NONE);
            if(n<2)m.setColor(0,n==0?255:0,n==1?255:0,0,255);
            else {
                // PPC u32 and the legacy implicit float-pointer conversions
                // otherwise leave built-in operator[](int) in the overload set.
                m.constants.operator[](u32{0})=n==3?.5f:1.f;
                m.constants.operator[](u32{1})=n==3?1.f:0.f;
                m.setTexture(0,tex);
            }
            auto draw=TypedDraw::eyeSpace(m,eye);
            if(n<2) {
                auto* v=draw.vertices<VertexP>(NEBULA_PRIMITIVE_QUADS,4);
                v[0]={-w,h,0};v[1]={-w,-h,0};v[2]={w,-h,0};v[3]={w,h,0};
            } else {
                const Rgba8 c(255,128,255,255);
                auto* v=draw.vertices<VertexPCT>(NEBULA_PRIMITIVE_QUADS,4);
                v[0]={-w,h,0,c,0,0};v[1]={-w,-h,0,c,0,1};
                v[2]={w,-h,0,c,1,1};v[3]={w,h,0,c,1,0};
            }
        }
        Frame::end();
        if(!complete||error||draw_count!=4||registrations!=1||registry.pipeline_count!=3||registry.table_count!=2)
            return false;
        // Real original texture lifetime callback, only after completed sink.
        RenderTexture::forget(reinterpret_cast<uintptr_t>(rgba),reinterpret_cast<uintptr_t>(rgba)+sizeof rgba);
        return !error&&freed==1&&!texture;
    }
};
}
