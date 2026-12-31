/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include "../pass_probe/pass_input.hpp"
#include "../frame_consumer/frame_consumer.hpp"
#include <Game/Util/DrawUtil.hpp>
#include <Game/System/NebulaFrameClock.hpp>
namespace galaxy::x360::material {
// Il percorso reale ScreenPreserver::draw usa questa stessa coppia di
// routine MR, ma qui il GameTexture viene da un target sintetico originale
// prima del bootstrap completo della classe ScreenPreserver.
struct ScreenPictureDraw {
    VertexBlock vertex{};
    Row pixel[5]{};
    Vertex vertices[6]{};
    SiteState state{};
    VkSamplerCreateInfo sampler{};
};
struct CaptureInput : PassInput {
    using CaptureSink=bool(*)(void*,const NebulaFrameList&,const ScreenPictureDraw&);
    CaptureSink consume=nullptr;void* consume_context=nullptr;
    NebulaPipelineDesc pipe{};NebulaLayoutInput layout[16]{};
    NebulaFrameTexture table{};unsigned pipelines=0,tables=0;
    ScreenPictureDraw draw{};
    VkPhysicalDeviceFeatures features{};VkPhysicalDeviceLimits limits{};
    static CaptureInput& capture_self(void* p){return *static_cast<CaptureInput*>(static_cast<PassInput*>(p));}
    static uint32_t pipeline(void* p,const NebulaPipelineDesc* desc,const NebulaLayoutInput* inputs){
        auto& f=capture_self(p);
        const uint64_t program=NEBULA_PROGRAM_SITE|(uint64_t(NEBULA_SHADER_J2D_PICTURE)<<1);
        if(!desc||desc->vertex!=program||desc->pixel!=program||!inputs||desc->input_count!=2||f.pipelines){
            f.error=true;return 0;
        }
        f.pipe=*desc;std::memcpy(f.layout,inputs,desc->input_count*sizeof(*inputs));return ++f.pipelines;
    }
    static uint32_t texture_table(void* p,const NebulaFrameTexture* t,uint32_t n){
        auto& f=capture_self(p);
        if(!t||n!=1||t->texture!=1||f.tables||f.registered!=1){f.error=true;return 0;}
        f.table=*t;return ++f.tables;
    }
    bool decode(const NebulaFrameList& list){
        if(list.released||!list.passes||list.pass_count!=6||list.item_count!=1||!list.items||
           !list.views||!list.blocks||!list.constants||pipelines!=1||tables!=1){std::printf("CAPTURE decode line=%d\n",__LINE__);return false;}
        const uint8_t kinds[]{NEBULA_PASS_CLEAR,NEBULA_PASS_CLEAR,NEBULA_PASS_COPY_FRAME,
            NEBULA_PASS_CLEAR,NEBULA_PASS_DRAW,NEBULA_PASS_SHOW};
        const uint32_t colors[]{0,first_colour,0,final_colour,0,0};
        const uint32_t mask[]{NEBULA_CLEAR_COLOR|NEBULA_CLEAR_DEPTH,NEBULA_CLEAR_COLOR|NEBULA_CLEAR_ALPHA,0,
            NEBULA_CLEAR_COLOR|NEBULA_CLEAR_ALPHA,0,0};
        for(unsigned n=0;n<6;++n){
            const auto& p=list.passes[n];
            if(p.kind!=kinds[n]||p.target!=(n==2?1u:0u)||p.clear_rgba!=colors[n]||p.clear_channels!=mask[n]||
               p.layer!=NEBULA_LAYER_SCREEN||p.item_count!=(n==4?1u:0u)||p.first_item||p.load||p.channels){std::printf("CAPTURE decode line=%d\n",__LINE__);return false;}
        }
        const auto& item=list.items[0];
        if(item.pipeline!=1||item.textures!=1||item.block>=list.block_count||item.view>=list.view_count||
           item.constants>=list.constants_count){std::printf("CAPTURE decode line=%d\n",__LINE__);return false;}
        const auto& b=list.blocks[item.block];
        if(b.joint_count!=1||b.model||b.flags!=NEBULA_BLOCK_EYE_SPACE||b.camera!=NEBULA_NONE32||
           b.calc_mode!=1||b.normals_from!=NEBULA_NONE32||item.matrix||!b.joints||!b.scale_flags||!(b.scale_flags[0]&1)){std::printf("CAPTURE decode line=%d\n",__LINE__);return false;}
        const auto& v=list.views[item.view];
        constexpr float u=float(NEBULA_FRAME_UNITS);
        const float viewport[6]{0,0,u,u,0,1},scissor[4]{0,0,u,u};
        if(std::memcmp(v.viewport,viewport,sizeof viewport)||std::memcmp(v.scissor,scissor,sizeof scissor)||
           !frame_site_projection(v,draw.vertex.projection)){std::printf("CAPTURE decode line=%d\n",__LINE__);return false;}
        std::memcpy(draw.vertex.eye,b.joints,sizeof draw.vertex.eye);
        const auto& c=list.constants[item.constants];
        if(c.slot!=NEBULA_NONE32||c.vertex_rows||c.pixel_rows!=5||c.coord_row_count||!c.rows){std::printf("CAPTURE decode line=%d\n",__LINE__);return false;}
        std::memcpy(draw.pixel,c.rows,sizeof draw.pixel);
        // Verifica il sottinsieme J2D_PICTURE count=1 e maschera alpha0.
        const Row expected[5]{{0,0,0,0},{0,0,0,0},{0,0,0,0},{1,1,1,1},{1,0,0,0}};
        if(std::memcmp(draw.pixel,expected,sizeof expected)){std::printf("CAPTURE decode line=%d\n",__LINE__);return false;}
        SiteDraw geo{};geo.material.program=Program::ScreenPicture;
        // Riutilizzo esclusivamente il decoder del layout VertexPCT;
        // shader e cinque righe J2D rimangono un programma distinto.
        if(site_geometry(list,item,pipe,layout,pipe.input_count,Program::ScreenPicture,geo.geometry)!=Result::Ok||
           geo.geometry.draw_count!=6||geo.geometry.vertices_count!=4||
           !expand_site(geo,draw.vertices,6)){std::printf("CAPTURE decode line=%d\n",__LINE__);return false;}
        if(sampler_plan(table,features,limits,draw.sampler)!=Result::Ok){std::printf("CAPTURE decode line=%d\n",__LINE__);return false;}
        StateContext state_context{};state_context.colour_format=VK_FORMAT_B8G8R8A8_UNORM;state_context.depth_format=VK_FORMAT_D24_UNORM_S8_UINT;
        if(site_state(pipe.state,state_context,draw.state)!=StateResult::Ok){std::printf("CAPTURE decode line=%d\n",__LINE__);return false;}
        return draw.state.colour.blendEnable&&draw.state.colour.srcColorBlendFactor==VK_BLEND_FACTOR_SRC_ALPHA&&
            draw.state.colour.dstColorBlendFactor==VK_BLEND_FACTOR_ONE_MINUS_SRC_ALPHA&&!draw.state.depth.depthTestEnable&&
            draw.sampler.minFilter==VK_FILTER_LINEAR&&draw.sampler.magFilter==VK_FILTER_LINEAR;
    }
    static void frame(void* p,NebulaFrameList* list){
        auto& f=capture_self(p);
        if(!list||++f.submissions!=1||f.error||f.registered!=1||!f.decode(*list)||!f.consume||
           !f.consume(f.consume_context,*list,f.draw))f.error=true;
        else f.finished=true;
        if(list)list->released=1;
    }
    bool run_capture(CaptureSink fn,void* context,const VkPhysicalDeviceFeatures& device_features,const VkPhysicalDeviceLimits& device_limits){
        if(!fn||submissions)return false;
        consume=fn;consume_context=context;features=device_features;limits=device_limits;
        services.version=NEBULA_GAME_API_VERSION;services.size=sizeof services;services.user=static_cast<PassInput*>(this);
        services.heap_alloc=allocate;services.heap_realloc=reallocate;services.heap_free=deallocate;
        services.memory_reserve=reserve;services.memory_commit=commit;services.memory_release=release;
        services.option=option;services.system_setting=setting;services.texture_target=target;services.texture_register=texture;
        services.texture_free=free_texture;services.pipeline_register=pipeline;services.texture_table=texture_table;services.submit_frame=frame;
        if(nebula_game_attach(&services)!=NEBULA_GAME_API_VERSION||nebula_host()!=&services)return false;
        auto* root=NebulaArena::create(nullptr);if(!root)return false;
        bool good=defaults();
        auto* snapshot=GameTexture::createTarget(1.f,1.f);
        if(!snapshot||!snapshot->info()||snapshot->getWidth()!=640||snapshot->getHeight()!=456||
           snapshot->shareAcross()!=1||snapshot->shareDown()!=1||snapshot->info()->mTransparency)good=false;
        if(good){
            const auto n=Frame::number();
            GameFrame::begin();
            Frame::clearFrame(first_colour,NEBULA_CLEAR_COLOR|NEBULA_CLEAR_ALPHA);
            snapshot->copyFrame();
            Frame::clearFrame(final_colour,NEBULA_CLEAR_COLOR|NEBULA_CLEAR_ALPHA);
            // Stesse chiamate del vero ScreenPreserver::draw.
            MR::setupScreen2D();
            GameTexture picture(snapshot->info());
            if(picture.image()!=snapshot->image())good=false;
            MR::drawScreenPicture(picture);
            GameFrame::end();
            good=good&&Frame::number()==n+1;
        }
        if(snapshot){snapshot->~GameTexture();root->free(snapshot);}
        NebulaArena::destroy(root);
        return good&&!error&&finished&&registered==1&&freed==1&&freed_mask==2&&pipelines==1&&tables==1&&submissions==1;
    }
};
}
