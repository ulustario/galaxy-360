/* SPDX-License-Identifier: GPL-3.0-only */
// Functional material pipeline fixture, no display, game data or game code.
#include "../material_bridge.hpp"
#include <vulkan4xenon.h>
extern "C" {
#if defined(GALAXY_NLYT_PICTURE_AS_PROVIDER)
#include "galaxy_nlyt_draw_bundle.h"
#elif defined(GALAXY_FONT_RENDER_AS_PROVIDER)
#include "galaxy_glyph_bundle.h"
#elif defined(GALAXY_CAPTURE_PICTURE_AS_PROVIDER)
#include "galaxy_picture_bundle.h"
#else
#include "galaxy_material_bundle.h"
#endif
}
#include <xsdk/log.h>
#include <cstdio>
#include <cstdlib>
#include <array>
#include <cstring>
namespace {
using namespace galaxy::x360::material;
#if defined(GALAXY_UI_DRAW_SIDE)
static_assert(GALAXY_UI_DRAW_SIDE==512);
constexpr unsigned side=GALAXY_UI_DRAW_SIDE,read_bytes=side*side*4;
#else
constexpr unsigned side=64,read_bytes=side*side*4;
#endif
constexpr VkFormat colour_format=VK_FORMAT_B8G8R8A8_UNORM,depth_format=VK_FORMAT_D24_UNORM_S8_UINT;
struct Buffer {VkBuffer handle=VK_NULL_HANDLE;VkDeviceMemory mem=VK_NULL_HANDLE;VkDeviceSize bytes=0;};
struct Image {VkImage handle=VK_NULL_HANDLE;VkDeviceMemory mem=VK_NULL_HANDLE;VkImageView view=VK_NULL_HANDLE;};
struct ProgramGpu {
    VkShaderModule vs=VK_NULL_HANDLE,ps=VK_NULL_HANDLE;
    VkDescriptorSetLayout set_layout=VK_NULL_HANDLE;VkPipelineLayout layout=VK_NULL_HANDLE;
    VkPipeline pipeline=VK_NULL_HANDLE;
};
bool ok(VkResult r,const char* where) {
    if(r==VK_SUCCESS) {
        return true;
    }
    xsdk_log_write("GALAXY_MATERIAL_RENDER FAIL %s: %d",where,int(r));
    return false;
}
#define CHECK(expr) do {if(!ok((expr),#expr))return false;} while(0)
bool bundle_ok() {
    // Layer searches the default weak global; verify the exact four stages
    // are present before requesting real shader modules.
    struct Stage {const uint32_t* words;uint32_t bytes;};
    #if defined(GALAXY_NLYT_PICTURE_AS_PROVIDER)
    const Stage stages[]{{galaxy_nlyt0_vert_spirv,GALAXY_NLYT0_VERT_SPIRV_BYTES},{galaxy_nlyt0_frag_spirv,GALAXY_NLYT0_FRAG_SPIRV_BYTES},{galaxy_nlyt1_vert_spirv,GALAXY_NLYT1_VERT_SPIRV_BYTES},{galaxy_nlyt1_frag_spirv,GALAXY_NLYT1_FRAG_SPIRV_BYTES}};
    #elif defined(GALAXY_FONT_RENDER_AS_PROVIDER)
    const Stage stages[]{{galaxy_glyph_vert_spirv,GALAXY_GLYPH_VERT_SPIRV_BYTES},
        {galaxy_glyph_frag_spirv,GALAXY_GLYPH_FRAG_SPIRV_BYTES}};
    #elif defined(GALAXY_CAPTURE_PICTURE_AS_PROVIDER)
    const Stage stages[]{{galaxy_picture_vert_spirv,GALAXY_PICTURE_VERT_SPIRV_BYTES},
        {galaxy_picture_frag_spirv,GALAXY_PICTURE_FRAG_SPIRV_BYTES}};
    #else
    const Stage stages[]{{galaxy_flat_vert_spirv,GALAXY_FLAT_VERT_SPIRV_BYTES},
        {galaxy_flat_frag_spirv,GALAXY_FLAT_FRAG_SPIRV_BYTES},
        {galaxy_texmod_vert_spirv,GALAXY_TEXMOD_VERT_SPIRV_BYTES},
        {galaxy_texmod_frag_spirv,GALAXY_TEXMOD_FRAG_SPIRV_BYTES}};
    #endif
    constexpr unsigned stage_count=sizeof stages/sizeof stages[0];
    if(v4x_shader_bundle.count!=stage_count||!v4x_shader_bundle.shaders)return false;
    unsigned matched=0;
    for(const auto& stage:stages) {
        uint64_t hash=UINT64_C(0xcbf29ce484222325);
        for(unsigned i=0;i<stage.bytes/4;++i)for(unsigned b=0;b<4;++b)
            hash=(hash^uint8_t(stage.words[i]>>(b*8)))*UINT64_C(0x100000001b3);
        bool found=false;
        for(unsigned n=0;n<v4x_shader_bundle.count;++n) {
            const auto& x=v4x_shader_bundle.shaders[n];
            if(x.spirv_hash==hash&&x.spirv_size_bytes==stage.bytes&&!x.instanced&&x.container&&x.container_size_bytes)found=true;
        }
        if(found)++matched;
    }
    xsdk_log_write("GALAXY_MATERIAL_BUNDLE entries=%u matched=%u",v4x_shader_bundle.count,matched);
    return matched==stage_count;
}
struct StateOverride {
    VkPipelineRasterizationStateCreateInfo raster{};
    VkPipelineDepthStencilStateCreateInfo depth{};
    VkPipelineMultisampleStateCreateInfo multisample{};
    VkPipelineColorBlendAttachmentState colour{};
};
struct FrameGpuDraw { ProgramGpu* pipeline; VkDeviceSize offset; uint32_t count; };
struct Context {
    VkInstance instance=VK_NULL_HANDLE;VkPhysicalDevice physical=VK_NULL_HANDLE;VkDevice d=VK_NULL_HANDLE;VkQueue q=VK_NULL_HANDLE;
    VkPhysicalDeviceMemoryProperties memory{};VkPhysicalDeviceFeatures features{};VkPhysicalDeviceProperties props{};
    unsigned family=0;VkCommandPool pool=VK_NULL_HANDLE;VkCommandBuffer cmd=VK_NULL_HANDLE;VkFence fence=VK_NULL_HANDLE;
    VkRenderPass pass=VK_NULL_HANDLE;VkFramebuffer fb=VK_NULL_HANDLE;VkDescriptorPool descriptors=VK_NULL_HANDLE;
    VkSampler sampler=VK_NULL_HANDLE;Image target{},depth{},tex{};
    Buffer vertices{},vertex_ubo{},pixel_ubo{},upload{},readback{};
    ProgramGpu flat{},textured{},textured_alpha{};VkDescriptorSet sets[4]{};
    bool in_flight=false;
    ~Context() {
        if(d&&in_flight&&vkDeviceWaitIdle(d)!=VK_SUCCESS) {
            xsdk_log_write("GALAXY_MATERIAL_RENDER FAIL in-flight teardown deferred");return;
        }
        if(d) {
            if(fence)vkDestroyFence(d,fence,nullptr);
            if(pool)vkDestroyCommandPool(d,pool,nullptr);
            if(descriptors)vkDestroyDescriptorPool(d,descriptors,nullptr);
            destroy(flat);destroy(textured);destroy(textured_alpha);
            if(fb)vkDestroyFramebuffer(d,fb,nullptr);
            if(pass)vkDestroyRenderPass(d,pass,nullptr);
            if(sampler)vkDestroySampler(d,sampler,nullptr);
            destroy(target);destroy(depth);destroy(tex);
            destroy(vertices);destroy(vertex_ubo);destroy(pixel_ubo);destroy(upload);destroy(readback);
            vkDestroyDevice(d,nullptr);
        }
        if(instance)vkDestroyInstance(instance,nullptr);
    }
    void destroy(Buffer& b) {
        if(b.handle)vkDestroyBuffer(d,b.handle,nullptr);
        if(b.mem)vkFreeMemory(d,b.mem,nullptr);
    }
    void destroy(Image& i) {
        if(i.view)vkDestroyImageView(d,i.view,nullptr);
        if(i.handle)vkDestroyImage(d,i.handle,nullptr);
        if(i.mem)vkFreeMemory(d,i.mem,nullptr);
    }
    void destroy(ProgramGpu& p) {
        if(p.pipeline)vkDestroyPipeline(d,p.pipeline,nullptr);
        if(p.layout)vkDestroyPipelineLayout(d,p.layout,nullptr);
        if(p.set_layout)vkDestroyDescriptorSetLayout(d,p.set_layout,nullptr);
        if(p.vs)vkDestroyShaderModule(d,p.vs,nullptr);
        if(p.ps)vkDestroyShaderModule(d,p.ps,nullptr);
    }
    bool init() {
        VkApplicationInfo app{};app.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO;app.apiVersion=VK_API_VERSION_1_0;
        VkInstanceCreateInfo ci{};ci.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO;ci.pApplicationInfo=&app;
        CHECK(vkCreateInstance(&ci,nullptr,&instance));
        uint32_t count=1;CHECK(vkEnumeratePhysicalDevices(instance,&count,&physical));if(count!=1||!physical)return false;
        vkGetPhysicalDeviceMemoryProperties(physical,&memory);vkGetPhysicalDeviceProperties(physical,&props);vkGetPhysicalDeviceFeatures(physical,&features);
        VkQueueFamilyProperties families[16]{};count=0;vkGetPhysicalDeviceQueueFamilyProperties(physical,&count,nullptr);
        if(!count||count>16)return false;
        vkGetPhysicalDeviceQueueFamilyProperties(physical,&count,families);family=UINT32_MAX;
        for(unsigned i=0;i<count;++i)if(families[i].queueCount&&(families[i].queueFlags&VK_QUEUE_GRAPHICS_BIT)){family=i;break;}
        if(family==UINT32_MAX)return false;
        const float priority=1.0f;
        VkDeviceQueueCreateInfo qi{};qi.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO;qi.queueFamilyIndex=family;qi.queueCount=1;qi.pQueuePriorities=&priority;
        VkDeviceCreateInfo di{};di.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO;di.queueCreateInfoCount=1;di.pQueueCreateInfos=&qi;
        CHECK(vkCreateDevice(physical,&di,nullptr,&d));vkGetDeviceQueue(d,family,0,&q);
        VkCommandPoolCreateInfo pi{};pi.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO;pi.queueFamilyIndex=family;
        CHECK(vkCreateCommandPool(d,&pi,nullptr,&pool));
        VkCommandBufferAllocateInfo ai{};ai.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO;ai.commandPool=pool;ai.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY;ai.commandBufferCount=1;
        CHECK(vkAllocateCommandBuffers(d,&ai,&cmd));VkFenceCreateInfo fi{};fi.sType=VK_STRUCTURE_TYPE_FENCE_CREATE_INFO;
        CHECK(vkCreateFence(d,&fi,nullptr,&fence));return q!=VK_NULL_HANDLE;
    }
    bool alloc(VkMemoryRequirements req,VkMemoryPropertyFlags required,VkMemoryPropertyFlags prefer,VkDeviceMemory& out) {
        uint32_t chosen=UINT32_MAX;
        for(unsigned i=0;i<memory.memoryTypeCount;++i) {
            const auto f=memory.memoryTypes[i].propertyFlags;
            if(!(req.memoryTypeBits&(1u<<i))||(f&required)!=required)continue;
            if(chosen==UINT32_MAX)chosen=i;
            if((f&prefer)==prefer){chosen=i;break;}
        }
        if(chosen==UINT32_MAX)return false;
        VkMemoryAllocateInfo a{};a.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO;a.allocationSize=req.size;a.memoryTypeIndex=chosen;
        CHECK(vkAllocateMemory(d,&a,nullptr,&out));return true;
    }
    bool buffer(Buffer& out,VkDeviceSize bytes,VkBufferUsageFlags usage,const void* source=nullptr,bool cached=false) {
        VkBufferCreateInfo b{};b.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO;b.size=bytes;b.usage=usage;b.sharingMode=VK_SHARING_MODE_EXCLUSIVE;
        CHECK(vkCreateBuffer(d,&b,nullptr,&out.handle));VkMemoryRequirements req{};vkGetBufferMemoryRequirements(d,out.handle,&req);
        if(!alloc(req,VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT,cached?VK_MEMORY_PROPERTY_HOST_CACHED_BIT:0,out.mem))return false;
        CHECK(vkBindBufferMemory(d,out.handle,out.mem,0));out.bytes=bytes;
        if(source) {
            void* p=nullptr;CHECK(vkMapMemory(d,out.mem,0,VK_WHOLE_SIZE,0,&p));if(!p)return false;
            std::memcpy(p,source,size_t(bytes));VkMappedMemoryRange r{};r.sType=VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE;r.memory=out.mem;r.size=VK_WHOLE_SIZE;
            auto status=vkFlushMappedMemoryRanges(d,1,&r);vkUnmapMemory(d,out.mem);CHECK(status);
        }
        return true;
    }
    bool image(Image& i,VkFormat format,unsigned w,unsigned h,VkImageUsageFlags use,VkImageAspectFlags aspect,VkFormatFeatureFlags needed) {
        VkFormatProperties format_props{};vkGetPhysicalDeviceFormatProperties(physical,format,&format_props);
        if((format_props.optimalTilingFeatures&needed)!=needed)return false;
        VkImageCreateInfo ci{};ci.sType=VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO;ci.imageType=VK_IMAGE_TYPE_2D;ci.format=format;
        ci.extent={w,h,1};ci.mipLevels=ci.arrayLayers=1;ci.samples=VK_SAMPLE_COUNT_1_BIT;ci.tiling=VK_IMAGE_TILING_OPTIMAL;
        ci.usage=use;ci.sharingMode=VK_SHARING_MODE_EXCLUSIVE;ci.initialLayout=VK_IMAGE_LAYOUT_UNDEFINED;
        CHECK(vkCreateImage(d,&ci,nullptr,&i.handle));VkMemoryRequirements req{};vkGetImageMemoryRequirements(d,i.handle,&req);
        if(!alloc(req,VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT,0,i.mem))return false;
        CHECK(vkBindImageMemory(d,i.handle,i.mem,0));VkImageViewCreateInfo vi{};vi.sType=VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO;
        vi.image=i.handle;vi.viewType=VK_IMAGE_VIEW_TYPE_2D;vi.format=format;vi.subresourceRange={aspect,0,1,0,1};
        CHECK(vkCreateImageView(d,&vi,nullptr,&i.view));return true;
    }
    bool targets(unsigned texture_w=4,unsigned texture_h=4) {
        if(!image(target,colour_format,side,side,VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT,VK_IMAGE_ASPECT_COLOR_BIT,VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT)||
           !image(depth,depth_format,side,side,VK_IMAGE_USAGE_DEPTH_STENCIL_ATTACHMENT_BIT,VK_IMAGE_ASPECT_DEPTH_BIT|VK_IMAGE_ASPECT_STENCIL_BIT,VK_FORMAT_FEATURE_DEPTH_STENCIL_ATTACHMENT_BIT)||
           !image(tex,colour_format,texture_w,texture_h,VK_IMAGE_USAGE_TRANSFER_DST_BIT|VK_IMAGE_USAGE_SAMPLED_BIT,VK_IMAGE_ASPECT_COLOR_BIT,VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT))return false;
        VkAttachmentDescription a[2]{};
        a[0].format=colour_format;a[0].samples=VK_SAMPLE_COUNT_1_BIT;a[0].loadOp=VK_ATTACHMENT_LOAD_OP_CLEAR;a[0].storeOp=VK_ATTACHMENT_STORE_OP_STORE;
        a[0].stencilLoadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE;a[0].stencilStoreOp=VK_ATTACHMENT_STORE_OP_DONT_CARE;
        a[0].initialLayout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL;a[0].finalLayout=VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;
        a[1].format=depth_format;a[1].samples=VK_SAMPLE_COUNT_1_BIT;a[1].loadOp=VK_ATTACHMENT_LOAD_OP_CLEAR;a[1].storeOp=VK_ATTACHMENT_STORE_OP_DONT_CARE;
        a[1].stencilLoadOp=VK_ATTACHMENT_LOAD_OP_CLEAR;a[1].stencilStoreOp=VK_ATTACHMENT_STORE_OP_DONT_CARE;
        a[1].initialLayout=VK_IMAGE_LAYOUT_UNDEFINED;a[1].finalLayout=VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL;
        const VkAttachmentReference c{0,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL},ds{1,VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL};
        VkSubpassDescription sub{};sub.pipelineBindPoint=VK_PIPELINE_BIND_POINT_GRAPHICS;sub.colorAttachmentCount=1;sub.pColorAttachments=&c;sub.pDepthStencilAttachment=&ds;
        VkSubpassDependency dep{};dep.srcSubpass=0;dep.dstSubpass=VK_SUBPASS_EXTERNAL;dep.srcStageMask=VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT;
        dep.dstStageMask=VK_PIPELINE_STAGE_TRANSFER_BIT;dep.srcAccessMask=VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT;dep.dstAccessMask=VK_ACCESS_TRANSFER_READ_BIT;
        VkRenderPassCreateInfo ri{};ri.sType=VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO;ri.attachmentCount=2;ri.pAttachments=a;ri.subpassCount=1;ri.pSubpasses=&sub;ri.dependencyCount=1;ri.pDependencies=&dep;
        CHECK(vkCreateRenderPass(d,&ri,nullptr,&pass));VkImageView views[]{target.view,depth.view};VkFramebufferCreateInfo fi{};fi.sType=VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO;
        fi.renderPass=pass;fi.attachmentCount=2;fi.pAttachments=views;fi.width=fi.height=side;fi.layers=1;
        CHECK(vkCreateFramebuffer(d,&fi,nullptr,&fb));return true;
    }
    bool pipeline(Program program,ProgramGpu& p,const uint32_t* vs,size_t vsbytes,const uint32_t* ps,size_t psbytes,const StateOverride* state=nullptr,VkRenderPass compatible_pass=VK_NULL_HANDLE) {
        VkShaderModuleCreateInfo mi{};mi.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO;mi.codeSize=vsbytes;mi.pCode=vs;
        CHECK(vkCreateShaderModule(d,&mi,nullptr,&p.vs));mi.codeSize=psbytes;mi.pCode=ps;CHECK(vkCreateShaderModule(d,&mi,nullptr,&p.ps));
        std::array<VkDescriptorSetLayoutBinding,3> bindings{};VkDescriptorSetLayoutCreateInfo li{};li.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO;
        li.bindingCount=descriptor_layout(program,bindings);li.pBindings=bindings.data();CHECK(vkCreateDescriptorSetLayout(d,&li,nullptr,&p.set_layout));
        VkPipelineLayoutCreateInfo pl{};pl.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO;pl.setLayoutCount=1;pl.pSetLayouts=&p.set_layout;
        CHECK(vkCreatePipelineLayout(d,&pl,nullptr,&p.layout));
        VkPipelineShaderStageCreateInfo stages[2]{};
        stages[0].sType=stages[1].sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO;
        stages[0].stage=VK_SHADER_STAGE_VERTEX_BIT;stages[1].stage=VK_SHADER_STAGE_FRAGMENT_BIT;stages[0].module=p.vs;stages[1].module=p.ps;
        stages[0].pName=stages[1].pName="main";
        VkVertexInputBindingDescription stream{};std::array<VkVertexInputAttributeDescription,3> attrs{};
        VkPipelineVertexInputStateCreateInfo vi{};vi.sType=VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO;
        vi.vertexBindingDescriptionCount=1;vi.pVertexBindingDescriptions=&stream;
        vi.vertexAttributeDescriptionCount=vertex_layout(program,stream,attrs);vi.pVertexAttributeDescriptions=attrs.data();
        VkPipelineInputAssemblyStateCreateInfo ia{};ia.sType=VK_STRUCTURE_TYPE_PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO;ia.topology=VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST;
        VkViewport vp{0,0,float(side),float(side),0,1};VkRect2D sc{{0,0},{side,side}};
        VkPipelineViewportStateCreateInfo vsci{};vsci.sType=VK_STRUCTURE_TYPE_PIPELINE_VIEWPORT_STATE_CREATE_INFO;vsci.viewportCount=vsci.scissorCount=1;vsci.pViewports=&vp;vsci.pScissors=&sc;
        VkPipelineRasterizationStateCreateInfo ra{};ra.sType=VK_STRUCTURE_TYPE_PIPELINE_RASTERIZATION_STATE_CREATE_INFO;ra.polygonMode=VK_POLYGON_MODE_FILL;ra.cullMode=VK_CULL_MODE_NONE;
        ra.frontFace=VK_FRONT_FACE_COUNTER_CLOCKWISE;ra.lineWidth=1.0f;
        VkPipelineMultisampleStateCreateInfo ms{};ms.sType=VK_STRUCTURE_TYPE_PIPELINE_MULTISAMPLE_STATE_CREATE_INFO;ms.rasterizationSamples=VK_SAMPLE_COUNT_1_BIT;
        VkPipelineDepthStencilStateCreateInfo ds{};ds.sType=VK_STRUCTURE_TYPE_PIPELINE_DEPTH_STENCIL_STATE_CREATE_INFO;ds.depthTestEnable=ds.depthWriteEnable=VK_TRUE;ds.depthCompareOp=VK_COMPARE_OP_GREATER;
        VkPipelineColorBlendAttachmentState blend{};blend.colorWriteMask=15;
        if(state){ra=state->raster;ds=state->depth;ms=state->multisample;blend=state->colour;}
        VkPipelineColorBlendStateCreateInfo cb{};cb.sType=VK_STRUCTURE_TYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO;cb.attachmentCount=1;cb.pAttachments=&blend;
        VkGraphicsPipelineCreateInfo g{};g.sType=VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO;g.stageCount=2;g.pStages=stages;
        g.pVertexInputState=&vi;g.pInputAssemblyState=&ia;g.pViewportState=&vsci;g.pRasterizationState=&ra;g.pMultisampleState=&ms;g.pDepthStencilState=&ds;g.pColorBlendState=&cb;
        g.layout=p.layout;g.renderPass=compatible_pass?compatible_pass:pass;
        CHECK(vkCreateGraphicsPipelines(d,VK_NULL_HANDLE,1,&g,nullptr,&p.pipeline));return true;
    }
    bool material_resources() {
        // Four independent draws: flat near/far same rectangle; two texture
        // rectangles exercise texture-alpha rejection and constant alpha.
        constexpr Vertex v[]{
            {{-1, 1,0,1},{1,.5f,1,1},{0,0,0,0}},{{-1,-1,0,1},{1,.5f,1,1},{0,1,0,0}},{{1,-1,0,1},{1,.5f,1,1},{1,1,0,0}},
            {{-1, 1,0,1},{1,.5f,1,1},{0,0,0,0}},{{1,-1,0,1},{1,.5f,1,1},{1,1,0,0}},{{1,1,0,1},{1,.5f,1,1},{1,0,0,0}}};
        // Actual UBO bridge uses a nonzero row base, rigid item.matrix
        // deliberately nonzero to catch double-application.
        struct Rect {unsigned x,y,w,h;float z;Row material;};
        constexpr Rect rects[]{
            {8,8,16,16,.8f,{1,0,0,1}},
            {8,8,16,16,.3f,{0,1,0,1}},
            {32,8,24,24,.6f,{1,0,0,0}},
            {32,40,24,16,.6f,{.5f,1,0,0}}};
        // V4X reports 256-byte UBO offset alignment. Keep padding separate
        // from the shader-visible 128/16-byte block ABIs and reject any
        // incompatible queried limit explicitly instead of binding a bad range.
        constexpr size_t ubo_stride=256;
        alignas(256) uint8_t vb[4*ubo_stride]{},pb[2*ubo_stride]{};
        const auto alignment=props.limits.minUniformBufferOffsetAlignment;
        xsdk_log_write("GALAXY_MATERIAL_RENDER UBO alignment=%llu stride=%u",
                       static_cast<unsigned long long>(alignment),unsigned(ubo_stride));
        if(!alignment||ubo_stride%alignment||sizeof(VertexBlock)>ubo_stride||sizeof(PixelBlock)>ubo_stride)return false;
        constexpr Row projection[4]{{1,0,0,0},{0,1,0,0},{0,0,1,0},{0,0,0,1}};
        NebulaFrameItem item{};item.flags=NEBULA_ITEM_ONE_MATRIX;item.matrix=7;
        NebulaFrameTexture texture{};texture.texture=1;texture.wrap_s=texture.wrap_t=0;texture.max_lod=0;
        for(unsigned n=0;n<4;++n) {
            const auto& r=rects[n];Row rows[12]{};
            rows[6]={float(r.w)/side,0,0,(2.f*r.x+r.w)/side-1};
            rows[7]={0,float(r.h)/side,0,1-(2.f*r.y+r.h)/side};
            rows[8]={0,0,1,r.z};
            Plan plan{};const Program pr=n<2?Program::FlatColour:Program::TexModulate;
            if(resolve(pr,item,{106,0,0,0},{rows,12,100},projection,r.material,n<2?nullptr:&texture,features,props.limits,plan)!=Result::Ok)return false;
            std::memcpy(vb+n*ubo_stride,&plan.vertex,sizeof(VertexBlock));
            if(n>=2) {
                std::memcpy(pb+(n-2)*ubo_stride,&plan.pixel,sizeof(PixelBlock));
                if(!sampler)CHECK(vkCreateSampler(d,&plan.sampler,nullptr,&sampler));
            }
        }
        uint8_t texels[64]{};
        for(unsigned y=0;y<4;++y)for(unsigned x=0;x<4;++x) {
            auto* p=texels+4*(y*4+x);
            // TL white opaque, TR green transparent, BL red opaque, BR yellow opaque.
            p[0]=x<2&&y<2?255:0;p[1]=y<2||x>=2?255:0;p[2]=x<2||y>=2?255:0;p[3]=x>=2&&y<2?0:255;
        }
        uint8_t poison[read_bytes];std::memset(poison,0xa5,sizeof poison);
        if(!buffer(vertices,sizeof v,VK_BUFFER_USAGE_VERTEX_BUFFER_BIT,v)||
           !buffer(vertex_ubo,sizeof vb,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT,vb)||
           !buffer(pixel_ubo,sizeof pb,VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT,pb)||
           !buffer(upload,sizeof texels,VK_BUFFER_USAGE_TRANSFER_SRC_BIT,texels)||
           !buffer(readback,sizeof poison,VK_BUFFER_USAGE_TRANSFER_DST_BIT,poison,true))return false;
        VkDescriptorPoolSize sizes[]{{VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER,6},{VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,2}};
        VkDescriptorPoolCreateInfo pi{};pi.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO;pi.maxSets=4;pi.poolSizeCount=2;pi.pPoolSizes=sizes;
        CHECK(vkCreateDescriptorPool(d,&pi,nullptr,&descriptors));
        VkDescriptorSetLayout layouts[]{flat.set_layout,flat.set_layout,textured.set_layout,textured.set_layout};
        VkDescriptorSetAllocateInfo ai{};ai.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO;ai.descriptorPool=descriptors;ai.descriptorSetCount=4;ai.pSetLayouts=layouts;
        CHECK(vkAllocateDescriptorSets(d,&ai,sets));
        for(unsigned n=0;n<4;++n) {
            Resources r{};r.vertex=vertex_ubo.handle;r.vertex_offset=n*ubo_stride;r.vertex_bytes=vertex_ubo.bytes;
            if(n>=2){r.pixel=pixel_ubo.handle;r.pixel_offset=(n-2)*ubo_stride;r.pixel_bytes=pixel_ubo.bytes;r.texture=tex.view;r.sampler=sampler;}
            if(!update_descriptors(n<2?Program::FlatColour:Program::TexModulate,d,sets[n],r,props.limits.minUniformBufferOffsetAlignment,vkUpdateDescriptorSets))return false;
        }
        return true;
    }
    void transition(Image& i,VkImageLayout from,VkImageLayout to,VkAccessFlags src,VkAccessFlags dst,VkPipelineStageFlags ss,VkPipelineStageFlags ts) {
        VkImageMemoryBarrier b{};b.sType=VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER;b.oldLayout=from;b.newLayout=to;b.srcAccessMask=src;b.dstAccessMask=dst;
        b.srcQueueFamilyIndex=b.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED;b.image=i.handle;b.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};
        vkCmdPipelineBarrier(cmd,ss,ts,0,0,nullptr,0,nullptr,1,&b);
    }
    bool render(const FrameGpuDraw* draws=nullptr,unsigned draw_count=4,unsigned texture_w=4,unsigned texture_h=4,
                float clear_r=0,float clear_g=0,float clear_b=1,bool shared_descriptor=false) {
        if(!draw_count||draw_count>(shared_descriptor?5u:4u)||(!draws&&(draw_count!=4||shared_descriptor)))return false;
        VkCommandBufferBeginInfo begin{};begin.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO;begin.flags=VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT;
        CHECK(vkBeginCommandBuffer(cmd,&begin));
        transition(tex,VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,0,VK_ACCESS_TRANSFER_WRITE_BIT,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT);
        VkBufferImageCopy copy{};copy.imageSubresource={VK_IMAGE_ASPECT_COLOR_BIT,0,0,1};copy.imageExtent={texture_w,texture_h,1};
        vkCmdCopyBufferToImage(cmd,upload.handle,tex.handle,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,1,&copy);
        transition(tex,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,VK_IMAGE_LAYOUT_GENERAL,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_SHADER_READ_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT);
        transition(target,VK_IMAGE_LAYOUT_UNDEFINED,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,0,VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT);
        VkClearValue clears[2]{};clears[0].color.float32[0]=clear_r;clears[0].color.float32[1]=clear_g;clears[0].color.float32[2]=clear_b;clears[0].color.float32[3]=1;clears[1].depthStencil={0,0};
        VkRenderPassBeginInfo rb{};rb.sType=VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO;rb.renderPass=pass;rb.framebuffer=fb;rb.renderArea={{0,0},{side,side}};
        rb.clearValueCount=2;rb.pClearValues=clears;vkCmdBeginRenderPass(cmd,&rb,VK_SUBPASS_CONTENTS_INLINE);
        for(unsigned n=0;n<draw_count;++n) {
            auto& p=draws?*draws[n].pipeline:(n<2?flat:textured);
            const VkDeviceSize offset=draws?draws[n].offset:0;
            const uint32_t count=draws?draws[n].count:6;
            vkCmdBindPipeline(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,p.pipeline);
            vkCmdBindVertexBuffers(cmd,0,1,&vertices.handle,&offset);
            vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,p.layout,0,1,&sets[shared_descriptor?0:n],0,nullptr);
            vkCmdDraw(cmd,count,1,0,0);
        }
        vkCmdEndRenderPass(cmd);copy.imageExtent={side,side,1};
        vkCmdCopyImageToBuffer(cmd,target.handle,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,readback.handle,1,&copy);
        VkBufferMemoryBarrier ready{};ready.sType=VK_STRUCTURE_TYPE_BUFFER_MEMORY_BARRIER;ready.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT;ready.dstAccessMask=VK_ACCESS_HOST_READ_BIT;
        ready.srcQueueFamilyIndex=ready.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED;ready.buffer=readback.handle;ready.size=read_bytes;
        vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,0,nullptr,1,&ready,0,nullptr);
        CHECK(vkEndCommandBuffer(cmd));VkSubmitInfo si{};si.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO;si.commandBufferCount=1;si.pCommandBuffers=&cmd;
        in_flight=true;CHECK(vkQueueSubmit(q,1,&si,fence));CHECK(vkWaitForFences(d,1,&fence,VK_TRUE,UINT64_C(5000000000)));in_flight=false;return true;
    }
    bool verify() {
        void* mapped=nullptr;CHECK(vkMapMemory(d,readback.mem,0,VK_WHOLE_SIZE,0,&mapped));if(!mapped)return false;
        VkMappedMemoryRange mr{};mr.sType=VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE;mr.memory=readback.mem;mr.size=VK_WHOLE_SIZE;
        if(!ok(vkInvalidateMappedMemoryRanges(d,1,&mr),"invalidate")){vkUnmapMemory(d,readback.mem);return false;}
        const auto* pixels=static_cast<const uint8_t*>(mapped);unsigned errors=0;
        for(unsigned y=0;y<side;++y)for(unsigned x=0;x<side;++x) {
            int r=0,g=0,b=255,a=255;
            if(x>=8&&x<24&&y>=8&&y<24){r=255;b=0;}
            bool upper=x>=32&&x<56&&y>=8&&y<32;
            bool lower=x>=32&&x<56&&y>=40&&y<56;
            if(upper||lower) {
                bool left=x<44,top=upper?y<20:y<48;
                if(lower||left||!top) {
                    r=left||!top?255:0;g=top||!left?128:0;b=left&&top?255:0;a=lower?128:255;
                }
            }
            const int expected[]{b,g,r,a};auto* p=pixels+(y*side+x)*4;
            for(unsigned k=0;k<4;++k)if(std::abs(int(p[k])-expected[k])>1) {
                if(errors<5)xsdk_log_write("GALAXY_MATERIAL_RENDER mismatch %u,%u channel=%u expected=%d got=%u",x,y,k,expected[k],p[k]);
                ++errors;break;
            }
        }
        FILE* file=std::fopen("game:\\galaxy_material_render.ppm","wb");bool written=false;
        if(file) {
            written=std::fprintf(file,"P6\n64 64\n255\n")>0;
            for(unsigned y=0;y<side&&written;++y) {
                uint8_t row[side*3];for(unsigned x=0;x<side;++x) {
                    const auto* p=pixels+(y*side+x)*4;row[3*x]=p[2];row[3*x+1]=p[1];row[3*x+2]=p[0];
                }
                written=std::fwrite(row,1,sizeof row,file)==sizeof row;
            }
            written=std::fclose(file)==0&&written;
        }
        vkUnmapMemory(d,readback.mem);
        const auto counts=v4x_shader_counts();
        xsdk_log_write("GALAXY_MATERIAL_RENDER checked=4096 errors=%u ppm=%u runtime_compiled=%u runtime_read=%u",
                       errors,unsigned(written),counts.compiled,counts.read);
        return errors==0&&written&&counts.compiled==0&&counts.read==0;
    }
};
}
#if !defined(GALAXY_MATERIAL_RENDER_AS_PROVIDER)
int main() {
    Context c;
    // Explicit phase markers also cover validation paths before any VkResult.
    #define PHASE(expr) do { if(!(expr)) { xsdk_log_write("GALAXY_MATERIAL_RENDER FAIL phase %s",#expr); return 1; } } while(0)
    PHASE(bundle_ok());
    PHASE(c.init());
    PHASE(c.targets());
    PHASE(c.pipeline(Program::FlatColour,c.flat,galaxy_flat_vert_spirv,GALAXY_FLAT_VERT_SPIRV_BYTES,galaxy_flat_frag_spirv,GALAXY_FLAT_FRAG_SPIRV_BYTES));
    PHASE(c.pipeline(Program::TexModulate,c.textured,galaxy_texmod_vert_spirv,GALAXY_TEXMOD_VERT_SPIRV_BYTES,galaxy_texmod_frag_spirv,GALAXY_TEXMOD_FRAG_SPIRV_BYTES));
    PHASE(c.material_resources());
    PHASE(c.render());
    PHASE(c.verify());
    #undef PHASE
    xsdk_log_write("GALAXY_MATERIAL_RENDER PASS: precompiled flat and textured UBO, depth and both alpha paths");
    return 0;
}

#endif
