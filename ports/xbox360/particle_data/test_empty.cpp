#include "particle_empty.hpp"
#include <array>
#include <cstdio>
#include <cstdlib>
#ifdef __XSDK__
#include <xsdk/log.h>
#endif

namespace p=galaxy::x360::particle_empty;
using Bytes=std::array<p::U8,32>;
static void check(bool yes){if(!yes){std::puts("GALAXY_PARTICLE_EMPTY FAIL");std::abort();}}
int main(){
    const Bytes little={0x4e,0x50,0x54,0x43,1,0,0,0,0,0,0,0,0,0,0,0,32,0,0,0,32,0,0,0,0,0,0,0,0,0,0,0};
    const Bytes big={0x43,0x54,0x50,0x4e,0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,32,0,0,0,32,0,0,0,0,0,0,0,0};
    Bytes out{},untouched{};untouched.fill(0x5a);
    check(p::valid(little.data(),little.size(),p::Order::Little)&&p::valid(big.data(),big.size(),p::Order::Big));
    check(p::convert(little.data(),32,out.data(),32,p::Order::Little,p::Order::Big)&&out==big);
    check(p::convert(big.data(),32,out.data(),32,p::Order::Big,p::Order::Little)&&out==little);
    unsigned invalid=0;
    for(unsigned i=0;i<32;++i){out=untouched;check(!p::convert(little.data(),i,out.data(),32,p::Order::Little,p::Order::Big)&&out==untouched);++invalid;}
    for(unsigned i=0;i<32;++i)for(unsigned b=0;b<8;++b){
        auto bad=little;bad[i]^=p::U8(1u<<b);out=untouched;
        check(!p::convert(bad.data(),32,out.data(),32,p::Order::Little,p::Order::Big)&&out==untouched);++invalid;
    }
    out=untouched;
    check(!p::convert(little.data(),32,out.data(),31,p::Order::Little,p::Order::Big)&&out==untouched);++invalid;
    check(!p::convert(little.data(),32,out.data(),32,p::Order::Big,p::Order::Little)&&out==untouched);++invalid;
    check(!p::convert(nullptr,32,out.data(),32,p::Order::Little,p::Order::Big)&&out==untouched);++invalid;
    auto dup=little;check(!p::convert(dup.data(),32,dup.data(),32,p::Order::Little,p::Order::Big)&&dup==little);++invalid;
#ifdef __XSDK__
    xsdk_log_write("GALAXY_PARTICLE_EMPTY PASS bytes=32 resources=0 textures=0 invalid=%u native_big=%d",invalid,int(p::native_order==p::Order::Big));
#else
    std::printf("GALAXY_PARTICLE_EMPTY PASS bytes=32 resources=0 textures=0 invalid=%u native_big=%d\n",invalid,int(p::native_order==p::Order::Big));
#endif
    return 0;
}
