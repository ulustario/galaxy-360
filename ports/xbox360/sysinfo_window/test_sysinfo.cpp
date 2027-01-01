/* SPDX-License-Identifier: GPL-3.0-only */
#include "sysinfo_window_profile.hpp"
#include "sysinfo_window_fixture.hpp"
#include <cassert>
#include <array>
#include <cstdio>
namespace f=galaxy::x360::sysinfo_window_fixture;namespace p=galaxy360::sysinfo;
int main(){std::array<uint8_t,p::bytes> out{},raw{};std::memcpy(raw.data(),f::SysInfoWindow,p::bytes);assert(p::inspect(raw.data(),p::bytes)==p::Result::Ok);assert(p::normalize(raw.data(),p::bytes,out.data(),out.size(),p::Order::BigEndian)==p::Result::Ok);assert(!std::memcmp(out.data(),f::SysInfoWindow_be,p::bytes));assert(p::normalize(raw.data(),p::bytes,out.data(),out.size(),p::Order::Native)==p::Result::Ok&&!std::memcmp(out.data(),raw.data(),p::bytes));
 unsigned rejects=0;for(size_t n=0;n<p::bytes;++n){out.fill(0xa5);assert(p::normalize(raw.data(),n,out.data(),out.size())!=p::Result::Ok);for(auto x:out)assert(x==0xa5);++rejects;}
 unsigned mutations=0;for(size_t at=0;at<p::bytes;++at){raw[at]^=0xff;out.fill(0xa5);if(p::normalize(raw.data(),p::bytes,out.data(),out.size())!=p::Result::Ok){++mutations;for(auto x:out)assert(x==0xa5);}raw[at]^=0xff;}
 for(auto at:{0u,28u,100u,1400u,1436u,1536u,1832u,2136u,2296u,336u,388u,204u,292u,432u,648u}){raw[at]^=0x80;auto ret=p::inspect(raw.data(),p::bytes);if(at==100u)assert(ret==p::Result::Ok);else assert(ret!=p::Result::Ok);raw[at]^=0x80;}
 assert(p::normalize(raw.data(),p::bytes,raw.data(),p::bytes)!=p::Result::Ok);assert(p::normalize(raw.data(),p::bytes,out.data(),p::bytes-1)!=p::Result::Ok);assert(!std::memcmp(raw.data(),f::SysInfoWindow,p::bytes));
 std::printf("GALAXY_SYSINFO_PROFILE_HOST PASS bytes=%zu panes=13 text=2 window=2 picture=1 bounding=2 truncations=%u malformed_mutations=%u\n",p::bytes,rejects,mutations);}
