/* SPDX-License-Identifier: GPL-3.0-only */
#include "capture_input.hpp"
using namespace galaxy::x360::material;
static bool consume(void*,const NebulaFrameList&,const ScreenPictureDraw& d){
    const Vertex& a=d.vertices[0],&b=d.vertices[1],&c=d.vertices[2],&e=d.vertices[5];
    if(a.position.x||a.position.y||b.position.x!=832||b.position.y||c.position.x!=832||c.position.y!=456||
       e.position.x||e.position.y!=456||a.uv.x||a.uv.y||b.uv.x!=1||b.uv.y||c.uv.x!=1||c.uv.y!=1||e.uv.x||e.uv.y!=1)return false;
    for(const auto& v:d.vertices)if(v.position.z||v.colour.x!=1||v.colour.y!=1||v.colour.z!=1||v.colour.w!=1)return false;
    if(d.state.colour.colorWriteMask!=(VK_COLOR_COMPONENT_R_BIT|VK_COLOR_COMPONENT_G_BIT|VK_COLOR_COMPONENT_B_BIT))return false;
    const auto& p=d.vertex.projection;
    auto clip=[&](const Vertex& v,const Row& row){return row.x*v.position.x+row.y*v.position.y+row.z*v.position.z+row.w;};
    if(std::fabs(clip(a,p[0])+1)>1e-5f||std::fabs(clip(c,p[0])-1)>1e-5f||
       std::fabs(clip(a,p[1])-1)>1e-5f||std::fabs(clip(c,p[1])+1)>1e-5f||
       std::fabs(clip(a,p[3])-1)>1e-5f)return false;
    return true;
}
int main(){
    static CaptureInput f;VkPhysicalDeviceFeatures features{};VkPhysicalDeviceLimits limits{};
    limits.maxSamplerAnisotropy=1;limits.maxSamplerLodBias=16;
    if(!f.run_capture(consume,nullptr,features,limits))return 1;
    std::puts("GALAXY_CAPTURE_PICTURE_HOST PASS original MR::drawScreenPicture target=1 draw=1 vertices=6 rows=5 capture=1 show=1 freed=1 (no GPU)");
    return 0;
}
