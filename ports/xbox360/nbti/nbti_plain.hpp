/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include "Game/Ui/TplPlain360.hpp" // primitive LE, ordine nativo e limiti comuni
namespace galaxy360::nbti {
using tpl::Result;using tpl::Order;
constexpr size_t metadata=64,record=64;
// NBTI standalone canonico: un livello, senza palette/mipmap, filtri
// nearest/linear, coordinate validate. Il file originale resta immutato.
inline Result inspect(const void* ptr,size_t n){
    if(!ptr||n<metadata+record||n>tpl::max_bytes)return Result::Invalid;
    const auto* p=static_cast<const uint8_t*>(ptr);
    if(tpl::le32(p)!=0x4954424eu||tpl::le32(p+4)!=1||tpl::le32(p+20)!=metadata)return Result::Invalid;
    const uint32_t w=tpl::le32(p+8),h=tpl::le32(p+12);
    if(!w||!h||w>4096||h>4096||p[37]>2||p[38]>2||p[39]>2||!tpl::zero(p+44,20))return Result::Invalid;
    if(tpl::le32(p+16)!=1||tpl::le32(p+24)||tpl::le32(p+28)||tpl::le32(p+32)||p[36]>6||p[40]||p[41]!=1||p[42]>1||p[43]>1)return Result::Unsupported;
    const auto* t=p+metadata;
    if(std::memcmp(t,"NbTextur",8)||tpl::le32(t+8)!=3||tpl::le32(t+16)!=w||tpl::le32(t+20)!=h)return Result::Invalid;
    if(tpl::le32(t+24)!=1||t[28]>2||t[29]!=p[36]||t[30]||t[31]||!tpl::zero(t+48,16))return Result::Unsupported;
    // Per ogni layout non compresso, i byte discendono dal formato del record
    // (non dall'header metadata), senza overflow e senza trailing non validati.
    const uint64_t bpp=t[28]==0?4:t[28],bytes=record+uint64_t(w)*h*bpp;
    if(bytes!=tpl::le32(t+12)||bytes!=n-metadata)return Result::Invalid;
    return Result::Ok;
}
inline Result normalize(const void* src,size_t n,void* dest,size_t capacity,Order order=Order::Native){
    const auto status=inspect(src,n);if(status!=Result::Ok)return status;
    if(!dest||capacity<n)return Result::Invalid;
    const auto s=static_cast<const uint8_t*>(src);auto d=static_cast<uint8_t*>(dest);
    const auto a=reinterpret_cast<uintptr_t>(s),b=reinterpret_cast<uintptr_t>(d);if(a<=b?b-a<n:a-b<n)return Result::Invalid;
    std::memcpy(d,s,n);for(unsigned at=0;at<36;at+=4)tpl::put(d+at,tpl::le32(s+at),4,order);
    for(unsigned at=8;at<=24;at+=4)tpl::put(d+metadata+at,tpl::le32(s+metadata+at),4,order);
    for(unsigned at=32;at<=40;at+=8)tpl::put(d+metadata+at,tpl::le64(s+metadata+at),8,order);
    return Result::Ok;
}
}
