// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>
namespace galaxy_nlan {
// Sottoinsieme canonico: animazioni di pane, nessun materiale o texture.
// Il buffer destinazione è disgiunto; validazione completa prima delle scritture.
struct Plain {
 const uint8_t* src; uint32_t size; uint8_t* dst; bool big;
 uint32_t read(uint32_t at) const {const auto*p=src+at;return uint32_t(p[0])|uint32_t(p[1])<<8|uint32_t(p[2])<<16|uint32_t(p[3])<<24;}
 bool span(uint32_t at,uint32_t bytes)const{return at<=size&&bytes<=size-at;}
 void word(uint32_t at)const{if(!dst)return;const auto v=read(at);for(unsigned j=0;j<4;j++)dst[at+j]=uint8_t(v>>(big?8*(3-j):8*j));}
 void words(uint32_t at,uint32_t n)const{for(uint32_t i=0;i<n;i++)word(at+4*i);}
 static bool bounded_float(uint32_t x){return (x&0x7fffffff)<=0x477fff00;} // finite and |value| <=65535
 bool visit()const{
  if(size<40||size>256*1024||size%4||read(0)!=0x4e414c4e||read(4)!=3||!read(8)||read(8)>65535||read(12)>1||read(16))return false;
  const uint32_t frames=read(8),nc=read(24),ca=read(28),pool=read(32),ps=read(36);
  if(!nc||nc>64||ca%4||!span(ca,16*nc)||ca+16*nc!=pool||read(20)!=pool||!ps||!span(pool,ps)||size-pool-ps>3)return false;
  for(uint32_t k=pool+ps;k<size;k++)if(src[k])return false;
  uint32_t cur=40, namecur=0;
  uint32_t names[64]{};
  words(0,10);
  for(uint32_t c=0;c<nc;c++){
   const uint32_t cr=ca+16*c, name=read(cr),ni=read(cr+8),ia=read(cr+12);
   if(name!=namecur||read(cr+4)||!ni||ni>2||ia%4||!span(ia,ni*12)||ia+ni*12>ca)return false;
   if(name>=ps)return false;
   uint32_t len=0;
   while(name+len<ps&&src[pool+name+len]){uint8_t a=src[pool+name+len];if(a<33||a>126||++len>16)return false;}
   if(!len||name+len>=ps)return false;
   for(uint32_t k=0;k<c;k++)if(!std::strcmp(reinterpret_cast<const char*>(src+pool+names[k]),reinterpret_cast<const char*>(src+pool+name)))return false;
   names[c]=name;namecur+=len+1; words(cr,4);
   uint32_t kinds=0;
   for(uint32_t i=0;i<ni;i++){
    const uint32_t ir=ia+12*i,kind=read(ir),nt=read(ir+4),ta=read(ir+8);
    const bool step=kind==0x524c5649; if(!step&&kind!=0x524c5041)return false;
    const uint32_t kb=step?2:1;if(kinds&kb)return false;kinds|=kb;
    if(!nt||nt>(step?1:3)||ta%4||!span(ta,nt*12)||ta+nt*12>ia)return false;
    uint32_t targets=0;
    for(uint32_t t=0;t<nt;t++){
     const uint32_t tr=ta+12*t,id=src[tr],target=src[tr+1],stepByte=src[tr+2],nk=read(tr+4),ka=read(tr+8),stride=step?8:12;
     if(id||target>(step?0:2)||stepByte!=step||src[tr+3]||!nk||nk>256||ka!=cur||!span(ka,nk*stride)||ka+nk*stride>ta)return false;
     if(targets&(1u<<target))return false;
     targets|=1u<<target;
     float prev=0.f;
     for(uint32_t k=0;k<nk;k++){
      uint32_t kr=ka+k*stride,frame=read(kr); float f;std::memcpy(&f,&frame,4);
      if(!bounded_float(frame)||(frame&0x80000000)||f>frames||(k&&f-prev<0.01f))return false;
      prev=f;word(kr);
      if(step){if(src[kr+4]>1||src[kr+5]||src[kr+6]||src[kr+7])return false;if(dst&&big){dst[kr+4]=src[kr+5];dst[kr+5]=src[kr+4];}}
      else{if(!bounded_float(read(kr+4))||!bounded_float(read(kr+8)))return false;words(kr+4,2);}
     }
     words(tr+4,2);cur=ka+nk*stride;
    }
    if(cur!=ta)return false;
    cur=ta+nt*12;words(ir,3);
   }
   if(cur!=ia)return false;
   cur=ia+ni*12;
  }
  return cur==ca&&namecur==ps;
 }
};
inline bool validate(const void* src,size_t size){return src&&size<=UINT32_MAX&&Plain{static_cast<const uint8_t*>(src),static_cast<uint32_t>(size),nullptr,false}.visit();}
inline bool clone(const void* src,size_t size,void* out,size_t out_size,bool big){if(!out||out_size<size||!validate(src,size))return false;const uintptr_t a=reinterpret_cast<uintptr_t>(src),b=reinterpret_cast<uintptr_t>(out);if(a<=b?b-a<size:a-b<size)return false;std::memcpy(out,src,size);return Plain{static_cast<const uint8_t*>(src),static_cast<uint32_t>(size),static_cast<uint8_t*>(out),big}.visit();}
}
