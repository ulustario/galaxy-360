#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Synthetic structural pointer profiles: no original art, values or animations."""
from pathlib import Path
import struct as s
D=Path(__file__).parent/'source';D.mkdir(exist_ok=True)
def p16(x):return s.pack('>H',x)
def p32(x):return s.pack('>I',x)
def fs(*x):return s.pack('>'+'f'*len(x),*x)
def block(k,b):return k+p32(8+len(b))+b
def text(name,n):
 b=name.encode('ascii');assert len(b)<=n;return b.ljust(n,b'\0')
def pane(name,size,children):
 b=[block(b'pan1',bytes((3,4,255,0))+text(name,16)+bytes(8)+fs(0,0,0,0,0,0,1,1,*size))]
 if children:
  b.append(block(b'pas1',b''))
  for child in children:b+=pane(*child)
  b.append(block(b'pae1',b''))
 return b
def leaf(name):return(name,(24,24),[])
def tree(name,*children):return(name,(64,64),children)
def group(name,members):return block(b'grp1',text(name,16)+p16(len(members))+p16(0)+b''.join(text(m,16) for m in members))
def file(kind,blocks):return kind+b'\xfe\xff'+p16(8)+p32(16+sum(map(len,blocks)))+p16(16)+p16(len(blocks))+b''.join(blocks)
profiles={
 'DPDPointer':(tree('RootPointer',tree('StarPointer',leaf('StarFrame'),leaf('Star')),tree('HandPointer',leaf('HandArrow')),leaf('PicNozzle')),[('GroupRing',['StarFrame','Star'])]),
 'DPDPointerSub':(tree('RootPointer',tree('StarPointer',leaf('StarFrame'),leaf('Star')),leaf('HandPointer')),[('GroupRing',['StarFrame','Star'])]),
 'CommandStream':(tree('RootCommand',tree('CommandStream',leaf('PicRibbon'),tree('Arrow',leaf('PicArrow')))),[]),
 'DPDPointerNumber':(tree('NumberRoot',leaf('Number')),[]),
 'PointerGuidance':(tree('GuideRoot',leaf('NPointerGuide'),tree('PointerFrame1',leaf('Guide1')),tree('PointerFrame2',leaf('Guide2'))),[]),
}
for name,(root,groups) in profiles.items():
 root=(root[0],(608,456),root[2]);blocks=[block(b'lyt1',bytes((1,0,0,0))+fs(608,456))]+pane(*root)+[group('RootGroup',[])]
 if groups:blocks+=[block(b'grs1',b'')]+[group(n,m) for n,m in groups]+[block(b'gre1',b'')]
 (D/f'{name}.brlyt').write_bytes(file(b'RLYT',blocks))
# Synthetic Position: one real pane SRT translation, frame0/10/20.
b=bytearray(24);ca=len(b);b.extend(s.pack('>20sBBH',text('NumberRoot',20),1,0,0));b.extend(p32(28));ia=len(b);b.extend(s.pack('>4sB3x',b'RLPA',1));b.extend(p32(12));ta=len(b);b.extend(s.pack('>BBBBHHI',0,0,2,0,3,0,12));b.extend(fs(0,0,1,10,10,1,20,20,1));s.pack_into('>4sIHBBHHI',b,0,b'pai1',len(b),20,0,0,0,1,20);s.pack_into('>I',b,20,ca)
(D/'Position.brlan').write_bytes(file(b'RLAN',[bytes(b)]))
