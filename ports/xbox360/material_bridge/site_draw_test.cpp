/* SPDX-License-Identifier: GPL-3.0-only */
#include "site_draw.hpp"
#include <cassert>
#include <cstdio>
using namespace galaxy::x360::material;
int main() {
    // Exact TypedDraw VertexPCT record: 3 native float, 4 RGBA bytes,
    // 2 native float. Ring begins at a deliberately unaligned offset.
    uint8_t bytes[1+4*24]{};
    for(unsigned n=0;n<4;++n) {
        auto* p=bytes+1+n*24;
        float xyz[3]{float(n),float(n+1),.5f},uv[2]{float(n&1),float(n>>1)};
        std::memcpy(p,xyz,sizeof xyz);p[12]=255;p[13]=uint8_t(32*n);p[14]=17;p[15]=128;
        std::memcpy(p+16,uv,sizeof uv);
    }
    const uint32_t indices[]{99,0,1,2,0,2,3}; // first=1 selects quad
    const NebulaLayoutInput layout[]{{NEBULA_INPUT_COLOR0,0,2,12,24},{NEBULA_INPUT_COORD0,0,1,16,24}};
    NebulaPipelineDesc pipe{};
    pipe.vertex=pipe.pixel=NEBULA_PROGRAM_SITE|(uint64_t(NEBULA_SHADER_TEX_MODULATE)<<1);
    pipe.position_stride=24;pipe.input_count=2;pipe.state=NEBULA_STATE_DEPTH(1,NEBULA_COMPARE_LEQUAL,1)|NEBULA_STATE_COLOR_WRITE;
    NebulaFrameItem item{};item.mesh=24;item.flags=NEBULA_ITEM_RING|NEBULA_ITEM_INDEXED;
    item.ring_at=1;item.ring_count=4;item.first=1;item.count=6;item.textures=9;
    item.matrix=7; // selected eye row already resolved, not index 7 again
    NebulaFrameView view{};NebulaFrameBlock block{};
    float constant[1][4]{{.5f,1,0,0}};
    NebulaFrameConstants constants{};constants.slot=NEBULA_NONE32;constants.pixel_rows=1;constants.rows=constant;
    NebulaFrameList list{};list.items=&item;list.item_count=1;list.constants=&constants;list.constants_count=1;
    list.blocks=&block;list.block_count=1;list.views=&view;list.view_count=1;
    list.ring_vertices=bytes;list.ring_vertex_bytes=sizeof bytes;list.ring_indices=indices;list.ring_index_count=7;
    NebulaFramePass pass{};pass.kind=NEBULA_PASS_DRAW;pass.item_count=1;
    Row rows[12]{};rows[6]={2,0,0,10};rows[7]={0,3,0,20};rows[8]={0,0,4,30};
    Row projection[4]{{1,0,0,0},{0,1,0,0},{0,0,1,0},{0,0,0,1}};
    NebulaFrameTexture texture{};texture.texture=42;
    VkPhysicalDeviceFeatures f{};VkPhysicalDeviceLimits l{};l.maxSamplerAnisotropy=16;l.maxSamplerLodBias=4;
    SiteDraw draw{};
    auto build=[&]{return site_draw(list,pass,0,pipe,layout,2,{106,0,0,0},{rows,12,100},projection,&texture,1,f,l,draw);};
    assert(build()==Result::Ok&&draw.material.texture==42&&draw.state==pipe.state);
    assert(draw.material.vertex.eye[0].w==10&&draw.material.pixel.params.x==.5f);
    Vertex output[6]{};assert(expand_site(draw,output,6));assert(!expand_site(draw,output,5));
    assert(output[0].position.x==0&&output[1].position.x==1&&output[2].position.x==2&&output[3].position.x==0&&output[4].position.x==2&&output[5].position.x==3);
    assert(output[5].colour.x==1&&output[5].colour.y==96/255.0f&&output[5].colour.z==17/255.0f&&output[5].colour.w==128/255.0f);
    assert(output[5].uv.x==1&&output[5].uv.y==1);
    item.first=0;assert(build()==Result::Invalid);item.first=1;
    list.ring_vertex_bytes-=1;assert(build()==Result::Invalid);++list.ring_vertex_bytes;
    item.flags|=NEBULA_ITEM_WIDE;assert(build()==Result::Unsupported);item.flags&=~NEBULA_ITEM_WIDE;
    constants.vertex_rows=1;assert(build()==Result::Unsupported);constants.vertex_rows=0;
    pipe.vertex|=1;assert(build()==Result::Unsupported);pipe.vertex&=~uint64_t(1);
    // FlatColour uses nonindexed VertexP sites, no texture table.
    float p[3][3]{{1,2,3},{4,5,6},{7,8,9}};
    pipe.vertex=pipe.pixel=NEBULA_PROGRAM_SITE|(uint64_t(NEBULA_SHADER_FLAT_COLOR)<<1);
    pipe.position_stride=12;pipe.input_count=0;item.mesh=12;item.flags=NEBULA_ITEM_RING;
    item.textures=0;item.ring_at=0;item.ring_count=3;item.first=0;item.count=3;
    list.ring_vertices=p;list.ring_vertex_bytes=sizeof p;
    assert(site_draw(list,pass,0,pipe,nullptr,0,{106,0,0,0},{rows,12,100},projection,nullptr,0,f,l,draw)==Result::Ok);
    assert(expand_site(draw,output,6)&&output[2].position.x==7&&output[2].position.w==1);
    std::puts("GALAXY_SITE_DRAW PASS: real TypedDraw frame item, site program IDs, native RGBA/UV, local triangle indices and rigid UBO");
}
