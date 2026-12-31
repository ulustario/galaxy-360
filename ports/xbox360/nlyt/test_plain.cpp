/* SPDX-License-Identifier: GPL-3.0-only */
#include "nlyt_plain.hpp"
#include "synthetic_nlyt.hpp"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <initializer_list>

using namespace galaxy360::nlyt;
constexpr size_t n=sizeof synthetic_nlyt;
alignas(16) static uint8_t raw[n],dest[n],before[n];
static unsigned negative=0,fuzz=0;
static bool poison(){
    for(uint8_t v:dest)if(v!=0x5a)return false;
    return true;
}
static void reset(){
    std::memcpy(raw,synthetic_nlyt,n);
    std::memset(dest,0x5a,n);
}
static void set32(size_t at,uint32_t val){for(unsigned i=0;i<4;++i)raw[at+i]=uint8_t(val>>(8*i));}
static void set16(size_t at,uint16_t val){raw[at]=uint8_t(val);raw[at+1]=uint8_t(val>>8);}
static bool reject(size_t size=n,Result expected=Result::Invalid){
    std::memcpy(before,raw,n);
    const auto r=normalize(raw,size,dest,n,Order::BigEndian);
    if(r!=expected||!poison()||std::memcmp(raw,before,n)){
        std::printf("GALAXY_NLYT reject failure n=%u result=%u expected=%u size=%zu\n",negative,unsigned(r),unsigned(expected),size);return false;
    }
    ++negative;return true;
}
#define TEST(expr) do{if(!(expr)){std::printf("GALAXY_NLYT failed line %d\n",__LINE__);return 1;}}while(0)
int main(){
    reset();PlainLayout a;
    TEST(inspect(raw,n,a)==Result::Ok&&a.panes==5&&a.groups==2);
    const auto panes=a.pane_at,groups=a.group_at,pool=a.pool,table=a.table,mtable=a.material_table,gtable=a.group_table;
    const auto group_member=le32(raw+groups+8);
    TEST(normalize(raw,n,dest,n,Order::BigEndian)==Result::Ok&&std::memcmp(dest,synthetic_nlyt_be,n)==0&&std::memcmp(raw,synthetic_nlyt,n)==0);
    uint16_t endian=0x0102;const auto* expected=(*reinterpret_cast<uint8_t*>(&endian)==1)?synthetic_nlyt_be:synthetic_nlyt;
    TEST(normalize(raw,n,dest,n)==Result::Ok&&std::memcmp(dest,expected,n)==0);
    alignas(16) uint8_t unaligned[n+1];std::memcpy(unaligned+1,raw,n);
    TEST(normalize(unaligned+1,n,dest,n,Order::BigEndian)==Result::Ok&&std::memcmp(dest,synthetic_nlyt_be,n)==0);
    for(size_t size=0;size<n;++size){reset();TEST(reject(size));}
    reset();set32(0,0x1234);TEST(reject());
    reset();set32(4,4);TEST(reject());
    reset();set32(8,4);TEST(reject());
    reset();set32(12,0x7fc00000);TEST(reject());
    reset();set32(16,0xbf800000);TEST(reject());
    reset();set32(20,0);TEST(reject());
    reset();set32(20,0xffffffff);TEST(reject());
    reset();set32(24,panes+4);TEST(reject());
    reset();set32(28,1);TEST(reject(n,Result::Unsupported));
    reset();set32(32,panes);TEST(reject());
    reset();set32(40,0);TEST(reject());
    reset();set32(52,0xffffffff);TEST(reject());
    reset();set32(56,panes);TEST(reject());
    reset();set32(60,table);TEST(reject());
    reset();set32(64,0xffffffff);TEST(reject());
    reset();set32(68,1);TEST(reject());
    reset();set32(72,panes);TEST(reject());
    reset();set32(76,8);TEST(reject());
    reset();set32(84,0xffffffff);TEST(reject());
    reset();set16(panes,1);TEST(reject());
    reset();set16(panes+72,2);TEST(reject());
    reset();set16(panes+2,2);TEST(reject());
    reset();set16(panes+72+4,4);TEST(reject());
    reset();set16(panes+72+6,5);TEST(reject());
    reset();set16(panes+72+8,1);TEST(reject());
    reset();set16(panes+72+8,none);TEST(reject());
    reset();raw[panes+10]=1;TEST(reject(n,Result::Unsupported));
    reset();raw[panes+11]=9;TEST(reject());
    reset();raw[panes+13]=2;TEST(reject());
    reset();set32(panes+16,1);TEST(reject());
    reset();set32(panes+16,0xffffffff);TEST(reject());
    reset();set32(panes+28,0x7f800000);TEST(reject());
    reset();set32(panes+60,0xbf800000);TEST(reject());
    reset();set32(panes+68,1);TEST(reject());
    reset();raw[pool+le32(raw+64)-1]=1;TEST(reject());
    reset();set32(table+5*4,2);TEST(reject());
    reset();set32(table+6*4,1);TEST(reject());
    reset();set32(table+5*4,0);TEST(reject());
    reset();set32(table+4*4,0xffffffff);TEST(reject());
    reset();set32(mtable,1);TEST(reject());
    reset();set32(gtable,0xffffffff);TEST(reject());
    reset();set16(group_member,5);TEST(reject());
    reset();set32(groups+4,0xffffffff);TEST(reject());
    reset();set32(groups+8,panes);TEST(reject());
    reset();set32(groups+12+8,0);TEST(reject());
    reset();TEST(normalize(raw,n,raw,n)==Result::Invalid&&std::memcmp(raw,synthetic_nlyt,n)==0);
    reset();TEST(normalize(raw,n,dest,n-1)==Result::Invalid&&poison());
    reset();TEST(normalize(raw,n,unaligned+1,n)==Result::Invalid);
    reset();TEST(normalize(nullptr,n,dest,n)==Result::Invalid&&poison());
    for(size_t i=0;i<n;++i)for(uint8_t delta:{uint8_t(1),uint8_t(0x80)}){
        reset();raw[i]^=delta;std::memcpy(before,raw,n);
        const auto r=normalize(raw,n,dest,n);
        TEST(std::memcmp(raw,before,n)==0);
        if(r!=Result::Ok)TEST(poison());
        ++fuzz;
    }
    std::printf("GALAXY_NLYT_BOUNDED_PLAIN PASS bytes=%zu negative=%u fuzz=%u native_copy=1 exact_be=1 raw_unchanged=1\n",n,negative,fuzz);
}
