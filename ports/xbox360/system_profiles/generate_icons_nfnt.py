#!/usr/bin/env python3
"""Expanded synthetic NFNT; no original icons or art."""
from pathlib import Path
import argparse
p=argparse.ArgumentParser();p.add_argument("--out-dir",type=Path,required=True);a=p.parse_args();a.out_dir.mkdir(parents=True,exist_ok=True)
import struct as s,hashlib
pages=64;blocks=pages+512;glyphs=blocks+1024;ng=16;sheets=(glyphs+ng*10+31)&~31
stride=64+32*32*4;size=sheets+stride
b=bytearray(size);s.pack_into('<4sII',b,0,b'NFNT',1,size)
s.pack_into('<BbH',b,12,0,7,12)
b[16:28]=bytes([0,5,6,1,6,6,5,0,6,6,4,6])
s.pack_into('<6H6I',b,28,6,1,32,32,4,4,stride,ng,pages,blocks,glyphs,sheets)
b[pages:glyphs]=b'\xff'*(glyphs-pages)
s.pack_into('<H',b,pages,0);s.pack_into('<H',b,pages+6,1)
iconcodes=[0x30,0x31,0x32,0x49,0x35,0x36,0x48,0x47,0x46,0x43]
for i,c in enumerate(iconcodes+[0x41,0x20,0x3f,0x3a9]):s.pack_into('<H',b,blocks+(1 if c>>8 else 0)*512+2*(c&255),i)
for i in range(ng):s.pack_into('<3HbBbB',b,glyphs+i*10,0,1+(i%4)*7,1+(i//4)*7,0,5,3 if i==10 else 6,0)
s.pack_into('<8s5I4B2Q',b,sheets,b'NbTextur',3,stride,32,32,1,0,6,0,0,0x1020304050607099,0x8877665544332299)
o=bytearray(b)
def swap(at,fmt):s.pack_into('>'+fmt,o,at,*s.unpack_from('<'+fmt,b,at))
swap(4,'II');swap(14,'H');swap(28,'6H6I');swap(pages,'768H')
for i in range(ng):swap(glyphs+i*10,'3H')
swap(sheets+8,'5I');swap(sheets+32,'2Q')
assert hashlib.sha256(b).hexdigest()=='64e392cc63a5a402272c1b55262736c3268e0ff34f4efec1931c8fde57ecd760'
assert hashlib.sha256(o).hexdigest()=='a1b99d7527ef6ef8df2fa32cb0262f0deb5f41855ae49fa5d8b5852a1256f358'
(a.out_dir/'synthetic_icon.nfnt').write_bytes(b);(a.out_dir/'synthetic_icon.nfnt.be').write_bytes(o)
def arr(n,d):return 'alignas(32) inline constexpr unsigned char '+n+'[]={\n'+''.join(','.join(str(x) for x in d[i:i+24])+',\n' for i in range(0,len(d),24))+'};\n'
(a.out_dir/'icons_fixture.hpp').write_text('#pragma once\nnamespace galaxy::x360::icons_fixture {\n'+arr('PictureFont',b)+arr('PictureFont_be',o)+'}\n')
print('Exact synthetic icon NFNT recovered',size)
