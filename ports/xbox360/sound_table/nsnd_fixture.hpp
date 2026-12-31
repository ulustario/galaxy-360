#pragma once
#include "nsnd_table.hpp"
#include <array>
namespace galaxy::x360::nsnd::fixture {
inline constexpr char names[]="SE_SY_X360_DIAG_A\0BG_X360_DIAG_B\0ST_X360_DIAG_C";
inline constexpr std::size_t size=header+3*section_stride+3*group_stride+5*item_stride+sizeof names;
inline std::array<U8,size> make(Order order){
    std::array<U8,size> p{};std::size_t at=0;
    auto put=[&](U32 v){w32(p.data()+at,v,order);at+=4;};
    put(magic);put(1);put(3);put(3);put(5);put(0);put(0);put(0);put(sizeof names);put(0);put(0);put(3);
    for(U32 n:{3u,0u,1u,1u,3u,1u,1u,1u,2u,2u,0u,1u})put(n);
    for(U32 n:{3u,0u,3u,2u,3u,3u,1u,1u,2u,4u,0u,1u})put(n);
    auto item=[&](U8 type,U8 in,U8 prio,U8 vol,U16 res,U16 chord,U16 audible,U16 sound,U32 name){
        p[at++]=type;p[at++]=in;p[at++]=prio;p[at++]=vol;
        for(U16 n:{res,chord,audible,sound,U16(0),U16(0)}){w16(p.data()+at,n,order);at+=2;}
        put(none);put(name);
    };
    item(0x50,3,17,80,0,0,0x1234,0x5678,0);
    item(0x50,1,22,33,0,0,0x1122,0x3344,none);
    item(0x50,0,0,0,0,0,0,0,none);
    item(0x60,3,90,100,0x2345,0x6789,0,0xff00,18);
    item(0,2,0,0,0,0,0,0,33);
    std::memcpy(p.data()+at,names,sizeof names);return p;
}
} // namespace galaxy::x360::nsnd::fixture
