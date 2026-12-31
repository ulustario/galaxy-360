#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Independent screen-space bilinear oracle for two original Picture draws.
Only synthetic fixture, no Frame decoder or translated shader used.
"""
import argparse
import math
import struct
from pathlib import Path
SIDE=64
CLEAR=(25,59,117,255)
def source(nlyt,tpl):
    n=nlyt.read_bytes();t=tpl.read_bytes();h=struct.unpack_from('<23I',n)
    assert h[5]==2 and h[7]==1 and h[9]==1
    p=h[6]+72;xy=struct.unpack_from('<2f',n,p+28);wh=struct.unpack_from('<2f',n,p+60)
    assert xy==(-32.,16.) and wh==(96.,64.)
    mat=h[8];assert struct.unpack_from('<8h',n,mat+8)==(0,0,0,0,255,255,255,255)
    ph=struct.unpack_from('<I',n,p+68)[0];coords=struct.unpack_from('<8f',n,struct.unpack_from('<I',n,ph+20)[0]);assert coords==(0.,0.,1.,0.,0.,1.,1.,1.)
    d=struct.unpack_from('<I',t,8)[0];img=struct.unpack_from('<I',t,d)[0];hgt,w=struct.unpack_from('<2H',t,img);at=struct.unpack_from('<I',t,img+8)[0];assert (w,hgt)==(3,2) and t[at:at+8]==b'NbTextur' and t[at+28]==0
    return xy,wh,w,hgt,t[at+64:at+64+w*hgt*4]
def make(nlyt,tpl):
    xy,wh,w,h,rgba=source(nlyt,tpl)
    # Original MR::setupDrawForLayout, fixture widescreen default: canvas
    # width608 height456. View screen pixels and VS -fvk-invert-y.
    def sample(u,v):
        x=u*w-.5;y=v*h-.5;x0=math.floor(x);y0=math.floor(y);fx=x-x0;fy=y-y0
        def tex(ix,iy,k):return rgba[(min(h-1,max(0,iy))*w+min(w-1,max(0,ix)))*4+k]/255.
        return tuple((tex(x0,y0,k)*(1-fx)+tex(x0+1,y0,k)*fx)*(1-fy)+(tex(x0,y0+1,k)*(1-fx)+tex(x0+1,y0+1,k)*fx)*fy for k in range(4))
    data=bytearray();count=[0,0]
    for y in range(SIDE):
        for x in range(SIDE):
            wx=(2*(x+.5)/SIDE-1)*304;wy=(1-2*(y+.5)/SIDE)*228
            dest=[c/255 for c in CLEAR]
            for i,(cx,cy,tint) in enumerate(((xy[0],xy[1],(1,1,1,1)),(120.,xy[1],(128/255,1,192/255,128/255)))):
                left=cx-wh[0]/2;bottom=cy-wh[1]/2
                if left<=wx<left+wh[0] and bottom<=wy<bottom+wh[1]:
                    count[i]+=1;u=(wx-left)/wh[0];v=(wy-bottom)/wh[1]
                    # Actual generated low8 registers 0 and 1 => original
                    # sampled RGBA, then original raster multiply form1.
                    c=tuple(a*b for a,b in zip(sample(u,v),tint));dest[:3]=[c[k]*c[3]+dest[k]*(1-c[3]) for k in range(3)]
            data.extend(round(max(0,min(1,dest[k]))*255) for k in (2,1,0,3))
    assert all(n>0 for n in count);return bytes(data),count
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--nlyt',type=Path,required=True);p.add_argument('--tpl',type=Path,required=True);p.add_argument('--header',type=Path);p.add_argument('--raw',type=Path);p.add_argument('--ppm',type=Path);a=p.parse_args();ref,counts=make(a.nlyt,a.tpl)
    if a.header:
        a.header.write_text('#pragma once\n#include <cstdint>\nconstexpr unsigned expected_coverage[2]={'+','.join(map(str,counts))+'};\nconstexpr uint8_t expected_picture_pixels[]={\n'+''.join(','.join(str(v) for v in ref[i:i+32])+',\n' for i in range(0,len(ref),32))+'};\n')
    if a.raw:
        raw=a.raw.read_bytes();assert len(raw)==len(ref)
        errors=sum(any(abs(raw[i+j]-ref[i+j])>3 for j in range(3)) or raw[i+3]!=ref[i+3] for i in range(0,len(ref),4))
        if errors:raise ValueError(f'{errors} pixels mismatch')
        if a.ppm:
            ppm=a.ppm.read_bytes();assert ppm.startswith(b'P6\n64 64\n255\n');rgb=ppm[len(b'P6\n64 64\n255\n'):];assert len(rgb)==SIDE*SIDE*3 and all(rgb[3*i:3*i+3]==raw[4*i:4*i+3][::-1] for i in range(SIDE*SIDE))
    print(f'GALAXY_NLYT_PIXEL_ORACLE pixels={SIDE*SIDE} coverage={counts} actual_raw={int(a.raw is not None)}')
