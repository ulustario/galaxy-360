/* SPDX-License-Identifier: GPL-3.0-only */
// Solo CLEAR/COPY_FRAME/SHOW senza draw, tre immagini offscreen.
#define GALAXY_MATERIAL_RENDER_AS_PROVIDER
#include "../render_probe/material_render_probe.cpp"
#include "pass_input.hpp"
namespace {
struct PassGpu : Context {
    Image capture[2]{};
    VkRenderPass colour_pass=VK_NULL_HANDLE;
    VkFramebuffer colour_fb=VK_NULL_HANDLE;
    ~PassGpu(){
        if(d&&in_flight){if(vkDeviceWaitIdle(d)!=VK_SUCCESS)return;in_flight=false;}
        if(!d)return;
        if(colour_fb)vkDestroyFramebuffer(d,colour_fb,nullptr);
        if(colour_pass)vkDestroyRenderPass(d,colour_pass,nullptr);
        for(auto& i:capture)destroy(i);
    }
    bool make_pass(bool with_depth,VkRenderPass& rp,VkFramebuffer& frame){
        VkAttachmentDescription a[2]{};
        a[0].format=colour_format;a[0].samples=VK_SAMPLE_COUNT_1_BIT;
        a[0].loadOp=VK_ATTACHMENT_LOAD_OP_CLEAR;a[0].storeOp=VK_ATTACHMENT_STORE_OP_STORE;
        a[0].stencilLoadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE;a[0].stencilStoreOp=VK_ATTACHMENT_STORE_OP_DONT_CARE;
        a[0].initialLayout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL;a[0].finalLayout=VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;
        a[1].format=depth_format;a[1].samples=VK_SAMPLE_COUNT_1_BIT;
        a[1].loadOp=VK_ATTACHMENT_LOAD_OP_CLEAR;a[1].storeOp=VK_ATTACHMENT_STORE_OP_STORE;
        a[1].stencilLoadOp=VK_ATTACHMENT_LOAD_OP_CLEAR;a[1].stencilStoreOp=VK_ATTACHMENT_STORE_OP_STORE;
        a[1].initialLayout=VK_IMAGE_LAYOUT_UNDEFINED;a[1].finalLayout=VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL;
        const VkAttachmentReference c{0,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL},ds{1,VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL};
        VkSubpassDescription sub{};sub.pipelineBindPoint=VK_PIPELINE_BIND_POINT_GRAPHICS;
        sub.colorAttachmentCount=1;sub.pColorAttachments=&c;sub.pDepthStencilAttachment=with_depth?&ds:nullptr;
        VkSubpassDependency dep{};dep.srcSubpass=0;dep.dstSubpass=VK_SUBPASS_EXTERNAL;
        dep.srcStageMask=VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT;dep.dstStageMask=VK_PIPELINE_STAGE_TRANSFER_BIT;
        dep.srcAccessMask=VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT;dep.dstAccessMask=VK_ACCESS_TRANSFER_READ_BIT;
        VkRenderPassCreateInfo ri{};ri.sType=VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO;ri.attachmentCount=with_depth?2:1;
        ri.pAttachments=a;ri.subpassCount=1;ri.pSubpasses=&sub;ri.dependencyCount=1;ri.pDependencies=&dep;
        CHECK(vkCreateRenderPass(d,&ri,nullptr,&rp));
        VkImageView views[]{target.view,depth.view};VkFramebufferCreateInfo fi{};fi.sType=VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO;
        fi.renderPass=rp;fi.attachmentCount=ri.attachmentCount;fi.pAttachments=views;fi.width=fi.height=side;fi.layers=1;
        CHECK(vkCreateFramebuffer(d,&fi,nullptr,&frame));return true;
    }
    bool resources(unsigned capture_count=2,unsigned result_count=3){
        if(capture_count==0||capture_count>2||result_count!=capture_count+1)return false;
        if(!image(target,colour_format,side,side,VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT|VK_IMAGE_USAGE_TRANSFER_DST_BIT|VK_IMAGE_USAGE_SAMPLED_BIT,
            VK_IMAGE_ASPECT_COLOR_BIT,VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT|VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT)||
           !image(depth,depth_format,side,side,VK_IMAGE_USAGE_DEPTH_STENCIL_ATTACHMENT_BIT,
            VK_IMAGE_ASPECT_DEPTH_BIT|VK_IMAGE_ASPECT_STENCIL_BIT,VK_FORMAT_FEATURE_DEPTH_STENCIL_ATTACHMENT_BIT))return false;
        for(unsigned n=0;n<capture_count;++n)if(!image(capture[n],colour_format,side,side,VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT|VK_IMAGE_USAGE_TRANSFER_DST_BIT|VK_IMAGE_USAGE_SAMPLED_BIT,
            VK_IMAGE_ASPECT_COLOR_BIT,VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT|VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT))return false;
        static uint8_t poison[3*read_bytes];std::memset(poison,0xa5,sizeof poison);
        return make_pass(true,pass,fb)&&make_pass(false,colour_pass,colour_fb)&&
            buffer(readback,result_count*read_bytes,VK_BUFFER_USAGE_TRANSFER_DST_BIT,poison,true);
    }
    __attribute__((noinline)) bool render_list(const NebulaFrameList& list){
        if(!PassInput::valid(list))return false;
        VkCommandBufferBeginInfo begin{};begin.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO;
        begin.flags=VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT;
        CHECK(vkBeginCommandBuffer(cmd,&begin));
        // Alpha iniziale noto 0, RGB non nero. L'unico clear parziale
        // ammesso nel gate conserva quell'alpha; altri clear parziali rifiutati.
        transition(target,VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,0,VK_ACCESS_TRANSFER_WRITE_BIT,
                   VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
        const VkClearColorValue seed{{.5f,.7f,.9f,0.f}};
        const VkImageSubresourceRange range{VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};
        vkCmdClearColorImage(cmd,target.handle,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,&seed,1,&range);
        VkImageLayout layout=VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL;
        VkAccessFlags access=VK_ACCESS_TRANSFER_WRITE_BIT;
        unsigned clears=0,copies=0,shows=0;
        for(unsigned n=0;n<list.pass_count;++n){
            const auto& p=list.passes[n];
            if(p.kind==NEBULA_PASS_CLEAR){
                const bool with_depth=(p.clear_channels&NEBULA_CLEAR_DEPTH)!=0;
                if((clears==0)!=with_depth)return false;
                transition(target,layout,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,access,VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,
                           VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT);
                VkClearValue values[2]{};
                for(unsigned i=0;i<4;++i)values[0].color.float32[i]=float((p.clear_rgba>>(24-8*i))&255)/255.f;
                if(with_depth){
                    if(p.clear_channels&NEBULA_CLEAR_ALPHA)return false;
                    values[0].color.float32[3]=0; // noto dall'inizializzazione
                    values[1].depthStencil={0,0}; // far nella depth invertita del bridge
                }else if(p.clear_channels!=(NEBULA_CLEAR_COLOR|NEBULA_CLEAR_ALPHA))return false;
                VkRenderPassBeginInfo rb{};rb.sType=VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO;
                rb.renderPass=with_depth?pass:colour_pass;rb.framebuffer=with_depth?fb:colour_fb;
                rb.renderArea={{0,0},{side,side}};rb.clearValueCount=with_depth?2:1;rb.pClearValues=values;
                vkCmdBeginRenderPass(cmd,&rb,VK_SUBPASS_CONTENTS_INLINE);vkCmdEndRenderPass(cmd);
                layout=VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;access=VK_ACCESS_TRANSFER_READ_BIT;++clears;
            }else if(p.kind==NEBULA_PASS_COPY_FRAME){
                if(p.target!=copies+1||copies>=2||layout!=VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL)return false;
                auto& dest=capture[copies++];
                transition(dest,VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,0,VK_ACCESS_TRANSFER_WRITE_BIT,
                           VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
                VkImageCopy copy{};copy.srcSubresource=copy.dstSubresource={VK_IMAGE_ASPECT_COLOR_BIT,0,0,1};copy.extent={side,side,1};
                vkCmdCopyImage(cmd,target.handle,layout,dest.handle,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,1,&copy);
                transition(dest,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT,
                           VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
            }else if(p.kind==NEBULA_PASS_SHOW){
                if(n+1!=list.pass_count||++shows!=1||copies!=2||clears!=3)return false;
                // Solo ora, dopo l'ultimo clear, legge entrambe le snapshot:
                // una copia alias o tardiva produrrà pixel errati.
                VkBufferImageCopy copy{};copy.imageSubresource={VK_IMAGE_ASPECT_COLOR_BIT,0,0,1};copy.imageExtent={side,side,1};
                for(unsigned i=0;i<3;++i){
                    copy.bufferOffset=i*read_bytes;
                    vkCmdCopyImageToBuffer(cmd,i<2?capture[i].handle:target.handle,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,readback.handle,1,&copy);
                }
            }else return false;
        }
        VkBufferMemoryBarrier ready{};ready.sType=VK_STRUCTURE_TYPE_BUFFER_MEMORY_BARRIER;
        ready.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT;ready.dstAccessMask=VK_ACCESS_HOST_READ_BIT;
        ready.srcQueueFamilyIndex=ready.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED;ready.buffer=readback.handle;ready.size=3*read_bytes;
        vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,0,nullptr,1,&ready,0,nullptr);
        CHECK(vkEndCommandBuffer(cmd));VkSubmitInfo si{};si.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO;si.commandBufferCount=1;si.pCommandBuffers=&cmd;
        in_flight=true;CHECK(vkQueueSubmit(q,1,&si,fence));CHECK(vkWaitForFences(d,1,&fence,VK_TRUE,UINT64_C(10000000000)));in_flight=false;
        return verify_pixels();
    }
    bool verify_pixels(){
        void* mapped=nullptr;CHECK(vkMapMemory(d,readback.mem,0,VK_WHOLE_SIZE,0,&mapped));if(!mapped)return false;
        VkMappedMemoryRange mr{};mr.sType=VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE;mr.memory=readback.mem;mr.size=VK_WHOLE_SIZE;
        if(!ok(vkInvalidateMappedMemoryRanges(d,1,&mr),"pass invalidate")){vkUnmapMemory(d,readback.mem);return false;}
        const auto* px=static_cast<const uint8_t*>(mapped);
        constexpr uint32_t expected[]{0,PassInput::first_colour,PassInput::final_colour};
        unsigned errors=0;
        for(unsigned i=0;i<3;++i)for(unsigned j=0;j<side*side;++j){
            const auto* p=px+i*read_bytes+4*j;uint32_t val=expected[i];
            const unsigned bgra[]{(val>>8)&255,(val>>16)&255,(val>>24)&255,val&255};
            bool mismatch=false;for(unsigned c=0;c<4;++c)mismatch|=std::abs(int(p[c])-int(bgra[c]))>1;
            if(mismatch){if(errors<4)xsdk_log_write("GALAXY_GAME_FRAME mismatch snapshot=%u at=%u BGRA=%u,%u,%u,%u",i,j,p[0],p[1],p[2],p[3]);++errors;}
        }
        FILE* file=std::fopen("game:\\galaxy_game_frame.bgra","wb");
        bool raw=file&&std::fwrite(px,1,3*read_bytes,file)==3*read_bytes;
        if(file)raw=std::fclose(file)==0&&raw;
        file=std::fopen("game:\\galaxy_game_frame.ppm","wb");
        bool ppm=file&&std::fprintf(file,"P6\n192 64\n255\n")>0;
        for(unsigned y=0;y<side;++y){
            uint8_t row[3*side*3];
            for(unsigned i=0;i<3;++i)for(unsigned x=0;x<side;++x){
                const auto* p=px+i*read_bytes+(y*side+x)*4;auto* q=row+(i*side+x)*3;
                q[0]=p[2];q[1]=p[1];q[2]=p[0];
            }
            if(ppm)ppm=std::fwrite(row,1,sizeof row,file)==sizeof row;
        }
        if(file)ppm=std::fclose(file)==0&&ppm;
        vkUnmapMemory(d,readback.mem);
        const auto counts=v4x_shader_counts();
        xsdk_log_write("GALAXY_GAME_FRAME checked=12288 errors=%u raw=%u ppm=%u runtime_compiled=%u runtime_read=%u",errors,unsigned(raw),unsigned(ppm),counts.compiled,counts.read);
        return !errors&&raw&&ppm&&!counts.compiled&&!counts.read;
    }
};
#if !defined(GALAXY_GAME_FRAME_PASS_AS_PROVIDER)
bool sink(void* p,const NebulaFrameList& list){return static_cast<PassGpu*>(p)->render_list(list);}
#endif
}
#if !defined(GALAXY_GAME_FRAME_PASS_AS_PROVIDER)
int main(){
    PassGpu c;static PassInput input;
    if(!bundle_ok()||!c.init()||!c.resources()||!input.run(sink,&c))return 1;
    xsdk_log_write("GALAXY_GAME_FRAME_GPU PASS defaults=1 clear=3 copy=2 show=1 targets=2 freed=2");
    return 0;
}

#endif
