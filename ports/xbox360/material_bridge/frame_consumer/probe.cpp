/* SPDX-License-Identifier: GPL-3.0-only */
// Genuine original FrameList and TypedDraw from isolated full game archive.
#include "frame_consumer.hpp"
#include <Game/Render/TypedDraw.hpp>
#include <nebula_module.h>
#include <cassert>
#include <cstdio>
#include <cstdlib>
using namespace galaxy::x360::material;
namespace {
FrameSiteRegistry registry;
NebulaFrameList* saved[3]{};
unsigned submissions=0,allocations=0;
Row saved_constant[3]{};
void* heap_alloc(void*,size_t n){++allocations;auto* p=std::malloc(n);assert(p);return p;}
void* heap_realloc(void*,void* src,size_t n){auto* p=std::realloc(src,n);assert(p);return p;}
void heap_free(void*,void* p){std::free(p);}
uint32_t option(void*,uint32_t){return 0;} // explicit stock non-pixel-lit setting for this fixture
uint32_t register_pipeline(void*,const NebulaPipelineDesc* desc,const NebulaLayoutInput* inputs) {
    auto id=registry.register_pipeline(desc,inputs);assert(id);return id;
}
uint32_t register_table(void*,const NebulaFrameTexture* t,uint32_t count) {
    assert(t&&count==1&&t->texture==42);
    auto id=registry.register_table(t,count);assert(id);return id;
}
void submit(void*,NebulaFrameList* list) {
    assert(list&&submissions<3&&!list->released&&list->item_count==2);
    const uint32_t n=submissions++;
    const auto* f=list->items; assert(f[0].part==0&&f[1].part==1&&f[0].slot==9&&f[0].generation==10);
    VkPhysicalDeviceFeatures features{};VkPhysicalDeviceLimits limits{};
    limits.maxSamplerAnisotropy=16;limits.maxSamplerLodBias=4;
    StateContext ctx{};ctx.colour_format=VK_FORMAT_B8G8R8A8_UNORM;ctx.depth_format=VK_FORMAT_D24_UNORM_S8_UINT;
    SiteDraw draw{};SiteState state{};Vertex expanded[6]{};
    assert(prepare_frame_site(*list,0,registry,features,limits,ctx,draw,state)==Result::Ok);
    assert(draw.material.program==Program::FlatColour&&draw.geometry.draw_count==3);
    assert(draw.material.vertex.constants.x==(n+1)*32/255.f);
    assert(draw.material.vertex.eye[0].w==.25f&&draw.material.vertex.projection[2].z>0);
    assert(state.depth.depthCompareOp==VK_COMPARE_OP_GREATER_OR_EQUAL&&state.depth.depthWriteEnable);
    assert(expand_site(draw,expanded,6)&&expanded[2].position.x==.25f);
    saved_constant[n]=draw.material.vertex.constants;
    assert(prepare_frame_site(*list,1,registry,features,limits,ctx,draw,state)==Result::Ok);
    assert(draw.material.program==Program::TexModulate&&draw.material.texture==42&&draw.geometry.draw_count==6);
    assert(draw.material.pixel.params.w==128/255.f&&state.colour.blendEnable&&!state.depth.depthWriteEnable);
    assert(expand_site(draw,expanded,6)&&expanded[0].position.x==-.5f&&expanded[3].position.x==-.5f&&expanded[5].uv.y==1);
    assert(expanded[5].colour.y==64/255.f&&expanded[5].colour.w==128/255.f);
    // Retain original lists until explicitly released. The stores must not
    // be overwritten while the renderer still owns them.
    // Exercise malformed/unsupported frame metadata using copies; do not
    // mutate a real list still owned by the renderer.
    NebulaFrameList bad=*list;
    bad.released=1;
    assert(prepare_frame_site(bad,0,registry,features,limits,ctx,draw,state)==Result::Invalid);
    bad=*list;NebulaFrameItem items[2]{list->items[0],list->items[1]};bad.items=items;
    items[0].pipeline=999;
    assert(prepare_frame_site(bad,0,registry,features,limits,ctx,draw,state)==Result::Invalid);
    items[0]=list->items[0];items[0].matrix=1;
    assert(prepare_frame_site(bad,0,registry,features,limits,ctx,draw,state)==Result::Unsupported);
    saved[n]=list;
}
NebulaHostServices services{};
void build_frame(unsigned n) {
    const float eye[3][4]{{1,0,0,.25f},{0,1,0,0},{0,0,1,0}};
    Frame::begin();Frame::initDefaults();Frame::setObject(9,10);
    {
        SiteMaterial m(NEBULA_SHADER_FLAT_COLOR,SiteMaterial::BLEND_OPAQUE,NEBULA_COMPARE_LEQUAL,true,NEBULA_CULL_NONE);
        m.setColor(0,static_cast<u8>((n+1)*32),64,128,255);
        auto draw=TypedDraw::eyeSpace(m,eye);
        auto* v=draw.vertices<VertexP>(NEBULA_PRIMITIVE_TRIANGLES,3);
        v[0]={-.25f,-.5f,-3};v[1]={.25f,-.5f,-3};v[2]={.25f,.5f,-3};
    }
    {
        SiteMaterial m(NEBULA_SHADER_TEX_MODULATE,SiteMaterial::BLEND_ALPHA,NEBULA_COMPARE_LEQUAL,false,NEBULA_CULL_NONE);
        m.setColor(0,255,255,255,128);
        SiteTexture t{}; SiteTextures::init(&t,nullptr,1,1,0,0);
        // 42 names the harness's synthetic texture. No original data or GPU
        // texture is implied by this CPU registry test.
        m.setTextureId(0,42,t);
        auto draw=TypedDraw::eyeSpace(m,eye);
        auto* v=draw.vertices<VertexPCT>(NEBULA_PRIMITIVE_QUADS,4);
        const Rgba8 c(255,64,32,128);
        v[0]={-.5f,-.5f,-3,c,0,0};v[1]={.5f,-.5f,-3,c,1,0};
        v[2]={.5f,.5f,-3,c,1,1};v[3]={-.5f,.5f,-3,c,0,1};
    }
    Frame::end();
}
}
int main(){
    services.version=NEBULA_GAME_API_VERSION;services.size=sizeof services;
    services.heap_alloc=heap_alloc;services.heap_realloc=heap_realloc;services.heap_free=heap_free;
    services.option=option;services.pipeline_register=register_pipeline;services.texture_table=register_table;services.submit_frame=submit;
    assert(nebula_game_attach(&services)==NEBULA_GAME_API_VERSION&&nebula_host()==&services);
    build_frame(0);build_frame(1);
    assert(saved[0]!=saved[1]&&!saved[0]->released&&!saved[1]->released);
    assert(saved[0]->constants[saved[0]->items[0].constants].rows[0][0]==32/255.f);
    saved[0]->released=1;
    build_frame(2);assert(saved[2]==saved[0]&&saved[2]!=saved[1]);
    assert(saved[1]->constants[saved[1]->items[0].constants].rows[0][0]==64/255.f);
    saved[1]->released=1;saved[2]->released=1;
    assert(submissions==3&&registry.pipeline_count==2&&registry.table_count==3&&allocations>0);
    std::puts("GALAXY_REAL_FRAME_SITE PASS: original TypedDraw/Frame::end, 3 submissions, 2 pipelines, 3 texture tables, 27 vertices expanded, release/reuse, rigid UBO/state (CPU only)");
}
