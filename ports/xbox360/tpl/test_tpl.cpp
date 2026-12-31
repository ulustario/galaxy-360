/* SPDX-License-Identifier: GPL-3.0-only */
#include "tpl_plain.hpp"
#include "synthetic_tpl.hpp"
#include <array>
#include <cstdio>
#include <cstring>
using namespace galaxy360::tpl;
int main(){
    constexpr size_t n=sizeof synthetic_tpl;
    std::array<uint8_t,n> src{},dest{},initial{};std::memcpy(src.data(),synthetic_tpl,n);
    initial.fill(0x9b);dest=initial;Plan plan{};
    if(inspect(src.data(),n,plan)!=Result::Ok||plan.count!=3||plan.first_header!=36)return 1;
    if(normalize(src.data(),n,dest.data(),n,Order::BigEndian)!=Result::Ok||std::memcmp(dest.data(),synthetic_tpl_be,n)||std::memcmp(src.data(),synthetic_tpl,n))return 2;
    if(normalize(src.data(),n,dest.data(),n)!=Result::Ok||std::memcmp(dest.data(),synthetic_tpl,n))return 3;
    unsigned negatives=0;
    for(size_t cut=0;cut<n;++cut){dest=initial;if(normalize(src.data(),cut,dest.data(),n)==Result::Ok||dest!=initial)return 4;++negatives;}
    auto reject=[&](size_t o,uint32_t val){auto temp=src;for(unsigned i=0;i<4;++i)temp[o+i]=uint8_t(val>>(8*i));dest=initial;++negatives;return normalize(temp.data(),n,dest.data(),n)!=Result::Ok&&dest==initial;};
    const auto h=plan.first_header;const auto rec=le32(src.data()+h+8);
    for(auto offset:{0u,4u,8u,12u,16u,h,h+4,h+8,h+12,h+16,h+20,h+24,h+28,rec+8,rec+12,rec+16,rec+20,rec+24,rec+28,rec+48})if(!reject(offset,0xffffffffu))return 5;
    if(!reject(4,0)||!reject(h+8,rec-32)||!reject(rec+12,64)||!reject(rec+24,32))return 6;
    dest=initial;if(normalize(src.data(),n,dest.data(),n-1)==Result::Ok||dest!=initial||normalize(src.data(),n,src.data(),n)==Result::Ok||std::memcmp(src.data(),synthetic_tpl,n))return 7;
    unsigned mutations=0;for(size_t i=0;i<n;++i){auto temp=src;temp[i]^=0xff;dest=initial;auto rc=normalize(temp.data(),n,dest.data(),n);if(rc!=Result::Ok&&dest!=initial)return 8;++mutations;}
    std::printf("GALAXY_TPL_PLAIN_HOST PASS images=3 bytes=%zu negatives=%u mutations=%u be_exact=1 raw_unchanged=1 no_partial=1\n",n,negatives,mutations);return 0;
}
