#include "nlyt_text_window.hpp"
#include "synthetic_text_window.hpp"
#include <array>
#include <cassert>
#include <cstdio>
namespace tw=galaxy360::textwindow;using namespace galaxy::x360::text_window_fixture;
template<size_t N> void test(const uint8_t (&le)[N],const uint8_t (&be)[N],tw::Kind kind){
 tw::Plan plan;std::array<uint8_t,N> out{},temp{};
 assert(tw::inspect(le,N,plan)==tw::Result::Ok&&plan.kind==kind);
 assert(tw::normalize(le,N,out.data(),N,tw::Order::BigEndian)==tw::Result::Ok&&!memcmp(out.data(),be,N));
 for(size_t n=0;n<N;++n){out.fill(0x5a);assert(tw::normalize(le,n,out.data(),N)!=tw::Result::Ok);for(auto x:out)assert(x==0x5a);}
 unsigned bad=0;for(size_t i=0;i<N;++i){memcpy(temp.data(),le,N);temp[i]^=0xff;out.fill(0x5a);if(tw::normalize(temp.data(),N,out.data(),N)!=tw::Result::Ok){++bad;for(auto x:out)assert(x==0x5a);}}
 out.fill(0x5a);assert(tw::normalize(le,N,out.data(),N-1)!=tw::Result::Ok);for(auto x:out)assert(x==0x5a);
 memcpy(temp.data(),le,N);assert(tw::normalize(temp.data(),N,temp.data(),N)!=tw::Result::Ok&&!memcmp(temp.data(),le,N));
 auto mismatch=[&](size_t o,uint8_t v){memcpy(temp.data(),le,N);temp[o]=v;out.fill(0x5a);assert(tw::normalize(temp.data(),N,out.data(),N)!=tw::Result::Ok);for(auto x:out)assert(x==0x5a);};
 if(kind==tw::Kind::Text){mismatch(plan.text,0x1a);mismatch(plan.payload+4,1);mismatch(plan.payload+6,1);mismatch(plan.payload+40,0xff);}
 else{mismatch(plan.payload+16,3);mismatch(plan.frame+2,1);mismatch(plan.content+18,2);mismatch(plan.frame,1);}
 printf("GALAXY_NLYT_TEXT_WINDOW_PURE profile=%s bytes=%zu truncations=%zu mutations=%zu rejected=%u\n",kind==tw::Kind::Text?"Text":"Window",N,N,N,bad);
}
int main(){test(SyntheticText,SyntheticText_be,tw::Kind::Text);test(SyntheticWindow,SyntheticWindow_be,tw::Kind::Window);puts("GALAXY_NLYT_TEXT_WINDOW_PURE PASS");}
