/* SPDX-License-Identifier: GPL-3.0-only */
// Reuse the prior verified Vulkan4Xenon device/queue, descriptors, upload,
// fence and readback implementation; no hand-authored ABI records or UBO.
#define GALAXY_MATERIAL_RENDER_AS_PROVIDER
#include "../render_probe/material_render_probe.cpp"
#include "frame_render_input.hpp"
namespace {
StateOverride state_override(const SiteState& s){return {s.raster,s.depth,s.multisample,s.colour};}
bool real_resources(Context& c,const RealFrameInput& f,FrameGpuDraw (&commands)[4]) {
    const auto flat=state_override(f.draws[0].state),tex=state_override(f.draws[2].state),alpha=state_override(f.draws[3].state);
    if(f.draw_count!=4||f.draws[0].site.state!=f.draws[1].site.state||
       !c.pipeline(Program::FlatColour,c.flat,galaxy_flat_vert_spirv,GALAXY_FLAT_VERT_SPIRV_BYTES,
            galaxy_flat_frag_spirv,GALAXY_FLAT_FRAG_SPIRV_BYTES,&flat)||
       !c.pipeline(Program::TexModulate,c.textured,galaxy_texmod_vert_spirv,GALAXY_TEXMOD_VERT_SPIRV_BYTES,
            galaxy_texmod_frag_spirv,GALAXY_TEXMOD_FRAG_SPIRV_BYTES,&tex)||
       !c.pipeline(Program::TexModulate,c.textured_alpha,galaxy_texmod_vert_spirv,GALAXY_TEXMOD_VERT_SPIRV_BYTES,
            galaxy_texmod_frag_spirv,GALAXY_TEXMOD_FRAG_SPIRV_BYTES,&alpha))return false;
    constexpr size_t stride=256;
    const auto alignment=c.props.limits.minUniformBufferOffsetAlignment;
    if(!alignment||stride%alignment||sizeof(VertexBlock)>stride||sizeof(PixelBlock)>stride)return false;
    // Data actually emitted by Frame::end, never synthesized UBO/geometry.
    alignas(256) uint8_t vertex_blocks[4*stride]{},pixel_blocks[2*stride]{};
    Vertex vertices[24]{};
    for(unsigned n=0;n<4;++n) {
        const auto& d=f.draws[n];const auto& m=d.site.material;
        if(d.site.geometry.draw_count!=6||m.program!=(n<2?Program::FlatColour:Program::TexModulate))return false;
        std::memcpy(vertices+n*6,d.vertices,6*sizeof(Vertex));
        std::memcpy(vertex_blocks+n*stride,&m.vertex,sizeof(VertexBlock));
        auto* p=n<2?&c.flat:n==2?&c.textured:&c.textured_alpha;
        commands[n]={p,n*6*sizeof(Vertex),6};
        if(n>=2) {
            if(m.texture!=f.texture)return false;
            std::memcpy(pixel_blocks+(n-2)*stride,&m.pixel,sizeof(PixelBlock));
            if(!c.sampler)CHECK(vkCreateSampler(c.d,&m.sampler,nullptr,&c.sampler));
            else {
                const auto& a=m.sampler;const auto& b=f.draws[2].site.material.sampler;
                if(a.magFilter!=b.magFilter||a.minFilter!=b.minFilter||a.mipmapMode!=b.mipmapMode||
                   a.addressModeU!=b.addressModeU||a.addressModeV!=b.addressModeV||a.addressModeW!=b.addressModeW||
                   a.mipLodBias!=b.mipLodBias||a.anisotropyEnable!=b.anisotropyEnable||a.maxAnisotropy!=b.maxAnisotropy||
                   a.minLod!=b.minLod||a.maxLod!=b.maxLod||a.compareEnable!=b.compareEnable||
                   a.compareOp!=b.compareOp||a.borderColor!=b.borderColor||a.unnormalizedCoordinates!=b.unnormalizedCoordinates)return false;
            }
        }
    }
    uint8_t poison[read_bytes];std::memset(poison,0xa5,sizeof poison);
    if(!c.buffer(c.vertices,sizeof vertices,VK_BUFFER_USAGE_VERTEX_BUFFER_BIT,vertices)||
       !c.buffer(c.vertex_ubo,sizeof vertex_blocks,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT,vertex_blocks)||
       !c.buffer(c.pixel_ubo,sizeof pixel_blocks,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT,pixel_blocks)||
       !c.buffer(c.upload,sizeof f.texels,VK_BUFFER_USAGE_TRANSFER_SRC_BIT,f.texels)||
       !c.buffer(c.readback,sizeof poison,VK_BUFFER_USAGE_TRANSFER_DST_BIT,poison,true))return false;
    VkDescriptorPoolSize sizes[]{{VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,6},{VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,2}};
    VkDescriptorPoolCreateInfo pi{};pi.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO;
    pi.maxSets=4;pi.poolSizeCount=2;pi.pPoolSizes=sizes;CHECK(vkCreateDescriptorPool(c.d,&pi,nullptr,&c.descriptors));
    VkDescriptorSetLayout layouts[]{c.flat.set_layout,c.flat.set_layout,c.textured.set_layout,c.textured_alpha.set_layout};
    VkDescriptorSetAllocateInfo ai{};ai.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO;
    ai.descriptorPool=c.descriptors;ai.descriptorSetCount=4;ai.pSetLayouts=layouts;
    CHECK(vkAllocateDescriptorSets(c.d,&ai,c.sets));
    for(unsigned n=0;n<4;++n) {
        Resources r{};r.vertex=c.vertex_ubo.handle;r.vertex_offset=n*stride;r.vertex_bytes=c.vertex_ubo.bytes;
        if(n>=2) {r.pixel=c.pixel_ubo.handle;r.pixel_offset=(n-2)*stride;r.pixel_bytes=c.pixel_ubo.bytes;r.texture=c.tex.view;r.sampler=c.sampler;}
        if(!update_descriptors(f.draws[n].site.material.program,c.d,c.sets[n],r,alignment,vkUpdateDescriptorSets))return false;
    }
    return true;
}
bool verify_real(Context& c) {
    void* ptr=nullptr;CHECK(vkMapMemory(c.d,c.readback.mem,0,VK_WHOLE_SIZE,0,&ptr));if(!ptr)return false;
    VkMappedMemoryRange mr{};mr.sType=VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE;mr.memory=c.readback.mem;mr.size=VK_WHOLE_SIZE;
    if(!ok(vkInvalidateMappedMemoryRanges(c.d,1,&mr),"real frame invalidate")){vkUnmapMemory(c.d,c.readback.mem);return false;}
    const auto* pixels=static_cast<const uint8_t*>(ptr);unsigned errors=0;
    for(unsigned y=0;y<side;++y)for(unsigned x=0;x<side;++x) {
        int r=0,g=0,b=255,a=255;
        // Independent screen-space oracle for actual game-emitted draws:
        // opaque red wins reversed-depth test; upper texture discards alpha0;
        // lower texture overrides alpha .5 and blends into blue background.
        if(x>=8&&x<24&&y>=8&&y<24){r=255;b=0;}
        const bool upper=x>=32&&x<56&&y>=8&&y<32,lower=x>=32&&x<56&&y>=40&&y<56;
        if(upper||lower) {
            const bool left=x<44,top=upper?y<20:y<48;
            const int sr=left||!top?255:0,sg=top||!left?128:0,sb=left&&top?255:0;
            if(lower){r=(sr+1)/2;g=(sg+1)/2;b=(sb+256)/2;}
            else if(left||!top){r=sr;g=sg;b=sb;}
            // Real screen pass writes RGB only: alpha stays clear value.
        }
        const int expected[]{b,g,r,a};const auto* src=pixels+(y*side+x)*4;
        for(unsigned k=0;k<4;++k)if(std::abs(int(src[k])-expected[k])>1){
            if(errors<5)xsdk_log_write("GALAXY_REAL_FRAME_GPU mismatch %u,%u channel=%u expected=%d got=%u",x,y,k,expected[k],src[k]);
            ++errors;break;
        }
    }
    FILE* ppm=std::fopen("game:\\galaxy_real_frame_gpu.ppm","wb");bool written=false;
    if(ppm) {
        written=std::fprintf(ppm,"P6\n64 64\n255\n")>0;
        for(unsigned y=0;y<side&&written;++y) {
            uint8_t row[side*3];for(unsigned x=0;x<side;++x){
                const auto* src=pixels+(y*side+x)*4;row[3*x]=src[2];row[3*x+1]=src[1];row[3*x+2]=src[0];
            }
            written=std::fwrite(row,1,sizeof row,ppm)==sizeof row;
        }
        written=std::fclose(ppm)==0&&written;
    }
    vkUnmapMemory(c.d,c.readback.mem);
    const auto counts=v4x_shader_counts();
    xsdk_log_write("GALAXY_REAL_FRAME_GPU checked=4096 errors=%u ppm=%u runtime_compiled=%u runtime_read=%u",
        errors,unsigned(written),counts.compiled,counts.read);
    return !errors&&written&&!counts.compiled&&!counts.read;
}
bool sink(void* user,const RealFrameInput& f) {
    auto& c=*static_cast<Context*>(user);FrameGpuDraw commands[4]{};
    if(!real_resources(c,f,commands)){xsdk_log_write("GALAXY_REAL_FRAME_GPU FAIL resources");return false;}
    if(!c.render(commands)){xsdk_log_write("GALAXY_REAL_FRAME_GPU FAIL render/fence");return false;}
    return verify_real(c);
}
}
int main() {
    Context c;
    if(!bundle_ok()||!c.init()||!c.targets())return 1;
    // Keep service table alive across game static destructors.
    static RealFrameInput input;
    if(!input.run(sink,&c,c.features,c.props.limits)) {
        xsdk_log_write("GALAXY_REAL_FRAME_GPU FAIL original submission complete=%u error=%u draws=%u texture_reg=%u freed=%u",
            unsigned(input.complete),unsigned(input.error),input.draw_count,input.registrations,input.freed);
        return 1;
    }
    xsdk_log_write("GALAXY_REAL_FRAME_GPU PASS: original TypedDraw Frame::end, 4 draws, 24 vertices, GPU fence before release, texture register/free");
    return 0;
}
