/* SPDX-License-Identifier: GPL-3.0-only */
#define GALAXY_FONT_RENDER_AS_PROVIDER
#define GALAXY_MATERIAL_RENDER_AS_PROVIDER
#include "../render_probe/material_render_probe.cpp"
#include "glyph_input.hpp"
#include "galaxy_nfnt_fixture.hpp"
namespace {
bool resources(Context& c,const GlyphInput& f) {
    const StateOverride state{f.draw.state.raster,f.draw.state.depth,f.draw.state.multisample,f.draw.state.colour};
    if(!c.pipeline(Program::GlyphPicture,c.textured,galaxy_glyph_vert_spirv,GALAXY_GLYPH_VERT_SPIRV_BYTES,
        galaxy_glyph_frag_spirv,GALAXY_GLYPH_FRAG_SPIRV_BYTES,&state))return false;
    constexpr size_t vertex_bytes=offsetof(VertexBlock,constants);
    static_assert(vertex_bytes==112);
    uint8_t poison[read_bytes];std::memset(poison,0xa5,sizeof poison);
    if(!c.buffer(c.vertices,sizeof f.vertices,VK_BUFFER_USAGE_VERTEX_BUFFER_BIT,f.vertices)||
       !c.buffer(c.vertex_ubo,vertex_bytes,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT,&f.draw.vertex)||
       !c.buffer(c.pixel_ubo,sizeof f.draw.pixel,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT,&f.draw.pixel)||
       !c.buffer(c.upload,sizeof f.sheet,VK_BUFFER_USAGE_TRANSFER_SRC_BIT,f.sheet)||
       !c.buffer(c.readback,sizeof poison,VK_BUFFER_USAGE_TRANSFER_DST_BIT,poison,true))return false;
    CHECK(vkCreateSampler(c.d,&f.draw.sampler,nullptr,&c.sampler));
    VkDescriptorPoolSize sizes[]{{VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,2},{VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,1}};
    VkDescriptorPoolCreateInfo pi{};pi.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO;pi.maxSets=1;pi.poolSizeCount=2;pi.pPoolSizes=sizes;
    CHECK(vkCreateDescriptorPool(c.d,&pi,nullptr,&c.descriptors));
    VkDescriptorSetAllocateInfo ai{};ai.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO;ai.descriptorPool=c.descriptors;ai.descriptorSetCount=1;ai.pSetLayouts=&c.textured.set_layout;
    CHECK(vkAllocateDescriptorSets(c.d,&ai,c.sets));
    const VkDescriptorBufferInfo v{c.vertex_ubo.handle,0,vertex_bytes},p{c.pixel_ubo.handle,0,sizeof f.draw.pixel};
    const VkDescriptorImageInfo i{c.sampler,c.tex.view,VK_IMAGE_LAYOUT_GENERAL};
    VkWriteDescriptorSet writes[3]{};
    for(unsigned n=0;n<3;++n){writes[n].sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET;writes[n].dstSet=c.sets[0];writes[n].dstBinding=n;writes[n].descriptorCount=1;writes[n].descriptorType=n<2?VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER:VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER;}
    writes[0].pBufferInfo=&v;writes[1].pBufferInfo=&p;writes[2].pImageInfo=&i;
    vkUpdateDescriptorSets(c.d,3,writes,0,nullptr);
    return true;
}
bool pixels(Context& c) {
    void* ptr=nullptr;CHECK(vkMapMemory(c.d,c.readback.mem,0,VK_WHOLE_SIZE,0,&ptr));if(!ptr)return false;
    VkMappedMemoryRange mr{};mr.sType=VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE;mr.memory=c.readback.mem;mr.size=VK_WHOLE_SIZE;
    if(!ok(vkInvalidateMappedMemoryRanges(c.d,1,&mr),"glyph invalidate")){vkUnmapMemory(c.d,c.readback.mem);return false;}
    const auto* data=static_cast<const uint8_t*>(ptr);unsigned err=0;
    FILE* ppm=std::fopen("game:\\galaxy_nfnt_gpu.ppm","wb");bool written=ppm&&std::fprintf(ppm,"P6\n64 64\n255\n")>0;
    for(unsigned y=0;y<side;++y){uint8_t row[side*3];for(unsigned x=0;x<side;++x){
        int r=16,g=32,b=64;
        if(y>=12&&y<28&&x>=8&&x<24){r=255;g=0;b=0;}
        if(y>=12&&y<28&&x>=36&&x<52){r=8;g=144;b=160;}
        const auto* px=data+(y*side+x)*4;
        if(std::abs(int(px[0])-b)>2||std::abs(int(px[1])-g)>2||std::abs(int(px[2])-r)>2||px[3]!=255){if(err<5)xsdk_log_write("GALAXY_NFNT_GPU mismatch %u,%u BGR=%u,%u,%u",x,y,px[0],px[1],px[2]);++err;}
        row[x*3]=px[2];row[x*3+1]=px[1];row[x*3+2]=px[0];
    }if(written)written=std::fwrite(row,1,sizeof row,ppm)==sizeof row;}
    if(ppm)written=std::fclose(ppm)==0&&written;
    vkUnmapMemory(c.d,c.readback.mem);const auto counts=v4x_shader_counts();
    xsdk_log_write("GALAXY_NFNT_GPU checked=4096 errors=%u ppm=%u runtime_compiled=%u runtime_read=%u",err,unsigned(written),counts.compiled,counts.read);
    return !err&&written&&!counts.compiled&&!counts.read;
}
bool sink(void* p,const GlyphInput& f){auto& c=*static_cast<Context*>(p);FrameGpuDraw cmd{&c.textured,0,f.draw.count};
    return resources(c,f)&&c.render(&cmd,1,16,8,16.f/255,32.f/255,64.f/255)&&pixels(c);}
}
int main(){Context c;static GlyphInput input;
    if(!bundle_ok()||!c.init()||!c.targets(16,8)||!input.run(galaxy_nfnt_fixture,sizeof galaxy_nfnt_fixture,sink,&c,c.features,c.props.limits))return 1;
    xsdk_log_write("GALAXY_NFNT_GPU PASS: original ResFont CharWriter Frame::end, 2 glyphs 12 vertices, 1 texture register/free, fence and PPM");return 0;}
