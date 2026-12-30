/* SPDX-License-Identifier: GPL-3.0-only */
#include "site_state.hpp"
#include <cassert>
#include <cstdio>
using namespace galaxy::x360::material;
int main() {
    // All state words below use the pinned actual Nebula ABI macros and
    // are the post-finishState values (pass alpha becomes explicit write).
    StateContext scene{};scene.colour_format=VK_FORMAT_B8G8R8A8_UNORM;scene.depth_format=VK_FORMAT_D24_UNORM_S8_UINT;
    StateContext target=scene;target.target_keeps_alpha=true;
    SiteState p{};
    const auto rgb=VK_COLOR_COMPONENT_R_BIT|VK_COLOR_COMPONENT_G_BIT|VK_COLOR_COMPONENT_B_BIT;
    const auto rgba=rgb|VK_COLOR_COMPONENT_A_BIT;
    // AstroDomeOrbit: BLEND_ADD, LEQUAL/no-write, BACK.
    const uint32_t orbit=NEBULA_STATE_BLEND(NEBULA_BLEND_ADD,NEBULA_FACTOR_ONE,NEBULA_FACTOR_ONE)|
        NEBULA_STATE_DEPTH(1,NEBULA_COMPARE_LEQUAL,0)|NEBULA_STATE_CULL(NEBULA_CULL_BACK)|NEBULA_STATE_COLOR_WRITE;
    assert(site_state(orbit,scene,p)==StateResult::Ok);
    assert(p.raster.frontFace==VK_FRONT_FACE_CLOCKWISE&&p.raster.cullMode==VK_CULL_MODE_BACK_BIT);
    assert(p.depth.depthTestEnable&&!p.depth.depthWriteEnable&&p.depth.depthCompareOp==VK_COMPARE_OP_GREATER_OR_EQUAL);
    assert(p.colour.blendEnable&&p.colour.srcColorBlendFactor==VK_BLEND_FACTOR_ONE&&
           p.colour.dstColorBlendFactor==VK_BLEND_FACTOR_ONE&&p.colour.colorBlendOp==VK_BLEND_OP_ADD&&p.colour.colorWriteMask==rgb);
    // Flag: source alpha blend, depth-write only at fully opaque alpha, no cull.
    for(unsigned opaque=0;opaque<2;++opaque) {
        const uint32_t flag=NEBULA_STATE_BLEND(NEBULA_BLEND_ADD,NEBULA_FACTOR_SRC_ALPHA,NEBULA_FACTOR_INV_SRC_ALPHA)|
            NEBULA_STATE_DEPTH(1,NEBULA_COMPARE_LEQUAL,opaque)|NEBULA_STATE_CULL(NEBULA_CULL_NONE)|NEBULA_STATE_COLOR_WRITE;
        assert(site_state(flag,scene,p)==StateResult::Ok&&p.depth.depthWriteEnable==opaque&&p.raster.cullMode==VK_CULL_MODE_NONE);
        assert(p.colour.srcColorBlendFactor==VK_BLEND_FACTOR_SRC_ALPHA&&p.colour.dstColorBlendFactor==VK_BLEND_FACTOR_ONE_MINUS_SRC_ALPHA);
        assert(p.colour.srcAlphaBlendFactor==VK_BLEND_FACTOR_SRC_ALPHA&&p.colour.dstAlphaBlendFactor==VK_BLEND_FACTOR_ONE_MINUS_SRC_ALPHA);
    }
    // SpaceCocoon: BLEND_OPAQUE, LEQUAL/write, BACK; texture alpha selected
    // by the already verified shader material, not fixed state.
    const uint32_t cocoon=NEBULA_STATE_BLEND(NEBULA_BLEND_REPLACE,NEBULA_FACTOR_ONE,NEBULA_FACTOR_ZERO)|
        NEBULA_STATE_DEPTH(1,NEBULA_COMPARE_LEQUAL,1)|NEBULA_STATE_CULL(NEBULA_CULL_BACK)|NEBULA_STATE_COLOR_WRITE;
    assert(site_state(cocoon|NEBULA_STATE_ALPHA_WRITE,scene,p)==StateResult::Ok&&!p.colour.blendEnable&&p.depth.depthWriteEnable&&p.colour.colorWriteMask==rgb);
    assert(site_state(cocoon|NEBULA_STATE_ALPHA_WRITE,target,p)==StateResult::Ok&&p.colour.colorWriteMask==rgba);
    assert(site_state(NEBULA_STATE_ALPHA_WRITE,target,p)==StateResult::Ok&&p.colour.colorWriteMask==VK_COLOR_COMPONENT_A_BIT);
    constexpr VkCompareOp expected[]{VK_COMPARE_OP_NEVER,VK_COMPARE_OP_GREATER,VK_COMPARE_OP_EQUAL,VK_COMPARE_OP_GREATER_OR_EQUAL,
        VK_COMPARE_OP_LESS,VK_COMPARE_OP_NOT_EQUAL,VK_COMPARE_OP_LESS_OR_EQUAL,VK_COMPARE_OP_ALWAYS};
    for(unsigned i=0;i<8;++i) {
        assert(site_state(NEBULA_STATE_DEPTH(1,i,1),scene,p)==StateResult::Ok);
        assert(p.depth.depthCompareOp==expected[i]&&p.depth.depthTestEnable&&p.depth.depthWriteEnable);
    }
    // Exact 10 GX blend factor enums, colour and alpha transforms.
    constexpr VkBlendFactor factors[]{VK_BLEND_FACTOR_ZERO,VK_BLEND_FACTOR_ONE,VK_BLEND_FACTOR_SRC_COLOR,VK_BLEND_FACTOR_ONE_MINUS_SRC_COLOR,
        VK_BLEND_FACTOR_SRC_ALPHA,VK_BLEND_FACTOR_ONE_MINUS_SRC_ALPHA,VK_BLEND_FACTOR_DST_ALPHA,
        VK_BLEND_FACTOR_ONE_MINUS_DST_ALPHA,VK_BLEND_FACTOR_DST_COLOR,VK_BLEND_FACTOR_ONE_MINUS_DST_COLOR};
    for(unsigned a=0;a<10;++a)for(unsigned b=0;b<10;++b) {
        auto word=NEBULA_STATE_BLEND(NEBULA_BLEND_ADD,a,b)|NEBULA_STATE_COLOR_WRITE|NEBULA_STATE_ALPHA_WRITE;
        assert(site_state(word,target,p)==StateResult::Ok);
        assert(p.colour.srcColorBlendFactor==factors[a]&&p.colour.dstColorBlendFactor==factors[b]);
        assert(site_state(word,scene,p)==StateResult::Ok);
        assert(p.colour.srcColorBlendFactor==(a==NEBULA_FACTOR_DST_ALPHA?VK_BLEND_FACTOR_ONE:a==NEBULA_FACTOR_INV_DST_ALPHA?VK_BLEND_FACTOR_ZERO:factors[a]));
        assert(p.colour.dstColorBlendFactor==(b==NEBULA_FACTOR_DST_ALPHA?VK_BLEND_FACTOR_ONE:b==NEBULA_FACTOR_INV_DST_ALPHA?VK_BLEND_FACTOR_ZERO:factors[b]));
    }
    assert(site_state(NEBULA_STATE_BLEND(NEBULA_BLEND_ADD,NEBULA_FACTOR_SRC_COLOR,NEBULA_FACTOR_INV_DST_COLOR),target,p)==StateResult::Ok);
    assert(p.colour.srcAlphaBlendFactor==VK_BLEND_FACTOR_SRC_ALPHA&&p.colour.dstAlphaBlendFactor==VK_BLEND_FACTOR_ONE_MINUS_DST_ALPHA);
    assert(site_state(NEBULA_STATE_BLEND(NEBULA_BLEND_SUBTRACT,0,0),scene,p)==StateResult::Ok);
    assert(p.colour.srcColorBlendFactor==VK_BLEND_FACTOR_ONE&&p.colour.dstColorBlendFactor==VK_BLEND_FACTOR_ONE&&p.colour.alphaBlendOp==VK_BLEND_OP_REVERSE_SUBTRACT);
    assert(site_state(NEBULA_STATE_CULL(NEBULA_CULL_FRONT),scene,p)==StateResult::Ok&&p.raster.cullMode==VK_CULL_MODE_FRONT_BIT);
    assert(site_state(NEBULA_STATE_CULL(NEBULA_CULL_ALL),scene,p)==StateResult::Skip);
    assert(site_state(NEBULA_STATE_STENCIL(2,1),scene,p)==StateResult::Unsupported);
    scene.stencil_continuity=true;
    constexpr VkCompareOp stencil_tests[]{VK_COMPARE_OP_ALWAYS,VK_COMPARE_OP_EQUAL,VK_COMPARE_OP_NOT_EQUAL};
    constexpr VkStencilOp stencil_ops[]{VK_STENCIL_OP_KEEP,VK_STENCIL_OP_INCREMENT_AND_CLAMP,VK_STENCIL_OP_DECREMENT_AND_CLAMP,VK_STENCIL_OP_ZERO};
    for(unsigned i=1;i<=3;++i)for(unsigned j=0;j<4;++j) {
        assert(site_state(NEBULA_STATE_STENCIL(i,j),scene,p)==StateResult::Ok);
        assert(p.depth.stencilTestEnable&&p.depth.front.compareOp==stencil_tests[i-1]&&p.depth.front.passOp==stencil_ops[j]&&p.depth.back.passOp==stencil_ops[j]);
        assert(p.depth.front.reference==0&&p.depth.front.writeMask==255&&p.depth.back.compareMask==255);
    }
    assert(site_state(NEBULA_STATE_ALPHA_PASS,scene,p)==StateResult::Invalid);
    assert(site_state(NEBULA_STATE_STENCIL_OWN,scene,p)==StateResult::Invalid);
    assert(site_state(3,scene,p)==StateResult::Invalid);
    assert(site_state(NEBULA_STATE_BLEND(NEBULA_BLEND_ADD,10,0),scene,p)==StateResult::Invalid);
    assert(site_state(0x80000000u,scene,p)==StateResult::Unsupported);
    assert(site_state(NEBULA_STATE_PIXEL_SHADING,scene,p)==StateResult::Ok&&p.multisample.rasterizationSamples==VK_SAMPLE_COUNT_1_BIT);
    scene.samples=VK_SAMPLE_COUNT_2_BIT;assert(site_state(orbit,scene,p)==StateResult::Unsupported);scene.samples=VK_SAMPLE_COUNT_1_BIT;
    scene.auxiliary_outputs=true;assert(site_state(orbit,scene,p)==StateResult::Unsupported);scene.auxiliary_outputs=false;
    scene.depth_format=VK_FORMAT_UNDEFINED;assert(site_state(orbit,scene,p)==StateResult::Unsupported);
    assert(site_state(0,scene,p)==StateResult::Ok&&!p.depth.depthTestEnable);
    scene.colour_format=VK_FORMAT_R16G16B16A16_SFLOAT;assert(site_state(orbit,scene,p)==StateResult::Unsupported);
    std::puts("GALAXY_SITE_STATE PASS: native orbit/flag/cocoon, reverse-Z compares, 100 blends, masks and bounded stencil");
}
