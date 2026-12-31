#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
import argparse
import struct
from pathlib import Path
parser=argparse.ArgumentParser();parser.add_argument('--tpl',type=Path,required=True);parser.add_argument('--nlyt',type=Path,required=True);parser.add_argument('--out-dir',type=Path,required=True);a=parser.parse_args();base=a.out_dir;base.mkdir(parents=True,exist_ok=True)
source=a.tpl.read_bytes();layout=a.nlyt.read_bytes()
broken=bytearray(source);struct.pack_into('<I',broken,4,0)
marker=bytes(range(16));files=[source,broken,marker,layout];payload=b''.join(files)
N=[('', '',64,len(payload),0,1,1,1),('SyntheticLayout','SyntheticLayout',64,len(payload),0,3,2,4)]
pos=64
for name,data in zip(['Color.tpl','Broken.tpl','Marker.bin','Picture.brlyt'],files):
    N.append((name,'SyntheticLayout/'+name,pos,len(data),1,(13<<8) if name.endswith('.brlyt') else 0,0,0));pos+=len(data)
strings=bytearray();nodes=bytearray();keys=[]
for i,(name,path,at,sz,parent,flags,first,children) in enumerate(N):
    h=0xcbf29ce484222325
    for b in path.lower().encode():h=((h^b)*0x100000001b3)&((1<<64)-1)
    keys.append((h,i));nodes.extend(struct.pack('<QQIIIIII',at,sz,len(strings),parent,flags,first,children,0));strings.extend(name.encode()+b'\0')
index=64+len(payload);head=bytearray(64);struct.pack_into('<8sII4Q',head,0,b'NBSTORE\0',18,len(N),index,index+40*len(N),index+56*len(N),len(strings));head[48:54]=b'RMGE01';head[55]=1
out=head+payload+nodes+b''.join(struct.pack('<QII',h,i,0) for h,i in sorted(keys))+strings
(base/'synthetic_picture_store.hpp').write_text('#pragma once\n#include <cstdint>\nalignas(32) constexpr uint8_t synthetic_picture_store[]={\n'+''.join(','.join(str(v) for v in out[i:i+16])+',\n' for i in range(0,len(out),16))+'};\n')
(base/'synthetic_picture_store.pak').write_bytes(out)
