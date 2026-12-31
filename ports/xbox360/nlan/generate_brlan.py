#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Synthetic animation, source RLAN only: panel translations and marker visibility."""
import struct as s
from pathlib import Path
b=bytearray(20+8)
def content(name,infos):
 c=len(b); b.extend(s.pack('>20sBBH',name.encode(),len(infos),0,0)); b.extend(bytes(4*len(infos)))
 for i,(kind,targets) in enumerate(infos):
  a=len(b); s.pack_into('>I',b,c+24+i*4,a-c); b.extend(s.pack('>4sB3x',kind,len(targets))); b.extend(bytes(4*len(targets)))
  for j,(target,keys,step) in enumerate(targets):
   t=len(b); s.pack_into('>I',b,a+8+j*4,t-a); b.extend(s.pack('>BBBBHHI',0,target,1 if step else 2,0,len(keys),0,12))
   for key in keys: b.extend(s.pack('>fH2x' if step else '>fff',*key))
 return c
c0=content('panel',[(b'RLPA',[(0,[(0.,-12.5,0.),(10.,7.5,0.),(20.,27.5,0.)],False),(1,[(0.,20.25,1.),(20.,40.25,1.)],False)])])
c1=content('marker',[(b'RLVI',[(0,[(0.,0),(10.,1),(20.,0)],True)])])
s.pack_into('>4sIHBBHHI',b,0,b'pai1',len(b),20,1,0,0,2,20); s.pack_into('>2I',b,20,c0,c1)
Path(__file__).with_name('synthetic.brlan').write_bytes(s.pack('>4sHHIHH',b'RLAN',0xfeff,8,16+len(b),16,1)+b)
