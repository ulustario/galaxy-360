#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Synthetic constructor-only SysInfoWindow layout; no original artwork.
Pane names and hierarchy meet actual constructor lookup, all dimensions invented.
"""
import argparse,struct
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.parent.mkdir(parents=True,exist_ok=True)
p16=lambda x:struct.pack('>H',x);p32=lambda x:struct.pack('>I',x)
def floats(*v):return struct.pack('>'+str(len(v))+'f',*v)
def block(kind,body=b''):return kind+p32(8+len(body))+body
def pane(kind,name,x,y,w,h,body=b''):
 return block(kind,bytes((3,4,255,0))+name.encode().ljust(16,b'\0')+b'SYNTHETC'+floats(x,y,0,0,0,0,1,1,w,h)+body)
def names(kind,name):return block(kind,p16(1)+p16(0)+p32(8)+p32(0)+name.encode()+b'\0')
def material(name,mapped):
 m=bytearray(64);m[:len(name)]=name.encode();struct.pack_into('>12h',m,20,0,0,0,0,255,255,255,255,0,0,0,0);m[44:60]=bytes([255])*16;struct.pack_into('>I',m,60,0x111 if mapped else 0)
 if mapped:m+=p16(0)+bytes((0,0))+floats(0,0,0,1,1)+bytes((1,4,60,0))
 return bytes(m)
def child(parent,children):return [parent,block(b'pas1'),*children,block(b'pae1')]
def plain(name,x=0,y=0,w=96,h=64):return pane(b'pan1',name,x,y,w,h)
def text(name,value):
 t=(value+'\0').encode('utf-16-be');body=p16(32)+p16(len(t))+p16(0)+p16(0)+bytes((4,1,0,0))+p32(0x4c+40)+bytes((255,64,64,255,64,128,255,255))+floats(8,8,1,2)+t
 return pane(b'txt1',name,0,0,64,24,body)
def window(name,x,y):
 pic=bytes([255])*16+p16(1)+bytes((1,0))+floats(0,0,1,0,0,1,1,1)
 content_at=0x4c+28;frame_table=content_at+len(pic);frame_at=frame_table+4
 body=floats(1,2,3,4)+bytes((1,0,0,0))+p32(content_at)+p32(frame_table)+pic+p32(frame_at)+p16(1)+bytes((0,0))
 return pane(b'wnd1',name,x,y,192,96,body)
def pic(name):
 body=bytes((32,32,32,255))*4+p16(1)+bytes((1,0))+floats(0,0,1,0,0,1,1,1)
 return pane(b'pic1',name,0,0,320,180,body)
mt=material('TextMaterial',False);mw=material('WindowMaterial',True)
mat=block(b'mat1',p16(2)+p16(0)+p32(20)+p32(20+len(mt))+mt+mw)
left=child(plain('Left',-48,-20,80,40),[pane(b'bnd1','BoxLeft',0,0,80,40),text('LeftText','A?')]);right=child(plain('Right',48,-20,80,40),[pane(b'bnd1','BoxRight',0,0,80,40),text('RightText','?A')]);info=child(plain('InfoWindow',0,0,192,96),left+right+[plain('AButtonPosition',0,-44,8,8)])
win=child(plain('WinInfoWindow',0,0,192,96),[window('ShaInfo',3,-3),window('WinInfo',0,0)])
layout=block(b'lyt1',bytes((1,0,0,0))+floats(320,180));group=block(b'grp1',b'rootgroup\0'.ljust(16,b'\0')+p16(0)+p16(0))
blocks=[layout,names(b'txl1','Color.tpl'),names(b'fnl1','MessageFont26.brfnt'),mat,*child(plain('Root',0,0,320,180),[pic('BG')]+win+info),group]
source=b'RLYT\xfe\xff'+p16(8)+p32(16+sum(map(len,blocks)))+p16(16)+p16(len(blocks))+b''.join(blocks);a.out.write_bytes(source)
