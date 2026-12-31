/* SPDX-License-Identifier: GPL-3.0-only */
#define GALAXY_NLYT_PICTURE_AS_PROVIDER
#define GALAXY_MATERIAL_RENDER_AS_PROVIDER
#include "../render_probe/material_render_probe.cpp"
#include "../site_state.hpp"
#include "picture_frame.hpp"
#include "expected_pixels.hpp"
using PictureFrame=galaxy360::picture_draw::Frame;
int run_picture_draw(bool(*sink)(void*,const PictureFrame&,const uint8_t*),void* context);
namespace {
bool picture_pipeline(Context& c,ProgramGpu& p,const uint32_t* vs,size_t vsbytes,const uint32_t* ps,size_t psbytes,bool raster,const SiteState& state){
    VkShaderModuleCreateInfo mi{};mi.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO;mi.codeSize=vsbytes;mi.pCode=vs;CHECK(vkCreateShaderModule(c.d,&mi,nullptr,&p.vs));mi.codeSize=psbytes;mi.pCode=ps;CHECK(vkCreateShaderModule(c.d,&mi,nullptr,&p.ps));
    const VkDescriptorSetLayoutBinding bindings[]{{0,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,1,VK_SHADER_STAGE_VERTEX_BIT,nullptr},{1,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,1,VK_SHADER_STAGE_VERTEX_BIT,nullptr},{2,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,1,VK_SHADER_STAGE_FRAGMENT_BIT,nullptr},{3,VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,1,VK_SHADER_STAGE_FRAGMENT_BIT,nullptr}};
    VkDescriptorSetLayoutCreateInfo li{};li.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO;li.bindingCount=4;li.pBindings=bindings;CHECK(vkCreateDescriptorSetLayout(c.d,&li,nullptr,&p.set_layout));
    VkPipelineLayoutCreateInfo pl{};pl.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO;pl.setLayoutCount=1;pl.pSetLayouts=&p.set_layout;CHECK(vkCreatePipelineLayout(c.d,&pl,nullptr,&p.layout));
    VkPipelineShaderStageCreateInfo stages[2]{};stages[0].sType=stages[1].sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO;stages[0].stage=VK_SHADER_STAGE_VERTEX_BIT;stages[1].stage=VK_SHADER_STAGE_FRAGMENT_BIT;stages[0].module=p.vs;stages[1].module=p.ps;stages[0].pName=stages[1].pName="main";
    using V=galaxy360::picture_draw::Vertex;static_assert(sizeof(V)==48);
    VkVertexInputBindingDescription stream{0,sizeof(V),VK_VERTEX_INPUT_RATE_VERTEX};
    VkVertexInputAttributeDescription attrs[3]{{0,0,VK_FORMAT_R32G32B32_SFLOAT,offsetof(V,position)},{2,0,VK_FORMAT_R32G32_SFLOAT,offsetof(V,uv)},{1,0,VK_FORMAT_R32G32B32A32_SFLOAT,offsetof(V,colour)}};
    VkPipelineVertexInputStateCreateInfo vi{};vi.sType=VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO;vi.vertexBindingDescriptionCount=1;vi.pVertexBindingDescriptions=&stream;vi.vertexAttributeDescriptionCount=raster?3u:2u;vi.pVertexAttributeDescriptions=attrs;
    VkPipelineInputAssemblyStateCreateInfo ia{};ia.sType=VK_STRUCTURE_TYPE_PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO;ia.topology=VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST;
    VkViewport vp{0,0,float(side),float(side),0,1};VkRect2D sc{{0,0},{side,side}};VkPipelineViewportStateCreateInfo v{};v.sType=VK_STRUCTURE_TYPE_PIPELINE_VIEWPORT_STATE_CREATE_INFO;v.viewportCount=v.scissorCount=1;v.pViewports=&vp;v.pScissors=&sc;
    VkPipelineColorBlendStateCreateInfo cb{};cb.sType=VK_STRUCTURE_TYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO;cb.attachmentCount=1;cb.pAttachments=&state.colour;
    VkGraphicsPipelineCreateInfo g{};g.sType=VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO;g.stageCount=2;g.pStages=stages;g.pVertexInputState=&vi;g.pInputAssemblyState=&ia;g.pViewportState=&v;g.pRasterizationState=&state.raster;g.pMultisampleState=&state.multisample;g.pDepthStencilState=&state.depth;g.pColorBlendState=&cb;g.layout=p.layout;g.renderPass=c.pass;
    CHECK(vkCreateGraphicsPipelines(c.d,VK_NULL_HANDLE,1,&g,nullptr,&p.pipeline));return true;
}
bool pixels(Context& c){
    void* ptr=nullptr;CHECK(vkMapMemory(c.d,c.readback.mem,0,VK_WHOLE_SIZE,0,&ptr));if(!ptr)return false;
    VkMappedMemoryRange mr{};mr.sType=VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE;mr.memory=c.readback.mem;mr.size=VK_WHOLE_SIZE;if(!ok(vkInvalidateMappedMemoryRanges(c.d,1,&mr),"picture invalidate")){vkUnmapMemory(c.d,c.readback.mem);return false;}
    auto* raw=static_cast<const uint8_t*>(ptr);static_assert(sizeof expected_picture_pixels==read_bytes);unsigned errors=0;
    for(unsigned i=0;i<side*side;++i){const auto* a=raw+i*4;const auto* b=expected_picture_pixels+i*4;if(std::abs(int(a[0])-b[0])>3||std::abs(int(a[1])-b[1])>3||std::abs(int(a[2])-b[2])>3||a[3]!=b[3]){if(errors<5)xsdk_log_write("GALAXY_NLYT_DRAW mismatch %u,%u got %u,%u,%u,%u expected %u,%u,%u,%u",i%side,i/side,a[0],a[1],a[2],a[3],b[0],b[1],b[2],b[3]);++errors;}}
    FILE* file=std::fopen("game:\\galaxy_nlyt_draw.bgra","wb");bool raw_written=false;if(file){raw_written=std::fwrite(raw,1,read_bytes,file)==read_bytes;raw_written=std::fclose(file)==0&&raw_written;}
    FILE* ppm=std::fopen("game:\\galaxy_nlyt_draw.ppm","wb");bool ppm_written=ppm&&std::fprintf(ppm,"P6\n64 64\n255\n")>0;
    for(unsigned y=0;y<side&&ppm_written;++y){uint8_t row[side*3];for(unsigned x=0;x<side;++x){auto* p=raw+4*(y*side+x);row[x*3]=p[2];row[x*3+1]=p[1];row[x*3+2]=p[0];}ppm_written=std::fwrite(row,1,sizeof row,ppm)==sizeof row;}
    if(ppm)ppm_written=std::fclose(ppm)==0&&ppm_written;
    vkUnmapMemory(c.d,c.readback.mem);
    const auto counts=v4x_shader_counts();xsdk_log_write("GALAXY_NLYT_DRAW checked=4096 errors=%u coverage=%u,%u raw=%u ppm=%u runtime_compiled=%u runtime_read=%u",errors,expected_coverage[0],expected_coverage[1],unsigned(raw_written),unsigned(ppm_written),counts.compiled,counts.read);
    return !errors&&raw_written&&ppm_written&&!counts.compiled&&!counts.read;
}
bool sink(void* u,const PictureFrame& f,const uint8_t* bgra){
    auto& c=*static_cast<Context*>(u);if(!bgra||f.clear!=0x193b75ff)return false;StateContext ctx{};ctx.colour_format=colour_format;ctx.depth_format=depth_format;SiteState s[2];
    if(site_state(f.draws[0].state,ctx,s[0])!=StateResult::Ok||site_state(f.draws[1].state,ctx,s[1])!=StateResult::Ok)return false;
    if(!picture_pipeline(c,c.flat,galaxy_nlyt0_vert_spirv,GALAXY_NLYT0_VERT_SPIRV_BYTES,galaxy_nlyt0_frag_spirv,GALAXY_NLYT0_FRAG_SPIRV_BYTES,false,s[0])||!picture_pipeline(c,c.textured,galaxy_nlyt1_vert_spirv,GALAXY_NLYT1_VERT_SPIRV_BYTES,galaxy_nlyt1_frag_spirv,GALAXY_NLYT1_FRAG_SPIRV_BYTES,true,s[1]))return false;
    constexpr size_t stride=256;auto alignment=c.props.limits.minUniformBufferOffsetAlignment;if(!alignment||stride%alignment)return false;
    alignas(256) uint8_t vb[4*stride]{},pb[2*stride]{};galaxy360::picture_draw::Vertex vertices[12]{};
    for(unsigned i=0;i<2;++i){const auto& d=f.draws[i];std::memcpy(vb+(i*2)*stride,d.projection,sizeof d.projection);std::memcpy(vb+(i*2)*stride+sizeof d.projection,d.eye,sizeof d.eye);std::memcpy(vb+(i*2+1)*stride,d.vertex_rows,sizeof d.vertex_rows);std::memcpy(pb+i*stride,d.pixel_rows,sizeof d.pixel_rows);std::memcpy(vertices+i*6,d.vertices,sizeof d.vertices);}
    uint8_t poison[read_bytes];std::memset(poison,0xa5,sizeof poison);
    if(!c.buffer(c.vertices,sizeof vertices,VK_BUFFER_USAGE_VERTEX_BUFFER_BIT,vertices)||!c.buffer(c.vertex_ubo,sizeof vb,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT,vb)||!c.buffer(c.pixel_ubo,sizeof pb,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT,pb)||!c.buffer(c.upload,24,VK_BUFFER_USAGE_TRANSFER_SRC_BIT,bgra)||!c.buffer(c.readback,sizeof poison,VK_BUFFER_USAGE_TRANSFER_DST_BIT,poison,true))return false;
    // Exact verified original texture table: clamp/linear both, no mip/aniso.
    VkSamplerCreateInfo si{};si.sType=VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO;si.magFilter=si.minFilter=VK_FILTER_LINEAR;si.mipmapMode=VK_SAMPLER_MIPMAP_MODE_NEAREST;si.addressModeU=si.addressModeV=si.addressModeW=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE;si.maxAnisotropy=1;si.maxLod=0;CHECK(vkCreateSampler(c.d,&si,nullptr,&c.sampler));
    VkDescriptorPoolSize sizes[]{{VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,6},{VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,2}};VkDescriptorPoolCreateInfo pi{};pi.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO;pi.maxSets=2;pi.poolSizeCount=2;pi.pPoolSizes=sizes;CHECK(vkCreateDescriptorPool(c.d,&pi,nullptr,&c.descriptors));
    const VkDescriptorSetLayout layouts[]{c.flat.set_layout,c.textured.set_layout};VkDescriptorSetAllocateInfo ai{};ai.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO;ai.descriptorPool=c.descriptors;ai.descriptorSetCount=2;ai.pSetLayouts=layouts;CHECK(vkAllocateDescriptorSets(c.d,&ai,c.sets));
    for(unsigned i=0;i<2;++i){VkDescriptorBufferInfo b[]{{c.vertex_ubo.handle,i*2*stride,112},{c.vertex_ubo.handle,(i*2+1)*stride,32},{c.pixel_ubo.handle,i*stride,32}};VkDescriptorImageInfo image{c.sampler,c.tex.view,VK_IMAGE_LAYOUT_GENERAL};VkWriteDescriptorSet w[4]{};for(unsigned j=0;j<4;++j){w[j].sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET;w[j].dstSet=c.sets[i];w[j].dstBinding=j;w[j].descriptorCount=1;w[j].descriptorType=j<3?VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER:VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER;if(j<3)w[j].pBufferInfo=&b[j];else w[j].pImageInfo=&image;}vkUpdateDescriptorSets(c.d,4,w,0,nullptr);}
    const FrameGpuDraw commands[]{{&c.flat,0,6},{&c.textured,6*sizeof vertices[0],6}};
    return c.render(commands,2,3,2,25.f/255,59.f/255,117.f/255)&&pixels(c);
}
}
int main(){Context c;if(!bundle_ok()||!c.init()||!c.targets(3,2)||run_picture_draw(sink,&c)!=0)return 1;xsdk_log_write("GALAXY_NLYT_DRAW_GPU PASS actual Layout Picture Material Frame two forms, 12 vertices, source texture, GPU fence before release");return 0;}
