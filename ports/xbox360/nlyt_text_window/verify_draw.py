#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Independent source-geometry oracle for the original host capture, not a GPU oracle."""
import argparse, re
from pathlib import Path
MARKER="GALAXY_TEXT_WINDOW_DRAW_HOST PASS original TextBox glyphs=2 Window quads=5 vertices=20 indices=30 texture_owner=1 raw_exact=3 native_exact=2"
def check(log):
 lines=[x.strip() for x in log.splitlines()]
 assert lines.count(MARKER)==1 and not any("GALAXY_NATIVE_TEXT_WINDOW_HOST FAIL" in x or "GALAXY_NATIVE_HOST_POSITIVE FAIL" in x for x in lines)
 assert sum("GALAXY_AUDIO_CLOCK_JOIN PASS" in x for x in lines)==1
 assert sum("GALAXY_NATIVE_GAME_SYSTEM_FONTS_HOST PASS" in x for x in lines)==1
 def exact(prefix,want):assert [x for x in lines if x.startswith(prefix)]==want,prefix
 exact('UI_TEXTURE ',['UI_TEXTURE 1 16 8 576','UI_TEXTURE 1 3 2 88'])
 exact('UI_PIPE ',['UI_PIPE 1 8000000000000056 8000000000000036 00020151 stride=48 inputs=0','UI_PIPE 1 6a6515b720571d3d 7230324e0d89e0a6 00020151 stride=28 inputs=1'])
 exact('UI_FRAME ',['UI_FRAME glyph=1 passes=3 items=1 vertices=0 indices=0 instance_rows=6','UI_FRAME glyph=0 passes=3 items=5 vertices=560 indices=30 instance_rows=0'])
 exact('UI_PASS ',[f"UI_PASS {i} kind={k} first=0 count={n if i==1 else 0} target=0" for n in (1,5) for i,k in enumerate((1,0,10))])
 exact('UI_ITEM ',['UI_ITEM 0 pipe=1 tex=1 flags=128 mesh=3 ring=0:2 first=0 count=6']+[f'UI_ITEM {i} pipe=1 tex={1 if i==0 else 2} flags=3 mesh=28 ring={112*i}:4 first={6*i} count=6' for i in range(5)])
 exact('UI_GLYPH ',[f'UI_GLYPH {x:.4f},{y:.4f},{r:.4f},{b:.4f} UV {s:.4f},{t:.4f},{s1:.4f},{t1:.4f}' for x,y,r,b,s,t,s1,t1 in [(-4.5,-13/3,5/6,11/3,.5,.125,.75,.875),(-3.5,-13/3,19/6,11/3,.0625,.125,.375,.875)]])
 exact('UI_COL ',['UI_COL ff4040ff ff4040ff 4080ffff 4080ffff']*2)
 # Original Window: center of 96x64; frame 3x2; inflation l/r/t/b=1/2/3/4.
 x,y,w,h=-48,-32,96,64;fw,fh=3,2
 boxes=[(x+fw-1,y+fh-3,w-2*fw+3,h-2*fh+7),(x,y,w-fw,fh),(x+w-fw,y,fw,h-fh),(x+fw,y+h-fh,w-fw,fh),(x,y+fh,fw,h-fh)]
 uv=[(0,0,1,1),(0,0,(w-fw)/fw,1),(1,0,0,(h-fh)/fh),((w-fw)/fw,1,0,0),(0,(h-fh)/fh,1,0)]
 corners=[(0,0),(1,0),(1,1),(0,1)];wanted=[]
 for (x,y,w,h),(s,t,s1,t1) in zip(boxes,uv):
  for i,j in corners:wanted.append(f'UI_VERT {x+i*w:.4f} {y+j*h:.4f} 0.0000 matrix=0 uv {(s1 if i else s):.4f} {(t1 if j else t):.4f}')
 exact('UI_VERT ',wanted)
 exact('UI_CONST ',['UI_CONST rows=0/3']+['UI_CONST rows=2/2']*5)
 row=lambda q:'UI_ROW '+' '.join(f'{v:.4f}' for v in q)
 exact('UI_ROW ',[row(q) for q in [(0,0,0,0),(1,1,1,1),(0,0,0,0)]+[(1,0,0,0),(0,1,0,0),(0,0,0,0),(1,1,1,1)]*5])
 exact('UI_EYE ',['UI_EYE -64.0000 24.0000']+['UI_EYE 32.0000 -16.0000']*5)
p=argparse.ArgumentParser();p.add_argument('log',type=Path);a=p.parse_args();log=a.log.read_text();check(log)
for old,new in [('UI_GLYPH -4.5000','UI_GLYPH -4.4000'),('UI_VERT -46.0000','UI_VERT -45.0000'),('UI_PIPE 1 6a6515b720571d3d','UI_PIPE 1 0000000000000000'),('UI_TEXTURE 1 3 2 88','UI_TEXTURE 1 3 2 87'),('UI_PASS 2 kind=10','UI_PASS 2 kind=8'),(MARKER,'NO PASS')]:
 assert old in log
 try:check(log.replace(old,new,1))
 except AssertionError:continue
 raise AssertionError("altered actual draw log accepted")
print('GALAXY_TEXT_WINDOW_INDEPENDENT_HOST_ORACLE PASS glyphs=2 quads=5 vertices=20 negative=6')
