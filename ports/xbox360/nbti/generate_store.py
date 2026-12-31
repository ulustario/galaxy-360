#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
import struct as s
import argparse,hashlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--nbti',type=Path,required=True);p.add_argument('--out-dir',type=Path,required=True);a=p.parse_args();D=a.out_dir;D.mkdir(parents=True,exist_ok=True);b=a.nbti.read_bytes();n=len(b);nodes=[('', '',64,n,0,1,1,1),('ObjectData','ObjectData',64,n,0,1,2,1),('StarPointerBlur','ObjectData/StarPointerBlur',64,n,1,3,3,1),('Blur.bti','ObjectData/StarPointerBlur/Blur.bti',64,n,2,12<<8,0,0)]
strings=bytearray();table=bytearray();keys=[]
for i,(name,path,at,sz,parent,flags,first,children) in enumerate(nodes):
 h=0xcbf29ce484222325
 for x in path.lower().encode():h=((h^x)*0x100000001b3)&((1<<64)-1)
 keys.append((h,i));table.extend(s.pack('<QQIIIIII',at,sz,len(strings),parent,flags,first,children,0));strings.extend(name.encode()+b'\0')
index=64+n;head=bytearray(64);s.pack_into('<8sII4Q',head,0,b'NBSTORE\0',18,len(nodes),index,index+40*len(nodes),index+56*len(nodes),len(strings));head[48:54]=b'RMGE01';head[55]=1
out=head+b+table+b''.join(s.pack('<QII',h,i,0) for h,i in sorted(keys))+strings
assert hashlib.sha256(out).hexdigest()=='776c5efff1509246fa52d5aafcbcd8215efae3b3b8944701ab178e2a929093ee';(D/'synthetic_nbti_store.pak').write_bytes(out);(D/'synthetic_nbti_store.hpp').write_text('#pragma once\n#include <cstdint>\nalignas(32) constexpr uint8_t synthetic_nbti_store[]={'+','.join(str(q) for q in out)+'};\n')
