#!/usr/bin/env python3
"""Oracolo indipendente per la prima prova del foglio glifi NFNT sintetico."""
import argparse
import struct
from pathlib import Path

W,H,SCALE=64,64,4
CURSOR=(8,8)
BACKGROUND=(16,32,64)
HEADER=b"P6\n64 64\n255\n"
NO_GLYPH=0xFFFF

def u16(b,o): return struct.unpack_from("<H",b,o)[0]
def u32(b,o): return struct.unpack_from("<I",b,o)[0]
def span(b,o,n):
    if o<0 or n<0 or o>len(b) or n>len(b)-o:raise ValueError("NFNT span")
    return b[o:o+n]

def decode_fixture(data,codes):
    # Legge il file *originale LE*, mai la copia nativa modificata dal loader.
    if len(data)<64 or data[:4]!=b"NFNT" or u32(data,4)!=1 or u32(data,8)!=len(data):
        raise ValueError("NFNT signature/version/size")
    cellw,cellh=data[0x18],data[0x19]
    fmt,num,width,height,across,down=struct.unpack_from("<6H",data,0x1C)
    stride,count,pages,blocks,glyphs,sheets=struct.unpack_from("<6I",data,0x28)
    if (fmt,num,width,height,across,down,cellw,cellh,data[0x17],stride,count)!=(6,1,16,8,2,1,6,6,0,576,2):
        raise ValueError("unexpected synthetic font dimensions/format")
    span(data,pages,512);span(data,glyphs,count*10)
    if not (64<=pages<blocks<glyphs<sheets and sheets%32==0 and blocks+512<=glyphs and glyphs+count*10<=sheets):
        raise ValueError("NFNT offsets")
    sheet=span(data,sheets,stride)
    if sheet[:8]!=b"NbTextur" or struct.unpack_from("<5I",sheet,8)!=(3,stride,width,height,1):
        raise ValueError("texture header")
    if tuple(sheet[28:32])!=(0,6,0,0):
        raise ValueError("cooked RGBA8 picture layout")
    pixels=span(sheet,64,width*height*4)
    if set(tuple(pixels[n:n+4]) for n in range(0,len(pixels),4))-{
        (0,0,0,0),(255,0,0,255),(0,255,255,128)
    }:raise ValueError("unexpected synthetic sheet colours")
    out=[]
    for code in codes:
        if not 0<=code<=0xFFFF:raise ValueError("char code")
        page=u16(data,pages+2*(code>>8))
        if page==NO_GLYPH or blocks+(page+1)*512>glyphs:raise ValueError("missing fixture page")
        index=u16(data,blocks+page*512+2*(code&255))
        if index>=count:raise ValueError("missing fixture glyph")
        sheet_index,x,y,left,glyphwidth,advance,reserved=struct.unpack_from("<HHHbBbB",data,glyphs+index*10)
        if sheet_index!=0 or reserved or x+glyphwidth>width or y+cellh>height:
            raise ValueError("glyph bounds")
        out.append((x,y,left,glyphwidth,advance))
    if out!=[(1,1,-1,5,6),(8,1,1,4,5)]:
        raise ValueError("unexpected glyph metrics or order")
    return pixels,width,height,cellh,out

def expected(data,codes):
    pixels,width,height,cellh,glyphs=decode_fixture(data,codes)
    body=bytearray(bytes(BACKGROUND)*(W*H))
    cursor_x,cursor_y=CURSOR
    counts=[0,0]
    for n,(sx,sy,left,glyphwidth,advance) in enumerate(glyphs):
        x0=cursor_x+left*SCALE;y0=cursor_y
        x1=x0+glyphwidth*SCALE;y1=y0+cellh*SCALE
        if not (0<=x0<x1<=W and 0<=y0<y1<=H):raise ValueError("screen bounds")
        for y in range(y0,y1):
            for x in range(x0,x1):
                # Pixel center in an integer-scaled quad, nearest filter.
                ix=sx+(x-x0)//SCALE;iy=sy+(y-y0)//SCALE
                r,g,b,a=pixels[(iy*width+ix)*4:(iy*width+ix+1)*4]
                dst=(y*W+x)*3
                if a:counts[n]+=1
                for c,src in enumerate((r,g,b)):
                    body[dst+c]=(src*a+body[dst+c]*(255-a)+127)//255
        cursor_x+=advance*SCALE
    if counts!=[256,256]:raise ValueError(f"unexpected synthetic glyph coverage: {counts}")
    # Pixel oracle is independent of host render/texture upload.
    return body,counts

def verify(data,codes,ppm):
    want,coverage=expected(data,codes)
    if not ppm.startswith(HEADER) or len(ppm)!=len(HEADER)+W*H*3:
        raise ValueError("PPM format or size")
    got=memoryview(ppm)[len(HEADER):]
    errors=sum(any(abs(a-b)>2 for a,b in zip(got[i:i+3],want[i:i+3])) for i in range(0,len(want),3))
    if errors:raise ValueError(f"NFNT pixel errors={errors}")
    print(f"GALAXY_NFNT_PPM PASS pixels={W*H} glyphCoverage={coverage[0]},{coverage[1]} errors=0")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--font",required=True,type=Path)
    p.add_argument("--code",required=True,nargs=2,type=lambda s:int(s,0))
    p.add_argument("--ppm",type=Path)
    p.add_argument("--selftest",action="store_true",help="verify oracle's synthetic positive and changed-pixel negative, no GPU")
    a=p.parse_args()
    data=a.font.read_bytes()
    if a.selftest:
        body,coverage=expected(data,a.code)
        verify(data,a.code,HEADER+body)
        body[0]^=255
        try: verify(data,a.code,HEADER+body)
        except ValueError:pass
        else:raise AssertionError("incorrect pixel accepted")
        print("GALAXY_NFNT_PPM_SELFTEST PASS (CPU oracle only)")
    elif a.ppm: verify(data,a.code,a.ppm.read_bytes())
    else:p.error("--ppm or --selftest")
if __name__=="__main__":main()
