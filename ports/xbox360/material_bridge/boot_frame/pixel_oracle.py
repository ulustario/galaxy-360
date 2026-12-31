#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Independent BootScene stock and separately labelled poisoned draw replay oracles."""
import argparse
from pathlib import Path
import re

HEADER=b'P6\n64 64\n255\n'
UNSUPPORTED="GALAXY_BOOT_FRAME_XENIA_VIZ_UNSUPPORTED pin=1abdb0b observed=0 coverage=draw_replay"
PIXEL="GALAXY_BOOT_FRAME checked=4096 errors=0 occlusion={} alpha=165 raw=1 ppm=1 runtime_compiled=0 runtime_read=0"
REPLAY="GALAXY_BOOT_FRAME_DRAW_REPLAY checked=4096 errors=0 raw=1 ppm=1"
DRAW="GALAXY_BOOT_FRAME_GPU PASS original BootScene frame clear-draw-depth-show vertices=6 negative=3 fence_before_release=1"
BOOT="GALAXY_GAME_BOOT_START progress=Boot controller=Normal wait_tick=1 archive_requested=1 archive_loaded=0 title=0"

def verify_pixels(name,raw,ppm):
    assert len(raw)==64*64*4 and ppm.startswith(HEADER)
    rgb=ppm[len(HEADER):];assert len(rgb)==64*64*3
    bad=sum(raw[i:i+4]!=bytes((0,0,0,165)) for i in range(0,len(raw),4));assert bad==0,f'{name}: {bad} unexpected pixels'
    assert rgb==bytes(64*64*3) and all(rgb[3*i:3*i+3]==raw[4*i:4*i+3][::-1] for i in range(64*64))

def verify_log(log,xenia):
    # Markers are actual guest DbgPrint records, not arbitrary host substrings.
    lines=[line.split('(DbgPrint) ',1)[1].strip() for line in log.splitlines() if '(DbgPrint) ' in line]
    def exactly(prefix,expected):
        assert [line for line in lines if line.startswith(prefix)]==expected,prefix
    exactly("GALAXY_BOOT_FRAME checked=", [PIXEL.format(0 if xenia else 1)])
    exactly("GALAXY_BOOT_FRAME_DRAW_REPLAY", [REPLAY])
    exactly("GALAXY_BOOT_FRAME_GPU PASS", [DRAW])
    exactly("GALAXY_GAME_BOOT_START ", [BOOT])
    exactly("GALAXY_BOOT_FRAME_XENIA_VIZ_UNSUPPORTED", [UNSUPPORTED] if xenia else [])
    exactly("exit: status ", ["exit: status 0"])
    assert not any("GALAXY_NATIVE_HOST_POSITIVE FAIL" in line for line in lines)
    expected_order=[BOOT,PIXEL.format(0 if xenia else 1),REPLAY]+([UNSUPPORTED] if xenia else [])+[DRAW,"exit: status 0"]
    assert [lines.index(item) for item in expected_order]==sorted(lines.index(item) for item in expected_order)

def selftest():
    expected=bytes((0,0,0,165))*4096;ppm=HEADER+bytes(4096*3)
    verify_pixels('stock',expected,ppm);verify_pixels('draw_replay',expected,ppm)
    def log(lines):return '\n'.join('i> F8000008 (DbgPrint) '+x for x in lines)
    common=[DRAW,'exit: status 0']
    valid=log([BOOT,PIXEL.format(0),REPLAY,UNSUPPORTED,*common])
    verify_log(valid,True);verify_log(log([BOOT,PIXEL.format(1),REPLAY,*common]),False)
    poisoned=bytearray(expected);poisoned[0]=64
    tests=[lambda:verify_pixels('draw_replay',poisoned,ppm),
           lambda:verify_pixels('stock',expected,HEADER+b'\x01'+ppm[len(HEADER)+1:]),
           lambda:verify_log(valid,False),
           lambda:verify_log(valid.replace('pin=1abdb0b','pin=bad'),True),
           lambda:verify_log(valid.replace('vertices=6','vertices=3'),True),
           lambda:verify_log(valid.replace(UNSUPPORTED,'unsupported (host forged)'),True),
           lambda:verify_log(valid+'\n'+log([PIXEL.format(1)]),True),
           lambda:verify_log(valid.replace('exit: status 0','exit: status 32'),True)]
    for action in tests:
        try:action()
        except AssertionError:continue
        raise AssertionError('negative visibility/identity/pixel case accepted')
    print(f'GALAXY_BOOT_FRAME_ORACLE_SELFTEST PASS negative={len(tests)}')

p=argparse.ArgumentParser()
p.add_argument('--raw',type=Path);p.add_argument('--ppm',type=Path);p.add_argument('--draw-raw',type=Path);p.add_argument('--draw-ppm',type=Path);p.add_argument('--guest-log',type=Path);p.add_argument('--xenia-viz-diagnostic',action='store_true');p.add_argument('--selftest',action='store_true')
a=p.parse_args()
if a.selftest:
    if any((a.raw,a.ppm,a.draw_raw,a.draw_ppm,a.guest_log,a.xenia_viz_diagnostic)):p.error('selftest is isolated')
    selftest()
else:
    if not all((a.raw,a.ppm,a.draw_raw,a.draw_ppm)):p.error('all four readback artifacts are required')
    if a.xenia_viz_diagnostic and not a.guest_log:p.error('Xenia diagnostic requires actual guest log')
    for name,rawfile,ppmfile in [('stock',a.raw,a.ppm),('draw_replay',a.draw_raw,a.draw_ppm)]:
        verify_pixels(name,rawfile.read_bytes(),ppmfile.read_bytes())
        print(f'GALAXY_BOOT_FRAME_PIXEL_ORACLE PASS {name} pixels=4096 rgb=0 alpha=165')
    if a.guest_log:
        verify_log(a.guest_log.read_text(errors='replace'),a.xenia_viz_diagnostic)
        print('GALAXY_BOOT_FRAME_LOG_ORACLE PASS visibility='+('unsupported_observed_zero' if a.xenia_viz_diagnostic else 'native_nonzero'))
