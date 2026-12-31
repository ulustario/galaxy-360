/* SPDX-License-Identifier: GPL-3.0-only */
#include "glyph_input.hpp"
#include "galaxy_nfnt_fixture.hpp"
using namespace galaxy::x360::material;
static bool inspect(void*,const GlyphInput& f){
    const auto& a=f.vertices[0];const auto& b=f.vertices[2];const auto& c=f.vertices[6];const auto& d=f.vertices[8];
    if(a.position.x!=4||a.position.y!=8||b.position.x!=24||b.position.y!=32||c.position.x!=36||c.position.y!=8||d.position.x!=52||d.position.y!=32||a.uv.x!=1.f/16||a.uv.y!=1.f/8||c.uv.x!=.5f)return false;
    for(auto& v:f.vertices)if(v.colour.x!=1||v.colour.y!=1||v.colour.z!=1||v.colour.w!=1)return false;
    if(f.draw.sampler.minFilter!=VK_FILTER_NEAREST||f.draw.sampler.magFilter!=VK_FILTER_NEAREST||f.draw.pixel.minimum.x!=0||f.draw.pixel.maximum.w!=1)return false;
    // Due colori distinti, inclusa alpha semitrasparente: esatto BGRA del record nativo.
    const auto* r=f.sheet+(2*16+2)*4;const auto* t=f.sheet+(2*16+8)*4;
    return r[0]==0&&r[1]==0&&r[2]==255&&r[3]==255&&t[0]==255&&t[1]==255&&t[2]==0&&t[3]==128;
}
int main(){static GlyphInput input;VkPhysicalDeviceFeatures f{};VkPhysicalDeviceLimits l{};l.maxSamplerAnisotropy=1;l.maxSamplerLodBias=16;
    if(!input.run(galaxy_nfnt_fixture,sizeof galaxy_nfnt_fixture,inspect,nullptr,f,l))return 1;
    std::puts("GALAXY_GLYPH_INPUT_HOST PASS: ResFont CharWriter Frame::end, 2 instances, 12 expanded vertices, 1 texture register/free (no GPU)");return 0;}
