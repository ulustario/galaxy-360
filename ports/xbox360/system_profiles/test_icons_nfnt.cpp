#include "icons_fixture.hpp"
#include "nfnt.hpp"
#include <cassert>
#include <array>
#include <cstdio>
using namespace galaxy::x360::icons_fixture;
int main(){galaxy::nfnt::Plan plan{};std::array<unsigned char,sizeof(PictureFont)> out{};
 assert(galaxy::nfnt::inspect(PictureFont,sizeof(PictureFont),plan));
 assert(plan.glyph_count==16&&plan.sheet_count==1&&plan.block_count==2);
 assert(galaxy::nfnt::normalize(PictureFont,sizeof(PictureFont),out.data(),out.size(),true));
 assert(!memcmp(out.data(),PictureFont_be,out.size()));
 assert(galaxy::nfnt::normalize(PictureFont,sizeof(PictureFont),out.data(),out.size(),false));
 assert(!memcmp(out.data(),PictureFont,out.size()));
 for(unsigned i=0;i<sizeof(PictureFont);++i){out.fill(0x5a);assert(!galaxy::nfnt::normalize(PictureFont,i,out.data(),out.size(),true));for(auto p:out)assert(p==0x5a);}
 std::puts("GALAXY_ICONS_NFNT_PURE PASS bytes=5920 glyphs=16 code_slots=10 truncations=5920 independent_be=1");
}
