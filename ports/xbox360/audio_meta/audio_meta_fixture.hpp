#pragma once
#include "audio_meta.hpp"
#include <array>
namespace galaxy::x360::audio_meta::fixture {
inline constexpr char speaker_names[]="X360_DIAG_SPK_A\0X360_DIAG_SPK_B";
inline constexpr char me_names[]="X360_DIAG_ME_A\0X360_DIAG_ME_B";
template<Kind K> inline auto table(Order order){
    const char* names=K==Kind::Speaker?speaker_names:me_names;
    constexpr std::size_t names_size=K==Kind::Speaker?sizeof speaker_names:sizeof me_names;
    std::array<U8,32+names_size> out{};auto* p=out.data();
    w32(p,2,order);w32(p+4,12,order);w32(p+8,24,order);
    if constexpr(K==Kind::Speaker){
        w16(p+12,0,order);w16(p+14,0x1234,order);p[16]=40;
        w16(p+18,1,order);w16(p+20,0x5678,order);p[22]=60;
    }else{
        p[12]=80;p[13]=50;p[14]=64;p[15]=20;w16(p+16,0x2345,order);
        p[18]=82;p[19]=49;p[20]=63;p[21]=21;w16(p+22,0x6789,order);
    }
    w32(p+24,32,order);w32(p+28,U32(32+std::strlen(names)+1),order);
    std::memcpy(p+32,names,names_size);return out;
}
inline std::array<U8,56> waves(Order o){
    std::array<U8,56> out{};auto* p=out.data();
    w32(p,56,o);w32(p+4,2,o);w32(p+8,16,o);w32(p+12,36,o);
    w32(p+16,8,o);w32(p+20,0,o);w32(p+24,4,o);
    w32(p+36,8,o);w32(p+40,0,o);w32(p+44,0,o);
    return out; // sedici byte PCM tutti zero: silenzio, niente melodia.
}
inline std::array<U8,16> empty_me(Order o){std::array<U8,16> p{};w32(p.data(),0x53454d4eu,o);w32(p.data()+4,2,o);return p;}
inline std::array<U8,16> empty_chord(Order o){std::array<U8,16> p{};std::memcpy(p.data()+4,"CITS",4);w32(p.data()+8,16,o);return p;}
} // namespace galaxy::x360::audio_meta::fixture
