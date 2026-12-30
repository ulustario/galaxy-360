/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include "../site_state.hpp"
namespace galaxy::x360::material {
// First stock synchronous frame boundary, only one screen draw pass and
// rigid already-eye-space sites. Registry owns descriptors/layout arrays;
// caller keeps texture IDs alive until the synchronous sink completes.
struct FrameSiteRegistry {
    struct Pipeline { NebulaPipelineDesc desc{}; NebulaLayoutInput layout[16]{}; };
    struct Table { NebulaFrameTexture texture{}; };
    Pipeline pipelines[8]{};
    Table tables[8]{};
    uint32_t pipeline_count=0, table_count=0;
    uint32_t register_pipeline(const NebulaPipelineDesc* desc,const NebulaLayoutInput* inputs) {
        if(!desc||desc->input_count>16||(desc->input_count&&!inputs)||pipeline_count==8)return 0;
        Program p{};
        if(site_program(*desc,p)!=Result::Ok)return 0;
        auto& dst=pipelines[pipeline_count];
        dst.desc=*desc;
        if(desc->input_count)std::memcpy(dst.layout,inputs,desc->input_count*sizeof(*inputs));
        return ++pipeline_count;
    }
    uint32_t register_table(const NebulaFrameTexture* t,uint32_t count) {
        if(count!=1||!t||!t->texture||table_count==8)return 0;
        tables[table_count].texture=*t;return ++table_count;
    }
};
// Projection is the stock t=1, no temporal jitter path in pinned Nebula
// runtime/src/render/core/draw_walker.cpp RenderCore::walk_view, lines 419-437.
inline bool frame_site_projection(const NebulaFrameView& view,Row (&p)[4]) {
    const float* t=view.terms;constexpr float far_eps=1.0f-1e-7f;
    if(view.orthographic>1)return false;
    for(unsigned n=0;n<6;++n)if(!std::isfinite(t[n]))return false;
    p[0]={t[0],0,view.orthographic?0:t[1],view.orthographic?t[1]:0};
    p[1]={0,t[2],view.orthographic?0:t[3],view.orthographic?t[3]:0};
    p[2]={0,0,-t[4]*far_eps,-t[5]*far_eps};
    p[3]={0,0,view.orthographic?0.f:-1.f,view.orthographic?1.f:0.f};
    return true;
}
inline Result prepare_frame_site(const NebulaFrameList& list,uint32_t n,const FrameSiteRegistry& registry,
    const VkPhysicalDeviceFeatures& f,const VkPhysicalDeviceLimits& l, const StateContext& ctx,
    SiteDraw& draw,SiteState& state) {
    // All geometry remains borrowed only until host sets released. This
    // helper never marks a frame released or claims a GPU submission.
    if(list.released||!list.passes||!list.items||list.pass_count!=1||n>=list.item_count)return Result::Invalid;
    const auto& pass=list.passes[0];
    if(pass.kind!=NEBULA_PASS_DRAW||pass.target||pass.layer!=NEBULA_LAYER_SCREEN||
       pass.load||pass.clear_channels||pass.first_item||pass.item_count!=list.item_count)
        return Result::Unsupported;
    const auto& item=list.items[n];
    if(!item.pipeline||item.pipeline>registry.pipeline_count||item.block>=list.block_count||
       item.view>=list.view_count||!list.blocks||!list.views)return Result::Invalid;
    const auto& b=list.blocks[item.block];
    // Exactly actual TypedDraw::eyeSpace block, no cooked model/draw matrices,
    // no world/camera composition, no scaled normal or linked prior block.
    if(b.joint_count!=1||b.model||b.flags!=NEBULA_BLOCK_EYE_SPACE||
       b.camera!=NEBULA_NONE32||b.calc_mode!=1||b.normals_from!=NEBULA_NONE32||
       item.matrix||!b.joints||!b.scale_flags||!(b.scale_flags[0]&1))return Result::Unsupported;
    const auto& view=list.views[item.view];
    // Current gate only the complete normalized screen view, no subviewport.
    constexpr float u=float(NEBULA_FRAME_UNITS);
    const float viewport[6]{0,0,u,u,0,1},scissor[4]{0,0,u,u};
    if(std::memcmp(view.viewport,viewport,sizeof viewport)||std::memcmp(view.scissor,scissor,sizeof scissor))
        return Result::Unsupported;
    Row p[4]{},rows[6]{};
    if(!frame_site_projection(view,p))return Result::Invalid;
    std::memcpy(rows,b.joints,3*sizeof(Row));
    for(unsigned i=0;i<3;++i)rows[i+3]=rows[i];
    const auto& pipe=registry.pipelines[item.pipeline-1];
    if(item.textures>registry.table_count)return Result::Invalid;
    const auto* t=item.textures?&registry.tables[item.textures-1].texture:nullptr;
    // Build copies UBO, sampler and state; expand_site synchronously copies
    // borrowed ring bytes before caller may release the frame.
    auto r=site_draw(list,pass,n,pipe.desc,pipe.layout,pipe.desc.input_count,
        {0,0,0,0},{rows,6,0},p,t,t?1u:0u,f,l,draw);
    if(r!=Result::Ok)return r;
    switch(site_state(draw.state,ctx,state)) {
        case StateResult::Ok:return Result::Ok;
        case StateResult::Invalid:return Result::Invalid;
        default:return Result::Unsupported;
    }
}
}
