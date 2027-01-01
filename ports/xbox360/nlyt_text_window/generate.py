#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Recover the two independently generated actual pinned cooker fixtures.
# Exact SHA-256 from previous verified cooker run is a required invariant.
import struct as s,hashlib
from pathlib import Path
import argparse
parser=argparse.ArgumentParser();parser.add_argument("--out-dir",type=Path,default=Path(__file__).parent);args=parser.parse_args();D=args.out_dir;D.mkdir(parents=True,exist_ok=True)
def hash_name(name):
 h=0x811c9dc5
 for c in name.encode():h=(h^c)*0x1000193&0xffffffff
 return h
def make(text):
 n=712 if text else 868;b=bytearray(n)
 def p(at,fmt,*v):s.pack_into('<'+fmt,b,at,*v)
 h=(1415138382,3,3,1134559232,1127481344,2,144,1,320,0,616,1,616,0,620,668,43,4,620,4,636,4,652) if text else (1415138382,3,3,1134559232,1127481344,2,192,1,480,1,776,0,780,0,780,828,37,4,780,4,796,4,812)
 p(0,'23I',*h)
 pane=h[6];m=h[8]
 p(pane,'5H6BI8s10fI',65535,1,65535,2,65535,0,4,255,1,1,0,0,b'SYNTHETC',0,0,0,0,0,0,1,1,320,180,0)
 p(pane+72,'5H6BI8s10fI',0,65535,65535,2,65535,2 if text else 3,4,255,1,1,0,5,b'SYNTHETC',-64 if text else 32,24 if text else -16,0,0,0,0,1,1,64 if text else 96,24 if text else 64,100 if text else 152)
 if text:
  p(92,'3H',65,63,0);p(100,'4H2BHI8s4f2H',12,6,0,0,4,1,0,92,bytes((255,64,64,255,64,128,255,255)),8,8,1,2,3,0)
 else:
  p(92,'8f',0,0,1,0,0,1,1,1);p(124,'16sH2BI',bytes([255])*16,0,1,0,92);p(148,'H2B',0,0,0);p(152,'4f4B2I',1,2,3,4,1,0,0,0,124,148)
 p(m,'IHBB12h',10 if text else 12,65535,0,0,0,0,0,0,255,255,255,255,0,0,0,0)
 b[m+32:m+48]=bytes([255])*16
 if not text:
  p(m+64,'10I',1,336,1,344,1,364,0,0,1,368);p(336,'H4B',0,0,0,1,1);p(344,'5f',0,0,0,1,1);p(364,'3B',1,4,60)
 forms=[(288,0,292),(296,0,300),(304,0,308),(312,0,316)] if text else [(372,388,392),(396,412,416),(420,436,440),(444,460,464)]
 for i,(r,t,inp) in enumerate(forms):
  vs,ps=(0x1a9a3be45567e857,0x10863a8a351c652d) if text else ((0x6a6515b720571d3d,0x7230324e0d89e0a6) if i%2==0 else (0x1d68dfd5b18dffb7,0xf6590e19fef03d5d))
  p(m+104+48*i,'2Q8I',vs,ps,1 if text else 4,r,0 if text else 1,t,1 if text else 1+i%2,inp,0 if text else 2,0)
  p(r,'I' if text else '4I',*( (1,) if text else (196608,196609,0,1)))
  b[inp:inp+(1 if text else 1+i%2)]=bytes((1,) if text else ((16,) if i%2==0 else (1,16)))
 p(h[12] if text else h[10],'I',23 if text else 27)
 for at,names in ((h[18],['Root','Text' if text else 'Window']),(h[20],['TextMaterial' if text else 'WindowMaterial'])):
  slots=[0]*4
  for i,name in enumerate(names,1):
   idx=hash_name(name)&3
   while slots[idx]:idx=(idx+1)&3
   slots[idx]=i
  p(at,'4I',*slots)
 pool=b'Root\0Text\0TextMaterial\0MessageFont26.brfnt\0' if text else b'Root\0Window\0WindowMaterial\0Color.tpl\0'
 b[h[15]:h[15]+len(pool)]=pool
 return bytes(b)
for name,text,sha in [('SyntheticText',True,'37d009b857456657ca918e4e5bccccef91294ac8f22697f59b3415da55881ab2'),('SyntheticWindow',False,'0c08f59039bfa38403da758142524be07dfcd545465a71a70d88592153bedeae')]:
 b=make(text);got=hashlib.sha256(b).hexdigest();print(name, len(b),got, 'expected',sha)
 assert got==sha
 (D/(name+'.brlyt')).write_bytes(b)
