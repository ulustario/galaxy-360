/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include <nebula_frame_list.h>
#include <nebula_model.h>
#include <cmath>
#include <cstring>
#include <cstdint>
namespace galaxy360::picture_draw {
struct Row {float x,y,z,w;};
struct Vertex {Row position,colour,uv;};
struct Draw {Row projection[4],eye[3],vertex_rows[2],pixel_rows[2];Vertex vertices[6];uint32_t state;};
struct Frame {Draw draws[2];uint32_t clear;};
inline bool finite(Row r){return std::isfinite(r.x)&&std::isfinite(r.y)&&std::isfinite(r.z)&&std::isfinite(r.w);}
inline bool projection(const NebulaFrameView& view,Row (&p)[4]){
    const float* t=view.terms;constexpr float far_eps=1.f-1e-7f;if(view.orthographic!=1)return false;
    for(unsigned n=0;n<6;++n)if(!std::isfinite(t[n]))return false;
    p[0]={t[0],0,0,t[1]};p[1]={0,t[2],0,t[3]};p[2]={0,0,-t[4]*far_eps,-t[5]*far_eps};p[3]={0,0,0,1};return true;
}
inline bool pipeline(const NebulaPipelineDesc& d,const NebulaLayoutInput* l,unsigned form){
    constexpr uint64_t vs[]{0x6a6515b720571d3dull,0x1d68dfd5b18dffb7ull},ps[]{0x7230324e0d89e0a6ull,0xf6590e19fef03d5dull};
    if(form>1||d.vertex!=vs[form]||d.pixel!=ps[form]||d.position_stride!=28||d.input_count!=1+form||d.state!=0x00020151||!l)return false;
    const auto& uv=l[form];if(uv.semantic!=NEBULA_INPUT_COORD0||uv.stream||uv.format!=1||uv.offset!=20||uv.stride!=28)return false;
    if(form){auto& c=l[0];if(c.semantic!=NEBULA_INPUT_COLOR0||c.stream||c.format!=2||c.offset!=12||c.stride!=28)return false;}
    return true;
}
inline bool table(const NebulaFrameTexture& t,uint32_t id){return t.texture==id&&!t.wrap_s&&!t.wrap_t&&t.min_linear==1&&t.mag_linear==1&&!t.mip_filter&&!t.anisotropy&&t.min_lod==0&&t.max_lod==0&&t.lod_bias==0;}
inline bool decode(const NebulaFrameList& list,const NebulaPipelineDesc (&pipe)[2],const NebulaLayoutInput (&layout)[2][4],const NebulaFrameTexture (&tables)[2],uint32_t texture,Frame& out){
    Frame q{};
    if(list.released||!list.passes||!list.items||!list.blocks||!list.views||!list.constants||!list.ring_vertices||!list.ring_indices||list.pass_count!=4||list.item_count!=2||list.instance_row_count||list.ring_vertex_bytes!=224||list.ring_index_count!=12)return false;
    const uint8_t kinds[]{NEBULA_PASS_CLEAR,NEBULA_PASS_CLEAR,NEBULA_PASS_DRAW,NEBULA_PASS_SHOW};
    const uint32_t mask[]{NEBULA_CLEAR_COLOR|NEBULA_CLEAR_DEPTH,NEBULA_CLEAR_COLOR|NEBULA_CLEAR_ALPHA,0,0};
    for(unsigned i=0;i<4;++i){auto& p=list.passes[i];if(p.kind!=kinds[i]||p.target||p.layer!=NEBULA_LAYER_SCREEN||p.first_item||p.item_count!=(i==2?2u:0u)||p.clear_channels!=mask[i]||p.load||p.channels)return false;}
    if(list.passes[0].clear_rgba!=0||list.passes[1].clear_rgba!=0x193b75ff)return false;
    q.clear=list.passes[1].clear_rgba;
    for(unsigned i=0;i<2;++i){const auto& item=list.items[i];auto& d=q.draws[i];
        if(!pipeline(pipe[i],layout[i],i)||!table(tables[i],texture)||item.pipeline!=i+1||item.textures!=i+1||item.flags!=(NEBULA_ITEM_RING|NEBULA_ITEM_INDEXED)||item.mesh!=28||item.ring_at!=i*112||item.ring_count!=4||item.first!=i*6||item.count!=6||item.matrix||item.block>=list.block_count||item.view>=list.view_count||item.constants>=list.constants_count||item.light_set!=NEBULA_NONE32)return false;
        const auto& b=list.blocks[item.block];if(b.flags!=NEBULA_BLOCK_EYE_SPACE||b.joint_count!=1||b.model||b.calc_mode!=1||b.camera!=NEBULA_NONE32||b.normals_from!=NEBULA_NONE32||!b.joints||!b.scale_flags||!(b.scale_flags[0]&1))return false;
        // Actual stock single eye-space block selected by original draw. No
        // additional matrix index or model/camera multiplication here.
        std::memcpy(d.eye,b.joints,sizeof d.eye);for(auto row:d.eye)if(!finite(row))return false;
        const auto& v=list.views[item.view];constexpr float u=float(NEBULA_FRAME_UNITS);const float viewport[6]{0,0,u,u,0,1},scissor[4]{0,0,u,u};
        if(std::memcmp(v.viewport,viewport,sizeof viewport)||std::memcmp(v.scissor,scissor,sizeof scissor)||!projection(v,d.projection))return false;
        const auto& c=list.constants[item.constants];if(c.slot!=NEBULA_NONE32||c.vertex_rows!=2||c.pixel_rows!=2||c.coord_row_count!=1||!c.coord_rows||c.coord_rows[0]!=0||!c.rows)return false;
        std::memcpy(d.vertex_rows,c.rows,sizeof d.vertex_rows);std::memcpy(d.pixel_rows,c.rows+2,sizeof d.pixel_rows);
        for(auto row:d.vertex_rows)if(!finite(row))return false;
        for(auto row:d.pixel_rows)if(!finite(row))return false;
        const uint32_t want[]{0,1,2,0,2,3};
        for(unsigned j=0;j<6;++j){auto idx=list.ring_indices[item.first+j];if(idx!=want[j])return false;
            const auto* p=static_cast<const uint8_t*>(list.ring_vertices)+item.ring_at+idx*28;float xyz[3],uv[2];uint32_t mat;
            std::memcpy(xyz,p,12);std::memcpy(&mat,p+16,4);std::memcpy(uv,p+20,8);if(mat!=0)return false; // every real vertex matrix must be 0
            auto& outv=d.vertices[j];outv.position={xyz[0],xyz[1],xyz[2],1};outv.colour={p[12]/255.f,p[13]/255.f,p[14]/255.f,p[15]/255.f};outv.uv={uv[0],uv[1],0,0};
            if(!finite(outv.position)||!finite(outv.colour)||!finite(outv.uv))return false;
        }
        d.state=pipe[i].state;
    }
    out=q;return true;
}
}
