/* SPDX-License-Identifier: GPL-3.0-only
 * Original synthetic Vulkan 1.0 smoke: no game records, shaders, assets,
 * display controller or SDK proprietary calls. GPU clear + resolve + copy.
 */
#include <vulkan/vulkan.h>
#include <xsdk/log.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

enum { WIDTH=64, HEIGHT=64, BYTES=WIDTH*HEIGHT*4 };
static uint32_t choose_memory(VkPhysicalDeviceMemoryProperties p,uint32_t bits,
                              VkMemoryPropertyFlags required,VkMemoryPropertyFlags preferred)
{
    uint32_t fallback=UINT32_MAX;
    for(uint32_t n=0;n<p.memoryTypeCount;++n) {
        VkMemoryPropertyFlags flags=p.memoryTypes[n].propertyFlags;
        if(!(bits&(1u<<n))||(flags&required)!=required)continue;
        if((flags&preferred)==preferred)return n;
        if(fallback==UINT32_MAX)fallback=n;
    }
    return fallback;
}
static VkResult bind_image(VkDevice d,VkPhysicalDeviceMemoryProperties p,VkImage image,VkDeviceMemory* memory)
{
    VkMemoryRequirements req;
    vkGetImageMemoryRequirements(d,image,&req);
    uint32_t type=choose_memory(p,req.memoryTypeBits,VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT,0);
    if(type==UINT32_MAX)return VK_ERROR_FEATURE_NOT_PRESENT;
    const VkMemoryAllocateInfo a={.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,.allocationSize=req.size,.memoryTypeIndex=type};
    VkResult r=vkAllocateMemory(d,&a,NULL,memory);
    return r==VK_SUCCESS?vkBindImageMemory(d,image,*memory,0):r;
}
static VkResult bind_buffer(VkDevice d,VkPhysicalDeviceMemoryProperties p,VkBuffer buffer,VkDeviceMemory* memory)
{
    VkMemoryRequirements req;
    vkGetBufferMemoryRequirements(d,buffer,&req);
    uint32_t type=choose_memory(p,req.memoryTypeBits,
        VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT,VK_MEMORY_PROPERTY_HOST_CACHED_BIT);
    if(type==UINT32_MAX)return VK_ERROR_FEATURE_NOT_PRESENT;
    const VkMemoryAllocateInfo a={.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,.allocationSize=req.size,.memoryTypeIndex=type};
    VkResult r=vkAllocateMemory(d,&a,NULL,memory);
    return r==VK_SUCCESS?vkBindBufferMemory(d,buffer,*memory,0):r;
}
static unsigned verify(const uint8_t* pixels)
{
    unsigned mismatches=0;
    for(unsigned y=0;y<HEIGHT;++y)for(unsigned x=0;x<WIDTH;++x) {
        /* Blue background, red rectangle offset downwards. Check alpha too. */
        const unsigned inside=x>=16&&x<48&&y>=32&&y<48;
        const uint8_t expected[4]={inside?0:255,0,inside?255:0,255};
        const uint8_t* at=pixels+4*(y*WIDTH+x);
        if(memcmp(at,expected,4)) {
            if(mismatches<4)xsdk_log_write("GALAXY_GPU pixel %u,%u BGRA=%u,%u,%u,%u expected=%u,%u,%u,%u",
                x,y,at[0],at[1],at[2],at[3],expected[0],expected[1],expected[2],expected[3]);
            ++mismatches;
        }
    }
    return mismatches;
}
static int write_image(const uint8_t* pixels)
{
    FILE* f=fopen("game:\\galaxy_gpu_smoke.ppm","wb");
    if(!f)return 0;
    int good=fprintf(f,"P6\n%d %d\n255\n",WIDTH,HEIGHT)>0;
    for(unsigned y=0;y<HEIGHT&&good;++y) {
        uint8_t row[WIDTH*3];
        for(unsigned x=0;x<WIDTH;++x) {
            const uint8_t* p=pixels+4*(y*WIDTH+x);
            row[3*x]=p[2];row[3*x+1]=p[1];row[3*x+2]=p[0];
        }
        good=fwrite(row,1,sizeof(row),f)==sizeof(row);
    }
    return fclose(f)==0&&good;
}
#define VK_CHECK(call) do { VkResult check_result=(call); if(check_result!=VK_SUCCESS) { \
    xsdk_log_write("GALAXY_GPU FAIL %s: %d",#call,(int)check_result);goto done; } } while(0)
#define REQUIRE(cond) do { if(!(cond)) { xsdk_log_write("GALAXY_GPU FAIL %s",#cond);goto done; } } while(0)

int main(void)
{
    VkInstance instance=VK_NULL_HANDLE;VkPhysicalDevice physical=VK_NULL_HANDLE;
    VkDevice device=VK_NULL_HANDLE;VkQueue queue=VK_NULL_HANDLE;
    VkImage image=VK_NULL_HANDLE;VkDeviceMemory image_memory=VK_NULL_HANDLE;
    VkImageView view=VK_NULL_HANDLE;VkBuffer transfer=VK_NULL_HANDLE;
    VkDeviceMemory transfer_memory=VK_NULL_HANDLE;VkRenderPass pass=VK_NULL_HANDLE;
    VkFramebuffer framebuffer=VK_NULL_HANDLE;VkCommandPool pool=VK_NULL_HANDLE;
    VkCommandBuffer command=VK_NULL_HANDLE;VkFence fence=VK_NULL_HANDLE;
    void* mapped=NULL;int in_flight=0;int status=1;
    const VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="Galaxy open GPU smoke",
                                 .apiVersion=VK_API_VERSION_1_0};
    const VkInstanceCreateInfo ci={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&app};
    VK_CHECK(vkCreateInstance(&ci,NULL,&instance));
    uint32_t count=1;
    VK_CHECK(vkEnumeratePhysicalDevices(instance,&count,&physical));
    REQUIRE(count==1&&physical!=VK_NULL_HANDLE);
    VkPhysicalDeviceProperties props;
    VkPhysicalDeviceMemoryProperties memories;
    VkFormatProperties format;
    vkGetPhysicalDeviceProperties(physical,&props);
    vkGetPhysicalDeviceMemoryProperties(physical,&memories);
    vkGetPhysicalDeviceFormatProperties(physical,VK_FORMAT_B8G8R8A8_UNORM,&format);
    REQUIRE(format.optimalTilingFeatures&VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT);
    VkQueueFamilyProperties families[16];
    count=0;vkGetPhysicalDeviceQueueFamilyProperties(physical,&count,NULL);
    REQUIRE(count>0&&count<=16);
    vkGetPhysicalDeviceQueueFamilyProperties(physical,&count,families);
    uint32_t family=UINT32_MAX;
    for(uint32_t i=0;i<count;++i)if(families[i].queueCount&&(families[i].queueFlags&VK_QUEUE_GRAPHICS_BIT)){family=i;break;}
    REQUIRE(family!=UINT32_MAX);
    const float priority=1.0f;
    const VkDeviceQueueCreateInfo qi={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,
                                    .queueCount=1,.pQueuePriorities=&priority};
    const VkDeviceCreateInfo di={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qi};
    VK_CHECK(vkCreateDevice(physical,&di,NULL,&device));
    vkGetDeviceQueue(device,family,0,&queue);
    REQUIRE(queue!=VK_NULL_HANDLE);
    xsdk_log_write("GALAXY_GPU DEVICE api=%u.%u queue=%u",VK_VERSION_MAJOR(props.apiVersion),VK_VERSION_MINOR(props.apiVersion),family);

    const VkImageCreateInfo ii={.sType=VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO,.imageType=VK_IMAGE_TYPE_2D,
        .format=VK_FORMAT_B8G8R8A8_UNORM,.extent={WIDTH,HEIGHT,1},.mipLevels=1,.arrayLayers=1,
        .samples=VK_SAMPLE_COUNT_1_BIT,.tiling=VK_IMAGE_TILING_OPTIMAL,
        .usage=VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT,
        .sharingMode=VK_SHARING_MODE_EXCLUSIVE,.initialLayout=VK_IMAGE_LAYOUT_UNDEFINED};
    VK_CHECK(vkCreateImage(device,&ii,NULL,&image));
    VK_CHECK(bind_image(device,memories,image,&image_memory));
    const VkImageViewCreateInfo vi={.sType=VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO,.image=image,
        .viewType=VK_IMAGE_VIEW_TYPE_2D,.format=ii.format,.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1}};
    VK_CHECK(vkCreateImageView(device,&vi,NULL,&view));
    const VkBufferCreateInfo bi={.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.size=BYTES,
        .usage=VK_BUFFER_USAGE_TRANSFER_DST_BIT,.sharingMode=VK_SHARING_MODE_EXCLUSIVE};
    VK_CHECK(vkCreateBuffer(device,&bi,NULL,&transfer));
    VK_CHECK(bind_buffer(device,memories,transfer,&transfer_memory));
    VK_CHECK(vkMapMemory(device,transfer_memory,0,VK_WHOLE_SIZE,0,&mapped));
    REQUIRE(mapped!=NULL);
    memset(mapped,0xa5,BYTES); /* catches missing GPU copy */
    const VkMappedMemoryRange mr={.sType=VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE,.memory=transfer_memory,.size=VK_WHOLE_SIZE};
    VK_CHECK(vkFlushMappedMemoryRanges(device,1,&mr));
    vkUnmapMemory(device,transfer_memory);mapped=NULL;

    const VkAttachmentDescription a={.format=ii.format,.samples=VK_SAMPLE_COUNT_1_BIT,
        .loadOp=VK_ATTACHMENT_LOAD_OP_CLEAR,.storeOp=VK_ATTACHMENT_STORE_OP_STORE,
        .stencilLoadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE,.stencilStoreOp=VK_ATTACHMENT_STORE_OP_DONT_CARE,
        .initialLayout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,.finalLayout=VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL};
    const VkAttachmentReference ar={0,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL};
    const VkSubpassDescription sub={.pipelineBindPoint=VK_PIPELINE_BIND_POINT_GRAPHICS,.colorAttachmentCount=1,.pColorAttachments=&ar};
    const VkSubpassDependency dp={.srcSubpass=0,.dstSubpass=VK_SUBPASS_EXTERNAL,
        .srcStageMask=VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,.dstStageMask=VK_PIPELINE_STAGE_TRANSFER_BIT,
        .srcAccessMask=VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,.dstAccessMask=VK_ACCESS_TRANSFER_READ_BIT};
    const VkRenderPassCreateInfo ri={.sType=VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO,.attachmentCount=1,
        .pAttachments=&a,.subpassCount=1,.pSubpasses=&sub,.dependencyCount=1,.pDependencies=&dp};
    VK_CHECK(vkCreateRenderPass(device,&ri,NULL,&pass));
    const VkFramebufferCreateInfo fi={.sType=VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO,.renderPass=pass,
        .attachmentCount=1,.pAttachments=&view,.width=WIDTH,.height=HEIGHT,.layers=1};
    VK_CHECK(vkCreateFramebuffer(device,&fi,NULL,&framebuffer));
    const VkCommandPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family};
    VK_CHECK(vkCreateCommandPool(device,&pi,NULL,&pool));
    const VkCommandBufferAllocateInfo ai={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,
        .commandPool=pool,.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY,.commandBufferCount=1};
    VK_CHECK(vkAllocateCommandBuffers(device,&ai,&command));
    const VkFenceCreateInfo fence_ci={.sType=VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};
    VK_CHECK(vkCreateFence(device,&fence_ci,NULL,&fence));

    const VkCommandBufferBeginInfo begin={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO,.flags=VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT};
    VK_CHECK(vkBeginCommandBuffer(command,&begin));
    const VkImageMemoryBarrier transition={.sType=VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER,
        .oldLayout=VK_IMAGE_LAYOUT_UNDEFINED,.newLayout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,
        .srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,
        .dstAccessMask=VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,.image=image,
        .subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1}};
    vkCmdPipelineBarrier(command,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,
        0,0,NULL,0,NULL,1,&transition);
    const VkClearValue blue={.color.float32={0.0f,0.0f,1.0f,1.0f}};
    const VkRenderPassBeginInfo rb={.sType=VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO,.renderPass=pass,
        .framebuffer=framebuffer,.renderArea={{0,0},{WIDTH,HEIGHT}},.clearValueCount=1,.pClearValues=&blue};
    vkCmdBeginRenderPass(command,&rb,VK_SUBPASS_CONTENTS_INLINE);
    const VkClearAttachment red={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.colorAttachment=0,
        .clearValue.color.float32={1.0f,0.0f,0.0f,1.0f}};
    const VkClearRect rect={.rect={{16,32},{32,16}},.baseArrayLayer=0,.layerCount=1};
    vkCmdClearAttachments(command,1,&red,1,&rect);
    vkCmdEndRenderPass(command);
    const VkBufferImageCopy copy={.imageSubresource={VK_IMAGE_ASPECT_COLOR_BIT,0,0,1},.imageExtent={WIDTH,HEIGHT,1}};
    vkCmdCopyImageToBuffer(command,image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,transfer,1,&copy);
    const VkBufferMemoryBarrier ready={.sType=VK_STRUCTURE_TYPE_BUFFER_MEMORY_BARRIER,
        .srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT,.dstAccessMask=VK_ACCESS_HOST_READ_BIT,
        .srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,
        .buffer=transfer,.size=BYTES};
    vkCmdPipelineBarrier(command,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,
                         0,0,NULL,1,&ready,0,NULL);
    VK_CHECK(vkEndCommandBuffer(command));
    const VkSubmitInfo si={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.commandBufferCount=1,.pCommandBuffers=&command};
    in_flight=1;
    VK_CHECK(vkQueueSubmit(queue,1,&si,fence));
    VK_CHECK(vkWaitForFences(device,1,&fence,VK_TRUE,UINT64_C(5000000000)));
    in_flight=0;
    VK_CHECK(vkMapMemory(device,transfer_memory,0,VK_WHOLE_SIZE,0,&mapped));
    REQUIRE(mapped!=NULL);
    VK_CHECK(vkInvalidateMappedMemoryRanges(device,1,&mr));
    const unsigned errors=verify(mapped);
    const int written=write_image(mapped);
    xsdk_log_write("GALAXY_GPU OFFSCREEN checked=%u errors=%u ppm=%d",WIDTH*HEIGHT,errors,written);
    if(!errors&&written){status=0;xsdk_log_write("GALAXY_GPU OFFSCREEN PASS");}
done:
    if(device) {
        if(mapped)vkUnmapMemory(device,transfer_memory);
        if(in_flight&&vkDeviceWaitIdle(device)!=VK_SUCCESS) {
            xsdk_log_write("GALAXY_GPU FAIL device still in flight; no premature destruction");
            return 1;
        }
        if(fence)vkDestroyFence(device,fence,NULL);
        if(pool)vkDestroyCommandPool(device,pool,NULL);
        if(framebuffer)vkDestroyFramebuffer(device,framebuffer,NULL);
        if(pass)vkDestroyRenderPass(device,pass,NULL);
        if(transfer)vkDestroyBuffer(device,transfer,NULL);
        if(transfer_memory)vkFreeMemory(device,transfer_memory,NULL);
        if(view)vkDestroyImageView(device,view,NULL);
        if(image)vkDestroyImage(device,image,NULL);
        if(image_memory)vkFreeMemory(device,image_memory,NULL);
        vkDestroyDevice(device,NULL);
    }
    if(instance)vkDestroyInstance(instance,NULL);
    return status;
}
