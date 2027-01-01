/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include <nebula_game_api.h>
#include <nebula_cooked_texture.h>
#include "../material_bridge/nlyt_draw/picture_frame.hpp"
namespace galaxy360::ui_gpu {
using namespace picture_draw;
struct WindowFrame { Draw draws[5]; };
inline bool decode(const NebulaFrameList& list,const NebulaPipelineDesc& pipe,const NebulaLayoutInput& layout,const NebulaFrameTexture (&tables)[2],const NebulaTextureImage& image,WindowFrame& output) {
    WindowFrame q{};
    if(list.released||!list.passes||!list.items||!list.blocks||!list.views||!list.constants||!list.ring_vertices||!list.ring_indices||list.pass_count!=3||list.item_count!=5||list.instance_row_count||list.ring_vertex_bytes!=560||list.ring_index_count!=30||!image.bytes||image.width!=3||image.height!=2||image.size!=88||image.levels!=1||image.format!=NEBULA_TEXTURE_IMAGE)return false;
    if(!pipeline(pipe,&layout,0)||!table(tables[0],1)||!table(tables[1],1))return false;
    constexpr uint8_t kinds[]{NEBULA_PASS_CLEAR,NEBULA_PASS_DRAW,NEBULA_PASS_SHOW};
    for(unsigned i=0;i<3;++i){const auto& p=list.passes[i];if(p.kind!=kinds[i]||p.target||p.layer!=NEBULA_LAYER_SCREEN||p.first_item||p.item_count!=(i==1?5u:0u)||p.clear_channels!=(i==0?(NEBULA_CLEAR_COLOR|NEBULA_CLEAR_DEPTH):0u)||p.load||p.channels||p.clear_rgba)return false;}
    for(unsigned i=0;i<5;++i){const auto& item=list.items[i];auto& d=q.draws[i];
        if(item.pipeline!=1||item.textures!=(i?2u:1u)||item.flags!=(NEBULA_ITEM_RING|NEBULA_ITEM_INDEXED)||item.mesh!=28||item.ring_at!=i*112||item.ring_count!=4||item.first!=i*6||item.count!=6||item.matrix||item.block>=list.block_count||item.view>=list.view_count||item.constants>=list.constants_count||item.light_set!=NEBULA_NONE32)return false;
        const auto& b=list.blocks[item.block];if(b.flags!=NEBULA_BLOCK_EYE_SPACE||b.joint_count!=1||b.model||b.calc_mode!=1||b.camera!=NEBULA_NONE32||b.normals_from!=NEBULA_NONE32||!b.joints||!b.scale_flags||!(b.scale_flags[0]&1))return false;
        std::memcpy(d.eye,b.joints,sizeof d.eye);for(auto row:d.eye)if(!finite(row))return false;
        const auto& v=list.views[item.view];constexpr float u=float(NEBULA_FRAME_UNITS);const float viewport[6]{0,0,u,u,0,1},scissor[4]{0,0,u,u};
        if(std::memcmp(v.viewport,viewport,sizeof viewport)||std::memcmp(v.scissor,scissor,sizeof scissor)||!projection(v,d.projection))return false;
        const auto& c=list.constants[item.constants];if(c.slot!=NEBULA_NONE32||c.vertex_rows!=2||c.pixel_rows!=2||c.coord_row_count!=1||!c.coord_rows||c.coord_rows[0]!=0||!c.rows)return false;
        std::memcpy(d.vertex_rows,c.rows,sizeof d.vertex_rows);std::memcpy(d.pixel_rows,c.rows+2,sizeof d.pixel_rows);
        for(auto row:d.vertex_rows)if(!finite(row))return false;
        for(auto row:d.pixel_rows)if(!finite(row))return false;
        constexpr uint32_t want[]{0,1,2,0,2,3};
        for(unsigned j=0;j<6;++j){const auto idx=list.ring_indices[item.first+j];if(idx!=want[j])return false;
            const auto* p=static_cast<const uint8_t*>(list.ring_vertices)+item.ring_at+idx*28;float xyz[3],uv[2];uint32_t mat;
            std::memcpy(xyz,p,12);std::memcpy(&mat,p+16,4);std::memcpy(uv,p+20,8);if(mat!=0)return false;
            auto& out=d.vertices[j];out.position={xyz[0],xyz[1],xyz[2],1};out.colour={p[12]/255.f,p[13]/255.f,p[14]/255.f,p[15]/255.f};out.uv={uv[0],uv[1],0,0};
            if(!finite(out.position)||!finite(out.colour)||!finite(out.uv))return false;
        }
        d.state=pipe.state;
        // Descriptor sharing is allowed only after the actual constants and matrices
        // for every original draw match exactly. Geometry still has five draws.
        if(i&&(std::memcmp(d.eye,q.draws[0].eye,sizeof d.eye)||std::memcmp(d.projection,q.draws[0].projection,sizeof d.projection)||std::memcmp(d.vertex_rows,q.draws[0].vertex_rows,sizeof d.vertex_rows)||std::memcmp(d.pixel_rows,q.draws[0].pixel_rows,sizeof d.pixel_rows)))return false;
    }
    output=q;return true;
}
}
