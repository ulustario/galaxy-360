/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include "Game/Ui/NlytPicture360.hpp"
// Profilo sintetico SysInfoWindow: forma mista esatta, niente fallback o file originali.
namespace galaxy360::sysinfo {
using picture::Result;using picture::Order;using picture::le16;using picture::le32;using picture::le64;using picture::finite;using picture::nonnegative;using picture::zero;
constexpr size_t bytes=2468;
constexpr uint32_t header[]={0x54594c4e,3,3,1134559232,1127481344,13,432,2,1536,1,2128,1,2132,0,2136,2296,170,32,2136,4,2264,4,2280};
constexpr uint16_t links[13][5]={{65535,1,65535,13,65535},{0,65535,2,2,65535},{0,3,5,5,65535},{2,65535,4,4,65535},{2,65535,65535,5,65535},{0,6,65535,13,65535},{5,7,9,9,65535},{6,65535,8,8,65535},{6,65535,65535,9,65535},{5,10,12,12,65535},{9,65535,11,11,65535},{9,65535,65535,12,65535},{5,65535,65535,13,65535}};
constexpr uint8_t kinds[]={0,1,0,3,3,0,0,4,2,0,4,2,0};
constexpr uint32_t names[]={0,5,8,22,30,38,49,54,62,71,77,86,96};
constexpr uint32_t payloads[]={0,124,0,208,296,0,0,0,332,0,0,384,0};
constexpr uint32_t coords[]={92,148,236},pics[]={124,180,268},frames[]={204,292},windows[]={208,296},texts[]={332,384},strings[]={324,376};
constexpr char pool[]="Root\0BG\0WinInfoWindow\0ShaInfo\0WinInfo\0InfoWindow\0Left\0BoxLeft\0LeftText\0Right\0BoxRight\0RightText\0AButtonPosition\0TextMaterial\0WindowMaterial\0Color.tpl\0MessageFont26.brfnt";
static_assert(sizeof(pool)==170);
inline Result inspect(const void* ptr,size_t n){
 if(!ptr||n!=bytes)return Result::Invalid;
 auto* p=static_cast<const uint8_t*>(ptr);
 for(unsigned i=0;i<23;++i)if(le32(p+4*i)!=header[i])return Result::Unsupported;
 if(std::memcmp(p+2296,pool,sizeof pool)||!zero(p+2466,2)||le32(p+2128)!=140||le32(p+2132)!=150)return Result::Invalid;
 constexpr uint32_t slots[]={12,3,5,0,0,1,2,9,10,0,0,0,0,0,0,0,7,11,0,0,0,0,0,0,0,0,0,13,0,4,6,8};
 for(unsigned i=0;i<32;++i)if(le32(p+2136+4*i)!=slots[i])return Result::Invalid;
 constexpr uint32_t ms[]={2,0,0,1};for(unsigned i=0;i<4;++i)if(le32(p+2264+4*i)!=ms[i]||le32(p+2280+4*i))return Result::Invalid;
 for(unsigned i=0;i<13;++i){auto* q=p+432+72*i;
  for(unsigned j=0;j<5;++j)if(le16(q+2*j)!=links[i][j])return Result::Invalid;
  if(q[10]!=kinds[i]||q[11]>8||q[13]>1||q[14]>1||q[15]>1||le32(q+16)!=names[i]||le32(q+68)!=payloads[i])return Result::Unsupported;
  for(unsigned j=28;j<60;j+=4)if(!finite(q+j))return Result::Invalid;
  for(unsigned j=60;j<68;j+=4)if(!nonnegative(q+j))return Result::Invalid;
 }
 for(unsigned i=0;i<3;++i){auto* q=p+pics[i];if(le16(q+16)!=1||q[18]!=1||q[19]||le32(q+20)!=coords[i])return Result::Unsupported;
  for(unsigned j=0;j<32;j+=4)if(!finite(p+coords[i]+j))return Result::Invalid;}
 for(unsigned i=0;i<2;++i){auto* q=p+windows[i];for(unsigned j=0;j<16;j+=4)if(!finite(q+j))return Result::Invalid;
  if(q[16]!=1||!zero(q+17,3)||le32(q+20)!=pics[i+1]||le32(q+24)!=frames[i]||le16(p+frames[i])!=1||p[frames[i]+2]||p[frames[i]+3])return Result::Unsupported;
  q=p+texts[i];const auto cap=le16(q);
  if(cap<6||cap>1024||(cap&1)||le16(q+2)!=6||le16(q+4)||le16(q+6)||q[8]>8||q[9]>2||le16(q+10)||le32(q+12)!=strings[i]||le16(q+40)!=3||le16(q+42))return Result::Unsupported;
  for(unsigned j=0;j<2;++j){auto c=le16(p+strings[i]+j*2);if(c<32||c>126)return Result::Unsupported;}
  if(le16(p+strings[i]+4)||!zero(p+strings[i]+6,2))return Result::Invalid;
  for(unsigned j=24;j<32;j+=4)if(!nonnegative(q+j)||!(le32(q+j)&0x7fffffffu))return Result::Invalid;
  if(!finite(q+32)||!finite(q+36))return Result::Invalid;
 }
 if(!zero(p+428,4))return Result::Invalid;
 constexpr uint32_t mapped[]={1,1400,1,1408,1,1428,0,0,1,1432};
 constexpr uint32_t rows0[]={1368,1376,1384,1392},inputs0[]={1372,1380,1388,1396};
 constexpr uint32_t rows1[]={1436,1460,1484,1508},tex1[]={1452,1476,1500,1524},inputs1[]={1456,1480,1504,1528};
 constexpr uint64_t vs[]={0x6a6515b720571d3dull,0x1d68dfd5b18dffb7ull},ps[]={0x7230324e0d89e0a6ull,0xf6590e19fef03d5dull};constexpr uint32_t row_values[]={196608,196609,0,1};
 for(unsigned i=0;i<2;++i){auto* m=p+1536+i*296;if(le32(m)!=(i?125u:112u)||le16(m+4)!=65535||m[6]||m[7]||le16(m+62))return Result::Unsupported;
  for(unsigned j=0;j<10;++j)if(le32(m+64+4*j)!=(i?mapped[j]:0u))return Result::Invalid;
  for(unsigned j=0;j<4;++j){auto* f=m+104+48*j;const uint32_t r=i?rows1[j]:rows0[j],inp=i?inputs1[j]:inputs0[j];
   if(le64(f)!=(i?vs[j%2]:0x1a9a3be45567e857ull)||le64(f+8)!=(i?ps[j%2]:0x10863a8a351c652dull))return Result::Unsupported;
   const uint32_t fields[]={i?4u:1u,r,i?1u:0u,i?tex1[j]:0u,i?1u+j%2:1u,inp,i?2u:0u,0};
   for(unsigned k=0;k<8;++k)if(le32(f+16+4*k)!=fields[k])return Result::Invalid;
   if(i){if(p[tex1[j]]||p[inp+j%2]!=16||(j%2&&p[inp]!=1))return Result::Unsupported;for(unsigned k=0;k<4;++k)if(le32(p+r+4*k)!=row_values[k])return Result::Unsupported;}
   else if(le32(p+r)!=1||p[inp]!=1)return Result::Unsupported;
  }
 }
 auto* map=p+1400,*gen=p+1428;if(le16(map)||map[2]>2||map[3]>2||map[4]>5||map[5]>1||gen[0]!=1||gen[1]!=4||gen[2]!=60||p[1432])return Result::Unsupported;
 for(unsigned j=0;j<20;j+=4)if(!finite(p+1408+j))return Result::Invalid;
 return Result::Ok;
}
inline Result normalize(const void* src,size_t n,void* dest,size_t capacity,Order order=Order::Native){
 auto ret=inspect(src,n);if(ret!=Result::Ok)return ret;if(!dest||capacity<n)return Result::Invalid;
 auto s=static_cast<const uint8_t*>(src);auto d=static_cast<uint8_t*>(dest);auto a=reinterpret_cast<uintptr_t>(s),b=reinterpret_cast<uintptr_t>(d);if(a<=b?b-a<n:a-b<n)return Result::Invalid;
 std::memcpy(d,s,n);auto p16=[&](size_t o){picture::put(d+o,le16(s+o),2,order);};auto p32=[&](size_t o){picture::put(d+o,le32(s+o),4,order);};auto p64=[&](size_t o){picture::put(d+o,le64(s+o),8,order);};
 for(unsigned i=0;i<92;i+=4)p32(i);
 for(unsigned i=0;i<3;++i){for(unsigned j=0;j<32;j+=4)p32(coords[i]+j);p16(pics[i]+16);p32(pics[i]+20);}
 for(unsigned i=0;i<2;++i){p16(frames[i]);for(unsigned j=0;j<16;j+=4)p32(windows[i]+j);p32(windows[i]+20);p32(windows[i]+24);
  for(unsigned j=0;j<3;++j)p16(strings[i]+2*j);
  auto t=texts[i];for(unsigned j=0;j<8;j+=2)p16(t+j);p16(t+10);p32(t+12);for(unsigned j=24;j<40;j+=4)p32(t+j);p16(t+40);p16(t+42);}
 for(unsigned i=0;i<13;++i){auto o=432+72*i;for(unsigned j=0;j<10;j+=2)p16(o+j);p32(o+16);for(unsigned j=28;j<72;j+=4)p32(o+j);}
 p16(1400);for(unsigned j=0;j<20;j+=4)p32(1408+j);
 for(unsigned i=0;i<2;++i){auto m=1536+i*296;p32(m);p16(m+4);for(unsigned j=8;j<32;j+=2)p16(m+j);p16(m+62);for(unsigned j=64;j<104;j+=4)p32(m+j);
  for(unsigned j=0;j<4;++j){auto f=m+104+48*j;p64(f);p64(f+8);for(unsigned k=16;k<=40;k+=4)p32(f+k);const auto r=le32(s+f+20);for(unsigned k=0;k<(i?4u:1u);++k)p32(r+4*k);}}
 p32(2128);p32(2132);for(unsigned i=0;i<32;++i)p32(2136+4*i);for(unsigned i=0;i<4;++i){p32(2264+4*i);p32(2280+4*i);}return Result::Ok;
}
}
