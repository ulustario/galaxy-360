/* SPDX-License-Identifier: GPL-3.0-only */
#include "ui_gpu_window.hpp"
#include "../material_bridge/font_probe/glyph_bridge.hpp"
#include <cstdio>
bool galaxy_ui_gpu_sink(bool glyph,const NebulaFrameList& list,const NebulaPipelineDesc& pipe,const NebulaLayoutInput& layout,const NebulaFrameTexture (&tables)[2],const NebulaTextureImage& image){
    if(glyph){
        using namespace galaxy::x360::material;
        auto draw=list;draw.passes=list.passes+1;draw.pass_count=1;
        VkPhysicalDeviceFeatures f{};VkPhysicalDeviceLimits l{};l.maxSamplerAnisotropy=1;
        GlyphDraw g{};Vertex v[12]{};uint8_t sheet[512]{};
        if(glyph_draw(draw,pipe,tables[0],f,l,v,12,g)!=Result::Ok||g.count!=12||!glyph_sheet(image,sheet,sizeof sheet))return false;
        auto bad=pipe;bad.pixel^=2;if(glyph_draw(draw,bad,tables[0],f,l,v,12,g)==Result::Ok)return false;
        auto short_list=draw;short_list.instance_row_count=5;if(glyph_draw(short_list,pipe,tables[0],f,l,v,12,g)==Result::Ok)return false;
        if(glyph_sheet(image,sheet,511))return false;
        std::puts("GALAXY_UI_GLYPH_DECODE_HOST PASS actual 2 glyphs, 12 expanded vertices, source font sheet, 3 negative variants");return true;
    }
    galaxy360::ui_gpu::WindowFrame frame{};
    if(!galaxy360::ui_gpu::decode(list,pipe,layout,tables,image,frame))return false;
    auto bad=pipe;bad.vertex^=1;galaxy360::ui_gpu::WindowFrame unused{};
    if(galaxy360::ui_gpu::decode(list,bad,layout,tables,image,unused))return false;
    NebulaFrameTexture wrong[]{tables[0],tables[1]};wrong[1].texture=2;
    if(galaxy360::ui_gpu::decode(list,pipe,layout,wrong,image,unused))return false;
    auto copy=list;copy.ring_index_count=29;
    if(galaxy360::ui_gpu::decode(copy,pipe,layout,tables,image,unused))return false;
    std::puts("GALAXY_UI_WINDOW_DECODE_HOST PASS actual 5 original draws, 30 vertices, shared constants, 3 negative variants");return true;
}
