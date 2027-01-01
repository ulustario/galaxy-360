#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import struct
base=Path(__file__).parent/'source';base.mkdir(exist_ok=True)
p16=lambda x:struct.pack('>H',x);p32=lambda x:struct.pack('>I',x)
def floats(*v):return struct.pack('>'+str(len(v))+'f',*v)
def block(kind,body):return kind+p32(8+len(body))+body
def pane(kind,name,x,y,w,h,body=b''):
 return block(kind,bytes((3,4,255,0))+name.encode().ljust(16,b'\0')+b'SYNTHETC'+floats(x,y,0,0,0,0,1,1,w,h)+body)
def names(kind,name):return block(kind,p16(1)+p16(0)+p32(8)+p32(0)+name.encode()+b'\0')
def material(name,mapped):
 m=bytearray(64);m[:len(name)]=name.encode();struct.pack_into('>12h',m,20,0,0,0,0,255,255,255,255,0,0,0,0)
 m[44:60]=bytes([255])*16;struct.pack_into('>I',m,60,0x111 if mapped else 0)
 if mapped:m+=p16(0)+bytes((0,0))+floats(0,0,0,1,1)+bytes((1,4,60,0))
 return block(b'mat1',p16(1)+p16(0)+p32(16)+m)
def write(name,resources,child):
 layout=block(b'lyt1',bytes((1,0,0,0))+floats(320,180))
 root=pane(b'pan1','Root',0,0,320,180);group=block(b'grp1',b'rootgroup\0'.ljust(16,b'\0')+p16(0)+p16(0))
 blocks=[layout,*resources,root,block(b'pas1',b''),child,block(b'pae1',b''),group]
 source=b'RLYT\xfe\xff'+p16(8)+p32(16+sum(map(len,blocks)))+p16(16)+p16(len(blocks))+b''.join(blocks)
 (base/(name+'.brlyt')).write_bytes(source)
text='A?\0'.encode('utf-16-be');text_body=p16(12)+p16(len(text))+p16(0)+p16(0)+bytes((4,1,0,0))+p32(0x4c+40)+bytes((255,64,64,255,64,128,255,255))+floats(8,8,1,2)+text
write('SyntheticText',[names(b'fnl1','MessageFont26.brfnt'),material('TextMaterial',False)],pane(b'txt1','Text',-64,24,64,24,text_body))
pic=bytes([255])*16+p16(0)+bytes((1,0))+floats(0,0,1,0,0,1,1,1)
content_at=0x4c+28;frame_table=content_at+len(pic);frame_at=frame_table+4
window=floats(1,2,3,4)+bytes((1,0,0,0))+p32(content_at)+p32(frame_table)+pic+p32(frame_at)+p16(0)+bytes((0,0))
write('SyntheticWindow',[names(b'txl1','Color.tpl'),material('WindowMaterial',True)],pane(b'wnd1','Window',32,-16,96,64,window))
