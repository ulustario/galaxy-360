/* SPDX-License-Identifier: GPL-3.0-only */
#define GALAXY_CAPTURE_PICTURE_AS_PROVIDER
#define GALAXY_GAME_FRAME_PASS_AS_PROVIDER
#include "../pass_probe/pass_gpu.cpp"
#include "capture_input.hpp"
namespace {
struct CaptureGpu : PassGpu {
    VkRenderPass draw_pass=VK_NULL_HANDLE;VkFramebuffer draw_fb=VK_NULL_HANDLE;
    ~CaptureGpu(){
        if(d&&in_flight){if(vkDeviceWaitIdle(d)!=VK_SUCCESS)return;in_flight=false;}
        if(d&&draw_fb)vkDestroyFramebuffer(d,draw_fb,nullptr);
        if(d&&draw_pass)vkDestroyRenderPass(d,draw_pass,nullptr);
    }
    bool make_draw_pass(){
        // Il clear già avvenuto resta in attachment; solo il draw originale
        // gira sopra quel colore. Alpha write mask originale screen è RGB.
        VkAttachmentDescription a{};a.format=colour_format;a.samples=VK_SAMPLE_COUNT_1_BIT;
        a.loadOp=VK_ATTACHMENT_LOAD_OP_LOAD;a.storeOp=VK_ATTACHMENT_STORE_OP_STORE;
        a.stencilLoadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE;a.stencilStoreOp=VK_ATTACHMENT_STORE_OP_DONT_CARE;
        a.initialLayout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL;a.finalLayout=VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;
        const VkAttachmentReference c{0,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL};
        VkSubpassDescription sub{};sub.pipelineBindPoint=VK_PIPELINE_BIND_POINT_GRAPHICS;sub.colorAttachmentCount=1;sub.pColorAttachments=&c;
        VkSubpassDependency dep{};dep.srcSubpass=0;dep.dstSubpass=VK_SUBPASS_EXTERNAL;
        dep.srcStageMask=VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT;dep.dstStageMask=VK_PIPELINE_STAGE_TRANSFER_BIT;
        dep.srcAccessMask=VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT;dep.dstAccessMask=VK_ACCESS_TRANSFER_READ_BIT;
        VkRenderPassCreateInfo ri{};ri.sType=VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO;ri.attachmentCount=1;ri.pAttachments=&a;
        ri.subpassCount=1;ri.pSubpasses=&sub;ri.dependencyCount=1;ri.pDependencies=&dep;
        CHECK(vkCreateRenderPass(d,&ri,nullptr,&draw_pass));
        VkFramebufferCreateInfo fi{};fi.sType=VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO;fi.renderPass=draw_pass;fi.attachmentCount=1;
        fi.pAttachments=&target.view;fi.width=fi.height=side;fi.layers=1;
        CHECK(vkCreateFramebuffer(d,&fi,nullptr,&draw_fb));return true;
    }
    bool bind_picture(const ScreenPictureDraw& f){
        constexpr VkColorComponentFlags rgb=VK_COLOR_COMPONENT_R_BIT|VK_COLOR_COMPONENT_G_BIT|VK_COLOR_COMPONENT_B_BIT;
        if(f.state.colour.colorWriteMask!=rgb)return false;
        const StateOverride state{f.state.raster,f.state.depth,f.state.multisample,f.state.colour};
        if(!make_draw_pass()||!pipeline(Program::ScreenPicture,textured,galaxy_picture_vert_spirv,GALAXY_PICTURE_VERT_SPIRV_BYTES,
            galaxy_picture_frag_spirv,GALAXY_PICTURE_FRAG_SPIRV_BYTES,&state,draw_pass))return false;
        constexpr size_t vertex_bytes=offsetof(VertexBlock,constants);
        static_assert(vertex_bytes==112&&sizeof f.pixel==80);
        if(!buffer(vertices,sizeof f.vertices,VK_BUFFER_USAGE_VERTEX_BUFFER_BIT,f.vertices)||
           !buffer(vertex_ubo,vertex_bytes,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT,&f.vertex)||
           !buffer(pixel_ubo,sizeof f.pixel,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT,&f.pixel))return false;
        CHECK(vkCreateSampler(d,&f.sampler,nullptr,&sampler));
        VkDescriptorPoolSize sizes[]{{VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,2},{VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,1}};
        VkDescriptorPoolCreateInfo pi{};pi.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO;pi.maxSets=1;pi.poolSizeCount=2;pi.pPoolSizes=sizes;
        CHECK(vkCreateDescriptorPool(d,&pi,nullptr,&descriptors));
        VkDescriptorSetAllocateInfo ai{};ai.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO;ai.descriptorPool=descriptors;ai.descriptorSetCount=1;ai.pSetLayouts=&textured.set_layout;
        CHECK(vkAllocateDescriptorSets(d,&ai,sets));
        const VkDescriptorBufferInfo v{vertex_ubo.handle,0,vertex_bytes},p{pixel_ubo.handle,0,sizeof f.pixel};
        // Immagine = target ID1 realmente scritto dal COPY_FRAME, non una
        // texture caricata CPU con i contenuti attesi.
        const VkDescriptorImageInfo i{sampler,capture[0].view,VK_IMAGE_LAYOUT_GENERAL};
        VkWriteDescriptorSet writes[3]{};
        for(unsigned n=0;n<3;++n){writes[n].sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET;writes[n].dstSet=sets[0];writes[n].dstBinding=n;writes[n].descriptorCount=1;writes[n].descriptorType=n<2?VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER:VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER;}
        writes[0].pBufferInfo=&v;writes[1].pBufferInfo=&p;writes[2].pImageInfo=&i;
        vkUpdateDescriptorSets(d,3,writes,0,nullptr);
        return true;
    }
    __attribute__((noinline)) bool execute(const NebulaFrameList& list,const ScreenPictureDraw& picture){
        if(!bind_picture(picture))return false;
        VkCommandBufferBeginInfo begin{};begin.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO;
        begin.flags=VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT;CHECK(vkBeginCommandBuffer(cmd,&begin));
        transition(target,VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,0,VK_ACCESS_TRANSFER_WRITE_BIT,
                   VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
        const VkClearColorValue seed{{.5f,.7f,.9f,0.f}};
        const VkImageSubresourceRange range{VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};
        vkCmdClearColorImage(cmd,target.handle,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,&seed,1,&range);
        VkImageLayout layout=VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL;
        VkAccessFlags access=VK_ACCESS_TRANSFER_WRITE_BIT;
        unsigned clears=0,copies=0,draws=0,shows=0;
        for(unsigned n=0;n<list.pass_count;++n){
            const auto& p=list.passes[n];
            if(p.kind==NEBULA_PASS_CLEAR){
                const bool with_depth=(p.clear_channels&NEBULA_CLEAR_DEPTH)!=0;
                if((clears==0)!=with_depth)return false;
                transition(target,layout,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,access,VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,
                           VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT);
                VkClearValue values[2]{};
                for(unsigned i=0;i<4;++i)values[0].color.float32[i]=float((p.clear_rgba>>(24-8*i))&255)/255.f;
                if(with_depth){if(p.clear_channels&NEBULA_CLEAR_ALPHA)return false;values[0].color.float32[3]=0;values[1].depthStencil={0,0};}
                else if(p.clear_channels!=(NEBULA_CLEAR_COLOR|NEBULA_CLEAR_ALPHA))return false;
                VkRenderPassBeginInfo rb{};rb.sType=VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO;
                rb.renderPass=with_depth?pass:colour_pass;rb.framebuffer=with_depth?fb:colour_fb;
                rb.renderArea={{0,0},{side,side}};rb.clearValueCount=with_depth?2:1;rb.pClearValues=values;
                vkCmdBeginRenderPass(cmd,&rb,VK_SUBPASS_CONTENTS_INLINE);vkCmdEndRenderPass(cmd);
                layout=VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;access=VK_ACCESS_TRANSFER_READ_BIT;++clears;
            }else if(p.kind==NEBULA_PASS_COPY_FRAME){
                if(p.target!=1||copies++||layout!=VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL)return false;
                transition(capture[0],VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,0,VK_ACCESS_TRANSFER_WRITE_BIT,
                           VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
                VkImageCopy copy{};copy.srcSubresource=copy.dstSubresource={VK_IMAGE_ASPECT_COLOR_BIT,0,0,1};copy.extent={side,side,1};
                vkCmdCopyImage(cmd,target.handle,layout,capture[0].handle,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,1,&copy);
                transition(capture[0],VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_GENERAL,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,
                           VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT);
            }else if(p.kind==NEBULA_PASS_DRAW){
                if(++draws!=1||copies!=1||clears!=3||p.item_count!=1||layout!=VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL)return false;
                transition(target,layout,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,access,
                           VK_ACCESS_COLOR_ATTACHMENT_READ_BIT|VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT);
                VkRenderPassBeginInfo rb{};rb.sType=VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO;
                rb.renderPass=draw_pass;rb.framebuffer=draw_fb;rb.renderArea={{0,0},{side,side}};
                vkCmdBeginRenderPass(cmd,&rb,VK_SUBPASS_CONTENTS_INLINE);
                const VkDeviceSize offset=0;
                vkCmdBindPipeline(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,textured.pipeline);
                vkCmdBindVertexBuffers(cmd,0,1,&vertices.handle,&offset);
                vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,textured.layout,0,1,sets,0,nullptr);
                vkCmdDraw(cmd,6,1,0,0);vkCmdEndRenderPass(cmd);
                layout=VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;
            }else if(p.kind==NEBULA_PASS_SHOW){
                if(n+1!=list.pass_count||++shows!=1||copies!=1||draws!=1||clears!=3)return false;
                transition(capture[0],VK_IMAGE_LAYOUT_GENERAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_SHADER_READ_BIT,VK_ACCESS_TRANSFER_READ_BIT,
                           VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
                VkBufferImageCopy copy{};copy.imageSubresource={VK_IMAGE_ASPECT_COLOR_BIT,0,0,1};copy.imageExtent={side,side,1};
                vkCmdCopyImageToBuffer(cmd,capture[0].handle,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,readback.handle,1,&copy);
                copy.bufferOffset=read_bytes;vkCmdCopyImageToBuffer(cmd,target.handle,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,readback.handle,1,&copy);
            }else return false;
        }
        VkBufferMemoryBarrier ready{};ready.sType=VK_STRUCTURE_TYPE_BUFFER_MEMORY_BARRIER;
        ready.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT;ready.dstAccessMask=VK_ACCESS_HOST_READ_BIT;
        ready.srcQueueFamilyIndex=ready.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED;ready.buffer=readback.handle;ready.size=2*read_bytes;
        vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,0,nullptr,1,&ready,0,nullptr);
        CHECK(vkEndCommandBuffer(cmd));VkSubmitInfo si{};si.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO;si.commandBufferCount=1;si.pCommandBuffers=&cmd;
        in_flight=true;CHECK(vkQueueSubmit(q,1,&si,fence));CHECK(vkWaitForFences(d,1,&fence,VK_TRUE,UINT64_C(10000000000)));in_flight=false;
        return verify_picture();
    }
    bool verify_picture(){
        void* mapped=nullptr;CHECK(vkMapMemory(d,readback.mem,0,VK_WHOLE_SIZE,0,&mapped));if(!mapped)return false;
        VkMappedMemoryRange mr{};mr.sType=VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE;mr.memory=readback.mem;mr.size=VK_WHOLE_SIZE;
        if(!ok(vkInvalidateMappedMemoryRanges(d,1,&mr),"picture invalidate")){vkUnmapMemory(d,readback.mem);return false;}
        const auto* px=static_cast<const uint8_t*>(mapped);
        constexpr uint32_t expected[]{PassInput::first_colour,(PassInput::first_colour&0xffffff00u)|(PassInput::final_colour&255u)};
        unsigned errors=0;
        for(unsigned i=0;i<2;++i)for(unsigned j=0;j<side*side;++j){
            const auto* p=px+i*read_bytes+4*j;uint32_t val=expected[i];
            const unsigned bgra[]{(val>>8)&255,(val>>16)&255,(val>>24)&255,val&255};
            bool mismatch=false;for(unsigned c=0;c<4;++c)mismatch|=std::abs(int(p[c])-int(bgra[c]))>1;
            if(mismatch){if(errors<4)xsdk_log_write("GALAXY_CAPTURE_PICTURE mismatch image=%u at=%u BGRA=%u,%u,%u,%u",i,j,p[0],p[1],p[2],p[3]);++errors;}
        }
        FILE* file=std::fopen("game:\\galaxy_capture_picture.bgra","wb");
        bool raw=file&&std::fwrite(px,1,2*read_bytes,file)==2*read_bytes;
        if(file)raw=std::fclose(file)==0&&raw;
        file=std::fopen("game:\\galaxy_capture_picture.ppm","wb");
        bool ppm=file&&std::fprintf(file,"P6\n128 64\n255\n")>0;
        for(unsigned y=0;y<side;++y){
            uint8_t row[2*side*3];
            for(unsigned i=0;i<2;++i)for(unsigned x=0;x<side;++x){
                const auto* p=px+i*read_bytes+(y*side+x)*4;auto* q=row+(i*side+x)*3;
                q[0]=p[2];q[1]=p[1];q[2]=p[0];
            }
            if(ppm)ppm=std::fwrite(row,1,sizeof row,file)==sizeof row;
        }
        if(file)ppm=std::fclose(file)==0&&ppm;
        vkUnmapMemory(d,readback.mem);
        const auto counts=v4x_shader_counts();
        xsdk_log_write("GALAXY_CAPTURE_PICTURE checked=8192 errors=%u raw=%u ppm=%u runtime_compiled=%u runtime_read=%u",errors,unsigned(raw),unsigned(ppm),counts.compiled,counts.read);
        return !errors&&raw&&ppm&&!counts.compiled&&!counts.read;
    }
};
bool capture_sink(void* p,const NebulaFrameList& list,const ScreenPictureDraw& f){return static_cast<CaptureGpu*>(p)->execute(list,f);}
}
int main(){
    CaptureGpu c;static CaptureInput input;
    if(!bundle_ok()||!c.init()||!c.resources(1,2)||!input.run_capture(capture_sink,&c,c.features,c.props.limits))return 1;
    xsdk_log_write("GALAXY_CAPTURE_PICTURE_GPU PASS original MR::drawScreenPicture target=1 draw=1 vertices=6 rows=5 capture=1 show=1 freed=1");
    return 0;
}
