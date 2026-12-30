/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include "site_draw.hpp"

namespace galaxy::x360::material {
// Fixed-function subset of the native site pipeline, not the modern
// multi-target/temporal renderer. The caller supplies real pass capabilities.
enum class StateResult : uint8_t { Ok, Skip, Invalid, Unsupported };
struct StateContext {
    bool target_keeps_alpha=false; // upstream kSceneVariantTarget
    VkFormat colour_format=VK_FORMAT_UNDEFINED;
    VkFormat depth_format=VK_FORMAT_UNDEFINED;
    VkSampleCountFlagBits samples=VK_SAMPLE_COUNT_1_BIT;
    bool auxiliary_outputs=false;
    // If stencil test inherited from the pass, caller must prove this
    // depth/stencil image retains it (V4X tiled store/reload can lose stencil).
    bool stencil_continuity=false;
};
struct SiteState {
    VkPipelineRasterizationStateCreateInfo raster{};
    VkPipelineDepthStencilStateCreateInfo depth{};
    VkPipelineMultisampleStateCreateInfo multisample{};
    VkPipelineColorBlendAttachmentState colour{};
};
inline VkBlendFactor blend_factor(uint32_t factor) {
    constexpr VkBlendFactor table[]{
        VK_BLEND_FACTOR_ZERO,VK_BLEND_FACTOR_ONE,VK_BLEND_FACTOR_SRC_COLOR,VK_BLEND_FACTOR_ONE_MINUS_SRC_COLOR,
        VK_BLEND_FACTOR_SRC_ALPHA,VK_BLEND_FACTOR_ONE_MINUS_SRC_ALPHA,VK_BLEND_FACTOR_DST_ALPHA,
        VK_BLEND_FACTOR_ONE_MINUS_DST_ALPHA,VK_BLEND_FACTOR_DST_COLOR,VK_BLEND_FACTOR_ONE_MINUS_DST_COLOR};
    return table[factor]; // caller validates factor < 10 first
}
inline VkBlendFactor blend_alpha(VkBlendFactor factor) {
    switch(factor) {
        case VK_BLEND_FACTOR_SRC_COLOR:return VK_BLEND_FACTOR_SRC_ALPHA;
        case VK_BLEND_FACTOR_ONE_MINUS_SRC_COLOR:return VK_BLEND_FACTOR_ONE_MINUS_SRC_ALPHA;
        case VK_BLEND_FACTOR_DST_COLOR:return VK_BLEND_FACTOR_DST_ALPHA;
        case VK_BLEND_FACTOR_ONE_MINUS_DST_COLOR:return VK_BLEND_FACTOR_ONE_MINUS_DST_ALPHA;
        default:return factor;
    }
}
inline VkBlendFactor scene_factor(VkBlendFactor factor) {
    if(factor==VK_BLEND_FACTOR_DST_ALPHA)return VK_BLEND_FACTOR_ONE;
    if(factor==VK_BLEND_FACTOR_ONE_MINUS_DST_ALPHA)return VK_BLEND_FACTOR_ZERO;
    return factor;
}
inline StateResult site_state(uint32_t state,const StateContext& ctx,SiteState& out) {
    out={};
    constexpr uint32_t known=0x03ffffffu;
    if(state&~known)return StateResult::Unsupported;
    // Frame::finishState consumed these flags before pipeline_register, so
    // their presence means we do not have a finalized site-pipeline state.
    if(state&(NEBULA_STATE_ALPHA_PASS|NEBULA_STATE_STENCIL_OWN))return StateResult::Invalid;
    if(ctx.auxiliary_outputs||ctx.samples!=VK_SAMPLE_COUNT_1_BIT)return StateResult::Unsupported;
    // Current stock gate only proves a single normalized colour target at
    // one sample. Do not silently substitute unsupported Xenos float blend.
    if(ctx.colour_format!=VK_FORMAT_B8G8R8A8_UNORM&&ctx.colour_format!=VK_FORMAT_R8G8B8A8_UNORM)
        return StateResult::Unsupported;
    const auto op=state&3u,src=(state>>2)&15u,dst=(state>>6)&15u;
    const bool depth_test=(state&(1u<<10))!=0,depth_write=(state&(1u<<14))!=0;
    const auto compare=(state>>11)&7u,cull=(state>>15)&3u,stencil=(state>>20)&3u,stencil_op=(state>>22)&3u;
    if(op>NEBULA_BLEND_SUBTRACT||src>NEBULA_FACTOR_INV_DST_COLOR||dst>NEBULA_FACTOR_INV_DST_COLOR||
       (op!=NEBULA_BLEND_ADD&&(src||dst))||(!depth_test&&compare)||(!stencil&&stencil_op))
        return StateResult::Invalid;
    if(cull==NEBULA_CULL_ALL)return StateResult::Skip;
    if((depth_test||stencil)&&ctx.depth_format!=VK_FORMAT_D24_UNORM_S8_UINT)return StateResult::Unsupported;
    if(stencil&&!ctx.stencil_continuity)return StateResult::Unsupported;

    SiteState p{};
    p.raster.sType=VK_STRUCTURE_TYPE_PIPELINE_RASTERIZATION_STATE_CREATE_INFO;
    p.raster.polygonMode=VK_POLYGON_MODE_FILL;p.raster.lineWidth=1.0f;
    // Upstream Vulkan: shader/viewport Y convention makes clockwise front.
    p.raster.frontFace=VK_FRONT_FACE_CLOCKWISE;
    p.raster.cullMode=cull==NEBULA_CULL_BACK?VK_CULL_MODE_BACK_BIT:cull==NEBULA_CULL_FRONT?VK_CULL_MODE_FRONT_BIT:VK_CULL_MODE_NONE;
    p.depth.sType=VK_STRUCTURE_TYPE_PIPELINE_DEPTH_STENCIL_STATE_CREATE_INFO;
    // Reversed Z: game LESS means GPU GREATER, likewise LEQUAL/GEQUAL.
    constexpr VkCompareOp reversed[]{
        VK_COMPARE_OP_NEVER,VK_COMPARE_OP_GREATER,VK_COMPARE_OP_EQUAL,VK_COMPARE_OP_GREATER_OR_EQUAL,
        VK_COMPARE_OP_LESS,VK_COMPARE_OP_NOT_EQUAL,VK_COMPARE_OP_LESS_OR_EQUAL,VK_COMPARE_OP_ALWAYS};
    if(depth_test) {
        p.depth.depthTestEnable=VK_TRUE;p.depth.depthCompareOp=reversed[compare];
        p.depth.depthWriteEnable=depth_write?VK_TRUE:VK_FALSE;
    }
    if(stencil) {
        constexpr VkCompareOp tests[]{VK_COMPARE_OP_ALWAYS,VK_COMPARE_OP_ALWAYS,VK_COMPARE_OP_EQUAL,VK_COMPARE_OP_NOT_EQUAL};
        constexpr VkStencilOp ops[]{VK_STENCIL_OP_KEEP,VK_STENCIL_OP_INCREMENT_AND_CLAMP,VK_STENCIL_OP_DECREMENT_AND_CLAMP,VK_STENCIL_OP_ZERO};
        VkStencilOpState face{};face.failOp=face.depthFailOp=VK_STENCIL_OP_KEEP;
        face.passOp=ops[stencil_op];face.compareOp=tests[stencil];
        face.compareMask=face.writeMask=0xff;face.reference=0;
        p.depth.stencilTestEnable=VK_TRUE;p.depth.front=p.depth.back=face;
    }
    p.multisample.sType=VK_STRUCTURE_TYPE_PIPELINE_MULTISAMPLE_STATE_CREATE_INFO;
    p.multisample.rasterizationSamples=ctx.samples;
    // PIXEL_SHADING only changes multi-sample coverage. At 1x, all fragments
    // already shade per pixel; no feature or alpha test is suppressed.
    constexpr VkColorComponentFlags rgb=VK_COLOR_COMPONENT_R_BIT|VK_COLOR_COMPONENT_G_BIT|VK_COLOR_COMPONENT_B_BIT;
    if(state&NEBULA_STATE_COLOR_WRITE)p.colour.colorWriteMask=rgb;
    if(ctx.target_keeps_alpha&&(state&NEBULA_STATE_ALPHA_WRITE))p.colour.colorWriteMask|=VK_COLOR_COMPONENT_A_BIT;
    if(op!=NEBULA_BLEND_REPLACE) {
        p.colour.blendEnable=VK_TRUE;
        if(op==NEBULA_BLEND_SUBTRACT) {
            p.colour.srcColorBlendFactor=p.colour.dstColorBlendFactor=VK_BLEND_FACTOR_ONE;
            p.colour.colorBlendOp=VK_BLEND_OP_REVERSE_SUBTRACT;
        } else {
            p.colour.srcColorBlendFactor=blend_factor(src);p.colour.dstColorBlendFactor=blend_factor(dst);
            p.colour.colorBlendOp=VK_BLEND_OP_ADD;
            // Real Nebula scene target has no destination alpha, and reads 1.
            if(!ctx.target_keeps_alpha) {
                p.colour.srcColorBlendFactor=scene_factor(p.colour.srcColorBlendFactor);
                p.colour.dstColorBlendFactor=scene_factor(p.colour.dstColorBlendFactor);
            }
        }
        p.colour.srcAlphaBlendFactor=blend_alpha(p.colour.srcColorBlendFactor);
        p.colour.dstAlphaBlendFactor=blend_alpha(p.colour.dstColorBlendFactor);
        p.colour.alphaBlendOp=p.colour.colorBlendOp;
    }
    out=p;return StateResult::Ok;
}
}
