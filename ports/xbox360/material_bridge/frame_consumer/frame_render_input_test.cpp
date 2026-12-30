/* SPDX-License-Identifier: GPL-3.0-only */
#include "frame_render_input.hpp"
#include <cassert>
#include <cstdio>
using namespace galaxy::x360::material;
namespace {
bool check(void*,const RealFrameInput& f) {
    assert(f.draw_count==4&&f.registry.pipeline_count==3&&f.registry.table_count==2);
    assert(f.texels[0]==255&&f.texels[1]==255&&f.texels[2]==255&&f.texels[3]==255&&f.texels[11]==0);
    for(unsigned n=0;n<4;++n) {
        const auto& d=f.draws[n];
        assert(d.site.material.program==(n<2?Program::FlatColour:Program::TexModulate));
        assert(d.site.geometry.draw_count==6&&!d.site.geometry.vertices&&!d.site.geometry.indices);
        assert(d.state.depth.depthCompareOp==VK_COMPARE_OP_GREATER_OR_EQUAL);
        assert(bool(d.state.depth.depthWriteEnable)==(n!=3)&&bool(d.state.colour.blendEnable)==(n==3));
        assert(!(d.state.colour.colorWriteMask&VK_COLOR_COMPONENT_A_BIT));
        assert(d.vertices[3].position.x==d.vertices[0].position.x&&d.vertices[5].position.x>0);
    }
    assert(f.draws[0].site.material.vertex.constants.x==1&&f.draws[1].site.material.vertex.constants.y==1);
    assert(f.draws[2].site.material.pixel.params.x==1&&f.draws[2].site.material.pixel.params.y==0);
    assert(f.draws[3].site.material.pixel.params.x==.5f&&f.draws[3].site.material.pixel.params.y==1);
    assert(f.draws[3].state.colour.srcColorBlendFactor==VK_BLEND_FACTOR_SRC_ALPHA);
    return true;
}
}
int main() {
    static RealFrameInput input;VkPhysicalDeviceFeatures f{};VkPhysicalDeviceLimits l{};l.maxSamplerAnisotropy=16;l.maxSamplerLodBias=4;
    assert(input.run(check,nullptr,f,l));
    std::puts("GALAXY_REAL_FRAME_GPU_INPUT_HOST PASS: original texture register/free, 4 real draws, 24 vertices, correct state/UBO and release (no GPU)");
}
