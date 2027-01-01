#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
import hashlib,struct as s
from pathlib import Path
import argparse
parser=argparse.ArgumentParser();parser.add_argument("--out-dir",type=Path,default=Path(__file__).parent);args=parser.parse_args();D=args.out_dir;D.mkdir(parents=True,exist_ok=True)
profiles=[('SyntheticText',712,'37d009b857456657ca918e4e5bccccef91294ac8f22697f59b3415da55881ab2','c6c4f4136dc1c660d595ce47b3ce3e1b50ed854a525c0ecd896ec37453bd807d'),('SyntheticWindow',868,'0c08f59039bfa38403da758142524be07dfcd545465a71a70d88592153bedeae','883f2a84e31b01aa1764681726e06f71c15b659694a6b2feb54f41e20b14ba01')]
arrays=[]
for name,n,sha,be_sha in profiles:
 b=(D/(name+'.brlyt')).read_bytes();assert len(b)==n and hashlib.sha256(b).hexdigest()==sha
 text=name=='SyntheticText';o=bytearray(b)
 def swap(at,fmt):s.pack_into('>'+fmt,o,at,*s.unpack_from('<'+fmt,b,at))
 h=s.unpack_from('<23I',b);assert h[0:3]==(0x54594c4e,3,3) and h[5]==2 and h[7]==1 and h[9]==int(not text) and h[11]==int(text) and h[13]==0
 swap(0,'23I')
 for i in range(2):
  at=h[6]+72*i;row=s.unpack_from('<5H6BI8s10fI',b,at);assert row[0]==(0 if i else 65535) and row[5]==((2 if text else 3) if i else 0)
  swap(at,'5H');swap(at+16,'I');swap(at+28,'11I')
  if i:payload=row[-1]
 if text:
  q=s.unpack_from('<4H2BHI8s4f2H',b,payload);assert q==(12,6,0,0,4,1,0,92,bytes((255,64,64,255,64,128,255,255)),8.0,8.0,1.0,2.0,3,0)
  assert s.unpack_from('<3H',b,q[7])==(65,63,0);swap(q[7],'3H')
  swap(payload,'4H');swap(payload+10,'H');swap(payload+12,'I');swap(payload+24,'4f2H')
 else:
  w=s.unpack_from('<4f4B2I',b,payload);assert w==(1.,2.,3.,4.,1,0,0,0,124,148)
  c=s.unpack_from('<16sH2BI',b,w[-2]);assert c==(bytes([255])*16,0,1,0,92)
  assert s.unpack_from('<8f',b,c[-1])==(0.,0.,1.,0.,0.,1.,1.,1.)
  assert s.unpack_from('<H2B',b,w[-1])==(0,0,0)
  swap(c[-1],'8f');swap(w[-2]+16,'H');swap(w[-2]+20,'I');swap(w[-1],'H');swap(payload,'4f');swap(payload+20,'2I')
 m=h[8];swap(m,'IH');swap(m+8,'12h');swap(m+62,'H');swap(m+64,'10I')
 tables=s.unpack_from('<10I',b,m+64)
 if text:assert tables==(0,)*10
 else:
  assert tables[0::2]==(1,1,1,0,1)
  swap(tables[1],'H');swap(tables[3],'5f')
 for i in range(4):
  f=m+104+48*i;form=s.unpack_from('<2Q8I',b,f)
  assert form[:2] == ((0x1a9a3be45567e857,0x10863a8a351c652d) if text else ((0x6a6515b720571d3d,0x7230324e0d89e0a6) if i%2==0 else (0x1d68dfd5b18dffb7,0xf6590e19fef03d5d)))
  assert s.unpack_from('<'+'I'*form[2],b,form[3])==((1,) if text else (196608,196609,0,1))
  assert tuple(b[form[7]:form[7]+form[6]])==((1,) if text else ((16,) if i%2==0 else (1,16)))
  swap(f,'2Q7I');swap(form[3],'I'*form[2])
 swap(h[12] if text else h[10],'I')
 for slots,off in ((h[17],h[18]),(h[19],h[20]),(h[21],h[22])):swap(off,'I'*slots)
 assert b[h[15]:h[15]+h[16]]==(b'Root\0Text\0TextMaterial\0MessageFont26.brfnt\0' if text else b'Root\0Window\0WindowMaterial\0Color.tpl\0')
 assert hashlib.sha256(o).hexdigest()==be_sha
 print(name,'LE',sha,'BE',be_sha)
 arrays.extend([(name,b),(name+'_be',o)])
(D/'synthetic_text_window.hpp').write_text('#pragma once\n#include <cstdint>\nnamespace galaxy::x360::text_window_fixture {\n'+''.join('alignas(32) inline constexpr unsigned char '+k+'[]={\n'+''.join(','.join(str(x) for x in d[i:i+24])+',\n' for i in range(0,len(d),24))+'};\n' for k,d in arrays)+'}\n')
