#!/usr/bin/env python3
"""Synthetic NFNT v1, no original glyphs or texture assets."""
import argparse
import struct
from pathlib import Path

def font_bytes():
    pages=0x40; blocks=pages+512; glyphs=blocks+1024; sheets=(glyphs+20+31)&~31
    stride=64+16*8*4
    out=bytearray(sheets+stride)
    struct.pack_into('<4sII',out,0,b'NFNT',1,len(out))
    struct.pack_into('<BbH',out,12,0,7,0)
    out[16:28]=bytes([0,5,6,1,6,6,5,0,6,6,4,6])
    struct.pack_into('<6H6I',out,28,6,1,16,8,2,1,stride,2,pages,blocks,glyphs,sheets)
    out[pages:glyphs]=b'\xff'*(glyphs-pages)
    struct.pack_into('<H',out,pages,0)
    struct.pack_into('<H',out,pages+6,1)
    for c,g in [(0x20,0),(0x3f,0),(0x41,1),(0x3a9,1)]:
        struct.pack_into('<H',out,blocks+(1 if c>>8 else 0)*512+2*(c&255),g)
    struct.pack_into('<3HbBbB',out,glyphs,0,1,1,-1,5,6,0)
    struct.pack_into('<3HbBbB',out,glyphs+10,0,8,1,1,4,5,0)
    struct.pack_into('<8s5I4B2Q',out,sheets,b'NbTextur',3,stride,16,8,1,0,6,0,0,0x1020304050607080,0x8877665544332211)
    for y in range(2,6):
        for x in range(2,6):out[sheets+64+(y*16+x)*4:sheets+68+(y*16+x)*4]=bytes((255,0,0,255))
        for x in range(8,12):out[sheets+64+(y*16+x)*4:sheets+68+(y*16+x)*4]=bytes((0,255,255,128))
    return bytes(out)

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--out',type=Path,required=True); a=p.parse_args(); a.out.parent.mkdir(parents=True,exist_ok=True); a.out.write_bytes(font_bytes()); print('NFNT_SYNTHETIC bytes=%d path=%s'%(len(font_bytes()),a.out))
