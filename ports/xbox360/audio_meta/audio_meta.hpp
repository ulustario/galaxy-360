#pragma once
// Subset diagnostico: tabelle BCT/BMT, CSW PCM silenzioso, NMES/CIT vuoti.
// Formati dell'importer native_data.rs/sound.rs, non asset del gioco.
#include "nsnd_table.hpp"
namespace galaxy::x360::audio_meta {
using nsnd::Order;using nsnd::U8;using nsnd::U16;using nsnd::U32;using nsnd::U64;
using nsnd::u16;using nsnd::u32;using nsnd::w16;using nsnd::w32;
enum class Kind { Speaker,Me };
struct Named {U32 count=0,names_at=0;};
inline bool separate(const U8* src,std::size_t n,U8* dst,std::size_t cap){
    if(!src||!dst||cap<n)return false;
    auto a=reinterpret_cast<std::uintptr_t>(src),b=reinterpret_cast<std::uintptr_t>(dst);
    return (a<=b?b-a:a-b)>=n;
}
inline bool named(const U8* p,std::size_t n,Order o,Kind kind,Named* view=nullptr,U32 waves=0){
    if(!p||n<12||n>0xffffffffu)return false;
    U32 count=u32(p,o),records=u32(p+4,o),names=u32(p+8,o);
    // signed counts in original SpkTable/ME callers, canonical packed records.
    const U64 expected=(12+U64(count)*6+3)&~U64(3),strings=expected+U64(count)*4;
    if(count>0x7fffffffu||records!=12||names!=expected||strings>n)return false;
    for(U32 i=0;i<count;++i){
        std::size_t at=12+std::size_t(i)*6;
        if(kind==Kind::Speaker&&(p[at+5]!=0||u16(p+at,o)>=waves||p[at+4]>127))return false;
    }
    for(std::size_t i=12+std::size_t(count)*6;i<names;++i)if(p[i])return false;
    std::size_t cursor=std::size_t(strings);
    for(U32 i=0;i<count;++i){
        U32 off=u32(p+names+std::size_t(i)*4,o);
        if(off!=cursor||cursor>=n)return false;
        const void* end=std::memchr(p+cursor,0,n-cursor);
        if(!end)return false;
        cursor=static_cast<const U8*>(end)-p+1;
    }
    if(cursor!=n)return false;
    if(view)*view={count,names};
    return true;
}
inline bool copy_named(const U8* src,std::size_t n,U8* dst,std::size_t cap,Order from,Order to,Kind kind,U32 waves=0){
    Named v;
    if(!separate(src,n,dst,cap)||!named(src,n,from,kind,&v,waves))return false;
    std::memcpy(dst,src,n);
    for(unsigned i=0;i<12;i+=4)w32(dst+i,u32(src+i,from),to);
    for(U32 i=0;i<v.count;++i){
        std::size_t at=12+std::size_t(i)*6;
        if(kind==Kind::Speaker){w16(dst+at,u16(src+at,from),to);w16(dst+at+2,u16(src+at+2,from),to);}
        else w16(dst+at+4,u16(src+at+4,from),to);
        at=v.names_at+std::size_t(i)*4;w32(dst+at,u32(src+at,from),to);
    }
    return true;
}
struct WaveView {U32 count=0;};
inline bool silent_csw(const U8* p,std::size_t n,Order o,WaveView* view=nullptr){
    if(!p||n<8||n>0x7fffffffu||u32(p,o)!=n)return false;
    U32 count=u32(p+4,o);U64 header=8+U64(count)*4;
    // Sottinsieme dei test: massimo 256 offset, strettamente ordinati
    // con alias consecutivi ammessi, regioni contigue e PCM tutto zero.
    if(count>256||header>n||(count==0&&header!=n))return false;
    U32 prior=0;
    for(U32 i=0;i<count;++i){
        U32 at=u32(p+8+4*i,o);
        if(at<header||at&3u||at>n-12||(i&&at<prior)||(!i&&at!=header))return false;
        if(i&&at==prior)continue;
        U32 size=u32(p+at,o),start=u32(p+at+4,o),end=u32(p+at+8,o);
        if(size&1u||size>0x7fffffffu||start>end||end>size/2)return false;
        U64 finish=U64(at)+12+size;
        U32 next=U32(n);
        for(U32 j=i+1;j<count;++j){U32 other=u32(p+8+4*j,o);if(other!=at){next=other;break;}}
        if(finish!=next||finish>n)return false;
        for(std::size_t b=at+12;b<finish;++b)if(p[b])return false;
        prior=at;
    }
    if(view)*view={count};
    return true;
}
inline bool copy_silent_csw(const U8* src,std::size_t n,U8* dst,std::size_t cap,Order from,Order to){
    WaveView v;
    if(!separate(src,n,dst,cap)||!silent_csw(src,n,from,&v))return false;
    std::memcpy(dst,src,n);
    for(U32 i=0;i<8+4*v.count;i+=4)w32(dst+i,u32(src+i,from),to);
    U32 prior=0;
    for(U32 i=0;i<v.count;++i){
        U32 at=u32(src+8+4*i,from);if(i&&at==prior)continue;
        for(unsigned j=0;j<12;j+=4)w32(dst+at+j,u32(src+at+j,from),to);
        prior=at; // PCM silenzioso: zero identico in entrambi gli ordini.
    }
    return true;
}
inline bool empty_nmes(const U8* p,std::size_t n,Order o){
    return p&&n==16&&u32(p,o)==0x53454d4eu&&u32(p+4,o)==2&&!u32(p+8,o)&&!u32(p+12,o);
}
inline bool copy_empty_nmes(const U8* src,std::size_t n,U8* dst,std::size_t cap,Order from,Order to){
    if(!separate(src,n,dst,cap)||!empty_nmes(src,n,from))return false;
    for(unsigned i=0;i<16;i+=4)w32(dst+i,u32(src+i,from),to);
    return true;
}
inline bool empty_cit(const U8* p,std::size_t n,Order o){
    return p&&n==16&&!u32(p,o)&&!std::memcmp(p+4,"CITS",4)&&u32(p+8,o)==16&&!u16(p+12,o)&&!u16(p+14,o);
}
inline bool copy_empty_cit(const U8* src,std::size_t n,U8* dst,std::size_t cap,Order from,Order to){
    if(!separate(src,n,dst,cap)||!empty_cit(src,n,from))return false;
    std::memcpy(dst,src,n);w32(dst+8,16,to);return true;
}
} // namespace galaxy::x360::audio_meta
