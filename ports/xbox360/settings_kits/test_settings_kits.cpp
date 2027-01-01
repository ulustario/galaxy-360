/* SPDX-License-Identifier: GPL-3.0-only */
#include "settings_kits_profile.hpp"
#include "settings_kits_fixture.hpp"
#include <array>
#include <cassert>
#include <cstdio>
namespace k=galaxy360::settingskits;namespace f=galaxy::x360::settings_kits_fixture;
template<size_t N> void test(k::Kind kind,const uint8_t (&le)[N],const uint8_t (&be)[N]){
 std::array<uint8_t,N> in{},out{};std::memcpy(in.data(),le,N);k::Plan plan;assert(k::inspect(kind,in.data(),N,plan)==k::Result::Ok);assert(k::normalize(kind,in.data(),N,out.data(),N,k::Order::BigEndian)==k::Result::Ok&&!std::memcmp(out.data(),be,N));assert(k::normalize(kind,in.data(),N,out.data(),N)==k::Result::Ok&&!std::memcmp(out.data(),le,N));
 unsigned rejected=0;for(size_t n=0;n<N;++n){out.fill(0xa5);assert(k::normalize(kind,in.data(),n,out.data(),N)!=k::Result::Ok);for(auto x:out)assert(x==0xa5);}
 for(size_t i=0;i<N;++i){in[i]^=0xff;out.fill(0xa5);if(k::normalize(kind,in.data(),N,out.data(),N)!=k::Result::Ok){++rejected;for(auto x:out)assert(x==0xa5);}in[i]^=0xff;}
 assert(k::normalize(kind,in.data(),N,in.data(),N)!=k::Result::Ok&&k::normalize(kind,in.data(),N,out.data(),N-1)!=k::Result::Ok&&!std::memcmp(in.data(),le,N));
 for(auto at:{0u,20u,24u,plan.panes,plan.mats+4,plan.pane_table,plan.pool}){in[at]^=0x80;assert(k::inspect(kind,in.data(),N,plan)!=k::Result::Ok);in[at]^=0x80;}
 std::printf("GALAXY_SETTINGS_KIT_HOST PASS kind=%u bytes=%zu truncations=%zu malformed_mutations=%u\n",unsigned(kind),N,N,rejected);
}
int main(){test(k::Kind::Information,f::InformationWindow,f::InformationWindow_be);test(k::Kind::Mini,f::SysInfoWindowMini,f::SysInfoWindowMini_be);test(k::Kind::Back,f::BackButton,f::BackButton_be);}
