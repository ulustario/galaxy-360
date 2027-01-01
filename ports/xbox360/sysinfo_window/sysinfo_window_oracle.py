#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Independent exact authentic cooker SysInfo profile field-map and endian fixture."""
import argparse,struct as s,hashlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--fixture',type=Path,required=True);p.add_argument('--tpl',type=Path,required=True);p.add_argument('--tpl-be',type=Path,required=True);p.add_argument('--out-dir',type=Path,required=True);a=p.parse_args();D=a.out_dir;D.mkdir(parents=True,exist_ok=True)
b=bytes.fromhex(a.fixture.read_text());o=bytearray(b);h=s.unpack_from('<23I',b)
assert len(b)==2468 and hashlib.sha256(b).hexdigest()=='9bdfcbda6be017c69b3cc78022b46bbca760ac5ce75c480a251a0380ee86db74'
assert h[:6]==(0x54594c4e,3,3,1134559232,1127481344,13) and h[7]==2 and h[9]==h[11]==1 and h[13]==0
pool=b[h[15]:h[15]+h[16]]
def name(o):return pool[o:].split(b'\0',1)[0].decode('ascii')
def swap(at,fmt):
 vals=s.unpack_from('<'+fmt,b,at);s.pack_into('>'+fmt,o,at,*vals)
swap(0,'23I')
panes=[];kinds=[]
for i in range(h[5]):
 at=h[6]+72*i;r=s.unpack_from('<5H6BI8s10fI',b,at);swap(at,'5H');swap(at+16,'I');swap(at+28,'10fI');kind=r[5];payload=r[-1];panes.append((name(r[11]),r[0]));kinds.append(kind)
 def pic(p):
  mat,coord,_,off=s.unpack_from('<H2BI',b,p+16);assert mat==1 and coord==1;swap(p+16,'H');swap(p+20,'I');swap(off,'8f')
 if kind==1:pic(payload)
 elif kind==2:
  t=s.unpack_from('<4H2BHI8s4f2H',b,payload);assert t[0]==32 and t[2:4]==(0,0) and t[-2]==3;swap(t[7],'3H');swap(payload,'4H');swap(payload+10,'H');swap(payload+12,'I');swap(payload+24,'4f2H')
 elif kind==3:
  w=s.unpack_from('<4f4B2I',b,payload);assert w[4]==1;pic(w[-2]);swap(w[-1],'H');swap(payload,'4f');swap(payload+20,'2I')
 else:assert kind in (0,4) and not payload
assert panes==[('Root',65535),('BG',0),('WinInfoWindow',0),('ShaInfo',2),('WinInfo',2),('InfoWindow',0),('Left',5),('BoxLeft',6),('LeftText',6),('Right',5),('BoxRight',9),('RightText',9),('AButtonPosition',5)] and kinds==[0,1,0,3,3,0,0,4,2,0,4,2,0]
for i in range(h[7]):
 at=h[8]+296*i;m=s.unpack_from('<10I',b,at+64);assert name(s.unpack_from('<I',b,at)[0])==('TextMaterial','WindowMaterial')[i];swap(at,'IH');swap(at+8,'12h');swap(at+62,'H');swap(at+64,'10I')
 for j in range(m[0]):swap(m[1]+6*j,'H')
 for j in range(m[2]):swap(m[3]+20*j,'5f')
 for j in range(m[6]):swap(m[7]+20*j,'5f')
 for k in range(4):
  f=at+104+48*k;v=s.unpack_from('<2Q8I',b,f);swap(f,'2Q7I');swap(v[3],str(v[2])+'I')
for i in (9,11):swap(h[i+1],str(h[i])+'I')
for i in (17,19,21):swap(h[i+1],str(h[i])+'I')
assert hashlib.sha256(o).hexdigest()=='7258e3cf82d5f6818c859cf088f36e93d5afe51439efded84e37e33792020577'
(D/'SysInfoWindow.be.brlyt').write_bytes(o);(D/'SysInfoWindow.brlyt').write_bytes(b);tpl=a.tpl.read_bytes();be=a.tpl_be.read_bytes()
assert hashlib.sha256(tpl).hexdigest()=='3392f55ae21c9ca04b17f06040116685bd80d3e16ed9cff84c6239f9876970df' and hashlib.sha256(be).hexdigest()=='37911af590f0a723bfab5a4baadca6cffbf75181787a132bb9e54e41c136c1ee'
arrays=[('SysInfoWindow',b),('SysInfoWindow_be',o),('ColorTpl',tpl),('ColorTpl_be',be)]
(D/'sysinfo_window_fixture.hpp').write_text('#pragma once\n#include <cstdint>\nnamespace galaxy::x360::sysinfo_window_fixture {\n'+''.join('alignas(32) inline constexpr unsigned char '+k+'[]={\n'+''.join(','.join(str(x) for x in d[i:i+24])+',\n' for i in range(0,len(d),24))+'};\n' for k,d in arrays)+'}\n');print('GALAXY_SYSINFO_PROFILE_ORACLE PASS expected actual cooker and independent BE clone')
