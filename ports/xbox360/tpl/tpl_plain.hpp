/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>
namespace galaxy360::tpl {
// Solo il primo sottoinsieme del cooker: TPL canonico, record single-level
// senza palette (applicata al cook), texel RGBA8/L8/LA8. Non è un loader generale.
constexpr uint32_t version=2142000, image_header=36, record_header=64;
constexpr size_t max_bytes=16*1024*1024;
enum class Result { Ok, Invalid, Unsupported };
enum class Order { Native, BigEndian };
inline uint16_t le16(const uint8_t* p){return uint16_t(p[0])|uint16_t(p[1])<<8;}
inline uint32_t le32(const uint8_t* p){return uint32_t(le16(p))|uint32_t(le16(p+2))<<16;}
inline uint64_t le64(const uint8_t* p){return uint64_t(le32(p))|uint64_t(le32(p+4))<<32;}
inline void put(uint8_t* p,uint64_t v,unsigned n,Order order){
    const uint16_t one=1;
    const bool be=order==Order::BigEndian||*reinterpret_cast<const uint8_t*>(&one)==0;
    for(unsigned i=0;i<n;++i)p[be?n-1-i:i]=uint8_t(v>>(i*8));
}
inline size_t pad32(size_t n){return (n+31)&~size_t(31);}
inline bool zero(const uint8_t* p,size_t n){for(size_t i=0;i<n;++i)if(p[i])return false;return true;}
struct Plan {uint32_t count=0,first_header=0;};
inline Result inspect(const void* ptr,size_t n,Plan& out){
    out={};
    if(!ptr||n<12||n>max_bytes)return Result::Invalid;
    const auto p=static_cast<const uint8_t*>(ptr);
    if(le32(p)!=version||le32(p+8)!=12)return Result::Invalid;
    const auto count=le32(p+4);if(!count||count>1024)return Result::Invalid;
    const size_t h=12+size_t(count)*8,end=h+size_t(count)*image_header;
    size_t cursor=pad32(end);if(cursor>n||!zero(p+end,cursor-end))return Result::Invalid;
    for(uint32_t i=0;i<count;++i){
        const auto d=p+12+8*i;
        const size_t at=h+size_t(i)*image_header;
        if(le32(d)!=at)return Result::Invalid;
        if(le32(d+4))return Result::Unsupported;
        const auto a=p+at;
        const uint32_t w=le16(a+2),height=le16(a),format=le32(a+4);
        if(!w||!height||w>4096||height>4096||le32(a+8)!=cursor||cursor>n||n-cursor<record_header)return Result::Invalid;
        if(format!=0&&format!=1&&format!=2&&format!=3&&format!=4&&format!=5&&format!=6)return Result::Unsupported;
        if(le32(a+12)>2||le32(a+16)>2||le32(a+20)>5||le32(a+24)>1||(le32(a+28)&0x7f800000u)==0x7f800000u)return Result::Invalid;
        const auto t=p+cursor;
        if(std::memcmp(t,"NbTextur",8)||le32(t+8)!=3||le32(t+16)!=w||le32(t+20)!=height)return Result::Invalid;
        if(le32(t+24)!=1||t[28]>2||t[30]!=0||a[34]!=0)return Result::Unsupported;
        if(t[29]!=format||t[31]||!zero(t+48,16))return Result::Unsupported;
        const uint64_t bpp=t[28]==0?4:t[28];
        const uint64_t bytes=record_header+uint64_t(w)*height*bpp;
        if(bytes!=le32(t+12)||bytes>n-cursor)return Result::Invalid;
        const size_t next=pad32(cursor+size_t(bytes));if(next>n||!zero(p+cursor+size_t(bytes),next-cursor-size_t(bytes)))return Result::Invalid;
        cursor=next;
    }
    if(cursor!=n)return Result::Invalid;
    out={count,uint32_t(h)};return Result::Ok;
}
inline Result normalize(const void* src,size_t n,void* dest,size_t capacity,Order order=Order::Native){
    Plan plan{};const auto status=inspect(src,n,plan);if(status!=Result::Ok)return status;
    if(!dest||capacity<n)return Result::Invalid;
    const auto s=static_cast<const uint8_t*>(src);auto d=static_cast<uint8_t*>(dest);
    const auto a=reinterpret_cast<uintptr_t>(s),b=reinterpret_cast<uintptr_t>(d);
    if(a<=b?b-a<n:a-b<n)return Result::Invalid;
    std::memcpy(d,s,n);auto p16=[&](size_t o){put(d+o,le16(s+o),2,order);};auto p32=[&](size_t o){put(d+o,le32(s+o),4,order);};auto p64=[&](size_t o){put(d+o,le64(s+o),8,order);};
    p32(0);p32(4);p32(8);
    for(uint32_t i=0;i<plan.count;++i){
        const size_t desc=12+8*i,h=plan.first_header+size_t(i)*image_header,record=le32(s+h+8);
        p32(desc);p32(desc+4);p16(h);p16(h+2);for(unsigned j=4;j<=28;j+=4)p32(h+j);
        for(unsigned j=8;j<=24;j+=4)p32(record+j);
        p64(record+32);p64(record+40);
    }
    return Result::Ok;
}
}
