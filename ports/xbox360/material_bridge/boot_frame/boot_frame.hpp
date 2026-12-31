/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include "frame_consumer.hpp"
namespace galaxy::x360::material {
// Solo il frame realmente emesso da BootScene nello stato di attesa.
struct BootFrame {
    enum { side=64 };
    struct Verified { SiteDraw site{};SiteState state{};Vertex vertices[6]{};uint32_t clear_rgba=0;uint8_t clear_channels=0,depth_channels=0; };
    static bool eq(float a,float b){return std::isfinite(a)&&std::fabs(a-b)<0.000002f;}
    static bool decode(const NebulaFrameList& list,const FrameSiteRegistry& registry,const VkPhysicalDeviceFeatures& f,const VkPhysicalDeviceLimits& l,Verified& out){
        if(list.released||!list.passes||!list.items||!list.views||!list.blocks||!list.constants||!list.ring_vertices||!list.ring_indices||
           list.pass_count!=4||list.item_count!=1||list.view_count!=1||list.block_count!=1||list.constants_count!=1||
           list.ring_vertex_bytes!=48||list.ring_index_count!=6||list.instance_row_count||registry.pipeline_count!=1||registry.table_count)return false;
        constexpr uint8_t kinds[]{NEBULA_PASS_CLEAR,NEBULA_PASS_DRAW,NEBULA_PASS_CLEAR,NEBULA_PASS_SHOW};
        constexpr uint8_t channels[]{NEBULA_CLEAR_COLOR|NEBULA_CLEAR_DEPTH,0,NEBULA_CLEAR_DEPTH,0};
        for(unsigned n=0;n<4;++n){const auto& p=list.passes[n];if(p.kind!=kinds[n]||p.clear_channels!=channels[n]||p.target||p.layer!=NEBULA_LAYER_SCREEN||p.first_item||p.item_count!=(n==1)||p.clear_rgba||p.load||p.channels)return false;}
        const auto& it=list.items[0];const auto& pipeline=registry.pipelines[0].desc;
        if(it.pipeline!=1||it.mesh!=12||it.ring_at||it.ring_count!=4||it.count!=6||it.first||it.flags!=(NEBULA_ITEM_RING|NEBULA_ITEM_INDEXED)||it.matrix||it.constants||it.textures||it.view||it.block||
           pipeline.vertex!=0x8000000000000008ull||pipeline.pixel!=pipeline.vertex||pipeline.state!=0x00020151||pipeline.input_count||pipeline.position_stride!=12)return false;
        const auto& v=list.views[0];constexpr float terms[]{2.f/832.f,-1.f,-2.f/456.f,1.f,-.5f,-.5f};
        if(!v.orthographic)return false;
        for(unsigned i=0;i<6;++i)if(!eq(v.terms[i],terms[i]))return false;
        constexpr uint32_t indices[]{0,1,2,0,2,3};if(std::memcmp(indices,list.ring_indices,sizeof indices))return false;
        constexpr float pts[4][3]{{0,0,0},{832,0,0},{832,456,0},{0,456,0}};if(std::memcmp(pts,list.ring_vertices,sizeof pts))return false;
        const auto& constants=list.constants[0];constexpr Row black{0,0,0,1};if(!constants.rows||constants.slot!=NEBULA_NONE32||constants.vertex_rows||constants.pixel_rows!=1||constants.coord_row_count||std::memcmp(constants.rows,&black,sizeof black))return false;
        // La vista di solo DRAW non inventa un pass: punta alla seconda voce
        // della lista stock integralmente validata sopra.
        NebulaFrameList drawList=list;drawList.passes=list.passes+1;drawList.pass_count=1;
        StateContext ctx{};ctx.colour_format=VK_FORMAT_B8G8R8A8_UNORM;ctx.depth_format=VK_FORMAT_D24_UNORM_S8_UINT;
        Verified p{};if(prepare_frame_site(drawList,0,registry,f,l,ctx,p.site,p.state)!=Result::Ok||p.site.material.program!=Program::FlatColour||!expand_site(p.site,p.vertices,6))return false;
        constexpr Row eye[3]{{1,0,0,0},{0,1,0,0},{0,0,1,0}};if(std::memcmp(p.site.material.vertex.eye,eye,sizeof eye)||std::memcmp(&p.site.material.vertex.constants,&black,sizeof black)||p.state.colour.colorWriteMask!=(VK_COLOR_COMPONENT_R_BIT|VK_COLOR_COMPONENT_G_BIT|VK_COLOR_COMPONENT_B_BIT))return false;
        p.site.geometry.vertices=nullptr;p.site.geometry.indices=nullptr;p.clear_rgba=list.passes[0].clear_rgba;p.clear_channels=list.passes[0].clear_channels;p.depth_channels=list.passes[2].clear_channels;out=p;return true;
    }
};
}
