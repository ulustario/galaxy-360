#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Synthetic SettingsMenu template kits, no original artwork. Exact source names, invented dimensions."""
import argparse,struct
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--out-dir',type=Path,required=True);a=p.parse_args();a.out_dir.mkdir(parents=True,exist_ok=True)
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
def material_block(mats):
 offsets=[];at=12+4*len(mats)
 for m in mats:offsets.append(at);at+=len(m)
 return block(b'mat1',p16(len(mats))+p16(0)+b''.join(p32(x) for x in offsets)+b''.join(mats))
def write(name,resources,children):
 layout=block(b'lyt1',bytes((1,0,0,0))+floats(320,180));group=block(b'grp1',b'rootgroup\0'.ljust(16,b'\0')+p16(0)+p16(0))
 blocks=[layout,*resources,*child(plain('Root',0,0,320,180),children),group]
 source=b'RLYT\xfe\xff'+p16(8)+p32(16+sum(map(len,blocks)))+p16(16)+p16(len(blocks))+b''.join(blocks)
 (a.out_dir/(name+'.rlyt')).write_bytes(source)
# InformationWindow genuine TextBox template and Window fallback; two materials.
mt=material('TextMaterial',False);mw=material('WindowMaterial',True)
write('InformationWindow',[names(b'txl1','Color.tpl'),names(b'fnl1','MessageFont26.brfnt'),material_block([mt,mw])],[text('InfConfirmC','A?'),window('InfoWinC',0,0)])
# Window kit must use material 0, not the mixed profile's material index 1.
def standalone_window(name):
 body=floats(1,2,3,4)+bytes((1,0,0,0));picture=bytes([255])*16+p16(0)+bytes((1,0))+floats(0,0,1,0,0,1,1,1)
 content=0x4c+28;table=content+len(picture);frame=table+4
 return pane(b'wnd1',name,0,0,96,64,body+p32(content)+p32(table)+picture+p32(frame)+p16(0)+bytes((0,0)))
write('SysInfoWindowMini',[names(b'txl1','Color.tpl'),material_block([mw])],[standalone_window('WinInfo')])
# Source names from NebulaUi::makeChip, genuine Picture template for each layer.
pieces=('ShaLButton','ShaCButton','ShaRButton','PicLFrame','PicCFrame','PicRFrame','PicLButton','PicCButton','PicRButton','PicLShine','PicCShine','PicRShine','PicArrow')
def button(name,i):
 color=(40+13*i,100+7*i,220-8*i,255)
 payload=bytes(color)*4+p16(0)+bytes((1,0))+floats(0,0,1,0,0,1,1,1)
 return pane(b'pic1',name,0,0,12 if i%3!=1 else 48,24,payload)
write('BackButton',[names(b'txl1','Color.tpl'),material_block([mw])],[button(n,i) for i,n in enumerate(pieces)])
