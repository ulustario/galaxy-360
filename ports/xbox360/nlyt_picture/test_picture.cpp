/* SPDX-License-Identifier: GPL-3.0-only */
#include "nlyt_picture.hpp"
#include "synthetic_picture.hpp"
#include <array>
#include <cstdio>
using namespace galaxy360::picture;
int main(){
    constexpr size_t n=sizeof synthetic_picture;std::array<uint8_t,n> src{},dest{},initial{};std::memcpy(src.data(),synthetic_picture,n);initial.fill(0x9b);dest=initial;Plan plan;
    if(inspect(src.data(),n,plan)!=Result::Ok)return 1;
    if(normalize(src.data(),n,dest.data(),n,Order::BigEndian)!=Result::Ok||std::memcmp(dest.data(),synthetic_picture_be,n)||std::memcmp(src.data(),synthetic_picture,n))return 2;
    if(normalize(src.data(),n,dest.data(),n)!=Result::Ok||dest!=src)return 3;
    unsigned negatives=0;for(size_t cut=0;cut<n;++cut){dest=initial;if(normalize(src.data(),cut,dest.data(),n)==Result::Ok||dest!=initial)return 4;++negatives;}
    auto reject=[&](size_t o,uint32_t val){auto temp=src;for(unsigned i=0;i<4;++i)temp[o+i]=uint8_t(val>>(8*i));dest=initial;++negatives;return normalize(temp.data(),n,dest.data(),n)!=Result::Ok&&dest==initial;};
    for(auto at:{0u,4u,8u,12u,16u,20u,24u,28u,32u,36u,40u,44u,48u,52u,56u,60u,64u,68u,72u,76u,80u,84u,88u,plan.picture+20,plan.material+64,plan.material+68,plan.material+104,plan.material+104+8,plan.material+104+16,plan.material+104+20,plan.material+104+24,plan.material+104+28,plan.material+104+32,plan.material+104+36,plan.material+104+40,plan.textures,plan.pane_table})if(!reject(at,0xffffffffu))return 5;
    dest=initial;if(normalize(src.data(),n,dest.data(),n-1)==Result::Ok||dest!=initial||normalize(src.data(),n,src.data(),n)==Result::Ok||std::memcmp(src.data(),synthetic_picture,n))return 6;
    unsigned mutations=0;for(size_t i=0;i<n;++i){auto temp=src;temp[i]^=0xff;dest=initial;if(normalize(temp.data(),n,dest.data(),n)!=Result::Ok&&dest!=initial)return 7;++mutations;}
    std::printf("GALAXY_NLYT_PICTURE_HOST PASS actual_cooker=1 bytes=%zu negatives=%u mutations=%u be_exact=1 raw_unchanged=1 no_partial=1\n",n,negatives,mutations);return 0;
}
