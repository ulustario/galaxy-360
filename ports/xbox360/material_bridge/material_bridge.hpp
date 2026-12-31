/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include <nebula_frame_list.h>  // pinned upstream ABI, not a local copy
#include <vulkan/vulkan.h>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace galaxy::x360::material {
enum class Program : uint8_t { FlatColour, TexModulate, GlyphPicture, ScreenPicture };
enum class Result : uint8_t { Ok, Unsupported, Invalid };
struct alignas(16) Row {float x,y,z,w;};
struct alignas(16) VertexBlock {
    Row projection[4];  // already composed by draw_walker (row-major)
    Row eye[3];         // one resolved rigid draw matrix
    Row constants;      // flat rgba or tex_modulate params
};
struct alignas(16) PixelBlock { Row params; };
struct alignas(16) Vertex {Row position,colour,uv;};
struct InstanceEntry {uint32_t eye,previous,light,world;};
static_assert(sizeof(Row)==16&&sizeof(VertexBlock)==128&&sizeof(PixelBlock)==16);
static_assert(offsetof(VertexBlock,eye)==64&&offsetof(VertexBlock,constants)==112);
static_assert(sizeof(Vertex)==48&&offsetof(Vertex,colour)==16&&offsetof(Vertex,uv)==32);
static_assert(sizeof(InstanceEntry)==16);
struct RowSpan {const void* data=nullptr;size_t count=0;uint32_t absolute_base=0;};
struct Plan {
    Program program=Program::FlatColour;
    VertexBlock vertex{};
    PixelBlock pixel{};
    uint32_t texture=0;
    VkSamplerCreateInfo sampler{};
};
inline bool finite(Row v) {
    return std::isfinite(v.x)&&std::isfinite(v.y)&&std::isfinite(v.z)&&std::isfinite(v.w);
}
inline Result sampler_plan(const NebulaFrameTexture& source,const VkPhysicalDeviceFeatures& features,
                           const VkPhysicalDeviceLimits& limits,VkSamplerCreateInfo& out) {
    out={};
    if(!source.texture||source.wrap_s>2||source.wrap_t>2||source.min_linear>1||source.mag_linear>1||
       source.mip_filter>2||!std::isfinite(source.min_lod)||!std::isfinite(source.max_lod)||
       !std::isfinite(source.lod_bias)||source.min_lod<0||source.max_lod<source.min_lod)return Result::Invalid;
    if(std::fabs(source.lod_bias)>limits.maxSamplerLodBias||
       (source.anisotropy>1&&(!features.samplerAnisotropy||float(source.anisotropy)>limits.maxSamplerAnisotropy)))
        return Result::Unsupported;
    constexpr VkSamplerAddressMode wrap[]{VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,
        VK_SAMPLER_ADDRESS_MODE_REPEAT,VK_SAMPLER_ADDRESS_MODE_MIRRORED_REPEAT};
    out.sType=VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO;
    out.minFilter=source.min_linear?VK_FILTER_LINEAR:VK_FILTER_NEAREST;
    out.magFilter=source.mag_linear?VK_FILTER_LINEAR:VK_FILTER_NEAREST;
    out.mipmapMode=source.mip_filter==2?VK_SAMPLER_MIPMAP_MODE_LINEAR:VK_SAMPLER_MIPMAP_MODE_NEAREST;
    out.addressModeU=wrap[source.wrap_s];out.addressModeV=wrap[source.wrap_t];out.addressModeW=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE;
    out.mipLodBias=source.lod_bias;out.anisotropyEnable=source.anisotropy>1;
    out.maxAnisotropy=out.anisotropyEnable?float(source.anisotropy):1.0f;
    out.minLod=source.mip_filter?source.min_lod:0.0f;out.maxLod=source.mip_filter?source.max_lod:0.0f;
    out.compareOp=VK_COMPARE_OP_ALWAYS;out.borderColor=VK_BORDER_COLOR_FLOAT_TRANSPARENT_BLACK;
    return Result::Ok;
}
// draw.x from draw_walker already includes item.matrix for rigid draws.
// rows.absolute_base is walk_.rows_base; do not add item.matrix a second time.
inline Result resolve(Program program,const NebulaFrameItem& item,const InstanceEntry& instance,
                      RowSpan rows,const void* projection,const Row& material,
                      const NebulaFrameTexture* texture,const VkPhysicalDeviceFeatures& features,
                      const VkPhysicalDeviceLimits& limits,Plan& out) {
    out={};
    constexpr uint32_t unsupported=NEBULA_ITEM_RING|NEBULA_ITEM_INSTANCES|NEBULA_ITEM_PARTICLE|NEBULA_ITEM_WIDE;
    if(!(item.flags&NEBULA_ITEM_ONE_MATRIX)||(item.flags&unsupported))return Result::Unsupported;
    if(program!=Program::FlatColour&&program!=Program::TexModulate)return Result::Unsupported;
    if(!rows.data||!projection||rows.count>SIZE_MAX/sizeof(Row)||instance.eye<rows.absolute_base||!finite(material))return Result::Invalid;
    const size_t first=size_t(instance.eye-rows.absolute_base);
    // A real eye matrix owns six rows (3 position and 3 normal). This
    // material subset uses only the first three, but rejects broken records.
    if(first>rows.count||rows.count-first<6)return Result::Invalid;
    Plan p{};p.program=program;
    std::memcpy(p.vertex.projection,projection,sizeof p.vertex.projection);
    std::memcpy(p.vertex.eye,static_cast<const uint8_t*>(rows.data)+first*sizeof(Row),sizeof p.vertex.eye);
    for(unsigned i=0;i<4;++i)if(!finite(p.vertex.projection[i]))return Result::Invalid;
    for(unsigned i=0;i<3;++i)if(!finite(p.vertex.eye[i]))return Result::Invalid;
    p.vertex.constants=material;
    if(program==Program::TexModulate) {
        if(!texture)return Result::Invalid;
        const Result r=sampler_plan(*texture,features,limits,p.sampler);
        if(r!=Result::Ok)return r;
        p.texture=texture->texture;p.pixel.params=material;
    }
    out=p;return Result::Ok;
}
inline unsigned descriptor_layout(Program program,std::array<VkDescriptorSetLayoutBinding,3>& bindings) {
    bindings={};
    auto bind=[&](unsigned slot,VkDescriptorType type,VkShaderStageFlags stages) {
        bindings[slot]={slot,type,1,stages,nullptr};
    };
    bind(0,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,VK_SHADER_STAGE_VERTEX_BIT);
    if(program==Program::FlatColour)return 1;
    if(program!=Program::TexModulate&&program!=Program::GlyphPicture&&program!=Program::ScreenPicture)return 0;
    bind(1,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,VK_SHADER_STAGE_FRAGMENT_BIT);
    bind(2,VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,VK_SHADER_STAGE_FRAGMENT_BIT);
    return 3;
}
inline unsigned vertex_layout(Program program,VkVertexInputBindingDescription& stream,
                              std::array<VkVertexInputAttributeDescription,3>& attributes) {
    stream={0,sizeof(Vertex),VK_VERTEX_INPUT_RATE_VERTEX};attributes={};
    attributes[0]={0,0,VK_FORMAT_R32G32B32A32_SFLOAT,offsetof(Vertex,position)};
    if(program==Program::FlatColour)return 1;
    if(program!=Program::TexModulate&&program!=Program::GlyphPicture&&program!=Program::ScreenPicture)return 0;
    attributes[1]={1,0,VK_FORMAT_R32G32B32A32_SFLOAT,offsetof(Vertex,colour)};
    attributes[2]={2,0,VK_FORMAT_R32G32B32A32_SFLOAT,offsetof(Vertex,uv)};
    return 3;
}
struct Resources {
    VkBuffer vertex=VK_NULL_HANDLE,pixel=VK_NULL_HANDLE;
    VkDeviceSize vertex_offset=0,pixel_offset=0,vertex_bytes=0,pixel_bytes=0;
    VkImageView texture=VK_NULL_HANDLE;VkSampler sampler=VK_NULL_HANDLE;
};
inline bool valid_span(VkBuffer buffer,VkDeviceSize offset,VkDeviceSize capacity,VkDeviceSize bytes,VkDeviceSize alignment) {
    return buffer&&alignment&&offset%alignment==0&&offset<=capacity&&bytes<=capacity-offset;
}
// Caller owns all referenced buffers/images until fence. Writes are local
// to this call; descriptors must not be overwritten while replay is pending.
inline bool update_descriptors(Program program,VkDevice device,VkDescriptorSet set,const Resources& r,
                               VkDeviceSize alignment,PFN_vkUpdateDescriptorSets update) {
    if(!device||!set||!update||!valid_span(r.vertex,r.vertex_offset,r.vertex_bytes,sizeof(VertexBlock),alignment))return false;
    if(program!=Program::FlatColour&&program!=Program::TexModulate)return false;
    if(program==Program::TexModulate&&(!r.texture||!r.sampler||!valid_span(r.pixel,r.pixel_offset,r.pixel_bytes,sizeof(PixelBlock),alignment)))return false;
    const VkDescriptorBufferInfo vertex{r.vertex,r.vertex_offset,sizeof(VertexBlock)},pixel{r.pixel,r.pixel_offset,sizeof(PixelBlock)};
    const VkDescriptorImageInfo image{r.sampler,r.texture,VK_IMAGE_LAYOUT_GENERAL};
    std::array<VkWriteDescriptorSet,3> writes{};
    auto slot=[&](unsigned n,VkDescriptorType type,const VkDescriptorBufferInfo* buffer,const VkDescriptorImageInfo* view) {
        writes[n].sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET;writes[n].dstSet=set;writes[n].dstBinding=n;
        writes[n].descriptorCount=1;writes[n].descriptorType=type;writes[n].pBufferInfo=buffer;writes[n].pImageInfo=view;
    };
    slot(0,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,&vertex,nullptr);
    if(program==Program::TexModulate) {
        slot(1,VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,&pixel,nullptr);
        slot(2,VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,nullptr,&image);
    }
    update(device,program==Program::FlatColour?1:3,writes.data(),0,nullptr);
    return true;
}
}
