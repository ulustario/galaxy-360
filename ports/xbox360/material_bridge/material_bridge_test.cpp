/* SPDX-License-Identifier: GPL-3.0-only */
#include "material_bridge.hpp"
#include <cassert>
#include <cstdio>
#include <type_traits>
#include <limits>
using namespace galaxy::x360::material;
template<class T>T handle(uintptr_t n) {
    if constexpr(std::is_pointer_v<T>)return reinterpret_cast<T>(n);
    else return static_cast<T>(n);
}
static unsigned calls=0,last_count=0;
static VKAPI_ATTR void VKAPI_CALL capture(VkDevice device,uint32_t count,const VkWriteDescriptorSet* writes,
                                          uint32_t copies,const VkCopyDescriptorSet*) {
    assert(device&&copies==0&&(count==1||count==3));
    ++calls;last_count=count;
    for(unsigned i=0;i<count;++i)assert(writes[i].dstBinding==i&&writes[i].descriptorCount==1&&writes[i].dstSet);
    assert(writes[0].descriptorType==VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER&&writes[0].pBufferInfo->offset==64&&writes[0].pBufferInfo->range==128);
    if(count==3) {
        assert(writes[1].descriptorType==VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER&&writes[1].pBufferInfo->range==16);
        assert(writes[2].descriptorType==VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER&&
               writes[2].pImageInfo->imageLayout==VK_IMAGE_LAYOUT_GENERAL&&writes[2].pImageInfo->sampler);
    }
}
int main() {
    // Absolute row base 100, rigid selection already at row 106. item.matrix
    // must not be added again: it was baked into instance.eye by draw_walker.
    Row rows[12]{};
    rows[0]={9,9,9,9};rows[6]={2,0,0,1};rows[7]={0,3,0,-2};rows[8]={0,0,4,5};
    Row projection[4]{{1,0,0,0},{0,1,0,0},{0,0,1,0},{0,0,0,1}};
    NebulaFrameItem item{};item.flags=NEBULA_ITEM_ONE_MATRIX;item.matrix=7;
    InstanceEntry instance{106,0,0,0};
    VkPhysicalDeviceFeatures f{};VkPhysicalDeviceLimits limits{};
    limits.maxSamplerLodBias=4;limits.maxSamplerAnisotropy=16;
    Plan p{};
    assert(resolve(Program::FlatColour,item,instance,{rows,12,100},projection,{1,.5f,0,1},nullptr,f,limits,p)==Result::Ok);
    assert(p.vertex.eye[0].x==2&&p.vertex.eye[1].w==-2&&p.vertex.eye[2].z==4&&p.vertex.constants.y==.5f&&p.texture==0);
    // An unaligned cooked/native staging span is read by memcpy, not Row* alias.
    uint8_t misaligned[sizeof rows+1];std::memcpy(misaligned+1,rows,sizeof rows);
    assert(resolve(Program::FlatColour,item,instance,{misaligned+1,12,100},projection,{1,.5f,0,1},nullptr,f,limits,p)==Result::Ok);
    assert(p.vertex.eye[2].w==5);
    assert(resolve(Program::FlatColour,item,{99,0,0,0},{rows,12,100},projection,{1,0,0,1},nullptr,f,limits,p)==Result::Invalid);
    assert(resolve(Program::FlatColour,item,{107,0,0,0},{rows,12,100},projection,{1,0,0,1},nullptr,f,limits,p)==Result::Invalid);
    item.flags|=NEBULA_ITEM_INSTANCES;
    assert(resolve(Program::FlatColour,item,instance,{rows,12,100},projection,{1,0,0,1},nullptr,f,limits,p)==Result::Unsupported);
    item.flags=NEBULA_ITEM_ONE_MATRIX;
    NebulaFrameTexture tex{};tex.texture=42;tex.wrap_s=1;tex.wrap_t=2;tex.min_linear=1;tex.mip_filter=2;tex.max_lod=3;tex.lod_bias=.25f;
    assert(resolve(Program::TexModulate,item,instance,{rows,12,100},projection,{.5f,1,0,0},&tex,f,limits,p)==Result::Ok);
    assert(p.texture==42&&p.vertex.constants.x==.5f&&p.pixel.params.y==1&&p.sampler.addressModeU==VK_SAMPLER_ADDRESS_MODE_REPEAT&&
           p.sampler.addressModeV==VK_SAMPLER_ADDRESS_MODE_MIRRORED_REPEAT&&p.sampler.minFilter==VK_FILTER_LINEAR&&
           p.sampler.mipmapMode==VK_SAMPLER_MIPMAP_MODE_LINEAR&&p.sampler.maxLod==3);
    tex.anisotropy=4;assert(sampler_plan(tex,f,limits,p.sampler)==Result::Unsupported);
    f.samplerAnisotropy=VK_TRUE;assert(sampler_plan(tex,f,limits,p.sampler)==Result::Ok&&p.sampler.maxAnisotropy==4);
    tex.lod_bias=std::numeric_limits<float>::quiet_NaN();assert(sampler_plan(tex,f,limits,p.sampler)==Result::Invalid);
    std::array<VkDescriptorSetLayoutBinding,3> bindings{};assert(descriptor_layout(Program::FlatColour,bindings)==1);
    assert(descriptor_layout(Program::TexModulate,bindings)==3&&bindings[2].descriptorType==VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER);
    VkVertexInputBindingDescription stream{};std::array<VkVertexInputAttributeDescription,3> attrs{};
    assert(vertex_layout(Program::FlatColour,stream,attrs)==1);
    assert(vertex_layout(Program::TexModulate,stream,attrs)==3&&stream.stride==48&&attrs[2].offset==32);
    Resources r{};r.vertex=handle<VkBuffer>(1);r.vertex_offset=64;r.vertex_bytes=192;
    r.pixel=handle<VkBuffer>(2);r.pixel_offset=0;r.pixel_bytes=16;r.texture=handle<VkImageView>(3);r.sampler=handle<VkSampler>(4);
    auto device=handle<VkDevice>(5);auto set=handle<VkDescriptorSet>(6);
    assert(update_descriptors(Program::FlatColour,device,set,r,64,capture)&&last_count==1);
    assert(update_descriptors(Program::TexModulate,device,set,r,64,capture)&&last_count==3);
    r.vertex_offset=4;assert(!update_descriptors(Program::TexModulate,device,set,r,64,capture));
    r.vertex_offset=64;r.vertex_bytes=191;assert(!update_descriptors(Program::TexModulate,device,set,r,64,capture));
    assert(calls==2);
    std::puts("GALAXY_MATERIAL_UBO PASS: rigid row selection, singleton descriptors, bounded spans and sampler validation");
}
