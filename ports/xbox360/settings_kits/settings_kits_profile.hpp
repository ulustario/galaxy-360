/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include "Game/Ui/NlytPicture360.hpp"
#include "Game/Ui/SysInfoWindow360.hpp"
// Tre kit sintetici esatti per il costruttore Settings. Nessuna API NLYT generica.
namespace galaxy360::settingskits {
using picture::Result;using picture::Order;using picture::le16;using picture::le32;using picture::le64;using picture::finite;using picture::nonnegative;using picture::zero;using picture::Span;using picture::Form;
enum class Kind{Information,Mini,Back,SysInfo};
struct Pane {uint32_t off=0,kind=0,payload=0,pic=0,coord=0,frame=0,text=0;};
struct Material {uint32_t off=0;bool mapped=false;Span maps,srt,generator,coordmap;Form forms[4];};
struct Plan {Kind kind=Kind::Information;uint32_t count=0,mat_count=0,texture=0,font=0,panes=0,mats=0,pool=0,pool_bytes=0,pane_table=0,material_table=0,group_table=0,pane_slots=0;Pane pane[14];Material mat[2];};
constexpr const char* info_names[]={"Root","InfConfirmC","InfoWinC"},*mini_names[]={"Root","WinInfo"},*back_names[]={"Root","ShaLButton","ShaCButton","ShaRButton","PicLFrame","PicCFrame","PicRFrame","PicLButton","PicCButton","PicRButton","PicLShine","PicCShine","PicRShine","PicArrow"};
struct Shape{Kind kind;size_t bytes;uint32_t panes,materials,fonts,pane_slots;const char*const* names;};
constexpr Shape shapes[]={{Kind::Information,1372,3,2,1,8,info_names},{Kind::Mini,868,2,1,0,4,mini_names},{Kind::Back,2612,14,1,0,32,back_names}};
inline bool table(const uint8_t* p,uint32_t at,unsigned slots,const uint8_t*const* names,unsigned count){uint32_t want[32]{};if(!slots||slots>32||count>=slots)return false;
 for(unsigned i=0;i<count;++i){auto s=picture::hash(names[i])&(slots-1);while(want[s])s=(s+1)&(slots-1);want[s]=i+1;}for(unsigned i=0;i<slots;++i)if(le32(p+at+4*i)!=want[i])return false;return true;}
inline Result inspect(Kind kind,const void* ptr,size_t n,Plan& out){
 out={};if(kind==Kind::SysInfo){out.kind=kind;return sysinfo::inspect(ptr,n);}
 const Shape* sh=nullptr;for(const auto& s:shapes)if(s.kind==kind)sh=&s;if(!ptr||!sh||n!=sh->bytes)return Result::Invalid;
 auto p=static_cast<const uint8_t*>(ptr);picture::Reader r{p,n};Plan q;q.kind=kind;q.count=sh->panes;q.mat_count=sh->materials;q.pane_slots=sh->pane_slots;
 if(le32(p)!=0x54594c4e||le32(p+4)!=3||le32(p+8)!=3||le32(p+12)!=1134559232||le32(p+16)!=1127481344||le32(p+20)!=q.count||le32(p+28)!=q.mat_count||le32(p+36)!=1||le32(p+44)!=sh->fonts||le32(p+52)||le32(p+68)!=q.pane_slots||le32(p+76)!=4||le32(p+84)!=4)return Result::Unsupported;
 q.panes=le32(p+24);q.mats=le32(p+32);q.texture=le32(p+40);q.font=le32(p+48);q.pool=le32(p+60);q.pool_bytes=le32(p+64);q.pane_table=le32(p+72);q.material_table=le32(p+80);q.group_table=le32(p+88);
 if(q.panes>n||q.count*72>n-q.panes||q.mats>n||q.mat_count*296>n-q.mats)return Result::Invalid;
 auto pic=[&](Pane& a,uint32_t mat){if(a.pic>n||24>n-a.pic)return false;auto pp=p+a.pic;if(le16(pp+16)!=mat||pp[18]!=1||pp[19])return false;a.coord=le32(pp+20);if(!r.span(a.coord,32))return false;for(unsigned i=0;i<32;i+=4)if(!finite(p+a.coord+i))return false;return r.span(a.pic,24);};
 for(unsigned i=0;i<q.count;++i){auto& a=q.pane[i];a.off=q.panes+72*i;auto x=p+a.off;a.kind=x[10];a.payload=le32(x+68);
  const uint16_t want[]={uint16_t(i?0:65535),uint16_t(i?65535:1),uint16_t(i&&i+1<q.count?i+1:65535),uint16_t(i?i+1:q.count),65535};for(unsigned j=0;j<5;++j)if(le16(x+2*j)!=want[j])return Result::Invalid;
  if(a.kind!=(i?kind==Kind::Back?1u:kind==Kind::Information&&i==1?2u:3u:0u)||x[11]>8||x[13]>1||x[14]>1||x[15]>1)return Result::Unsupported;
  for(unsigned j=28;j<60;j+=4)if(!finite(x+j))return Result::Invalid;
  for(unsigned j=60;j<68;j+=4)if(!nonnegative(x+j))return Result::Invalid;
  if(!i){if(a.payload)return Result::Invalid;continue;}
  if(a.payload>n)return Result::Invalid;
  if(a.kind==1){a.pic=a.payload;if(!pic(a,0))return Result::Invalid;}
  else if(a.kind==2){if(44>n-a.payload)return Result::Invalid;auto t=p+a.payload;auto cap=le16(t);a.text=le32(t+12);
   if(cap<6||cap>1024||(cap&1)||le16(t+2)!=6||le16(t+4)||le16(t+6)||t[8]>8||t[9]>2||le16(t+10)||le16(t+40)!=3||le16(t+42)||!r.span(a.text,6))return Result::Unsupported;
   for(unsigned j=0;j<2;++j){auto c=le16(p+a.text+2*j);if(c<32||c>126)return Result::Unsupported;}if(le16(p+a.text+4))return Result::Invalid;
   for(unsigned j=24;j<32;j+=4)if(!nonnegative(t+j)||!(le32(t+j)&0x7fffffffu))return Result::Invalid;
   if(!finite(t+32)||!finite(t+36)||!r.span(a.payload,44))return Result::Invalid;
  }else{if(28>n-a.payload)return Result::Invalid;auto w=p+a.payload;for(unsigned j=0;j<16;j+=4)if(!finite(w+j))return Result::Invalid;
   if(w[16]!=1||!zero(w+17,3))return Result::Unsupported;
   a.pic=le32(w+20);a.frame=le32(w+24);const uint32_t mat=kind==Kind::Information?1u:0u;
   if(!pic(a,mat)||!r.span(a.frame,4)||le16(p+a.frame)!=mat||p[a.frame+2]||p[a.frame+3]||!r.span(a.payload,28))return Result::Invalid;
  }
 }
 if(!r.span(q.panes,q.count*72,16))return Result::Invalid;
 constexpr uint64_t vs[]={0x6a6515b720571d3dull,0x1d68dfd5b18dffb7ull},ps[]={0x7230324e0d89e0a6ull,0xf6590e19fef03d5dull};constexpr uint32_t rows[]={196608,196609,0,1};
 for(unsigned i=0;i<q.mat_count;++i){auto& m=q.mat[i];m.off=q.mats+296*i;auto x=p+m.off;m.mapped=kind!=Kind::Information||i;if(le16(x+4)!=65535||x[6]||x[7]||le16(x+62))return Result::Unsupported;
  const unsigned c=m.mapped?1u:0u;if(!r.list(x+64,m.maps,c,6)||!r.list(x+72,m.srt,c,20)||!r.list(x+80,m.generator,c,3))return Result::Invalid;Span indirect;if(!r.list(x+88,indirect,0,20)||!r.list(x+96,m.coordmap,c,1))return Result::Unsupported;
  if(m.mapped){auto map=p+m.maps.at,gen=p+m.generator.at;if(le16(map)||map[2]>2||map[3]>2||map[4]>5||map[5]>1||p[m.coordmap.at]||gen[0]!=1||gen[1]!=4||gen[2]!=60)return Result::Unsupported;for(unsigned j=0;j<20;j+=4)if(!finite(p+m.srt.at+j))return Result::Invalid;}
  for(unsigned j=0;j<4;++j){auto f=x+104+48*j;auto& v=m.forms[j];if(le64(f)!=(m.mapped?vs[j%2]:0x1a9a3be45567e857ull)||le64(f+8)!=(m.mapped?ps[j%2]:0x10863a8a351c652dull))return Result::Unsupported;
   if(!r.list(f+16,v.rows,m.mapped?4:1,4)||!r.list(f+24,v.textures,c,1)||!r.list(f+32,v.inputs,m.mapped?1+j%2:1,1)||le32(f+40)!=(m.mapped?2u:0u)||!zero(f+44,4))return Result::Invalid;
   if(m.mapped){if(p[v.textures.at]||p[v.inputs.at+j%2]!=16||(j%2&&p[v.inputs.at]!=1))return Result::Unsupported;for(unsigned k=0;k<4;++k)if(le32(p+v.rows.at+4*k)!=rows[k])return Result::Unsupported;}
   else if(le32(p+v.rows.at)!=1||p[v.inputs.at]!=1)return Result::Unsupported;
  }
 }
 if(!r.span(q.mats,q.mat_count*296,16)||!r.span(q.texture,4)||!r.span(q.font,sh->fonts*4)||!r.span(le32(p+56),0)||!r.span(q.pane_table,q.pane_slots*4)||!r.span(q.material_table,16)||!r.span(q.group_table,16)||!r.span(q.pool,q.pool_bytes)||!r.align(4)||r.at!=n)return Result::Invalid;
 auto pool=p+q.pool;const uint8_t* pn[14]{},*mn[2]{};size_t next=0,len=0;
 auto exact=[&](uint32_t off,const char* name,const uint8_t*& result){if(off!=next||!picture::name(pool,q.pool_bytes,off,64,result,len)||len!=std::strlen(name)||std::memcmp(result,name,len))return false;next+=len+1;return true;};
 for(unsigned i=0;i<q.count;++i)if(!exact(le32(p+q.pane[i].off+16),sh->names[i],pn[i]))return Result::Invalid;
 for(unsigned i=0;i<q.mat_count;++i)if(!exact(le32(p+q.mat[i].off),q.mat[i].mapped?"WindowMaterial":"TextMaterial",mn[i]))return Result::Invalid;
 const uint8_t* t=nullptr;if(!exact(le32(p+q.texture),"Color.tpl",t)||(sh->fonts&&!exact(le32(p+q.font),"MessageFont26.brfnt",t))||next!=q.pool_bytes||!table(p,q.pane_table,q.pane_slots,pn,q.count)||!table(p,q.material_table,4,mn,q.mat_count)||!table(p,q.group_table,4,nullptr,0))return Result::Invalid;
 out=q;return Result::Ok;
}
inline Result normalize(Kind kind,const void* src,size_t n,void* dest,size_t capacity,Order order=Order::Native){
 if(kind==Kind::SysInfo)return sysinfo::normalize(src,n,dest,capacity,order);
 Plan q;auto ret=inspect(kind,src,n,q);if(ret!=Result::Ok)return ret;if(!dest||capacity<n)return Result::Invalid;
 auto s=static_cast<const uint8_t*>(src);auto d=static_cast<uint8_t*>(dest);auto a=reinterpret_cast<uintptr_t>(s),b=reinterpret_cast<uintptr_t>(d);if(a<=b?b-a<n:a-b<n)return Result::Invalid;
 std::memcpy(d,s,n);auto p16=[&](size_t o){picture::put(d+o,le16(s+o),2,order);};auto p32=[&](size_t o){picture::put(d+o,le32(s+o),4,order);};auto p64=[&](size_t o){picture::put(d+o,le64(s+o),8,order);};
 for(unsigned i=0;i<92;i+=4)p32(i);
 for(unsigned i=0;i<q.count;++i){const auto& a=q.pane[i];if(a.pic){for(unsigned j=0;j<32;j+=4)p32(a.coord+j);p16(a.pic+16);p32(a.pic+20);}if(a.kind==3){p16(a.frame);for(unsigned j=0;j<16;j+=4)p32(a.payload+j);p32(a.payload+20);p32(a.payload+24);}if(a.kind==2){for(unsigned j=0;j<3;++j)p16(a.text+2*j);auto t=a.payload;for(unsigned j=0;j<8;j+=2)p16(t+j);p16(t+10);p32(t+12);for(unsigned j=24;j<40;j+=4)p32(t+j);p16(t+40);p16(t+42);}auto o=a.off;for(unsigned j=0;j<10;j+=2)p16(o+j);p32(o+16);for(unsigned j=28;j<72;j+=4)p32(o+j);}
 for(unsigned i=0;i<q.mat_count;++i){const auto& a=q.mat[i];auto m=a.off;p32(m);p16(m+4);for(unsigned j=8;j<32;j+=2)p16(m+j);p16(m+62);for(unsigned j=64;j<104;j+=4)p32(m+j);if(a.mapped){p16(a.maps.at);for(unsigned j=0;j<20;j+=4)p32(a.srt.at+j);}for(unsigned j=0;j<4;++j){auto f=m+104+48*j;p64(f);p64(f+8);for(unsigned k=16;k<=40;k+=4)p32(f+k);const auto r=a.forms[j].rows;for(unsigned k=0;k<r.count;++k)p32(r.at+4*k);}}
 p32(q.texture);if(kind==Kind::Information)p32(q.font);for(unsigned i=0;i<q.pane_slots;++i)p32(q.pane_table+4*i);for(unsigned i=0;i<4;++i){p32(q.material_table+4*i);p32(q.group_table+4*i);}return Result::Ok;
}
}
