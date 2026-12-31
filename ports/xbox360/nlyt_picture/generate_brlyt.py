#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Interamente sintetico: un root e un picture, una sola texture inventata.
from pathlib import Path
import argparse
import struct
parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True);a=parser.parse_args()
p16=lambda x:struct.pack('>H',x);p32=lambda x:struct.pack('>I',x)
def floats(*values):return struct.pack('>'+str(len(values))+'f',*values)
def block(kind,body):return kind+p32(8+len(body))+body
def pane(kind,name,x,y,w,h,body=b''):
    xbody=bytes((3,4,255,0))+name.encode().ljust(16,b'\0')+b'SYNTHETC'+floats(x,y,0,0,0,0,1,1,w,h)+body
    return block(kind,xbody)
layout=block(b'lyt1',bytes((1,0,0,0))+floats(320,180))
texture=block(b'txl1',p16(1)+p16(0)+p32(8)+p32(0)+b'Color.tpl\0')
mat=bytearray(64);mat[:12]=b'DiagMaterial';struct.pack_into('>12h',mat,20,0,0,0,0,255,255,255,255,0,0,0,0);mat[44:60]=bytes([255])*16;struct.pack_into('>I',mat,60,0x111)
mat+=p16(0)+bytes((0,0))+floats(0,0,0,1,1)+bytes((1,4,60,0))
material=block(b'mat1',p16(1)+p16(0)+p32(16)+mat)
root=pane(b'pan1','root',0,0,320,180)
picture=pane(b'pic1','picture',-32,16,96,64,bytes([255])*16+p16(0)+bytes((1,0))+floats(0,0,1,0,0,1,1,1))
blocks=[layout,texture,material,root,block(b'pas1',b''),picture,block(b'pae1',b''),block(b'grp1',b'rootgroup\0'.ljust(16,b'\0')+p16(0)+p16(0))]
source=b'RLYT\xfe\xff'+p16(8)+p32(16+sum(map(len,blocks)))+p16(16)+p16(len(blocks))+b''.join(blocks)
a.out.write_bytes(source)
