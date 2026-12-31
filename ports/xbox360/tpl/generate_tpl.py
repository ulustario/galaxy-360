#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
import argparse
import struct
from pathlib import Path

def make(order):
    count=3; first=12+8*count
    out=bytearray((first+36*count+31)&~31)
    struct.pack_into(order+'III',out,0,2142000,count,12)
    for i,(w,h,fmt,layout,bpp) in enumerate(((3,2,6,0,4),(2,5,1,1,1),(4,3,3,2,2))):
        head=first+36*i; at=len(out);size=64+w*h*bpp
        struct.pack_into(order+'II',out,12+8*i,head,0)
        struct.pack_into(order+'HH6If4B',out,head,h,w,fmt,at,1,2,4,1,-0.25,1,0,0,0)
        rec=bytearray(size)
        struct.pack_into(order+'8s5I4B2Q',rec,0,b'NbTextur',3,size,w,h,1,layout,fmt,0,0,0x1122334455667788+i,0x8877665544332211+i)
        for j in range(64,size):rec[j]=(j*17+i*31)&255
        out.extend(rec);out.extend(bytes((-len(out))%32))
    return out

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out-dir',type=Path,required=True)
    args=parser.parse_args();base=args.out_dir;base.mkdir(parents=True,exist_ok=True)
    le,be=make('<'),make('>')
    (base/'synthetic.tpl').write_bytes(le);(base/'synthetic.be.tpl').write_bytes(be)
    with (base/'synthetic_tpl.hpp').open('w') as f:
        f.write('#pragma once\n#include <cstdint>\n')
        for name,val in [('synthetic_tpl',le),('synthetic_tpl_be',be)]:
            f.write(f'alignas(32) constexpr uint8_t {name}[]={{\n')
            for i in range(0,len(val),16):f.write(','.join(str(v) for v in val[i:i+16])+',\n')
            f.write('};\n')
