/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include "Game/Ui/NlytPicture360.hpp"
// Profili esplicitamente limitati: due pane, uno TextBox senza tag o
// un Window con un frame. Nessun fallback al reader senza lunghezza.
namespace galaxy360::textwindow {
using picture::Result;using picture::Order;
using picture::le16;using picture::le32;using picture::le64;
using picture::finite;using picture::nonnegative;using picture::zero;
enum class Kind {Text,Window};
struct Plan{Kind kind=Kind::Text;uint32_t payload,text,units,content,frame,coord,panes,material,names,pool,poolbytes,pane_table,material_table,group_table;};
inline Result inspect(const void* ptr,size_t n,Plan& out){
 out={};if(!ptr||(n!=712&&n!=868))return Result::Invalid;
 const auto* p=static_cast<const uint8_t*>(ptr);bool text=n==712;
 constexpr uint32_t th[]={0x54594c4e,3,3,1134559232,1127481344,2,144,1,320,0,616,1,616,0,620,668,43,4,620,4,636,4,652};
 constexpr uint32_t wh[]={0x54594c4e,3,3,1134559232,1127481344,2,192,1,480,1,776,0,780,0,780,828,37,4,780,4,796,4,812};
 const auto* h=text?th:wh;for(unsigned i=0;i<23;++i)if(le32(p+4*i)!=h[i])return Result::Unsupported;
 Plan q{text?Kind::Text:Kind::Window,text?100u:152u,92,3,124,148,92,h[6],h[8],text?h[12]:h[10],h[15],h[16],h[18],h[20],h[22]};
 const auto* root=p+q.panes;const auto* ch=root+72;const auto* m=p+q.material;
 constexpr uint16_t rt[]={65535,1,65535,2,65535},ct[]={0,65535,65535,2,65535};
 for(unsigned i=0;i<5;++i)if(le16(root+2*i)!=rt[i]||le16(ch+2*i)!=ct[i])return Result::Invalid;
 if(root[10]||ch[10]!=(text?2:3)||le32(root+68)||le32(ch+68)!=q.payload||root[11]>8||ch[11]>8||le32(root+16)||le32(ch+16)!=5)return Result::Unsupported;
 for(auto pane:{root,ch}){for(unsigned i=13;i<=15;++i)if(pane[i]>1)return Result::Invalid;
  for(unsigned i=28;i<60;i+=4)if(!finite(pane+i))return Result::Invalid;
  for(unsigned i=60;i<68;i+=4)if(!nonnegative(pane+i))return Result::Invalid;}
 if(text){
  const auto* t=p+q.payload;uint32_t cap=le16(t);
  if(cap<6||cap>1024||(cap&1)||le16(t+2)!=6||le16(t+4)||le16(t+6)||t[8]>8||t[9]>2||le16(t+10)||le32(t+12)!=92||le16(t+40)!=3||le16(t+42))return Result::Unsupported;
  for(unsigned i=0;i<2;++i){auto u=le16(p+92+2*i);if(u<32||u>126)return Result::Unsupported;}
  if(le16(p+96)||!zero(p+98,2))return Result::Invalid;
  for(unsigned i=24;i<32;i+=4)if(!nonnegative(t+i)||!(le32(t+i)&0x7fffffffu))return Result::Invalid;
  if(!finite(t+32)||!finite(t+36))return Result::Invalid;
 }else{
  auto w=p+q.payload,pp=p+q.content,f=p+q.frame;
  if(w[16]!=1||!zero(w+17,3)||le32(w+20)!=q.content||le32(w+24)!=q.frame||le16(pp+16)||pp[18]!=1||pp[19]||le32(pp+20)!=q.coord||le16(f)||f[2]||f[3]||!zero(p+180,12))return Result::Unsupported;
  for(unsigned i=0;i<16;i+=4)if(!finite(w+i))return Result::Invalid;
  for(unsigned i=0;i<32;i+=4)if(!finite(p+q.coord+i))return Result::Invalid;
 }
 if(le32(m)!=(text?10u:12u)||le16(m+4)!=65535||m[6]||m[7]||le16(m+62))return Result::Unsupported;
 constexpr uint32_t tl[]={0,0,0,0,0,0,0,0,0,0},wl[]={1,336,1,344,1,364,0,0,1,368};
 for(unsigned i=0;i<10;++i)if(le32(m+64+4*i)!=(text?tl[i]:wl[i]))return Result::Invalid;
 if(!text){const auto* map=p+336,*gen=p+364;if(le16(map)||map[2]>2||map[3]>2||map[4]>5||map[5]>1||p[368]||gen[0]!=1||gen[1]!=4||gen[2]!=60)return Result::Unsupported;
  for(unsigned i=0;i<20;i+=4)if(!finite(p+344+i))return Result::Invalid;}
 constexpr uint32_t tr[]={288,296,304,312},ti[]={292,300,308,316},wr[]={372,396,420,444},wt[]={388,412,436,460},wi[]={392,416,440,464};
 constexpr uint64_t vs[]={0x6a6515b720571d3dull,0x1d68dfd5b18dffb7ull},ps[]={0x7230324e0d89e0a6ull,0xf6590e19fef03d5dull};constexpr uint32_t rows[]={196608,196609,0,1};
 for(unsigned i=0;i<4;++i){auto f=m+104+48*i;auto r=text?tr[i]:wr[i],inp=text?ti[i]:wi[i];
  if(le64(f)!=(text?0x1a9a3be45567e857ull:vs[i%2])||le64(f+8)!=(text?0x10863a8a351c652dull:ps[i%2]))return Result::Unsupported;
  uint32_t fields[]={text?1u:4u,r,text?0u:1u,text?0u:wt[i],text?1u:1u+i%2,inp,text?0u:2u,0};
  for(unsigned j=0;j<8;++j)if(le32(f+16+4*j)!=fields[j])return Result::Invalid;
  if(text){if(le32(p+r)!=1||p[inp]!=1)return Result::Unsupported;}else{
   if(p[wt[i]]||p[inp+i%2]!=16||(i%2&&p[inp]!=1))return Result::Unsupported;
   for(unsigned j=0;j<4;++j)if(le32(p+r+4*j)!=rows[j])return Result::Unsupported;}}
 constexpr char tpool[]="Root\0Text\0TextMaterial\0MessageFont26.brfnt",wpool[]="Root\0Window\0WindowMaterial\0Color.tpl";
 const auto* pool=p+q.pool;if(std::memcmp(pool,text?tpool:wpool,q.poolbytes)||le32(p+q.names)!=(text?23u:27u))return Result::Invalid;
 if(!picture::table(p,q.pane_table,pool,pool+5)||!picture::table(p,q.material_table,pool+(text?10:12))||!picture::table(p,q.group_table,nullptr))return Result::Invalid;
 out=q;return Result::Ok;
}
inline Result normalize(const void* src,size_t n,void* dest,size_t capacity,Order order=Order::Native){
 Plan q;auto ret=inspect(src,n,q);if(ret!=Result::Ok)return ret;if(!dest||capacity<n)return Result::Invalid;
 auto s=static_cast<const uint8_t*>(src);auto d=static_cast<uint8_t*>(dest);auto a=reinterpret_cast<uintptr_t>(s),b=reinterpret_cast<uintptr_t>(d);if(a<=b?b-a<n:a-b<n)return Result::Invalid;
 std::memcpy(d,s,n);auto p16=[&](size_t o){picture::put(d+o,le16(s+o),2,order);};auto p32=[&](size_t o){picture::put(d+o,le32(s+o),4,order);};auto p64=[&](size_t o){picture::put(d+o,le64(s+o),8,order);};bool text=q.kind==Kind::Text;
 for(unsigned i=0;i<92;i+=4)p32(i);
 if(text){for(unsigned i=0;i<3;++i)p16(92+i*2);for(unsigned i=0;i<8;i+=2)p16(q.payload+i);p16(q.payload+10);p32(q.payload+12);for(unsigned i=24;i<40;i+=4)p32(q.payload+i);p16(q.payload+40);p16(q.payload+42);}
 else{for(unsigned i=0;i<32;i+=4)p32(q.coord+i);p16(q.content+16);p32(q.content+20);p16(q.frame);for(unsigned i=0;i<16;i+=4)p32(q.payload+i);
 p32(q.payload+20);p32(q.payload+24);}
 for(unsigned i=0;i<2;++i){auto at=q.panes+72*i;for(unsigned j=0;j<10;j+=2)p16(at+j);p32(at+16);for(unsigned j=28;j<72;j+=4)p32(at+j);}
 if(!text){p16(336);for(unsigned j=0;j<20;j+=4)p32(344+j);}
 auto m=q.material;p32(m);p16(m+4);for(unsigned i=8;i<32;i+=2)p16(m+i);p16(m+62);for(unsigned i=64;i<104;i+=4)p32(m+i);
 for(unsigned i=0;i<4;++i){auto f=m+104+48*i;p64(f);p64(f+8);for(unsigned j=16;j<=40;j+=4)p32(f+j);const auto r=le32(s+f+20);for(unsigned j=0;j<(text?1u:4u);++j)p32(r+j*4);}
 p32(q.names);for(unsigned i=0;i<4;++i){p32(q.pane_table+4*i);p32(q.material_table+4*i);p32(q.group_table+4*i);}return Result::Ok;
}
}
