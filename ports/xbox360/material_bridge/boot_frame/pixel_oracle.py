#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Independent BootScene stock and separately labelled poisoned draw replay oracles."""
import argparse
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',required=True,type=Path);p.add_argument('--ppm',required=True,type=Path);p.add_argument('--draw-raw',required=True,type=Path);p.add_argument('--draw-ppm',required=True,type=Path);a=p.parse_args()
for name,rawfile,ppmfile in [('stock',a.raw,a.ppm),('draw_replay',a.draw_raw,a.draw_ppm)]:
 raw=rawfile.read_bytes();ppm=ppmfile.read_bytes();assert len(raw)==64*64*4 and ppm.startswith(b'P6\n64 64\n255\n')
 rgb=ppm[len(b'P6\n64 64\n255\n'):];assert len(rgb)==64*64*3
 bad=sum(raw[i:i+4]!=bytes((0,0,0,165)) for i in range(0,len(raw),4));assert bad==0,f'{name}: {bad} unexpected pixels'
 assert rgb==bytes(64*64*3) and all(rgb[3*i:3*i+3]==raw[4*i:4*i+3][::-1] for i in range(64*64))
 print(f'GALAXY_BOOT_FRAME_PIXEL_ORACLE PASS {name} pixels=4096 rgb=0 alpha=165')
