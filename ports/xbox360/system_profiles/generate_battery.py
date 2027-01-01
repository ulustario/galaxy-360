#!/usr/bin/env python3
"""Genera un RLYT sintetico minimale per il solo costruttore BatteryLayout."""
from pathlib import Path
import struct
p16=lambda x:struct.pack('>H',x)
p32=lambda x:struct.pack('>I',x)
def floats(*xs):return struct.pack('>'+'f'*len(xs),*xs)
def name(x,n):return x.encode('ascii').ljust(n,b'\0')
def block(k,b):return k+p32(8+len(b))+b
def pane(n,w,h):return block(b'pan1',bytes((3,4,255,0))+name(n,16)+bytes(8)+floats(0,0,0,0,0,0,1,1,w,h))
blocks=[block(b'lyt1',bytes((1,0,0,0))+floats(608,456)),pane('BatteryRoot',608,456),block(b'pas1',b''),
        pane('WinBattery1',24,24),pane('WinBattery2',24,24),block(b'pae1',b''),
        block(b'grp1',name('RootGroup',16)+p16(0)+p16(0))]
data=b'RLYT\xfe\xff'+p16(8)+p32(16+sum(map(len,blocks)))+p16(16)+p16(len(blocks))+b''.join(blocks)
Path('source').mkdir(exist_ok=True)
Path('source/BatteryInfo.brlyt').write_bytes(data)
