#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>
namespace galaxy::nfnt {
inline uint16_t le16(const uint8_t* p) { return uint16_t(p[0]) | uint16_t(p[1]) << 8; }
inline uint32_t le32(const uint8_t* p) { return uint32_t(le16(p)) | uint32_t(le16(p+2)) << 16; }
inline uint64_t le64(const uint8_t* p) { return uint64_t(le32(p)) | uint64_t(le32(p+4)) << 32; }
struct Plan { uint32_t size,pages,blocks,glyphs,sheets,glyph_count,stride,sheet_count,block_count; };
inline bool inspect(const void* ptr,size_t n,Plan& out) {
    if (!ptr || n<64 || n>UINT32_MAX) return false;
    auto p=static_cast<const uint8_t*>(ptr);
    if (std::memcmp(p,"NFNT",4)||le32(p+4)!=1||le32(p+8)!=n||p[19]>3) return false;
    const uint32_t format=le16(p+28), count=le16(p+30),w=le16(p+32),h=le16(p+34),row=le16(p+36),line=le16(p+38);
    const uint32_t stride=le32(p+40),ng=le32(p+44),pages=le32(p+48),blocks=le32(p+52),glyphs=le32(p+56),sheets=le32(p+60);
    if(format>6||!count||!w||!h||!row||!line||!p[24]||!p[25]||!ng||ng>65535||uint64_t(count)*row*line!=ng||stride<64||stride%32||sheets%32) return false;
    if (pages<64||pages%2||blocks%2||glyphs%2||uint64_t(pages)+512>blocks||blocks>glyphs||uint64_t(glyphs)+uint64_t(ng)*10>sheets||uint64_t(sheets)+uint64_t(count)*stride!=n) return false;
    uint32_t np=0;
    for (unsigned i=0;i<256;++i) { const auto k=le16(p+pages+2*i); if(k!=65535){if(k>=256)return false;if(k+1u>np)np=k+1u;} }
    if(uint64_t(blocks)+uint64_t(np)*512>glyphs)return false;
    for(uint32_t i=0;i<np*256;++i){auto k=le16(p+blocks+2*i);if(k!=65535&&k>=ng)return false;}
    for(uint32_t i=0;i<ng;++i){const auto g=p+glyphs+10*i;if(le16(g)>=count||uint32_t(le16(g+2))+p[24]>w||uint32_t(le16(g+2))+g[7]>w||uint32_t(le16(g+4))+p[25]>h)return false;}
    const bool distance=format<=3;
    if(p[23]!=(distance?8:0))return false;
    for(uint32_t i=0;i<count;++i){const auto t=p+sheets+size_t(i)*stride;
        if(std::memcmp(t,"NbTextur",8)||le32(t+8)!=3||le32(t+24)!=1||t[28]>2)return false;
        const uint32_t tw=le32(t+16),th=le32(t+20),bpp=t[28]==0?4:t[28];
        if(tw!=w*(distance?2u:1u)||th!=h*(distance?2u:1u))return false;
        if(distance&&((format<=1&&t[28]!=1)||(format>=2&&t[28]!=2)||t[29]!=255))return false;
        const uint64_t bytes=64+uint64_t(tw)*th*bpp;
        if(bytes!=le32(t+12)||bytes>stride)return false;
    }
    out={uint32_t(n),pages,blocks,glyphs,sheets,ng,stride,count,np};return true;
}
inline bool native_be() { const uint16_t x=1;return *reinterpret_cast<const uint8_t*>(&x)==0; }
inline void put(uint8_t* p,uint64_t v,unsigned n,bool be){for(unsigned i=0;i<n;++i)p[be?n-1-i:i]=uint8_t(v>>(8*i));}
// External input remains canonical LE; destination is separately owned and cannot overlap source.
inline bool normalize(const void* src,size_t n,void* dst,size_t capacity,bool be=native_be()){
    Plan q{};if(!dst||capacity<n||!inspect(src,n,q))return false;
    auto s=static_cast<const uint8_t*>(src);auto d=static_cast<uint8_t*>(dst);
    const auto a=reinterpret_cast<uintptr_t>(s),b=reinterpret_cast<uintptr_t>(d);
    if(a<=b ? b-a<n : a-b<n)return false;
    std::memcpy(d,s,n);
    auto u16=[&](size_t o){put(d+o,le16(s+o),2,be);};auto u32=[&](size_t o){put(d+o,le32(s+o),4,be);};auto u64=[&](size_t o){put(d+o,le64(s+o),8,be);};
    u32(4);u32(8);u16(14);for(unsigned o=28;o<40;o+=2)u16(o);for(unsigned o=40;o<64;o+=4)u32(o);
    for(unsigned i=0;i<256;++i)u16(q.pages+2*i);for(unsigned i=0;i<q.block_count*256;++i)u16(q.blocks+2*i);
    for(unsigned i=0;i<q.glyph_count;++i)for(unsigned j=0;j<6;j+=2)u16(q.glyphs+i*10+j);
    for(unsigned i=0;i<q.sheet_count;++i){const size_t o=q.sheets+size_t(i)*q.stride;for(unsigned j=8;j<28;j+=4)u32(o+j);u64(o+32);u64(o+40);}
    return true;
}
}
