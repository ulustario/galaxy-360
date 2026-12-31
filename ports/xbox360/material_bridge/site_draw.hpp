/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include "material_bridge.hpp"
#include <nebula_model.h>
#include <nebula_game_api.h>

namespace galaxy::x360::material {
// CPU-side boundary for actual TypedDraw::begin/sitePipeline. Deliberately
// not the general GX/TEV path or a GPU-address resolver.
struct SiteGeometry {
    const uint8_t* vertices=nullptr;
    const uint8_t* indices=nullptr;
    uint32_t stride=0,vertices_count=0,draw_count=0,first=0;
    uint32_t colour_offset=0,uv_offset=0;
};
struct SiteDraw {
    Plan material{};
    SiteGeometry geometry{};
    uint32_t state=0; // original canonical state, not the synthetic fixture's
};
inline Result site_program(const NebulaPipelineDesc& desc,Program& program) {
    // FrameList.cpp sitePipeline: both stages name native shader id << 1;
    // a low-bit 1 on VS denotes a wider site, not this rigid subset.
    if(desc.vertex!=desc.pixel)return Result::Unsupported;
    if(desc.vertex==(NEBULA_PROGRAM_SITE|(uint64_t(NEBULA_SHADER_FLAT_COLOR)<<1))) {
        program=Program::FlatColour;return Result::Ok;
    }
    if(desc.vertex==(NEBULA_PROGRAM_SITE|(uint64_t(NEBULA_SHADER_TEX_MODULATE)<<1))) {
        program=Program::TexModulate;return Result::Ok;
    }
    return Result::Unsupported;
}
// The registration argument is the actual pInputs/count passed to
// pipeline_register. Byte sizes/streams must be proven, not inferred from
// the shader name or a pointer to a GPU resource.
inline Result site_geometry(const NebulaFrameList& list,const NebulaFrameItem& item,
                            const NebulaPipelineDesc& desc,const NebulaLayoutInput* inputs,
                            size_t input_count,Program program,SiteGeometry& out) {
    out={};
    constexpr uint32_t allowed=NEBULA_ITEM_RING|NEBULA_ITEM_INDEXED|NEBULA_ITEM_ONE_MATRIX|
        NEBULA_ITEM_REFLECT_AO|NEBULA_ITEM_DISCRETE_VERTICES|NEBULA_ITEM_NO_CULL|NEBULA_ITEM_PLAIN_MESH;
    if(!(item.flags&NEBULA_ITEM_RING)||(item.flags&~allowed))return Result::Unsupported;
    if(!item.mesh||item.mesh!=desc.position_stride||item.mesh<12||item.mesh>256||
       item.ring_count==0||item.count==0||item.count%3||!list.ring_vertices||
       list.ring_vertex_bytes>SIZE_MAX||item.ring_at>list.ring_vertex_bytes||
       uint64_t(item.ring_count)*item.mesh>list.ring_vertex_bytes-item.ring_at||
       desc.input_count!=input_count||input_count>16||(input_count&&!inputs))return Result::Invalid;
    // TypedDraw only creates zero-stream site layouts. A matrix semantic
    // invalidates our single-eye-matrix assumption, even if other fields fit.
    bool colour=false,uv=false;
    for(size_t n=0;n<input_count;++n) {
        const auto& in=inputs[n];
        if(in.semantic==NEBULA_INPUT_MATRIX||in.semantic==NEBULA_INPUT_WIDEN)return Result::Unsupported;
        if(in.format>3||in.stream!=0||in.stride!=item.mesh)return Result::Invalid;
        constexpr uint32_t widths[]{12,8,4,4};
        if(in.offset<12||in.offset>item.mesh||widths[in.format]>item.mesh-in.offset)return Result::Invalid;
        if(in.semantic==NEBULA_INPUT_COLOR0) {
            if(colour||in.format!=2)return Result::Invalid;
            colour=true;out.colour_offset=in.offset;
        } else if(in.semantic==NEBULA_INPUT_COORD0) {
            if(uv||in.format!=1)return Result::Invalid;
            uv=true;out.uv_offset=in.offset;
        }
    }
    if((program==Program::TexModulate||program==Program::ScreenPicture)&&(!colour||!uv))return Result::Unsupported;
    out.vertices=static_cast<const uint8_t*>(list.ring_vertices)+item.ring_at;
    out.stride=item.mesh;out.vertices_count=item.ring_count;out.draw_count=item.count;out.first=item.first;
    if(item.flags&NEBULA_ITEM_INDEXED) {
        if(!list.ring_indices||item.first>list.ring_index_count||item.count>list.ring_index_count-item.first||
           list.ring_index_count>SIZE_MAX/4)return Result::Invalid;
        out.indices=reinterpret_cast<const uint8_t*>(list.ring_indices)+size_t(item.first)*4;
        for(uint32_t n=0;n<item.count;++n) {
            uint32_t index;std::memcpy(&index,out.indices+size_t(n)*4,4);
            if(index>=item.ring_count)return Result::Invalid;
        }
    } else if(item.first>item.ring_count||item.count>item.ring_count-item.first)return Result::Invalid;
    return Result::Ok;
}
inline Result site_draw(const NebulaFrameList& list,const NebulaFramePass& pass,uint32_t item_index,
    const NebulaPipelineDesc& desc,const NebulaLayoutInput* inputs,size_t input_count,
    const InstanceEntry& instance,RowSpan rows,const void* projection,
    const NebulaFrameTexture* texture,uint32_t texture_count,
    const VkPhysicalDeviceFeatures& features,const VkPhysicalDeviceLimits& limits,SiteDraw& out) {
    out={};
    if(pass.kind!=NEBULA_PASS_DRAW||!list.items||!list.constants||!list.views||!list.blocks||
       pass.first_item>list.item_count||pass.item_count>list.item_count-pass.first_item||
       item_index<pass.first_item||item_index-pass.first_item>=pass.item_count)return Result::Invalid;
    const auto& item=list.items[item_index];
    if(item.constants>=list.constants_count||item.view>=list.view_count||item.block>=list.block_count)return Result::Invalid;
    Program program{};
    const auto result=site_program(desc,program);
    if(result!=Result::Ok)return result;
    SiteDraw p{};
    const auto geometry=site_geometry(list,item,desc,inputs,input_count,program,p.geometry);
    if(geometry!=Result::Ok)return geometry;
    // TypedDraw::setMaterial adds (slot=NONE, vertex_rows=0, pixel_rows=N).
    // Both native stages consume these same material constants, not separate
    // vertex/pixel arrays as a generic cooked form does.
    const auto& c=list.constants[item.constants];
    if(c.slot!=NEBULA_NONE32||c.vertex_rows||c.pixel_rows!=1||c.coord_row_count)return Result::Unsupported;
    if(!c.rows)return Result::Invalid;
    if(program==Program::TexModulate&&(item.textures==0||texture_count!=1||!texture))return Result::Invalid;
    if(program==Program::FlatColour&&texture_count!=0)return Result::Unsupported;
    Row material{};std::memcpy(&material,c.rows,sizeof material);
    // Geometry validated a native site with no per-vertex matrix. The walker
    // has already selected eye row = block row + item.matrix*6. Reuse the
    // proven single-matrix UBO writer without applying the offset again.
    NebulaFrameItem single=item;
    single.flags=NEBULA_ITEM_ONE_MATRIX;
    const auto resolved=resolve(program,single,instance,rows,projection,material,texture,features,limits,p.material);
    if(resolved!=Result::Ok)return resolved;
    p.state=desc.state;out=p;
    return Result::Ok;
}
// One canonical expanded triangle stream for the emulator (native indexed
// GPU path can consume the original geometry after validation separately).
// Caller owns bounds-checked native FrameRing spans until this copy ends.
// Native scalar floats/indices are memcpy'd; Rgba8 is four explicit bytes.
inline bool expand_site(const SiteDraw& draw,Vertex* dest,size_t capacity) {
    const auto& g=draw.geometry;
    if(!dest||!g.vertices||!g.draw_count||g.draw_count>capacity)return false;
    for(uint32_t n=0;n<g.draw_count;++n) {
        uint32_t index;
        if(g.indices)std::memcpy(&index,g.indices+size_t(n)*4,4);
        else index=g.first+n;
        if(index>=g.vertices_count)return false;
        const auto* src=g.vertices+size_t(index)*g.stride;
        float xyz[3];std::memcpy(xyz,src,sizeof xyz);
        Vertex v{{xyz[0],xyz[1],xyz[2],1},{1,1,1,1},{0,0,0,0}};
        if(draw.material.program==Program::TexModulate||draw.material.program==Program::ScreenPicture) {
            const auto* c=src+g.colour_offset;
            v.colour={c[0]/255.0f,c[1]/255.0f,c[2]/255.0f,c[3]/255.0f};
            float uv[2];std::memcpy(uv,src+g.uv_offset,sizeof uv);
            v.uv={uv[0],uv[1],0,0};
        }
        if(!finite(v.position)||!finite(v.uv))return false;
        dest[n]=v;
    }
    return true;
}
}
