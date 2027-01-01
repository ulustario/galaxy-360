/* SPDX-License-Identifier: GPL-3.0-only */
// Separate executables retain the exact prevalidated V4X bundle for each source shader.
#define GALAXY_UI_DRAW_SIDE 512
#define GALAXY_MATERIAL_RENDER_AS_PROVIDER
#if defined(GALAXY_UI_GLYPH_GPU)
#define GALAXY_FONT_RENDER_AS_PROVIDER
#elif defined(GALAXY_UI_WINDOW_GPU)
#define GALAXY_NLYT_PICTURE_AS_PROVIDER
#else
#error "Select exactly one original UI shader bundle"
#endif
#include "../material_bridge/render_probe/material_render_probe.cpp"
#include "../material_bridge/font_probe/glyph_bridge.hpp"
#include "ui_gpu_window.hpp"
#include "ui_pixel_expected.hpp"
namespace {
// No full-frame stack object: untrusted GPU readback is pre-poisoned in static RAM.
static uint8_t poison[read_bytes];
template<size_t N> bool pixels(Context& c,const UiOraclePixel (&expect)[N],const char* name){
    void* ptr=nullptr;CHECK(vkMapMemory(c.d,c.readback.mem,0,VK_WHOLE_SIZE,0,&ptr));if(!ptr)return false;
    VkMappedMemoryRange mr{};mr.sType=VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE;mr.memory=c.readback.mem;mr.size=VK_WHOLE_SIZE;
    if(!ok(vkInvalidateMappedMemoryRanges(c.d,1,&mr),"UI invalidate")){vkUnmapMemory(c.d,c.readback.mem);return false;}
    auto* raw=static_cast<const uint8_t*>(ptr);unsigned err=0;size_t n=0;
    for(unsigned i=0;i<side*side;++i){const uint32_t v=n<N&&expect[n].at==i?expect[n++].bgra:0xff000000u;const auto* a=raw+4*i;
        if(std::abs(int(a[0])-int(v&255))>3||std::abs(int(a[1])-int((v>>8)&255))>3||std::abs(int(a[2])-int((v>>16)&255))>3||a[3]!=255){if(err<5)xsdk_log_write("GALAXY_UI_GPU %s mismatch %u,%u got %u,%u,%u,%u expected %08x",name,i%side,i/side,a[0],a[1],a[2],a[3],v);++err;}}
    char path[80];std::snprintf(path,sizeof path,"game:\\galaxy_ui_%s.bgra",name);FILE* file=std::fopen(path,"wb");bool raw_written=false;if(file){raw_written=std::fwrite(raw,1,read_bytes,file)==read_bytes;raw_written=std::fclose(file)==0&&raw_written;}
    std::snprintf(path,sizeof path,"game:\\galaxy_ui_%s.ppm",name);FILE* ppm=std::fopen(path,"wb");bool ppm_written=ppm&&std::fprintf(ppm,"P6\n512 512\n255\n")>0;
    for(unsigned y=0;y<side&&ppm_written;++y){uint8_t row[side*3];for(unsigned x=0;x<side;++x){const auto* p=raw+4*(y*side+x);row[3*x]=p[2];row[3*x+1]=p[1];row[3*x+2]=p[0];}ppm_written=std::fwrite(row,1,sizeof row,ppm)==sizeof row;}
    if(ppm)ppm_written=std::fclose(ppm)==0&&ppm_written;
    vkUnmapMemory(c.d,c.readback.mem);
    const auto counts=v4x_shader_counts();xsdk_log_write("GALAXY_UI_GPU %s checked=262144 errors=%u coverage=%u raw=%u ppm=%u runtime_compiled=%u runtime_read=%u",name,err,unsigned(n),unsigned(raw_written),unsigned(ppm_written),counts.compiled,counts.read);
    return !err&&n==N&&raw_written&&ppm_written&&!counts.compiled&&!counts.read;
}
#if defined(GALAXY_UI_GLYPH_GPU)
bool glyph_sink(Context& c,const NebulaFrameList& list,const NebulaPipelineDesc& pipe,const NebulaFrameTexture& table,const NebulaTextureImage& image){
    if(!galaxy360::picture_draw::table(table,1)||image.width!=16||image.height!=8||image.size!=576)return false;
    auto draw_list=list;draw_list.passes=list.passes+1;draw_list.pass_count=1; // original DRAW only, enclosing CLEAR/SHOW checked by existing stock frame capture
    GlyphDraw f{};Vertex vertices[12]{};uint8_t sheet[16*8*4]{};
    if(glyph_draw(draw_list,pipe,table,c.features,c.props.limits,vertices,12,f)!=Result::Ok||f.count!=12||!glyph_sheet(image,sheet,sizeof sheet))return false;
    const StateOverride state{f.state.raster,f.state.depth,f.state.multisample,f.state.colour};
    if(!c.pipeline(Program::GlyphPicture,c.textured,galaxy_glyph_vert_spirv,GALAXY_GLYPH_VERT_SPIRV_BYTES,galaxy_glyph_frag_spirv,GALAXY_GLYPH_FRAG_SPIRV_BYTES,&state))return false;
    constexpr size_t vertex_bytes=offsetof(VertexBlock,constants);static_assert(vertex_bytes==112);
    std::memset(poison,0xa5,sizeof poison);
    if(!c.buffer(c.vertices,sizeof vertices,VK_BUFFER_USAGE_VERTEX_BUFFER_BIT,vertices)||!c.buffer(c.vertex_ubo,vertex_bytes,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT,&f.vertex)||!c.buffer(c.pixel_ubo,sizeof f.pixel,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT,&f.pixel)||!c.buffer(c.upload,sizeof sheet,VK_BUFFER_USAGE_TRANSFER_SRC_BIT,sheet)||!c.buffer(c.readback,sizeof poison,VK_BUFFER_USAGE_TRANSFER_DST_BIT,poison,true))return false;
    CHECK(vkCreateSampler(c.d,&f.sampler,nullptr,&c.sampler));
    VkDescriptorPoolSize sizes[]{{VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,2},{VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,1}};VkDescriptorPoolCreateInfo pi{};pi.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO;pi.maxSets=1;pi.poolSizeCount=2;pi.pPoolSizes=sizes;CHECK(vkCreateDescriptorPool(c.d,&pi,nullptr,&c.descriptors));
    VkDescriptorSetAllocateInfo ai{};ai.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO;ai.descriptorPool=c.descriptors;ai.descriptorSetCount=1;ai.pSetLayouts=&c.textured.set_layout;CHECK(vkAllocateDescriptorSets(c.d,&ai,c.sets));
    const VkDescriptorBufferInfo v{c.vertex_ubo.handle,0,vertex_bytes},p{c.pixel_ubo.handle,0,sizeof f.pixel};const VkDescriptorImageInfo i{c.sampler,c.tex.view,VK_IMAGE_LAYOUT_GENERAL};VkWriteDescriptorSet writes[3]{};
    for(unsigned n=0;n<3;++n){writes[n].sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET;writes[n].dstSet=c.sets[0];writes[n].dstBinding=n;writes[n].descriptorCount=1;writes[n].descriptorType=n<2?VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER:VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER;}
    writes[0].pBufferInfo=&v;writes[1].pBufferInfo=&p;writes[2].pImageInfo=&i;vkUpdateDescriptorSets(c.d,3,writes,0,nullptr);
    const FrameGpuDraw commands[]{{&c.textured,0,f.count}};return c.render(commands,1,16,8,0,0,0)&&pixels(c,ui_text_oracle,"text");
}
#else
#include "ui_picture_pipeline.inc"
bool window_sink(Context& c,const NebulaFrameList& list,const NebulaPipelineDesc& pipe,const NebulaLayoutInput& layout,const NebulaFrameTexture (&tables)[2],const NebulaTextureImage& image){
    galaxy360::ui_gpu::WindowFrame frame{};uint8_t sheet[24]{};
    if(!galaxy360::ui_gpu::decode(list,pipe,layout,tables,image,frame)||!glyph_sheet(image,sheet,sizeof sheet))return false;
    StateContext ctx{};ctx.colour_format=colour_format;ctx.depth_format=depth_format;SiteState s{};
    if(site_state(pipe.state,ctx,s)!=StateResult::Ok||!picture_pipeline(c,c.flat,galaxy_nlyt0_vert_spirv,GALAXY_NLYT0_VERT_SPIRV_BYTES,galaxy_nlyt0_frag_spirv,GALAXY_NLYT0_FRAG_SPIRV_BYTES,false,s))return false;
    constexpr size_t stride=256;auto alignment=c.props.limits.minUniformBufferOffsetAlignment;if(!alignment||stride%alignment)return false;
    alignas(256) uint8_t vb[2*stride]{},pb[stride]{};galaxy360::picture_draw::Vertex vertices[30]{};
    const auto& d=frame.draws[0];std::memcpy(vb,d.projection,sizeof d.projection);std::memcpy(vb+sizeof d.projection,d.eye,sizeof d.eye);std::memcpy(vb+stride,d.vertex_rows,sizeof d.vertex_rows);std::memcpy(pb,d.pixel_rows,sizeof d.pixel_rows);
    FrameGpuDraw commands[5]{};for(unsigned i=0;i<5;++i){std::memcpy(vertices+i*6,frame.draws[i].vertices,sizeof d.vertices);commands[i]={&c.flat,i*6*sizeof vertices[0],6};}
    std::memset(poison,0xa5,sizeof poison);
    if(!c.buffer(c.vertices,sizeof vertices,VK_BUFFER_USAGE_VERTEX_BUFFER_BIT,vertices)||!c.buffer(c.vertex_ubo,sizeof vb,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT,vb)||!c.buffer(c.pixel_ubo,sizeof pb,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT,pb)||!c.buffer(c.upload,sizeof sheet,VK_BUFFER_USAGE_TRANSFER_SRC_BIT,sheet)||!c.buffer(c.readback,sizeof poison,VK_BUFFER_USAGE_TRANSFER_DST_BIT,poison,true))return false;
    VkSamplerCreateInfo si{};if(sampler_plan(tables[0],c.features,c.props.limits,si)!=Result::Ok)return false;CHECK(vkCreateSampler(c.d,&si,nullptr,&c.sampler));
    VkDescriptorPoolSize sizes[]{{VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,3},{VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,1}};VkDescriptorPoolCreateInfo pi{};pi.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO;pi.maxSets=1;pi.poolSizeCount=2;pi.pPoolSizes=sizes;CHECK(vkCreateDescriptorPool(c.d,&pi,nullptr,&c.descriptors));
    VkDescriptorSetAllocateInfo ai{};ai.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO;ai.descriptorPool=c.descriptors;ai.descriptorSetCount=1;ai.pSetLayouts=&c.flat.set_layout;CHECK(vkAllocateDescriptorSets(c.d,&ai,c.sets));
    VkDescriptorBufferInfo b[]{{c.vertex_ubo.handle,0,112},{c.vertex_ubo.handle,stride,32},{c.pixel_ubo.handle,0,32}};VkDescriptorImageInfo tex{c.sampler,c.tex.view,VK_IMAGE_LAYOUT_GENERAL};VkWriteDescriptorSet w[4]{};
    for(unsigned j=0;j<4;++j){w[j].sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET;w[j].dstSet=c.sets[0];w[j].dstBinding=j;w[j].descriptorCount=1;w[j].descriptorType=j<3?VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER:VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER;if(j<3)w[j].pBufferInfo=&b[j];else w[j].pImageInfo=&tex;}
    vkUpdateDescriptorSets(c.d,4,w,0,nullptr);return c.render(commands,5,3,2,0,0,0,true)&&pixels(c,ui_window_oracle,"window");
}
#endif
}
bool galaxy_ui_gpu_sink(bool glyph,const NebulaFrameList& list,const NebulaPipelineDesc& pipe,const NebulaLayoutInput& layout,const NebulaFrameTexture (&tables)[2],const NebulaTextureImage& image){
#if defined(GALAXY_UI_GLYPH_GPU)
    (void)layout;
    if(!glyph)return true;
    Context c;if(!bundle_ok()||!c.init()||!c.targets(16,8)||!glyph_sink(c,list,pipe,tables[0],image))return false;
    xsdk_log_write("GALAXY_UI_TEXT_GPU PASS actual source frame, 2 glyphs, 12 expanded vertices, fence before original release");
#else
    if(glyph)return true;
    Context c;if(!bundle_ok()||!c.init()||!c.targets(3,2)||!window_sink(c,list,pipe,layout,tables,image))return false;
    xsdk_log_write("GALAXY_UI_WINDOW_GPU PASS actual source frame, 5 ordered draws, 30 expanded vertices, fence before original release");
#endif
    return true;
}
