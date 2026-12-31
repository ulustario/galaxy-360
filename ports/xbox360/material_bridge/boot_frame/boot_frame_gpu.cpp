/* SPDX-License-Identifier: GPL-3.0-only */
#define GALAXY_MATERIAL_RENDER_AS_PROVIDER
#include "../render_probe/material_render_probe.cpp"
#include "boot_frame.hpp"
namespace {
using namespace galaxy::x360::material;
struct BootGpu : Context {
    VkQueryPool query=VK_NULL_HANDLE;
    ~BootGpu(){if(d&&query){if(in_flight&&vkDeviceWaitIdle(d)!=VK_SUCCESS)return;vkDestroyQueryPool(d,query,nullptr);}}
    bool targets_only(){
        if(!image(target,colour_format,side,side,VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT|VK_IMAGE_USAGE_TRANSFER_DST_BIT,VK_IMAGE_ASPECT_COLOR_BIT,VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT)||
           !image(depth,depth_format,side,side,VK_IMAGE_USAGE_DEPTH_STENCIL_ATTACHMENT_BIT,VK_IMAGE_ASPECT_DEPTH_BIT|VK_IMAGE_ASPECT_STENCIL_BIT,VK_FORMAT_FEATURE_DEPTH_STENCIL_ATTACHMENT_BIT))return false;
        VkAttachmentDescription a[2]{};
        a[0].format=colour_format;a[0].samples=VK_SAMPLE_COUNT_1_BIT;a[0].loadOp=VK_ATTACHMENT_LOAD_OP_CLEAR;a[0].storeOp=VK_ATTACHMENT_STORE_OP_STORE;
        a[0].stencilLoadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE;a[0].stencilStoreOp=VK_ATTACHMENT_STORE_OP_DONT_CARE;a[0].initialLayout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL;a[0].finalLayout=VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;
        a[1].format=depth_format;a[1].samples=VK_SAMPLE_COUNT_1_BIT;a[1].loadOp=VK_ATTACHMENT_LOAD_OP_CLEAR;a[1].storeOp=VK_ATTACHMENT_STORE_OP_DONT_CARE;a[1].stencilLoadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE;a[1].stencilStoreOp=VK_ATTACHMENT_STORE_OP_DONT_CARE;a[1].initialLayout=VK_IMAGE_LAYOUT_UNDEFINED;a[1].finalLayout=VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL;
        const VkAttachmentReference c{0,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL},ds{1,VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL};
        VkSubpassDescription sub{};sub.pipelineBindPoint=VK_PIPELINE_BIND_POINT_GRAPHICS;sub.colorAttachmentCount=1;sub.pColorAttachments=&c;sub.pDepthStencilAttachment=&ds;
        VkSubpassDependency dep{};dep.srcSubpass=0;dep.dstSubpass=VK_SUBPASS_EXTERNAL;dep.srcStageMask=VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT;dep.dstStageMask=VK_PIPELINE_STAGE_TRANSFER_BIT;dep.srcAccessMask=VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT;dep.dstAccessMask=VK_ACCESS_TRANSFER_READ_BIT;
        VkRenderPassCreateInfo ri{};ri.sType=VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO;ri.attachmentCount=2;ri.pAttachments=a;ri.subpassCount=1;ri.pSubpasses=&sub;ri.dependencyCount=1;ri.pDependencies=&dep;
        CHECK(vkCreateRenderPass(d,&ri,nullptr,&pass));VkImageView views[]{target.view,depth.view};VkFramebufferCreateInfo fi{};fi.sType=VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO;fi.renderPass=pass;fi.attachmentCount=2;fi.pAttachments=views;fi.width=fi.height=side;fi.layers=1;
        CHECK(vkCreateFramebuffer(d,&fi,nullptr,&fb));
        VkQueryPoolCreateInfo qi{};qi.sType=VK_STRUCTURE_TYPE_QUERY_POOL_CREATE_INFO;qi.queryType=VK_QUERY_TYPE_OCCLUSION;qi.queryCount=1;CHECK(vkCreateQueryPool(d,&qi,nullptr,&query));return true;
    }
    bool resources(const BootFrame::Verified& f){
        const StateOverride st{f.state.raster,f.state.depth,f.state.multisample,f.state.colour};
        if(f.site.material.program!=Program::FlatColour||!pipeline(Program::FlatColour,flat,galaxy_flat_vert_spirv,GALAXY_FLAT_VERT_SPIRV_BYTES,galaxy_flat_frag_spirv,GALAXY_FLAT_FRAG_SPIRV_BYTES,&st))return false;
        uint8_t poison[2*read_bytes];std::memset(poison,0xe7,sizeof poison);
        if(!buffer(vertices,sizeof f.vertices,VK_BUFFER_USAGE_VERTEX_BUFFER_BIT,f.vertices)||!buffer(vertex_ubo,sizeof f.site.material.vertex,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT,&f.site.material.vertex)||!buffer(readback,sizeof poison,VK_BUFFER_USAGE_TRANSFER_DST_BIT,poison,true))return false;
        VkDescriptorPoolSize size{VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,1};VkDescriptorPoolCreateInfo pi{};pi.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO;pi.maxSets=1;pi.poolSizeCount=1;pi.pPoolSizes=&size;CHECK(vkCreateDescriptorPool(d,&pi,nullptr,&descriptors));
        VkDescriptorSetAllocateInfo ai{};ai.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO;ai.descriptorPool=descriptors;ai.descriptorSetCount=1;ai.pSetLayouts=&flat.set_layout;CHECK(vkAllocateDescriptorSets(d,&ai,sets));
        Resources r{};r.vertex=vertex_ubo.handle;r.vertex_bytes=vertex_ubo.bytes;
        return update_descriptors(Program::FlatColour,d,sets[0],r,props.limits.minUniformBufferOffsetAlignment,vkUpdateDescriptorSets);
    }
    bool render_boot(const BootFrame::Verified& f){
        if(f.clear_rgba||f.clear_channels!=(NEBULA_CLEAR_COLOR|NEBULA_CLEAR_DEPTH)||f.depth_channels!=NEBULA_CLEAR_DEPTH||f.site.geometry.draw_count!=6)return false;
        VkCommandBufferBeginInfo begin{};begin.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO;begin.flags=VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT;CHECK(vkBeginCommandBuffer(cmd,&begin));
        // Seme noto, non parte della lista originale: colore non nero e
        // alpha A5. Il CLEAR stock RGB+depth deve conservare quell'alpha.
        transition(target,VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,0,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
        const VkClearColorValue seed{{.5f,.7f,.9f,165.f/255.f}};const VkImageSubresourceRange range{VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};vkCmdClearColorImage(cmd,target.handle,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,&seed,1,&range);
        transition(target,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT);
        vkCmdResetQueryPool(cmd,query,0,1);
        VkClearValue clears[2]{};clears[0].color.float32[0]=float((f.clear_rgba>>24)&255)/255.f;clears[0].color.float32[1]=float((f.clear_rgba>>16)&255)/255.f;clears[0].color.float32[2]=float((f.clear_rgba>>8)&255)/255.f;clears[0].color.float32[3]=165.f/255.f;clears[1].depthStencil={0,0};
        VkRenderPassBeginInfo rb{};rb.sType=VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO;rb.renderPass=pass;rb.framebuffer=fb;rb.renderArea={{0,0},{side,side}};rb.clearValueCount=2;rb.pClearValues=clears;
        vkCmdBeginRenderPass(cmd,&rb,VK_SUBPASS_CONTENTS_INLINE);
        // Query di visibilità vera, non precisa (come implementata da V4X).
        // Esclude entrambi i CLEAR e dimostra che il quad nero rasterizza.
        const VkDeviceSize offset=0;
        const auto draw=[&](){
            // Medesimi byte originali e medesimo comando in entrambi i pass.
            vkCmdBindPipeline(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,flat.pipeline);vkCmdBindVertexBuffers(cmd,0,1,&vertices.handle,&offset);vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,flat.layout,0,1,sets,0,nullptr);vkCmdDraw(cmd,f.site.geometry.draw_count,1,0,0);
        };
        vkCmdBeginQuery(cmd,query,0,0);draw();vkCmdEndQuery(cmd,query,0);
        VkClearAttachment dc{};dc.aspectMask=VK_IMAGE_ASPECT_DEPTH_BIT;dc.clearValue.depthStencil={0,0};const VkClearRect rect{{{0,0},{side,side}},0,1};vkCmdClearAttachments(cmd,1,&dc,1,&rect);
        vkCmdEndRenderPass(cmd);
        // SHOW: il sink conserva la lettura del frame originale ordinato.
        VkBufferImageCopy copy{};copy.imageSubresource={VK_IMAGE_ASPECT_COLOR_BIT,0,0,1};copy.imageExtent={side,side,1};vkCmdCopyImageToBuffer(cmd,target.handle,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,readback.handle,1,&copy);
        // Replay diagnostico DISTINTO, non un secondo frame stock: dopo la
        // copia della prima immagine, inizializza RGB non nero e usa di
        // nuovo esattamente il DRAW catturato (stesse risorse, stato, UBO,
        // geometria), poi il clear depth originale. Un solo pixel non
        // rasterizzato conserverebbe il colore veleno e fallirebbe l'oracolo.
        transition(target,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,VK_ACCESS_TRANSFER_READ_BIT,VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT);
        clears[0].color.float32[0]=.25f;clears[0].color.float32[1]=.5f;clears[0].color.float32[2]=.75f;
        vkCmdBeginRenderPass(cmd,&rb,VK_SUBPASS_CONTENTS_INLINE);draw();vkCmdClearAttachments(cmd,1,&dc,1,&rect);vkCmdEndRenderPass(cmd);
        copy.bufferOffset=read_bytes;vkCmdCopyImageToBuffer(cmd,target.handle,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,readback.handle,1,&copy);
        VkBufferMemoryBarrier ready{};ready.sType=VK_STRUCTURE_TYPE_BUFFER_MEMORY_BARRIER;ready.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT;ready.dstAccessMask=VK_ACCESS_HOST_READ_BIT;ready.srcQueueFamilyIndex=ready.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED;ready.buffer=readback.handle;ready.size=2*read_bytes;
        vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,0,nullptr,1,&ready,0,nullptr);CHECK(vkEndCommandBuffer(cmd));VkSubmitInfo si{};si.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO;si.commandBufferCount=1;si.pCommandBuffers=&cmd;in_flight=true;CHECK(vkQueueSubmit(q,1,&si,fence));CHECK(vkWaitForFences(d,1,&fence,VK_TRUE,UINT64_C(10000000000)));in_flight=false;
        uint64_t result=0;CHECK(vkGetQueryPoolResults(d,query,0,1,sizeof result,&result,sizeof result,VK_QUERY_RESULT_64_BIT|VK_QUERY_RESULT_WAIT_BIT));
        return verify_pixels(result);
    }
    bool verify_pixels(uint64_t visibility){
        void* mapped=nullptr;CHECK(vkMapMemory(d,readback.mem,0,VK_WHOLE_SIZE,0,&mapped));if(!mapped)return false;
        VkMappedMemoryRange mr{};mr.sType=VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE;mr.memory=readback.mem;mr.size=VK_WHOLE_SIZE;if(!ok(vkInvalidateMappedMemoryRanges(d,1,&mr),"boot invalidate")){vkUnmapMemory(d,readback.mem);return false;}
        auto px=static_cast<const uint8_t*>(mapped);
        unsigned errors[2]{};bool raw[2]{},ppm[2]{};
        const char* const raw_names[]{"game:\\galaxy_boot_frame.bgra","game:\\galaxy_boot_frame_draw.bgra"};
        const char* const ppm_names[]{"game:\\galaxy_boot_frame.ppm","game:\\galaxy_boot_frame_draw.ppm"};
        for(unsigned n=0;n<2;++n){
            const auto* slice=px+n*read_bytes;
            for(unsigned i=0;i<side*side;++i){const auto* p=slice+4*i;if(p[0]||p[1]||p[2]||p[3]!=165)++errors[n];}
            FILE* file=std::fopen(raw_names[n],"wb");raw[n]=file&&std::fwrite(slice,1,read_bytes,file)==read_bytes;if(file)raw[n]=std::fclose(file)==0&&raw[n];
            file=std::fopen(ppm_names[n],"wb");ppm[n]=file&&std::fprintf(file,"P6\n64 64\n255\n")>0;
            for(unsigned y=0;y<side&&ppm[n];++y){uint8_t row[side*3];for(unsigned x=0;x<side;++x){const auto* p=slice+4*(y*side+x);row[x*3]=p[2];row[x*3+1]=p[1];row[x*3+2]=p[0];}ppm[n]=std::fwrite(row,1,sizeof row,file)==sizeof row;}
            if(file)ppm[n]=std::fclose(file)==0&&ppm[n];
        }
        vkUnmapMemory(d,readback.mem);const auto counts=v4x_shader_counts();
        xsdk_log_write("GALAXY_BOOT_FRAME checked=4096 errors=%u occlusion=%u alpha=165 raw=%u ppm=%u runtime_compiled=%u runtime_read=%u",errors[0],unsigned(visibility),unsigned(raw[0]),unsigned(ppm[0]),counts.compiled,counts.read);
        xsdk_log_write("GALAXY_BOOT_FRAME_DRAW_REPLAY checked=4096 errors=%u raw=%u ppm=%u",errors[1],unsigned(raw[1]),unsigned(ppm[1]));
        // V4X legge SC_VIZ_QUERY_STATUS via REG_TO_MEM dopo il vero fence.
        // Xenia 1abdb0b risolve la visibilità solo nella predicazione interna,
        // non proietta il risultato nel registro letto dal guest.
        bool visibility_ok = visibility==1;
#if defined(GALAXY_BOOT_FRAME_XENIA_VIZ_DIAGNOSTIC)
        visibility_ok = visibility==0;
        if(visibility_ok)
            xsdk_log_write("GALAXY_BOOT_FRAME_XENIA_VIZ_UNSUPPORTED pin=1abdb0b observed=0 coverage=draw_replay");
#endif
        return !errors[0]&&!errors[1]&&visibility_ok&&raw[0]&&raw[1]&&ppm[0]&&ppm[1]&&!counts.compiled&&!counts.read;
    }
};
}
bool galaxy_boot_render(const BootFrame::Verified& f){BootGpu g;return bundle_ok()&&g.init()&&g.targets_only()&&g.resources(f)&&g.render_boot(f);}
