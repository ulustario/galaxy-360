#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Independent authentic cooker byte identity and field-map endian fixture."""
import argparse,struct as s,hashlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--fixture-dir',type=Path,required=True);p.add_argument('--out-dir',type=Path,required=True);a=p.parse_args();D=a.out_dir;D.mkdir(parents=True,exist_ok=True)
expected={'InformationWindow':('5986d5c83c5e95004b0cc5612eb67ead0c579af8be90fb536316e7cb7274e879',1372,3),'SysInfoWindowMini':('b263a524c293ccda8148b4a2094cac0461a5b2748be07d70f833e741d54f3145',868,2),'BackButton':('13884e78f48678debccf11ded909eb02bbc64dd5a4b4d3a74fba66bfcf388e63',2612,14)}
be_expected={"InformationWindow":"feab966d5aab614a779efedab5997a059ab6d99fa00975345b6eacb0b40c79da","SysInfoWindowMini":"b914e79a37bebf0937f8a40745a1dd4a289e2cc98f6710285b5cd2fb9aa2f4b2","BackButton":"983c4c45694bd3aae05947b401e098a1f0bf3c4f49782c587c7b08c5f913f2c5"}
arrays=[]
for name,(sha,size,count) in expected.items():
 b=bytes.fromhex((a.fixture_dir/(name+'.hex')).read_text());o=bytearray(b);h=s.unpack_from('<23I',b)
 assert len(b)==size and hashlib.sha256(b).hexdigest()==sha and h[:6]==(0x54594c4e,3,3,1134559232,1127481344,count) and h[9]==1 and h[13]==0
 def swap(at,fmt):
  vals=s.unpack_from('<'+fmt,b,at);s.pack_into('>'+fmt,o,at,*vals)
 swap(0,'23I')
 for i in range(h[5]):
  at=h[6]+72*i;r=s.unpack_from('<5H6BI8s10fI',b,at);swap(at,'5H');swap(at+16,'I');swap(at+28,'10fI');kind=r[5];payload=r[-1]
  def pic(p):
   mat,coord,_,off=s.unpack_from('<H2BI',b,p+16);assert mat==(1 if name=='InformationWindow' else 0) and coord==1;swap(p+16,'H');swap(p+20,'I');swap(off,'8f')
  if kind==1:pic(payload)
  elif kind==2:
   t=s.unpack_from('<4H2BHI8s4f2H',b,payload);assert t[0]==32 and t[2:4]==(0,0) and t[-2]==3;swap(t[7],'3H');swap(payload,'4H');swap(payload+10,'H');swap(payload+12,'I');swap(payload+24,'4f2H')
  elif kind==3:
   w=s.unpack_from('<4f4B2I',b,payload);assert w[4]==1;pic(w[-2]);swap(w[-1],'H');swap(payload,'4f');swap(payload+20,'2I')
  else:assert kind==0 and not payload
 for i in range(h[7]):
  at=h[8]+296*i;m=s.unpack_from('<10I',b,at+64);swap(at,'IH');swap(at+8,'12h');swap(at+62,'H');swap(at+64,'10I')
  for j in range(m[0]):swap(m[1]+6*j,'H')
  for j in range(m[2]):swap(m[3]+20*j,'5f')
  for j in range(m[6]):swap(m[7]+20*j,'5f')
  for k in range(4):
   f=at+104+48*k;v=s.unpack_from('<2Q8I',b,f);swap(f,'2Q7I');swap(v[3],str(v[2])+'I')
 for i in (9,11):swap(h[i+1],str(h[i])+'I')
 for i in (17,19,21):swap(h[i+1],str(h[i])+'I')
 assert hashlib.sha256(o).hexdigest()==be_expected[name]
 (D/(name+'.brlyt')).write_bytes(b);(D/(name+'.be.brlyt')).write_bytes(o);arrays.extend(((name,b),(name+'_be',o)));print(name,len(b),sha,hashlib.sha256(o).hexdigest())
(D/'settings_kits_fixture.hpp').write_text('#pragma once\n#include <cstdint>\nnamespace galaxy::x360::settings_kits_fixture {\n'+''.join('alignas(32) inline constexpr unsigned char '+k+'[]={\n'+''.join(','.join(str(x) for x in d[i:i+24])+',\n' for i in range(0,len(d),24))+'};\n' for k,d in arrays)+'}\n')
