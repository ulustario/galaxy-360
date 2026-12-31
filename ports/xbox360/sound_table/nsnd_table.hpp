#pragma once
// Sottinsieme diagnostico NSND v1: solo BST/BSTN cucinati, senza programmi,
// banche, wave, effetti o PCM. Valida prima di convertire in ordine nativo.
#include <cstddef>
#include <cstdint>
#include <cstring>
namespace galaxy::x360::nsnd {
using U8=std::uint8_t;using U16=std::uint16_t;using U32=std::uint32_t;using U64=std::uint64_t;
enum class Order { Little,Big };
constexpr U32 none=0xffffffffu,magic=0x444e534eu;
constexpr std::size_t header=48,section_stride=16,group_stride=16,item_stride=24;
inline U16 u16(const U8* p,Order o){return o==Order::Little?U16(p[0]|U16(p[1])<<8):U16(U16(p[0])<<8|p[1]);}
inline U32 u32(const U8* p,Order o){U32 n=0;for(unsigned i=0;i<4;++i)n=(n<<8)|p[o==Order::Little?3-i:i];return n;}
inline void w16(U8* p,U16 n,Order o){for(unsigned i=0;i<2;++i){p[o==Order::Little?i:1-i]=U8(n);n>>=8;}}
inline void w32(U8* p,U32 n,Order o){for(unsigned i=0;i<4;++i){p[o==Order::Little?i:3-i]=U8(n);n>>=8;}}
inline Order native_order(){const U16 n=1;return *reinterpret_cast<const U8*>(&n)?Order::Little:Order::Big;}
inline U32 max(U32 a,U32 b){return a>b?a:b;}
struct View { U32 sections=0,groups=0,items=0,names=0;std::size_t section_at=0,group_at=0,item_at=0,name_at=0; };
inline bool inspect(const U8* p,std::size_t size,Order order,View* result=nullptr){
    if(!p||size<header||size>0xffffffffu)return false;
    auto read=[&](std::size_t off){return u32(p+off,order);};
    if(read(0)!=magic||read(4)!=1||read(20)||read(24)||read(28)||read(36)||read(40)||read(44)!=3)return false;
    View v;v.sections=read(8);v.groups=read(12);v.items=read(16);v.names=read(32);
    // SoundID utilizza section/group 8 bit e indice 16 bit. I loop
    // originali dei convertitori usano u8/u16: vietare count che li avvolgono.
    if(v.sections>256||v.names%4)return false;
    const U64 extent=header+U64(v.sections)*section_stride+U64(v.groups)*group_stride+U64(v.items)*item_stride+v.names;
    if(extent!=size)return false;
    v.section_at=header;v.group_at=v.section_at+v.sections*section_stride;
    v.item_at=v.group_at+v.groups*group_stride;v.name_at=v.item_at+v.items*item_stride;
    auto string=[&](U32 off){return off<v.names&&(off==0||p[v.name_at+off-1]==0)&&std::memchr(p+v.name_at+off,0,v.names-off)!=nullptr;};
    U32 groups=0,items=0;
    for(U32 si=0;si<v.sections;++si){
        const std::size_t s=v.section_at+si*section_stride;
        U32 flags=read(s),first=read(s+4),table=read(s+8),names=read(s+12),count=max(table,names);
        if(flags>3||(!(flags&1)&&table)||(!(flags&2)&&names)||table>256||names>255||first!=groups||count>v.groups-groups)return false;
        for(U32 gi=0;gi<count;++gi){
            const std::size_t g=v.group_at+(groups+gi)*group_stride;
            U32 gf=read(g),f=read(g+4),tc=read(g+8),nc=read(g+12),total=max(tc,nc);
            if(gf>3||((gf&1)&&gi>=table)||((gf&2)&&gi>=names)||(!(gf&1)&&tc)||(!(gf&2)&&nc)||tc>65536||nc>65535||f!=items||total>v.items-items)return false;
            for(U32 ii=0;ii<total;++ii){
                const std::size_t x=v.item_at+(items+ii)*item_stride;
                const U8 type=p[x],in=p[x+1];U32 stream=read(x+16),name=read(x+20);
                if(in>3||((in&1)&&ii>=tc)||((in&2)&&ii>=nc)||u16(p+x+14,order)!=0)return false;
                if((in&1)&&((type&0xf0)!=0x50&&(type&0xf0)!=0x60&&(type&0xf0)!=0x70))return false;
                if((stream!=none)!=((in&1)&&(type&0xf0)==0x70)|| (stream!=none&&!string(stream)))return false;
                if((name!=none)!=bool(in&2)||(name!=none&&!string(name)))return false;
            }
            items+=total;
        }
        groups+=count;
    }
    if(groups!=v.groups||items!=v.items)return false;
    if(result)*result=v;
    return true;
}
inline bool copy(const U8* src,std::size_t size,U8* dst,std::size_t capacity,Order input,Order output){
    View v;
    if(!src||!dst||capacity<size||!inspect(src,size,input,&v))return false;
    // Gli intervalli non possono sovrapporsi: la sorgente mappata resta immutata.
    auto a=reinterpret_cast<std::uintptr_t>(src),b=reinterpret_cast<std::uintptr_t>(dst);
    if((a<=b?b-a:a-b)<size)return false;
    std::memcpy(dst,src,size);
    for(std::size_t i=0;i<v.item_at;i+=4)w32(dst+i,u32(src+i,input),output);
    for(U32 i=0;i<v.items;++i){std::size_t x=v.item_at+i*item_stride;
        for(std::size_t j=4;j<16;j+=2)w16(dst+x+j,u16(src+x+j,input),output);
        for(std::size_t j=16;j<24;j+=4)w32(dst+x+j,u32(src+x+j,input),output);
    }
    return true;
}
} // namespace galaxy::x360::nsnd
