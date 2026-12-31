#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>

// Profilo diagnostico NPTC vuoto: formato esatto writer originale
// cook/particles.rs, nessun emettitore, texture, o dato proprietario.
namespace galaxy::x360::particle_empty {
using U8=std::uint8_t;
using U32=std::uint32_t;
enum class Order { Little,Big };
constexpr Order native_order =
#if defined(__BYTE_ORDER__) && __BYTE_ORDER__==__ORDER_BIG_ENDIAN__
Order::Big;
#else
Order::Little;
#endif
constexpr U32 words[]={0x4354504eU,1,0,0,32,32,0,0};
inline U32 word(const U8* x,Order order){
    U32 w=0;
    for(unsigned i=0;i<4;++i)w|=U32(x[i])<<(8*(order==Order::Little?i:3-i));
    return w;
}
inline void put(U8* x,U32 w,Order order){
    for(unsigned i=0;i<4;++i)x[i]=U8(w>>(8*(order==Order::Little?i:3-i)));
}
inline bool valid(const void* bytes,std::size_t n,Order order){
    if(!bytes||n!=32)return false;
    const auto* p=static_cast<const U8*>(bytes);
    for(unsigned i=0;i<8;++i)if(word(p+4*i,order)!=words[i])return false;
    return true;
}
inline bool convert(const void* input,std::size_t n,void* output,std::size_t cap,Order source,Order target){
    if(!output||cap<n||!valid(input,n,source))return false;
    const auto in=reinterpret_cast<std::uintptr_t>(input),out=reinterpret_cast<std::uintptr_t>(output);
    // Nessuna sovrapposizione, e validazione completa prima della prima scrittura.
    if(in<=out?out-in<n:in-out<n)return false;
    auto* p=static_cast<U8*>(output);
    for(unsigned i=0;i<8;++i)put(p+4*i,words[i],target);
    return true;
}
}
