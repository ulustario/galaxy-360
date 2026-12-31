#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Synthetic I8 BTI source; one padded 8×4 tile for a four-wide image."""
from pathlib import Path
import struct
h=bytearray(32);h[0]=1;h[1]=0;struct.pack_into('>HH',h,2,4,4);h[6:8]=bytes((0,0));h[0x14:0x16]=bytes((1,1));h[0x18]=1;struct.pack_into('>I',h,28,32)
pixels=bytes((17,34,51,68,85,102,119,136,153,170,187,204,221,238,255,0));t=b''.join(pixels[i:i+4]+bytes(4) for i in range(0,len(pixels),4));Path(__file__).with_name('synthetic.bti').write_bytes(h+t)
