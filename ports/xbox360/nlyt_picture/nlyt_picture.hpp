/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <initializer_list>
// First real cooker-backed Picture subset. Scope: a root plain pane with
// one picture child, one material/texture, one coord and one SRT/generator,
// no font/window/animation/indirect stages. Reject everything else.
namespace galaxy360::picture {
enum class Result { Ok, Invalid, Unsupported };
enum class Order { Native, BigEndian };
inline uint16_t le16(const uint8_t* p){return uint16_t(p[0])|uint16_t(p[1])<<8;}
inline uint32_t le32(const uint8_t* p){return uint32_t(le16(p))|uint32_t(le16(p+2))<<16;}
inline uint64_t le64(const uint8_t* p){return uint64_t(le32(p))|uint64_t(le32(p+4))<<32;}
inline bool finite(const uint8_t* p){return (le32(p)&0x7f800000u)!=0x7f800000u;}
inline bool nonnegative(const uint8_t* p){auto x=le32(p);return finite(p)&&(!(x&0x80000000u)||x==0x80000000u);}
inline bool zero(const uint8_t* p,size_t n){for(size_t i=0;i<n;++i)if(p[i])return false;return true;}
inline uint32_t hash(const uint8_t* s){uint32_t h=0x811c9dc5u;for(;*s;++s)h=(h^*s)*0x1000193u;return h;}
struct Span {uint32_t count=0,at=0;};
struct Form {Span rows,textures,inputs;};
struct Plan {uint32_t coords=0,picture=0,panes=0,material=0,textures=0,pane_table=0,material_table=0,group_table=0,pool=0,pool_bytes=0;
    Span maps,srt,generator,coordmap;Form forms[4];};
struct Reader {
    const uint8_t* p; size_t n,at=92;
    bool align(unsigned a){size_t end=(at+a-1)&~size_t(a-1);if(end>n||!zero(p+at,end-at))return false;at=end;return true;}
    bool span(size_t pos,size_t size,unsigned alignment=4){if(!align(alignment)||pos!=at||size>n-at)return false;at+=size;return true;}
    bool list(const uint8_t* s,Span& v,uint32_t expected,uint32_t bytes){v={le32(s),le32(s+4)};return v.count==expected&&(!v.count?v.at==0:span(v.at,size_t(v.count)*bytes));}
    bool bounded_list(const uint8_t* s,Span& v,uint32_t max,uint32_t bytes){v={le32(s),le32(s+4)};return v.count<=max&&(!v.count?v.at==0:span(v.at,size_t(v.count)*bytes));}
};
inline bool name(const uint8_t* pool,size_t n,uint32_t at,size_t max,const uint8_t*& out,size_t& len){
    if(at>=n||(at&&pool[at-1]))return false;
    out=pool+at;len=0;while(len<=max&&len<n-at&&out[len])++len;return len&&len<=max&&len<n-at&&out[len]==0;
}
inline bool table(const uint8_t* p,uint32_t at,const uint8_t* a,const uint8_t* b=nullptr){
    uint32_t want[4]{};if(a)want[hash(a)&3]=1;
    if(b){auto slot=hash(b)&3;while(want[slot])slot=(slot+1)&3;want[slot]=2;}
    for(unsigned i=0;i<4;++i)if(le32(p+at+4*i)!=want[i])return false;
    return true;
}
inline Result inspect(const void* ptr,size_t n,Plan& out){
    out={};if(!ptr||n<92||n>16u*1024u*1024u)return Result::Invalid;
    auto p=static_cast<const uint8_t*>(ptr);Reader r{p,n};Plan q;
    if(std::memcmp(p,"NLYT",4)||le32(p+4)!=3||!nonnegative(p+12)||!nonnegative(p+16))return Result::Invalid;
    if(le32(p+8)!=3||le32(p+20)!=2||le32(p+28)!=1||le32(p+36)!=1||le32(p+44)||le32(p+52)||le32(p+68)!=4||le32(p+76)!=4||le32(p+84)!=4)return Result::Unsupported;
    q.panes=le32(p+24);q.material=le32(p+32);q.textures=le32(p+40);q.pane_table=le32(p+72);q.material_table=le32(p+80);q.group_table=le32(p+88);q.pool=le32(p+60);q.pool_bytes=le32(p+64);
    // Need the pane/material headers inside n before inspecting their payload offsets.
    if(q.panes>n||144>n-q.panes||q.material>n||296>n-q.material)return Result::Invalid;
    const auto root=p+q.panes,pic=root+72,m=p+q.material;
    const uint16_t none=65535;const uint16_t rt[]={none,1,none,2,none},pt[]={0,none,none,2,none};
    for(unsigned i=0;i<5;++i)if(le16(root+2*i)!=rt[i]||le16(pic+2*i)!=pt[i])return Result::Invalid;
    if(root[10]!=0||pic[10]!=1||le32(root+68)||root[11]>8||pic[11]>8)return Result::Unsupported;
    for(auto pane:{root,pic}){for(unsigned i=13;i<=15;++i)if(pane[i]>1)return Result::Invalid;for(unsigned i=28;i<60;i+=4)if(!finite(pane+i))return Result::Invalid;for(unsigned i=60;i<68;i+=4)if(!nonnegative(pane+i))return Result::Invalid;}
    q.picture=le32(pic+68);if(q.picture>n||24>n-q.picture)return Result::Invalid;auto pp=p+q.picture;
    if(le16(pp+16)!=0||pp[18]!=1||pp[19])return Result::Unsupported;
    q.coords=le32(pp+20);
    if(!r.span(q.coords,32))return Result::Invalid;
    for(unsigned i=0;i<32;i+=4)if(!finite(p+q.coords+i))return Result::Invalid;
    if(!r.span(q.picture,24)||!r.span(q.panes,144,16))return Result::Invalid;
    if(le16(m+4)!=none||m[6]||m[7]||le16(m+62))return Result::Unsupported;
    if(!r.list(m+64,q.maps,1,6)||!r.list(m+72,q.srt,1,20)||!r.list(m+80,q.generator,1,3))return Result::Invalid;
    Span indirect;if(!r.list(m+88,indirect,0,20)||!r.list(m+96,q.coordmap,1,1))return Result::Unsupported;
    const auto map=p+q.maps.at,gen=p+q.generator.at;
    if(le16(map)||map[2]>2||map[3]>2||map[4]>5||map[5]>1||p[q.coordmap.at]||gen[0]!=1||gen[1]!=4||gen[2]!=60)return Result::Unsupported;
    for(unsigned i=0;i<20;i+=4)if(!finite(p+q.srt.at+i))return Result::Invalid;
    // Actual pinned cooker shader pair for this first material subset.
    // Reject unfamiliar hash, row/slot/input contract rather than invent one.
    constexpr uint64_t vertices[]{0x6a6515b720571d3dull,0x1d68dfd5b18dffb7ull};
    constexpr uint64_t pixels[]{0x7230324e0d89e0a6ull,0xf6590e19fef03d5dull};
    constexpr uint32_t rows[]{196608,196609,0,1};
    for(unsigned i=0;i<4;++i){const auto f=m+104+48*i;auto& v=q.forms[i];
        if(le64(f)!=vertices[i%2]||le64(f+8)!=pixels[i%2])return Result::Unsupported;
        if(!r.list(f+16,v.rows,4,4)||!r.list(f+24,v.textures,1,1)||!r.list(f+32,v.inputs,1+i%2,1)||le32(f+40)!=2||!zero(f+44,4))return Result::Invalid;
        if(p[v.textures.at]!=0||p[v.inputs.at+i%2]!=16||(i%2&&p[v.inputs.at]!=1))return Result::Unsupported;
        for(unsigned j=0;j<4;++j)if(le32(p+v.rows.at+4*j)!=rows[j])return Result::Unsupported;
    }
    if(!r.span(q.material,296,16)||!r.span(q.textures,4)||!r.span(le32(p+48),0)||!r.span(le32(p+56),0)||!r.span(q.pane_table,16)||!r.span(q.material_table,16)||!r.span(q.group_table,16)||!r.span(q.pool,q.pool_bytes)||!r.align(4)||r.at!=n)return Result::Invalid;
    const uint8_t *rn,*pn,*mn,*tn;size_t rl,pl,ml,tl;const auto pool=p+q.pool;
    if(!name(pool,q.pool_bytes,le32(root+16),16,rn,rl)||!name(pool,q.pool_bytes,le32(pic+16),16,pn,pl)||!name(pool,q.pool_bytes,le32(m),20,mn,ml)||!name(pool,q.pool_bytes,le32(p+q.textures),64,tn,tl))return Result::Invalid;
    if(rn!=pool||pn!=rn+rl+1||mn!=pn+pl+1||tn!=mn+ml+1||tn+tl+1!=pool+q.pool_bytes||!std::strcmp(reinterpret_cast<const char*>(rn),reinterpret_cast<const char*>(pn))||!table(p,q.pane_table,rn,pn)||!table(p,q.material_table,mn)||!table(p,q.group_table,nullptr))return Result::Invalid;
    out=q;return Result::Ok;
}
inline void put(uint8_t* d,uint64_t value,unsigned n,Order order){const uint16_t x=1;bool be=order==Order::BigEndian||*reinterpret_cast<const uint8_t*>(&x)==0;for(unsigned i=0;i<n;++i)d[be?n-1-i:i]=uint8_t(value>>(i*8));}
inline Result normalize(const void* src,size_t n,void* dest,size_t capacity,Order order=Order::Native){
    Plan q;auto res=inspect(src,n,q);if(res!=Result::Ok)return res;if(!dest||capacity<n)return Result::Invalid;
    auto s=static_cast<const uint8_t*>(src);auto d=static_cast<uint8_t*>(dest);auto a=reinterpret_cast<uintptr_t>(s),b=reinterpret_cast<uintptr_t>(d);if(a<=b?b-a<n:a-b<n)return Result::Invalid;
    std::memcpy(d,s,n);auto p16=[&](size_t o){put(d+o,le16(s+o),2,order);};auto p32=[&](size_t o){put(d+o,le32(s+o),4,order);};auto p64=[&](size_t o){put(d+o,le64(s+o),8,order);};
    for(unsigned i=0;i<92;i+=4)p32(i);
    for(unsigned i=0;i<32;i+=4)p32(q.coords+i);
    p16(q.picture+16);p32(q.picture+20);
    for(unsigned i=0;i<2;++i){auto at=q.panes+72*i;for(unsigned j=0;j<10;j+=2)p16(at+j);p32(at+16);for(unsigned j=28;j<72;j+=4)p32(at+j);}
    p16(q.maps.at);for(unsigned i=0;i<20;i+=4)p32(q.srt.at+i);
    auto m=q.material;p32(m);p16(m+4);for(unsigned i=8;i<32;i+=2)p16(m+i);p16(m+62);for(unsigned i=64;i<104;i+=4)p32(m+i);
    for(unsigned i=0;i<4;++i){auto f=m+104+48*i;p64(f);p64(f+8);for(unsigned j=16;j<=40;j+=4)p32(f+j);const auto& rows=q.forms[i].rows;for(unsigned j=0;j<rows.count;++j)p32(rows.at+j*4);}
    p32(q.textures);for(unsigned i=0;i<4;++i){p32(q.pane_table+4*i);p32(q.material_table+4*i);p32(q.group_table+4*i);}return Result::Ok;
}
}
