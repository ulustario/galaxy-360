/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include "cooked_data.hpp"
#include <array>
namespace galaxy::x360::cooked::fixture {
template<std::size_t N> using Bytes=std::array<U8,N>;
// Scrittore indipendente della fixture: non usa funzioni del convertitore.
template<std::size_t N>
void put(Bytes<N>& bytes,std::size_t at,unsigned length,U32 value,Order order){
    for(unsigned i=0;i<length;++i){
        bytes[at+(order==Order::Big?length-i-1:i)]=U8(value%256);
        value/=256;
    }
}
inline U32 hash(const char* name){U32 n=0;while(*name)n=n*31+U8(*name++);return n;}
constexpr std::size_t table_size=192,message_size=160;
inline Bytes<table_size> table(Order order){
    Bytes<table_size> b{};
    std::memcpy(b.data(),"NTBL",4);
    const U32 header[]={2,6,104,152,12,0,0};
    for(unsigned i=0;i<7;++i)put(b,4+i*4,4,header[i],order);
    const char* names[]={"MessageId","Index","Signed8","Signed16","Field","Float"};
    const U8 kinds[]={3,0,0,0,1,2},widths[]={32,32,8,16,32,32};
    const U32 masks[]={0xffffffff,0xffffffff,0xff,0xffff,0x3f,0xffffffff};
    for(unsigned c=0;c<6;++c){
        const auto at=32+c*12;
        put(b,at,4,hash(names[c]),order);put(b,at+4,4,masks[c],order);
        b[at+8]=kinds[c];b[at+9]=widths[c];
    }
    const U32 cells[]={1,0,0xf2,0xff81,0x2a,0x3fc00000,7,1,0x80,0x7fff,0,0xbf800000};
    for(unsigned i=0;i<12;++i)put(b,104+i*4,4,cells[i],order);
    const U8 text[]={0,'A','l','p','h','a',0,'B','e','t','a',0};
    std::memcpy(b.data()+152,text,sizeof(text));
    return b;
}
inline Bytes<message_size> messages(Order order){
    Bytes<message_size> b{};
    std::memcpy(b.data(),"NMSG",4);
    const U32 header[]={2,48,13,72,3,100,3,148,0,0,0};
    for(unsigned i=0;i<11;++i)put(b,4+i*4,4,header[i],order);
    const U8 attrs0[]={0xfe,2,3,4,0x80,0xff},attrs1[]={1,5,6,7,8,9};
    put(b,48,4,0,order);put(b,52,2,0x0123,order);
    std::memcpy(b.data()+54,attrs0,6);
    put(b,60,4,8,order);put(b,64,2,0xfedc,order);
    std::memcpy(b.data()+66,attrs1,6);
    // Testo inventato, tag con parametro zero interno, carattere non
    // ASCII e coppia surrogate. Tredici unita' + due byte di allineamento.
    const U16 units[]={0x50,0x001a,0x020a,0x3456,0,0x1234,0x03a9,0,0x42,0xd83d,0xde80,0,0};
    for(unsigned i=0;i<13;++i)put(b,72+i*2,2,units[i],order);
    const U8 kinds[]={1,2,3},groups[]={12,1,5};
    const U32 nodes[][3]={{0,1,0x5678},{0,0x100,0},{2,0x12345678,0}};
    for(unsigned i=0;i<3;++i){
        const auto at=100+i*16;b[at]=kinds[i];b[at+1]=groups[i];
        for(unsigned j=0;j<3;++j)put(b,at+4+j*4,4,nodes[i][j],order);
    }
    const U32 branches[]={0,2,0xffffffff};
    for(unsigned i=0;i<3;++i)put(b,148+i*4,4,branches[i],order);
    return b;
}
} // namespace galaxy::x360::cooked::fixture
