/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include "../frame_consumer/frame_consumer.hpp"
#include <nebula_cooked_texture.h>
#include <nebula_game_api.h>
namespace galaxy::x360::material {
// Espansione fedele delle istanze originali: niente indici DMA o storage buffer.
// Mantiene coordinate, quattro colori nativi e ordine delle due triangolazioni.
struct alignas(16) GlyphPixelBlock { Row minimum,maximum,params; };
static_assert(sizeof(NebulaGlyphInstance)==48 && offsetof(NebulaGlyphInstance,colors)==32);
static_assert(sizeof(GlyphPixelBlock)==48);
struct GlyphDraw {
    VertexBlock vertex{};
    GlyphPixelBlock pixel{};
    SiteState state{};
    VkSamplerCreateInfo sampler{};
    uint32_t texture=0,count=0;
};
inline bool glyph_pipeline(const NebulaPipelineDesc& p) {
    return p.vertex==(NEBULA_PROGRAM_SITE|(uint64_t(NEBULA_SHADER_GLYPH_INSTANCES)<<1)) &&
        p.pixel==(NEBULA_PROGRAM_SITE|(uint64_t(NEBULA_SHADER_FONT_TEXT)<<1)) &&
        !p.input_count&&p.position_stride==sizeof(NebulaGlyphInstance);
}
inline Result glyph_draw(const NebulaFrameList& list,const NebulaPipelineDesc& p,const NebulaFrameTexture& texture,
    const VkPhysicalDeviceFeatures& features,const VkPhysicalDeviceLimits& limits,Vertex* out,size_t capacity,GlyphDraw& result) {
    result={};
    if(!glyph_pipeline(p))return Result::Unsupported;
    if(list.released||list.pass_count!=1||list.item_count!=1||!list.passes||!list.items||!list.constants||!list.blocks||!list.views||!list.instance_rows||!out)return Result::Invalid;
    const auto& pass=list.passes[0]; const auto& item=list.items[0];
    if(pass.kind!=NEBULA_PASS_DRAW||pass.target||pass.layer!=NEBULA_LAYER_SCREEN||pass.clear_channels||pass.load||pass.first_item||pass.item_count!=1||item.flags!=NEBULA_ITEM_INSTANCES||item.mesh!=3||item.first||item.count!=6||item.matrix||item.light_set!=NEBULA_NONE32)return Result::Unsupported;
    if(!item.ring_count||item.ring_count>capacity/6||item.ring_count>UINT32_MAX/6||item.ring_at>list.instance_row_count||item.ring_count>(list.instance_row_count-item.ring_at)/3||item.constants>=list.constants_count||item.block>=list.block_count||item.view>=list.view_count||!item.textures)return Result::Invalid;
    const auto& b=list.blocks[item.block]; const auto& v=list.views[item.view]; const auto& c=list.constants[item.constants];
    if(b.joint_count!=1||b.model||b.flags!=NEBULA_BLOCK_EYE_SPACE||b.camera!=NEBULA_NONE32||b.calc_mode!=1||b.normals_from!=NEBULA_NONE32||!b.joints||!b.scale_flags||!(b.scale_flags[0]&1)||c.slot!=NEBULA_NONE32||c.vertex_rows||c.pixel_rows!=3||!c.rows)return Result::Unsupported;
    constexpr float u=float(NEBULA_FRAME_UNITS);
    const float viewport[6]{0,0,u,u,0,1},scissor[4]{0,0,u,u};
    if(std::memcmp(v.viewport,viewport,sizeof viewport)||std::memcmp(v.scissor,scissor,sizeof scissor))return Result::Unsupported;
    GlyphDraw g{};if(!frame_site_projection(v,g.vertex.projection))return Result::Invalid;
    std::memcpy(g.vertex.eye,b.joints,sizeof g.vertex.eye);
    for(auto r:g.vertex.eye)if(!finite(r))return Result::Invalid;
    std::memcpy(&g.pixel,c.rows,sizeof g.pixel);
    if(!finite(g.pixel.minimum)||!finite(g.pixel.maximum)||!finite(g.pixel.params))return Result::Invalid;
    // Solo picture: distanza e intensita' non vengono sostituite di nascosto.
    if(g.pixel.params.x!=0||g.pixel.params.y!=0)return Result::Unsupported;
    if(auto r=sampler_plan(texture,features,limits,g.sampler);r!=Result::Ok)return r;
    StateContext ctx{};ctx.colour_format=VK_FORMAT_B8G8R8A8_UNORM;ctx.depth_format=VK_FORMAT_D24_UNORM_S8_UINT;
    if(site_state(p.state,ctx,g.state)!=StateResult::Ok||g.state.depth.depthTestEnable||g.state.depth.depthWriteEnable||g.state.raster.cullMode!=VK_CULL_MODE_NONE||!g.state.colour.blendEnable||g.state.colour.srcColorBlendFactor!=VK_BLEND_FACTOR_SRC_ALPHA||g.state.colour.dstColorBlendFactor!=VK_BLEND_FACTOR_ONE_MINUS_SRC_ALPHA)return Result::Unsupported;
    for(uint32_t n=0;n<item.ring_count;++n) {
        NebulaGlyphInstance glyph{};std::memcpy(&glyph,list.instance_rows+item.ring_at+n*3,sizeof glyph);
        if(!finite({glyph.left,glyph.top,glyph.right,glyph.bottom})||!finite({glyph.s0,glyph.t0,glyph.s1,glyph.t1})||glyph.left>glyph.right||glyph.top>glyph.bottom)return Result::Invalid;
        constexpr unsigned corners[]{0,1,2,0,2,3};
        for(unsigned j=0;j<6;++j) {
            unsigned k=corners[j];bool right=k==1||k==2,bottom=k>=2;auto word=glyph.colors[k];
            auto color=[&](unsigned shift){return float((word>>shift)&255)/255.f;};
            out[n*6+j]={{right?glyph.right:glyph.left,bottom?glyph.bottom:glyph.top,0,1},
                {color(24),color(16),color(8),color(0)}, {right?glyph.s1:glyph.s0,bottom?glyph.t1:glyph.t0,1,0}};
        }
    }
    g.texture=texture.texture;g.count=item.ring_count*6;result=g;return Result::Ok;
}
// ResFont possiede la copia nativa; il record e' gia' normalizzato dal parser.
// Non scambiare i byte RGBA e non usare cast nativi sui pixel.
inline bool glyph_sheet(const NebulaTextureImage& image,uint8_t* bgra,size_t capacity) {
    if(!image.bytes||!bgra||image.format!=NEBULA_TEXTURE_IMAGE||image.size<sizeof(NebulaTexture)||image.levels!=1)return false;
    NebulaTexture h{};std::memcpy(&h,image.bytes,sizeof h);
    if(std::memcmp(h.magic,NEBULA_TEXTURE_MAGIC,8)||h.version!=NEBULA_TEXTURE_VERSION||h.size!=image.size||h.width!=image.width||h.height!=image.height||h.levels!=1||h.layout!=NEBULA_TEXTURE_RGBA8||!h.width||!h.height||h.width>capacity/4||h.height>capacity/4/h.width)return false;
    const size_t bytes=size_t(h.width)*h.height*4;
    if(bytes!=image.size-sizeof h)return false;
    const auto* src=static_cast<const uint8_t*>(image.bytes)+sizeof h;
    for(size_t n=0;n<bytes;n+=4){bgra[n]=src[n+2];bgra[n+1]=src[n+1];bgra[n+2]=src[n];bgra[n+3]=src[n+3];}
    return true;
}
}
