#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Independent diagnostic BGRA oracle for the two synthetic source UI layouts.
No capture, renderer, or lowered shader code is consumed to compute pixels.
"""
import argparse, hashlib, math, struct
from pathlib import Path
SIDE=512
HASHES=('37d009b857456657ca918e4e5bccccef91294ac8f22697f59b3415da55881ab2','0c08f59039bfa38403da758142524be07dfcd545465a71a70d88592153bedeae','1aa00d332776fe88f3711c74353f30d6669703123419338d7121be7233baaafe','3392f55ae21c9ca04b17f06040116685bd80d3e16ed9cff84c6239f9876970df')
def require(ok):
    if not ok: raise ValueError('UI oracle mismatch')
def source(paths):
    data=[p.read_bytes() for p in paths];require(tuple(hashlib.sha256(d).hexdigest() for d in data)==HASHES)
    t,w,f,p=data
    # Original pinned synthetic cooker output, source identities enforced above.
    # The independent font sheet lives in the NFNT record after 64B header.
    at=struct.unpack_from('<I',f,60)[0];font=f[at+64:at+64+16*8*4]
    require(len(font)==512)
    for y in range(8):
        for x in range(16):
            c=(255,0,0,255) if 2<=x<6 and 2<=y<6 else (0,255,255,128) if 8<=x<12 and 2<=y<6 else (0,0,0,0)
            require(font[4*(y*16+x):4*(y*16+x)+4]==bytes(c))
    table=struct.unpack_from('<I',p,8)[0];img=struct.unpack_from('<I',p,table)[0];hgt,wid=struct.unpack_from('<2H',p,img);at=struct.unpack_from('<I',p,img+8)[0]
    require((wid,hgt)==(3,2) and p[at:at+8]==b'NbTextur' and p[at+28]==0)
    return font,p[at+64:at+88]
def sample(raw,w,h,u,v):
    x=u*w-.5;y=v*h-.5;x0=math.floor(x);y0=math.floor(y);fx=x-x0;fy=y-y0
    def tx(i,j,k):return raw[4*(min(h-1,max(0,j))*w+min(w-1,max(0,i)))+k]/255
    return tuple((tx(x0,y0,k)*(1-fx)+tx(x0+1,y0,k)*fx)*(1-fy)+(tx(x0,y0+1,k)*(1-fx)+tx(x0+1,y0+1,k)*fx)*fy for k in range(4))
def render(raw,w,h,rects,eye,gradient):
    data=bytearray();coverage=[0]*len(rects);changed=0
    for y in range(SIDE):
        wy=(1-2*(y+.5)/SIDE)*228-eye[1]
        for x in range(SIDE):
            wx=(2*(x+.5)/SIDE-1)*304-eye[0];dst=[0.,0.,0.]
            for i,(l,b,r,t,u0,v0,u1,v1) in enumerate(rects):
                if not (l<=wx<r and b<=wy<t):continue
                coverage[i]+=1;fx=(wx-l)/(r-l);fy=(wy-b)/(t-b)
                color=sample(raw,w,h,u0+(u1-u0)*fx,v0+(v1-v0)*fy)
                if gradient:
                    lo=(1,64/255,64/255,1);hi=(64/255,128/255,1,1)
                    color=tuple(c*(a+(z-a)*fy) for c,a,z in zip(color,lo,hi))
                dst=[round(max(0,min(1,color[k]*color[3]+dst[k]*(1-color[3])))*255)/255 for k in range(3)]
            changed+=any(dst)
            data.extend([round(dst[k]*255) for k in (2,1,0)]+[255])
    require(all(coverage) and changed>0);return bytes(data),coverage,changed

def make(paths):
    font,tpl=source(paths)
    # CharWriter: source font metrics A/? and source logical size8, spacing1/2;
    # actual SystemFonts fixture alters only A advance to2, no pixel mutations.
    glyph=[(-4.5,-13/3,5/6,11/3,.5,.125,.75,.875),(-3.5,-13/3,19/6,11/3,.0625,.125,.375,.875)]
    # Window source size96x64, frame texture3x2, inflation L/R/T/B1/2/3/4.
    # DrawContent then original one-frame border order, hardware clamp sampler.
    quads=[(-46,-33,47,34,0,0,1,1),(-48,-32,45,-30,0,0,31,1),(45,-32,48,30,1,0,0,31),(-45,30,48,32,31,1,0,0),(-48,-30,-45,32,0,31,1,0)]
    return render(font,16,8,glyph,(-64,24),True),render(tpl,3,2,quads,(32,-16),False)
def check(ref,raw,ppm=None):
    require(len(raw)==len(ref));bad=sum(any(abs(raw[i+j]-ref[i+j])>3 for j in range(3)) or raw[i+3]!=255 for i in range(0,len(ref),4))
    if bad:raise ValueError(f'{bad} pixel mismatches')
    if ppm is not None:
        h=f'P6\n{SIDE} {SIDE}\n255\n'.encode();require(ppm.startswith(h));rgb=ppm[len(h):];require(len(rgb)==SIDE*SIDE*3 and all(rgb[3*i:3*i+3]==raw[4*i:4*i+3][::-1] for i in range(SIDE*SIDE)))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('text','window','nfnt','tpl','text-raw','window-raw','text-ppm','window-ppm','header'):p.add_argument('--'+key,type=Path,required=key in ('text','window','nfnt','tpl'))
    a=p.parse_args();res=make([a.text,a.window,a.nfnt,a.tpl])
    if a.header:
        # Compact non-black spans preserve exact full-frame oracle, not masking.
        with a.header.open('w') as f:
            f.write('#pragma once\n#include <cstdint>\nstruct UiOraclePixel {uint32_t at,bgra;};\n')
            for name,(ref,_,_) in zip(('text','window'),res):
                f.write(f'constexpr UiOraclePixel ui_{name}_oracle[]={{\n')
                for i in range(0,len(ref),4):
                    if ref[i:i+3]!=b'\0\0\0':f.write('{%d,0x%08xu},\n'%(i//4,int.from_bytes(ref[i:i+4],'little')))
                f.write('};\n')
    for name,(ref,c,cg),raw,ppm in zip(('text','window'),res,(a.text_raw,a.window_raw),(a.text_ppm,a.window_ppm)):
        if bool(raw)!=bool(ppm):raise ValueError('raw and PPM must be paired')
        if raw:check(ref,raw.read_bytes(),ppm.read_bytes())
        # Deliberately test full-frame mismatch, alpha, truncated and PPM negatives.
        for at in (0,3,len(ref)-4):
            b=bytearray(ref);b[at]^=127
            try:check(ref,b)
            except ValueError:pass
            else:raise ValueError('negative accepted')
        try:check(ref,ref[:-1])
        except ValueError:pass
        else:raise ValueError('truncated accepted')
        print(f'GALAXY_UI_PIXEL_ORACLE {name} pixels={SIDE*SIDE} coverage={c} changed={cg} actual_raw={int(raw is not None)} sha256={hashlib.sha256(ref).hexdigest()}')
if __name__=='__main__':main()
