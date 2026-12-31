#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Independent schema-based byte oracle for actual cooker fixture. Uses struct
# groups of typed fields, not target validator's normalize routine.
from pathlib import Path
import argparse
import hashlib
import struct
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--fixture-hex',type=Path,required=True)
parser.add_argument('--out-dir',type=Path,required=True)
parser.add_argument('--verify-cooker-output',type=Path)
a=parser.parse_args();base=a.out_dir;base.mkdir(parents=True,exist_ok=True)
source=bytes.fromhex(a.fixture_hex.read_text())
if len(source)!=832 or hashlib.sha256(source).hexdigest()!='c0f3aa1a028578f046513969109b894c99252a25e2f58fcb83a2850290be0afd':
    raise ValueError('Actual cooker fixture identity mismatch')
if a.verify_cooker_output and a.verify_cooker_output.read_bytes()!=source:raise ValueError('Fresh pinned cooker differs from saved synthetic fixture')
(base/'synthetic_picture.nlyt').write_bytes(source);out=bytearray(source)
h=struct.unpack_from('<23I',source)
def cv(at,fmt):struct.pack_into('>'+fmt,out,at,*struct.unpack_from('<'+fmt,source,at))
cv(0,'23I')
for i in range(h[5]):
    p=h[6]+72*i;cv(p,'5H6BI8s10fI')
    kind=source[p+10];payload=struct.unpack_from('<I',source,p+68)[0]
    if kind==1:
        _,mat,count,res,coords=struct.unpack_from('<16sHBBI',source,payload);cv(payload,'16sHBBI');cv(coords,f'{count*8}f')
    else:assert kind==0 and payload==0
for i in range(h[7]):
    m=h[8]+296*i
    cv(m,'IH2B12h30sH10I')
    lists=struct.unpack_from('<10I',source,m+64)
    for j in range(lists[0]):cv(lists[1]+6*j,'H4B')
    for j in range(lists[2]):cv(lists[3]+20*j,'5f')
    for j in range(lists[6]):cv(lists[7]+20*j,'5f')
    for j in range(4):
        at=m+104+48*j;f=struct.unpack_from('<QQ7I4B',source,at);cv(at,'QQ7I4B');cv(f[3],f'{f[2]}I')
for count,at in [(h[9],h[10]),(h[11],h[12]),(h[17],h[18]),(h[19],h[20]),(h[21],h[22])]:cv(at,f'{count}I')
assert h[13]==0
(base/'synthetic_picture.be.nlyt').write_bytes(out)
with (base/'synthetic_picture.hpp').open('w') as f:
    f.write('#pragma once\n#include <cstdint>\n')
    for name,val in [('synthetic_picture',source),('synthetic_picture_be',out)]:
        f.write(f'alignas(16) constexpr uint8_t {name}[]={{\n')
        for i in range(0,len(val),16):f.write(','.join(str(v) for v in val[i:i+16])+',\n')
        f.write('};\n')
