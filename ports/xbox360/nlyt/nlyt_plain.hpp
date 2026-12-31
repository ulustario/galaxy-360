/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <cmath>
#include <limits>

// Primo confine verificabile soltanto per NLYT v3 Pane/Bounding + Group,
// senza materiali, texture, font, payload o animazioni. Non chiamare come
// sostituto del parser generale: un kind non ancora coperto viene rifiutato.
namespace galaxy360::nlyt {
enum class Result : uint8_t { Ok, Invalid, Unsupported };
enum class Order : uint8_t { Native, BigEndian };
constexpr uint32_t none=0xffff, header_bytes=92, pane_bytes=72, group_bytes=12;
constexpr size_t max_bytes=16u*1024u*1024u; // limite memoria esplicito del primo gate
constexpr uint32_t max_depth=256; // limite esplicito del primo gate, non garanzia di tutte le scene

inline uint16_t le16(const uint8_t* p){
    return uint16_t(uint16_t(p[0])|uint16_t(p[1])<<8);
}
inline uint32_t le32(const uint8_t* p){
    return uint32_t(p[0])|uint32_t(p[1])<<8|uint32_t(p[2])<<16|uint32_t(p[3])<<24;
}
inline bool finite32(const uint8_t* p){
    const auto bits=le32(p);
    return (bits&0x7f800000u)!=0x7f800000u;
}
inline bool nonnegative32(const uint8_t* p){
    const auto bits=le32(p);
    return finite32(p)&&(!(bits&0x80000000u)||bits==0x80000000u);
}
inline void put16(uint8_t* d,uint16_t value,Order order){
    if(order==Order::Native)std::memcpy(d,&value,2);
    else {d[0]=uint8_t(value>>8);d[1]=uint8_t(value);}
}
inline void put32(uint8_t* d,uint32_t value,Order order){
    if(order==Order::Native)std::memcpy(d,&value,4);
    else {for(unsigned i=0;i<4;++i)d[i]=uint8_t(value>>(24-8*i));}
}
struct PlainLayout {
    const uint8_t* bytes=nullptr;size_t size=0;
    uint32_t panes=0,pane_at=0,groups=0,group_at=0,pool=0,pool_bytes=0;
    uint32_t slots=0,table=0,material_slots=0,material_table=0,group_slots=0,group_table=0;
    const uint8_t* pane(uint32_t n) const {return bytes+pane_at+size_t(n)*pane_bytes;}
    const uint8_t* group(uint32_t n) const {return bytes+group_at+size_t(n)*group_bytes;}
    uint32_t name_offset(bool is_group,uint32_t n) const {return le32(is_group?group(n):pane(n)+16);}
    // Consente al massimo i 16 byte del vero NameText<17>. Con stringhe
    // più lunghe il lettore originale troncava e alterava i lookup.
    bool name(uint32_t at,const uint8_t*& p,size_t& len) const {
        if(at>=pool_bytes||(at&&bytes[pool+at-1]))return false;
        p=bytes+pool+at;len=0;
        while(len<=16&&len<pool_bytes-at&&p[len])++len;
        return len<=16&&len<pool_bytes-at&&p[len]==0;
    }
    bool same(uint32_t a,uint32_t b) const {
        const uint8_t* p=nullptr,*q=nullptr;size_t n=0,m=0;
        return name(a,p,n)&&name(b,q,m)&&n==m&&std::memcmp(p,q,n)==0;
    }
    bool hash(uint32_t off,uint32_t& result) const {
        const uint8_t* p=nullptr;size_t n=0;if(!name(off,p,n))return false;
        result=0x811c9dc5u;for(size_t i=0;i<n;++i)result=(result^p[i])*0x01000193u;
        return true;
    }
    static bool table_size(uint32_t count,uint32_t slots){
        if(count>=none)return false;
        uint32_t want=4;while(want<count*2)want*=2;
        return slots==want;
    }
    // Prova il posizionamento canonico del writer: ogni ostacolo nella
    // catena di probing deve essere un nome inserito prima dell'entry.
    // Budget globale esplicito per input ostili con collisioni patologiche.
    bool canonical_table(bool is_group,uint32_t count,uint32_t count_slots,uint32_t at) const {
        uint64_t budget=uint64_t(count_slots)*64+count;
        uint32_t visited=0;
        for(uint32_t slot=0;slot<count_slots;++slot){
            const auto entry=le32(bytes+at+size_t(slot)*4);
            if(!entry)continue;
            if(entry>count)return false;
            const auto off=name_offset(is_group,entry-1);uint32_t h=0;
            if(!hash(off,h))return false;
            uint32_t p=h&(count_slots-1);
            while(p!=slot){
                if(!budget--)return false;
                const auto prev=le32(bytes+at+size_t(p)*4);
                if(!prev||prev>=entry||same(name_offset(is_group,prev-1),off))return false;
                p=(p+1)&(count_slots-1);
            }
            if(!is_group){
                // Catene sempre crescenti, stesso nome e stesso offset
                // deduplicato. Due catene non possono condividere un pane.
                uint32_t n=entry-1;
                for(;;){
                    if(!budget--||++visited>count||name_offset(false,n)!=off)return false;
                    const auto next=le16(pane(n)+8);
                    if(next==none)break;
                    if(next<=n||next>=count)return false;
                    n=next;
                }
            }
        }
        if(!is_group)return visited==count;
        // I gruppi non hanno next-same, ma la tabella contiene la prima
        // occorrenza. Ogni gruppo deve raggiungere il proprio primo nome.
        for(uint32_t n=0;n<count;++n){
            const auto off=name_offset(true,n);uint32_t h=0;
            if(!hash(off,h))return false;
            uint32_t slot=h&(count_slots-1);
            for(;;){
                if(!budget--)return false;
                const auto entry=le32(bytes+at+size_t(slot)*4);
                if(!entry||entry>count)return false;
                if(same(name_offset(true,entry-1),off)){
                    if(entry-1>n||name_offset(true,entry-1)!=off)return false;
                    break;
                }
                slot=(slot+1)&(count_slots-1);
            }
        }
        return true;
    }
    bool canonical_pool() const {
        uint32_t cursor=0;
        uint64_t budget=uint64_t(slots)*64+panes+groups;
        for(unsigned pass=0;pass<2;++pass){
            const bool is_group=pass==1;const uint32_t count=is_group?groups:panes;
            for(uint32_t n=0;n<count;++n){
                const auto off=name_offset(is_group,n);
                const uint8_t* p=nullptr;size_t len=0;
                if(!name(off,p,len)||off>cursor)return false;
                if(off==cursor){
                    // Il pool è comune: un nome nuovo dei gruppi non può
                    // duplicare quello già inserito dai pane.
                    if(is_group){
                        uint32_t h=0;if(!hash(off,h))return false;
                        uint32_t slot=h&(slots-1);
                        for(;;){
                            if(!budget--)return false;
                            const auto entry=le32(bytes+table+size_t(slot)*4);
                            if(!entry)break;
                            if(entry>panes||same(name_offset(false,entry-1),off))return false;
                            slot=(slot+1)&(slots-1);
                        }
                    }
                    cursor+=uint32_t(len+1);
                }
            }
        }
        return cursor==pool_bytes;
    }
    bool tree() const {
        uint16_t ancestors[max_depth]{};uint32_t depth=0;
        for(uint32_t i=0;i<panes;++i){
            while(depth&&i==le16(pane(ancestors[depth-1])+6))--depth;
            const auto* p=pane(i);
            const uint32_t parent=le16(p),child=le16(p+2),sibling=le16(p+4),end=le16(p+6);
            const auto want_parent=depth?uint32_t(ancestors[depth-1]):none;
            if(parent!=want_parent||(!depth)!=(i==0)||end<=i||end>panes)return false;
            const uint32_t parent_end=depth?le16(pane(parent)+6):panes;
            if(end>parent_end||(i==0&&end!=panes))return false;
            if(child!=(end>i+1?i+1:none)||sibling!=(depth&&end<parent_end?end:none))return false;
            if(p[11]>8||p[13]>1||p[14]>1||p[15]>1||le32(p+68))return false;
            for(unsigned f=28;f<68;f+=4)if(!finite32(p+f))return false;
            if(!nonnegative32(p+60)||!nonnegative32(p+64))return false;
            const uint8_t* text=nullptr;size_t len=0;
            if(!name(le32(p+16),text,len))return false;
            if(end>i+1){
                if(depth==max_depth)return false;
                ancestors[depth++]=uint16_t(i);
            }
        }
        return true;
    }
};
// Il writer del sottoinsieme senza payload emette gli intervalli in ordine
// deterministico: header, pane allineati16, zero material/texture/font,
// membri group 4-aligned, group table, tre hash table, pool, zero padding.
inline Result inspect(const void* input,size_t size,PlainLayout& out){
    out={};
    if(!input||size<header_bytes||size>std::numeric_limits<uint32_t>::max()-16u)return Result::Invalid;
    if(size>max_bytes)return Result::Unsupported;
    PlainLayout a{};a.bytes=static_cast<const uint8_t*>(input);a.size=size;
    const auto* b=a.bytes;
    if(le32(b)!=0x54594c4eu||le32(b+4)!=3)return Result::Invalid;
    const uint32_t flags=le32(b+8);
    if(flags&~3u||!nonnegative32(b+12)||!nonnegative32(b+16))return Result::Invalid;
    a.panes=le32(b+20);a.pane_at=le32(b+24);a.groups=le32(b+52);a.group_at=le32(b+56);
    a.pool=le32(b+60);a.pool_bytes=le32(b+64);a.slots=le32(b+68);a.table=le32(b+72);
    a.material_slots=le32(b+76);a.material_table=le32(b+80);a.group_slots=le32(b+84);a.group_table=le32(b+88);
    if(le32(b+28)||le32(b+36)||le32(b+44))return Result::Unsupported;
    if(!a.panes||a.panes>=none||a.groups>=none||(!bool(flags&2)&&a.groups)||
       !PlainLayout::table_size(a.panes,a.slots)||!PlainLayout::table_size(0,a.material_slots)||
       !PlainLayout::table_size(a.groups,a.group_slots))return Result::Invalid;
    uint64_t cursor=header_bytes;
    auto aligned=[&](uint32_t n)->bool{
        const uint64_t next=(cursor+n-1)&~uint64_t(n-1);
        if(next>size)return false;
        while(cursor<next)if(b[cursor++])return false;
        return true;
    };
    auto span=[&](uint32_t offset,uint64_t count,uint32_t stride,uint32_t alignment)->bool{
        if(!aligned(alignment)||cursor!=offset||count>(size-cursor)/stride)return false;
        cursor+=count*stride;return true;
    };
    if(!span(a.pane_at,a.panes,pane_bytes,16)||!span(le32(b+32),0,1,16)||
       !span(le32(b+40),0,1,4)||!span(le32(b+48),0,1,4))return Result::Invalid;
    for(uint32_t n=0;n<a.panes;++n){
        const auto kind=a.pane(n)[10];if(kind!=0&&kind!=4)return Result::Unsupported;
    }
    // La group table si trova dopo le liste, ma deve essere leggibile
    // prima di estrarre i suoi offset, con controllo separato preliminare.
    if(a.group_at>size||a.group_at%4||a.groups>(size-a.group_at)/group_bytes)return Result::Invalid;
    for(uint32_t n=0;n<a.groups;++n){
        const auto* g=a.group(n);const auto count=le32(g+4),offset=le32(g+8);
        if(!span(offset,count,2,4))return Result::Invalid;
        for(uint32_t i=0;i<count;++i)if(le16(b+offset+size_t(i)*2)>=a.panes)return Result::Invalid;
    }
    if(!span(a.group_at,a.groups,group_bytes,4)||!span(a.table,a.slots,4,4)||
       !span(a.material_table,a.material_slots,4,4)||!span(a.group_table,a.group_slots,4,4)||
       !span(a.pool,a.pool_bytes,1,4)||!aligned(4)||cursor!=size||!a.pool_bytes||b[a.pool+a.pool_bytes-1])return Result::Invalid;
    for(uint32_t i=0;i<a.material_slots;++i)if(le32(b+a.material_table+size_t(i)*4))return Result::Invalid;
    if(!a.tree())return Result::Invalid;
    for(uint32_t n=0;n<a.groups;++n){
        const uint8_t* p=nullptr;size_t len=0;if(!a.name(a.name_offset(true,n),p,len))return Result::Invalid;
    }
    if(!a.canonical_table(false,a.panes,a.slots,a.table)||
       !a.canonical_table(true,a.groups,a.group_slots,a.group_table)||!a.canonical_pool())return Result::Invalid;
    out=a;return Result::Ok;
}
inline Result normalize(const void* input,size_t size,void* output,size_t capacity,Order order=Order::Native){
    PlainLayout a;const auto status=inspect(input,size,a);if(status!=Result::Ok)return status;
    if(!output||capacity<size||reinterpret_cast<uintptr_t>(output)%16)return Result::Invalid;
    const auto x=reinterpret_cast<uintptr_t>(input),y=reinterpret_cast<uintptr_t>(output);
    if((x<=y&&y-x<size)||(y<x&&x-y<size))return Result::Invalid;
    auto* d=static_cast<uint8_t*>(output);const auto* b=a.bytes;
    std::memcpy(d,b,size);
    auto word=[&](size_t at){put32(d+at,le32(b+at),order);};
    auto half=[&](size_t at){put16(d+at,le16(b+at),order);};
    for(size_t at=0;at<header_bytes;at+=4)word(at);
    for(uint32_t i=0;i<a.panes;++i){
        const size_t at=a.pane_at+size_t(i)*pane_bytes;
        for(unsigned j=0;j<10;j+=2)half(at+j);
        word(at+16);for(unsigned j=28;j<72;j+=4)word(at+j);
    }
    for(uint32_t i=0;i<a.groups;++i){
        const size_t at=a.group_at+size_t(i)*group_bytes;
        const auto count=le32(b+at+4),offset=le32(b+at+8);
        for(uint32_t j=0;j<count;++j)half(offset+size_t(j)*2);
        for(unsigned j=0;j<12;j+=4)word(at+j);
    }
    for(uint32_t i=0;i<a.slots;++i)word(a.table+size_t(i)*4);
    for(uint32_t i=0;i<a.material_slots;++i)word(a.material_table+size_t(i)*4);
    for(uint32_t i=0;i<a.group_slots;++i)word(a.group_table+size_t(i)*4);
    return Result::Ok;
}
}
