#include "nbti_plain.hpp"
#include "synthetic_nbti.hpp"
#include <array>
#include <cassert>
#include <cstdio>
int main(){using namespace galaxy360::nbti;constexpr size_t n=sizeof synthetic_nbti;std::array<uint8_t,n> out{},temp{};assert(inspect(synthetic_nbti,n)==Result::Ok);assert(galaxy360::nbti::normalize(synthetic_nbti,n,out.data(),n,Order::BigEndian)==Result::Ok&&!std::memcmp(out.data(),synthetic_nbti_be,n));for(size_t z=0;z<n;z++){out.fill(0x5a);assert(galaxy360::nbti::normalize(synthetic_nbti,z,out.data(),n)!=Result::Ok);for(auto p:out)assert(p==0x5a);}unsigned rejected=0;for(size_t i=0;i<n;++i){std::memcpy(temp.data(),synthetic_nbti,n);temp[i]^=0xff;out.fill(0x5a);if(galaxy360::nbti::normalize(temp.data(),n,out.data(),n)!=Result::Ok){++rejected;for(auto p:out)assert(p==0x5a);}}out.fill(0x5a);assert(galaxy360::nbti::normalize(synthetic_nbti,n,out.data(),n-1)!=Result::Ok);for(auto p:out)assert(p==0x5a);assert(galaxy360::nbti::normalize(temp.data(),n,temp.data(),n)!=Result::Ok);std::printf("GALAXY_NBTI_PURE PASS bytes=%zu truncations=%zu mutations=%zu rejected=%u\n",n,n,n,rejected);}
